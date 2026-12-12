# SPDX-License-Identifier: GPL-2.0-only OR MIT
"""Offline Kodi discovery tests: sockets and device filesystem boundaries mocked."""
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import stat
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

SOURCE=Path(__file__).resolve().parents[1]/'tools/device_kodi.py'


def responses(players=None):
    values=[dict(name='Kodi',version=dict(major=22,minor=0,revision='4665ec22',tag='prealpha')),
            dict(version=dict(major=13,minor=5,patch=0)),[] if players is None else players]
    return [dict(jsonrpc='2.0',id=i,result=value) for i,value in enumerate(values,1)]


def player_responses():
    flags = {name: False for name in ['System.ScreenSaverActive', 'System.DPMSActive',
             'Player.HasMedia', 'System.HasLocks', 'System.HasActiveModalDialog',
             'System.HasVisibleModalDialog']}
    return responses() + [
        dict(jsonrpc='2.0', id=4, result=flags),
        dict(jsonrpc='2.0', id=5, result=dict(type='video', playlistid=1, repeat='off', partymode=False, live=False)),
        dict(jsonrpc='2.0', id=6, result=[
            dict(name='VideoPlayer', type='video', playsvideo=True, playsaudio=True),
            dict(name='private-custom-player', type='external', playsvideo=True, playsaudio=True)]),
        dict(jsonrpc='2.0', id=7, result=dict(currentwindow=dict(id=97, label='private-window-label')))]


class FakeSocket:
    def __init__(self,data,chunk=4096,error=None):
        self.data=data;self.chunk=chunk;self.error=error;self.closed=False;self.sent=[];self.address=None
    def __enter__(self):return self
    def __exit__(self,*args):self.closed=True
    def settimeout(self,value):
        if not 0<value<=5:raise AssertionError('timeout outside bound')
    def connect(self,address):
        self.address=address
        if self.error:raise self.error
    def sendall(self,data):self.sent.append(data)
    def recv(self,size):
        n=min(size,self.chunk,len(self.data));result=self.data[:n];self.data=self.data[n:];return result


class KodiTests(unittest.TestCase):
    def setUp(self):
        self.assertTrue(SOURCE.exists(),'Kodi discovery helper missing')
        spec=importlib.util.spec_from_file_location('kodi_test',SOURCE)
        self.m=importlib.util.module_from_spec(spec);spec.loader.exec_module(self.m)

    def probe(self,data,**kwargs):
        sock=FakeSocket(data,**kwargs)
        with patch.object(self.m.socket,'socket',return_value=sock):
            try:return self.m.probe(),sock
            finally:self.assertTrue(sock.closed)

    def test_fixed_read_batch_and_fragmented_notifications(self):
        secret='private-credential-\u2603'
        notification=json.dumps(dict(jsonrpc='2.0',method='Player.OnPlay',params=dict(private=secret)),ensure_ascii=False)
        result,sock=self.probe((notification+json.dumps(responses())).encode(),chunk=1)
        self.assertEqual(result['status'],'observed')
        self.assertEqual(result['active_players'],[])
        self.assertEqual(result['application']['name'],'Kodi')
        self.assertEqual(result['notifications_discarded'],1)
        self.assertNotIn('private',json.dumps(result))
        self.assertEqual(sock.address,('127.0.0.1',9090))
        self.assertEqual(len(sock.sent),1)
        self.assertEqual(json.loads(sock.sent[0]),[
            dict(jsonrpc='2.0',id=1,method='Application.GetProperties',params=dict(properties=['name','version'])),
            dict(jsonrpc='2.0',id=2,method='JSONRPC.Version'),
            dict(jsonrpc='2.0',id=3,method='Player.GetActivePlayers')])

    def test_active_players_are_not_forced_idle(self):
        players=[dict(playerid=1,type='video',playertype='internal')]
        result,_=self.probe(json.dumps(responses(players)).encode())
        self.assertEqual(result['active_players'],players)

    def test_rpc_error_does_not_export_message_or_data(self):
        rows=responses();rows[2]=dict(jsonrpc='2.0',id=3,error=dict(code=-32100,message='private-secret',data='private-data'))
        result,_=self.probe(json.dumps(rows).encode())
        self.assertEqual(result['status'],'unavailable')
        self.assertEqual(result['error_codes'],[-32100])
        self.assertNotIn('private',json.dumps(result))

    def test_bad_response_and_bound_fail_closed(self):
        bad=[b'',b'{'*16385,json.dumps(responses()).encode()[:-1],
             b'{"jsonrpc":"2.0","jsonrpc":"2.0","method":"x"}',
             (json.dumps(dict(jsonrpc='2.0',method='x'))*17).encode()]
        for mutation in ('duplicate','id_bool','name','version','error_bound','player_type','extra_player'):
            rows=responses()
            if mutation=='duplicate':rows[2]=rows[0]
            elif mutation=='id_bool':rows[0]['id']=True
            elif mutation=='name':rows[0]['result']['name']='NotKodi'
            elif mutation=='version':rows[0]['result']['version']['major']=True
            elif mutation=='error_bound':rows[1]=dict(jsonrpc='2.0',id=2,error=dict(code=2**50))
            elif mutation=='player_type':rows[2]['result']=[dict(playerid=0,type='video',playertype='internal')]
            else:rows[2]['result']=[dict(playerid=1,type='video',playertype='internal',file='private')]
            bad.append(json.dumps(rows).encode())
        for data in bad:
            with self.subTest(prefix=data[:12]),self.assertRaises((ValueError,RecursionError)):
                self.probe(data)

    def test_invalid_utf8_has_payload_free_error(self):
        with self.assertRaisesRegex(ValueError,'invalid RPC UTF-8'):
            self.probe(b'\xffprivate')

    def test_unavailable_transport_closes_without_retry(self):
        for error in (ConnectionRefusedError(),TimeoutError(),PermissionError()):
            with self.subTest(error=type(error).__name__):
                result,sock=self.probe(b'',error=error)
                self.assertEqual(result['status'],'unavailable')
                self.assertEqual(sock.sent,[])

    def test_exact_receive_boundary_never_consumes_extra_byte(self):
        valid=json.dumps(responses()).encode()
        result,_=self.probe(b' '*(16384-len(valid))+valid)
        self.assertEqual(result['received_bytes'],16384)
        sock=FakeSocket(b' '*16384+b'x')
        with patch.object(self.m.socket,'socket',return_value=sock),self.assertRaises(ValueError):
            self.m.probe()
        self.assertTrue(sock.closed)
        self.assertEqual(sock.data,b'x')

    def test_deadline_stops_before_send(self):
        sock=FakeSocket(json.dumps(responses()).encode())
        with patch.object(self.m.socket,'socket',return_value=sock), \
             patch.object(self.m.time,'monotonic',side_effect=[0,6]):
            result=self.m.probe()
        self.assertEqual(result['status'],'unavailable');self.assertTrue(sock.closed)
        self.assertEqual(sock.sent,[])

    def test_display_status_fixed_query_and_boolean_schema(self):
        self.assertTrue(hasattr(self.m,'DISPLAY_BOOLEANS'),'display status missing')
        rows=responses()+[dict(jsonrpc='2.0',id=4,result={'System.ScreenSaverActive':True,'System.DPMSActive':False})]
        sock=FakeSocket(json.dumps(rows).encode())
        with patch.object(self.m.socket,'socket',return_value=sock):
            result=self.m.probe(display_status=True)
        self.assertEqual(result['display'],rows[3]['result']);self.assertTrue(sock.closed)
        self.assertEqual(json.loads(sock.sent[0])[3],dict(jsonrpc='2.0',id=4,method='XBMC.GetInfoBooleans',params=dict(booleans=['System.ScreenSaverActive','System.DPMSActive'])))
        rows[3]['result']['System.DPMSActive']=0
        with self.assertRaises(ValueError):self.m.checked_results(rows,display_status=True)
        rows[3]['result']['System.DPMSActive']=False;rows[3]['result']['private']='secret'
        with self.assertRaises(ValueError):self.m.checked_results(rows,display_status=True)

    def test_player_state_fixed_queries_and_private_factory_filter(self):
        self.assertTrue(hasattr(self.m, 'PLAYER_STATE_BOOLEANS'), 'player state missing')
        self.assertIn('live', self.m.PLAYER_PROPERTIES, 'PVR projection flag missing')
        self.assertIn('GUI.GetProperties', SOURCE.read_text(), 'window query missing')
        rows = player_responses()
        sock = FakeSocket(json.dumps(rows).encode(), chunk=1)
        with patch.object(self.m.socket, 'socket', return_value=sock):
            result = self.m.probe(player_state=True)
        self.assertTrue(sock.closed)
        self.assertEqual(result['player_flags'], rows[3]['result'])
        self.assertEqual(result['video_properties'], rows[4]['result'])
        self.assertEqual(result['videoplayer'], rows[5]['result'][0])
        self.assertNotIn('private', json.dumps(result))
        self.assertEqual(result['window_id'], 97)
        self.assertEqual(json.loads(sock.sent[0]), self.m.REQUESTS + [
            dict(jsonrpc='2.0', id=4, method='XBMC.GetInfoBooleans',
                 params=dict(booleans=list(rows[3]['result']))),
            dict(jsonrpc='2.0', id=5, method='Player.GetProperties',
                 params=dict(playerid=1, properties=['type', 'playlistid', 'repeat', 'partymode', 'live'])),
            dict(jsonrpc='2.0', id=6, method='Player.GetPlayers', params=dict(media='video')),
            dict(jsonrpc='2.0', id=7, method='GUI.GetProperties', params=dict(properties=['currentwindow']))])
        rows[5]['result'] = []
        self.assertIsNone(self.m.checked_results(rows, player_state=True)['videoplayer'])

    def test_player_window_strict_shape_and_numeric_only_output(self):
        self.assertIn('GUI.GetProperties', SOURCE.read_text(), 'window query missing')
        rows = player_responses()
        self.assertEqual(self.m.checked_results(rows, player_state=True)['window_id'], 97)
        for value in (True, -1, 65536, '97'):
            rows[6]['result']['currentwindow']['id'] = value
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.m.checked_results(rows, player_state=True)
        rows = player_responses()
        rows[6]['result']['currentwindow']['label'] = ['private']
        with self.assertRaises(ValueError): self.m.checked_results(rows, player_state=True)
        rows = player_responses()
        rows[6]['result']['currentwindow']['extra'] = 'private'
        with self.assertRaises(ValueError): self.m.checked_results(rows, player_state=True)

    def test_player_state_rejects_malformed_scalars_and_ambiguous_factories(self):
        self.assertTrue(hasattr(self.m, 'PLAYER_STATE_BOOLEANS'), 'player state missing')
        self.assertIn('GUI.GetProperties', SOURCE.read_text(), 'window query missing')
        for mutation in ('flag', 'extra_flag', 'playlist_bool', 'repeat', 'party', 'live', 'extra_property',
                         'factory_count', 'factory_bool', 'duplicate', 'extra_factory'):
            rows = player_responses()
            if mutation == 'flag': rows[3]['result']['Player.HasMedia'] = 0
            elif mutation == 'extra_flag': rows[3]['result']['private'] = False
            elif mutation == 'playlist_bool': rows[4]['result']['playlistid'] = True
            elif mutation == 'repeat': rows[4]['result']['repeat'] = 'unknown'
            elif mutation == 'party': rows[4]['result']['partymode'] = 0
            elif mutation == 'live': rows[4]['result']['live'] = 0
            elif mutation == 'extra_property': rows[4]['result']['private'] = 'secret'
            elif mutation == 'factory_count': rows[5]['result'] *= 17
            elif mutation == 'factory_bool': rows[5]['result'][0]['playsvideo'] = 1
            elif mutation == 'duplicate': rows[5]['result'].append(dict(rows[5]['result'][0], name='videoplayer'))
            else: rows[5]['result'][0]['private'] = 'secret'
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                self.m.checked_results(rows, player_state=True)
        rows = player_responses()
        rows[4] = dict(jsonrpc='2.0', id=5, error=dict(code=-32100, message='private-secret'))
        result = self.m.checked_results(rows, player_state=True)
        self.assertEqual(result['status'], 'unavailable')
        self.assertEqual(result['error_ids'], [5])
        self.assertNotIn('private', json.dumps(result))

    def test_player_state_discovery_has_no_filesystem_reads(self):
        self.assertTrue(hasattr(self.m, 'PLAYER_STATE_BOOLEANS'), 'player state missing')
        self.assertIn('live', self.m.PLAYER_PROPERTIES, 'PVR projection flag missing')
        self.assertIn('GUI.GetProperties', SOURCE.read_text(), 'window query missing')
        sock = FakeSocket(json.dumps(player_responses()).encode())
        with patch.object(self.m.socket, 'socket', return_value=sock), \
             patch.object(self.m.meta, 'inventory', side_effect=AssertionError('unexpected inventory')), \
             patch.object(self.m.meta, 'open_path', side_effect=AssertionError('unexpected open')), \
             patch.object(self.m.meta, 'emit') as emit:
            self.m.discover(player_state=True)
        self.assertEqual(emit.call_count, 1)
        self.assertEqual(emit.call_args.args, ('kodi_rpc',))
        with patch.object(self.m.socket, 'socket') as socket, \
             patch.object(self.m.meta, 'inventory') as inventory:
            for function in (self.m.probe, self.m.discover):
                with self.assertRaises(ValueError):
                    function(display_status=True, player_state=True)
        socket.assert_not_called(); inventory.assert_not_called()

    def test_dialog_text_requires_fresh_ok_context_and_filters_window_label(self):
        self.assertTrue(hasattr(self.m, 'probe_dialog'), 'guarded dialog reader missing')
        before = player_responses()
        before[6]['result']['currentwindow']['id'] = 12002
        before[3]['result']['System.HasActiveModalDialog'] = True
        before[3]['result']['System.HasVisibleModalDialog'] = True
        before[0]['result']['version'] = dict(major=22, minor=0,
            revision='4665ec22a4095ede758672c5d199802ce7efe916', tag='releasecandidate', tagversion='1')
        labels = {f'Control.GetLabel({i})': f'message-{i}' for i in (1, 9, 2, 3, 4)}
        after = responses() + [dict(jsonrpc='2.0', id=4, result=labels),
            dict(jsonrpc='2.0', id=5, result=dict(currentwindow=dict(id=12002, label='private-window-label')))]
        after[0] = before[0]
        sockets = [FakeSocket(json.dumps(rows).encode()) for rows in (before, after)]
        with patch.object(self.m.socket, 'socket', side_effect=sockets):
            result = self.m.probe_dialog()
        self.assertEqual(result['status'], 'observed')
        self.assertEqual(result['dialog_text'], labels)
        self.assertNotIn('private-window-label', json.dumps(result))
        self.assertTrue(all(sock.closed for sock in sockets))
        self.assertEqual(json.loads(sockets[1].sent[0])[3:], [
            dict(jsonrpc='2.0', id=4, method='XBMC.GetInfoLabels', params=dict(labels=list(labels))),
            dict(jsonrpc='2.0', id=5, method='GUI.GetProperties', params=dict(properties=['currentwindow']))])
        for mutation in ('window', 'media', 'players', 'modal', 'locks', 'revision'):
            rows = json.loads(json.dumps(before))
            if mutation == 'window': rows[6]['result']['currentwindow']['id'] = 10000
            elif mutation == 'media': rows[3]['result']['Player.HasMedia'] = True
            elif mutation == 'players': rows[2]['result'] = [dict(playerid=1, type='video', playertype='internal')]
            elif mutation == 'modal': rows[3]['result']['System.HasActiveModalDialog'] = False
            elif mutation == 'locks': rows[3]['result']['System.HasLocks'] = True
            else: rows[0]['result']['version']['revision'] = 'drift'
            sock = FakeSocket(json.dumps(rows).encode())
            with patch.object(self.m.socket, 'socket', return_value=sock) as opened:
                result = self.m.probe_dialog()
            self.assertEqual(opened.call_count, 1)
            self.assertEqual(result['status'], 'not_admitted')
            self.assertNotIn('dialog_text', result)
        after[4]['result']['currentwindow']['id'] = 10000
        sockets = [FakeSocket(json.dumps(rows).encode()) for rows in (before, after)]
        with patch.object(self.m.socket, 'socket', side_effect=sockets):
            result = self.m.probe_dialog()
        self.assertEqual(result['status'], 'unavailable')
        self.assertNotIn('message-', json.dumps(result))

    def test_dialog_labels_schema_rejects_extra_long_or_nontext_fields(self):
        self.assertTrue(hasattr(self.m, 'probe_dialog'), 'guarded dialog reader missing')
        labels = {f'Control.GetLabel({i})': '' for i in (1, 9, 2, 3, 4)}
        rows = responses() + [dict(jsonrpc='2.0', id=4, result=labels),
            dict(jsonrpc='2.0', id=5, result=dict(currentwindow=dict(id=12002, label='OK')))]
        self.assertEqual(self.m.checked_results(rows, dialog_text=True)['dialog_text'], labels)
        for value in (False, ['private'], 'x' * 2049):
            labels['Control.GetLabel(1)'] = value
            with self.subTest(kind=type(value).__name__), self.assertRaises(ValueError):
                self.m.checked_results(rows, dialog_text=True)
        labels['Control.GetLabel(1)'] = ''; labels['private'] = 'secret'
        with self.assertRaises(ValueError): self.m.checked_results(rows, dialog_text=True)

    def test_launch_fields_export_only_fixed_comparisons(self):
        self.assertTrue(hasattr(self.m, 'checked_path_environment'), 'path environment checker missing')
        env = (b'HOME=/storage\0KODI_HOME=/usr/share/kodi/\0KODI_TEMP=/private-secret\0'
               b'UNRELATED_TOKEN=private-secret\0')
        result = self.m.checked_path_environment(env)
        self.assertEqual(result, dict(HOME='expected', KODI_HOME='expected',
                                     KODI_DATA='absent', KODI_TEMP='other'))
        self.assertNotIn('private', json.dumps(result))

    def test_kodi_home_compares_exact_stock_spelling(self):
        self.assertEqual(self.m.checked_path_environment(b'KODI_HOME=/usr/share/kodi/\0')['KODI_HOME'], 'expected')
        self.assertEqual(self.m.checked_path_environment(b'KODI_HOME=/usr/share/kodi\0')['KODI_HOME'], 'other')
        self.assertEqual(self.m.checked_path_environment(b'KODI_HOME=/usr/share/kodi//\0')['KODI_HOME'], 'other')

    def test_launch_fields_reject_bad_bounds_and_duplicate_selected_keys(self):
        self.assertTrue(hasattr(self.m, 'checked_path_environment'), 'path environment checker missing')
        env = b'HOME=/storage\0'
        for bad in (b'', env[:-1], env + env, b'=private-secret\0', b'HOME\0',
                    b'X=' + b'a' * 8190 + b'\0', b'X=x\0' * 129, env + b'\0'):
            with self.subTest(size=len(bad)), self.assertRaises(ValueError) as error:
                self.m.checked_path_environment(bad)
            self.assertNotIn('private', str(error.exception))

    def test_launch_metadata_owned_proc_reads_and_raw_drift(self):
        import inspect
        import resource
        self.assertIn('launch_paths', inspect.signature(self.m.process_signals).parameters)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve(); target = root / '123'; target.mkdir()
            (target / 'comm').write_bytes(b'kodi.bin\n')
            (target / 'exe').symlink_to('/usr/lib/kodi/kodi.bin')
            (target / 'status').write_bytes(b'Name:\tkodi.bin\nTgid:\t123\nPid:\t123\nUid:\t0\t0\t0\t0\nSigIgn:\t0000000000001000\n')
            env = b'HOME=/storage\0PRIVATE=private-one\0'
            (target / 'environ').write_bytes(env)
            real_open = self.m.os.open; opened = []; reads = []
            def tracked(name, *args, **kwargs):
                reads.append(name)
                fd = real_open(name, *args, **kwargs); opened.append(fd); return fd
            with patch.object(self.m, 'SIGNAL_PROC_ROOT', str(root)), \
                 patch.object(resource, 'setrlimit') as limit, \
                 patch.object(self.m.os, 'open', side_effect=tracked):
                result = self.m.process_signals(launch_paths=True)
            self.assertEqual(result['status'], 'observed')
            self.assertTrue(result['same_environment_bytes'])
            self.assertEqual(result['path_environment']['HOME'], 'expected')
            self.assertEqual(reads.count('environ'), 2)
            self.assertNotIn('cmdline', reads)
            limit.assert_called_once_with(resource.RLIMIT_CORE, (0, 0))
            self.assertNotIn('private', json.dumps(result))
            for fd in set(opened):
                with self.assertRaises(OSError): self.m.os.fstat(fd)
            count = 0
            def drift(name, *args, **kwargs):
                nonlocal count
                if name == 'environ':
                    count += 1
                    if count == 2: (target / 'environ').write_bytes(env.replace(b'one', b'two'))
                return real_open(name, *args, **kwargs)
            with patch.object(self.m, 'SIGNAL_PROC_ROOT', str(root)), \
                 patch.object(resource, 'setrlimit'), patch.object(self.m.os, 'open', side_effect=drift):
                result = self.m.process_signals(launch_paths=True)
            self.assertEqual(result['status'], 'unavailable')
            self.assertNotIn('path_environment', result)

    def test_launch_metadata_core_limit_and_explicit_mode_fail_closed(self):
        import inspect
        import resource
        self.assertIn('launch_paths', inspect.signature(self.m.process_signals).parameters)
        with patch.object(resource, 'setrlimit', side_effect=OSError('private-secret')), \
             patch.object(self.m.meta, 'open_path') as opened:
            result = self.m.process_signals(launch_paths=True)
            self.assertEqual(result['status'], 'unavailable'); opened.assert_not_called()
            self.assertNotIn('private', json.dumps(result))
        with patch.object(self.m.meta, 'open_path') as opened:
            for bad in (1, 'yes', None):
                with self.assertRaises(ValueError): self.m.process_signals(launch_paths=bad)
            opened.assert_not_called()

    def test_signal_metadata_selects_only_kodi_and_never_reads_executable(self):
        self.assertTrue(hasattr(self.m, 'process_signals'), 'bounded Kodi signal metadata missing')
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve(); target = root / '123'; target.mkdir()
            (target / 'comm').write_bytes(b'kodi.bin\n')
            (target / 'exe').symlink_to('/usr/lib/kodi/kodi.bin')
            status = b'Name:\tkodi.bin\nTgid:\t123\nPid:\t123\nUid:\t0\t0\t0\t0\nSigIgn:\t0000000000001000\nPrivate:\tnot-exported\n'
            (target / 'status').write_bytes(status)
            other = root / '456'; other.mkdir(); (other / 'comm').write_bytes(b'private-process\n')
            with patch.object(self.m, 'SIGNAL_PROC_ROOT', str(root)):
                result = self.m.process_signals()
            self.assertEqual(result['status'], 'observed')
            self.assertEqual(result['pid'], 123)
            self.assertTrue(result['sigpipe_ignored'])
            self.assertNotIn('private', json.dumps(result).lower())
            (target / 'status').write_bytes(status.replace(b'0000000000001000', b'0000000000000000'))
            with patch.object(self.m, 'SIGNAL_PROC_ROOT', str(root)):
                result = self.m.process_signals()
            self.assertEqual(result['status'], 'observed')
            self.assertFalse(result['sigpipe_ignored'])
            (other / 'comm').write_bytes(b'kodi.bin\n')
            with patch.object(self.m, 'SIGNAL_PROC_ROOT', str(root)):
                result = self.m.process_signals()
            self.assertNotEqual(result['status'], 'observed')

    def test_signal_metadata_refuses_links_nonroot_bad_mask_and_caps(self):
        self.assertTrue(hasattr(self.m, 'process_signals'), 'bounded Kodi signal metadata missing')
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve(); target = root / '123'; target.mkdir()
            (target / 'comm').write_bytes(b'kodi.bin\n')
            (target / 'exe').symlink_to('/usr/lib/kodi/kodi.bin')
            status = b'Name:\tkodi.bin\nTgid:\t123\nPid:\t123\nUid:\t0\t0\t0\t0\nSigIgn:\t0000000000001000\n'
            for raw in (status.replace(b'0\t0\t0\t0', b'1000\t1000\t1000\t1000'),
                        status.replace(b'0000000000001000', b'garbage'),
                        status + b'SigIgn:\t0000000000001000\n', b'x' * 16385):
                (target / 'status').write_bytes(raw)
                with patch.object(self.m, 'SIGNAL_PROC_ROOT', str(root)):
                    result = self.m.process_signals()
                self.assertNotEqual(result['status'], 'observed')
            (target / 'status').write_bytes(status)
            (target / 'comm').unlink(); (target / 'comm').symlink_to(target / 'status')
            with patch.object(self.m, 'SIGNAL_PROC_ROOT', str(root)):
                self.assertNotEqual(self.m.process_signals()['status'], 'observed')
            with patch.object(self.m, 'SIGNAL_PROC_ROOT', str(root)), patch.object(self.m.meta, 'MAX_ENTRIES', 0):
                self.assertNotEqual(self.m.process_signals()['status'], 'observed')

    def test_signal_metadata_short_reads_drift_and_owned_fd_cleanup(self):
        self.assertTrue(hasattr(self.m, 'process_signals'), 'bounded Kodi signal metadata missing')
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve(); target = root / '123'; target.mkdir()
            (target / 'comm').write_bytes(b'kodi.bin\n')
            (target / 'exe').symlink_to('/usr/lib/kodi/kodi.bin')
            (target / 'status').write_bytes(b'Name:\tkodi.bin\nTgid:\t123\nPid:\t123\nUid:\t0\t0\t0\t0\nSigIgn:\t0000000000001000\n')
            opened = []; requests = []
            real_open, real_read = self.m.os.open, self.m.os.read
            def open_tracked(*args, **kwargs):
                fd = real_open(*args, **kwargs); opened.append(fd); return fd
            def short_read(fd, amount):
                requests.append(amount); return real_read(fd, min(amount, 7))
            with patch.object(self.m, 'SIGNAL_PROC_ROOT', str(root)), \
                 patch.object(self.m.os, 'open', side_effect=open_tracked), \
                 patch.object(self.m.os, 'read', side_effect=short_read):
                result = self.m.process_signals()
            self.assertEqual(result['status'], 'observed')
            self.assertTrue(requests); self.assertLessEqual(max(requests), 16385)
            for fd in set(opened):
                with self.assertRaises(OSError): self.m.os.fstat(fd)
            with patch.object(self.m, 'SIGNAL_PROC_ROOT', str(root)), \
                 patch.object(self.m.os, 'readlink', side_effect=['/usr/lib/kodi/kodi.bin', '/changed']):
                self.assertNotEqual(self.m.process_signals()['status'], 'observed')

    def test_cec_xml_selected_fields_only(self):
        self.assertTrue(hasattr(self.m,'parse_cec'),'CEC parser missing')
        raw=b'<settings><setting id="enabled" value="1"/><setting id="standby_pc_on_tv_standby" value="36044"/><setting id="device_name" value="private-secret"/></settings>'
        self.assertEqual(self.m.parse_cec(raw),{'enabled':True,'standby_pc_on_tv_standby':36044})
        for data in [b'x'*65537,b'\xff',b'<settings>',b'<wrong/>',
                     b'<!DOCTYPE settings [<!ENTITY x "bad">]><settings/>',
                     b'<settings><setting id="enabled" value="2"/></settings>',
                     b'<settings><setting id="enabled" value="0"/><setting id="enabled" value="1"/></settings>']:
            with self.subTest(data=data[:20]),self.assertRaises(ValueError):self.m.parse_cec(data)

    def test_cec_file_selection_caps_and_absence(self):
        self.assertTrue(hasattr(self.m,'cec_settings'),'CEC reader missing')
        with patch.object(self.m.meta,'inventory',return_value=['usb_private.xml','cec_CEC_Adapter.xml']), \
             patch.object(self.m.meta,'read_bytes',return_value=b'<settings/>') as read:
            result=self.m.cec_settings()
            self.assertEqual(len(result['files']),1)
            read.assert_called_once_with('/storage/.kodi/userdata/peripheral_data/cec_CEC_Adapter.xml',65536)
            self.assertNotIn('usb_private',json.dumps(result))
        with patch.object(self.m.meta,'inventory',return_value=[f'cec_{i}.xml' for i in range(5)]), \
             patch.object(self.m.meta,'read_bytes') as read,self.assertRaises(ValueError):
            self.m.cec_settings()
        read.assert_not_called()
        for error,status in [(FileNotFoundError(),'absent'),(PermissionError(),'unavailable'),(self.m.meta.UnsafePath('fixture'),'unsafe')]:
            with patch.object(self.m.meta,'inventory',side_effect=error):
                self.assertEqual(self.m.cec_settings()['status'],status)

    def test_kodi_send_metadata_no_follow_and_close(self):
        info=SimpleNamespace(st_mode=stat.S_IFREG|0o755,st_uid=0,st_gid=0,st_size=123)
        with patch.object(self.m.meta,'open_path',return_value=9) as opened, \
             patch.object(self.m.os,'stat',return_value=info) as stating,patch.object(self.m.os,'close') as closed:
            result=self.m.sender_metadata()
            self.assertEqual(result['status'],'regular');self.assertTrue(result['executable_mode'])
            opened.assert_called_once_with('/usr/bin',directory=True)
            stating.assert_called_once_with('kodi-send',dir_fd=9,follow_symlinks=False)
            closed.assert_called_once_with(9)
            info.st_mode=stat.S_IFLNK|0o777
            self.assertEqual(self.m.sender_metadata()['status'],'symlink_unfollowed')
        for error,expected in ((FileNotFoundError(),'absent'),(PermissionError(),'unavailable'),(self.m.meta.UnsafePath('fixture'),'unsafe')):
            with patch.object(self.m.meta,'open_path',side_effect=error):
                self.assertEqual(self.m.sender_metadata()['status'],expected)


if __name__=='__main__':unittest.main()
