# SPDX-License-Identifier: GPL-2.0-only OR MIT
"""Synthetic mount records and local temporary paths only; no device/network I/O."""
import importlib.util
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

SOURCE=Path(__file__).resolve().parents[1]/'tools/device_media.py'


class MediaLocationTests(unittest.TestCase):
    def setUp(self):
        self.assertTrue(SOURCE.exists(),'media location helper missing')
        spec=importlib.util.spec_from_file_location('media_test',SOURCE)
        self.m=importlib.util.module_from_spec(spec);spec.loader.exec_module(self.m)

    def test_mount_parser_and_component_prefix(self):
        raw=b'1 0 0:1 / / rw - tmpfs tmpfs rw\n2 1 0:2 / /storage/knuth rw shared:1 - nfs4 private:/share rw,vers=4.1,hard,timeo=600,retrans=2,password=secret\n3 1 0:3 / /space\\040name rw - ext4 /dev/a rw\n'
        mounts=self.m.parse_mountinfo(raw)
        self.assertEqual(self.m.mount_for('/storage/knuth/movie',mounts)['filesystem'],'nfs4')
        self.assertEqual(self.m.mount_for('/storage/knuth-other',mounts)['filesystem'],'tmpfs')
        self.assertEqual(mounts[2]['mountpoint'],'/space name')
        self.assertNotIn('secret',repr(mounts));self.assertNotIn('private:',repr(mounts))
        self.assertEqual(self.m.unescape('/a\\134040b'),'/a\\040b')
        for bad in (b'bad',b'1 0 0:1 / / rw - tmpfs tmpfs rw\n'*4097,b'x'*1048577):
            with self.assertRaises(ValueError):self.m.parse_mountinfo(bad)

    def test_selected_path_expansion_is_lexical_and_strict(self):
        self.assertEqual(self.m.expand_selected('~/knuth/tv/clip.mkv','/storage'),'/storage/knuth/tv/clip.mkv')
        for selected,home in [('~other/file','/storage'),('~/../file','/storage'),('~/knuth/file','relative'),('~/knuth/file','//storage'),('~/knuth//file','/storage')]:
            with self.assertRaises(ValueError):self.m.expand_selected(selected,home)

    def test_local_stat_and_symlink_not_followed(self):
        with tempfile.TemporaryDirectory() as td:
            base=Path(td).resolve();movie=base/'clip.mkv';movie.write_bytes(b'fixture')
            rootinfo=os.stat('/')
            root=dict(mountpoint='/',filesystem='tmpfs',device=f'{os.major(rootinfo.st_dev)}:{os.minor(rootinfo.st_dev)}',options=[])
            info=os.stat(base)
            local=dict(mountpoint=str(base),filesystem='tmpfs',device=f'{os.major(info.st_dev)}:{os.minor(info.st_dev)}',options=[])
            # Prefixes may cross host volumes; test walker with only device matching mocked.
            with patch.object(self.m,'check_device'):
                result=self.m.inspect_local(str(movie),[root,local])
                self.assertEqual(result['status'],'regular');self.assertEqual(result['size'],7)
                link=base/'alias';link.symlink_to('/mnt/fixture')
                result=self.m.inspect_local(str(link/'clip.mkv'),[root,local])
                self.assertEqual(result['status'],'symlink')
                self.assertEqual(result['candidate_target'],'/mnt/fixture/clip.mkv')

    def test_network_boundary_never_statted(self):
        mounts=[dict(mountpoint='/',filesystem='nfs4',device='0:2',options=['hard'])]
        with patch.object(self.m.os,'stat') as stated,patch.object(self.m.os,'open') as opened:
            result=self.m.inspect_local('/storage/knuth/clip.mkv',mounts)
        self.assertEqual(result['status'],'mount-boundary');stated.assert_not_called();opened.assert_not_called()

    def test_mount_whitespace_is_kernel_ascii_not_unicode(self):
        raw=('1 0 0:1 / / rw - tmpfs tmpfs rw\n'
             '2 1 0:2 /export\u00a0/decoy /storage/remote rw - nfs4 private:/share rw\n').encode()
        mounts=self.m.parse_mountinfo(raw)
        self.assertEqual(self.m.mount_for('/storage/remote/clip.mkv',mounts)['filesystem'],'nfs4')
        raw=raw.replace('/export\u00a0/decoy'.encode(),'/export\u0085/decoy'.encode())
        self.assertEqual(self.m.parse_mountinfo(raw)[1]['mountpoint'],'/storage/remote')

    def test_own_pid_path_does_not_follow_proc_self(self):
        raw=b'1 0 0:1 / / rw - tmpfs tmpfs rw\n'
        with patch.object(self.m,'SELECTED_PATH','~/knuth/clip.mkv'),patch.dict(os.environ,{'HOME':'/storage'}), \
             patch.object(self.m.os,'getpid',return_value=4242), \
             patch.object(self.m.meta,'read_bytes',return_value=raw) as read, \
             patch.object(self.m,'inspect_local',return_value={'status':'fixture'}),patch.object(self.m.meta,'emit'):
            self.m.discover()
        self.assertEqual([call.args for call in read.call_args_list],[('/proc/4242/mountinfo',1048576)]*2)

    def test_mount_source_drift_not_hidden_by_sanitizing(self):
        first=b'1 0 0:1 / / rw - tmpfs first rw\n'
        after=b'1 0 0:1 / / rw - tmpfs changed rw\n'
        with patch.object(self.m,'SELECTED_PATH','~/knuth/clip.mkv'),patch.dict(os.environ,{'HOME':'/storage'}), \
             patch.object(self.m.meta,'read_bytes',side_effect=[first,after]), \
             patch.object(self.m,'inspect_local',return_value={'status':'fixture'}), \
             patch.object(self.m.meta,'emit'),self.assertRaises(ValueError):
            self.m.discover()

    def test_duplicate_mountpoint_and_device_drift_refused(self):
        row=dict(mountpoint='/',filesystem='ext4',device='1:2',options=[])
        with self.assertRaises(ValueError):self.m.mount_for('/storage',[row,row])
        with self.assertRaises(ValueError):self.m.check_device(os.stat('/'),dict(device='999:999'))


if __name__=='__main__':unittest.main()
