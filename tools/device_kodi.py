# SPDX-License-Identifier: GPL-2.0-only OR MIT
"""Fixed Kodi status queries; optional persisted CEC reads, never player/settings writes."""
import codecs
import json
import os
import re
import socket
import stat
import time
import xml.etree.ElementTree as ET

from tools import device_identity as meta

REQUESTS = [
    dict(jsonrpc='2.0', id=1, method='Application.GetProperties',
         params=dict(properties=['name', 'version'])),
    dict(jsonrpc='2.0', id=2, method='JSONRPC.Version'),
    dict(jsonrpc='2.0', id=3, method='Player.GetActivePlayers'),
]

DISPLAY_BOOLEANS = ['System.ScreenSaverActive', 'System.DPMSActive']
PLAYER_STATE_BOOLEANS = DISPLAY_BOOLEANS + ['Player.HasMedia', 'System.HasLocks',
    'System.HasActiveModalDialog', 'System.HasVisibleModalDialog']
PLAYER_PROPERTIES = ['type', 'playlistid', 'repeat', 'partymode', 'live']
DIALOG_LABELS = [f'Control.GetLabel({i})' for i in (1, 9, 2, 3, 4)]
CEC_DIRECTORY = '/storage/.kodi/userdata/peripheral_data'
SIGNAL_PROC_ROOT = '/proc'
CEC_BOOLS = {'enabled', 'pause_playback_on_deactivate', 'cec_standby_screensaver'}
CEC_INTS = {'standby_pc_on_tv_standby', 'pause_or_stop_playback_on_deactivate',
            'cec_standby_screensaver_mode'}


def parse_cec(raw):
    if len(raw) > 65536:
        raise ValueError('CEC XML cap exceeded')
    try:
        text = raw.decode('utf-8')
        if '<!' in text:
            raise ValueError('CEC XML declarations refused')
        root = ET.fromstring(text)
    except (UnicodeError, ET.ParseError):
        raise ValueError('invalid CEC XML') from None
    if root.tag != 'settings':
        raise ValueError('unexpected CEC XML root')
    selected = {}
    for node in root.findall('setting'):
        key = node.get('id')
        if key not in CEC_BOOLS | CEC_INTS:
            continue
        value = node.get('value', '')
        if key in selected or not re.fullmatch(r'[0-9]{1,5}', value):
            raise ValueError('duplicate/invalid selected CEC setting')
        number = int(value)
        if number > 65535 or (key in CEC_BOOLS and number not in (0, 1)):
            raise ValueError('selected CEC setting out of range')
        selected[key] = bool(number) if key in CEC_BOOLS else number
    return selected


def cec_settings():
    try:
        names = [name for name in meta.inventory(CEC_DIRECTORY)
                 if name.startswith('cec_') and name.endswith('.xml')]
        if len(names) > 4:
            raise ValueError('CEC file count cap exceeded')
        files = []
        for name in names:
            if not re.fullmatch(r'cec_[A-Za-z0-9_.-]{1,128}\.xml', name):
                raise ValueError('CEC filename outside admitted subset')
            raw = meta.read_bytes(CEC_DIRECTORY + '/' + name, 65536)
            files.append(dict(name=name, input_bytes=len(raw), selected=parse_cec(raw)))
        return dict(status='observed', files=files, basis='persisted default-profile candidates')
    except FileNotFoundError:
        return dict(status='absent')
    except meta.UnsafePath:
        return dict(status='unsafe')
    except PermissionError:
        return dict(status='unavailable')


def sender_metadata():
    try:
        fd = meta.open_path('/usr/bin', directory=True)
        try:
            info = os.stat('kodi-send', dir_fd=fd, follow_symlinks=False)
        finally:
            os.close(fd)
        if stat.S_ISLNK(info.st_mode):
            return dict(status='symlink_unfollowed')
        if not stat.S_ISREG(info.st_mode):
            return dict(status='nonregular')
        return dict(status='regular', uid=info.st_uid, gid=info.st_gid,
                    mode=oct(stat.S_IMODE(info.st_mode)), size=info.st_size,
                    executable_mode=bool(info.st_mode & 0o111))
    except FileNotFoundError:
        return dict(status='absent')
    except meta.UnsafePath:
        return dict(status='unsafe')
    except PermissionError:
        return dict(status='unavailable')


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('duplicate JSON field')
        result[key] = value
    return result


def checked_window(value):
    if not isinstance(value, dict) or set(value) != {'currentwindow'}:
        raise ValueError('invalid window response')
    window = value['currentwindow']
    if (not isinstance(window, dict) or set(window) != {'id', 'label'}
            or type(window['id']) is not int or not 0 <= window['id'] <= 65535
            or not isinstance(window['label'], str) or len(window['label']) > 4096):
        raise ValueError('invalid window metadata')
    return window['id']


def checked_results(rows, display_status=False, player_state=False, dialog_text=False):
    if sum((display_status, player_state, dialog_text)) > 1:
        raise ValueError('conflicting Kodi query modes')
    ids = ((1, 2, 3, 4, 5) if dialog_text else (1, 2, 3, 4, 5, 6, 7) if player_state
           else (1, 2, 3, 4) if display_status else (1, 2, 3))
    if not isinstance(rows, list) or len(rows) != len(ids):
        raise ValueError('unexpected RPC batch shape')
    replies = {}
    errors = []
    for row in rows:
        if (not isinstance(row, dict) or type(row.get('id')) is not int
                or row['id'] not in ids or row['id'] in replies
                or row.get('jsonrpc') != '2.0'
                or set(row) not in ({'jsonrpc', 'id', 'result'}, {'jsonrpc', 'id', 'error'})):
            raise ValueError('unexpected RPC response envelope')
        replies[row['id']] = row
        if 'error' in row:
            error = row['error']
            if (not isinstance(error, dict) or type(error.get('code')) is not int
                    or not -(2**31) <= error['code'] < 2**31):
                raise ValueError('unexpected RPC error shape')
            errors.append(error['code'])
    if errors:
        result = dict(status='unavailable', reason='RPC error', error_codes=errors)
        if player_state:
            result['error_ids'] = [row['id'] for row in rows if 'error' in row]
        return result
    app, api, players = (replies[i]['result'] for i in (1, 2, 3))
    if not isinstance(app, dict) or set(app) != {'name', 'version'} or app['name'] != 'Kodi':
        raise ValueError('unexpected application identity')
    version = app['version']
    required = {'major', 'minor', 'revision', 'tag'}
    if (not isinstance(version, dict) or not required <= set(version)
            or set(version) - required - {'tagversion'}):
        raise ValueError('unexpected application version shape')
    for key in ('major', 'minor'):
        if type(version[key]) is not int or not 0 <= version[key] <= 65535:
            raise ValueError('invalid application version number')
    for key in ('revision', 'tag', 'tagversion'):
        if key in version and (not isinstance(version[key], str)
                or not re.fullmatch(r'[A-Za-z0-9._+\-]{0,96}', version[key])):
            raise ValueError('invalid application version text')
    if (not isinstance(api, dict) or set(api) != {'version'}
            or not isinstance(api['version'], dict) or set(api['version']) != {'major', 'minor', 'patch'}
            or any(type(v) is not int or not 0 <= v <= 65535 for v in api['version'].values())):
        raise ValueError('invalid RPC version')
    if not isinstance(players, list) or len(players) > 3:
        raise ValueError('invalid player list')
    seen = set()
    for player in players:
        if (not isinstance(player, dict) or set(player) != {'playerid', 'type', 'playertype'}
                or type(player['playerid']) is not int or player['playerid'] not in (0, 1, 2)
                or player['playerid'] in seen
                or player['type'] != ('audio', 'video', 'picture')[player['playerid']]
                or player['playertype'] not in ('internal', 'external', 'remote')):
            raise ValueError('invalid player status')
        seen.add(player['playerid'])
    result = dict(status='observed', application=app, rpc_version=api['version'], active_players=players)
    if display_status or player_state:
        flags = replies[4]['result']
        names = PLAYER_STATE_BOOLEANS if player_state else DISPLAY_BOOLEANS
        if (not isinstance(flags, dict) or set(flags) != set(names)
                or any(type(v) is not bool for v in flags.values())):
            raise ValueError('invalid Kodi flags')
        result['player_flags' if player_state else 'display'] = flags
    if player_state:
        properties = replies[5]['result']
        if (not isinstance(properties, dict) or set(properties) != set(PLAYER_PROPERTIES)
                or properties['type'] != 'video' or type(properties['playlistid']) is not int
                or properties['playlistid'] != 1 or properties['repeat'] not in ('off', 'one', 'all')
                or any(type(properties[key]) is not bool for key in ('partymode', 'live'))):
            raise ValueError('invalid video properties')
        factories = replies[6]['result']
        if not isinstance(factories, list) or len(factories) > 32:
            raise ValueError('invalid player factory list')
        names = set()
        selected = None
        for factory in factories:
            if (not isinstance(factory, dict) or set(factory) != {'name', 'type', 'playsvideo', 'playsaudio'}
                    or not isinstance(factory['name'], str) or not 1 <= len(factory['name']) <= 128
                    or factory['name'].casefold() in names
                    or factory['type'] not in ('video', 'music', 'game', 'internal', 'external', 'remote')
                    or any(type(factory[key]) is not bool for key in ('playsvideo', 'playsaudio'))):
                raise ValueError('invalid player factory')
            names.add(factory['name'].casefold())
            if factory['name'] == 'VideoPlayer':
                selected = factory
        result.update(video_properties=properties, videoplayer=selected,
                      window_id=checked_window(replies[7]['result']))
    if dialog_text:
        labels = replies[4]['result']
        if (not isinstance(labels, dict) or set(labels) != set(DIALOG_LABELS)
                or any(not isinstance(v, str) or len(v) > 2048 for v in labels.values())):
            raise ValueError('invalid dialog labels')
        result.update(dialog_text=labels, window_id=checked_window(replies[5]['result']))
    return result


def _query(requests, validate):
    deadline = time.monotonic() + 5
    decoder = json.JSONDecoder(object_pairs_hook=unique_fields)
    utf8 = codecs.getincrementaldecoder('utf-8')()
    buffer = ''
    total = notifications = 0
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as conn:
            conn.settimeout(2)
            conn.connect(('127.0.0.1', 9090))
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError('RPC deadline exceeded')
            conn.settimeout(remaining)
            conn.sendall(json.dumps(requests, separators=(',', ':')).encode())
            while True:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise TimeoutError('RPC deadline exceeded')
                conn.settimeout(remaining)
                if total >= 16384:
                    raise ValueError('RPC receive cap exceeded')
                chunk = conn.recv(min(4096, 16384 - total))
                if not chunk:
                    raise ValueError('RPC EOF before complete batch')
                total += len(chunk)
                try:
                    buffer += utf8.decode(chunk)
                except UnicodeError:
                    raise ValueError('invalid RPC UTF-8') from None
                while buffer.strip():
                    buffer = buffer.lstrip()
                    try:
                        value, end = decoder.raw_decode(buffer)
                    except json.JSONDecodeError:
                        break
                    buffer = buffer[end:]
                    if isinstance(value, list):
                        result = validate(value)
                        result.update(received_bytes=total, notifications_discarded=notifications)
                        return result
                    if (not isinstance(value, dict) or value.get('jsonrpc') != '2.0'
                            or not isinstance(value.get('method'), str) or 'id' in value):
                        raise ValueError('unexpected RPC stream object')
                    notifications += 1
                    if notifications > 16:
                        raise ValueError('RPC notification cap exceeded')
                    # Unrequested announcement content is transient, never exported or hashed.
    except OSError as error:
        return dict(status='unavailable', reason=type(error).__name__)


def _requests(display_status=False, player_state=False):
    if display_status and player_state:
        raise ValueError('conflicting Kodi query modes')
    requests = REQUESTS
    if display_status or player_state:
        names = PLAYER_STATE_BOOLEANS if player_state else DISPLAY_BOOLEANS
        requests = REQUESTS + [dict(jsonrpc='2.0', id=4, method='XBMC.GetInfoBooleans',
                                   params=dict(booleans=names))]
    if player_state:
        requests += [dict(jsonrpc='2.0', id=5, method='Player.GetProperties',
                          params=dict(playerid=1, properties=PLAYER_PROPERTIES)),
                     dict(jsonrpc='2.0', id=6, method='Player.GetPlayers', params=dict(media='video')),
                     dict(jsonrpc='2.0', id=7, method='GUI.GetProperties',
                          params=dict(properties=['currentwindow']))]
    return requests


def probe(display_status=False, player_state=False):
    return _query(_requests(display_status, player_state),
                  lambda rows: checked_results(rows, display_status, player_state))


def probe_dialog():
    before = probe(player_state=True)
    expected_version = dict(major=22, minor=0, revision='4665ec22a4095ede758672c5d199802ce7efe916',
                            tag='releasecandidate', tagversion='1')
    flags = before.get('player_flags', {})
    if (before['status'] != 'observed' or before.get('window_id') != 12002
            or before['application']['version'] != expected_version or before['active_players']
            or flags.get('Player.HasMedia') is not False or flags.get('System.HasLocks') is not False
            or flags.get('System.HasActiveModalDialog') is not True
            or flags.get('System.HasVisibleModalDialog') is not True):
        return dict(status='not_admitted', before=before)
    requests = REQUESTS + [
        dict(jsonrpc='2.0', id=4, method='XBMC.GetInfoLabels', params=dict(labels=DIALOG_LABELS)),
        dict(jsonrpc='2.0', id=5, method='GUI.GetProperties', params=dict(properties=['currentwindow']))]
    after = _query(requests, lambda rows: checked_results(rows, dialog_text=True))
    labels = after.pop('dialog_text', None)
    if (after['status'] != 'observed' or after.get('window_id') != 12002
            or after['application'] != before['application'] or after['active_players']):
        return dict(status='unavailable', reason='dialog context drift', before=before, after=after)
    return dict(status='observed', before=before, after=after, dialog_text=labels)


def checked_path_environment(raw):
    """Compare proc environment-area bytes, not Kodi's cached configuration."""
    if type(raw) is not bytes or not 0 < len(raw) < 8192 or not raw.endswith(b'\0'):
        raise ValueError('invalid environment bounds')
    fields = raw[:-1].split(b'\0')
    if len(fields) > 128 or any(not field for field in fields):
        raise ValueError('invalid environment fields')
    expected = {b'HOME': b'/storage', b'KODI_HOME': b'/usr/share/kodi/',
                b'KODI_DATA': b'/storage/.kodi', b'KODI_TEMP': b'/storage/.kodi/temp'}
    selected = {}
    for field in fields:
        key, separator, value = field.partition(b'=')
        if not key or not separator:
            raise ValueError('invalid environment field')
        if key in expected:
            if key in selected:
                raise ValueError('duplicate selected environment field')
            selected[key] = 'expected' if value == expected[key] else 'other'
    return {key.decode('ascii'): selected.get(key, 'absent') for key in expected}


def process_signals(*, launch_paths=False):
    if type(launch_paths) is not bool:
        raise ValueError('invalid launch metadata mode')
    root = selected = None
    checked = 0

    def read_relative(directory, name, cap):
        fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
        try:
            info = os.fstat(fd)
            if not stat.S_ISREG(info.st_mode) or info.st_size > cap:
                raise ValueError('invalid proc metadata size/type')
            raw = bytearray()
            while len(raw) <= cap:
                part = os.read(fd, cap + 1 - len(raw))
                if not part:
                    break
                raw.extend(part)
            if len(raw) > cap:
                raise ValueError('proc metadata cap')
            return bytes(raw)
        finally:
            os.close(fd)

    def selected_fields(directory, pid):
        names = {b'Name', b'Tgid', b'Pid', b'Uid', b'SigIgn'}
        values = {}
        for line in read_relative(directory, 'status', 16384).split(b'\n'):
            key, separator, value = line.partition(b':')
            if key in names:
                if not separator or key in values:
                    raise ValueError('duplicate/invalid selected status field')
                values[key] = value.strip()
        number = str(pid).encode()
        if (set(values) != names or values[b'Name'] != b'kodi.bin'
                or values[b'Pid'] != number or values[b'Tgid'] != number
                or values[b'Uid'].split() != [b'0'] * 4
                or re.fullmatch(rb'[0-9a-fA-F]{16}', values[b'SigIgn']) is None):
            raise ValueError('invalid selected process metadata')
        return values

    try:
        if launch_paths:
            import resource
            resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
        root = meta.open_path(SIGNAL_PROC_ROOT, directory=True)
        with os.scandir(root) as entries:
            names = []
            for entry in entries:
                if len(names) >= meta.MAX_ENTRIES:
                    raise ValueError('proc entry bound')
                names.append(entry.name)
        for name in names:
            if not name.isascii() or not name.isdecimal():
                continue
            if len(name) > 10 or name.startswith('0'):
                raise ValueError('invalid pid name')
            directory = None
            try:
                directory = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                                    dir_fd=root)
                checked += 1
                if read_relative(directory, 'comm', 128) == b'kodi.bin\n':
                    if selected is not None:
                        raise ValueError('ambiguous Kodi process')
                    selected, directory, pid = directory, None, int(name)
            except (FileNotFoundError, ProcessLookupError):
                continue
            finally:
                if directory is not None:
                    os.close(directory)
        if selected is None:
            return dict(status='unavailable', reason='no_unique_kodi', comm_reads=checked)
        executable = os.readlink('exe', dir_fd=selected)
        if executable != '/usr/lib/kodi/kodi.bin':
            raise ValueError('unexpected Kodi executable link')
        before = selected_fields(selected, pid)
        if launch_paths:
            # cmdline invokes unreviewed vendor priority hooks.
            environment = read_relative(selected, 'environ', 8191)
            paths = checked_path_environment(environment)
            if read_relative(selected, 'environ', 8191) != environment:
                raise ValueError('environment metadata drift')
        after = selected_fields(selected, pid)
        if (before != after or os.readlink('exe', dir_fd=selected) != executable
                or read_relative(selected, 'comm', 128) != b'kodi.bin\n'):
            raise ValueError('selected process drift')
        mask = before[b'SigIgn'].decode('ascii')
        result = dict(status='observed', pid=pid, executable=executable, sigign=mask,
                      sigpipe_ignored=bool(int(mask, 16) & (1 << 12)), comm_reads=checked,
                      same_selected_metadata=True)
        if launch_paths:
            result.update(path_environment=paths, same_environment_bytes=True)
        return result
    except (OSError, ValueError, ImportError):
        return dict(status='unavailable', reason='process_metadata_gate', comm_reads=checked)
    finally:
        if selected is not None:
            os.close(selected)
        if root is not None:
            os.close(root)


def discover_dialog():
    meta.emit('kodi_dialog', endpoint='127.0.0.1:9090', **probe_dialog())


def discover(display_status=False, player_state=False):
    if display_status and player_state:
        raise ValueError('conflicting Kodi query modes')
    if display_status:
        meta.emit('cec_settings', path=CEC_DIRECTORY, **cec_settings())
    elif not player_state:
        meta.emit('kodi_send', path='/usr/bin/kodi-send', **sender_metadata())
    meta.emit('kodi_rpc', endpoint='127.0.0.1:9090',
              **probe(display_status=display_status, player_state=player_state))


if __name__ == '__main__':
    raise SystemExit('Requires separately reviewed frozen discovery bundle; no direct invocation.')
