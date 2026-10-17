"""Fixed reference metadata discovery. Each mode requires its own reviewed preflight.

Stream over SSH stdin; no installation, trace activation, device writes or payload
reads. --collect inventories names; trace modes read fixed reviewed metadata only.
"""
import errno
import gzip
import hashlib
import io
import json
import os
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


def main(*, mode='identity'):
    global EMITTED
    if mode not in ('identity', 'trace-descriptors', 'trace-readiness'):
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
        if mode == 'trace-descriptors':
            for name in ('available_events', 'available_tracers', 'current_tracer',
                         'tracing_on', 'trace_clock', 'set_event'):
                optional('/sys/kernel/tracing/' + name,
                         cap=262144 if name in ('available_events', 'set_event') else 16384)
        elif mode == 'trace-readiness':
            for name in ('current_tracer', 'tracing_on', 'trace_clock', 'set_event',
                         'trace_options', 'buffer_size_kb', 'buffer_total_size_kb',
                         'events/video/encline/format', 'events/video/encline/enable'):
                optional('/sys/kernel/tracing/' + name, cap=262144 if name == 'set_event' else 16384)
            optional('/sys/kernel/tracing/instances', names=True)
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
             '--trace-readiness': 'trace-readiness'}
    if len(sys.argv) != 2 or sys.argv[1] not in modes:
        raise SystemExit('Requires exact reviewed device preflight for --collect, --trace-descriptors or --trace-readiness.')
    raise SystemExit(main(mode=modes[sys.argv[1]]))
