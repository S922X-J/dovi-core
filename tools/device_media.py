# SPDX-License-Identifier: GPL-2.0-only OR MIT
"""Locate one pinned media path without traversing known network mounts or symlinks."""
import ctypes
import json
import os
import posixpath
import platform
import re
import stat
import subprocess
import sys

from tools import device_identity as meta

SELECTED_PATH = None  # Supplied only by the separately reviewed private frozen bundle.
EXPECTED_TARGET = EXPECTED_MOUNT = EXPECTED_BOOT = WORKER_SOURCE = None
LOCAL_TYPES = {'rootfs', 'tmpfs', 'ramfs', 'squashfs', 'ext4', 'f2fs', 'btrfs', 'xfs'}


def canonical(path):
    return (isinstance(path, str) and path.startswith('/') and not path.startswith('//')
            and '\0' not in path and posixpath.normpath(path) == path
            and len(path.encode()) <= 4096)


def expand_selected(selected, home):
    if not isinstance(selected, str) or not selected.startswith('~/') or not canonical(home):
        raise ValueError('invalid selected path/home')
    parts = selected[2:].split('/')
    if not parts or any(part in ('', '.', '..') for part in parts):
        raise ValueError('invalid selected path components')
    result = home.rstrip('/') + '/' + '/'.join(parts)
    if not canonical(result) or len(result.split('/')) > 17:
        raise ValueError('selected path outside bounds')
    return result


def unescape(value):
    decoded = []
    index = 0
    escapes = {'040': ' ', '011': '\t', '012': '\n', '134': '\\'}
    while index < len(value):
        if value[index] == '\\':
            code = value[index + 1:index + 4]
            if code not in escapes:
                raise ValueError('invalid mountinfo escape')
            decoded.append(escapes[code]); index += 4
        else:
            decoded.append(value[index]); index += 1
    return ''.join(decoded)


def parse_mountinfo(raw):
    if len(raw) > 1048576:
        raise ValueError('mountinfo byte cap exceeded')
    lines = raw.decode('utf-8').split('\n')
    if lines[-1] != '':
        raise ValueError('incomplete mountinfo record')
    lines.pop()
    if not lines or len(lines) > 4096:
        raise ValueError('mountinfo line count outside bounds')
    mounts = []
    for line in lines:
        left, separator, right = line.partition(' - ')
        a, b = left.split(' '), right.split(' ')
        if (not separator or len(a) < 6 or len(b) != 3 or len(line) > 16384
                or not a[0].isascii() or not a[0].isdigit()
                or not re.fullmatch(r'[0-9]+:[0-9]+', a[2])):
            raise ValueError('malformed mountinfo record')
        point = unescape(a[4])
        if not canonical(point) or not re.fullmatch(r'[A-Za-z0-9_.-]{1,64}', b[0]):
            raise ValueError('invalid mountpoint/filesystem')
        options = []
        for option in (a[5] + ',' + b[2]).split(','):
            if option in ('ro', 'rw', 'hard', 'soft', 'softerr', 'intr', 'nointr') or re.fullmatch(r'(?:timeo|retrans|vers|nfsvers)=[0-9.]{1,16}', option):
                options.append(option)
        mounts.append(dict(mountpoint=point, device=a[2], filesystem=b[0], options=sorted(set(options))))
    return mounts


def mount_for(path, mounts):
    matches = [m for m in mounts if m['mountpoint'] == '/' or path == m['mountpoint']
               or path.startswith(m['mountpoint'] + '/')]
    if not matches:
        raise ValueError('selected path has no mount record')
    length = max(len(m['mountpoint']) for m in matches)
    matches = [m for m in matches if len(m['mountpoint']) == length]
    if len(matches) != 1:
        raise ValueError('ambiguous covering mount')
    return matches[0]


def check_device(info, mount):
    if f'{os.major(info.st_dev)}:{os.minor(info.st_dev)}' != mount['device']:
        raise ValueError('mount device changed or mapping differs')


def inspect_local(target, mounts):
    root_mount = mount_for('/', mounts)
    if root_mount['filesystem'] not in LOCAL_TYPES:
        return dict(status='mount-boundary', boundary='/', mount=root_mount)
    fd = os.open('/', os.O_RDONLY | os.O_DIRECTORY)
    current = ''
    try:
        check_device(os.fstat(fd), root_mount)
        parts = target.split('/')[1:]
        for index, part in enumerate(parts):
            current += '/' + part
            mount = mount_for(current, mounts)
            if mount['filesystem'] not in LOCAL_TYPES:
                return dict(status='mount-boundary', boundary=current, mount=mount)
            try:
                info = os.stat(part, dir_fd=fd, follow_symlinks=False)
            except FileNotFoundError:
                return dict(status='absent', boundary=current, mount=mount)
            if stat.S_ISLNK(info.st_mode):
                link = os.readlink(part, dir_fd=fd)
                destination = posixpath.normpath(posixpath.join(posixpath.dirname(current), link))
                allowed = ('/storage/', '/var/media/', '/media/', '/mnt/', '/run/media/')
                if (not canonical(destination) or not destination.startswith(allowed)
                        or ':' in destination or '@' in destination):
                    return dict(status='symlink', boundary=current, candidate_target=None)
                candidate = posixpath.join(destination, *parts[index + 1:])
                if not canonical(candidate):
                    raise ValueError('symlink candidate outside path bounds')
                return dict(status='symlink', boundary=current, candidate_target=candidate,
                            candidate_mount=mount_for(candidate, mounts))
            check_device(info, mount)
            if index == len(parts) - 1:
                return dict(status='regular' if stat.S_ISREG(info.st_mode) else 'nonregular',
                            size=info.st_size, device=info.st_dev, inode=info.st_ino,
                            mtime_ns=info.st_mtime_ns, mount=mount)
            if not stat.S_ISDIR(info.st_mode):
                return dict(status='non-directory', boundary=current)
            child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd)
            os.close(fd); fd = child
            check_device(os.fstat(fd), mount)
    finally:
        os.close(fd)


def discover():
    target = expand_selected(SELECTED_PATH, os.environ.get('HOME', ''))
    mountinfo = f'/proc/{os.getpid()}/mountinfo'
    raw = meta.read_bytes(mountinfo, 1048576)
    mounts = parse_mountinfo(raw)
    result = inspect_local(target, mounts)
    if raw != meta.read_bytes(mountinfo, 1048576):
        raise ValueError('mount metadata changed during inspection')
    meta.emit('media_location', target=target, home=os.environ['HOME'],
              selected_mount=mount_for(target, mounts), mount_metadata_match=True, **result)


def open_mount_root(point, mounts):
    if not hasattr(os, 'O_PATH'):
        raise ValueError('O_PATH unavailable')
    root_mount = mount_for('/', mounts)
    if root_mount['filesystem'] not in LOCAL_TYPES:
        raise ValueError('unexpected filesystem root')
    fd = os.open('/', os.O_PATH | os.O_CLOEXEC)
    current = ''
    try:
        check_device(os.fstat(fd), root_mount)
        for part in (() if point == '/' else point.split('/')[1:]):
            current += '/' + part
            mount = mount_for(current, mounts)
            if mount['filesystem'] not in LOCAL_TYPES and mount != EXPECTED_MOUNT:
                raise ValueError('unexpected mount before selected root')
            # No O_DIRECTORY: a positive untriggered automount must remain untriggered.
            child = os.open(part, os.O_PATH | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=fd)
            previous, fd = fd, child
            os.close(previous)
            info = os.fstat(fd)
            if not stat.S_ISDIR(info.st_mode):
                raise ValueError('selected mount parent is symlink/non-directory')
            check_device(info, mount)
        return fd
    except BaseException:
        os.close(fd)
        raise


def open_beneath(root, relative):
    if (platform.machine() != 'aarch64' or ctypes.sizeof(ctypes.c_long) != 8
            or ctypes.sizeof(ctypes.c_void_p) != 8 or sys.byteorder != 'little'
            or not hasattr(os, 'O_PATH')):
        raise ValueError('unsupported openat2 ABI')
    if not relative or '\0' in relative or any(p in ('', '.', '..') for p in relative.split('/')):
        raise ValueError('invalid relative target')
    how = (ctypes.c_uint64 * 3)(os.O_PATH | os.O_CLOEXEC, 0, 0x0f)
    libc = ctypes.CDLL(None, use_errno=True)
    call = libc.syscall
    call.restype = ctypes.c_long
    call.argtypes = [ctypes.c_long, ctypes.c_int, ctypes.c_char_p, ctypes.c_void_p, ctypes.c_size_t]
    fd = call(437, root, relative.encode(), ctypes.byref(how), ctypes.sizeof(how))
    if fd < 0:
        raise OSError(ctypes.get_errno(), 'openat2 refused selected metadata path')
    return fd


def stat_selected():
    target = expand_selected(SELECTED_PATH, os.environ.get('HOME', ''))
    if target != EXPECTED_TARGET or not isinstance(EXPECTED_MOUNT, dict):
        raise ValueError('selected target binding changed')
    if (EXPECTED_MOUNT['mountpoint'] != '/storage/knuth'
            or EXPECTED_MOUNT['filesystem'] != 'nfs4'
            or 'soft' not in EXPECTED_MOUNT['options']):
        raise ValueError('network mount outside admitted subset')
    mountinfo = f'/proc/{os.getpid()}/mountinfo'
    raw = meta.read_bytes(mountinfo, 1048576)
    mounts = parse_mountinfo(raw)
    if mount_for(target, mounts) != EXPECTED_MOUNT:
        raise ValueError('selected mount binding changed')
    point = EXPECTED_MOUNT['mountpoint']
    if not target.startswith(point + '/'):
        raise ValueError('target outside selected mount')
    root = open_mount_root(point, mounts)
    try:
        fd = open_beneath(root, target[len(point) + 1:])
        try:
            info = os.fstat(fd)
            check_device(info, EXPECTED_MOUNT)
            result = dict(status='regular' if stat.S_ISREG(info.st_mode) else 'nonregular',
                          size=info.st_size, device=info.st_dev, inode=info.st_ino,
                          mtime_ns=info.st_mtime_ns, mount=EXPECTED_MOUNT)
        finally:
            os.close(fd)
    finally:
        os.close(root)
    if raw != meta.read_bytes(mountinfo, 1048576):
        raise ValueError('mount metadata changed during stat')
    return dict(target=target, mount_metadata_match=True, **result)


def run_worker():
    if not isinstance(WORKER_SOURCE, str) or len(WORKER_SOURCE.encode()) > 1048576:
        raise ValueError('missing/oversize frozen worker')
    proc = subprocess.Popen([sys.executable, '-I', '-S', '-B', '-'], stdin=subprocess.PIPE,
                            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    try:
        output, _ = proc.communicate(input=WORKER_SOURCE.encode(), timeout=15)
    except subprocess.TimeoutExpired:
        proc.kill()
        try:
            proc.communicate(timeout=2)
        except subprocess.TimeoutExpired:
            return dict(status='timed-out', worker_reaped=False, worker_pid=proc.pid)
        return dict(status='timed-out', worker_reaped=True, worker_pid=proc.pid)
    except BaseException:
        proc.kill()
        try:
            proc.communicate(timeout=2)
        except subprocess.TimeoutExpired:
            meta.emit('media_worker_cleanup', worker_reaped=False, worker_pid=proc.pid)
        raise
    if proc.returncode != 0:
        return dict(status='worker-failed', worker_reaped=True, exit_code=proc.returncode)
    if len(output) > 32768:
        raise ValueError('worker output cap exceeded')
    result = json.loads(output)
    if not isinstance(result, dict) or result.get('status') not in ('regular', 'nonregular', 'absent', 'symlink', 'mount-boundary', 'non-directory', 'error'):
        raise ValueError('unexpected worker result')
    return dict(status='observed', worker_reaped=True, result=result)


def discover_stat():
    if meta.read_bytes('/proc/sys/kernel/random/boot_id', 256).decode().strip() != EXPECTED_BOOT:
        raise ValueError('selected mount baseline boot changed')
    result = run_worker()
    meta.emit('media_stat', **result)
    if result['status'] != 'observed' or result['result']['status'] != 'regular':
        raise ValueError('selected regular file not established')


if __name__ == '__main__':
    raise SystemExit('Requires separately reviewed private frozen bundle; no direct invocation.')
