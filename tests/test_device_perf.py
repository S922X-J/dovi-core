# SPDX-License-Identifier: GPL-2.0-only OR MIT
"""Offline perf collector tests. Native calls are always replaced; no perf open."""
import contextlib
import errno
import importlib.util
import inspect
import io
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

SOURCE = Path(__file__).resolve().parents[1] / 'tools/device_perf.py'


class PerfTests(unittest.TestCase):
    def setUp(self):
        self.assertTrue(SOURCE.exists(), 'count-only collector missing')
        spec = importlib.util.spec_from_file_location('device_perf_test', SOURCE)
        self.m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.m)

    def test_attribute_bytes_and_syscall_boundary(self):
        with patch.object(self.m, 'native_call', return_value=42) as call:
            self.assertEqual(self.m.open_event(1562, 3), 42)
        args = call.call_args.args
        self.assertEqual(args[0], 241)
        self.assertEqual([x.value for x in args[2:]], [-1, 3, -1, 8])
        raw = self.m.ctypes.string_at(args[1], 64)
        self.assertEqual(struct.unpack('<IIQQQQQIIQ', raw), (2,64,1562,0,0,3,1,0,0,0))

    def test_native_errno_and_abi_fail_closed(self):
        library = Mock()
        library.syscall.return_value = -1
        with patch.object(self.m.ctypes, 'CDLL', return_value=library), \
             patch.object(self.m.ctypes, 'get_errno', return_value=errno.EPERM):
            with self.assertRaises(PermissionError):
                self.m.native_call(241)
        with patch.object(self.m.sys, 'platform', 'darwin'):
            with self.assertRaises(ValueError):
                self.m.check_abi()

    def test_exact_24_byte_count_record(self):
        self.assertEqual(self.m.decode_count(struct.pack('<QQQ', 123, 100, 99)),
                         dict(count=123, time_enabled_ns=100, time_running_ns=99))
        for raw in (b'', bytes(23), bytes(25), struct.pack('<QQQ', 0,0,0),
                    struct.pack('<QQQ', 0,3,4), struct.pack('<QQQ', 0,11_000_000_000,1)):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                self.m.decode_count(raw)

    def run_window(self, *, fail_open=None, fail_ioctl=None, bpf=0, short=False, close_error=False,
                   interrupt=False):
        opened=[];closed=[];calls=[];released=set()
        def opening(event, cpu):
            if interrupt and cpu == 3: raise KeyboardInterrupt('fixture')
            if cpu == fail_open: raise OSError(errno.ENOMEM, 'fixture')
            fd=10+cpu;opened.append(fd);return fd
        def ioctl(fd, command, arg=0, mutate=False):
            calls.append((fd,command))
            if command == fail_ioctl: raise OSError(errno.EIO, 'fixture')
            if command == 0xc008240a:
                arg[:] = struct.pack('<II',0,bpf)
            return 0
        def closing(fd):
            closed.append(fd)
            if close_error and fd==12: raise OSError(errno.EINTR, 'fixture')
            released.add(fd)
        def flags(fd, command):
            if fd in released: raise OSError(errno.EBADF,'closed')
            return 1
        with patch.object(self.m, 'open_event', side_effect=opening), \
             patch.object(self.m.fcntl, 'ioctl', side_effect=ioctl), \
             patch.object(self.m.fcntl, 'fcntl', side_effect=flags), \
             patch.object(self.m.os, 'read', return_value=bytes(3) if short else struct.pack('<QQQ',120,1_000_000_000,1_000_000_000)), \
             patch.object(self.m.os, 'close', side_effect=closing), \
             patch.object(self.m.time, 'sleep'):
            report=self.m.count_window()
        return report,opened,closed,calls

    def test_count_window_closes_all_fds_and_never_groups(self):
        report,opened,closed,calls=self.run_window()
        self.assertEqual(opened, list(range(10,16)))
        self.assertCountEqual(closed,opened)
        self.assertTrue(report['ok'])
        self.assertEqual(len(report['samples']),6)
        self.assertEqual(report['closed_fds'],6)
        self.assertEqual(sum(cmd==0x2400 for _,cmd in calls),6)
        self.assertEqual(sum(cmd==0x2401 for _,cmd in calls),6)
        self.assertEqual(sum(cmd==0xc008240a for _,cmd in calls),12)

    def test_partial_open_enable_query_and_read_failures_close_every_owner(self):
        for options in (dict(fail_open=3),dict(fail_ioctl=0x2400),dict(fail_ioctl=0x2401),
                        dict(fail_ioctl=0xc008240a),dict(bpf=1),dict(short=True)):
            with self.subTest(options=options):
                report,opened,closed,_=self.run_window(**options)
                self.assertFalse(report['ok'])
                self.assertCountEqual(closed,opened)
                self.assertEqual(report['closed_fds'],len(opened))

    def test_interrupt_is_failure_and_closes_partial_owner_set(self):
        report,opened,closed,_=self.run_window(interrupt=True)
        self.assertFalse(report['ok'])
        self.assertEqual(report['error']['type'],'KeyboardInterrupt')
        self.assertCountEqual(closed,opened)
        self.assertEqual(report['closed_fds'],3)

    def test_close_failure_not_retried_or_reported_restored(self):
        report,opened,closed,_=self.run_window(close_error=True)
        self.assertFalse(report['ok'])
        self.assertEqual(closed.count(12),1)
        self.assertCountEqual(closed,opened)
        self.assertEqual(report['closed_fds'],5)
        self.assertTrue(report['close_errors'])

    def test_memory_gate_uses_bounded_vmstat_not_meminfo(self):
        with patch.object(self.m.meta,'read_bytes',return_value=b'nr_free_pages 100000\nother 1\n') as read, \
             patch.object(self.m.os,'sysconf',return_value=4096):
            self.assertEqual(self.m.free_memory()['free_bytes'],409600000)
            read.assert_called_once_with('/proc/vmstat',16384)
        for raw in (b'nr_free_pages 1\n',b'nr_free_pages -1\n',b'nr_free_pages 100000\nnr_free_pages 100000\n',b'other 1\n'):
            with patch.object(self.m.meta,'read_bytes',return_value=raw), \
                 patch.object(self.m.os,'sysconf',return_value=4096), self.assertRaises(ValueError):
                self.m.free_memory()

    def run_main(self, *, drift=False, changed_end=False, sampling=False):
        expected=dict(boot_id='boot', controls={'fixture':'baseline'})
        controls=[{'fixture':'wrong' if drift else 'baseline'},
                  {'fixture':'changed' if changed_end else 'baseline'}]
        out=io.StringIO()
        with patch.object(self.m,'check_abi'),patch.object(self.m,'capture_controls',side_effect=controls), \
             patch.object(self.m,'free_memory',return_value={'free_bytes':1<<30}), \
             patch.object(self.m.meta,'boot_id',return_value='boot'), \
             patch.object(self.m.meta,'identity',return_value={'reference':True}), \
             patch.object(self.m.meta,'text',return_value=''), \
             patch.object(self.m,'count_window',return_value={'ok':True,'closed_fds':6}) as window, \
             patch.object(self.m.signal,'signal'),patch.object(self.m.signal,'alarm'), \
             contextlib.redirect_stdout(out):
            status=self.m.main(expected, sample_window=window) if sampling else self.m.main(expected)
        return status,[json.loads(line) for line in out.getvalue().splitlines()],window

    def test_drift_stops_before_perf_open_and_end_drift_fails(self):
        status,rows,window=self.run_main(drift=True)
        self.assertEqual(status,1);window.assert_not_called()
        status,rows,window=self.run_main(changed_end=True)
        self.assertEqual(status,1);window.assert_called_once()
        self.assertFalse(rows[-1]['same_controls'])
        status,rows,window=self.run_main()
        self.assertEqual(status,0)
        self.assertTrue(rows[-1]['same_controls'] and rows[-1]['same_boot'])

    def test_sampling_reuses_frame_without_count_status(self):
        self.assertIn('sample_window', inspect.signature(self.m.main).parameters)
        status,rows,window=self.run_main(sampling=True)
        self.assertEqual(status,0)
        window.assert_called_once()
        self.assertEqual(next(r['kind'] for r in rows if r['kind'].startswith('perf_')),'perf_samples')
        self.assertEqual(rows[-1]['status'],'bounded_sample_pass')

    def test_unattended_alarm_terminates_owner_and_closes_descriptor(self):
        # POSIX owner-death check, not a live perf/kernel-drain proof.
        r,w=os.pipe()
        code='import os,signal,time; signal.signal(signal.SIGALRM,signal.SIG_DFL); signal.setitimer(signal.ITIMER_REAL,.05); time.sleep(30)'
        child=subprocess.Popen([sys.executable,'-I','-S','-c',code],pass_fds=(w,),stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        os.close(w)
        try:
            self.assertEqual(child.wait(timeout=3),-self.m.signal.SIGALRM)
            self.assertEqual(os.read(r,1),b'')
        finally:
            os.close(r)
            if child.poll() is None: child.kill();child.wait()


if __name__=='__main__':
    unittest.main()
