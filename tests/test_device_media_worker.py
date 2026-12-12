# SPDX-License-Identifier: GPL-2.0-only OR MIT
"""Owned metadata-worker tests; fake subprocess, no target or network access."""
import importlib.util
from pathlib import Path
import subprocess
import stat
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

SOURCE=Path(__file__).resolve().parents[1]/'tools/device_media.py'


class WorkerTests(unittest.TestCase):
    def setUp(self):
        spec=importlib.util.spec_from_file_location('media_worker_test',SOURCE)
        self.m=importlib.util.module_from_spec(spec);spec.loader.exec_module(self.m)
        self.assertTrue(hasattr(self.m,'run_worker'),'worker missing')

    def test_target_and_mount_drift_stop_before_lookup(self):
        expected=dict(mountpoint='/storage/knuth',filesystem='nfs4',device='0:45',options=['rw','soft'])
        raw=b'1 0 0:1 / / rw - tmpfs tmpfs rw\n2 1 0:45 / /storage/knuth rw - nfs4 ignored rw,soft\n'
        info=SimpleNamespace(st_mode=stat.S_IFREG,st_size=42,st_dev=45,st_ino=1,st_mtime_ns=2)
        with patch.object(self.m,'SELECTED_PATH','~/knuth/clip.mkv'),patch.object(self.m,'EXPECTED_TARGET','/storage/knuth/clip.mkv'), \
             patch.object(self.m,'EXPECTED_MOUNT',expected),patch.dict(self.m.os.environ,{'HOME':'/storage'}), \
             patch.object(self.m.meta,'read_bytes',return_value=raw),patch.object(self.m,'open_mount_root',return_value=42) as opened, \
             patch.object(self.m,'open_beneath',return_value=43),patch.object(self.m.os,'fstat',return_value=info), \
             patch.object(self.m,'check_device'),patch.object(self.m.os,'close') as closed:
            self.assertEqual(self.m.stat_selected()['status'],'regular')
            self.assertEqual([c.args[0] for c in closed.call_args_list],[43,42]);opened.assert_called_once()
            opened.reset_mock();expected['device']='0:46'
            with self.assertRaises(ValueError):self.m.stat_selected()
            opened.assert_not_called()
            with patch.object(self.m,'EXPECTED_TARGET','/different'),self.assertRaises(ValueError):self.m.stat_selected()
            opened.assert_not_called()

    def test_openat2_fixed_abi_and_no_fallback(self):
        call=Mock(return_value=55)
        with patch.object(self.m.platform,'machine',return_value='aarch64'), \
             patch.object(self.m.os,'O_PATH',0x200000,create=True),patch.object(self.m.os,'O_CLOEXEC',0x80000), \
             patch.object(self.m.ctypes,'CDLL',return_value=SimpleNamespace(syscall=call)):
            self.assertEqual(self.m.open_beneath(42,'tv/clip.mkv'),55)
            args=call.call_args.args
            self.assertEqual(args[:3],(437,42,b'tv/clip.mkv'));self.assertEqual(args[-1],24)
            self.assertEqual(list(args[3]._obj),[0x280000,0,15])
            call.return_value=-1
            with patch.object(self.m.ctypes,'get_errno',return_value=18),self.assertRaises(OSError) as error:
                self.m.open_beneath(42,'tv/referral/clip.mkv')
            self.assertEqual(error.exception.errno,18);self.assertEqual(call.call_count,2)
            for relative in ('','../file','/file','a//file','a\0file'):
                with self.assertRaises(ValueError):self.m.open_beneath(42,relative)
            self.assertEqual(call.call_count,2)
        with patch.object(self.m.platform,'machine',return_value='wrong'),self.assertRaises(ValueError):
            self.m.open_beneath(42,'file')

    def test_openat2_remains_metadata_only(self):
        with patch.object(self.m.ctypes,'CDLL') as load,self.assertRaises(TypeError):
            self.m.open_beneath(42,'file',read_contents=True)
        load.assert_not_called()

    def test_mount_root_parent_close_error_closes_child_without_retry(self):
        root=dict(mountpoint='/',filesystem='tmpfs',device='0:1',options=[])
        with patch.object(self.m.os,'O_PATH',0x200000,create=True),patch.object(self.m.os,'open',side_effect=[41,42]), \
             patch.object(self.m.os,'fstat'),patch.object(self.m,'check_device'), \
             patch.object(self.m.os,'close',side_effect=[OSError('fixture'),None]) as close:
            with self.assertRaises(OSError):self.m.open_mount_root('/fixture',[root])
            self.assertEqual([c.args[0] for c in close.call_args_list],[41,42])

    def test_mount_root_path_handles_no_directory_flag(self):
        root=dict(mountpoint='/',filesystem='tmpfs',device='0:1',options=[])
        mount=dict(mountpoint='/storage/knuth',filesystem='nfs4',device='0:45',options=['soft'])
        with patch.object(self.m,'EXPECTED_MOUNT',mount),patch.object(self.m.os,'O_PATH',0x200000,create=True), \
             patch.object(self.m.os,'open',side_effect=[10,11,12]) as opened,patch.object(self.m.os,'close') as closed, \
             patch.object(self.m.os,'fstat',return_value=SimpleNamespace(st_mode=stat.S_IFDIR)),patch.object(self.m,'check_device'):
            self.assertEqual(self.m.open_mount_root('/storage/knuth',[root,mount]),12)
            self.assertEqual([c.args[0] for c in closed.call_args_list],[10,11])
            for call in opened.call_args_list:self.assertFalse(call.args[1] & self.m.os.O_DIRECTORY)

    def test_mount_root_slash_never_opens_empty_component(self):
        root=dict(mountpoint='/',filesystem='tmpfs',device='0:1',options=[])
        with patch.object(self.m.os,'O_PATH',0x200000,create=True),patch.object(self.m.os,'open',return_value=42) as opened, \
             patch.object(self.m.os,'fstat'),patch.object(self.m,'check_device'),patch.object(self.m.os,'close'):
            self.assertEqual(self.m.open_mount_root('/',[root]),42)
            opened.assert_called_once_with('/',self.m.os.O_PATH|self.m.os.O_CLOEXEC)

    def test_boot_drift_before_worker_start(self):
        with patch.object(self.m.meta,'read_bytes',return_value=b'changed'), \
             patch.object(self.m,'run_worker',return_value=dict(status='observed',worker_reaped=True,result={'status':'regular'})) as run, \
             patch.object(self.m.meta,'emit'),self.assertRaises(ValueError):
            self.m.discover_stat()
        run.assert_not_called()

    def test_success_fixed_command_and_owned_process(self):
        proc=Mock(pid=42,returncode=0);proc.communicate.return_value=(b'{"status":"regular","size":42}',None)
        with patch.object(self.m,'WORKER_SOURCE','fixture'),patch.object(self.m.subprocess,'Popen',return_value=proc) as popen:
            result=self.m.run_worker()
        self.assertTrue(result['worker_reaped']);self.assertEqual(result['result']['size'],42)
        self.assertEqual(popen.call_args.args[0],[self.m.sys.executable,'-I','-S','-B','-'])
        proc.kill.assert_not_called();proc.communicate.assert_called_once_with(input=b'fixture',timeout=15)

    def test_timeout_kills_only_owned_worker_and_reports_reap(self):
        for reaped in (True,False):
            proc=Mock(pid=42,returncode=-9 if reaped else None)
            proc.communicate.side_effect=[subprocess.TimeoutExpired('fixture',15), (b'',None) if reaped else subprocess.TimeoutExpired('fixture',2)]
            with patch.object(self.m,'WORKER_SOURCE','fixture'),patch.object(self.m.subprocess,'Popen',return_value=proc):
                result=self.m.run_worker()
            proc.kill.assert_called_once_with();self.assertEqual(result['worker_reaped'],reaped)
            self.assertEqual(result['status'],'timed-out');self.assertEqual(proc.communicate.call_args.kwargs,{'timeout':2})

    def test_signal_cleanup_and_bad_output_fail_closed(self):
        for error in (KeyboardInterrupt(),ValueError('fixture')):
            proc=Mock(pid=42,returncode=-9);proc.communicate.side_effect=[error,(b'',None)]
            with patch.object(self.m,'WORKER_SOURCE','fixture'),patch.object(self.m.subprocess,'Popen',return_value=proc),self.assertRaises(type(error)):
                self.m.run_worker()
            proc.kill.assert_called_once_with()
        for data in (b'not JSON',b'x'*32769):
            proc=Mock(pid=42,returncode=0);proc.communicate.return_value=(data,None)
            with patch.object(self.m,'WORKER_SOURCE','fixture'),patch.object(self.m.subprocess,'Popen',return_value=proc),self.assertRaises(ValueError):self.m.run_worker()


if __name__=='__main__':unittest.main()
