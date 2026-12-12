# SPDX-License-Identifier: GPL-2.0-only OR MIT
"""Offline collector checks; no test connects to a device."""
import contextlib
import gzip
import importlib.util
import inspect
import io
import json
import os
import sys
from pathlib import Path
import tempfile
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import patch

SOURCE = Path(__file__).resolve().parents[1] / 'tools/device_identity.py'


class IdentityTests(unittest.TestCase):
    def setUp(self):
        self.assertTrue(SOURCE.exists(), 'metadata-only collector not implemented')
        spec = importlib.util.spec_from_file_location('identity', SOURCE)
        self.m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.m)

    def test_config_binding_selector_is_exact_and_private(self):
        self.assertIn('target',inspect.signature(self.m.probe_binding_summary).parameters)
        raw=b'vsync_rdma_process\nvsync_rdma_config\nvsync_rdma_config.isra.0\nprivate_name\n'
        result=self.m.probe_binding_summary(raw,target='vsync_rdma_config')
        self.assertEqual(result['symbol'],'vsync_rdma_config');self.assertEqual(result['exact_matches'],1)
        self.assertEqual(result['variants'],1);self.assertIsNone(result['module'])
        self.assertNotIn('private_name',json.dumps(result))
        for target in (None,True,b'vsync_rdma_config','vsync_rdma_config+0','vsync_rdma_config\x00','PRIVATE_SENTINEL'):
            with self.subTest(target=target),self.assertRaises(ValueError):
                self.m.probe_binding_summary(raw,target=target)

    def test_dispatcher_binding_is_exact_private_and_double_read(self):
        target='amdolby_vision_process'
        raw=b'amdolby_vision_process\namdolby_vision_process.isra.0\nprivate_name\n'
        try:result=self.m.probe_binding_summary(raw,target=target)
        except ValueError:self.fail('exact dispatcher metadata target rejected')
        self.assertEqual(result['symbol'],target);self.assertEqual(result['exact_matches'],1)
        self.assertEqual(result['variants'],1);self.assertNotIn('private_name',json.dumps(result))
        with patch.object(self.m,'read_bytes',return_value=raw) as read, \
             patch.object(self.m,'emit') as emit,patch.object(self.m,'optional'),patch('resource.setrlimit'):
            self.m.probe_binding(target=target)
            self.assertEqual(read.call_count,2)
            self.assertEqual(emit.call_args.kwargs['symbol'],target)
        for bad in ('amdolby_vision_proc','amdv_process','amdolby_vision_process+0'):
            with patch.object(self.m,'read_bytes') as read,self.assertRaises(ValueError):
                self.m.probe_binding(target=bad)
            read.assert_not_called()

    def test_setting_binding_is_exact_private_and_double_read(self):
        target='amdv_update_setting'
        raw=b'amdv_update_setting\namdv_update_setting.isra.0\nprivate_name\n'
        try:result=self.m.probe_binding_summary(raw,target=target)
        except ValueError:self.fail('exact setting metadata target rejected')
        self.assertEqual(result['symbol'],target);self.assertEqual(result['exact_matches'],1)
        self.assertEqual(result['variants'],1);self.assertNotIn('private_name',json.dumps(result))
        with patch.object(self.m,'read_bytes',return_value=raw) as read, \
             patch.object(self.m,'emit') as emit,patch.object(self.m,'optional'),patch('resource.setrlimit'):
            self.m.probe_binding(target=target)
            self.assertEqual(read.call_count,2)
            self.assertEqual(emit.call_args.kwargs['symbol'],target)
        for bad in ('amdolby_vision_proc','amdv_process','amdv_update_setting+0'):
            with patch.object(self.m,'read_bytes') as read,self.assertRaises(ValueError):
                self.m.probe_binding(target=bad)
            read.assert_not_called()

    def test_control_wrapper_binding_is_exact_private_and_double_read(self):
        target='amdv_control_path'
        raw=b'amdv_control_path\namdv_control_path.isra.0\nprivate_name\n'
        try:result=self.m.probe_binding_summary(raw,target=target)
        except ValueError:self.fail('exact control-wrapper metadata target rejected')
        self.assertEqual(result['symbol'],target);self.assertEqual(result['exact_matches'],1)
        self.assertEqual(result['variants'],1);self.assertNotIn('private_name',json.dumps(result))
        with patch.object(self.m,'read_bytes',return_value=raw) as read, \
             patch.object(self.m,'emit') as emit,patch.object(self.m,'optional'),patch('resource.setrlimit'):
            self.m.probe_binding(target=target)
            self.assertEqual(read.call_count,2)
            self.assertEqual(emit.call_args.kwargs['symbol'],target)
        for bad in ('amdolby_vision_proc','amdv_process','amdv_control_path+0'):
            with patch.object(self.m,'read_bytes') as read,self.assertRaises(ValueError):
                self.m.probe_binding(target=bad)
            read.assert_not_called()

    def test_accepted_result_binding_is_exact_private_and_double_read(self):
        target = 'update_stb_core_setting_flag'
        raw = (target + '\n' + target + '.isra.0\nprivate_name\n').encode()
        try:
            result = self.m.probe_binding_summary(raw, target=target)
        except ValueError:
            self.fail('exact accepted-result metadata target rejected')
        self.assertEqual(result['exact_matches'], 1); self.assertEqual(result['variants'], 1)
        self.assertIsNone(result['module']); self.assertNotIn('private_name', json.dumps(result))
        with patch.object(self.m, 'read_bytes', return_value=raw) as read, \
             patch.object(self.m, 'emit') as emit, patch.object(self.m, 'optional'), patch('resource.setrlimit'):
            self.m.probe_binding(target=target)
            self.assertEqual(read.call_count, 2)
            self.assertEqual(emit.call_args.kwargs['symbol'], target)
        for bad in (target+'+0', target+'.isra.0', 'multi_control_path', 'dump_m_setting'):
            with patch.object(self.m, 'read_bytes') as read, self.assertRaises(ValueError):
                self.m.probe_binding(target=bad)
            read.assert_not_called()

    def test_bounded_regular_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp).resolve() / 'data'
            path.write_bytes(b'abc')
            self.assertEqual(self.m.read_bytes(str(path), 3), b'abc')
            with self.assertRaises(ValueError):
                self.m.read_bytes(str(path), 2)
            fifo = path.with_name('fifo')
            os.mkfifo(fifo)
            with self.assertRaises(ValueError):
                self.m.read_bytes(str(fifo), 10)

    def test_no_final_or_intermediate_symlinks(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            (root / 'dir').mkdir()
            (root / 'dir/data').write_bytes(b'private')
            (root / 'alias').symlink_to(root / 'dir', target_is_directory=True)
            (root / 'link').symlink_to(root / 'dir/data')
            for path in (root / 'alias/data', root / 'link'):
                with self.assertRaises(ValueError):
                    self.m.read_bytes(str(path), 64)
            with self.assertRaises(ValueError):
                self.m.inventory(str(root / 'alias'))
            self.assertEqual(self.m.inventory(str(root)), ['alias', 'dir', 'link'])
            with patch.object(self.m, 'MAX_ENTRIES', 2):
                with self.assertRaises(ValueError):
                    self.m.inventory(str(root))

    def test_real_module_and_address_privacy(self):
        rows = ('dovi_gen_5_15_2026 585728 22687742 - Live 0xabcdef (OE)\n'
                'other 123 1 - Live 0x123\n')
        self.assertEqual(self.m.modules(rows), [dict(name='dovi_gen_5_15_2026',
            size=585728, refcount=22687742, state='Live')])
        with self.assertRaises(ValueError):
            self.m.modules('dovi_gen_5_15_2026 bad\n')

    def test_configuration_decode_cap_and_integrity(self):
        data = b'CONFIG_IKCONFIG=m\nCONFIG_LTO_NONE=y\nCONFIG_HOSTNAME="private"\n'
        self.assertEqual(self.m.config_summary(gzip.compress(data))['selected'],
                         ['CONFIG_IKCONFIG=m', 'CONFIG_LTO_NONE=y'])
        for raw in (b'bad gzip', gzip.compress(data)[:-3]):
            with self.assertRaises((ValueError, OSError, EOFError)):
                self.m.config_summary(raw)
        with patch.object(self.m, 'CONFIG_CAP', 3):
            with self.assertRaises(ValueError):
                self.m.config_summary(gzip.compress(data))

    def fixture(self):
        return {
            self.m.BOOT: b'11111111-2222-4333-8444-555555555555\n',
            '/etc/os-release': (f'VERSION="22.0-Piers_rc1"\nVERSION_ID="22.0"\n'
                f'BUILD_ID="{self.m.CE}"\nDISTRO_PROJECT="Amlogic-ce"\n'
                'DISTRO_DEVICE="Amlogic-no"\nDISTRO_ARCH="Amlogic-no.aarch64"\n').encode(),
            '/sys/firmware/devicetree/base/model': b'UGOOS AM6B\0',
            '/sys/firmware/devicetree/base/compatible': b'amlogic, g12b\0',
            '/sys/firmware/devicetree/base/amlogic-dt-id': b'g12b_AM6b_b4g\0',
            '/proc/modules': b'dovi_gen_5_15_2026 585728 12 - Live 0xabcdef (OE)\n',
        }

    def run_fixture(self, values, *, drift=False, trace_descriptors=False, trace_readiness=False,
                    perf_support=False, atomic_support=False, active_path=False, timing_mask=False, probe_binding=False, kodi_discovery=False, display_status=False, media_location=False, media_stat=False, player_state=False, kodi_dialog=False, kodi_signal=False, kodi_launch=False, kodi_config=False):
        calls = []
        self.read_caps = []
        boot_reads = 0
        def read(path, cap):
            nonlocal boot_reads
            calls.append(path)
            self.read_caps.append((path, cap))
            if path == self.m.BOOT:
                boot_reads += 1
                if drift and boot_reads == 2:
                    return b'aaaaaaaa-2222-4333-8444-555555555555\n'
            value = values.get(path, FileNotFoundError(path))
            if isinstance(value, Exception):
                raise value
            return value
        output = io.StringIO()
        # Only OS-dependent boundary mocked; parser/control flow and end checks run.
        with patch.object(self.m, 'read_bytes', side_effect=read), \
             patch.object(self.m, 'inventory', return_value=['trace_reg', 'cur_crc']), \
             patch.object(self.m.os, 'uname', return_value=SimpleNamespace(
                 release='5.15.196', machine='aarch64', version='fixture')), \
             patch.object(self.m.os, 'getuid', return_value=0), \
             patch.object(self.m.signal, 'alarm'), contextlib.redirect_stdout(output):
            mode = ('probe-binding' if probe_binding else 'timing-mask' if timing_mask else 'kodi-config' if kodi_config else 'kodi-launch' if kodi_launch else 'kodi-signal' if kodi_signal else 'kodi-dialog' if kodi_dialog else 'player-state' if player_state else 'media-stat' if media_stat else 'media-location' if media_location else 'display-status' if display_status else 'kodi-discovery' if kodi_discovery else 'active-path' if active_path else 'atomic-support' if atomic_support else 'perf-support' if perf_support else 'trace-readiness' if trace_readiness
                    else 'trace-descriptors' if trace_descriptors else 'identity')
            status = self.m.main(mode=mode)
        return status, [json.loads(line) for line in output.getvalue().splitlines()], calls

    def test_probe_binding_filtered_candidate_only(self):
        self.assertTrue(hasattr(self.m, 'probe_binding_summary'), 'binding filter missing')
        raw = b'private_name\nffff123456789abc\nvsync_rdma_process [amlogic_media]\n'
        result = self.m.probe_binding_summary(raw)
        self.assertEqual(result, dict(symbol='vsync_rdma_process', exact_matches=1,
            module='amlogic_media', variants=0, listing_bytes=len(raw), scope='ftrace_available_only'))
        self.assertNotIn('private_name', json.dumps(result)); self.assertNotIn('ffff', json.dumps(result))
        for raw, exact, variants in ((b'', 0, 0), (b'vsync_rdma_process\n', 1, 0),
                (b'vsync_rdma_process\nvsync_rdma_process [other]\n', 2, 0),
                (b'vsync_rdma_process.constprop.0 [private_module]\n', 0, 1)):
            result = self.m.probe_binding_summary(raw)
            self.assertEqual((result['exact_matches'], result['variants']), (exact, variants))
            self.assertIsNone(result['module'])
            self.assertNotIn('private_module', json.dumps(result))

    def test_probe_binding_malformed_input_is_private(self):
        self.assertTrue(hasattr(self.m, 'probe_binding_summary'), 'binding filter missing')
        for raw in (b'vsync_rdma_process', b'vsync_rdma_process [private/secret]\n',
                    b'vsync_rdma_process +private\n', b'vsync_rdma_process+0x123\n',
                    b'vsync_rdma_process\t[private]\n', b'private\x00\n', b'private\xff\n',
                    b'private\r\n', b'x' * (2 * 1024 * 1024 + 1), b'x\n' * 100001):
            with self.subTest(size=len(raw)), self.assertRaises(ValueError) as error:
                self.m.probe_binding_summary(raw)
            self.assertNotIn('private', str(error.exception)); self.assertNotIn('0x123', str(error.exception))

    def test_config_binding_reader_and_early_selector_refusal(self):
        self.assertIn('target',inspect.signature(self.m.probe_binding).parameters)
        with patch.object(self.m,'read_bytes',return_value=b'vsync_rdma_process\nvsync_rdma_config\nprivate_name\n') as read, \
             patch.object(self.m,'optional') as optional,patch.object(self.m,'emit') as emit,patch('resource.setrlimit'):
            self.m.probe_binding(target='vsync_rdma_config')
            self.assertEqual(read.call_count,2)
            self.assertEqual(read.call_args.args,('/sys/kernel/tracing/available_filter_functions',2097152))
            self.assertEqual(optional.call_count,2)
            self.assertEqual(emit.call_args.kwargs['symbol'],'vsync_rdma_config')
            self.assertEqual(emit.call_args.kwargs['exact_matches'],1)
            self.assertNotIn('private_name',str(emit.call_args))
        with patch.object(self.m,'read_bytes') as read,patch.object(self.m,'optional') as optional,patch('resource.setrlimit') as limit:
            with self.assertRaises(ValueError):self.m.probe_binding(target='PRIVATE_SENTINEL')
            read.assert_not_called();optional.assert_not_called();limit.assert_not_called()

    def test_probe_binding_exact_scope_and_continuity(self):
        self.assertIn('--probe-binding', SOURCE.read_text(), 'binding mode missing')
        values = self.fixture(); path = '/sys/kernel/tracing/available_filter_functions'
        extra = {'/sys/devices/kprobe/type': b'6\n', '/sys/devices/kprobe/format/retprobe': b'config:0\n',
                 path: b'vsync_rdma_process [amlogic_media]\nprivate_name\n'}
        values.update(extra)
        status, rows, calls = self.run_fixture(values, probe_binding=True)
        self.assertEqual(status, 0); self.assertEqual(set(calls), set(values))
        self.assertEqual(calls.count(path), 2)
        self.assertEqual([cap for name, cap in self.read_caps if name == path], [2097152, 2097152])
        endpoints = [row for row in rows if row['kind'] == 'endpoint']
        self.assertEqual([r['path'] for r in endpoints], list(extra)[:2])
        summary = next(r for r in rows if r['kind'] == 'probe_binding')
        self.assertEqual(summary['exact_matches'], 1); self.assertTrue(summary['same_listing_bytes'])
        self.assertNotIn('private_name', json.dumps(rows)); self.assertTrue(rows[-1]['same_boot'])

    def test_probe_binding_listing_drift_fails(self):
        self.assertIn('--probe-binding', SOURCE.read_text(), 'binding mode missing')
        path = '/sys/kernel/tracing/available_filter_functions'; values = self.fixture()
        values[path] = b'vsync_rdma_process\n'
        original = getattr(self.m, 'probe_binding_summary'); touched = False
        def parse(raw, **kwargs):
            nonlocal touched
            result = original(raw, **kwargs)
            if not touched: values[path] = b'vsync_rdma_process [other]\n'; touched = True
            return result
        with patch.object(self.m, 'probe_binding_summary', side_effect=parse):
            status, rows, calls = self.run_fixture(values, probe_binding=True)
        self.assertEqual(status, 1); self.assertFalse(any(r['kind'] == 'probe_binding' for r in rows))
        self.assertTrue(rows[-1]['same_identity'])

    def test_probe_binding_core_limit_failure_blocks_optional_reads(self):
        self.assertIn('--probe-binding', SOURCE.read_text(), 'binding mode missing')
        with patch('resource.setrlimit', side_effect=OSError('limit refused')):
            status, rows, calls = self.run_fixture(self.fixture(), probe_binding=True)
        self.assertEqual(status, 1)
        self.assertFalse(any('/kprobe/' in p or 'available_filter_functions' in p for p in calls))
        self.assertTrue(rows[-1]['same_identity'])

    def test_probe_binding_unavailable_and_identity_gate(self):
        self.assertIn('--probe-binding', SOURCE.read_text(), 'binding mode missing')
        path = '/sys/kernel/tracing/available_filter_functions'
        for error, expected in ((FileNotFoundError(), 'absent'), (PermissionError(), 'unavailable'),
                                (self.m.UnsafePath('private'), 'unsafe')):
            values = self.fixture(); values[path] = error
            status, rows, calls = self.run_fixture(values, probe_binding=True)
            self.assertEqual(status, 0)
            summary = next(r for r in rows if r['kind'] == 'probe_binding')
            self.assertEqual(summary['status'], expected); self.assertNotIn('private', json.dumps(rows))
        values = self.fixture(); values['/etc/os-release'] = b'BUILD_ID=wrong\n'
        status, rows, calls = self.run_fixture(values, probe_binding=True)
        self.assertEqual(status, 1)
        self.assertFalse(any('/kprobe/' in p or 'available_filter_functions' in p for p in calls))
        status, rows, calls = self.run_fixture(self.fixture(), probe_binding=True, drift=True)
        self.assertEqual(status, 1); self.assertFalse(rows[-1]['same_boot'])

    def test_kodi_config_identity_gate_and_isolated_scope(self):
        self.assertIn('--kodi-config', SOURCE.read_text(), 'configuration mode missing')
        package = ModuleType('tools'); package.__path__ = []; calls = []
        helper = SimpleNamespace(discover=lambda: calls.append(True))
        with patch.dict(sys.modules, {'tools': package, 'tools.device_kodi_config': helper}):
            data = self.fixture()
            status, rows, reads = self.run_fixture(data, kodi_config=True)
            self.assertEqual(status, 0); self.assertEqual(calls, [True])
            self.assertEqual(set(reads), set(data))
            data['/etc/os-release'] = b'BUILD_ID=wrong\n'
            status, rows, reads = self.run_fixture(data, kodi_config=True)
            self.assertEqual(status, 1); self.assertEqual(calls, [True])
            status, rows, reads = self.run_fixture(self.fixture(), kodi_config=True, drift=True)
            self.assertEqual(status, 1); self.assertFalse(rows[-1]['same_boot'])

    def test_kodi_launch_identity_gate_and_isolated_scope(self):
        self.assertIn('--kodi-launch', SOURCE.read_text(), 'launch mode missing')
        package = ModuleType('tools'); package.__path__ = []; calls = []
        helper = SimpleNamespace(process_signals=lambda **kw: calls.append(kw) or dict(status='unavailable'))
        with patch.dict(sys.modules, {'tools': package, 'tools.device_kodi': helper}):
            data = self.fixture()
            status, rows, reads = self.run_fixture(data, kodi_launch=True)
            self.assertEqual(status, 0); self.assertEqual(calls, [{'launch_paths': True}])
            self.assertEqual(set(reads), set(data))
            self.assertEqual(next(r for r in rows if r['kind'] == 'kodi_launch')['status'], 'unavailable')
            data['/etc/os-release'] = b'BUILD_ID=wrong\n'
            status, rows, reads = self.run_fixture(data, kodi_launch=True)
            self.assertEqual(status, 1); self.assertEqual(len(calls), 1)
            status, rows, reads = self.run_fixture(self.fixture(), kodi_launch=True, drift=True)
            self.assertEqual(status, 1); self.assertFalse(rows[-1]['same_boot'])

    def test_kodi_signal_identity_gate(self):
        self.assertIn('--kodi-signal', SOURCE.read_text(), 'signal mode missing')
        package = ModuleType('tools'); package.__path__ = []; calls = []
        helper = SimpleNamespace(process_signals=lambda: calls.append(True) or dict(status='unavailable'))
        with patch.dict(sys.modules, {'tools': package, 'tools.device_kodi': helper}):
            data = self.fixture()
            status, rows, reads = self.run_fixture(data, kodi_signal=True)
            self.assertEqual(status, 0); self.assertEqual(calls, [True])
            self.assertEqual(set(reads), set(data))
            self.assertEqual(next(r for r in rows if r['kind'] == 'kodi_signal')['status'], 'unavailable')
            data['/etc/os-release'] = b'BUILD_ID=wrong\n'
            status, rows, reads = self.run_fixture(data, kodi_signal=True)
            self.assertEqual(status, 1); self.assertEqual(calls, [True])

    def test_kodi_dialog_identity_gate(self):
        self.assertIn('--kodi-dialog', SOURCE.read_text(), 'dialog mode missing')
        package = ModuleType('tools'); package.__path__ = []; calls = []
        with patch.dict(sys.modules, {'tools': package,
                        'tools.device_kodi': SimpleNamespace(discover_dialog=lambda: calls.append(True))}):
            data = self.fixture()
            status, rows, reads = self.run_fixture(data, kodi_dialog=True)
            self.assertEqual(status, 0); self.assertEqual(calls, [True])
            self.assertEqual(set(reads), set(data))
            data['/etc/os-release'] = b'BUILD_ID=wrong\n'
            status, rows, reads = self.run_fixture(data, kodi_dialog=True)
            self.assertEqual(status, 1); self.assertEqual(calls, [True])

    def test_player_state_identity_gate_and_scope(self):
        self.assertIn('--player-state', SOURCE.read_text(), 'player state mode missing')
        package = ModuleType('tools'); package.__path__ = []; calls = []
        with patch.dict(sys.modules, {'tools': package,
                        'tools.device_kodi': SimpleNamespace(discover=lambda **kw: calls.append(kw))}):
            data = self.fixture()
            status, rows, reads = self.run_fixture(data, player_state=True)
            self.assertEqual(status, 0)
            self.assertEqual(calls, [{'player_state': True}])
            self.assertEqual(set(reads), set(data))
            data['/etc/os-release'] = b'BUILD_ID=wrong\n'
            status, rows, reads = self.run_fixture(data, player_state=True)
            self.assertEqual(status, 1)
            self.assertEqual(len(calls), 1)

    def test_media_stat_identity_gate(self):
        self.assertIn('--media-stat', SOURCE.read_text(), 'media stat mode missing')
        package=ModuleType('tools');package.__path__=[];calls=[]
        with patch.dict(sys.modules,{'tools':package,'tools.device_media':SimpleNamespace(discover_stat=lambda:calls.append(True))}):
            data=self.fixture()
            status,rows,reads=self.run_fixture(data,media_stat=True)
            self.assertEqual(status,0);self.assertEqual(calls,[True]);self.assertEqual(set(reads),set(data))
            data['/etc/os-release']=b'BUILD_ID=wrong\n'
            status,rows,reads=self.run_fixture(data,media_stat=True)
            self.assertEqual(status,1);self.assertEqual(calls,[True])

    def test_media_location_identity_gate_and_scope(self):
        self.assertIn('--media-location', SOURCE.read_text(), 'media mode missing')
        package=ModuleType('tools');package.__path__=[];calls=[]
        with patch.dict(sys.modules,{'tools':package,'tools.device_media':SimpleNamespace(discover=lambda:calls.append(True))}):
            data=self.fixture()
            status,rows,reads=self.run_fixture(data,media_location=True)
            self.assertEqual(status,0);self.assertEqual(calls,[True]);self.assertEqual(set(reads),set(data))
            data['/etc/os-release']=b'BUILD_ID=wrong\n'
            status,rows,reads=self.run_fixture(data,media_location=True)
            self.assertEqual(status,1);self.assertEqual(calls,[True])

    def test_display_status_exact_cached_hpd_scope(self):
        self.assertIn('--display-status', SOURCE.read_text(), 'display mode missing')
        package=ModuleType('tools');package.__path__=[];calls=[]
        path='/sys/devices/virtual/amhdmitx/amhdmitx0/hpd_state'
        data=self.fixture();data[path]=b'1\n'
        with patch.dict(sys.modules,{'tools':package,'tools.device_kodi':SimpleNamespace(discover=lambda **kw:calls.append(kw))}):
            status,rows,reads=self.run_fixture(data,display_status=True)
            self.assertEqual(status,0);self.assertEqual(calls,[{'display_status':True}])
            self.assertEqual(set(reads),set(data))
            self.assertEqual([r['path'] for r in rows if r['kind']=='endpoint'],[path])
            data['/etc/os-release']=b'BUILD_ID=wrong\n'
            status,rows,reads=self.run_fixture(data,display_status=True)
            self.assertEqual(status,1);self.assertEqual(len(calls),1)

    def test_kodi_discovery_identity_gate_and_isolated_scope(self):
        self.assertIn('--kodi-discovery', SOURCE.read_text(), 'Kodi discovery mode missing')
        package = ModuleType('tools')
        package.__path__ = []
        calls = []
        def discover():
            calls.append('discover')
            self.m.emit('kodi_rpc', status='fixture')
        with patch.dict(sys.modules, {'tools': package, 'tools.device_kodi': SimpleNamespace(discover=discover)}):
            status, rows, reads = self.run_fixture(self.fixture(), kodi_discovery=True)
            self.assertEqual(status, 0)
            self.assertEqual(calls, ['discover'])
            self.assertEqual(set(reads), set(self.fixture()))
            bad = self.fixture()
            bad['/etc/os-release'] = b'BUILD_ID=wrong\n'
            status, rows, reads = self.run_fixture(bad, kodi_discovery=True)
            self.assertEqual(status, 1)
            self.assertEqual(calls, ['discover'])

    def test_timing_mask_exact_scalar_scope(self):
        self.assertIn('--timing-mask', SOURCE.read_text(), 'timing-mask mode missing')
        path = '/sys/class/video/performance_debug'
        values = self.fixture(); values[path] = b'performance_debug: 0\n'
        status, rows, calls = self.run_fixture(values, timing_mask=True)
        self.assertEqual(status, 0)
        endpoints = [r for r in rows if r['kind'] == 'endpoint']
        self.assertEqual(len(endpoints), 1)
        self.assertEqual(endpoints[0]['path'], path)
        self.assertEqual(endpoints[0]['value'], 'performance_debug: 0')
        self.assertEqual(endpoints[0]['operation'], 'read')
        self.assertEqual(set(calls), set(values))
        self.assertEqual([(p, cap) for p, cap in self.read_caps if p == path], [(path, 4096)])

    def test_timing_mask_identity_and_boot_gates(self):
        self.assertIn('--timing-mask', SOURCE.read_text(), 'timing-mask mode missing')
        values = self.fixture(); values['/etc/os-release'] = b'BUILD_ID=wrong\n'
        status, rows, calls = self.run_fixture(values, timing_mask=True)
        self.assertEqual(status, 1)
        self.assertNotIn('/sys/class/video/performance_debug', calls)
        status, rows, calls = self.run_fixture(self.fixture(), timing_mask=True, drift=True)
        self.assertEqual(status, 1); self.assertFalse(rows[-1]['same_boot'])

    def test_timing_mask_failure_classification_and_cap(self):
        self.assertIn('--timing-mask', SOURCE.read_text(), 'timing-mask mode missing')
        path = '/sys/class/video/performance_debug'
        for error, expected in ((FileNotFoundError(), 'absent'),
                                (PermissionError(), 'unavailable'),
                                (self.m.UnsafePath('symlink refused'), 'unsafe')):
            values = self.fixture(); values[path] = error
            status, rows, calls = self.run_fixture(values, timing_mask=True)
            self.assertEqual(status, 0)
            self.assertEqual(next(r['status'] for r in rows if r['kind'] == 'endpoint'), expected)
            self.assertTrue(rows[-1]['same_identity'])
        values[path] = ValueError('input cap exceeded')
        status, rows, calls = self.run_fixture(values, timing_mask=True)
        self.assertEqual(status, 1); self.assertEqual(rows[-1]['kind'], 'end')
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()):
            local = Path(tmp).resolve() / 'scalar'; local.write_bytes(b'x' * 4097)
            with self.assertRaises(ValueError): self.m.optional(str(local), cap=4096)

    def test_active_path_exact_scalar_scope(self):
        self.assertIn('--active-path', SOURCE.read_text(), 'active-path mode missing')
        values = self.fixture()
        paths = ['/sys/class/amdolby_vision/dv_video_on',
                 '/sys/class/video/video_layer1_state', '/sys/class/video/disable_video',
                 '/sys/class/video/video_global_output', '/sys/class/rdma/enable']
        values.update({path: b'1\n' for path in paths})
        status, rows, calls = self.run_fixture(values, active_path=True)
        self.assertEqual(status, 0)
        endpoints = [row for row in rows if row['kind'] == 'endpoint']
        self.assertEqual([row['path'] for row in endpoints], paths)
        self.assertTrue(all(row['status'] == 'observed' and row['value'] == '1' for row in endpoints))
        self.assertEqual(set(calls) - set(self.fixture()), set(paths))
        self.assertEqual(len(endpoints), 5)
        self.assertEqual([(path, cap) for path, cap in self.read_caps if path in paths],
                         [(path, 4096) for path in paths])

    def test_active_path_failure_classification_and_cap(self):
        self.assertIn('--active-path', SOURCE.read_text(), 'active-path mode missing')
        values = self.fixture()
        values['/sys/class/amdolby_vision/dv_video_on'] = PermissionError('denied')
        values['/sys/class/video/video_layer1_state'] = self.m.UnsafePath('symlink refused')
        status, rows, calls = self.run_fixture(values, active_path=True)
        self.assertEqual(status, 0)
        self.assertEqual([r['status'] for r in rows if r['kind'] == 'endpoint'],
                         ['unavailable', 'unsafe', 'absent', 'absent', 'absent'])
        values['/sys/class/amdolby_vision/dv_video_on'] = ValueError('input cap exceeded')
        status, rows, calls = self.run_fixture(values, active_path=True)
        self.assertEqual(status, 1)
        self.assertNotIn('/sys/class/rdma/enable', calls)
        self.assertEqual(rows[-1]['kind'], 'end')

    def test_active_path_identity_admission_and_boot_drift(self):
        self.assertIn('--active-path', SOURCE.read_text(), 'active-path mode missing')
        values = self.fixture()
        values['/etc/os-release'] = b'BUILD_ID=wrong\n'
        status, rows, calls = self.run_fixture(values, active_path=True)
        self.assertEqual(status, 1)
        self.assertFalse(any(path.startswith('/sys/class/') for path in calls))
        status, rows, calls = self.run_fixture(self.fixture(), active_path=True, drift=True)
        self.assertEqual(status, 1)
        self.assertFalse(rows[-1]['same_boot'])

    def test_optional_failures_preserve_end_identity(self):
        values = self.fixture()
        values['/sys/module/dovi_gen_5_15_2026/version'] = self.m.UnsafePath('symlink refused')
        values['/sys/module/dovi_gen_5_15_2026/taint'] = PermissionError('denied')
        status, rows, calls = self.run_fixture(values)
        self.assertEqual(status, 0)
        self.assertEqual(rows[-1]['kind'], 'end')
        self.assertTrue(rows[-1]['same_boot'])
        states = {row.get('status') for row in rows}
        self.assertTrue({'absent', 'unsafe', 'unavailable'} <= states)
        self.assertEqual(calls.count(self.m.BOOT), 2)
        self.assertFalse(any('trace_reg' in path or 'cur_crc' in path for path in calls))
        self.assertFalse(any('/parameters/' in path for path in calls))
        self.assertNotIn('0xabcdef', json.dumps(rows))

    def test_identity_drift_stops_optional_reads_and_emits_end(self):
        values = self.fixture()
        values['/etc/os-release'] = b'BUILD_ID=wrong\n'
        status, rows, calls = self.run_fixture(values)
        self.assertEqual(status, 1)
        self.assertEqual(rows[-1]['kind'], 'end')
        self.assertFalse(any(path.startswith('/sys/module/') for path in calls))
        self.assertEqual(calls.count(self.m.BOOT), 2)

    def test_boot_change_fails_collection(self):
        status, rows, _ = self.run_fixture(self.fixture(), drift=True)
        self.assertEqual(status, 1)
        self.assertFalse(rows[-1]['same_boot'])

    def test_end_boot_attempted_when_end_metadata_fails(self):
        values = self.fixture()
        original = self.m.identity
        reads = 0
        def identity():
            nonlocal reads
            reads += 1
            if reads == 2:
                raise OSError('end metadata unavailable')
            return original()
        with patch.object(self.m, 'identity', side_effect=identity):
            status, rows, calls = self.run_fixture(values)
        self.assertEqual(status, 1)
        self.assertEqual(calls.count(self.m.BOOT), 2)
        self.assertEqual(rows[-1]['kind'], 'end')
        self.assertTrue(rows[-1]['same_boot'])
        self.assertFalse(rows[-1]['same_identity'])

    def test_trace_descriptor_mode_is_fixed_and_read_only(self):
        self.assertIn('mode', inspect.signature(self.m.main).parameters)
        values = self.fixture()
        root = '/sys/kernel/tracing/'
        descriptors = dict(available_events=b'rdma:done\n' * 2000,
                           available_tracers=b'function nop\n', current_tracer=b'nop\n',
                           tracing_on=b'1\n', trace_clock=b'[local] global\n', set_event=b'')
        values.update({root + key: value for key, value in descriptors.items()})
        status, rows, calls = self.run_fixture(values, trace_descriptors=True)
        self.assertEqual(status, 0)
        endpoints = [row for row in rows if row['kind'] == 'endpoint']
        self.assertEqual({row['path'] for row in endpoints}, {root + key for key in descriptors})
        self.assertEqual(len(endpoints), 6)
        self.assertTrue(all(row['operation'] == 'read' for row in endpoints))
        self.assertTrue(all(row['status'] == 'observed' for row in endpoints))
        self.assertEqual({row['path']: row['value'] for row in endpoints},
                         {root + key: value.decode().strip() for key, value in descriptors.items()})
        self.assertEqual(set(calls), set(values))
        self.assertTrue(rows[-1]['same_boot'] and rows[-1]['same_identity'])

    def test_trace_descriptor_failures_and_identity_drift(self):
        self.assertIn('mode', inspect.signature(self.m.main).parameters)
        root = '/sys/kernel/tracing/'
        values = self.fixture()
        values[root + 'available_tracers'] = PermissionError('denied')
        values[root + 'current_tracer'] = self.m.UnsafePath('symlink')
        status, rows, calls = self.run_fixture(values, trace_descriptors=True)
        self.assertEqual(status, 0)
        self.assertTrue({'absent', 'unsafe', 'unavailable'} <= {r.get('status') for r in rows})
        values[root + 'available_events'] = ValueError('input cap exceeded')
        status, rows, calls = self.run_fixture(values, trace_descriptors=True)
        self.assertEqual(status, 1)
        self.assertEqual(calls.count(self.m.BOOT), 2)
        self.assertTrue(rows[-1]['same_identity'])
        self.assertEqual([p for p in calls if p.startswith(root)], [root + 'available_events'])
        values['/etc/os-release'] = b'BUILD_ID=wrong\n'
        status, rows, calls = self.run_fixture(values, trace_descriptors=True)
        self.assertEqual(status, 1)
        self.assertFalse(any(p.startswith(root) for p in calls))

    def test_readiness_mode_uses_fixed_metadata_only(self):
        self.assertIn('mode', inspect.signature(self.m.main).parameters)
        root = '/sys/kernel/tracing/'
        descriptors = {
            'current_tracer': b'nop\n', 'tracing_on': b'1\n', 'trace_clock': b'[local] global\n',
            'set_event': b'', 'trace_options': b'record-cmd\n',
            'buffer_size_kb': b'7 (expanded: 1408)\n',
            'buffer_total_size_kb': b'42 (expanded: 8448)\n',
            'events/video/encline/format': b'name: encline\n',
            'events/video/encline/enable': b'0\n',
        }
        values = self.fixture()
        values.update({root + key: value for key, value in descriptors.items()})
        status, rows, calls = self.run_fixture(values, trace_readiness=True)
        self.assertEqual(status, 0)
        endpoints = [row for row in rows if row['kind'] == 'endpoint']
        self.assertEqual({row['path'] for row in endpoints},
                         {root + key for key in descriptors} | {root + 'instances'})
        self.assertEqual(len(endpoints), 10)
        self.assertEqual([row['path'] for row in endpoints if row['operation'] == 'names'],
                         [root + 'instances'])
        self.assertEqual(set(calls), set(values))
        self.assertTrue(rows[-1]['same_boot'] and rows[-1]['same_identity'])

    def test_readiness_failure_stops_and_keeps_end_checks(self):
        self.assertIn('mode', inspect.signature(self.m.main).parameters)
        values = self.fixture()
        root = '/sys/kernel/tracing/'
        values[root + 'current_tracer'] = ValueError('input cap exceeded')
        status, rows, calls = self.run_fixture(values, trace_readiness=True)
        self.assertEqual(status, 1)
        self.assertEqual(calls.count(self.m.BOOT), 2)
        self.assertTrue(rows[-1]['same_identity'])
        self.assertEqual([p for p in calls if p.startswith(root)], [root + 'current_tracer'])
        values['/etc/os-release'] = b'BUILD_ID=wrong\n'
        status, rows, calls = self.run_fixture(values, trace_readiness=True)
        self.assertEqual(status, 1)
        self.assertFalse(any(p.startswith(root) for p in calls))

    def test_perf_support_scope_and_no_native_call(self):
        self.assertIn('--perf-support', SOURCE.read_text(), 'perf support mode missing')
        import ctypes
        from unittest.mock import Mock
        library = Mock()
        values = self.fixture()
        extra = {'/sys/devices/system/cpu/online': b'0-5\n',
                 '/sys/devices/system/cpu/possible': b'0-5\n',
                 '/sys/devices/tracepoint/type': b'2\n',
                 '/proc/sys/kernel/perf_event_paranoid': b'2\n'}
        values.update(extra)
        with patch.object(ctypes, 'CDLL', return_value=library):
            status, rows, calls = self.run_fixture(values, perf_support=True)
        self.assertEqual(status, 0)
        endpoints = [r for r in rows if r['kind'] == 'endpoint']
        self.assertEqual(len(endpoints), 14)
        self.assertTrue(set(extra) <= {r['path'] for r in endpoints})
        self.assertEqual({p for p in calls if not p.startswith('/sys/kernel/tracing/')}, set(values))
        support = next(r for r in rows if r['kind'] == 'perf_support')
        self.assertEqual(support['status'], 'available')
        self.assertEqual(support['pointer_bytes'], ctypes.sizeof(ctypes.c_void_p))
        self.assertEqual(support['long_bytes'], ctypes.sizeof(ctypes.c_long))
        self.assertFalse(library.mock_calls, 'native functions must not be called')
        self.assertTrue(rows[-1]['same_identity'] and rows[-1]['same_boot'])

    def test_perf_support_unavailable_still_checks_identity(self):
        self.assertIn('--perf-support', SOURCE.read_text(), 'perf support mode missing')
        import ctypes
        for error in (OSError('FFI missing'), AttributeError('syscall missing'), ImportError('missing')):
            with self.subTest(error=error), patch.object(ctypes, 'CDLL', side_effect=error):
                status, rows, _ = self.run_fixture(self.fixture(), perf_support=True)
                self.assertEqual(status, 0)
                self.assertEqual(next(r for r in rows if r['kind'] == 'perf_support')['status'], 'unavailable')
                self.assertTrue(rows[-1]['same_identity'])

    def test_perf_support_bad_identity_prevents_library_resolution(self):
        self.assertIn('--perf-support', SOURCE.read_text(), 'perf support mode missing')
        import ctypes
        values = self.fixture()
        values['/etc/os-release'] = b'BUILD_ID=wrong\n'
        with patch.object(ctypes, 'CDLL') as load:
            status, rows, calls = self.run_fixture(values, perf_support=True)
            self.assertEqual(status, 1)
            load.assert_not_called()
        self.assertFalse(any(p.startswith('/sys/devices/') for p in calls))
        self.assertEqual(rows[-1]['kind'], 'end')

    def test_atomic_library_metadata_never_reads_binary(self):
        self.assertTrue(hasattr(self.m, 'atomic_library'), 'atomic library metadata missing')
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve()
            target=root/'libatomic.so.1.2.0'; target.write_bytes(b'not executed')
            link=root/'libatomic.so.1';link.symlink_to(target.name)
            with patch.object(self.m,'open_path',side_effect=lambda *a,**k:os.open(root,os.O_RDONLY|os.O_DIRECTORY)), \
                 patch.object(self.m,'read_bytes') as read, contextlib.redirect_stdout(io.StringIO()) as out:
                self.m.atomic_library()
                read.assert_not_called()
            row=json.loads(out.getvalue())
            self.assertEqual(row['status'],'observed')
            self.assertEqual(row['path'],'/usr/lib/libatomic.so.1.2.0')
            self.assertEqual(row['size'],len(b'not executed'))

    def test_atomic_library_missing_and_unsafe_targets(self):
        self.assertTrue(hasattr(self.m, 'atomic_library'), 'atomic library metadata missing')
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve();link=root/'libatomic.so.1'
            for target in (None,'../../outside','/usr/lib/libatomic.so.1.2.0','libatomic.so.1.2.0'):
                if link.is_symlink():link.unlink()
                if target:link.symlink_to(target)
                if target=='libatomic.so.1.2.0':(root/target).symlink_to('elsewhere')
                with patch.object(self.m,'open_path',side_effect=lambda *a,**k:os.open(root,os.O_RDONLY|os.O_DIRECTORY)), \
                     contextlib.redirect_stdout(io.StringIO()) as out:
                    self.m.atomic_library()
                self.assertEqual(json.loads(out.getvalue())['status'],'absent' if target is None else 'unsafe')

    def test_atomic_mode_gates_metadata_on_identity(self):
        self.assertIn('--atomic-support',SOURCE.read_text(),'atomic support mode missing')
        with patch.object(self.m,'atomic_library') as library:
            status,rows,_=self.run_fixture(self.fixture(),atomic_support=True)
            self.assertEqual(status,0); library.assert_called_once()
        values=self.fixture(); values['/etc/os-release']=b'BUILD_ID=wrong\n'
        with patch.object(self.m,'atomic_library') as library:
            status,rows,_=self.run_fixture(values,atomic_support=True)
            self.assertEqual(status,1);library.assert_not_called()

    def test_unknown_mode_refused_before_device_reads(self):
        self.assertIn('mode', inspect.signature(self.m.main).parameters)
        with patch.object(self.m, 'read_bytes') as read:
            with self.assertRaises(ValueError):
                self.m.main(mode='arbitrary')
            read.assert_not_called()

    def test_optional_explicit_cap_real_io(self):
        self.assertIn('cap', inspect.signature(self.m.optional).parameters)
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()) as out:
            path = Path(tmp).resolve() / 'events'
            path.write_bytes(b'x' * 16385)
            self.m.optional(str(path), cap=262144)
            self.assertEqual(json.loads(out.getvalue())['bytes'], 16385)
            with self.assertRaises(ValueError):
                self.m.optional(str(path))
            path.write_bytes(b'x' * 262145)
            with self.assertRaises(ValueError):
                self.m.optional(str(path), cap=262144)

    def test_output_cap(self):
        with patch.object(self.m, 'OUTPUT_CAP', 1), contextlib.redirect_stdout(io.StringIO()) as out:
            with self.assertRaises(ValueError):
                self.m.emit('test')
        self.assertEqual(out.getvalue(), '')


if __name__ == '__main__':
    unittest.main()
