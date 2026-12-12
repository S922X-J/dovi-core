# SPDX-License-Identifier: GPL-2.0-only OR MIT
"""Synthetic perf samples and mocked native boundaries; no device/perf calls."""
import ctypes
import errno
import importlib.util
import inspect
import json
import mmap
import os
from pathlib import Path
import stat
import struct
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

SOURCE=Path(__file__).resolve().parents[1]/'tools/device_perf_raw.py'


def record(label='ENTER-VSYNC', timestamp=100, cpu=0):
    name=b'VSYNC-ENCLINE\0'; sub=label.encode()+b'\0'
    raw=struct.pack('<HBBiIIii',1562,0,0,12345,(len(name)<<16)|24,
                    (len(sub)<<16)|(24+len(name)),-1,27)+name+sub
    raw+=bytes((-(len(raw)+4))%8)
    return struct.pack('<IHHQIII',9,1,28+len(raw),timestamp,cpu,0,len(raw))+raw


class FakeMap(bytearray):
    closed=False
    fail_close=False
    def close(self):
        if self.fail_close: raise BufferError('fixture')
        self.closed=True


class RawTests(unittest.TestCase):
    def setUp(self):
        self.assertTrue(SOURCE.exists(),'raw collector missing')
        spec=importlib.util.spec_from_file_location('raw_test',SOURCE)
        self.m=importlib.util.module_from_spec(spec);spec.loader.exec_module(self.m)

    def test_parser_exports_only_approved_fields(self):
        rows=self.m.parse_prefix(record()+record('AFTER-RDMA',200))
        self.assertEqual(rows,[dict(time_ns=100,cpu=0,label='ENTER-VSYNC',start_line=-1,cur_line=27),
                               dict(time_ns=200,cpu=0,label='AFTER-RDMA',start_line=-1,cur_line=27)])
        self.assertNotIn('12345',json.dumps(rows))
        self.assertNotIn('pid',json.dumps(rows))

    def test_parser_rejects_loss_lengths_locations_cpu_and_unknown_labels(self):
        bad=[b'',record()[:-1],record('private'),record(cpu=1),record()+record(timestamp=99)]
        for offset,fmt,value in [(0,'I',2),(0,'I',5),(0,'I',6),(0,'I',13),(6,'H',0),(6,'H',79),
                                 (24,'I',2048),(28,'H',1563),(36,'I',0xfffffff0),(40,'I',1)]:
            raw=bytearray(record());struct.pack_into('<'+fmt,raw,offset,value);bad.append(bytes(raw))
        bad.append(record()*257)
        for raw in bad:
            with self.subTest(raw=raw[:8]),self.assertRaises(ValueError):self.m.parse_prefix(raw)

    def test_lost_record_reports_type_without_payload(self):
        raw=struct.pack('<IHHQQ',2,0,24,12345,7)
        with self.assertRaisesRegex(ValueError,'record type 2'):
            self.m.parse_prefix(raw)

    def test_sampling_attribute_exact(self):
        with patch.object(self.m.perf,'native_call',return_value=10) as call:
            self.assertEqual(self.m.open_sampling(),10)
        a=call.call_args.args
        self.assertEqual(a[0],241)
        self.assertEqual([x.value for x in a[2:]],[-1,0,-1,8])
        self.assertEqual(struct.unpack('<IIQQQQQIIQ',ctypes.string_at(a[1],64)),
                         (2,64,1562,1,1156,3,1,0,0,0))

    def atomic(self, lockfree=True):
        library=Mock()
        load=Mock(side_effect=lambda address,order:ctypes.c_uint64.from_address(address).value)
        check=Mock(return_value=lockfree)
        setattr(library,'__atomic_load_8',load);setattr(library,'__atomic_is_lock_free',check)
        return library,load,check

    def test_acquire_is_aligned_and_releases_buffer_export(self):
        atomic=self.atomic()
        with mmap.mmap(-1,4096,trackfd=False) as mapping:
            struct.pack_into('<Q',mapping,1024,777)
            self.assertEqual(self.m.acquire_head(mapping,atomic),777)
            self.assertEqual(atomic[1].call_args.args[1],2)
        self.assertTrue(mapping.closed)
        with mmap.mmap(-1,4096,trackfd=False) as mapping,self.assertRaises(ValueError):
            self.m.acquire_head(mapping,self.atomic(False))

    def test_library_pins_readonly_and_abi_before_perf(self):
        expected=dict(path='/usr/lib/libatomic.so.1.2.0',uid=0,gid=0,mode='0o775',size=100,
                      device=1,inode=2,mtime_ns=3,ctime_ns=4)
        info=SimpleNamespace(st_mode=stat.S_IFREG|0o775,st_uid=0,st_gid=0,st_size=100,
                             st_dev=1,st_ino=2,st_mtime_ns=3,st_ctime_ns=4)
        atomic=self.atomic()
        with patch.object(self.m.meta,'open_path',return_value=9), \
             patch.object(self.m.os,'fstat',return_value=info), \
             patch.object(self.m.os,'fstatvfs',return_value=SimpleNamespace(f_flag=os.ST_RDONLY)) as fs, \
             patch.object(self.m.ctypes,'CDLL',return_value=atomic[0]) as load, \
             patch.object(self.m.os,'close') as close:
            result=self.m.prepare_atomic(expected)
            self.assertIs(result[0],atomic[0]);close.assert_called_once_with(9)
            load.assert_called_once_with('/proc/self/fd/9',use_errno=True)
            close.reset_mock();load.reset_mock();fs.return_value=SimpleNamespace(f_flag=0)
            with self.assertRaises(ValueError):self.m.prepare_atomic(expected)
            close.assert_called_once_with(9);load.assert_not_called()
            fs.return_value=SimpleNamespace(f_flag=os.ST_RDONLY);info.st_ino=3
            with self.assertRaises(ValueError):self.m.prepare_atomic(expected)
            load.assert_not_called()

    def window(self, failure=None, admit=None):
        mapping=FakeMap(17*4096);struct.pack_into('<QQQ',mapping,1032,0,4096,65536)
        atomic=self.atomic();closed=[];calls=[]
        blob=record()+record('AFTER-RDMA',200)
        def ioctl(fd,command,arg=0,mutate=False):
            calls.append(('ioctl',command,arg if isinstance(arg,int) else 'buffer'))
            if failure=='interrupt' and command==0x2402:raise KeyboardInterrupt('fixture')
            if failure=='ioctl' and command==0x2402:raise OSError(errno.EIO,'fixture')
            if command==0xc008240a:arg[:]=bytes(8)
            if command==0x2402:
                mapping[4096:4096+len(blob)]=blob;struct.pack_into('<Q',mapping,1024,len(blob))
        original_close=mapping.close
        def unmapping():calls.append(('unmap',));original_close()
        mapping.close=unmapping
        def closing(fd):
            calls.append(('close',));closed.append(fd)
            if failure=='close':raise OSError(errno.EINTR,'fixture')
        def flags(fd,cmd):
            if fd in closed:raise OSError(errno.EBADF,'fixture')
            return 1
        if failure=='layout':struct.pack_into('<Q',mapping,1040,8192)
        if failure=='unmap':mapping.fail_close=True
        if failure=='tail':struct.pack_into('<Q',mapping,1032,8)
        if failure=='head':atomic[1].side_effect=[0,len(blob),len(blob)+80]
        count=3 if failure=='count' else 2
        with patch.object(self.m,'prepare_atomic',side_effect=ValueError('fixture') if failure=='atomic' else None,return_value=atomic), \
             patch.object(self.m,'open_sampling',return_value=10) as opening, \
             patch.object(self.m.mmap,'mmap',side_effect=OSError('fixture') if failure=='mmap' else None,return_value=mapping), \
             patch.object(self.m.os,'sysconf',return_value=4096), \
             patch.object(self.m.fcntl,'ioctl',side_effect=ioctl), \
             patch.object(self.m.fcntl,'fcntl',side_effect=flags), \
             patch.object(self.m.os,'read',return_value=struct.pack('<QQQ',count,1_000_000_000,1_000_000_000)), \
             patch.object(self.m.os,'close',side_effect=closing), \
             patch.object(self.m.time,'sleep'),patch.object(self.m.resource,'setrlimit'):
            report=self.m.capture({}, **({'admit': admit} if admit is not None else {}))
        return report,mapping,closed,calls,opening

    def test_admission_rechecked_before_open_and_enable(self):
        self.assertIn('admit', inspect.signature(self.m.capture).parameters)
        for decisions, opened in (([False], False), ([True, False], True), ([True, True], True)):
            with self.subTest(decisions=decisions):
                admit=Mock(side_effect=decisions)
                report,mapping,closed,calls,opening=self.window(admit=admit)
                self.assertEqual(opening.called, opened)
                self.assertEqual(report['ok'], decisions == [True, True])
                self.assertEqual(admit.call_count, len(decisions))
                if decisions != [True, True]:
                    self.assertNotIn(('ioctl',0x2402,256),calls)
                if opened:
                    self.assertTrue(mapping.closed);self.assertEqual(closed,[10])

    def test_admission_failures_are_strict_private_and_close_resources(self):
        self.assertIn('admit', inspect.signature(self.m.capture).parameters)
        for decision in (0, 1, None, 'PRIVATE_SENTINEL', KeyboardInterrupt('PRIVATE_SENTINEL')):
            with self.subTest(decision=type(decision).__name__):
                report,mapping,closed,calls,_=self.window(admit=Mock(side_effect=[True, decision]))
                self.assertFalse(report['ok'])
                self.assertNotIn('PRIVATE_SENTINEL',json.dumps(report))
                self.assertNotIn(('ioctl',0x2402,256),calls)
                self.assertTrue(mapping.closed);self.assertEqual(closed,[10])
        report,_,closed,_,opening=self.window(admit=1)
        self.assertFalse(report['ok']);opening.assert_not_called();self.assertEqual(closed,[])

    def test_prefix_capture_refresh_budget_unmaps_then_closes(self):
        report,mapping,closed,calls,_=self.window()
        self.assertTrue(report['ok']);self.assertTrue(report['unmapped']);self.assertTrue(report['fd_closed'])
        self.assertTrue(mapping.closed);self.assertEqual(closed,[10])
        self.assertIn(('ioctl',0x2402,256),calls)
        self.assertLess(calls.index(('unmap',)),calls.index(('close',)))
        self.assertEqual(report['counter']['count'],len(report['samples']))
        self.assertEqual(struct.unpack_from('<Q',mapping,1032)[0],0)
        self.assertNotIn('12345',json.dumps(report))

    def test_failure_cleanup_and_no_open_before_atomic_gate(self):
        for failure in ('atomic','mmap','layout','tail','head','ioctl','interrupt','count','unmap','close'):
            with self.subTest(failure=failure):
                report,mapping,closed,calls,opening=self.window(failure)
                self.assertFalse(report['ok'])
                if failure=='atomic':opening.assert_not_called();self.assertEqual(closed,[])
                else:self.assertEqual(closed,[10])
                if failure=='unmap':self.assertFalse(report['unmapped']);self.assertTrue(report['cleanup_errors'])
                elif failure not in ('atomic','mmap'):self.assertTrue(mapping.closed)


if __name__=='__main__':unittest.main()
