# SPDX-License-Identifier: GPL-2.0-only OR MIT
"""Fixed reference metadata discovery. Each mode requires its own reviewed preflight.

Stream over SSH stdin; no installation, trace activation, device control writes or
firmware/media payload reads. --collect inventories names; trace modes read fixed reviewed metadata only.
"""
import errno
import gzip
import hashlib
import io
import json
import os
import re
import shlex
import signal
import stat
import sys
import time
import uuid

CE = '75626f5a6e955cdee0aa1a4c97b0d8660e1ea1af'
BOOT = '/proc/sys/kernel/random/boot_id'
MODULES = ('dovi_gen_5_15_2026', 'amvdec_h265', 'amdolby_vision', 'configs')
ATTRS = ('initstate', 'srcversion', 'version', 'taint', 'coresize')
INTERFACES = ('/sys/class/amdolby_vision', '/sys/class/amhdmitx',
              '/sys/class/video', '/sys/class/rdma',
              '/sys/kernel/tracing', '/sys/kernel/debug/tracing')
MAX_ENTRIES = 1024
CONFIG_CAP = 2 * 1024 * 1024
OUTPUT_CAP = 1024 * 1024
EMITTED = 0


class UnsafePath(ValueError):
    pass


def open_path(path, directory=False):
    """Pin each directory with openat; never resolve a symlink, including parents."""
    parts = path.split('/')[1:]
    if not path.startswith('/') or not parts or any(p in ('', '.', '..') for p in parts):
        raise UnsafePath('not a canonical absolute path: ' + path)
    fd = os.open('/', os.O_RDONLY | os.O_DIRECTORY)
    try:
        for index, part in enumerate(parts):
            flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
            if directory or index < len(parts) - 1:
                flags |= os.O_DIRECTORY
            try:
                child = os.open(part, flags, dir_fd=fd)
            except OSError as error:
                if error.errno in (errno.ELOOP, errno.ENOTDIR):
                    raise UnsafePath('symlink/non-directory refused: ' + path) from error
                raise
            os.close(fd)
            fd = child
        return fd
    except BaseException:
        os.close(fd)
        raise


def read_bytes(path, cap):
    with os.fdopen(open_path(path), 'rb') as stream:
        before = os.fstat(stream.fileno())
        if not stat.S_ISREG(before.st_mode):
            raise UnsafePath('nonregular file refused: ' + path)
        if before.st_size > cap:
            raise ValueError('input cap exceeded: ' + path)
        data = stream.read(cap + 1)
        if len(data) > cap:
            raise ValueError('input cap exceeded: ' + path)
        after = os.fstat(stream.fileno())
        if any(getattr(before, k) != getattr(after, k)
               for k in ('st_dev', 'st_ino', 'st_size', 'st_mtime_ns')):
            raise ValueError('metadata changed during read: ' + path)
        return data


def inventory(path):
    fd = open_path(path, directory=True)
    try:
        with os.scandir(fd) as entries:
            names = []
            for entry in entries:
                if len(names) >= MAX_ENTRIES:
                    raise ValueError('directory entry cap exceeded: ' + path)
                names.append(entry.name)
            return sorted(names)
    finally:
        os.close(fd)


def emit(kind, **values):
    global EMITTED
    line = json.dumps(dict(kind=kind, utc=time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), **values))
    EMITTED += len(line.encode()) + 1
    if EMITTED > OUTPUT_CAP:
        raise ValueError('output cap exceeded')
    print(line, flush=True)


def text(path, cap=16384):
    return read_bytes(path, cap).decode('utf-8').strip('\0\n')


def modules(value):
    selected = []
    for line in value.splitlines():
        fields = line.split()
        if fields and fields[0] in MODULES:
            if len(fields) < 6:
                raise ValueError('malformed selected module row')
            selected.append(dict(name=fields[0], size=int(fields[1]),
                                 refcount=int(fields[2]), state=fields[4]))
    return sorted(selected, key=lambda row: row['name'])


def config_summary(raw):
    with gzip.GzipFile(fileobj=io.BytesIO(raw)) as stream:
        data = stream.read(CONFIG_CAP + 1)
    if len(data) > CONFIG_CAP:
        raise ValueError('decoded config cap exceeded')
    prefixes = ('CONFIG_CFI', 'CONFIG_LTO', 'CONFIG_MODVERSIONS', 'CONFIG_IKCONFIG',
                'CONFIG_FTRACE', 'CONFIG_TRACING', 'CONFIG_TRACEPOINTS',
                'CONFIG_FUNCTION_TRACER', 'CONFIG_DYNAMIC_FTRACE',
                'CONFIG_AMLOGIC_MEDIA_ENHANCEMENT_DOLBYVISION')
    selected = [line for line in data.decode('utf-8').splitlines()
                if line.removeprefix('# ').startswith(prefixes)]
    return dict(compressed_bytes=len(raw), compressed_sha256=hashlib.sha256(raw).hexdigest(),
                decoded_bytes=len(data), decoded_sha256=hashlib.sha256(data).hexdigest(),
                selected=selected)


def optional(path, *, names=False, config=False, cap=16384):
    try:
        if names:
            result = dict(names=inventory(path))
        else:
            raw = read_bytes(path, CONFIG_CAP if config else cap)
            result = config_summary(raw) if config else dict(
                value=raw.decode('utf-8').strip(), bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())
    except FileNotFoundError:
        emit('endpoint', path=path, status='absent')
    except UnsafePath as error:
        emit('endpoint', path=path, status='unsafe', reason=str(error))
    except PermissionError:
        emit('endpoint', path=path, status='unavailable', reason='permission denied')
    else:
        emit('endpoint', path=path, status='observed', operation='names' if names else 'read', **result)


def identity():
    uname = os.uname()
    allowed = {'VERSION', 'VERSION_ID', 'BUILD_ID', 'DISTRO_PROJECT', 'DISTRO_DEVICE', 'DISTRO_ARCH'}
    release = {}
    for line in text('/etc/os-release').splitlines():
        key, sep, value = line.partition('=')
        if sep and key in allowed:
            parsed = shlex.split(value)
            if len(parsed) != 1 or key in release:
                raise ValueError('malformed/duplicate release field: ' + key)
            release[key] = parsed[0]
    dt = {key: text('/sys/firmware/devicetree/base/' + key)
          for key in ('model', 'compatible', 'amlogic-dt-id')}
    result = dict(uid=os.getuid(), kernel=dict(release=uname.release, version=uname.version,
                  machine=uname.machine), os_release=release, dt=dt)
    expected = dict(VERSION='22.0-Piers_rc1', VERSION_ID='22.0', BUILD_ID=CE,
                    DISTRO_PROJECT='Amlogic-ce', DISTRO_DEVICE='Amlogic-no', DISTRO_ARCH='Amlogic-no.aarch64')
    emit('identity', **result)
    if (result['uid'] != 0 or uname.release != '5.15.196' or uname.machine != 'aarch64'
            or release != expected or dt != dict(model='UGOOS AM6B', compatible='amlogic, g12b',
                                                **{'amlogic-dt-id': 'g12b_AM6b_b4g'})):
        raise ValueError('reference identity mismatch')
    return result


def boot_id():
    return str(uuid.UUID(text(BOOT)))


def perf_support():
    """Resolve existing standard-library FFI; never invoke the resolved syscall."""
    try:
        import ctypes
        import fcntl
        getattr(ctypes.CDLL(None, use_errno=True), 'syscall')
        getattr(fcntl, 'ioctl')
        result = dict(status='available', pointer_bytes=ctypes.sizeof(ctypes.c_void_p),
                      long_bytes=ctypes.sizeof(ctypes.c_long), byteorder=sys.byteorder)
    except (ImportError, OSError, AttributeError) as error:
        result = dict(status='unavailable', reason=type(error).__name__)
    emit('perf_support', **result)


def atomic_library():
    """Metadata only: inspect one SONAME and at most one same-directory target."""
    path = '/usr/lib/libatomic.so.1'
    try:
        parent = open_path('/usr/lib', directory=True)
        try:
            name = 'libatomic.so.1'
            info = os.stat(name, dir_fd=parent, follow_symlinks=False)
            link = None
            if stat.S_ISLNK(info.st_mode):
                link = os.readlink(name, dir_fd=parent)
                parts = link.removeprefix('libatomic.so.1.').split('.')
                if (len(link) > 128 or not link.startswith('libatomic.so.1.')
                        or not 1 <= len(parts) <= 3
                        or not all(p.isascii() and p.isdecimal() for p in parts)):
                    raise UnsafePath('library link is not a bounded same-directory version name')
                after = os.stat(name, dir_fd=parent, follow_symlinks=False)
                if (info.st_ino, info.st_mtime_ns, info.st_ctime_ns) != (after.st_ino, after.st_mtime_ns, after.st_ctime_ns):
                    raise ValueError('library link metadata drift')
                name = link
                info = os.stat(name, dir_fd=parent, follow_symlinks=False)
            if not stat.S_ISREG(info.st_mode):
                raise UnsafePath('library target is not a regular file')
            result = dict(status='observed', path='/usr/lib/' + name, link=link,
                          uid=info.st_uid, gid=info.st_gid, mode=oct(stat.S_IMODE(info.st_mode)),
                          size=info.st_size, device=info.st_dev, inode=info.st_ino,
                          mtime_ns=info.st_mtime_ns, ctime_ns=info.st_ctime_ns)
        finally:
            os.close(parent)
    except FileNotFoundError:
        result = dict(status='absent', path=path)
    except UnsafePath as error:
        result = dict(status='unsafe', path=path, reason=str(error))
    except PermissionError:
        result = dict(status='unavailable', path=path, reason='permission denied')
    emit('atomic_library', **result)


def probe_binding_summary(raw, *, target='vsync_rdma_process'):
    """Only the selected fixed function's metadata; not all-symbol uniqueness."""
    if type(target) is not str or target not in ('vsync_rdma_process', 'vsync_rdma_config', 'amdolby_vision_process', 'amdv_update_setting', 'amdv_control_path', 'update_stb_core_setting_flag'):
        raise ValueError('unsupported fixed binding target')
    if (len(raw) > 2097152 or (raw and not raw.endswith(b'\n'))
            or raw.count(b'\n') > 100000 or b'\0' in raw or b'\r' in raw):
        raise ValueError('malformed or oversized function listing')
    try:
        lines = raw.decode('ascii').split('\n')
    except UnicodeDecodeError:
        raise ValueError('malformed function listing') from None
    matches = variants = 0
    module = None
    prefixes = tuple(target + c for c in (' ', '\t', '+', '['))
    for line in lines:
        if line.startswith(target + '.'):
            variants += 1
        elif line == target or line.startswith(prefixes):
            match = re.fullmatch(target + r'(?: \[([A-Za-z0-9_-]{1,64})\])?', line)
            if not match:
                raise ValueError('malformed target listing')
            matches += 1
            module = match[1]
    return dict(symbol=target, exact_matches=matches, module=module if matches == 1 else None,
                variants=variants, listing_bytes=len(raw), scope='ftrace_available_only')


def probe_binding(*, target='vsync_rdma_process'):
    if type(target) is not str or target not in ('vsync_rdma_process', 'vsync_rdma_config', 'amdolby_vision_process', 'amdv_update_setting', 'amdv_control_path', 'update_stb_core_setting_flag'):
        raise ValueError('unsupported fixed binding target')
    import resource
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    for path in ('/sys/devices/kprobe/type', '/sys/devices/kprobe/format/retprobe'):
        optional(path, cap=4096)
    path = '/sys/kernel/tracing/available_filter_functions'
    try:
        raw = read_bytes(path, 2097152)
        result = probe_binding_summary(raw, target=target)
        if read_bytes(path, 2097152) != raw:
            raise ValueError('function listing changed')
    except FileNotFoundError:
        emit('probe_binding', status='absent')
    except PermissionError:
        emit('probe_binding', status='unavailable')
    except UnsafePath:
        emit('probe_binding', status='unsafe')
    else:
        emit('probe_binding', status='observed', same_listing_bytes=True, **result)


def main(*, mode='identity'):
    global EMITTED
    if mode not in ('identity', 'trace-descriptors', 'trace-readiness', 'perf-support', 'atomic-support', 'active-path', 'timing-mask', 'probe-binding', 'kodi-discovery', 'display-status', 'media-location', 'media-stat', 'player-state', 'kodi-dialog', 'kodi-signal', 'kodi-launch', 'kodi-config'):
        raise ValueError('unknown collection mode')
    EMITTED = 0
    signal.alarm(60)
    started = time.monotonic()
    boot = None
    initial = None
    rows = None
    failed = False
    try:
        boot = boot_id()
        emit('start', boot_id=boot, python=sys.version)
        initial = identity()
        rows = modules(text('/proc/modules', 1048576))
        emit('modules_start', selected=rows)
        if mode == 'kodi-discovery':
            from tools.device_kodi import discover
            discover()
        elif mode == 'kodi-config':
            from tools.device_kodi_config import discover
            discover()
        elif mode == 'kodi-launch':
            from tools.device_kodi import process_signals
            emit('kodi_launch', **process_signals(launch_paths=True))
        elif mode == 'kodi-signal':
            from tools.device_kodi import process_signals
            emit('kodi_signal', **process_signals())
        elif mode == 'kodi-dialog':
            from tools.device_kodi import discover_dialog
            discover_dialog()
        elif mode == 'player-state':
            from tools.device_kodi import discover
            discover(player_state=True)
        elif mode == 'media-stat':
            from tools.device_media import discover_stat
            discover_stat()
        elif mode == 'media-location':
            from tools.device_media import discover
            discover()
        elif mode == 'display-status':
            from tools.device_kodi import discover
            optional('/sys/devices/virtual/amhdmitx/amhdmitx0/hpd_state', cap=4096)
            discover(display_status=True)
        elif mode == 'probe-binding':
            probe_binding()
        elif mode == 'timing-mask':
            optional('/sys/class/video/performance_debug', cap=4096)
        elif mode == 'active-path':
            for path in ('/sys/class/amdolby_vision/dv_video_on',
                         '/sys/class/video/video_layer1_state', '/sys/class/video/disable_video',
                         '/sys/class/video/video_global_output', '/sys/class/rdma/enable'):
                optional(path, cap=4096)
        elif mode == 'trace-descriptors':
            for name in ('available_events', 'available_tracers', 'current_tracer',
                         'tracing_on', 'trace_clock', 'set_event'):
                optional('/sys/kernel/tracing/' + name,
                         cap=262144 if name in ('available_events', 'set_event') else 16384)
        elif mode in ('trace-readiness', 'perf-support', 'atomic-support'):
            for name in ('current_tracer', 'tracing_on', 'trace_clock', 'set_event',
                         'trace_options', 'buffer_size_kb', 'buffer_total_size_kb',
                         'events/video/encline/format', 'events/video/encline/enable'):
                optional('/sys/kernel/tracing/' + name, cap=262144 if name == 'set_event' else 16384)
            optional('/sys/kernel/tracing/instances', names=True)
            if mode in ('perf-support', 'atomic-support'):
                for path in ('/sys/devices/system/cpu/online', '/sys/devices/system/cpu/possible',
                             '/sys/devices/tracepoint/type', '/proc/sys/kernel/perf_event_paranoid'):
                    optional(path)
                perf_support()
                if mode == 'atomic-support':
                    atomic_library()
        else:
            optional('/proc/config.gz', config=True)
            for module in MODULES:
                for attr in ATTRS:
                    optional('/sys/module/' + module + '/' + attr)
                optional('/sys/module/' + module + '/parameters', names=True)
            for path in INTERFACES:
                optional(path, names=True)
    except Exception as error:
        failed = True
        emit('error', error=type(error).__name__, message=str(error))
    finally:
        end_rows = end_identity = end_boot = None
        try:
            end_rows = modules(text('/proc/modules', 1048576))
            end_identity = identity() if initial is not None else None
        except Exception as error:
            failed = True
            emit('end_error', error=type(error).__name__, message=str(error))
        try:
            end_boot = boot_id()
        except Exception as error:
            failed = True
            emit('end_error', error=type(error).__name__, message=str(error))
        # Refcounts are dynamic counters, not module identity or reader retirement.
        stable = lambda values: [{k: v for k, v in row.items() if k != 'refcount'} for row in values]
        same_modules = rows is not None and end_rows is not None and stable(rows) == stable(end_rows)
        same_identity = initial is not None and initial == end_identity
        same_boot = boot is not None and boot == end_boot
        failed = failed or not (same_modules and same_identity and same_boot)
        emit('end', boot_id=end_boot, same_boot=same_boot, modules=end_rows,
             selected_module_metadata_unchanged=same_modules, same_identity=same_identity,
             status='failed' if failed else 'bounded_collection_pass',
             elapsed_seconds=time.monotonic() - started)
        signal.alarm(0)
    return int(failed)


if __name__ == '__main__':
    modes = {'--collect': 'identity', '--trace-descriptors': 'trace-descriptors',
             '--trace-readiness': 'trace-readiness', '--perf-support': 'perf-support',
             '--atomic-support': 'atomic-support', '--active-path': 'active-path',
             '--timing-mask': 'timing-mask', '--probe-binding': 'probe-binding',
             '--kodi-discovery': 'kodi-discovery', '--display-status': 'display-status',
             '--media-location': 'media-location', '--media-stat': 'media-stat', '--player-state': 'player-state', '--kodi-dialog': 'kodi-dialog', '--kodi-signal': 'kodi-signal', '--kodi-launch': 'kodi-launch', '--kodi-config': 'kodi-config'}
    if len(sys.argv) != 2 or sys.argv[1] not in modes:
        raise SystemExit('Requires exact reviewed device preflight for requested metadata mode.')
    raise SystemExit(main(mode=modes[sys.argv[1]]))
