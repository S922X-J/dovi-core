"""Offline collector checks; no test connects to a device."""
import contextlib
import gzip
import importlib.util
import inspect
import io
import json
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

SOURCE = Path(__file__).resolve().parents[1] / 'tools/device_identity.py'


class IdentityTests(unittest.TestCase):
    def setUp(self):
        self.assertTrue(SOURCE.exists(), 'metadata-only collector not implemented')
        spec = importlib.util.spec_from_file_location('identity', SOURCE)
        self.m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.m)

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

    def run_fixture(self, values, *, drift=False, trace_descriptors=False, trace_readiness=False):
        calls = []
        boot_reads = 0
        def read(path, cap):
            nonlocal boot_reads
            calls.append(path)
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
            mode = 'trace-readiness' if trace_readiness else 'trace-descriptors' if trace_descriptors else 'identity'
            status = self.m.main(mode=mode)
        return status, [json.loads(line) for line in output.getvalue().splitlines()], calls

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
