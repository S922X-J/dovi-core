# SPDX-License-Identifier: GPL-2.0-only OR MIT
"""Fixed stock encline count experiment; only a separately pinned runner may invoke main.

No raw samples, mmap, tracefs writes, program attachment, fork or FD transfer.
Source-level release plus owner death supplies cleanup; kernel stalls remain a limit.
"""
import ctypes
import errno
import fcntl
import os
import signal
import struct
import sys
import time

from tools import device_identity as meta

TRACE = '/sys/kernel/tracing/'
TRACE_FILES = ('current_tracer', 'tracing_on', 'trace_clock', 'set_event', 'trace_options',
               'buffer_size_kb', 'buffer_total_size_kb', 'events/video/encline/format',
               'events/video/encline/enable')
SUPPORT_FILES = ('/sys/devices/system/cpu/online', '/sys/devices/system/cpu/possible',
                 '/sys/devices/tracepoint/type', '/proc/sys/kernel/perf_event_paranoid')
# Fixed to the observed support snapshot; drift requires a new preflight.
CPUS = tuple(range(6))
EVENT_ID = 1562


def check_abi():
    if (sys.platform != 'linux' or os.uname().machine != 'aarch64'
            or sys.byteorder != 'little' or ctypes.sizeof(ctypes.c_void_p) != 8
            or ctypes.sizeof(ctypes.c_long) != 8):
        raise ValueError('requires reviewed Linux AArch64 LP64 little-endian ABI')


def native_call(number, *args):
    call = ctypes.CDLL(None, use_errno=True).syscall
    call.restype = ctypes.c_long
    call.argtypes = [ctypes.c_long]
    result = call(ctypes.c_long(number), *args)
    if result == -1:
        error = ctypes.get_errno()
        raise OSError(error, os.strerror(error))
    return result


def open_event(event_id, cpu):
    if event_id != EVENT_ID or cpu not in CPUS:
        raise ValueError('event/CPU outside reviewed scope')
    # VER0: tracepoint, disabled, time-enabled/running; all sampling/inherit fields zero.
    attr = ctypes.create_string_buffer(struct.pack('<IIQQQQQIIQ',
        2, 64, event_id, 0, 0, 3, 1, 0, 0, 0), 64)
    return native_call(241, ctypes.byref(attr), ctypes.c_long(-1), ctypes.c_long(cpu),
                       ctypes.c_long(-1), ctypes.c_ulong(8))


def query_bpf(fd):
    data = bytearray(8)  # ids_len=0: count only, no program IDs or program reads.
    fcntl.ioctl(fd, 0xc008240a, data, True)
    ids_len, count = struct.unpack('<II', data)
    if ids_len != 0 or count != 0:
        raise ValueError('associated BPF state is not the required empty snapshot')


def decode_count(raw):
    if len(raw) != 24:
        raise ValueError('short/oversized perf count record')
    count, enabled, running = struct.unpack('<QQQ', raw)
    if not 0 < running <= enabled <= 10_000_000_000:
        raise ValueError('invalid/out-of-bound perf running times')
    return dict(count=count, time_enabled_ns=enabled, time_running_ns=running)


def count_window():
    fds = []
    report = dict(ok=False, samples=[], closed_fds=0, close_errors=[])
    try:
        for cpu in CPUS:
            fd = open_event(EVENT_ID, cpu)
            fds.append(fd)
            if fd < 3 or not fcntl.fcntl(fd, fcntl.F_GETFD) & fcntl.FD_CLOEXEC:
                raise ValueError('unexpected perf FD or missing CLOEXEC')
            query_bpf(fd)
        start = time.monotonic_ns()
        for fd in fds:
            fcntl.ioctl(fd, 0x2400, 0)  # no group flag
        time.sleep(1)
        for fd in fds:
            fcntl.ioctl(fd, 0x2401, 0)
        report['enable_to_disable_ns'] = time.monotonic_ns() - start
        for cpu, fd in zip(CPUS, fds):
            sample = decode_count(os.read(fd, 24))
            query_bpf(fd)
            report['samples'].append(dict(cpu=cpu, **sample))
        if report['enable_to_disable_ns'] > 2_000_000_000:
            raise ValueError('nominal one-second window overran two seconds')
        report['ok'] = True
    except BaseException as error:
        report['error'] = dict(type=type(error).__name__, message=str(error))
    finally:
        for fd in reversed(fds):
            try:
                os.close(fd)
                try:
                    fcntl.fcntl(fd, fcntl.F_GETFD)
                except OSError as error:
                    if error.errno != errno.EBADF:
                        raise
                else:
                    raise ValueError('closed FD still accessible')
                report['closed_fds'] += 1
            except BaseException as error:
                # Linux close failures must not be retried: the FD may already be released.
                report['ok'] = False
                report['close_errors'].append(dict(fd=fd, type=type(error).__name__, message=str(error)))
        report['opened_fds'] = len(fds)
    return report


def capture_controls():
    values = {TRACE + name: meta.read_bytes(TRACE + name,
              262144 if name == 'set_event' else 16384).decode('utf-8').strip()
              for name in TRACE_FILES}
    values.update({path: meta.text(path) for path in SUPPORT_FILES})
    values[TRACE + 'instances'] = meta.inventory(TRACE + 'instances')
    return values


def free_memory():
    raw = meta.read_bytes('/proc/vmstat', 16384)
    rows = [line.split() for line in raw.decode('ascii').splitlines()
            if line.split()[:1] == ['nr_free_pages']]
    if len(rows) != 1 or len(rows[0]) != 2 or not rows[0][1].isascii() or not rows[0][1].isdigit():
        raise ValueError('missing/invalid free-page counter')
    page_size = os.sysconf('SC_PAGE_SIZE')
    if page_size not in (4096, 16384, 65536):
        raise ValueError('unexpected page size')
    free_bytes = int(rows[0][1]) * page_size
    if free_bytes < 256 * 1024 * 1024:
        raise ValueError('less than 256MiB free-page headroom; no perf open')
    return dict(free_bytes=free_bytes, page_size=page_size,
                source='/proc/vmstat:nr_free_pages', sha256=meta.hashlib.sha256(raw).hexdigest())


def main(expected, *, sample_window=None):
    meta.EMITTED = 0
    signal.signal(signal.SIGALRM, signal.SIG_DFL)
    signal.alarm(60)
    started = time.monotonic()
    initial = initial_modules = None
    failed = False
    try:
        boot = meta.boot_id()
        meta.emit('start', boot_id=boot)
        initial = meta.identity()
        check_abi()
        initial_modules = meta.modules(meta.text('/proc/modules', 1048576))
        meta.emit('modules_start', selected=initial_modules)
        if boot != expected['boot_id'] or capture_controls() != expected['controls']:
            raise ValueError('support baseline drift; no perf open')
        meta.emit('memory', **free_memory())
        if time.monotonic() - started > 30:
            raise ValueError('precheck too slow; no perf open')
        # Independent remote lifetime; no output while owned perf descriptors are active.
        signal.alarm(10)
        report = count_window() if sample_window is None else sample_window()
        failed = not report['ok']
        meta.emit('perf_counts' if sample_window is None else 'perf_samples', **report)
    except BaseException as error:
        failed = True
        meta.emit('error', type=type(error).__name__, message=str(error))
    finally:
        end_identity = end_modules = end_controls = end_boot = None
        try:
            end_identity = meta.identity() if initial is not None else None
            end_modules = meta.modules(meta.text('/proc/modules', 1048576))
            end_controls = capture_controls() if initial is not None else None
            meta.emit('controls_end', values=end_controls)
        except Exception as error:
            failed = True
            meta.emit('end_error', type=type(error).__name__, message=str(error))
        try:
            end_boot = meta.boot_id()
        except Exception as error:
            failed = True
            meta.emit('end_error', type=type(error).__name__, message=str(error))
        stable = lambda rows: [{k:v for k,v in row.items() if k != 'refcount'} for row in rows]
        same_modules = (initial_modules is not None and end_modules is not None
                        and stable(initial_modules) == stable(end_modules))
        same_identity = initial is not None and initial == end_identity
        same_controls = end_controls == expected['controls']
        same_boot = end_boot == expected['boot_id']
        failed = failed or not (same_modules and same_identity and same_controls and same_boot)
        meta.emit('end', boot_id=end_boot, modules=end_modules, same_identity=same_identity,
                  same_controls=same_controls, same_boot=same_boot,
                  selected_module_metadata_unchanged=same_modules,
                  status=('failed' if failed else 'bounded_count_pass'
                          if sample_window is None else 'bounded_sample_pass'),
                  elapsed_seconds=time.monotonic()-started)
        signal.alarm(0)
    return int(failed)


if __name__ == '__main__':
    raise SystemExit('Requires separately reviewed pinned experiment runner; no direct invocation.')
