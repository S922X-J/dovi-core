# SPDX-License-Identifier: GPL-2.0-only OR MIT
"""One-shot Kodi protocol state; no standalone execution or runtime admission.

Only owned advancing playback followed by post-Stop idle can qualify as an
observation. Idle without owned start never proves cancellation of pending Open.
"""
import json
import math
import os
import select
import signal
import subprocess
import time

from tools import device_kodi as kodi

FLAGS = ('Player', 'Playlist', 'GUI', 'System', 'VideoLibrary', 'AudioLibrary',
         'Application', 'Input', 'PVR', 'Other', 'Info', 'Sources')


def request(method, params, identifier=None):
    value = dict(jsonrpc='2.0', method=method, params=params)
    if identifier is not None:
        value['id'] = identifier
    return value


def results(rows, identifiers):
    if not isinstance(rows, list) or len(rows) != len(identifiers):
        raise ValueError('invalid reply batch')
    output = {}
    for row in rows:
        if (not isinstance(row, dict) or row.get('jsonrpc') != '2.0'
                or type(row.get('id')) is not int or row['id'] not in identifiers
                or row['id'] in output or set(row) not in
                ({'jsonrpc', 'id', 'result'}, {'jsonrpc', 'id', 'error'})):
            raise ValueError('invalid reply envelope')
        output[row['id']] = row.get('result')
    return output


class Trial:
    def __init__(self, target, application, now, *, allow_open=False, report_stop_clock=False):
        if type(allow_open) is not bool:
            raise ValueError('invalid open capability')
        if type(report_stop_clock) is not bool:
            raise ValueError('invalid Stop clock capability')
        self.allow_open = allow_open
        self.report_stop_clock = report_stop_clock
        self.stop_requested_monotonic_ns = None
        if (not isinstance(target, str) or not target.startswith('/')
                or len(target.encode()) > 4096 or any(ord(c) < 32 for c in target)
                or '..' in target.split('/') or '{' in target or '}' in target):
            raise ValueError('invalid selected path')
        # shortcut: path braces rejected for candidate TCP framer; revisit after framing is fixed/verified.
        self.target = target
        self.application = application
        self.context = None
        self.ready = False
        self.owned_start = False
        self.result = None
        self.events = []
        self.frames = []
        self.awaiting = {}
        self.buffer = b''
        self.total_received = self.notifications = 0
        self.open_bytes = 0
        self.open_complete = False
        self.open_at = None
        self.stop_at = None
        self.stop_written = False
        self.stop_reason = None
        self.failure = None
        self.next_id = 10
        self.progress_ms = None
        self.selection_ms = None
        self.next_poll = None
        self.setup_deadline = now + 5
        self.decoder = json.JSONDecoder(object_pairs_hook=kodi.unique_fields)
        self._queue('admission', kodi._requests(player_state=True))

    @property
    def outgoing(self):
        if not self.frames or self.result is not None:
            return b''
        frame = self.frames[0]
        return frame['bytes'][frame['offset']:]

    def _queue(self, kind, value):
        identifiers = tuple(row['id'] for row in value if 'id' in row) if isinstance(value, list) else ()
        self.frames.append(dict(kind=kind, bytes=json.dumps(value, separators=(',', ':')).encode(),
                                offset=0, identifiers=identifiers))

    def sent(self, count, now):
        if type(count) is not int or not 0 < count <= len(self.outgoing):
            raise ValueError('invalid write count')
        frame = self.frames[0]
        frame['offset'] += count
        if frame['kind'] == 'open':
            self.open_bytes += count
        if frame['offset'] != len(frame['bytes']):
            return
        self.frames.pop(0)
        kind = frame['kind']
        if frame['identifiers']:
            self.awaiting[frame['identifiers']] = kind
        if kind == 'open':
            self.open_complete = True
            self._poll()
        elif kind == 'stop':
            self.stop_written = True
            self.stop_at = now

    def start(self, now):
        if not self.allow_open or not self.ready or self.open_at is not None or self.result is not None:
            raise ValueError('start not admitted or already consumed')
        if now >= self.setup_deadline:
            self._finish('not_started')
            return
        self.open_at = now
        self._queue('open', request('Player.Open', dict(item=dict(file=self.target),
                    options=dict(playername='VideoPlayer', resume=False))))

    def _poll(self):
        identifier = self.next_id
        self.next_id += 2
        self.next_poll = None
        self._queue('poll', [request('Player.GetActivePlayers', {}, identifier),
            request('Player.GetProperties', dict(playerid=1, properties=['time', 'speed']), identifier + 1)])

    def _stop(self, reason, now):
        if self.result is not None or self.stop_reason is not None:
            return
        self.stop_reason = reason
        if not self.open_complete:
            self._finish('unresolved_partial_open' if self.open_bytes else 'not_started')
            return
        # Complete an in-flight read-only frame; never splice Stop into partial JSON.
        self.frames = [frame for frame in self.frames if frame['offset']]
        if self.report_stop_clock:
            try:
                self.stop_requested_monotonic_ns = time.monotonic_ns()
            except BaseException:
                self.stop_requested_monotonic_ns = None  # Clock failure must not suppress Stop.
        self.setup_deadline = now + 5
        self._queue('stop', [request('Player.Stop', dict(playerid=1)),
            request('XBMC.GetInfoBooleans', dict(booleans=['Player.HasMedia']), 1000),
            request('Player.GetActivePlayers', {}, 1001)])

    def fail(self, reason, now):
        self.failure = reason
        self._stop(reason, now)

    def tick(self, now, lease_alive=True):
        if self.result is not None:
            return
        if not lease_alive:
            self._stop('lease_lost', now)
        if self.result is not None:
            return
        if self.open_at is None:
            if now >= self.setup_deadline:
                self._finish('not_started')
        elif self.stop_reason is not None:
            if now >= (self.stop_at + 5 if self.stop_written else self.setup_deadline):
                self._finish('unresolved_possible_pending_open')
        elif now >= self.open_at + 20:
            self._stop('deadline', now)
        elif self.next_poll is not None and now >= self.next_poll:
            self._poll()

    def _finish(self, status):
        self.frames.clear()
        self.result = dict(status=status, owned_start=self.owned_start,
            open_bytes=self.open_bytes, open_complete=self.open_complete,
            stop_written=self.stop_written, stop_reason=self.stop_reason,
            failure=self.failure, received_bytes=self.total_received,
            notifications_discarded=self.notifications,
            arm_to_stop_write_seconds=(self.stop_at - self.open_at if self.stop_written else None),
            bounded_kernel_teardown=False)
        if self.report_stop_clock:
            self.result['stop_requested_monotonic_ns'] = self.stop_requested_monotonic_ns
        self.events.append(dict(event='finished', **self.result))

    def receive(self, data, now):
        if self.result is not None:
            return
        self.total_received += len(data)
        limit = 131072 if self.open_complete else 16384
        if self.total_received > limit or len(self.buffer) + len(data) > 16384:
            self.fail('receive_bound', now)
            return
        self.buffer += data
        try:
            while self.buffer:
                try:
                    text = self.buffer.decode('utf-8')
                except UnicodeDecodeError as error:
                    if error.reason == 'unexpected end of data' and error.end == len(self.buffer):
                        return
                    raise
                text = text.lstrip()
                if not text:
                    self.buffer = b''
                    return
                try:
                    value, end = self.decoder.raw_decode(text)
                except json.JSONDecodeError:
                    return
                self.buffer = text[end:].encode()
                if isinstance(value, dict) and 'method' in value and 'id' not in value:
                    self.notifications += 1
                    if self.notifications > 32:
                        raise ValueError('notification bound')
                    continue
                self._reply(value, now)
        except (ValueError, RecursionError, UnicodeError, TypeError, KeyError):
            self.fail('invalid_reply', now)

    def _reply(self, rows, now):
        if not isinstance(rows, list):
            raise ValueError('expected response array')
        identifiers = tuple(sorted(row.get('id') for row in rows if isinstance(row, dict)))
        kind = self.awaiting.pop(identifiers)
        values = results(rows, identifiers)
        if kind == 'stop':
            flags = values[1000]
            idle = (isinstance(flags, dict) and set(flags) == {'Player.HasMedia'}
                    and flags['Player.HasMedia'] is False and values[1001] == [])
            status = ('observed_start_then_idle' if idle and self.owned_start and not self.failure
                      else 'unresolved_possible_pending_open')
            self._finish(status)
            return
        if self.stop_reason is not None:
            return
        if kind == 'admission':
            before = kodi.checked_results(rows, player_state=True)
            flags = before.get('player_flags', {})
            if (before['status'] != 'observed' or before['application'] != self.application
                    or before['active_players'] or flags.get('Player.HasMedia') is not False
                    or flags.get('System.HasLocks') is not False
                    or before['video_properties'] != dict(type='video', playlistid=1,
                                                         repeat='off', partymode=False, live=False)
                    or before['videoplayer'] != dict(name='VideoPlayer', type='video',
                                                      playsaudio=True, playsvideo=True)):
                self._finish('not_admitted')
                return
            self.context = before
            self._queue('configure', [request('JSONRPC.SetConfiguration',
                        dict(notifications={key: False for key in FLAGS}), 8)])
        elif kind == 'configure':
            configuration = values[8]
            notifications = configuration.get('notifications') if isinstance(configuration, dict) else None
            if (not isinstance(configuration, dict) or set(configuration) != {'notifications'}
                    or not isinstance(notifications, dict) or set(notifications) != set(FLAGS)
                    or any(value is not False for value in notifications.values())):
                self._finish('not_admitted')
                return
            self.ready = True
            self.events.append(dict(event='ready', context=self.context))
        elif kind == 'poll':
            active, properties = (values[key] for key in identifiers)
            if active == [] or properties is None:
                self.progress_ms = self.selection_ms = None
                self.next_poll = now + .5
                return
            if (active != [dict(playerid=1, type='video', playertype='internal')]
                    or type(active[0]['playerid']) is not int
                    or not isinstance(properties, dict) or set(properties) != {'time', 'speed'}
                    or type(properties['speed']) is not int or properties['speed'] != 1):
                raise ValueError('unexpected playback state')
            clock = properties['time']
            bounds = dict(hours=99999, minutes=59, seconds=59, milliseconds=999)
            if (not isinstance(clock, dict) or set(clock) != set(bounds)
                    or any(type(clock[key]) is not int or not 0 <= clock[key] <= bound
                           for key, bound in bounds.items())):
                raise ValueError('invalid time')
            milliseconds = ((clock['hours'] * 60 + clock['minutes']) * 60 + clock['seconds']) * 1000 + clock['milliseconds']
            if self.progress_ms is not None and milliseconds > self.progress_ms:
                self._queue('item', [request('Player.GetItem', dict(playerid=1, properties=['file']), self.next_id)])
                self.next_id += 1
            else:
                self.next_poll = now + .5
            self.progress_ms = milliseconds
        elif kind == 'item':
            value = values[identifiers[0]]
            item = value.get('item') if isinstance(value, dict) and set(value) == {'item'} else None
            if (not isinstance(item, dict) or set(item) - {'id', 'type', 'label', 'file'}
                    or not {'type', 'label', 'file'} <= set(item)
                    or not isinstance(item['label'], str) or len(item['label']) > 4096
                    or item['type'] not in ('unknown', 'movie', 'episode', 'musicvideo')
                    or item['file'] != self.target):
                self.fail('ownership_mismatch', now)
                return
            if self.selection_ms is not None and self.progress_ms > self.selection_ms:
                self.owned_start = True
                self.events.append(dict(event='owned_start', progress_ms=self.progress_ms))
            else:
                self.selection_ms = self.progress_ms
                self.next_poll = now + .5


def _send_outgoing(trial, sock):
    try:
        count = sock.send(trial.outgoing)
        trial.sent(count, time.monotonic())
    except BlockingIOError:
        return
    except BaseException:
        # Unknown wire length: never replay or append JSON to a possibly partial frame.
        trial.failure = 'ambiguous_write'
        trial._finish('unresolved_possible_pending_open' if trial.open_at is not None else 'not_started')


def _emergency_stop(trial, sock):
    """Resume the same stream's bounded cleanup after an outer-owner interruption."""
    now = time.monotonic()
    trial.fail('guard_failure', now)
    deadline = now + 10
    while trial.result is None and time.monotonic() < deadline:
        trial.tick(time.monotonic(), lease_alive=False)
        if trial.result is not None:
            break
        readable, writable, _ = select.select([sock], [sock] if trial.outgoing else [], [], .05)
        try:
            if sock in readable:
                data = sock.recv(4096)
                if not data:
                    break
                trial.receive(data, time.monotonic())
            if sock in writable and trial.outgoing:
                _send_outgoing(trial, sock)
        except BlockingIOError:
            continue
    if trial.result is None:
        trial._finish('unresolved_possible_pending_open')


def run_guard(sock, lease_fd, report_fd, target, application, *, allow_open=False, report_stop_clock=False):
    """Own supplied socket/pipes; parent EOF or lease expiry requests ordered Stop."""
    if signal.getsignal(signal.SIGPIPE) != signal.SIG_IGN:
        errors = []
        try:
            sock.close()
        except OSError:
            errors.append('socket_close')
        for name, descriptor in (('lease_close', lease_fd), ('report_close', report_fd)):
            try:
                os.close(descriptor)
            except OSError:
                errors.append(name)
        return dict(status='not_started', failure='unsafe_sigpipe', control_cleanup_errors=errors)
    trial = None
    pending = bytearray()
    report_alive = lease_alive = True
    last_lease = time.monotonic()
    cleanup_errors = []
    try:
        sock.setblocking(False)
        os.set_blocking(lease_fd, False)
        os.set_blocking(report_fd, False)
        trial = Trial(target, application, last_lease, allow_open=allow_open, report_stop_clock=report_stop_clock)
        while trial.result is None:
            now = time.monotonic()
            trial.tick(now, lease_alive=lease_alive and now - last_lease < 2)
            while trial.events:
                event = trial.events.pop(0)
                if event['event'] == 'finished':
                    continue
                pending.extend((json.dumps(event, separators=(',', ':')) + '\n').encode())
            if len(pending) > 32768:
                report_alive = False
                pending.clear()
                trial.fail('report_bound', now)
            if trial.result is not None:
                break
            readers = [sock] + ([lease_fd] if lease_alive else [])
            writers = ([sock] if trial.outgoing else []) + ([report_fd] if pending and report_alive else [])
            try:
                readable, writable, _ = select.select(readers, writers, [], .05)
                now = time.monotonic()
                if lease_fd in readable:
                    data = os.read(lease_fd, 64)
                    if not data:
                        lease_alive = False
                    else:
                        last_lease = now
                        try:
                            for byte in data:
                                if byte == ord('G'):
                                    trial.start(now)
                                elif byte != ord('.'):
                                    raise ValueError('invalid lease byte')
                        except ValueError:
                            trial.fail('lease_protocol', now)
                trial.tick(now, lease_alive=lease_alive and now - last_lease < 2)
                if trial.result is not None:
                    break
                if sock in readable:
                    data = sock.recv(4096)
                    if not data:
                        trial.failure = 'peer_disconnected'
                        trial._finish('unresolved_possible_pending_open' if trial.open_bytes else 'not_started')
                    else:
                        trial.receive(data, now)
                if sock in writable and trial.outgoing:
                    _send_outgoing(trial, sock)
                if report_fd in writable and pending:
                    try:
                        count = os.write(report_fd, pending)
                        if count <= 0:
                            raise BrokenPipeError()
                        del pending[:count]
                    except BlockingIOError:
                        pass
                    except OSError:
                        report_alive = lease_alive = False
                        pending.clear()
                        trial.tick(time.monotonic(), lease_alive=False)
            except (BlockingIOError, InterruptedError):
                continue
            except (OSError, ValueError):
                trial.failure = 'transport_failure'
                trial._finish('unresolved_possible_pending_open' if trial.open_bytes else 'not_started')
            except BaseException:
                trial.fail('owner_interrupted', time.monotonic())
    except BaseException:
        if trial is None:
            outcome = dict(status='not_started', failure='guard_setup')
        else:
            try:
                if trial.result is None:
                    _emergency_stop(trial, sock)
            except BaseException:
                trial.failure = 'guard_failure'
                trial._finish('unresolved_possible_pending_open' if trial.open_complete or trial.open_bytes else 'not_started')
            outcome = trial.result
    else:
        outcome = trial.result
    finally:
        try:
            sock.close()
        except OSError:
            cleanup_errors.append('socket_close')
        try:
            os.close(lease_fd)
        except OSError:
            cleanup_errors.append('lease_close')
    outcome['control_cleanup_errors'] = cleanup_errors
    if cleanup_errors:
        outcome['status'] = 'unresolved_cleanup'
    if report_alive:
        pending.extend((json.dumps(dict(event='finished', **outcome), separators=(',', ':')) + '\n').encode())
    try:
        deadline = time.monotonic() + 1
        while pending and report_alive and time.monotonic() < deadline:
            if select.select([], [report_fd], [], .05)[1]:
                try:
                    count = os.write(report_fd, pending)
                    if count <= 0:
                        break
                    del pending[:count]
                except BlockingIOError:
                    continue
    except (OSError, ValueError):
        pass
    finally:
        os.close(report_fd)
    return outcome


def checked_final(event):
    failures = {'unsafe_sigpipe', 'guard_setup', 'guard_failure', 'receive_bound',
        'invalid_reply', 'ownership_mismatch', 'report_bound', 'lease_protocol',
        'peer_disconnected', 'transport_failure', 'owner_interrupted', 'ambiguous_write'}
    cleanup = event.get('control_cleanup_errors')
    if (not isinstance(cleanup, list) or any(type(item) is not str or item not in
            {'socket_close', 'lease_close', 'report_close'} for item in cleanup)
            or len(cleanup) != len(set(cleanup))):
        raise ValueError('invalid cleanup result')
    short = {'event', 'status', 'failure', 'control_cleanup_errors'}
    if set(event) == short:
        if (event['status'] not in ('not_started', 'unresolved_cleanup')
                or event['failure'] not in ('unsafe_sigpipe', 'guard_setup')
                or (event['status'] == 'unresolved_cleanup' and not cleanup)):
            raise ValueError('invalid setup result')
        return {key: value for key, value in event.items() if key != 'event'}
    required = short | {'owned_start', 'open_bytes', 'open_complete', 'stop_written',
        'stop_reason', 'received_bytes', 'notifications_discarded',
        'arm_to_stop_write_seconds', 'bounded_kernel_teardown'}
    if 'stop_requested_monotonic_ns' in event:
        required.add('stop_requested_monotonic_ns')
        clock = event['stop_requested_monotonic_ns']
        if (clock is None and event.get('stop_written')) or (clock is not None and
                (type(clock) is not int or not 0 < clock < 2**63
                 or event.get('open_complete') is not True or event.get('stop_reason') is None)):
            raise ValueError('invalid Stop request clock')
    if (set(event) != required or event['status'] not in
            ('not_started', 'not_admitted', 'unresolved_partial_open',
             'unresolved_possible_pending_open', 'unresolved_cleanup', 'observed_start_then_idle')
            or event['bounded_kernel_teardown'] is not False
            or any(type(event[key]) is not bool for key in ('owned_start', 'open_complete', 'stop_written'))
            or any(type(event[key]) is not int or not 0 <= event[key] <= cap for key, cap in
                   [('open_bytes', 16384), ('received_bytes', 135168), ('notifications_discarded', 33)])
            or (event['failure'] is not None and event['failure'] not in failures)
            or (event['stop_reason'] is not None and event['stop_reason'] not in failures | {'deadline', 'lease_lost'})):
        raise ValueError('invalid final fields')
    elapsed = event['arm_to_stop_write_seconds']
    if event['stop_written']:
        if (not event['open_complete'] or event['stop_reason'] is None
                or type(elapsed) not in (int, float) or not math.isfinite(elapsed) or elapsed < 0):
            raise ValueError('invalid stop evidence')
    elif elapsed is not None:
        raise ValueError('elapsed without Stop')
    if ((event['open_complete'] and not event['open_bytes'])
            or (event['owned_start'] and not event['open_complete'])
            or (event['status'] in ('not_started', 'not_admitted') and
                (event['open_bytes'] or event['open_complete'] or event['owned_start'] or event['stop_written']))
            or (event['status'] == 'unresolved_partial_open' and
                (not event['open_bytes'] or event['open_complete'] or event['stop_written']))
            or (event['status'] == 'unresolved_cleanup' and not cleanup)
            or (cleanup and event['status'] != 'unresolved_cleanup')
            or (event['status'] == 'observed_start_then_idle' and
                (not event['owned_start'] or not event['stop_written'] or event['failure'] is not None))):
        raise ValueError('inconsistent final evidence')
    return {key: value for key, value in event.items() if key != 'event'}


def supervise_guard(process, payload, *, allow_open=False, before_go=None, on_started=None,
                    should_continue=None, on_revoke=None, stop_when=None):
    """Own guardian pipes; callbacks must be nonblocking, completion stops cleanly."""
    ready = owned = go_attempted = go_sent = go_pending = False
    lease_open = True
    error = outcome = None
    buffer = b''
    received = events = 0
    deadline = time.monotonic() + 35
    last_beat = time.monotonic()

    def close_lease(reason=None):
        nonlocal lease_open, error, deadline, go_pending
        error = error or reason
        go_pending = False
        if lease_open:
            lease_open = False
            deadline = time.monotonic() + 8
            try:
                process.stdin.close()
            except OSError:
                error = error or 'lease_close'
            finally:
                if callable(on_revoke):
                    try:
                        on_revoke()
                    except BaseException:
                        error = error or 'revocation_failed'

    try:
        if (type(allow_open) is not bool or (allow_open and
                (not callable(before_go) or not callable(on_started)))
                or (should_continue is not None and not callable(should_continue))
                or (on_revoke is not None and not callable(on_revoke))
                or (stop_when is not None and not callable(stop_when))
                or not isinstance(payload, dict) or set(payload) != {'target', 'application'}):
            raise ValueError('invalid controller arguments')
        if os.getsid(process.pid) != process.pid or os.getpgid(process.pid) != process.pid:
            raise ValueError('guardian is not detached')
        if signal.getsignal(signal.SIGPIPE) != signal.SIG_IGN:
            error = 'unsafe_sigpipe'
            raise ValueError('unsafe signal disposition')
        initial = (json.dumps(payload, separators=(',', ':'), allow_nan=False) + '\n').encode()
        if len(initial) > 8192:
            raise ValueError('configuration bound')
        input_fd, output_fd = process.stdin.fileno(), process.stdout.fileno()
        os.set_blocking(input_fd, False)
        os.set_blocking(output_fd, False)
        while True:
            now = time.monotonic()
            if now >= deadline:
                if lease_open:
                    close_lease('controller_deadline')
                else:
                    error = error or 'report_not_closed'
                    break
            if go_sent and lease_open and should_continue is not None:
                try:
                    if should_continue() is not True:
                        close_lease('continuation_rejected')
                except BaseException:
                    close_lease('continuation_failed')
            if go_sent and lease_open and stop_when is not None:
                try:
                    completed = stop_when()
                    if type(completed) is not bool:
                        raise ValueError('invalid completion decision')
                    if completed:
                        close_lease()
                except BaseException:
                    close_lease('completion_failed')
            writers = ([input_fd] if lease_open and
                       (initial or go_pending or now - last_beat >= .25) else [])
            try:
                readable, writable, _ = select.select([output_fd], writers, [], .05)
                if output_fd in readable:
                    part = os.read(output_fd, min(4096, 65537 - received))
                    if not part:
                        if outcome is None or buffer:
                            error = error or 'missing_guard_result'
                        break
                    received += len(part)
                    buffer += part
                    if received > 65536:
                        raise ValueError('report total bound')
                    while b'\n' in buffer:
                        if outcome is not None:
                            raise ValueError('report after terminal event')
                        line, buffer = buffer.split(b'\n', 1)
                        if len(line) > 16384:
                            raise ValueError('report line bound')
                        event = json.loads(line, object_pairs_hook=kodi.unique_fields)
                        json.dumps(event, allow_nan=False)
                        events += 1
                        if not isinstance(event, dict) or events > 3:
                            raise ValueError('invalid guardian event')
                        kind = event.get('event')
                        if kind == 'ready':
                            if ready or set(event) != {'event', 'context'} or not isinstance(event['context'], dict):
                                raise ValueError('invalid ready event')
                            ready = True
                            if allow_open:
                                try:
                                    if before_go(event['context']) is True:
                                        go_pending = True
                                    else:
                                        close_lease('gate_rejected')
                                except BaseException:
                                    close_lease('controller_interrupted')
                            else:
                                close_lease()
                        elif kind == 'owned_start':
                            if (owned or not go_attempted or set(event) != {'event', 'progress_ms'}
                                    or type(event['progress_ms']) is not int or event['progress_ms'] < 0):
                                raise ValueError('invalid progress event')
                            owned = True
                            if lease_open:
                                try:
                                    on_started(event)
                                except BaseException:
                                    close_lease('controller_interrupted')
                        elif kind == 'finished':
                            validated = checked_final(event)
                            if ((not go_attempted and validated.get('open_bytes', 0))
                                    or (validated['status'] == 'observed_start_then_idle' and not owned)):
                                raise ValueError('uncorrelated final evidence')
                            outcome = validated
                            close_lease()
                        else:
                            raise ValueError('unknown guardian event')
                    if len(buffer) > 16384:
                        raise ValueError('report line bound')
                if outcome is not None and buffer:
                    raise ValueError('trailing terminal data')
                if input_fd in writable and lease_open:
                    if initial:
                        count = os.write(input_fd, initial)
                        if count <= 0:
                            raise BrokenPipeError()
                        initial = initial[count:]
                    elif go_pending:
                        # Attempt precedes syscall: interruption after a sent byte must not imply no Go.
                        go_attempted, go_pending = True, False
                        try:
                            if os.write(input_fd, b'G') != 1:
                                raise BrokenPipeError()
                            go_sent = True
                            last_beat = time.monotonic()
                        except BaseException:
                            close_lease('go_write_uncertain')
                    else:
                        if os.write(input_fd, b'.') != 1:
                            raise BrokenPipeError()
                        last_beat = time.monotonic()
            except (BlockingIOError, InterruptedError):
                continue
            except KeyboardInterrupt:
                close_lease('controller_interrupted')
    except (OSError, ValueError, TypeError, RecursionError):
        error = error or 'controller_protocol'
    except BaseException:
        error = error or 'controller_interrupted'
    finally:
        close_lease()
        try:
            process.stdout.close()
        except OSError:
            error = error or 'report_close'
        try:
            exit_code = process.wait(timeout=8)
            reaped = True
        except subprocess.TimeoutExpired:
            exit_code, reaped = None, False
            error = error or 'guard_unreaped'
        if reaped and exit_code != 0:
            error = error or 'guard_exit'
    return dict(ready=ready, owned_start_observed=owned, go_attempted=go_attempted,
                go_sent=go_sent, guard_result=outcome, guard_reaped=reaped,
                guard_exit_code=exit_code, error=error, report_bytes=received)


if __name__ == '__main__':
    raise SystemExit('Requires separately reviewed frozen playback entry; no standalone execution')
