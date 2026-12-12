# SPDX-License-Identifier: GPL-2.0-only OR MIT
"""Synthetic RPC/clock tests only; never connect to Kodi or open media."""
import importlib
import inspect
import json
import os
import select
import socket
import subprocess
import sys
import threading
from pathlib import Path
import unittest
from unittest.mock import patch

from test_device_kodi import player_responses

SOURCE = Path(__file__).resolve().parents[1] / 'tools' / 'device_playback.py'
FLAGS = ('Player', 'Playlist', 'GUI', 'System', 'VideoLibrary', 'AudioLibrary',
         'Application', 'Input', 'PVR', 'Other', 'Info', 'Sources')


def reply(identifier, result):
    return dict(jsonrpc='2.0', id=identifier, result=result)


def final_event(**changes):
    value = dict(event='finished', status='not_started', owned_start=False, open_bytes=0,
        open_complete=False, stop_written=False, stop_reason=None, failure=None,
        received_bytes=0, notifications_discarded=0, arm_to_stop_write_seconds=None,
        bounded_kernel_teardown=False, control_cleanup_errors=[])
    value.update(changes)
    return value


class TrialTests(unittest.TestCase):
    def load(self):
        self.assertTrue(SOURCE.exists(), 'offline playback guard missing')
        return importlib.import_module('tools.device_playback')

    def ready(self, **options):
        module = self.load()
        rows = player_responses()
        rows[0]['result']['version'] = dict(major=22, minor=0,
            revision='4665ec22a4095ede758672c5d199802ce7efe916', tag='releasecandidate', tagversion='1')
        guard = module.Trial('/selected.mkv', rows[0]['result'], 0, allow_open=True, **options)
        requests = self.write(guard, 0)
        self.assertEqual(len(requests), 7)
        self.assertNotIn('JSONRPC.SetConfiguration', [row['method'] for row in requests])
        guard.receive(json.dumps(rows).encode(), .005)
        self.assertFalse(guard.ready)
        configuration = self.write(guard, .01)
        self.assertEqual(configuration, [dict(jsonrpc='2.0', id=8, method='JSONRPC.SetConfiguration',
            params=dict(notifications={key: False for key in FLAGS}))])
        guard.receive(json.dumps([reply(8, dict(notifications={key: False for key in FLAGS}))]).encode(), .015)
        self.assertTrue(guard.ready)
        return guard

    def write(self, guard, now):
        value = json.loads(guard.outgoing)
        guard.sent(len(guard.outgoing), now)
        return value

    def progress(self, guard, now, milliseconds):
        request = self.write(guard, now)
        self.assertEqual([r['method'] for r in request], ['Player.GetActivePlayers', 'Player.GetProperties'])
        properties = dict(speed=1, time=dict(hours=0, minutes=0, seconds=milliseconds // 1000,
                                             milliseconds=milliseconds % 1000))
        rows = [reply(request[0]['id'], [dict(playerid=1, type='video', playertype='internal')]),
                reply(request[1]['id'], properties)]
        guard.receive(json.dumps(rows).encode(), now)

    def owned(self, **options):
        guard = self.ready(**options); guard.start(.1)
        opening = self.write(guard, .1)
        self.assertEqual(opening, dict(jsonrpc='2.0', method='Player.Open',
            params=dict(item=dict(file='/selected.mkv'), options=dict(playername='VideoPlayer', resume=False))))
        self.progress(guard, .2, 1000)
        guard.tick(.8)
        self.progress(guard, .8, 1500)
        request = self.write(guard, .8)
        self.assertEqual(request[0]['method'], 'Player.GetItem')
        guard.receive(json.dumps([reply(request[0]['id'], dict(item=dict(type='unknown',
            label='private-label', file='/selected.mkv')))]).encode(), .9)
        self.assertFalse(guard.owned_start)
        guard.tick(1.5); self.progress(guard, 1.5, 2000)
        request = self.write(guard, 1.5)
        guard.receive(json.dumps([reply(request[0]['id'], dict(item=dict(type='unknown',
            label='private-label', file='/selected.mkv')))]).encode(), 1.6)
        self.assertTrue(guard.owned_start)
        self.assertEqual(guard.outgoing, b'')
        return guard

    def finish_idle(self, guard, now):
        request = self.write(guard, now)
        self.assertEqual([r['method'] for r in request],
            ['Player.Stop', 'XBMC.GetInfoBooleans', 'Player.GetActivePlayers'])
        self.assertNotIn('id', request[0])
        guard.receive(json.dumps([reply(request[1]['id'], {'Player.HasMedia': False}),
                                  reply(request[2]['id'], [])]).encode(), now + .01)

    def test_opt_in_stop_request_clock_is_before_queue_and_never_overwritten(self):
        module = self.load()
        guard = self.owned(report_stop_clock=True)
        with patch.object(module.time, 'monotonic_ns', return_value=123456789) as clock:
            guard.tick(2, lease_alive=False)
            guard.tick(3, lease_alive=False)
            self.assertEqual(guard.stop_requested_monotonic_ns, 123456789)
            clock.assert_called_once()
        self.finish_idle(guard, 3)
        event = dict(event='finished', **guard.result, control_cleanup_errors=[])
        self.assertEqual(module.checked_final(event)['stop_requested_monotonic_ns'], 123456789)
        for value in (None, True, 0, -1, 1.0, 1 << 63, 'private'):
            with self.subTest(value=value), self.assertRaises(ValueError):
                module.checked_final(dict(event, stop_requested_monotonic_ns=value))
        legacy = self.owned(); legacy.tick(2, lease_alive=False); self.finish_idle(legacy, 2)
        self.assertNotIn('stop_requested_monotonic_ns', legacy.result)
        for value in (None, 1, 'true'):
            with self.subTest(value=value), self.assertRaises(ValueError):
                module.Trial('/selected.mkv', {}, 0, report_stop_clock=value)

    def test_stop_clock_failure_cannot_suppress_stop(self):
        module = self.load(); guard = self.owned(report_stop_clock=True)
        with patch.object(module.time, 'monotonic_ns', side_effect=KeyboardInterrupt):
            guard.tick(2, lease_alive=False)
        self.finish_idle(guard, 2)
        self.assertTrue(guard.result['stop_written'])
        self.assertIsNone(guard.result['stop_requested_monotonic_ns'])
        with self.assertRaises(ValueError):
            module.checked_final(dict(event='finished', **guard.result, control_cleanup_errors=[]))

    def test_supervisor_refuses_non_detached_child_before_configuration(self):
        module = self.load()
        self.assertTrue(hasattr(module, 'supervise_guard'), 'detached guardian supervisor missing')
        script = '''import json, sys
line=sys.stdin.buffer.readline()
if line:
    print(json.dumps(dict(event='ready', context={})), flush=True)
    sys.stdin.buffer.read()
    print(json.dumps(dict(FINISH, status='not_started', open_bytes=0, control_cleanup_errors=[])), flush=True)
'''
        process = subprocess.Popen([sys.executable, '-I', '-S', '-u', '-c', 'FINISH = ' + repr(final_event()) + '\n' + script],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        result = module.supervise_guard(process, dict(target='/selected.mkv', application={}))
        self.assertFalse(result['ready']); self.assertFalse(result['go_attempted'])
        self.assertEqual(result['error'], 'controller_protocol')
        self.assertTrue(result['guard_reaped']); self.assertEqual(result['guard_exit_code'], 0)

    def test_supervisor_no_go_closes_lease_and_reaps(self):
        module = self.load()
        self.assertTrue(hasattr(module, 'supervise_guard'), 'detached guardian supervisor missing')
        script = '''import json, sys
json.loads(sys.stdin.buffer.readline())
print(json.dumps(dict(event='ready', context={})), flush=True)
received=sys.stdin.buffer.read()
assert b'G' not in received
print(json.dumps(dict(FINISH, status='not_started', open_bytes=0, control_cleanup_errors=[])), flush=True)
'''
        process = subprocess.Popen([sys.executable, '-I', '-S', '-u', '-c', 'FINISH = ' + repr(final_event()) + '\n' + script],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, start_new_session=True)
        result = module.supervise_guard(process, dict(target='/selected.mkv', application={}))
        self.assertTrue(result['ready']); self.assertFalse(result['go_attempted'])
        self.assertTrue(result['guard_reaped']); self.assertEqual(result['guard_exit_code'], 0)
        self.assertIsNone(result['error']); self.assertEqual(result['guard_result']['status'], 'not_started')

    def test_supervisor_one_go_and_owned_callback(self):
        module = self.load()
        self.assertTrue(hasattr(module, 'supervise_guard'), 'detached guardian supervisor missing')
        script = '''import json, sys
json.loads(sys.stdin.buffer.readline())
print(json.dumps(dict(event='ready', context={})), flush=True)
received=b''
while b'G' not in received:
    value=sys.stdin.buffer.read(1)
    assert value
    received+=value
print(json.dumps(dict(event='owned_start', progress_ms=1000)), flush=True)
print(json.dumps(dict(FINISH, status='observed_start_then_idle', owned_start=True,
    open_bytes=1, open_complete=True, stop_written=True, stop_reason='deadline',
    received_bytes=1, arm_to_stop_write_seconds=.1, control_cleanup_errors=[])), flush=True)
received+=sys.stdin.buffer.read()
assert received.count(b'G')==1
'''
        process = subprocess.Popen([sys.executable, '-I', '-S', '-u', '-c', 'FINISH = ' + repr(final_event()) + '\n' + script],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, start_new_session=True)
        calls = []
        result = module.supervise_guard(process, dict(target='/selected.mkv', application={}),
            allow_open=True, before_go=lambda context: calls.append('gate') or True,
            on_started=lambda event: calls.append(event['progress_ms']))
        self.assertEqual(calls, ['gate', 1000]); self.assertTrue(result['go_sent'])
        self.assertTrue(result['guard_reaped']); self.assertEqual(result['guard_exit_code'], 0)
        self.assertIsNone(result['error'])

    def test_continuation_gate_keeps_heartbeats_then_drains_terminal_on_failure(self):
        module = self.load()
        self.assertIn('should_continue', inspect.signature(module.supervise_guard).parameters)
        script = '''import json, signal, sys
signal.alarm(5)
json.loads(sys.stdin.buffer.readline())
print(json.dumps(dict(event='ready', context={})), flush=True)
received=b''
while b'G' not in received:
    value=sys.stdin.buffer.read(1)
    assert value
    received+=value
print(json.dumps(dict(event='owned_start', progress_ms=1000)), flush=True)
received+=sys.stdin.buffer.read()
assert received.count(b'G')==1 and b'.' in received
print(json.dumps(FINISH), flush=True)
'''
        final = final_event(status='observed_start_then_idle', owned_start=True,
            open_bytes=1, open_complete=True, stop_written=True, stop_reason='lease_lost',
            received_bytes=1, arm_to_stop_write_seconds=1.0)
        for rejected in (False, 1, KeyboardInterrupt('PRIVATE_SENTINEL')):
            with self.subTest(rejected=type(rejected).__name__):
                calls = []
                def monitor():
                    calls.append(True)
                    if len(calls) < 15:
                        return True
                    if isinstance(rejected, BaseException):
                        raise rejected
                    return rejected
                process = subprocess.Popen([sys.executable, '-I', '-S', '-u', '-c',
                    'FINISH = ' + repr(final) + '\n' + script], stdin=subprocess.PIPE,
                    stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, start_new_session=True)
                result = module.supervise_guard(process, dict(target='/selected.mkv', application={}),
                    allow_open=True, before_go=lambda context: True, on_started=lambda event: None,
                    should_continue=monitor)
                self.assertEqual(len(calls), 15)
                self.assertTrue(result['guard_reaped']); self.assertEqual(result['guard_exit_code'], 0)
                self.assertEqual(result['guard_result'], {key: value for key, value in final.items()
                                                         if key != 'event'})
                self.assertEqual(result['error'], 'continuation_failed' if isinstance(rejected, BaseException)
                                 else 'continuation_rejected')
                self.assertNotIn('PRIVATE_SENTINEL', json.dumps(result))

    def test_completion_requests_clean_stop_without_masking_terminal_errors(self):
        module=self.load()
        self.assertIn('stop_when',inspect.signature(module.supervise_guard).parameters)
        script='''import json,signal,sys
signal.alarm(5)
json.loads(sys.stdin.buffer.readline())
print(json.dumps(dict(event='ready',context={})),flush=True)
while sys.stdin.buffer.read(1)!=b'G':pass
print(json.dumps(dict(event='owned_start',progress_ms=1000)),flush=True)
sys.stdin.buffer.read()
if MODE!='missing':print(json.dumps(FINISH),flush=True)
if MODE=='trailing':print('PRIVATE',flush=True)
'''
        final=final_event(status='observed_start_then_idle',owned_start=True,open_bytes=1,
            open_complete=True,stop_written=True,stop_reason='lease_lost',received_bytes=1,
            arm_to_stop_write_seconds=.1)
        for mode in ('normal','trailing','missing'):
            with self.subTest(mode=mode):
                process=subprocess.Popen([sys.executable,'-I','-S','-u','-c',
                    'FINISH='+repr(final)+'\nMODE='+repr(mode)+'\n'+script],stdin=subprocess.PIPE,
                    stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,start_new_session=True)
                owned=[];revoked=[]
                result=module.supervise_guard(process,dict(target='/selected.mkv',application={}),
                    allow_open=True,before_go=lambda c:True,on_started=owned.append,
                    should_continue=lambda:True,stop_when=lambda:bool(owned),on_revoke=lambda:revoked.append(True))
                self.assertTrue(result['guard_reaped']);self.assertEqual(result['guard_exit_code'],0)
                self.assertEqual(revoked,[True]);self.assertTrue(result['go_sent'])
                if mode=='normal':self.assertIsNone(result['error'])
                else:self.assertIsNotNone(result['error'])
                self.assertNotIn('PRIVATE',json.dumps(result))

    def test_completion_failure_and_rejection_still_drain_guardian(self):
        module=self.load();self.assertIn('stop_when',inspect.signature(module.supervise_guard).parameters)
        script='''import json,signal,sys
signal.alarm(5)
json.loads(sys.stdin.buffer.readline())
print(json.dumps(dict(event='ready',context={})),flush=True)
received=sys.stdin.buffer.read()
if b'G' in received:
    print(json.dumps(dict(event='owned_start',progress_ms=1000)),flush=True)
print(json.dumps(FINISH),flush=True)
'''
        final=final_event(status='observed_start_then_idle',owned_start=True,open_bytes=1,
            open_complete=True,stop_written=True,stop_reason='lease_lost',received_bytes=1,
            arm_to_stop_write_seconds=.1)
        for invalid in (1,KeyboardInterrupt('PRIVATE'),None):
            calls=[]
            def stop():
                calls.append(True)
                if isinstance(invalid,BaseException):raise invalid
                return invalid
            process=subprocess.Popen([sys.executable,'-I','-S','-u','-c','FINISH='+repr(final)+'\n'+script],
                stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,start_new_session=True)
            result=module.supervise_guard(process,dict(target='/selected.mkv',application={}),
                allow_open=True,before_go=lambda c:True,on_started=lambda e:None,
                should_continue=lambda:invalid is not None,stop_when=stop)
            self.assertTrue(result['guard_reaped']);self.assertEqual(result['guard_exit_code'],0)
            self.assertEqual(result['error'],'continuation_rejected' if invalid is None else 'completion_failed')
            self.assertEqual(len(calls),0 if invalid is None else 1)
            self.assertNotIn('PRIVATE',json.dumps(result))

    def test_invalid_continuation_gate_refuses_configuration(self):
        module = self.load()
        self.assertIn('should_continue', inspect.signature(module.supervise_guard).parameters)
        process = subprocess.Popen([sys.executable, '-I', '-S', '-u', '-c',
            'import sys; sys.exit(3 if sys.stdin.buffer.read() else 0)'],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, start_new_session=True)
        result = module.supervise_guard(process, dict(target='/selected.mkv', application={}),
            should_continue=True)
        self.assertFalse(result['go_attempted']); self.assertFalse(result['ready'])
        self.assertTrue(result['guard_reaped']); self.assertEqual(result['guard_exit_code'], 0)
        self.assertEqual(result['error'], 'controller_protocol')

    def test_late_owned_start_after_revocation_never_triggers_sampling(self):
        module = self.load()
        script = '''import json, sys
json.loads(sys.stdin.buffer.readline())
print(json.dumps(dict(event='ready', context={})), flush=True)
received=sys.stdin.buffer.read()
assert received.count(b'G')==1
print(json.dumps(dict(event='owned_start', progress_ms=1000)), flush=True)
print(json.dumps(FINISH), flush=True)
'''
        final = final_event(status='observed_start_then_idle', owned_start=True,
            open_bytes=1, open_complete=True, stop_written=True, stop_reason='lease_lost',
            received_bytes=1, arm_to_stop_write_seconds=.1)
        process = subprocess.Popen([sys.executable, '-I', '-S', '-u', '-c',
            'FINISH = ' + repr(final) + '\n' + script], stdin=subprocess.PIPE,
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, start_new_session=True)
        original = os.write; started = []
        def ambiguous(fd, data):
            count = original(fd, data)
            if data == b'G': raise KeyboardInterrupt()
            return count
        with patch.object(module.os, 'write', side_effect=ambiguous):
            result = module.supervise_guard(process, dict(target='/selected.mkv', application={}),
                allow_open=True, before_go=lambda context: True, on_started=started.append)
        self.assertEqual(started, [], 'late ownership evidence started new work after revocation')
        self.assertTrue(result['owned_start_observed']); self.assertTrue(result['guard_reaped'])
        self.assertEqual(result['guard_exit_code'], 0)
        self.assertEqual(result['error'], 'go_write_uncertain')

    def test_revocation_notifies_sampler_once_before_terminal_drain(self):
        module = self.load()
        self.assertIn('on_revoke', inspect.signature(module.supervise_guard).parameters)
        script = '''import json, sys
json.loads(sys.stdin.buffer.readline())
print(json.dumps(dict(event='ready', context={})), flush=True)
assert b'G' not in sys.stdin.buffer.read()
print(json.dumps(FINISH), flush=True)
'''
        process = subprocess.Popen([sys.executable, '-I', '-S', '-u', '-c',
            'FINISH = ' + repr(final_event()) + '\n' + script], stdin=subprocess.PIPE,
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, start_new_session=True)
        calls = []
        result = module.supervise_guard(process, dict(target='/selected.mkv', application={}),
            on_revoke=lambda: calls.append('revoked'))
        self.assertEqual(calls, ['revoked']); self.assertTrue(result['guard_reaped'])
        self.assertEqual(result['guard_exit_code'], 0); self.assertIsNone(result['error'])

    def test_ambiguous_go_write_is_never_replayed(self):
        module = self.load()
        script = '''import json, sys
json.loads(sys.stdin.buffer.readline())
print(json.dumps(dict(event='ready', context={})), flush=True)
received=b''
while True:
    value=sys.stdin.buffer.read(1)
    if not value: break
    received+=value
    if received.count(b'G')>1: break
print(json.dumps(dict(FINISH, status='unresolved_possible_pending_open',
    open_bytes=1, control_cleanup_errors=[])), flush=True)
assert received.count(b'G')==1
'''
        process = subprocess.Popen([sys.executable, '-I', '-S', '-u', '-c', 'FINISH = ' + repr(final_event()) + '\n' + script],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, start_new_session=True)
        real_write = os.write; sent = []
        def interrupted(fd, data):
            count = real_write(fd, data)
            if data == b'G':
                sent.append(data)
                if len(sent) == 1: raise InterruptedError('delivered then interrupted')
            return count
        with patch.object(module.os, 'write', side_effect=interrupted):
            result = module.supervise_guard(process, dict(target='/selected.mkv', application={}),
                allow_open=True, before_go=lambda context: True, on_started=lambda event: None)
        self.assertEqual(sent, [b'G'])
        self.assertTrue(result['go_attempted']); self.assertFalse(result['go_sent'])
        self.assertEqual(result['error'], 'go_write_uncertain')
        self.assertTrue(result['guard_reaped']); self.assertEqual(result['guard_exit_code'], 0)

    def test_supervisor_rejects_malformed_and_duplicate_final_reports(self):
        module = self.load()
        cases = [[dict(event='finished', status='not_started')],
                 [final_event(failure='PRIVATE_SENTINEL')],
                 [final_event(received_bytes='PRIVATE_SENTINEL')],
                 [final_event(bounded_kernel_teardown=True)],
                 [final_event(), final_event()]]
        for frames in cases:
            with self.subTest(frames=frames):
                output = ''.join(json.dumps(frame) + '\n' for frame in frames)
                script = '''import json, sys
json.loads(sys.stdin.buffer.readline())
print(json.dumps(dict(event='ready', context={})), flush=True)
sys.stdin.buffer.read()
sys.stdout.write(OUTPUT); sys.stdout.flush()
'''.replace('OUTPUT', repr(output))
                process = subprocess.Popen([sys.executable, '-I', '-S', '-u', '-c', 'FINISH = ' + repr(final_event()) + '\n' + script],
                    stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, start_new_session=True)
                result = module.supervise_guard(process, dict(target='/selected.mkv', application={}))
                self.assertEqual(result['error'], 'controller_protocol')
                self.assertNotIn('PRIVATE_SENTINEL', json.dumps(result))
                self.assertFalse(result['go_attempted']); self.assertTrue(result['guard_reaped'])

    def test_supervisor_callback_failure_never_sends_go(self):
        module = self.load()
        self.assertTrue(hasattr(module, 'supervise_guard'), 'detached guardian supervisor missing')
        script = '''import json, sys
json.loads(sys.stdin.buffer.readline())
print(json.dumps(dict(event='ready', context={})), flush=True)
assert b'G' not in sys.stdin.buffer.read()
print(json.dumps(dict(FINISH, status='not_started', open_bytes=0, control_cleanup_errors=[])), flush=True)
'''
        process = subprocess.Popen([sys.executable, '-I', '-S', '-u', '-c', 'FINISH = ' + repr(final_event()) + '\n' + script],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, start_new_session=True)
        def interrupted(context): raise KeyboardInterrupt()
        result = module.supervise_guard(process, dict(target='/selected.mkv', application={}),
            allow_open=True, before_go=interrupted, on_started=lambda event: None)
        self.assertFalse(result['go_attempted']); self.assertTrue(result['guard_reaped'])
        self.assertEqual(result['error'], 'controller_interrupted')
        self.assertEqual(result['guard_result']['status'], 'not_started')

    def test_supervisor_rejects_oversized_report_without_go(self):
        module = self.load()
        self.assertTrue(hasattr(module, 'supervise_guard'), 'detached guardian supervisor missing')
        script = '''import sys
sys.stdin.buffer.readline()
try: print('x'*20000, flush=True)
except BrokenPipeError: pass
assert b'G' not in sys.stdin.buffer.read()
'''
        process = subprocess.Popen([sys.executable, '-I', '-S', '-u', '-c', 'FINISH = ' + repr(final_event()) + '\n' + script],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, start_new_session=True)
        result = module.supervise_guard(process, dict(target='/selected.mkv', application={}))
        self.assertFalse(result['go_attempted']); self.assertTrue(result['guard_reaped'])
        self.assertEqual(result['error'], 'controller_protocol')

    def test_default_guard_cannot_open_even_after_ready(self):
        module = self.load(); rows = player_responses()
        guard = module.Trial('/selected.mkv', rows[0]['result'], 0)
        self.write(guard, 0); guard.receive(json.dumps(rows).encode(), .005)
        self.write(guard, .01)
        guard.receive(json.dumps([reply(8, dict(notifications={key: False for key in FLAGS}))]).encode(), .015)
        self.assertTrue(guard.ready)
        with self.assertRaises(ValueError): guard.start(.1)
        self.assertEqual(guard.outgoing, b'')
        self.assertEqual(guard.open_bytes, 0)

    def test_app_admission_precedes_connection_configuration(self):
        module = self.load(); rows = player_responses()
        expected = json.loads(json.dumps(rows[0]['result']))
        guard = module.Trial('/selected.mkv', expected, 0)
        first = self.write(guard, 0)
        self.assertNotIn('JSONRPC.SetConfiguration', [row['method'] for row in first])
        rows[0]['result']['version']['revision'] = 'unexpected'
        guard.receive(json.dumps(rows).encode(), .01)
        self.assertEqual(guard.result['status'], 'not_admitted')
        self.assertEqual(guard.outgoing, b'')

    def test_owned_progress_then_stop_and_idle_is_narrow_success(self):
        guard = self.owned(); guard.tick(20.1); self.finish_idle(guard, 20.1)
        self.assertEqual(guard.result['status'], 'observed_start_then_idle')
        self.assertTrue(guard.result['stop_written'])
        self.assertNotIn('private-label', json.dumps(guard.result))
        self.assertNotIn('/selected.mkv', json.dumps(guard.result))
        self.assertFalse(guard.result['bounded_kernel_teardown'])

    def test_idle_barrier_without_owned_start_remains_pending_open(self):
        guard = self.ready(); guard.start(.1); self.write(guard, .1)
        guard.tick(20.1); self.finish_idle(guard, 20.1)
        self.assertEqual(guard.result['status'], 'unresolved_possible_pending_open')

    def test_deadline_does_not_wait_for_stalled_poll_reply(self):
        guard = self.ready(); guard.start(.1); self.write(guard, .1)
        pending = self.write(guard, .2)
        guard.tick(20.1)
        self.assertEqual(json.loads(guard.outgoing)[0]['method'], 'Player.Stop')
        guard.receive(json.dumps([reply(pending[0]['id'], []),
            dict(jsonrpc='2.0', id=pending[1]['id'], error=dict(code=-32100, message='private'))]).encode(), 20.2)
        self.finish_idle(guard, 20.3)
        self.assertEqual(guard.result['status'], 'unresolved_possible_pending_open')

    def test_parent_loss_abandons_partial_open_without_corrupt_stop_append(self):
        guard = self.ready(); guard.start(.1)
        guard.sent(7, .1); guard.tick(.2, lease_alive=False)
        self.assertEqual(guard.outgoing, b'')
        self.assertEqual(guard.result['status'], 'unresolved_partial_open')
        self.assertFalse(guard.result['stop_written'])

    def test_parent_loss_after_owned_start_requests_stop(self):
        guard = self.owned(); guard.tick(2, lease_alive=False)
        self.assertEqual(json.loads(guard.outgoing)[0]['method'], 'Player.Stop')
        self.finish_idle(guard, 2)
        self.assertEqual(guard.result['status'], 'observed_start_then_idle')
        self.assertEqual(guard.result['stop_reason'], 'lease_lost')

    def test_start_cannot_be_replayed(self):
        guard = self.ready(); guard.start(.1); original = guard.outgoing
        with self.assertRaises(ValueError): guard.start(.2)
        self.assertEqual(guard.outgoing, original)

    def test_wrong_item_never_establishes_ownership(self):
        guard = self.ready(); guard.start(.1); self.write(guard, .1)
        self.progress(guard, .2, 1000); guard.tick(.8); self.progress(guard, .8, 1500)
        request = self.write(guard, .8)
        guard.receive(json.dumps([reply(request[0]['id'], dict(item=dict(type='unknown',
            label='other-private', file='/other-private.mkv')))]).encode(), .9)
        self.assertFalse(guard.owned_start)
        self.assertNotIn('other-private', json.dumps(guard.result))

    def test_notification_zero_is_not_false_admission(self):
        module = self.load(); rows = player_responses()
        guard = module.Trial('/selected.mkv', rows[0]['result'], 0)
        self.write(guard, 0)
        guard.receive(json.dumps(rows).encode(), .005)
        self.write(guard, .01)
        flags = {key: False for key in FLAGS}; flags['Player'] = 0
        guard.receive(json.dumps([reply(8, dict(notifications=flags))]).encode(), .015)
        self.assertFalse(guard.ready)
        self.assertEqual(guard.result['status'], 'not_admitted')

    def test_numeric_zero_is_not_stopped_boolean(self):
        guard = self.owned(); guard.tick(20.1); request = self.write(guard, 20.1)
        guard.receive(json.dumps([reply(request[1]['id'], {'Player.HasMedia': 0}),
                                  reply(request[2]['id'], [])]).encode(), 20.2)
        self.assertNotEqual(guard.result['status'], 'observed_start_then_idle')

    def test_boolean_playerid_is_not_owned_video(self):
        guard = self.ready(); guard.start(.1); self.write(guard, .1)
        request = self.write(guard, .2)
        rows = [reply(request[0]['id'], [dict(playerid=True, type='video', playertype='internal')]),
            reply(request[1]['id'], dict(speed=1, time=dict(hours=0, minutes=0, seconds=1, milliseconds=0)))]
        guard.receive(json.dumps(rows).encode(), .2)
        self.assertIsNotNone(guard.failure)

    def test_item_match_must_bracket_fresh_advancing_progress(self):
        guard = self.ready(); guard.start(.1); self.write(guard, .1)
        self.progress(guard, .2, 1000); guard.tick(.8); self.progress(guard, .8, 1500)
        request = self.write(guard, .8)
        guard.receive(json.dumps([reply(request[0]['id'], dict(item=dict(type='unknown',
            label='private-label', file='/selected.mkv')))]).encode(), .9)
        self.assertFalse(guard.owned_start)
        guard.tick(1.5); self.progress(guard, 1.5, 2000)
        request = self.write(guard, 1.5)
        guard.receive(json.dumps([reply(request[0]['id'], dict(item=dict(type='unknown',
            label='private-label', file='/selected.mkv')))]).encode(), 1.6)
        self.assertTrue(guard.owned_start)

    def test_wire_interval_is_reported_not_claimed_as_playback_duration(self):
        guard = self.owned(); guard.tick(20.1); self.finish_idle(guard, 20.1)
        self.assertIn('arm_to_stop_write_seconds', guard.result)
        self.assertAlmostEqual(guard.result['arm_to_stop_write_seconds'], 20)
        self.assertGreater(guard.result['received_bytes'], 0)

    def test_candidate_tcp_framer_rejects_braces_in_selected_path(self):
        module = self.load()
        for target in ('/a{b}.mkv', '/a}b.mkv'):
            with self.subTest(target=target), self.assertRaises(ValueError):
                module.Trial(target, player_responses()[0]['result'], 0)

    def test_partial_poll_completes_before_ordered_stop(self):
        guard = self.ready(); guard.start(.1); self.write(guard, .1)
        original = guard.outgoing; guard.sent(7, .2)
        guard.tick(20.1)
        self.assertEqual(guard.outgoing, original[7:])
        guard.sent(len(guard.outgoing), 20.1)
        self.assertEqual(json.loads(guard.outgoing)[0]['method'], 'Player.Stop')

    def test_stalled_teardown_is_unresolved(self):
        guard = self.owned(); guard.tick(20.1); self.write(guard, 20.1)
        guard.tick(25.2)
        self.assertEqual(guard.result['status'], 'unresolved_possible_pending_open')
        self.assertEqual(guard.outgoing, b'')

    def test_default_sigpipe_is_refused_before_any_socket_or_pipe_write(self):
        self.load()
        script = '''
import json, os, signal, socket
from tools.device_playback import run_guard
left, right = socket.socketpair(); right.close()
lease_read, lease_write = os.pipe(); report_read, report_write = os.pipe()
os.close(report_read)
signal.signal(signal.SIGPIPE, signal.SIG_DFL)
result = run_guard(left, lease_read, report_write, '/selected.mkv', {})
os.close(lease_write)
print(json.dumps(result))
'''
        result = subprocess.run([sys.executable, '-c', script], cwd=SOURCE.parents[1],
                                capture_output=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr.decode())
        self.assertEqual(json.loads(result.stdout)['status'], 'not_started')
        self.assertEqual(json.loads(result.stdout)['failure'], 'unsafe_sigpipe')

    def test_closed_socket_and_report_pipe_do_not_kill_normal_python_guard(self):
        self.load()
        script = '''
import json, os, signal, socket
from tools.device_playback import run_guard
if signal.getsignal(signal.SIGPIPE) != signal.SIG_IGN: raise SystemExit(2)
left, right = socket.socketpair(); right.close()
lease_read, lease_write = os.pipe(); report_read, report_write = os.pipe()
os.close(report_read)
result = run_guard(left, lease_read, report_write, '/selected.mkv', {})
os.close(lease_write)
print(json.dumps(result))
'''
        result = subprocess.run([sys.executable, '-c', script], cwd=SOURCE.parents[1],
                                capture_output=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr.decode())
        self.assertEqual(json.loads(result.stdout)['status'], 'not_started')

    def test_real_socketpair_guard_stops_on_parent_pipe_eof(self):
        self.exercise_guard_interrupt(False)

    def test_loop_head_interrupt_after_open_still_attempts_stop(self):
        self.exercise_guard_interrupt(True)

    def test_ambiguous_open_send_never_claims_not_started(self):
        self.exercise_guard_interrupt('send')

    def exercise_guard_interrupt(self, interrupt):
        module = self.load()
        self.assertTrue(hasattr(module, 'run_guard'), 'owned nonblocking guard loop missing')
        client, server = socket.socketpair()
        lease_read, lease_write = os.pipe(); report_read, report_write = os.pipe()
        opened = threading.Event(); errors = []; methods = []; returned = []
        rows = player_responses(); application = rows[0]['result']

        def fake_peer():
            buffer = ''; decoder = json.JSONDecoder()
            try:
                while True:
                    while True:
                        try:
                            value, end = decoder.raw_decode(buffer.lstrip())
                            buffer = buffer.lstrip()[end:]; break
                        except json.JSONDecodeError:
                            data = server.recv(4096)
                            if not data: return
                            buffer += data.decode()
                    batch = value if isinstance(value, list) else [value]
                    methods.extend(row['method'] for row in batch)
                    first = batch[0]['method']
                    if first == 'Application.GetProperties':
                        response = rows
                    elif first == 'JSONRPC.SetConfiguration':
                        response = [reply(8, dict(notifications={key: False for key in FLAGS}))]
                    elif first == 'Player.Open':
                        opened.set(); continue
                    elif first == 'Player.GetActivePlayers':
                        response = [reply(batch[0]['id'], []), dict(jsonrpc='2.0', id=batch[1]['id'],
                            error=dict(code=-32100, message='fixture not started'))]
                    elif first == 'Player.Stop':
                        response = [reply(batch[1]['id'], {'Player.HasMedia': False}), reply(batch[2]['id'], [])]
                    else: raise AssertionError('unexpected method')
                    server.sendall(json.dumps(response).encode())
                    if first == 'Player.Stop': return
            except BaseException as error: errors.append(type(error).__name__)
            finally: server.close()

        def owner():
            lines, start = inspect.getsourcelines(module.run_guard)
            location = start + next(i for i, line in enumerate(lines) if line == '            now = time.monotonic()\n')
            def inject(frame, event, arg):
                if (frame.f_code is module.run_guard.__code__ and event == 'line'
                        and frame.f_lineno == location and frame.f_locals['trial'].open_complete):
                    raise KeyboardInterrupt()
                return inject
            class AmbiguousSocket:
                def __getattr__(self, name): return getattr(client, name)
                def send(self, data):
                    count = client.send(data)
                    if b'"method":"Player.Open"' in data:
                        raise KeyboardInterrupt('delivered before accounting')
                    return count
            try:
                if interrupt is True: sys.settrace(inject)
                connected = AmbiguousSocket() if interrupt == 'send' else client
                returned.append(module.run_guard(connected, lease_read, report_write, '/selected.mkv', application, allow_open=True))
            except BaseException as error: errors.append(type(error).__name__)
            finally: sys.settrace(None)

        peer = threading.Thread(target=fake_peer, daemon=True)
        worker = threading.Thread(target=owner, daemon=True)
        peer.start(); worker.start()
        try:
            self.assertTrue(select.select([report_read], [], [], 2)[0], 'ready report timeout')
            first = json.loads(os.read(report_read, 16384).splitlines()[0])
            self.assertEqual(first['event'], 'ready')
            os.write(lease_write, b'G')
            self.assertTrue(opened.wait(2), 'Open not delivered to synthetic peer')
            if not interrupt:
                os.close(lease_write); lease_write = None
            worker.join(2); peer.join(2)
            self.assertFalse(worker.is_alive()); self.assertFalse(peer.is_alive())
            self.assertEqual(errors, [])
            self.assertEqual(methods.count('Player.Open'), 1)
            self.assertEqual(methods.count('Player.Stop'), 0 if interrupt == 'send' else 1)
            self.assertEqual(returned[0]['status'], 'unresolved_possible_pending_open')
            if interrupt == 'send':
                self.assertEqual(returned[0]['failure'], 'ambiguous_write')
                self.assertFalse(returned[0]['stop_written'])
            else:
                self.assertEqual(returned[0]['stop_reason'], 'guard_failure' if interrupt else 'lease_lost')
                self.assertTrue(returned[0]['stop_written'])
            self.assertEqual(client.fileno(), -1)
            for descriptor in (lease_read, report_write):
                with self.assertRaises(OSError): os.fstat(descriptor)
        finally:
            if lease_write is not None: os.close(lease_write)
            os.close(report_read)
            if worker.is_alive(): client.close()
            if peer.is_alive(): server.close()

    def test_malformed_reply_after_open_cannot_be_success(self):
        guard = self.owned()
        guard.receive(b'{"jsonrpc":"2.0","id":false,"result":"private"}', 2)
        self.assertEqual(json.loads(guard.outgoing)[0]['method'], 'Player.Stop')
        self.finish_idle(guard, 2)
        self.assertNotEqual(guard.result['status'], 'observed_start_then_idle')


if __name__ == '__main__':
    unittest.main()
