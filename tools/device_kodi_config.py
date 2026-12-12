# SPDX-License-Identifier: GPL-2.0-only OR MIT
"""Fixed candidate configuration/temp metadata, not effective Kodi path attestation."""
from contextlib import ExitStack
import os
import resource
import stat
import xml.etree.ElementTree as ET

from tools import device_identity as meta
from tools import device_media as media

# shortcut: default candidate paths only; extend after separate effective-path review.
FILES = (
    ('system_advancedsettings', '/usr/share/kodi/system/advancedsettings.xml', 'advancedsettings', 65536),
    ('profiles', '/storage/.kodi/userdata/profiles.xml', 'profiles', 16384),
    ('profile_advancedsettings', '/storage/.kodi/userdata/advancedsettings.xml', 'advancedsettings', 65536),
)
TEMP = '/storage/.kodi/temp'
MAX_NAMES = 128


def summarize(raw, kind):
    try:
        if len(raw) > 65536 or b'\0' in raw:
            raise ValueError()
        text = raw.decode('utf-8-sig')
        if '<!DOCTYPE' in text.upper() or '<!ENTITY' in text.upper():
            raise ValueError()
        root = ET.fromstring(text)
        if kind not in ('profiles', 'advancedsettings') or root.tag != kind:
            raise ValueError()
        stack, count = [(root, 1)], 0
        while stack:
            node, depth = stack.pop(); count += 1
            if (count > 512 or depth > 32 or '{' in node.tag
                    or any('{' in key for key in node.attrib)):
                raise ValueError()
            stack.extend((child, depth + 1) for child in node)
        if kind == 'profiles':
            profiles = root.findall('profile')
            return dict(profile_entries=len(profiles), master_directory_literal_entries=sum(
                p.findtext('directory') == 'special://masterprofile/' for p in profiles))
        sections = root.findall('pathsubstitution')
        return dict(pathsubstitution_sections=len(sections),
                    substitution_entries=sum(len(s.findall('substitute')) for s in sections))
    except (ValueError, ET.ParseError):
        raise ValueError('invalid configuration XML') from None


def signature(info):
    return tuple(getattr(info, key) for key in
                 ('st_dev', 'st_ino', 'st_mode', 'st_size', 'st_mtime_ns', 'st_ctime_ns'))


def local_open(path, mounts, *, directory=False):
    mount = media.mount_for(path, mounts)
    if mount['filesystem'] not in media.LOCAL_TYPES:
        raise ValueError('configuration path is not on an admitted local filesystem')
    pid = str(os.getpid())
    proc_path = f'/proc/{pid}/fd'
    proc_mount = media.mount_for(proc_path, mounts)
    if proc_mount['filesystem'] != 'proc' or proc_mount['mountpoint'] != '/proc':
        raise ValueError('own procfd mount refused')
    if not hasattr(os, 'O_NOATIME'):
        raise ValueError('noatime reads unavailable')
    fd = None
    try:
        with ExitStack() as stack:
            try:
                root = media.open_mount_root(mount['mountpoint'], mounts)
                stack.callback(os.close, root)
                relative = path[len(mount['mountpoint']):].lstrip('/')
                pin = media.open_beneath(root, relative) if relative else root
            except FileNotFoundError:
                return None
            if pin != root:
                stack.callback(os.close, pin)
            before = os.fstat(pin)
            if not (stat.S_ISDIR(before.st_mode) if directory else stat.S_ISREG(before.st_mode)):
                raise ValueError('configuration path type refused before content open')
            media.check_device(before, mount)
            if media.mount_for('/proc/self', mounts) != proc_mount:
                raise ValueError('own proc self mount refused')
            proc_root = meta.open_path('/proc', directory=True)
            stack.callback(os.close, proc_root)
            media.check_device(os.fstat(proc_root), proc_mount)
            if os.readlink('self', dir_fd=proc_root) != pid:
                raise ValueError('own proc PID namespace differs')
            proc = media.open_beneath(proc_root, pid + '/fd')
            stack.callback(os.close, proc)
            proc_info = os.fstat(proc)
            if not stat.S_ISDIR(proc_info.st_mode):
                raise ValueError('own procfd directory refused')
            media.check_device(proc_info, proc_mount)
            flags = os.O_RDONLY | os.O_CLOEXEC | os.O_NONBLOCK | os.O_NOATIME
            if directory:
                flags |= os.O_DIRECTORY
            # Only this held, type-checked inode is reopened, never its replaceable pathname.
            fd = os.open(str(pin), flags, dir_fd=proc)
            if signature(before) != signature(os.fstat(fd)):
                raise ValueError('owned descriptor identity changed')
        return fd
    except BaseException:
        if fd is not None:
            os.close(fd)
        raise


def read_file(path, kind, cap, mounts):
    fd = local_open(path, mounts)
    if fd is None:
        return {'status': 'absent'}, None
    try:
        before = os.fstat(fd)
        if not stat.S_ISREG(before.st_mode) or before.st_size > cap:
            raise ValueError('configuration file type/size refused')
        raw = bytearray()
        while True:
            chunk = os.read(fd, cap + 1 - len(raw))
            if not chunk:
                break
            raw.extend(chunk)
            if len(raw) > cap:
                raise ValueError('configuration byte cap exceeded')
        if signature(before) != signature(os.fstat(fd)):
            raise ValueError('configuration metadata changed')
        return dict(status='observed', size=before.st_size, device=before.st_dev,
                    inode=before.st_ino, mtime_ns=before.st_mtime_ns,
                    summary=summarize(bytes(raw), kind)), bytes(raw)
    finally:
        os.close(fd)


def read_temp(mounts):
    fd = local_open(TEMP, mounts, directory=True)
    if fd is None:
        raise ValueError('temporary directory absent')
    try:
        before = os.fstat(fd)
        if not stat.S_ISDIR(before.st_mode):
            raise ValueError('temporary path is not a directory')
        names = []
        with os.scandir(fd) as entries:
            for entry in entries:
                if len(names) >= MAX_NAMES:
                    raise ValueError('temporary directory entry cap exceeded')
                names.append(os.fsencode(entry.name))
        if signature(before) != signature(os.fstat(fd)):
            raise ValueError('temporary directory metadata changed')
        return dict(entries=len(names), candidate_name_matches=sum(
            b'subtitle' in name or b'vobsub_queue' in name for name in names)), tuple(sorted(names))
    finally:
        os.close(fd)


def discover():
    phase = 'core_limit'
    try:
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
        phase = 'own_proc'
        pid = str(os.getpid())
        proc = meta.open_path('/proc', directory=True)
        try:
            if os.readlink('self', dir_fd=proc) != pid:
                raise ValueError('own proc PID namespace differs')
        finally:
            os.close(proc)
        phase = 'mountinfo_first'
        mountinfo = f'/proc/{pid}/mountinfo'
        raw_mounts = meta.read_bytes(mountinfo, 1048576)
        mounts = media.parse_mountinfo(raw_mounts)
        first = []
        for label, filename, kind, cap in FILES:
            phase = label + '_first'
            first.append(read_file(filename, kind, cap, mounts))
        phase = 'temp_first'
        temp = read_temp(mounts)
        after = []
        for label, filename, kind, cap in FILES:
            phase = label + '_after'
            after.append(read_file(filename, kind, cap, mounts))
        phase = 'temp_after'
        after_temp = read_temp(mounts)
        phase = 'continuity'
        if (first != after or temp != after_temp
                or raw_mounts != meta.read_bytes(mountinfo, 1048576)):
            raise ValueError('configuration metadata drift')
        phase = 'output'
        meta.emit('kodi_config', status='observed',
                  files={label: value[0] for (label, *_), value in zip(FILES, first)},
                  temp=temp[0], same_configuration_bytes=True, same_temp_names=True,
                  same_mount_metadata=True, effective_paths_verified=False)
    except Exception as error:
        raise ValueError(f'configuration metadata failed at {phase} ({type(error).__name__})') from None
