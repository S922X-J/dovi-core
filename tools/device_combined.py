# SPDX-License-Identifier: GPL-2.0-only OR MIT
"""Default-off, separately owned encline sampler and nonblocking parent monitor.

Only a newly frozen/reviewed combined entry may invoke this module. No CLI.
"""
from contextlib import redirect_stdout
import hashlib
import io
import json
import os
import re
import resource
import select
import signal
import subprocess
import time

from tools import device_identity as meta
from tools import device_kodi as kodi
from tools import device_perf as perf
from tools import device_perf_raw as raw

ACTIVE = dict(dv_video_on=1, video_layer1_state=1, disable_video=0,
              video_global_output=1, rdma_enable_mask=81)
PATHS = (
    ('dv_video_on', '/sys/class/amdolby_vision/dv_video_on', ('0', '1')),
    ('video_layer1_state', '/sys/class/video/video_layer1_state', ('0', '1')),
    ('disable_video', '/sys/class/video/disable_video', ('0', '1', '2')),
    ('video_global_output', '/sys/class/video/video_global_output', ('0', '1')),
    ('rdma_enable_mask', '/sys/class/rdma/enable', None),
)
PHASES = {'prepare', 'ready', 'wait', 'state', 'capture', 'post', 'report'}
CAP = 65536


def active_flags():
    values = {}
    for key, path, allowed in PATHS:
        text = meta.text(path, cap=4096)
        if allowed is not None:
            if text not in allowed:
                raise ValueError('unexpected active scalar')
            values[key] = int(text)
        else:
            match = re.fullmatch(r'enable_flag: 0x([0-9a-f]{1,2})', text)
            if match is None or int(match[1], 16) > 127:
                raise ValueError('unexpected requested RDMA mask')
            values[key] = int(match[1], 16)
    return values


def state_hash(state):
    selected = {key: state[key] for key in ('boot', 'identity', 'controls')}
    selected['modules'] = [{k: v for k, v in row.items() if k != 'refcount'} for row in state['modules']]
    return hashlib.sha256(json.dumps(selected, sort_keys=True, allow_nan=False).encode()).hexdigest()


def checked_state(expected):
    # identity() normally emits JSONL; this child has its own strict wire protocol.
    with redirect_stdout(io.StringIO()):
        identity = meta.identity()
    actual = dict(identity=identity, boot=meta.boot_id(),
                  modules=meta.modules(meta.text('/proc/modules', 1048576)), controls=perf.capture_controls())
    digest = state_hash(actual)
    if digest != state_hash(expected):
        raise ValueError('sampler state drift')
    return digest


def integer(value, low, high):
    return type(value) is int and low <= value <= high


def checked_result(event, digest):
    if not isinstance(event, dict) or event.get('event') != 'finished':
        raise ValueError('invalid sampler result')
    if event.get('status') == 'failed':
        if (set(event) != {'event', 'status', 'phase', 'capture_called', 'cleanup'}
                or event['phase'] not in PHASES or type(event['capture_called']) is not bool):
            raise ValueError('invalid sampler failure')
        cleanup = event['cleanup']
        if (not isinstance(cleanup, dict) or set(cleanup) != {'unmapped', 'fd_closed', 'errors'}
                or any(type(cleanup[k]) is not bool for k in ('unmapped', 'fd_closed'))
                or not integer(cleanup['errors'], 0, 2)):
            raise ValueError('invalid sampler cleanup')
        return event
    if (set(event) != {'event', 'status', 'state_sha256', 'sample', 'flags', 'memory'}
            or event['status'] != 'sampled' or event['state_sha256'] != digest):
        raise ValueError('invalid sampled result')
    report = event['sample']
    required = {'ok', 'samples', 'unmapped', 'fd_closed', 'cleanup_errors', 'atomic_abi_checked',
                'enable_to_disable_ns', 'head', 'prefix_bytes', 'prefix_sha256', 'head_after_copy', 'counter'}
    if (not isinstance(report, dict) or set(report) != required
            or any(report[key] is not True for key in ('ok', 'unmapped', 'fd_closed', 'atomic_abi_checked'))
            or report['cleanup_errors'] != [] or not isinstance(report['samples'], list)
            or not 0 < len(report['samples']) < 256
            or not integer(report['enable_to_disable_ns'], 1, 2_000_000_000)
            or not isinstance(report['prefix_sha256'], str)
            or re.fullmatch('[0-9a-f]{64}', report['prefix_sha256']) is None):
        raise ValueError('invalid sample fields')
    size = previous = 0
    for row in report['samples']:
        if (not isinstance(row, dict) or set(row) != {'time_ns', 'cpu', 'label', 'start_line', 'cur_line'}
                or not integer(row['cpu'], 0, 0) or not integer(row['time_ns'], max(1, previous), 2**64-1)
                or not isinstance(row['label'], str) or row['label'].encode('ascii') not in raw.LABELS
                or any(not integer(row[k], -2**31, 2**31-1) for k in ('start_line', 'cur_line'))):
            raise ValueError('invalid sanitized sample')
        previous = row['time_ns']
        extent = 24 + 14 + len(row['label']) + 1
        size += 28 + extent + (-(extent + 4) % 8)
    if any(not integer(report[k], size, size) for k in ('head', 'head_after_copy', 'prefix_bytes')):
        raise ValueError('sample extent mismatch')
    counter = report['counter']
    if (not isinstance(counter, dict) or set(counter) != {'count', 'time_enabled_ns', 'time_running_ns'}
            or not integer(counter['count'], len(report['samples']), len(report['samples']))
            or not integer(counter['time_enabled_ns'], 1, 10_000_000_000)
            or not integer(counter['time_running_ns'], 1, counter['time_enabled_ns'])):
        raise ValueError('sample count mismatch')
    flags = event['flags']
    if not isinstance(flags, list) or len(flags) != 3:
        raise ValueError('missing active brackets')
    previous = 1
    for item in flags:
        if (not isinstance(item, dict) or set(item) != {'values', 'monotonic_ns'}
                or not isinstance(item['values'], dict) or item['values'] != ACTIVE
                or any(type(v) is not int for v in item['values'].values())
                or not integer(item['monotonic_ns'], previous, 2**64-1)):
            raise ValueError('invalid active brackets')
        previous = item['monotonic_ns']
    if flags[2]['monotonic_ns'] - flags[1]['monotonic_ns'] < report['enable_to_disable_ns']:
        raise ValueError('sample interval outside brackets')
    memory = event['memory']
    if (not isinstance(memory, dict) or set(memory) != {'free_bytes', 'page_size', 'source', 'sha256'}
            or not integer(memory['free_bytes'], 256*1024*1024, 2**64-1)
            or not integer(memory['page_size'], 4096, 4096)
            or memory['source'] != '/proc/vmstat:nr_free_pages'
            or not isinstance(memory['sha256'], str) or re.fullmatch('[0-9a-f]{64}', memory['sha256']) is None):
        raise ValueError('invalid headroom evidence')
    return event


def send_event(fd, event):
    pending = json.dumps(event, separators=(',', ':'), allow_nan=False).encode() + b'\n'
    if len(pending) > 64000:
        raise ValueError('sampler output bound')
    until = time.monotonic() + 2
    while pending:
        if time.monotonic() >= until:
            raise ValueError('sampler report timeout')
        if select.select([], [fd], [], .05)[1]:
            try:
                count = os.write(fd, pending[:4096])
            except BlockingIOError:
                continue
            if count <= 0:
                raise ValueError('sampler report closed')
            pending = pending[count:]


def lease_alive(fd):
    if select.select([fd], [], [], 0)[0]:
        os.read(fd, 1)
        return False  # EOF or extra command bytes both revoke admission.
    return True


def read_start(fd):
    data = b''
    until = time.monotonic() + 5
    while b'\n' not in data:
        if len(data) >= 256 or time.monotonic() >= until:
            raise ValueError('sampler command bound')
        if select.select([fd], [], [], .05)[0]:
            part = os.read(fd, 256-len(data))
            if not part:
                raise ValueError('sampler lease ended')
            data += part
    if data.count(b'\n') != 1 or not data.endswith(b'\n'):
        raise ValueError('extra sampler command')
    command = json.loads(data, object_pairs_hook=kodi.unique_fields)
    if (not isinstance(command, dict) or set(command) != {'deadline_ns'}
            or not integer(command['deadline_ns'], 1, 2**64-1)
            or not 2_000_000_000 < command['deadline_ns']-time.monotonic_ns() <= 20_000_000_000
            or not lease_alive(fd)):
        raise ValueError('invalid sampler deadline/lease')
    return command['deadline_ns']


def run_sampler(expected, lease_fd, report_fd, *, allow_sample=False):
    if allow_sample is not True:
        raise ValueError('sampler capability required')
    phase = 'prepare'
    capture_called = False
    report = {}
    status = 1
    try:
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
        signal.signal(signal.SIGALRM, signal.SIG_DFL)
        signal.alarm(15)
        os.set_blocking(lease_fd, False); os.set_blocking(report_fd, False)
        perf.check_abi()
        digest = checked_state(expected)
        phase = 'ready'
        send_event(report_fd, dict(event='ready', state_sha256=digest))
        phase = 'wait'
        deadline = read_start(lease_fd)
        signal.alarm(10)
        phase = 'state'
        checked_state(expected)
        memory = perf.free_memory()
        brackets = []
        def admit():
            values = active_flags()
            now = time.monotonic_ns()
            if values != ACTIVE or not lease_alive(lease_fd) or now >= deadline-2_000_000_000:
                return False
            brackets.append(dict(values=values, monotonic_ns=now))
            return True
        phase = 'capture'
        capture_called = True
        report = raw.capture(expected['library'], admit=admit)
        if report.get('ok') is not True:
            raise ValueError('sample rejected')
        phase = 'post'
        brackets.append(dict(values=active_flags(), monotonic_ns=time.monotonic_ns()))
        if brackets[-1]['monotonic_ns'] >= deadline:
            raise ValueError('sample finished after common deadline')
        digest = checked_state(expected)
        result = checked_result(dict(event='finished', status='sampled', state_sha256=digest,
                                sample=report, flags=brackets, memory=memory), state_hash(expected))
        phase = 'report'
        send_event(report_fd, result)
        status = 0
    except BaseException:
        cleanup = dict(unmapped=report.get('unmapped') is True, fd_closed=report.get('fd_closed') is True,
                       errors=min(2, len(report.get('cleanup_errors', []))))
        try:
            send_event(report_fd, dict(event='finished', status='failed', phase=phase,
                                      capture_called=capture_called, cleanup=cleanup))
        except BaseException:
            pass
    finally:
        signal.alarm(0)
        for fd in (lease_fd, report_fd):
            try:
                os.close(fd)
            except OSError:
                status = 1
    return status


class Sampler:
    """Monitor already-spawned detached child; poll/start never wait for its work."""
    def __init__(self, process, digest, *, result_validator=checked_result):
        self.process, self.digest = process, digest
        self.result_validator = result_validator
        self.ready = self.trigger_attempted = self.trigger_sent = self.eof = self.revoked = False
        self.result = self.error = None
        self.buffer = b''
        self.received = 0
        self.deadline_ns = self.trigger_ns = None
        try:
            if not callable(result_validator):
                raise ValueError('sampler result validator required')
            if os.getsid(process.pid) != process.pid or os.getpgid(process.pid) != process.pid:
                raise ValueError('sampler not detached')
            os.set_blocking(process.stdin.fileno(), False)
            os.set_blocking(process.stdout.fileno(), False)
        except BaseException:
            self.error = 'setup'

    def poll(self):
        if self.error:
            return False
        try:
            if not self.eof and select.select([self.process.stdout], [], [], 0)[0]:
                if self.received >= CAP:
                    raise ValueError('sampler report cap')
                part = os.read(self.process.stdout.fileno(), min(4096, CAP-self.received))
                self.received += len(part)
                if not part:
                    self.eof = True
                    if self.buffer or self.result is None:
                        raise ValueError('incomplete sampler report')
                else:
                    self.buffer += part
                    while b'\n' in self.buffer:
                        line, self.buffer = self.buffer.split(b'\n', 1)
                        if self.result is not None:
                            raise ValueError('extra sampler report')
                        event = json.loads(line, object_pairs_hook=kodi.unique_fields)
                        if event == dict(event='ready', state_sha256=self.digest) and not self.ready:
                            self.ready = True
                        else:
                            result = self.result_validator(event, self.digest)
                            if result['status'] == 'sampled':
                                if not (self.ready and self.trigger_sent):
                                    raise ValueError('unsolicited sample')
                                first, second, last = [item['monotonic_ns'] for item in result['flags']]
                                if not (self.trigger_ns <= first <= second < self.deadline_ns-2_000_000_000
                                        and last < self.deadline_ns and last <= time.monotonic_ns()):
                                    raise ValueError('uncorrelated sample times')
                            self.result = result
                            if result['status'] == 'failed':
                                self.error = 'sampler_failed'
            code = self.process.poll()
            if code is not None and code != 0:
                self.error = self.error or 'sampler_exit'
            if (self.trigger_sent and not self.eof and self.deadline_ns is not None
                    and time.monotonic_ns() >= self.deadline_ns):
                self.error = self.error or 'sampler_deadline'
        except BlockingIOError:
            pass
        except BaseException:
            self.error = self.error or 'sampler_protocol'
        return self.error is None

    def wait_ready(self):
        until = time.monotonic()+5
        while self.poll() and not self.ready and time.monotonic() < until:
            select.select([self.process.stdout], [], [], .05)
        if not self.ready or self.error:
            self.error = self.error or 'sampler_not_ready'
            raise ValueError('sampler not ready')

    def revoke(self):
        if not self.revoked:
            self.revoked = True
            try:
                self.process.stdin.close()
            except BaseException:
                self.error = self.error or 'sampler_lease_close'

    def start(self, deadline_ns):
        if not self.ready or self.revoked or self.trigger_attempted or self.result is not None or self.error:
            raise ValueError('sampler trigger refused')
        if (not integer(deadline_ns, 1, 2**64-1)
                or not 2_000_000_000 < deadline_ns-time.monotonic_ns() <= 20_000_000_000):
            raise ValueError('sampler trigger deadline')
        command = (json.dumps(dict(deadline_ns=deadline_ns))+'\n').encode()
        self.deadline_ns = deadline_ns
        self.trigger_ns = time.monotonic_ns()
        self.trigger_attempted = True
        try:
            if os.write(self.process.stdin.fileno(), command) != len(command):
                raise ValueError('partial sampler trigger')
            self.trigger_sent = True
        except BaseException:
            self.error = 'trigger_uncertain'
            self.revoke()
            raise ValueError('sampler trigger uncertain') from None

    def finish(self):
        until = time.monotonic()+8
        try:
            self.revoke()
            while self.poll() and not self.eof and time.monotonic() < until:
                select.select([self.process.stdout], [], [], .05)
            if not self.eof:
                self.error = self.error or 'sampler_report_unclosed'
        except BaseException:
            self.error = self.error or 'sampler_finish_interrupted'
        finally:
            try:
                self.process.stdout.close()
            except BaseException:
                self.error = self.error or 'sampler_report_close'
        try:
            code = self.process.wait(timeout=max(.001, until-time.monotonic()))
            reaped = True
            if code != 0:
                self.error = self.error or 'sampler_exit'
        except subprocess.TimeoutExpired:
            code, reaped = None, False
            self.error = self.error or 'sampler_unreaped'
        except BaseException:
            code, reaped = None, False
            self.error = self.error or 'sampler_reap_interrupted'
        return dict(ready=self.ready, trigger_attempted=self.trigger_attempted,
                    trigger_sent=self.trigger_sent, result=self.result, error=self.error,
                    reaped=reaped, exit_code=code, report_bytes=self.received, pid=self.process.pid,
                    trigger_ns=self.trigger_ns, deadline_ns=self.deadline_ns,
                    lease_revoke_attempted=self.revoked)


if __name__ == '__main__':
    raise SystemExit('Requires a new reviewed frozen combined entry; no standalone execution.')
