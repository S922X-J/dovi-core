# SPDX-License-Identifier: GPL-2.0-only OR MIT
"""Synthetic XML/local fixtures only; no Kodi, device or network calls."""
import importlib.util
import os
from pathlib import Path
import tempfile
import stat
from types import SimpleNamespace
import unittest
from unittest.mock import patch

SOURCE = Path(__file__).resolve().parents[1] / 'tools/device_kodi_config.py'


class ConfigTests(unittest.TestCase):
    def setUp(self):
        self.assertTrue(SOURCE.exists(), 'configuration helper missing')
        spec = importlib.util.spec_from_file_location('config_test', SOURCE)
        self.m = importlib.util.module_from_spec(spec); spec.loader.exec_module(self.m)

    def test_filtered_xml_no_values_or_defaults(self):
        value = self.m.summarize(b'<advancedsettings><videodatabase><password>private-value</password></videodatabase><pathsubstitution><substitute><from>private-path</from><to>private-other</to></substitute></pathsubstitution></advancedsettings>', 'advancedsettings')
        self.assertEqual(value, dict(pathsubstitution_sections=1, substitution_entries=1))
        self.assertNotIn('private', repr(value))
        value = self.m.summarize(b'<profiles><profile><name>private-name</name><directory>special://masterprofile/</directory></profile><profile/></profiles>', 'profiles')
        self.assertEqual(value, dict(profile_entries=2, master_directory_literal_entries=1))
        self.assertEqual(self.m.summarize(b'<advancedsettings/>', 'advancedsettings')['pathsubstitution_sections'], 0)

    def test_xml_bounds_entities_encoding_and_payload_free_errors(self):
        for raw in (b'<profiles><profile xmlns="private-value"/></profiles>', b'<wrong>private-value</wrong>', b'<profiles>', b'<!DOCTYPE profiles [<!ENTITY x "private-value">]><profiles>&x;</profiles>',
                    '<profiles/>'.encode('utf-16'), b'<profiles>' + b'<profile/>' * 513 + b'</profiles>', b'<profiles>' + b'<a>'*33 + b'</a>'*33 + b'</profiles>'):
            with self.subTest(raw_length=len(raw)):
                with self.assertRaises(ValueError) as error:
                    self.m.summarize(raw, 'profiles')
                self.assertNotIn('private-value', str(error.exception))

    def test_nonlocal_gate_precedes_open_and_root_closes_on_failure(self):
        mount = dict(mountpoint='/fixture', filesystem='nfs4', device='0:2')
        with patch.object(self.m.media, 'mount_for', return_value=mount), patch.object(self.m.media, 'open_mount_root') as root:
            with self.assertRaises(ValueError): self.m.local_open('/fixture/file', [])
            root.assert_not_called()
        mount['filesystem'] = 'tmpfs'
        proc = dict(mountpoint='/proc', filesystem='proc', device='0:3')
        with patch.object(self.m.os, 'O_NOATIME', 0x40000, create=True), patch.object(self.m.media, 'mount_for', side_effect=[mount, proc]), patch.object(self.m.media, 'open_mount_root', return_value=41), \
             patch.object(self.m.media, 'open_beneath', side_effect=OSError('fixture')) as beneath, patch.object(self.m.os, 'close') as close:
            with self.assertRaises(OSError): self.m.local_open('/fixture/file', [])
            beneath.assert_called_once_with(41, 'file')
            close.assert_called_once_with(41)

    def test_type_pin_precedes_any_content_open(self):
        local = dict(mountpoint='/fixture', filesystem='tmpfs', device='0:2')
        proc = dict(mountpoint='/proc', filesystem='proc', device='0:3')
        for mode in (stat.S_IFCHR, stat.S_IFBLK, stat.S_IFIFO, stat.S_IFLNK, stat.S_IFDIR):
            with patch.object(self.m.os,'O_NOATIME',0x40000,create=True), patch.object(self.m.media,'mount_for',side_effect=[local,proc]), patch.object(self.m.media,'open_mount_root',return_value=41), \
                 patch.object(self.m.media,'open_beneath',return_value=42), patch.object(self.m.media,'check_device'), \
                 patch.object(self.m.os,'fstat',return_value=SimpleNamespace(st_mode=mode)), patch.object(self.m.os,'close') as close, \
                 patch.object(self.m.os,'open') as opened, patch.object(self.m.meta,'open_path') as proc_open:
                with self.assertRaises(ValueError): self.m.local_open('/fixture/file',[])
                opened.assert_not_called(); proc_open.assert_not_called()
                self.assertCountEqual([c.args[0] for c in close.call_args_list],[41,42])

    def test_reopen_only_held_fd_and_match_inode(self):
        local = dict(mountpoint='/fixture',filesystem='tmpfs',device='0:2')
        proc = dict(mountpoint='/proc',filesystem='proc',device='0:3')
        info = SimpleNamespace(st_dev=2,st_ino=7,st_mode=stat.S_IFREG,st_size=10,st_mtime_ns=1,st_ctime_ns=1)
        proc_info = SimpleNamespace(st_dev=3,st_mode=stat.S_IFDIR)
        for drift in (False,True):
            after = SimpleNamespace(**vars(info)); after.st_ino += drift
            with patch.object(self.m.media,'mount_for',side_effect=[local,proc,proc]),patch.object(self.m.media,'open_mount_root',return_value=41), \
                 patch.object(self.m.media,'open_beneath',side_effect=[42,44]) as beneath,patch.object(self.m.media,'check_device'), \
                 patch.object(self.m.os,'O_NOATIME',0x40000,create=True),patch.object(self.m.os,'getpid',return_value=999), \
                 patch.object(self.m.os,'fstat',side_effect=[info,proc_info,proc_info,after]), \
                 patch.object(self.m.os,'readlink',return_value='999') as link, \
                 patch.object(self.m.meta,'open_path',return_value=43) as proc_open,patch.object(self.m.os,'open',return_value=45) as opened,patch.object(self.m.os,'close') as close:
                if drift:
                    with self.assertRaises(ValueError):self.m.local_open('/fixture/file',[])
                else:self.assertEqual(self.m.local_open('/fixture/file',[]),45)
                proc_open.assert_called_once_with('/proc',directory=True)
                link.assert_called_once_with('self',dir_fd=43)
                self.assertEqual(beneath.call_args.args,(43,'999/fd'))
                self.assertEqual(opened.call_args.args[0],'42');self.assertEqual(opened.call_args.kwargs,{'dir_fd':44})
                self.assertFalse(opened.call_args.args[1] & (os.O_CREAT|os.O_TRUNC|os.O_WRONLY|os.O_RDWR))
                self.assertCountEqual([c.args[0] for c in close.call_args_list],[41,42,43,44]+([45] if drift else []))

    def test_wrong_proc_pid_namespace_never_reopens_content(self):
        local=dict(mountpoint='/fixture',filesystem='tmpfs',device='0:2')
        proc=dict(mountpoint='/proc',filesystem='proc',device='0:3')
        with patch.object(self.m.media,'mount_for',side_effect=[local,proc,proc]),patch.object(self.m.media,'open_mount_root',return_value=41), \
             patch.object(self.m.media,'open_beneath',return_value=42) as beneath,patch.object(self.m.media,'check_device'), \
             patch.object(self.m.os,'O_NOATIME',0x40000,create=True),patch.object(self.m.os,'getpid',return_value=999), \
             patch.object(self.m.os,'fstat',side_effect=[SimpleNamespace(st_mode=stat.S_IFREG),SimpleNamespace(st_dev=3)]), \
             patch.object(self.m.meta,'open_path',return_value=43),patch.object(self.m.os,'readlink',return_value='1'), \
             patch.object(self.m.os,'open') as opened,patch.object(self.m.os,'close') as close:
            with self.assertRaises(ValueError):self.m.local_open('/fixture/file',[])
            opened.assert_not_called();beneath.assert_called_once_with(41,'file')
            self.assertCountEqual([c.args[0] for c in close.call_args_list],[41,42,43])

    def test_file_caps_type_and_close(self):
        with tempfile.TemporaryDirectory() as directory:
            file = Path(directory) / 'fixture.xml'; file.write_bytes(b'<profiles/>')
            fds = []
            def opened(path, mounts):
                fd = os.open(path, os.O_RDONLY); fds.append(fd); return fd
            with patch.object(self.m, 'local_open', side_effect=opened):
                result, raw = self.m.read_file(str(file), 'profiles', 16384, [])
                self.assertEqual(result['summary']['profile_entries'], 0)
                self.assertEqual(raw, b'<profiles/>')
                with self.assertRaises(ValueError): self.m.read_file(str(file), 'profiles', 2, [])
                with self.assertRaises(ValueError): self.m.read_file(directory, 'profiles', 16384, [])
            for fd in fds:
                with self.assertRaises(OSError): os.fstat(fd)
        with patch.object(self.m, 'local_open', return_value=None):
            self.assertEqual(self.m.read_file('/fixture', 'profiles', 16, []), ({'status': 'absent'}, None))
        with patch.object(self.m, 'local_open', side_effect=FileNotFoundError):
            with self.assertRaises(FileNotFoundError):self.m.read_file('/fixture', 'profiles', 16, [])

    def test_only_target_lookup_enoent_is_absence(self):
        local=dict(mountpoint='/fixture',filesystem='tmpfs',device='0:2')
        proc=dict(mountpoint='/proc',filesystem='proc',device='0:3')
        with patch.object(self.m.os,'O_NOATIME',0x40000,create=True),patch.object(self.m.media,'mount_for',side_effect=[local,proc]), \
             patch.object(self.m.media,'open_mount_root',return_value=41),patch.object(self.m.media,'open_beneath',side_effect=FileNotFoundError), \
             patch.object(self.m.os,'close') as close:
            self.assertIsNone(self.m.local_open('/fixture/file',[]))
            close.assert_called_once_with(41)

    def test_temp_names_only_cap_and_no_follow(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory); (base/'subtitle-private').symlink_to('/nonexistent')
            (base/'private.log').write_text('not read')
            with patch.object(self.m, 'local_open', side_effect=lambda path, mounts, **kwargs: os.open(directory, os.O_RDONLY)):
                result, names = self.m.read_temp([])
                self.assertEqual(result['entries'], 2); self.assertEqual(result['candidate_name_matches'], 1)
                self.assertNotIn('private', repr(result)); self.assertEqual(len(names), 2)
                with patch.object(self.m, 'MAX_NAMES', 1), self.assertRaises(ValueError): self.m.read_temp([])

    def test_wrong_proc_namespace_blocks_mountinfo_before_collection(self):
        with patch.object(self.m.resource,'setrlimit'),patch.object(self.m.meta,'open_path',return_value=50),patch.object(self.m.os,'close') as close, \
             patch.object(self.m.os,'getpid',return_value=999),patch.object(self.m.os,'readlink',return_value='1'),patch.object(self.m.meta,'read_bytes') as read:
            with self.assertRaises(ValueError):self.m.discover()
            read.assert_not_called();close.assert_called_once_with(50)

    def test_failure_names_fixed_phase_without_private_exception(self):
        mounts=b'1 0 0:1 / / rw - tmpfs tmpfs rw\n'
        with patch.object(self.m.resource,'setrlimit'),patch.object(self.m.meta,'open_path',return_value=50),patch.object(self.m.os,'close'), \
             patch.object(self.m.os,'readlink',return_value=str(os.getpid())),patch.object(self.m.meta,'read_bytes',return_value=mounts), \
             patch.object(self.m,'read_file',side_effect=ValueError('private-value')),self.assertRaises(ValueError) as error:
            self.m.discover()
        self.assertIn('system_advancedsettings_first',str(error.exception))
        self.assertNotIn('private-value',str(error.exception))

    def test_collect_rejects_raw_configuration_or_mount_drift(self):
        mounts = b'1 0 0:1 / / rw - tmpfs tmpfs rw\n'
        files = [({'status': 'absent'}, None)] * 6
        with patch.object(self.m.resource, 'setrlimit'), patch.object(self.m.meta,'open_path',return_value=50), patch.object(self.m.os,'close'), patch.object(self.m.os,'readlink',return_value=str(os.getpid())), patch.object(self.m.meta, 'read_bytes', return_value=mounts), \
             patch.object(self.m, 'read_file', side_effect=files), patch.object(self.m, 'read_temp', return_value=({'entries': 0}, ())), patch.object(self.m.meta, 'emit') as emit:
            self.m.discover(); self.assertEqual(emit.call_args.args, ('kodi_config',))
        for drift_files, drift_mounts in ((files[:3]+[({'status':'absent'},b'changed')]+files[4:], [mounts,mounts]), (files,[mounts,mounts.replace(b'tmpfs tmpfs',b'tmpfs other')])):
            with patch.object(self.m.resource, 'setrlimit'), patch.object(self.m.meta,'open_path',return_value=50), patch.object(self.m.os,'close'), patch.object(self.m.os,'readlink',return_value=str(os.getpid())), patch.object(self.m.meta, 'read_bytes', side_effect=drift_mounts), \
                 patch.object(self.m, 'read_file', side_effect=drift_files), patch.object(self.m, 'read_temp', return_value=({'entries':0},())), patch.object(self.m.meta,'emit') as emit:
                with self.assertRaises(ValueError): self.m.discover()
                emit.assert_not_called()


if __name__ == '__main__':
    unittest.main()
