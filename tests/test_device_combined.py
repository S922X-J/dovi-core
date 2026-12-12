# SPDX-License-Identifier: GPL-2.0-only OR MIT
"""Offline combined sampler protocol; native/device operations always mocked."""
import copy
from contextlib import ExitStack
import importlib
import io
import json
import os
from pathlib import Path
import select
import subprocess
import sys
import time
import unittest
from unittest.mock import patch

SOURCE = Path(__file__).resolve().parents[1] / 'tools/device_combined.py'
ACTIVE = dict(dv_video_on=1, video_layer1_state=1, disable_video=0,
              video_global_output=1, rdma_enable_mask=81)
EXPECTED = dict(identity={'uid': 0}, boot='fixture', modules=[], controls={}, library={})


def sample():
    return dict(ok=True, samples=[dict(time_ns=100, cpu=0, label='ENTER-VSYNC', start_line=1, cur_line=2)],
        unmapped=True, fd_closed=True, cleanup_errors=[], atomic_abi_checked=True,
        enable_to_disable_ns=1_000_000_000, head=80, prefix_bytes=80,
        prefix_sha256='a'*64, head_after_copy=80,
        counter=dict(count=1, time_enabled_ns=1_000_000_000, time_running_ns=1_000_000_000))


class CombinedTests(unittest.TestCase):
    def load(self):
        self.assertTrue(SOURCE.exists(), 'combined sampler missing')
        return importlib.import_module('tools.device_combined')

    def result(self, m):
        return dict(event='finished', status='sampled', state_sha256=m.state_hash(EXPECTED),
                    sample=sample(), flags=[dict(values=ACTIVE, monotonic_ns=n) for n in (1_000_000_000, 1_000_000_000, 2_000_000_000)],
                    memory=dict(free_bytes=512*1024*1024, page_size=4096,
                                source='/proc/vmstat:nr_free_pages', sha256='b'*64))

    def exercise_worker(self, *, command=None, change=None, closed=False):
        m = self.load(); read_fd, write_fd = os.pipe(); out_fd, report_fd = os.pipe()
        if command is None: command = dict(deadline_ns=20_000_000_000)
        os.write(write_fd, (json.dumps(command)+'\n').encode())
        if closed: os.close(write_fd); write_fd = None
        clock = [1_000_000_000]; phases = []; data = dict(capture=sample(), active=ACTIVE, expire=False, die=False)
        if change: change(data)
        def capture(library, *, admit):
            phases.append('capture')
            if data['expire']: clock[0] = 19_000_000_000
            if data['die']:
                nonlocal write_fd
                os.close(write_fd); write_fd = None
            if not admit() or not admit():
                return dict(ok=False, unmapped=False, fd_closed=False, cleanup_errors=[])
            clock[0] += 1_000_000_000
            if data.get('late'): clock[0] = 21_000_000_000
            return data['capture']
        try:
            with ExitStack() as stack:
                def mock(owner, name, **kw): return stack.enter_context(patch.object(owner, name, **kw))
                mock(m.signal, 'signal'); mock(m.signal, 'alarm'); mock(m.resource, 'setrlimit')
                mock(m.time, 'monotonic_ns', side_effect=lambda: clock[0])
                mock(m, 'checked_state', side_effect=lambda expected: phases.append('state') or m.state_hash(expected))
                mock(m.perf, 'check_abi'); mock(m.perf, 'free_memory', return_value=self.result(m)['memory'])
                mock(m, 'active_flags', return_value=data['active'])
                native = mock(m.raw, 'capture', side_effect=capture)
                status = m.run_sampler(EXPECTED, read_fd, report_fd, allow_sample=True)
            output = os.read(out_fd, 65536)
            rows = [json.loads(line) for line in output.splitlines()]
            return status, rows, native, phases
        finally:
            for fd in (write_fd, out_fd):
                if fd is not None: os.close(fd)

    def test_worker_default_off_before_io(self):
        m = self.load()
        with patch.object(m, 'checked_state') as state, patch.object(m.os, 'set_blocking') as io_call:
            for value in (False, None, 1, 'true'):
                with self.assertRaises(ValueError): m.run_sampler({}, -1, -1, allow_sample=value)
            with self.assertRaises(ValueError): m.run_sampler({}, -1, -1)
            state.assert_not_called(); io_call.assert_not_called()

    def test_worker_checks_state_and_brackets_capture(self):
        status, rows, native, phases = self.exercise_worker()
        self.assertEqual(status, 0); self.assertEqual([r['event'] for r in rows], ['ready', 'finished'])
        self.assertEqual(phases, ['state', 'state', 'capture', 'state'])
        self.assertEqual(rows[-1]['status'], 'sampled'); self.assertEqual(len(rows[-1]['flags']), 3)
        native.assert_called_once()

    def test_worker_deadline_parent_loss_and_inactive_flags_reject(self):
        changes = [lambda d: d.update(expire=True), lambda d: d.update(die=True),
                   lambda d: d.update(active={**ACTIVE, 'dv_video_on': 0})]
        for change in changes:
            with self.subTest(change=change):
                status, rows, native, _ = self.exercise_worker(change=change)
                self.assertEqual(status, 1); self.assertEqual(rows[-1]['status'], 'failed')
                self.assertNotIn('sample', rows[-1]); native.assert_called_once()
        status, rows, native, _ = self.exercise_worker(closed=True)
        self.assertEqual(status, 1); native.assert_not_called()

    def test_worker_rejects_invalid_or_unbounded_deadlines_before_capture(self):
        for command in ({'deadline_ns': True}, {'deadline_ns': 30_000_000_000},
                        {'deadline_ns': 2_000_000_000}, {'deadline_ns': 20_000_000_000, 'extra': 'PRIVATE'}):
            with self.subTest(command=command):
                status, rows, native, _ = self.exercise_worker(command=command)
                self.assertEqual(status, 1); native.assert_not_called()
                self.assertNotIn('PRIVATE', json.dumps(rows))

    def test_success_schema_rejects_private_loss_and_type_drift(self):
        m = self.load(); valid = self.result(m)
        self.assertEqual(m.checked_result(valid, m.state_hash(EXPECTED)), valid)
        changes = [lambda d: d['sample']['samples'][0].update(pid=1234),
                   lambda d: d['sample'].update(ok=1),
                   lambda d: d['sample']['counter'].update(count=2),
                   lambda d: d['sample'].update(head_after_copy=81),
                   lambda d: d['sample']['samples'][0].update(label='PRIVATE'),
                   lambda d: d['sample'].update(cleanup_errors=[{'resource': 'fd'}]),
                   lambda d: d['flags'][1]['values'].update(dv_video_on=0),
                   lambda d: d.update(state_sha256='c'*64)]
        for change in changes:
            bad = copy.deepcopy(valid); change(bad)
            with self.subTest(change=change), self.assertRaises(ValueError):
                m.checked_result(bad, m.state_hash(EXPECTED))

    def test_worker_rejects_capture_finishing_after_common_deadline(self):
        status, rows, native, _ = self.exercise_worker(change=lambda d: d.update(late=True))
        self.assertEqual(status, 1); self.assertEqual(rows[-1]['status'], 'failed')
        self.assertNotIn('sample', rows[-1]); native.assert_called_once()

    def spawn(self, m, *, result=None, extra='', unsolicited=False, stale=False, validator=None):
        digest = m.state_hash(EXPECTED)
        final = self.result(m) if result is None else result
        script = '''import json, signal, sys, time
signal.alarm(5)
print(json.dumps(dict(event='ready', state_sha256=DIGEST)), flush=True)
if not UNSOLICITED:
    command=sys.stdin.buffer.readline()
    if not command: sys.exit(0)
    assert set(json.loads(command))=={'deadline_ns'}
if not STALE and FINAL.get('status')=='sampled':
    stamp=time.monotonic_ns()
    for index, item in enumerate(FINAL['flags']): item['monotonic_ns']=stamp+index
    FINAL['sample']['enable_to_disable_ns']=1
    FINAL['sample']['counter']['time_enabled_ns']=1
    FINAL['sample']['counter']['time_running_ns']=1
print(json.dumps(FINAL), flush=True)
sys.stdout.write(EXTRA);sys.stdout.flush()
'''
        source = '\n'.join(f'{k}={v!r}' for k,v in dict(DIGEST=digest, FINAL=final,
                    EXTRA=extra, UNSOLICITED=unsolicited, STALE=stale).items())+'\n'+script
        process = subprocess.Popen([sys.executable, '-I', '-S', '-u', '-c', source],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            start_new_session=True, close_fds=True)
        options = {} if validator is None else dict(result_validator=validator)
        return m.Sampler(process, digest, **options)

    def test_monitor_strict_result_validator_hook(self):
        import inspect
        m=self.load()
        self.assertIn('result_validator',inspect.signature(m.Sampler).parameters)
        seen=[]
        def validate(event,digest):
            seen.append(digest)
            if event.pop('native_fixture',None) is not True:raise ValueError('PRIVATE')
            return m.checked_result(event,digest)
        packet=self.result(m);packet['native_fixture']=True
        monitor=self.spawn(m,result=packet,validator=validate);monitor.wait_ready()
        monitor.start(time.monotonic_ns()+15_000_000_000);out=monitor.finish()
        self.assertEqual(seen,[m.state_hash(EXPECTED)]);self.assertIsNone(out['error']);self.assertTrue(out['reaped'])
        for validator in (1,lambda event,digest:(_ for _ in ()).throw(ValueError('PRIVATE'))):
            monitor=self.spawn(m,validator=validator)
            try:
                monitor.wait_ready();monitor.start(time.monotonic_ns()+15_000_000_000)
            except ValueError:pass
            out=monitor.finish();self.assertIsNotNone(out['error']);self.assertTrue(out['reaped'])
            self.assertNotIn('PRIVATE',json.dumps(out))

    def test_monitor_one_trigger_and_exact_terminal_eof_reaping(self):
        m = self.load(); monitor = self.spawn(m)
        monitor.wait_ready()
        monitor.start(time.monotonic_ns()+15_000_000_000)
        with self.assertRaises(ValueError): monitor.start(time.monotonic_ns()+15_000_000_000)
        result = monitor.finish()
        self.assertTrue(result['trigger_sent']); self.assertTrue(result['reaped'])
        self.assertEqual(result['exit_code'], 0); self.assertIsNone(result['error'])
        self.assertEqual(result['result']['status'], 'sampled')

    def test_monitor_rejects_duplicate_trailing_and_unsolicited_results(self):
        m = self.load()
        for options in (dict(extra='{}\n'), dict(extra='PRIVATE'), dict(unsolicited=True)):
            with self.subTest(options=options):
                monitor = self.spawn(m, **options)
                try:
                    monitor.wait_ready()
                    if not options.get('unsolicited'): monitor.start(time.monotonic_ns()+15_000_000_000)
                except ValueError: pass
                result = monitor.finish()
                self.assertIsNotNone(result['error']); self.assertTrue(result['reaped'])
                self.assertNotIn('PRIVATE', json.dumps(result))

    def test_revocation_is_idempotent_and_prevents_any_trigger(self):
        m = self.load(); self.assertTrue(hasattr(m.Sampler, 'revoke'), 'sampler revocation missing')
        monitor = self.spawn(m); monitor.wait_ready()
        monitor.revoke(); monitor.revoke()
        self.assertTrue(monitor.process.stdin.closed)
        with self.assertRaises(ValueError): monitor.start(time.monotonic_ns()+15_000_000_000)
        result = monitor.finish()
        self.assertFalse(result['trigger_attempted']); self.assertTrue(result['reaped'])
        self.assertTrue(result['lease_revoke_attempted'])

    def test_monitor_finish_interruption_still_closes_and_reaps(self):
        m = self.load(); monitor = self.spawn(m); monitor.wait_ready()
        interrupted = False
        try:
            with patch.object(monitor, 'poll', return_value=True), \
                 patch.object(m.select, 'select', side_effect=KeyboardInterrupt):
                try:
                    result = monitor.finish()
                except KeyboardInterrupt:
                    interrupted = True
            self.assertFalse(interrupted, 'finish interruption escaped before cleanup/reaping')
            self.assertTrue(monitor.process.stdout.closed)
            self.assertTrue(result['reaped']); self.assertIsNotNone(result['error'])
        finally:
            monitor.process.stdin.close(); monitor.process.stdout.close(); monitor.process.wait(timeout=5)

    def test_monitor_rejects_uncorrelated_capture_times(self):
        m = self.load(); monitor = self.spawn(m, stale=True); monitor.wait_ready()
        monitor.start(time.monotonic_ns()+15_000_000_000)
        result = monitor.finish()
        self.assertIsNotNone(result['error']); self.assertTrue(result['reaped'])

    def test_ambiguous_trigger_never_replayed(self):
        m = self.load(); monitor = self.spawn(m); monitor.wait_ready()
        original = os.write; writes = []
        def ambiguous(fd, data):
            writes.append(data); original(fd, data); raise KeyboardInterrupt('PRIVATE')
        with patch.object(m.os, 'write', side_effect=ambiguous), self.assertRaises(ValueError):
            monitor.start(time.monotonic_ns()+15_000_000_000)
        with self.assertRaises(ValueError): monitor.start(time.monotonic_ns()+15_000_000_000)
        result = monitor.finish()
        self.assertEqual(len(writes), 1); self.assertTrue(result['trigger_attempted'])
        self.assertFalse(result['trigger_sent']); self.assertEqual(result['error'], 'trigger_uncertain')
        self.assertTrue(result['reaped']); self.assertNotIn('PRIVATE', json.dumps(result))


if __name__ == '__main__': unittest.main()
