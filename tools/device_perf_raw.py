# SPDX-License-Identifier: GPL-2.0-only OR MIT
"""One fixed CPU0 encline published-prefix sample window; requires pinned runner.

Never advances data_tail. Export only allowlisted labels, lines, CPU and timestamps;
raw PID/padding remain transient. No ordinary-load fallback for acquire publication.
"""
import ctypes
import errno
import fcntl
import mmap
import os
import resource
import stat
import struct
import time

from tools import device_identity as meta
from tools import device_perf as perf

PAGE = 4096
CAPACITY = 16 * PAGE
LIBRARY = '/usr/lib/libatomic.so.1.2.0'
LABELS = {b'ENTER-VSYNC', b'AFTER-RDMA', b'ENTER-PRE-VSYNC', b'AFTER-PRE-VSYNC-RDMA'}


def acquire_head(mapping, atomic):
    cell = ctypes.c_uint64.from_buffer(mapping, 1024)
    try:
        address = ctypes.addressof(cell)
        if address % 8 or not atomic[2](8, address):
            raise ValueError('aligned lock-free 64-bit acquire unavailable')
        return atomic[1](address, 2)  # GCC __ATOMIC_ACQUIRE
    finally:
        del cell  # Release the exported mmap view before any unmap attempt.


def prepare_atomic(expected):
    if expected['path'] != LIBRARY:
        raise ValueError('library path outside reviewed scope')
    fd = meta.open_path(LIBRARY)
    try:
        def check_file():
            info = os.fstat(fd)
            values = dict(uid=info.st_uid, gid=info.st_gid, mode=oct(stat.S_IMODE(info.st_mode)),
                          size=info.st_size, device=info.st_dev, inode=info.st_ino,
                          mtime_ns=info.st_mtime_ns, ctime_ns=info.st_ctime_ns)
            if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_gid != 0
                    or any(expected[key] != value for key, value in values.items())
                    or not os.fstatvfs(fd).f_flag & os.ST_RDONLY):
                raise ValueError('library metadata/read-only filesystem gate failed')
        check_file()
        # This is our pinned FD, not an unknown filesystem symlink or loader search path.
        library = ctypes.CDLL('/proc/self/fd/' + str(fd), use_errno=True)
        load = getattr(library, '__atomic_load_8')
        load.argtypes = [ctypes.c_void_p, ctypes.c_int]
        load.restype = ctypes.c_uint64
        lockfree = getattr(library, '__atomic_is_lock_free')
        lockfree.argtypes = [ctypes.c_size_t, ctypes.c_void_p]
        lockfree.restype = ctypes.c_bool
        atomic = (library, load, lockfree)
        with mmap.mmap(-1, PAGE, flags=mmap.MAP_PRIVATE | mmap.MAP_ANONYMOUS,
                       prot=mmap.PROT_READ | mmap.PROT_WRITE, trackfd=False) as test:
            for value in (0, 0x1122334455667788, 0xffffffffffffffff):
                struct.pack_into('<Q', test, 1024, value)
                if acquire_head(test, atomic) != value:
                    raise ValueError('atomic ABI self-check failed')
        check_file()
        return atomic
    finally:
        os.close(fd)


def open_sampling():
    attr = ctypes.create_string_buffer(struct.pack('<IIQQQQQIIQ',
        2, 64, 1562, 1, 1156, 3, 1, 0, 0, 0), 64)  # TIME | CPU | RAW; disabled only.
    return perf.native_call(241, ctypes.byref(attr), ctypes.c_long(-1), ctypes.c_long(0),
                            ctypes.c_long(-1), ctypes.c_ulong(8))


def parse_prefix(data):
    if not 0 < len(data) < CAPACITY:
        raise ValueError('empty/overfull prefix')
    rows = []
    offset = 0
    while offset < len(data):
        if len(data) - offset < 8:
            raise ValueError('truncated record header')
        kind, misc, size = struct.unpack_from('<IHH', data, offset)
        if kind != 9:
            raise ValueError('rejected perf record type ' + str(kind))
        if len(data) - offset < 28:
            raise ValueError('truncated sample header')
        timestamp, cpu, reserved, raw_size = struct.unpack_from('<QIII', data, offset + 8)
        if (size % 8 or not 52 <= size <= 256
                or offset + size > len(data) or raw_size != size - 28
                or cpu != 0 or reserved != 0 or timestamp == 0):
            raise ValueError('loss/throttle/unexpected or malformed sample record')
        raw = data[offset + 28:offset + size]
        event_type, = struct.unpack_from('<H', raw)
        name_loc, label_loc, start_line, cur_line = struct.unpack_from('<IIii', raw, 8)
        name_offset, name_size = name_loc & 0xffff, name_loc >> 16
        label_offset, label_size = label_loc & 0xffff, label_loc >> 16
        if (event_type != 1562 or name_offset != 24 or name_size != 14
                or label_offset != name_offset + name_size or label_size < 2
                or label_offset + label_size > len(raw)
                or len(raw) - label_offset - label_size > 7):
            raise ValueError('invalid encline dynamic field layout')
        name = raw[name_offset:name_offset + name_size]
        label = raw[label_offset:label_offset + label_size]
        if name != b'VSYNC-ENCLINE\0' or not label.endswith(b'\0') or label[:-1] not in LABELS:
            raise ValueError('unapproved encline strings')
        if rows and timestamp < rows[-1]['time_ns']:
            raise ValueError('CPU0 timestamp regression')
        rows.append(dict(time_ns=timestamp, cpu=cpu, label=label[:-1].decode('ascii'),
                         start_line=start_line, cur_line=cur_line))
        if len(rows) > 256:
            raise ValueError('sample-record cap exceeded')
        offset += size
    return rows


def capture(library_metadata, *, admit=None):
    def check_admission():
        if admit is not None:
            try:
                allowed = admit()
            except BaseException:
                raise ValueError('sampling admission unavailable') from None
            if allowed is not True:
                raise ValueError('sampling admission rejected')

    fd = None
    mapping = None
    report = dict(ok=False, samples=[], unmapped=False, fd_closed=False, cleanup_errors=[])
    try:
        if admit is not None and not callable(admit):
            raise ValueError('invalid sampling admission gate')
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))  # Collector process only; no global core policy change.
        if os.sysconf('SC_PAGE_SIZE') != PAGE:
            raise ValueError('page size differs from reviewed 4096-byte layout')
        atomic = prepare_atomic(library_metadata)
        report['atomic_abi_checked'] = True
        check_admission()
        fd = open_sampling()
        if fd < 3 or not fcntl.fcntl(fd, fcntl.F_GETFD) & fcntl.FD_CLOEXEC:
            raise ValueError('unexpected sampling FD or missing CLOEXEC')
        perf.query_bpf(fd)
        mapping = mmap.mmap(fd, PAGE + CAPACITY, flags=mmap.MAP_SHARED,
                            prot=mmap.PROT_READ | mmap.PROT_WRITE, trackfd=False)
        if (acquire_head(mapping, atomic) != 0
                or struct.unpack_from('<QQQ', mapping, 1032) != (0, PAGE, CAPACITY)):
            raise ValueError('unexpected initial ring layout/state')
        check_admission()
        start = time.monotonic_ns()
        # Budget schedules disable via IRQ work; it is not a hard callback-cost bound.
        fcntl.ioctl(fd, 0x2402, 256)
        time.sleep(1)
        fcntl.ioctl(fd, 0x2401, 0)
        report['enable_to_disable_ns'] = time.monotonic_ns() - start
        if report['enable_to_disable_ns'] > 2_000_000_000:
            raise ValueError('nominal one-second window overran two seconds')
        head = acquire_head(mapping, atomic)
        report['head'] = head
        if not 0 < head < CAPACITY:
            raise ValueError('empty/full published ring')
        prefix = bytes(mapping[PAGE:PAGE + head])
        end_head = acquire_head(mapping, atomic)
        report.update(prefix_bytes=len(prefix), prefix_sha256=meta.hashlib.sha256(prefix).hexdigest(),
                      head_after_copy=end_head)
        report['samples'] = parse_prefix(prefix)
        report['counter'] = perf.decode_count(os.read(fd, 24))
        perf.query_bpf(fd)
        if (end_head != head or struct.unpack_from('<Q', mapping, 1032)[0] != 0
                or report['counter']['count'] != len(report['samples'])
                or report['counter']['count'] >= 256):
            raise ValueError('head/tail/count mismatch or sampling budget reached')
        report['ok'] = True
    except BaseException as error:
        report['error'] = dict(type=type(error).__name__, message=str(error))
    finally:
        if mapping is not None:
            try:
                mapping.close()
                if not mapping.closed:
                    raise ValueError('mapping not closed')
                report['unmapped'] = True
            except BaseException as error:
                report['ok'] = False
                report['cleanup_errors'].append(dict(resource='mapping', type=type(error).__name__))
        if fd is not None:
            try:
                os.close(fd)
                try:
                    fcntl.fcntl(fd, fcntl.F_GETFD)
                except OSError as error:
                    if error.errno != errno.EBADF:
                        raise
                else:
                    raise ValueError('sampling FD still accessible')
                report['fd_closed'] = True
            except BaseException as error:
                report['ok'] = False
                report['cleanup_errors'].append(dict(resource='fd', type=type(error).__name__))
    return report


def main(expected):
    return perf.main(expected, sample_window=lambda: capture(expected['library']))


if __name__ == '__main__':
    raise SystemExit('Requires separately reviewed pinned raw-sample runner; no direct invocation.')
