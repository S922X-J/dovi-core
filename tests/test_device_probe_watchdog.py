# SPDX-License-Identifier: GPL-2.0-only OR MIT
import base64
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'tools/device_probe_watchdog.py'


class WatchdogTests(unittest.TestCase):
    def setUp(self):
        self.assertTrue(SOURCE.exists(), 'independent watchdog absent')
        spec = importlib.util.spec_from_file_location('probe_watchdog', SOURCE)
        self.module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.module)

    def run_owner(self, source, *, timeout=1.5, drop=False, closed=False, extra='', after='',
                  share=None, traffic=b'', drop_payload=None):
        read_fd, write_fd = os.pipe()
        if traffic:
            os.write(write_fd, traffic)
        if closed:
            os.close(write_fd); write_fd = None
        option = '' if share is None else f', share_owner_lease={share!r}'
        script = f'''
import base64, json, os, signal, sys, time
sys.path.insert(0, {str(ROOT)!r})
from tools import device_probe_watchdog as m
if sys.flags.optimize != {sys.flags.optimize}: raise RuntimeError('supervisor optimization mismatch')
for s in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP): signal.signal(s, signal.SIG_IGN)
signal.signal(signal.SIGCHLD, signal.SIG_DFL)
{extra}
r=m.supervise({source!r}, {read_fd}, allow_start=True,
              deadline_ns=time.monotonic_ns()+int({timeout}*1e9){option})
{after}
r['output']=base64.b64encode(r['output']).decode('ascii')
print(json.dumps(r),flush=True)
'''
        options = ['-'+'O'*sys.flags.optimize] if sys.flags.optimize else []
        p = subprocess.Popen([sys.executable, '-B', *options, '-c', script], cwd=ROOT,
                             stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                             pass_fds=(read_fd,), start_new_session=True)
        os.close(read_fd)
        try:
            if drop:
                until = time.monotonic() + 3
                while not drop.exists() and p.poll() is None and time.monotonic() < until:
                    time.sleep(.01)
                self.assertTrue(drop.exists(), 'worker did not reach holding fixture')
                if drop_payload is None:
                    os.close(write_fd); write_fd = None
                else:
                    os.write(write_fd, drop_payload)
            out, err = p.communicate(timeout=6)
            self.assertEqual(p.returncode, 0, err.decode())
            report = json.loads(out)
            report['output'] = base64.b64decode(report['output'])
            return report
        finally:
            if write_fd is not None: os.close(write_fd)
            if p.poll() is None: p.kill(); p.wait(timeout=2)
            p.stdout.close(); p.stderr.close()

    def test_shared_lease_is_read_only_without_writer_leak(self):
        source = b'''import fcntl,os,select,stat
assert stat.S_ISFIFO(os.fstat(owner_lease_fd).st_mode)
assert fcntl.fcntl(owner_lease_fd,fcntl.F_GETFL)&os.O_ACCMODE == os.O_RDONLY
assert not select.select([owner_lease_fd],[],[],0)[0]
identity=os.fstat(owner_lease_fd)
for fd in range(3,256):
    try: info=os.fstat(fd)
    except OSError: continue
    if (info.st_dev,info.st_ino)==(identity.st_dev,identity.st_ino):
        assert fcntl.fcntl(fd,fcntl.F_GETFL)&os.O_ACCMODE == os.O_RDONLY
print('read-only',flush=True)
'''
        result = self.run_owner(source, share=True)
        self.assertTrue(result['ok'], result);self.assertEqual(result['output'], b'read-only\n')

    def test_default_no_owner_lease_and_legacy_heartbeat(self):
        result = self.run_owner(b"assert 'owner_lease_fd' not in globals();print('legacy',flush=True)", traffic=b'H')
        self.assertTrue(result['ok'], result)

    def test_shared_lease_rejects_data_eof_and_nonboolean_option(self):
        for traffic, closed, share in [(b'H',False,True),(b'X',False,True),(b'',True,True),(b'',False,1)]:
            with self.subTest(traffic=traffic,closed=closed,share=share):
                result=self.run_owner(b"raise AssertionError('must not execute')",traffic=traffic,closed=closed,share=share)
                self.assertIsNone(result['child_pid']);self.assertFalse(result['go_attempted'])

    def test_owner_observes_revocation_with_watchdog_paused(self):
        extra='''
real_write=m.os.write;real_close=m.os.close;go=None
def write(fd,data):
    global go
    if len(data)==9 and data[:1]==b'G':go=fd
    return real_write(fd,data)
def close(fd):
    real_close(fd)
    if fd==go:time.sleep(.5)
m.os.write=write;m.os.close=close
'''
        for payload in [None,b'H']:
            with self.subTest(payload=payload),tempfile.TemporaryDirectory() as directory:
                started=Path(directory)/'started'
                source=f'''import select,time
from pathlib import Path
Path({str(started)!r}).write_text('ready')
if not select.select([owner_lease_fd],[],[],1)[0]:raise AssertionError('revocation hidden')
print('owner-revoked',flush=True)
'''.encode()
                result=self.run_owner(source,share=True,drop=started,drop_payload=payload,extra=extra)
                self.assertEqual(result['output'],b'owner-revoked\n',result)
                self.assertEqual(result['exit_code'],0);self.assertFalse(result['kill_attempted'])
                self.assertEqual(result['reason'],'lease_lost')

    def test_default_disarmed_never_spawns(self):
        r, w = os.pipe()
        try:
            with patch.object(self.module.subprocess, 'Popen', side_effect=AssertionError('must not spawn')):
                result = self.module.supervise(b'raise AssertionError()', r)
            self.assertFalse(result['ok']); self.assertFalse(result['go_attempted'])
            self.assertIsNone(result['child_pid'])
        finally:
            os.close(w)

    def test_normal_child_has_go_and_eof_and_reap(self):
        result = self.run_owner(b"print('finished',flush=True)")
        self.assertTrue(result['ok'], result)
        self.assertEqual(result['reason'], 'completed')
        self.assertTrue(result['go_sent']); self.assertTrue(result['stdout_eof'])
        self.assertEqual(result['exit_code'], 0)
        self.assertFalse(result['kill_attempted'])
        self.assertEqual(result['output'], b'finished\n')

    def test_deadline_kills_owner_without_its_alarm(self):
        result = self.run_owner(b"import signal,time\nsignal.alarm(0)\nsignal.signal(signal.SIGTERM,signal.SIG_IGN)\nprint('holding',flush=True)\ntime.sleep(3)", timeout=1)
        self.assertFalse(result['ok']); self.assertEqual(result['reason'], 'deadline')
        self.assertTrue(result['go_sent']); self.assertTrue(result['kill_attempted'])
        self.assertEqual(result['exit_code'], -9); self.assertTrue(result['stdout_eof'])
        self.assertEqual(result['output'], b'holding\n')

    def test_controller_loss_kills_own_worker(self):
        with tempfile.TemporaryDirectory() as directory:
            started = Path(directory)/'started'
            source = f"import signal,time\nfrom pathlib import Path\nsignal.alarm(0)\nsignal.signal(signal.SIGTERM,signal.SIG_IGN)\nPath({str(started)!r}).write_text('holding')\ntime.sleep(3)".encode()
            result = self.run_owner(source, drop=started)
        self.assertEqual(result['reason'], 'lease_lost')
        self.assertTrue(result['go_sent']); self.assertTrue(result['kill_attempted'])
        self.assertEqual(result['exit_code'], -9); self.assertTrue(result['stdout_eof'])

    def test_closed_lease_blocks_spawn_and_go(self):
        result = self.run_owner(b"raise AssertionError('must not execute')", closed=True)
        self.assertEqual(result['reason'], 'lease_lost')
        self.assertFalse(result['go_attempted']); self.assertIsNone(result['child_pid'])

    def test_output_cap_stops_and_never_exports_error_text(self):
        result = self.run_owner(b"import os\nfor i in range(50): os.write(1,b'Q'*4096)")
        self.assertFalse(result['ok']); self.assertEqual(result['reason'], 'output_limit')
        self.assertLessEqual(len(result['output']), 131072)
        self.assertIsNotNone(result['exit_code'])

    def test_ambiguous_go_never_retries(self):
        extra = '''
real_write=m.os.write
attempts=0
def write(fd,data):
    global attempts
    if len(data)==9 and data[:1]==b'G':
        attempts+=1
        if attempts>1: raise AssertionError('Go replay')
        real_write(fd,data)
        raise InterruptedError('PRIVATE forbidden')
    return real_write(fd,data)
m.os.write=write
'''
        result = self.run_owner(b"import time\ntime.sleep(3)", extra=extra)
        self.assertFalse(result['ok']); self.assertTrue(result['go_attempted'])
        self.assertFalse(result['go_sent']); self.assertTrue(result['kill_attempted'])
        self.assertEqual(result['exit_code'], -9)
        self.assertNotIn('PRIVATE', str(result))

    def test_ambiguous_go_close_never_retries(self):
        extra = '''
real_write=m.os.write; real_close=m.os.close
tracked=None; calls=0
def write(fd,data):
    global tracked
    if len(data)==9 and data[:1]==b'G': tracked=fd
    return real_write(fd,data)
def close(fd):
    global calls
    if fd==tracked:
        calls+=1
        if calls==1:
            real_close(fd)
            raise InterruptedError('PRIVATE close outcome')
    return real_close(fd)
m.os.write=write; m.os.close=close
'''
        result = self.run_owner(b"import time\ntime.sleep(3)", extra=extra, after='if calls!=1: raise RuntimeError("close retried")')
        self.assertFalse(result['ok']); self.assertTrue(result['go_sent'])
        self.assertEqual(result['exit_code'], -9)
        self.assertNotIn('PRIVATE', str(result))

    def test_automatic_child_reaping_policy_refuses(self):
        result = self.run_owner(b"print('bad')", extra='signal.signal(signal.SIGCHLD, signal.SIG_IGN)')
        self.assertFalse(result['ok']); self.assertIsNone(result['child_pid'])
        self.assertFalse(result['go_attempted'])


if __name__ == '__main__': unittest.main()
