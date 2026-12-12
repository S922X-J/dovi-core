# SPDX-License-Identifier: GPL-2.0-only OR MIT
"""Default-disarmed entry-only sample window; requires an exact reviewed owner.

Two queried perf identifiers distinguish entry metadata from sanitized encline RAW.
Marker splits are observations, not invocation identity or hardware completion.
Fixed presence modes retain zero/multiple entries; zero is inconclusive.
"""
import ctypes
import errno
import fcntl
import mmap
import os
import resource
import signal
import struct
import time

from tools import device_perf as perf
from tools import device_perf_raw as raw

ENTRY_LABELS = {'vsync_rdma_process': 'RDMA-ENTRY', 'vsync_rdma_config': 'RDMA-ENTRY',
                'amdolby_vision_process': 'DV-PROCESS-ENTRY', 'amdv_update_setting': 'DV-SETTING-ENTRY',
                'amdv_control_path': 'DV-CONTROL-ENTRY',
                'update_stb_core_setting_flag': 'DV-ACCEPT-ENTRY'}


def _entry_label(target, observation):
    if (type(target) is not str or target not in ENTRY_LABELS
            or type(observation) is not str or observation not in ('strict_window', 'control_presence', 'accepted_result_presence')
            or (target == 'amdv_control_path') != (observation == 'control_presence')
            or (target == 'update_stb_core_setting_flag') != (observation == 'accepted_result_presence')):
        raise ValueError('unsupported fixed entry target or observation')
    return ENTRY_LABELS[target]


def attribute_bytes(kind, *, name_address=0):
    if (kind not in ('anchor', 'entry') or type(name_address) is not int
            or not 0 <= name_address < 1 << 64
            or (kind == 'entry') != (name_address != 0)):
        raise ValueError('invalid fixed event attributes')
    return struct.pack('<IIQQQQQIIQQQQIi',
        2 if kind == 'anchor' else 6, 96, 1562 if kind == 'anchor' else 0,
        1, 66692 if kind == 'anchor' else 65668, 3, 1 | (1 << 25),
        0, 0, name_address, 0, 0, 0, 0, 1)  # disabled, CLOCK_MONOTONIC; no return probe.


def parse_prefix(data, anchor_id, entry_id, *, target='vsync_rdma_process', observation='strict_window'):
    entry_label = _entry_label(target, observation)
    presence = observation != 'strict_window'
    if (any(type(n) is not int or not 0 < n < 1 << 64 for n in (anchor_id, entry_id))
            or anchor_id == entry_id or not 0 < len(data) < raw.CAPACITY):
        raise ValueError('invalid identifiers or prefix size')
    rows = []
    counts = dict(anchor=0, entry=0)
    offset = 0
    while offset < len(data):
        if len(data) - offset < 8:
            raise ValueError('truncated record header')
        kind, misc, size = struct.unpack_from('<IHH', data, offset)
        if kind != 9:
            raise ValueError('rejected perf record type')
        if len(data) - offset < 32:
            raise ValueError('truncated sample')
        identifier, timestamp, cpu, reserved = struct.unpack_from('<QQII', data, offset + 8)
        if (misc != 1 or size < 32 or size > 264 or size % 8
                or offset + size > len(data) or cpu != 0 or reserved != 0
                or timestamp == 0 or len(rows) >= 512
                or (rows and timestamp < rows[-1]['time_ns'])):
            raise ValueError('loss or malformed sample')
        if identifier == entry_id:
            if size != 32:
                raise ValueError('unexpected entry payload')
            row = dict(time_ns=timestamp, cpu=0, label=entry_label)
            counts['entry'] += 1
        elif identifier == anchor_id:
            # Remove only leading IDENTIFIER; reuse unchanged encline RAW validation.
            legacy = struct.pack('<IHH', kind, misc, size - 8) + data[offset + 16:offset + size]
            row, = raw.parse_prefix(legacy)
            counts['anchor'] += 1
        else:
            raise ValueError('unknown perf identifier')
        rows.append(row)
        offset += size

    splits = []; activity = []; rejected = []; outside = 0
    current = None; entries = []; reason = None; pre_active = False
    for row in rows:
        label = row['label']
        if label in ('ENTER-PRE-VSYNC', 'AFTER-PRE-VSYNC-RDMA'):
            pre_active = label == 'ENTER-PRE-VSYNC'
            if current is not None:
                reason = reason or 'pre_vsync_overlap'
        elif label == 'ENTER-VSYNC':
            if current is not None:
                reason = reason or 'repeated_enter'
            else:
                current = row; entries = []
                reason = 'pre_vsync_overlap' if pre_active else None
        elif label == entry_label:
            if current is None:
                outside += 1
            else:
                entries.append(row['time_ns'])
        elif label == 'AFTER-RDMA':
            if current is None:
                rejected.append('unmatched_after')
                continue
            enter, after = current['time_ns'], row['time_ns']
            if not reason:
                if not presence and len(entries) != 1:
                    reason = 'missing_entry' if not entries else 'multiple_entries'
                elif not enter < after or any(not enter < t < after for t in entries):
                    reason = 'non_strict_time'
                elif current['start_line'] != row['start_line']:
                    reason = 'start_line_mismatch'
            if reason:
                rejected.append(reason)
            elif presence:
                activity.append(dict(enter_ns=enter, after_ns=after, entry_times_ns=entries))
            else:
                marker = entries[0]
                splits.append(dict(enter_ns=enter, entry_ns=marker, after_ns=after,
                                   pre_marker_ns=marker-enter, post_marker_ns=after-marker))
            current = None; entries = []; reason = None
    if current is not None:
        rejected.append('incomplete_window')
    if presence:
        contained = sum(len(window['entry_times_ns']) for window in activity)
        return dict(samples=rows, counts=counts, activity_windows=activity, contained_entries=contained,
                    observation='entry_observed' if contained else 'inconclusive_no_contained_entry',
                    rejected_windows=rejected, outside_entries=outside)
    return dict(samples=rows, counts=counts, splits=splits,
                rejected_windows=rejected, outside_entries=outside)


def capture(library_metadata, *, admit=None, deadline_ns=None, target='vsync_rdma_process',
            observation='strict_window'):
    """Caller owns fresh preflight, single-use authority, alarm and process exit.

    SIGINT must terminate this short-lived owner, not raise between native resource
    acquisition and Python ownership bookkeeping. Death is fallback, not drain proof.
    """
    fds = dict(anchor=None, entry=None)
    disable_needed = set()
    mapping = None
    stage = 'admission'
    report = dict(ok=False, samples=[], opened_fds=0, closed_fds=0, open_attempts=0,
                  unmapped=False, cleanup_errors=[], counters={}, windows={})

    def check_time():
        if deadline_ns - time.monotonic_ns() < 1_500_000_000:
            raise ValueError('entry setup deadline expired')

    def check_admission():
        try:
            allowed = admit()
        except BaseException:
            raise ValueError('entry admission unavailable') from None
        if allowed is not True:
            raise ValueError('entry admission rejected')
        check_time()

    def open_owned(kind):
        check_admission()
        attr = ctypes.create_string_buffer(attribute_bytes(kind,
            name_address=ctypes.addressof(name) if kind == 'entry' else 0), 96)
        report['open_attempts'] += 1
        fd = perf.native_call(241, ctypes.byref(attr), ctypes.c_long(-1), ctypes.c_long(0),
                              ctypes.c_long(-1), ctypes.c_ulong(8))
        if type(fd) is not int or fd < 0:
            raise ValueError('invalid native descriptor')
        fds[kind] = fd
        report['opened_fds'] += 1
        disable_needed.add(kind)
        check_time()
        if fd < 3 or not fcntl.fcntl(fd, fcntl.F_GETFD) & fcntl.FD_CLOEXEC:
            raise ValueError('unexpected descriptor or missing CLOEXEC')
        check_time()
        identifier = bytearray(8)
        fcntl.ioctl(fd, 0x80082407, identifier, True)
        check_time()
        value, = struct.unpack('<Q', identifier)
        if value == 0:
            raise ValueError('zero perf identifier')
        return value

    def disable(kind):
        if kind in disable_needed:
            disable_needed.remove(kind)
            fcntl.ioctl(fds[kind], 0x2401, 0)
            if kind in report['windows']:
                report['windows'][kind]['disable_return_ns'] = time.monotonic_ns()

    def close_owned(kind):
        fd = fds[kind]
        if fd is None:
            return True
        fds[kind] = None  # Linux close errors are ambiguous; never retry this descriptor.
        try:
            os.close(fd)
            try:
                fcntl.fcntl(fd, fcntl.F_GETFD)
            except OSError as error:
                if error.errno != errno.EBADF:
                    raise
            else:
                raise ValueError('descriptor still accessible')
            report['closed_fds'] += 1
            return True
        except BaseException as error:
            report['cleanup_errors'].append(dict(resource=kind, operation='close', type=type(error).__name__))
            return False

    def unmap_owned():
        nonlocal mapping
        if mapping is None:
            return True
        owned = mapping
        mapping = None
        try:
            owned.close()
            if not owned.closed:
                raise ValueError('mapping not closed')
            report['unmapped'] = True
            return True
        except BaseException as error:
            report['cleanup_errors'].append(dict(resource='mapping', operation='unmap', type=type(error).__name__))
            return False

    try:
        entry_label = _entry_label(target, observation)
        presence = observation != 'strict_window'
        required_signals = {signal.SIGINT, signal.SIGTERM, signal.SIGHUP, signal.SIGALRM}
        if (not callable(admit) or type(deadline_ns) is not int
                or not 0 < deadline_ns - time.monotonic_ns() <= 8_000_000_000
                or any(signal.getsignal(sig) is not signal.SIG_DFL for sig in required_signals)):
            raise ValueError('explicit bounded owner admission required')
        if signal.pthread_sigmask(signal.SIG_BLOCK, set()) & required_signals:
            raise ValueError('required owner signals must be unblocked')
        remaining, interval = signal.getitimer(signal.ITIMER_REAL)
        if not (deadline_ns - time.monotonic_ns()) / 1e9 <= remaining <= 10 or interval != 0:
            raise ValueError('bounded terminating owner alarm required')
        check_admission()
        perf.check_abi()
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
        if os.sysconf('SC_PAGE_SIZE') != raw.PAGE:
            raise ValueError('unexpected page size')
        stage = 'atomic'
        atomic = raw.prepare_atomic(library_metadata)
        name = ctypes.create_string_buffer(target.encode('ascii'))
        stage = 'anchor_open'
        anchor_id = open_owned('anchor')
        perf.query_bpf(fds['anchor'])
        check_time()
        stage = 'mapping'
        mapping = mmap.mmap(fds['anchor'], raw.PAGE + raw.CAPACITY, flags=mmap.MAP_SHARED,
                            prot=mmap.PROT_READ | mmap.PROT_WRITE, trackfd=False)
        check_time()
        if (raw.acquire_head(mapping, atomic) != 0
                or struct.unpack_from('<QQQ', mapping, 1032) != (0, raw.PAGE, raw.CAPACITY)):
            raise ValueError('unexpected initial ring state')
        stage = 'entry_open'
        entry_id = open_owned('entry')
        if anchor_id == entry_id:
            raise ValueError('duplicate perf identifiers')
        report['identifiers'] = dict(anchor=anchor_id, entry=entry_id)
        stage = 'route'
        check_time()
        fcntl.ioctl(fds['entry'], 0x2405, fds['anchor'])
        for kind in ('entry', 'anchor'):
            stage = 'enable_' + kind
            check_admission()
            report['windows'][kind] = dict(enable_request_ns=time.monotonic_ns())
            fcntl.ioctl(fds[kind], 0x2402, 256)  # Soft sample budget, not global-hook work cap.
        stage = 'window'
        time.sleep(1)
        for kind in ('anchor', 'entry'):
            disable(kind)
        anchor_window = report['windows']['anchor']
        report['enable_to_disable_ns'] = anchor_window['disable_return_ns'] - anchor_window['enable_request_ns']
        if report['enable_to_disable_ns'] > 2_000_000_000 or time.monotonic_ns() > deadline_ns:
            raise ValueError('sample window overrun')
        stage = 'counts'
        for kind in ('anchor', 'entry'):
            counter = perf.decode_count(os.read(fds[kind], 24))
            report['counters'][kind] = counter
            minimum = 0 if presence and kind == 'entry' else 1
            if not minimum <= counter['count'] < 256 or counter['time_enabled_ns'] != counter['time_running_ns']:
                raise ValueError('missing samples, budget or scheduling gap')
        perf.query_bpf(fds['anchor'])  # This ioctl is not supported on the kprobe FD.
        stage = 'entry_close'
        if not close_owned('entry'):
            raise ValueError('uncertain probe close')
        stage = 'snapshot'
        head = raw.acquire_head(mapping, atomic)
        if not 0 < head < raw.CAPACITY:
            raise ValueError('empty or full ring')
        prefix = bytes(mapping[raw.PAGE:raw.PAGE + head])
        after = raw.acquire_head(mapping, atomic)
        if after != head or struct.unpack_from('<Q', mapping, 1032)[0] != 0:
            raise ValueError('published head or tail changed')
        report.update(head=head, head_after_copy=after, prefix_bytes=len(prefix),
                      prefix_sha256=raw.meta.hashlib.sha256(prefix).hexdigest())
        stage = 'release'
        unmapped = unmap_owned()
        closed = close_owned('anchor')
        if not unmapped or not closed:
            raise ValueError('uncertain ring release')
        stage = 'parse'
        parsed = parse_prefix(prefix, anchor_id, entry_id, target=target, observation=observation)
        coverage = parsed['activity_windows'] if presence else parsed['splits']
        if (any(parsed['counts'][k] != report['counters'][k]['count'] for k in fds)
                or not coverage or time.monotonic_ns() > deadline_ns):
            raise ValueError('count mismatch, no usable coverage or deadline')
        for row in parsed['samples']:
            window = report['windows']['entry' if row['label'] == entry_label else 'anchor']
            if not window['enable_request_ns'] <= row['time_ns'] <= window['disable_return_ns']:
                raise ValueError('sample outside observed control interval')
        report.update(parsed)
        report['ok'] = True
    except BaseException as error:
        report['error'] = dict(stage=stage, type=type(error).__name__)
        if isinstance(error, OSError) and type(error.errno) is int and 0 < error.errno < 4096:
            report['error']['errno'] = error.errno
    finally:
        for kind in ('anchor', 'entry'):
            if fds[kind] is not None:
                try:
                    disable(kind)
                except BaseException as error:
                    report['cleanup_errors'].append(dict(resource=kind, operation='disable', type=type(error).__name__))
        close_owned('entry')
        unmap_owned()
        close_owned('anchor')
        if report['cleanup_errors']:
            report['ok'] = False
        if not report['ok']:
            report['samples'] = []
    return report


if __name__ == '__main__':
    raise SystemExit('Requires a separately reviewed pinned entry-probe owner; no direct invocation.')
