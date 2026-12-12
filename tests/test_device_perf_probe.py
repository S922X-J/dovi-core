# SPDX-License-Identifier: GPL-2.0-only OR MIT
"""Synthetic entry/encline streams and attribute bytes; no native calls."""
import contextlib
import ctypes
import errno
import importlib.util
import inspect
import json
from pathlib import Path
import struct
import subprocess
import sys
import unittest
from unittest.mock import patch

SOURCE = Path(__file__).resolve().parents[1] / 'tools/device_perf_probe.py'


def anchor(label='ENTER-VSYNC', timestamp=10, identifier=101):
    name = b'VSYNC-ENCLINE\0'; label = label.encode() + b'\0'
    raw = struct.pack('<HBBiIIii', 1562, 0, 0, 12345, len(name) << 16 | 24,
                      len(label) << 16 | (24 + len(name)), 52, 60) + name + label
    raw += bytes((-(len(raw) + 4)) % 8)
    return struct.pack('<IHHQQIII', 9, 1, 36 + len(raw), identifier, timestamp, 0, 0, len(raw)) + raw


def entry(timestamp=20, identifier=102):
    return struct.pack('<IHHQQII', 9, 1, 32, identifier, timestamp, 0, 0)


class ProbeParserTests(unittest.TestCase):
    def setUp(self):
        self.assertTrue(SOURCE.exists(), 'entry-only parser missing')
        spec = importlib.util.spec_from_file_location('probe_test', SOURCE)
        self.m = importlib.util.module_from_spec(spec); spec.loader.exec_module(self.m)

    def test_exact_96byte_attributes_and_payload_scope(self):
        for kind, event_type, sample_type in [('anchor', 2, 66692), ('entry', 6, 65668)]:
            raw = self.m.attribute_bytes(kind, name_address=4096 if kind == 'entry' else 0)
            self.assertEqual(len(raw), 96)
            fields = struct.unpack('<IIQQQQQIIQQQQIi', raw)
            self.assertEqual(fields, (event_type, 96, 1562 if kind == 'anchor' else 0, 1,
                sample_type, 3, 1 | (1 << 25), 0, 0, 4096 if kind == 'entry' else 0, 0, 0, 0, 0, 1))
        for kind, address in [('return',4096), ('entry',0), ('entry',True), ('entry',-1),
                              ('entry',1 << 64), ('anchor',4096)]:
            with self.subTest(kind=kind,address=address), self.assertRaises(ValueError):
                self.m.attribute_bytes(kind, name_address=address)

    def test_mixed_schema_privacy_and_split(self):
        result = self.m.parse_prefix(anchor() + entry() + anchor('AFTER-RDMA', 30), 101, 102)
        self.assertEqual(result['counts'], {'anchor':2,'entry':1})
        self.assertEqual([s['label'] for s in result['samples']], ['ENTER-VSYNC','RDMA-ENTRY','AFTER-RDMA'])
        self.assertEqual(result['splits'], [dict(enter_ns=10,entry_ns=20,after_ns=30,
                                               pre_marker_ns=10,post_marker_ns=10)])
        self.assertEqual(result['rejected_windows'], [])
        self.assertNotIn('12345',json.dumps(result)); self.assertNotIn('pid',json.dumps(result))

    def test_dispatcher_target_labels_and_legacy_default(self):
        self.assertIn('target', inspect.signature(self.m.parse_prefix).parameters)
        blob=anchor()+entry()+anchor('AFTER-RDMA',30)
        result=self.m.parse_prefix(blob,101,102,target='amdolby_vision_process')
        self.assertEqual(result['samples'][1]['label'],'DV-PROCESS-ENTRY')
        self.assertEqual(result['counts'],{'anchor':2,'entry':1})
        self.assertEqual(result['splits'][0]['pre_marker_ns'],10)
        self.assertEqual(self.m.parse_prefix(blob,101,102)['samples'][1]['label'],'RDMA-ENTRY')
        for target in (None,True,[],b'amdolby_vision_process','amdolby_vision_proc','amdv_process',
                       'amdolby_vision_process+4','amdolby_vision_process.isra.0'):
            with self.subTest(target=target),self.assertRaises(ValueError):
                self.m.parse_prefix(blob,101,102,target=target)

    def test_setting_target_labels_and_legacy_default(self):
        self.assertIn('target', inspect.signature(self.m.parse_prefix).parameters)
        blob=anchor()+entry()+anchor('AFTER-RDMA',30)
        result=self.m.parse_prefix(blob,101,102,target='amdv_update_setting')
        self.assertEqual(result['samples'][1]['label'],'DV-SETTING-ENTRY')
        self.assertEqual(result['counts'],{'anchor':2,'entry':1})
        self.assertEqual(result['splits'][0]['pre_marker_ns'],10)
        self.assertEqual(self.m.parse_prefix(blob,101,102)['samples'][1]['label'],'RDMA-ENTRY')
        for target in (None,True,[],b'amdv_update_setting','amdolby_vision_proc','amdv_process',
                       'amdv_update_setting+4','amdv_update_setting.isra.0'):
            with self.subTest(target=target),self.assertRaises(ValueError):
                self.m.parse_prefix(blob,101,102,target=target)

    def test_control_presence_zero_single_multiple_and_legacy_split(self):
        self.assertIn('observation',inspect.signature(self.m.parse_prefix).parameters)
        for count in (0,1,2):
            blob=anchor()+b''.join(entry(20+i) for i in range(count))+anchor('AFTER-RDMA',30)
            result=self.m.parse_prefix(blob,101,102,target='amdv_control_path',observation='control_presence')
            self.assertEqual(result['contained_entries'],count)
            self.assertEqual(result['activity_windows'],[dict(enter_ns=10,after_ns=30,entry_times_ns=list(range(20,20+count)))])
            self.assertEqual(result['observation'],'entry_observed' if count else 'inconclusive_no_contained_entry')
            self.assertEqual(result['rejected_windows'],[]);self.assertNotIn('splits',result)
            self.assertEqual(result['counts'],dict(anchor=2,entry=count))
            self.assertNotIn('12345',json.dumps(result))
            legacy=self.m.parse_prefix(blob,101,102)
            self.assertEqual(len(legacy['splits']),int(count==1))

    def test_accepted_result_presence_exact_mode_and_label(self):
        options = dict(target='update_stb_core_setting_flag', observation='accepted_result_presence')
        for count in (0, 1, 2):
            blob = anchor() + b''.join(entry(20+i) for i in range(count)) + anchor('AFTER-RDMA', 30)
            try:
                result = self.m.parse_prefix(blob, 101, 102, **options)
            except ValueError:
                self.fail('fixed accepted-result presence target rejected')
            self.assertEqual(result['contained_entries'], count)
            self.assertEqual(result['observation'], 'entry_observed' if count else 'inconclusive_no_contained_entry')
            self.assertEqual([s['label'] for s in result['samples']][1:-1], ['DV-ACCEPT-ENTRY'] * count)
            self.assertNotIn('splits', result)
        result = self.m.parse_prefix(entry(5)+anchor()+anchor('AFTER-RDMA',30), 101, 102, **options)
        self.assertEqual(result['outside_entries'], 1)
        self.assertEqual(result['observation'], 'inconclusive_no_contained_entry')
        for target, mode in [('update_stb_core_setting_flag', 'strict_window'),
                             ('update_stb_core_setting_flag', 'control_presence'),
                             ('amdv_control_path', 'accepted_result_presence'),
                             ('vsync_rdma_process', 'accepted_result_presence'),
                             ('update_stb_core_setting_flag+0', 'accepted_result_presence')]:
            with self.subTest(target=target, mode=mode), self.assertRaises(ValueError):
                self.m.parse_prefix(anchor(), 101, 102, target=target, observation=mode)
        for blob in (struct.pack('<IHHQQ',2,0,24,101,1), entry(identifier=103), entry()[:-1]):
            with self.assertRaises(ValueError):
                self.m.parse_prefix(blob, 101, 102, **options)

    def test_presence_does_not_promote_outside_or_ambiguous_entries(self):
        self.assertIn('observation',inspect.signature(self.m.parse_prefix).parameters)
        cases=[(entry(5)+anchor()+anchor('AFTER-RDMA',30),1,[]),
               (anchor()+entry(10)+anchor('AFTER-RDMA',30),0,['non_strict_time']),
               (anchor()+anchor('AFTER-RDMA',10),0,['non_strict_time']),
               (anchor()+entry()+anchor('ENTER-PRE-VSYNC',25)+anchor('AFTER-RDMA',30),0,['pre_vsync_overlap']),
               (anchor()+anchor(timestamp=11)+entry()+anchor('AFTER-RDMA',30),0,['repeated_enter'])]
        for blob,outside,rejected in cases:
            r=self.m.parse_prefix(blob,101,102,target='amdv_control_path',observation='control_presence')
            self.assertEqual(r['contained_entries'],0);self.assertEqual(r['outside_entries'],outside)
            self.assertEqual(r['rejected_windows'],rejected);self.assertEqual(r['observation'],'inconclusive_no_contained_entry')

    def test_presence_wire_loss_and_mode_scope_fail_closed(self):
        self.assertIn('observation',inspect.signature(self.m.parse_prefix).parameters)
        for mode,target in [(None,'amdv_control_path'),(True,'amdv_control_path'),('bad','amdv_control_path'),
                            ('strict_window','amdv_control_path'),('control_presence','vsync_rdma_config'),
                            ('control_presence','amdv_control_path+0')]:
            with self.subTest(mode=mode,target=target),self.assertRaises(ValueError):
                self.m.parse_prefix(anchor(),101,102,target=target,observation=mode)
        for blob in (struct.pack('<IHHQQ',2,0,24,101,1),entry(identifier=103),entry()[:-1]):
            with self.assertRaises(ValueError):self.m.parse_prefix(blob,101,102,target='amdv_control_path',observation='control_presence')

    def test_loss_corruption_and_unknown_identifiers(self):
        bad = [b'', entry()[:-1], struct.pack('<IHHQQ',2,0,24,101,1),
               entry(identifier=103), anchor(label='PRIVATE_SECRET'), entry(30)+anchor(timestamp=20),
               entry()*513, bytes(65536)]
        for offset, fmt, value in [(0,'I',2),(0,'I',5),(0,'I',6),(0,'I',13),(6,'H',40),(24,'I',1),(28,'I',1),(16,'Q',0),(4,'H',2)]:
            blob=bytearray(entry());struct.pack_into('<'+fmt,blob,offset,value);bad.append(bytes(blob))
        blob=bytearray(anchor());struct.pack_into('<I',blob,32,4096);bad.append(bytes(blob))
        for blob in bad:
            with self.subTest(length=len(blob)), self.assertRaises(ValueError) as error:
                self.m.parse_prefix(blob,101,102)
            self.assertNotIn('PRIVATE_SECRET',str(error.exception))
        for ids in [(101,101),(True,102),(0,102),(101,1 << 64)]:
            with self.subTest(ids=ids),self.assertRaises(ValueError):self.m.parse_prefix(entry(),*ids)

    def test_short_non_sample_records_are_classified_before_sample_decode(self):
        for kind in (2, 5, 6):
            data = struct.pack('<IHHQQ', kind, 0, 24, 12345, 1)
            with self.assertRaisesRegex(ValueError, 'rejected perf record type') as error:
                self.m.parse_prefix(data, 101, 102)
            self.assertNotIn('12345', str(error.exception))

    def test_counts_include_outside_and_incomplete_records(self):
        result=self.m.parse_prefix(entry(5)+anchor()+entry()+anchor('AFTER-RDMA',30)+entry(35)+anchor(timestamp=40),101,102)
        self.assertEqual(result['counts'],{'anchor':3,'entry':3})
        self.assertEqual(len(result['splits']),1)
        self.assertEqual(result['outside_entries'],2)
        self.assertEqual(result['rejected_windows'],['incomplete_window'])

    def test_ambiguous_windows_are_not_repaired(self):
        cases=[(anchor()+anchor('AFTER-RDMA',30),'missing_entry'),
               (anchor()+entry()+entry(21)+anchor('AFTER-RDMA',30),'multiple_entries'),
               (anchor()+entry(10)+anchor('AFTER-RDMA',30),'non_strict_time'),
               (anchor()+entry()+anchor('ENTER-PRE-VSYNC',25)+anchor('AFTER-RDMA',30),'pre_vsync_overlap'),
               (anchor('ENTER-PRE-VSYNC',5)+anchor()+entry()+anchor('AFTER-RDMA',30),'pre_vsync_overlap'),
               (anchor()+entry()+anchor('AFTER-PRE-VSYNC-RDMA',25)+anchor('AFTER-RDMA',30),'pre_vsync_overlap'),
               (anchor()+anchor(timestamp=11)+entry()+anchor('AFTER-RDMA',30),'repeated_enter')]
        for blob,reason in cases:
            with self.subTest(reason=reason):
                result=self.m.parse_prefix(blob,101,102)
                self.assertEqual(result['splits'],[]);self.assertIn(reason,result['rejected_windows'])
        result=self.m.parse_prefix(anchor('AFTER-RDMA',30),101,102)
        self.assertEqual(result['rejected_windows'],['unmatched_after'])

    def test_boundary_fields_are_not_frame_identity(self):
        blob=bytearray(anchor('AFTER-RDMA',30));struct.pack_into('<i',blob,52,53)
        result=self.m.parse_prefix(anchor()+entry()+bytes(blob),101,102)
        self.assertEqual(result['splits'],[])
        self.assertEqual(result['rejected_windows'],['start_line_mismatch'])


class ProbeOwnerTests(unittest.TestCase):
    def setUp(self):
        ProbeParserTests.setUp(self)
        self.assertTrue(hasattr(self.m, 'capture'), 'two-FD owner missing')

    def window(self, failure=None, decisions=None, default=False, capture_options=None, entries=1):
        m=self.m; now=[10_000_000_000]; events=[]; owned=[]; closed=set(); masks=[]
        blob=anchor(timestamp=now[0]+100)+b''.join(entry(now[0]+200+i) for i in range(entries))+anchor('AFTER-RDMA',now[0]+300)
        if failure=='incomplete_anchor':blob=anchor(timestamp=now[0]+100)+b''.join(entry(now[0]+200+i) for i in range(entries))
        if failure=='outside_entries':blob=b''.join(entry(now[0]+50+i) for i in range(entries))+anchor(timestamp=now[0]+100)+anchor('AFTER-RDMA',now[0]+300)
        def hit(name):
            events.append(name)
            if failure == 'late:'+name: now[0]+=4_000_000_000
            if failure == name: raise OSError(errno.EIO,'PRIVATE_SENTINEL')
            if failure == 'interrupt:'+name: raise KeyboardInterrupt('PRIVATE_SENTINEL')
        class Mapping(bytearray):
            closed=False
            def __getitem__(self,key):
                if isinstance(key,slice) and key.start==4096: hit('copy')
                return super().__getitem__(key)
            def close(self): hit('unmap');self.closed=True
        mapping=Mapping(69632);struct.pack_into('<QQQ',mapping,1032,0,4096,65536)
        head_reads=[0]; bpf_reads=[0]
        def atomic(metadata):
            hit('atomic')
            if failure=='stale_atomic': now[0]+=4_000_000_000
            return object()
        def opening(number, pointer, *args):
            fields=struct.unpack('<IIQQQQQIIQQQQIi',ctypes.string_at(pointer,96));masks.append(fields)
            self.assertEqual(number,241);self.assertEqual([x.value for x in args],[-1,0,-1,8])
            lane='anchor' if fields[0]==2 else 'entry';hit('open_'+lane)
            if lane=='entry':
                expected = (capture_options or {}).get('target', 'vsync_rdma_process')
                self.assertEqual(ctypes.string_at(fields[9]), expected.encode('ascii'))
                self.assertEqual(fields[10],0)
            fd=10 if lane=='anchor' else 11;owned.append(fd);return fd
        def flags(fd,command):
            if fd in closed: raise OSError(errno.EBADF,'closed')
            hit('flags_'+('anchor' if fd==10 else 'entry'));return 1
        def ioctl(fd,command,arg=0,*rest):
            lane='anchor' if fd==10 else 'entry'
            if command==0x80082407:
                hit('id_'+lane);arg[:]=struct.pack('<Q',101 if fd==10 or failure=='duplicate_id' else 102)
            elif command==0x2405:
                hit('route');self.assertEqual((fd,arg),(11,10))
            elif command==0x2402:
                hit('enable_'+lane);self.assertEqual(arg,256)
                if fd==10:
                    mapping[4096:4096+len(blob)]=blob;struct.pack_into('<Q',mapping,1024,len(blob))
            elif command==0x2401: hit('disable_'+lane)
            else: raise AssertionError('unreviewed ioctl')
        def map_ring(fd,length,**kw):
            hit('mmap');self.assertEqual((fd,length),(10,69632));self.assertIs(kw['trackfd'],False)
            if failure=='layout':struct.pack_into('<Q',mapping,1040,8192)
            return mapping
        def head(mm,token):
            head_reads[0]+=1;hit('head'+str(head_reads[0]))
            value=struct.unpack_from('<Q',mm,1024)[0]
            return value+8 if failure=='moving_head' and head_reads[0]==3 else value
        def bpf(fd):
            self.assertEqual(fd,10,'BPF query is tracepoint-only')
            bpf_reads[0]+=1;hit('bpf_pre' if bpf_reads[0]==1 else 'bpf_post')
        def read_count(fd,size):
            lane='anchor' if fd==10 else 'entry';hit('count_'+lane);self.assertEqual(size,24)
            count=(1 if failure=='incomplete_anchor' else 0 if failure=='zero_anchor' else 2) if fd==10 else entries
            if failure=='count_mismatch' and fd==11:count=entries+1
            if failure=='budget' and fd==11:count=256
            running=999_999_999 if failure=='scheduled_gap' else 1_000_000_000
            return struct.pack('<QQQ',count,1_000_000_000,running)
        def closing(fd):
            hit('close_'+('anchor' if fd==10 else 'entry'));closed.add(fd)
        def sleeping(seconds): hit('sleep');now[0]+=3_000_000_000 if failure=='overrun' else int(seconds*1e9)
        choices=iter(decisions if decisions is not None else [True]*5)
        def admit():
            value=next(choices)
            if isinstance(value,BaseException):raise value
            return value
        with contextlib.ExitStack() as stack:
            for obj,name,kw in [(m.perf,'check_abi',{}),(m.raw,'prepare_atomic',{'side_effect':atomic}),
                (m.perf,'native_call',{'side_effect':opening}),(m.perf,'query_bpf',{'side_effect':bpf}),
                (m.raw,'acquire_head',{'side_effect':head}),(m.mmap,'mmap',{'side_effect':map_ring}),
                (m.os,'sysconf',{'return_value':4096}),(m.os,'read',{'side_effect':read_count}),
                (m.os,'close',{'side_effect':closing}),(m.fcntl,'fcntl',{'side_effect':flags}),
                (m.fcntl,'ioctl',{'side_effect':ioctl}),(m.resource,'setrlimit',{}),
                (m.signal,'getsignal',{'side_effect':lambda sig: m.signal.SIG_IGN if failure=='sigint' or
                    (failure=='alarm_handler' and sig==m.signal.SIGALRM) else m.signal.SIG_DFL}),
                (m.signal,'pthread_sigmask',{'return_value':set()}),
                (m.signal,'getitimer',{'return_value':(0,0) if failure=='no_alarm' else (20,0) if failure=='long_alarm' else
                    (1,0) if failure=='short_alarm' else (8,1) if failure=='repeating_alarm' else (8,0)}),
                (m.time,'monotonic_ns',{'side_effect':lambda:now[0]}),(m.time,'sleep',{'side_effect':sleeping})]:
                stack.enter_context(patch.object(obj,name,**kw))
            deadline=now[0]+(9_000_000_000 if failure=='far_deadline' else 5_000_000_000)
            report=m.capture({}) if default else m.capture({},admit=admit,deadline_ns=deadline,**(capture_options or {}))
        return report,events,owned,closed,mapping,masks

    def test_explicit_config_target_and_fault_cleanup(self):
        self.assertIn('target', inspect.signature(self.m.capture).parameters)
        for failure in (None, 'open_entry', 'enable_entry', 'count_entry', 'unmap', 'interrupt:open_entry'):
            with self.subTest(failure=failure):
                report,events,owned,closed,*_=self.window(failure=failure,capture_options={'target':'vsync_rdma_config'})
                self.assertEqual(report['ok'],failure is None)
                self.assertEqual(set(owned),closed)
                for fd in owned:self.assertEqual(events.count('close_'+('anchor' if fd==10 else 'entry')),1)

    def test_dispatcher_target_fault_cleanup_and_label_binding(self):
        for failure in (None,'open_entry','enable_entry','count_entry','unmap','interrupt:open_entry'):
            with self.subTest(failure=failure):
                report,events,owned,closed,*_=self.window(failure=failure,capture_options={'target':'amdolby_vision_process'})
                self.assertEqual(report['ok'],failure is None)
                self.assertEqual(set(owned),closed)
                if failure is None:
                    self.assertEqual(report['samples'][1]['label'],'DV-PROCESS-ENTRY')
                else:self.assertEqual(report['samples'],[])
                for fd in owned:self.assertEqual(events.count('close_'+('anchor' if fd==10 else 'entry')),1)

    def test_setting_target_fault_cleanup_and_label_binding(self):
        for failure in (None,'open_entry','enable_entry','count_entry','unmap','interrupt:open_entry'):
            with self.subTest(failure=failure):
                report,events,owned,closed,*_=self.window(failure=failure,capture_options={'target':'amdv_update_setting'})
                self.assertEqual(report['ok'],failure is None)
                self.assertEqual(set(owned),closed)
                if failure is None:
                    self.assertEqual(report['samples'][1]['label'],'DV-SETTING-ENTRY')
                else:self.assertEqual(report['samples'],[])
                for fd in owned:self.assertEqual(events.count('close_'+('anchor' if fd==10 else 'entry')),1)

    def test_accepted_result_owner_presence_and_failure_gates(self):
        options = dict(target='update_stb_core_setting_flag', observation='accepted_result_presence')
        for count in (0, 1, 2):
            for failure in (None, 'outside_entries', 'zero_anchor', 'incomplete_anchor', 'open_entry',
                            'enable_entry', 'count_entry', 'scheduled_gap', 'count_mismatch',
                            'moving_head', 'unmap', 'interrupt:open_entry'):
                with self.subTest(count=count, failure=failure):
                    r, events, owned, closed, *_ = self.window(entries=count, failure=failure, capture_options=options)
                    self.assertEqual(r['ok'], failure in (None, 'outside_entries'), r)
                    self.assertEqual(set(owned), closed)
                    if r['ok']:
                        self.assertEqual((r['opened_fds'], r['closed_fds']), (2, 2))
                        self.assertEqual(r['contained_entries'], count if failure is None else 0)
                        self.assertEqual(r['observation'], 'entry_observed' if count and failure is None else 'inconclusive_no_contained_entry')
                        self.assertTrue(all(s['label'] in ('ENTER-VSYNC', 'AFTER-RDMA', 'DV-ACCEPT-ENTRY') for s in r['samples']))
                    else:
                        self.assertEqual(r['samples'], [])
                    for fd in owned:
                        self.assertEqual(events.count('close_'+('anchor' if fd == 10 else 'entry')), 1)
        for gate in range(5):
            r, events, owned, closed, *_ = self.window(decisions=[True]*gate+[False], capture_options=options)
            self.assertFalse(r['ok']); self.assertEqual(set(owned), closed)
            self.assertNotIn('enable_anchor', events)
        for mode in ('strict_window', 'control_presence', None, True):
            r, events, owned, *_ = self.window(capture_options=dict(target=options['target'], observation=mode))
            self.assertFalse(r['ok']); self.assertEqual(owned, []); self.assertNotIn('atomic', events)

    def test_presence_owner_accepts_valid_zero_and_multiple_not_legacy(self):
        self.assertIn('observation',inspect.signature(self.m.capture).parameters)
        for count in (0,1,2):
            r,events,owned,closed,*_=self.window(entries=count,capture_options=dict(target='amdv_control_path',observation='control_presence'))
            self.assertTrue(r['ok'],r);self.assertEqual(r['contained_entries'],count)
            self.assertEqual(set(owned),closed);self.assertEqual((r['opened_fds'],r['closed_fds']),(2,2))
            self.assertEqual(r['observation'],'entry_observed' if count else 'inconclusive_no_contained_entry')
            legacy,*_=self.window(entries=count);self.assertEqual(legacy['ok'],count==1)

    def test_presence_failures_remain_failures_with_no_samples(self):
        self.assertIn('observation',inspect.signature(self.m.capture).parameters)
        for count in (0,2):
            for failure in ('open_entry','enable_entry','count_entry','scheduled_gap','count_mismatch','moving_head','unmap','interrupt:open_entry'):
                with self.subTest(count=count,failure=failure):
                    r,events,owned,closed,*_=self.window(entries=count,failure=failure,capture_options=dict(target='amdv_control_path',observation='control_presence'))
                    self.assertFalse(r['ok']);self.assertEqual(r['samples'],[]);self.assertEqual(set(owned),closed)
                    self.assertNotIn('PRIVATE_SENTINEL',json.dumps(r))
                    for fd in owned:self.assertEqual(events.count('close_'+('anchor' if fd==10 else 'entry')),1)

    def test_presence_requires_usable_anchor_coverage(self):
        for count in (0,1,2):
            for failure in ('zero_anchor','incomplete_anchor'):
                r,events,owned,closed,*_=self.window(entries=count,failure=failure,capture_options=dict(target='amdv_control_path',observation='control_presence'))
                self.assertFalse(r['ok']);self.assertEqual(r['samples'],[]);self.assertEqual(set(owned),closed)
            r,*_=self.window(entries=count,failure='outside_entries',capture_options=dict(target='amdv_control_path',observation='control_presence'))
            self.assertTrue(r['ok'],r);self.assertEqual(r['contained_entries'],0);self.assertEqual(r['outside_entries'],count)
            self.assertEqual(r['observation'],'inconclusive_no_contained_entry')

    def test_invalid_presence_mode_rejects_before_resources(self):
        self.assertIn('observation',inspect.signature(self.m.capture).parameters)
        for options in (dict(target='amdv_control_path'),dict(observation='control_presence'),
                        dict(target='amdv_control_path',observation=True),dict(target='amdv_control_path',observation='bad')):
            r,events,owned,*_=self.window(capture_options=options)
            self.assertFalse(r['ok']);self.assertEqual(owned,[]);self.assertNotIn('atomic',events)

    def test_unapproved_names_rejected_before_resources(self):
        self.assertIn('target', inspect.signature(self.m.capture).parameters)
        for target in (None,True,b'vsync_rdma_config','vsync_rdma_config+4','vsync_rdma_config\x00x',
                       'vsync_rdma_config.isra.0','amdolby_vision_proc','amdv_process',
                       'amdolby_vision_process+4','amdolby_vision_process.isra.0','PRIVATE_SENTINEL','0xffffff0123456789'):
            with self.subTest(target=target):
                report,events,owned,*_=self.window(capture_options={'target':target})
                self.assertFalse(report['ok']);self.assertEqual(owned,[]);self.assertNotIn('atomic',events)
                self.assertNotIn('PRIVATE_SENTINEL',json.dumps(report))

    def test_default_disarmed_and_interrupt_policy(self):
        for default,failure in [(True,None),(False,'sigint'),(False,'far_deadline'),(False,'stale_atomic')]:
            with self.subTest(default=default,failure=failure):
                report,events,owned,*_=self.window(default=default,failure=failure)
                self.assertFalse(report['ok']);self.assertEqual(owned,[])
                self.assertFalse(any(e.startswith('enable_') for e in events))

    def test_missing_or_unsafe_alarm_blocks_resources(self):
        for failure in ('no_alarm','alarm_handler','long_alarm','short_alarm','repeating_alarm'):
            with self.subTest(failure=failure):
                report,events,owned,*_=self.window(failure=failure)
                self.assertFalse(report['ok']);self.assertEqual(owned,[]);self.assertNotIn('atomic',events)

    def test_actual_blocked_signals_rejected_in_child(self):
        program = r'''
import ctypes, runpy, signal
from unittest.mock import patch
ns = runpy.run_path('tests/test_device_perf_probe.py')
t = ns['ProbeOwnerTests'](); t.setUp()
real_mask = signal.pthread_sigmask
real_capture = t.m.capture

def capture(*args, **kwargs):
    with patch.object(signal, 'pthread_sigmask', real_mask):
        return real_capture(*args, **kwargs)

for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP, signal.SIGALRM):
    old = real_mask(signal.SIG_BLOCK, {sig})
    try:
        with patch.object(t.m, 'capture', capture), patch.object(ctypes, 'CDLL', side_effect=AssertionError('native forbidden')):
            report, events, owned, *_ = t.window()
        assert not report['ok'] and not owned and 'atomic' not in events, (sig, report, events)
        assert sig in real_mask(signal.SIG_BLOCK, set()), 'must reject, not unblock'
    finally:
        real_mask(signal.SIG_SETMASK, old)
print('four actual blocked masks rejected before resources; masks restored')
'''
        result = subprocess.run([sys.executable, '-B', '-c', program], cwd=SOURCE.parents[1],
                                capture_output=True, text=True, timeout=3)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_late_acquisition_stops_further_setup(self):
        for failure,forbidden in [('late:open_anchor','id_anchor'),('late:id_anchor','mmap'),
                                  ('late:open_entry','id_entry'),('late:id_entry','route')]:
            with self.subTest(failure=failure):
                report,events,owned,closed,*_=self.window(failure=failure)
                self.assertFalse(report['ok']);self.assertEqual(set(owned),closed)
                self.assertNotIn(forbidden,events);self.assertNotIn('enable_entry',events)

    def test_exact_success_and_resource_order(self):
        report,events,owned,closed,mapping,masks=self.window()
        self.assertTrue(report['ok'],report);self.assertEqual(owned,[10,11]);self.assertEqual(closed,{10,11})
        self.assertTrue(mapping.closed);self.assertEqual(report['opened_fds'],2);self.assertEqual(report['closed_fds'],2)
        self.assertEqual(report['counts'],{'anchor':2,'entry':1});self.assertEqual(len(report['splits']),1)
        for before,after in [('mmap','open_entry'),('head1','open_entry'),('enable_entry','enable_anchor'),
                ('disable_anchor','disable_entry'),('close_entry','head2'),('close_entry','unmap'),('unmap','close_anchor')]:
            self.assertLess(events.index(before),events.index(after),(before,after,events))
        self.assertEqual([f[4] for f in masks],[66692,65668])
        self.assertEqual(events.count('open_anchor'),1);self.assertEqual(events.count('open_entry'),1)
        self.assertEqual(report['cleanup_errors'],[])
        self.assertNotIn('12345',json.dumps(report))

    def test_admission_before_each_mutation_and_strict_values(self):
        for gate,opened in [(0,0),(1,0),(2,1),(3,2),(4,2)]:
            for value in (False,1,None,'PRIVATE_SENTINEL',KeyboardInterrupt('PRIVATE_SENTINEL')):
                with self.subTest(gate=gate,value=type(value).__name__):
                    report,events,owned,closed,*_=self.window(decisions=[True]*gate+[value])
                    self.assertFalse(report['ok']);self.assertEqual(len(owned),opened)
                    self.assertEqual(set(owned),closed);self.assertNotIn('PRIVATE_SENTINEL',json.dumps(report))
                    if gate<4:self.assertNotIn('enable_entry',events)
                    self.assertNotIn('enable_anchor',events)

    def test_failures_attempt_every_owned_cleanup_once(self):
        stages=['atomic','open_anchor','flags_anchor','id_anchor','bpf_pre','mmap','head1',
                'open_entry','flags_entry','id_entry','route','enable_entry','enable_anchor','sleep',
                'disable_anchor','disable_entry','count_anchor','count_entry','bpf_post',
                'close_entry','head2','copy','head3','unmap','close_anchor']
        for stage in stages:
            for prefix in ('','interrupt:'):
                with self.subTest(stage=stage,prefix=prefix):
                    report,events,owned,closed,mapping,_=self.window(failure=prefix+stage)
                    self.assertFalse(report['ok'],(stage,report));self.assertNotIn('PRIVATE_SENTINEL',json.dumps(report))
                    self.assertEqual(report['samples'],[])
                    for fd in owned:
                        name='close_'+('anchor' if fd==10 else 'entry')
                        self.assertEqual(events.count(name),1,(stage,events))
                    if 11 in owned:self.assertLess(events.index('close_entry'),events.index('close_anchor'))

    def test_bad_layout_counts_ids_head_and_overrun(self):
        for failure in ('layout','duplicate_id','count_mismatch','budget','scheduled_gap','moving_head','overrun'):
            with self.subTest(failure=failure):
                report,events,owned,closed,mapping,_=self.window(failure=failure)
                self.assertFalse(report['ok'],report);self.assertEqual(set(owned),closed)
                self.assertTrue(mapping.closed);self.assertEqual(report['samples'],[])
                if failure in ('layout','duplicate_id'):self.assertNotIn('enable_entry',events)


if __name__ == '__main__':
    unittest.main()
