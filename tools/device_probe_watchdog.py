# SPDX-License-Identifier: GPL-2.0-only OR MIT
"""Dedicated single-threaded owner supervisor; no perf, Kodi or remote operations.

Only a pinned standalone caller may supply source and explicit spawn authority.
Transport termination is ignored by this process; lease EOF ends its own child.
SIGKILL, cgroup teardown and kernel stalls are not covered survival guarantees.
"""
import fcntl
import os
import resource
import select
import signal
import stat
import struct
import subprocess
import sys
import threading
import time

MAX_SOURCE = 131072
MAX_OUTPUT = 131072
READY = b'READY\n'
# Child cannot execute supplied source before the supervisor's one-use Go.
BOOTSTRAP = r'''
import fcntl,os,resource,signal,stat,struct,sys,time
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
required={signal.SIGINT,signal.SIGTERM,signal.SIGHUP,signal.SIGALRM}
for s in required: signal.signal(s,signal.SIG_DFL)
if signal.pthread_sigmask(signal.SIG_BLOCK,set()) & required: os._exit(2)
signal.alarm(10)
source=sys.stdin.buffer.read(131073)
if not 0<len(source)<=131072: os._exit(2)
if len(sys.argv) not in (2,3): os._exit(2)
fd=int(sys.argv[1])
owner_lease_fd=None
if len(sys.argv)==3:
    owner_lease_fd=int(sys.argv[2])
    if (owner_lease_fd<3 or owner_lease_fd==fd
        or not stat.S_ISFIFO(os.fstat(owner_lease_fd).st_mode)
        or fcntl.fcntl(owner_lease_fd,fcntl.F_GETFL)&os.O_ACCMODE != os.O_RDONLY): os._exit(2)
os.write(1,b'READY\n')
command=b''
while len(command)<9:
    part=os.read(fd,9-len(command))
    if not part: os._exit(2)
    command+=part
if command[:1]!=b'G' or os.read(fd,1): os._exit(2)
os.close(fd)
deadline_ns=struct.unpack('<Q',command[1:])[0]
if not 0<deadline_ns-time.monotonic_ns()<=12000000000: os._exit(2)
scope={'__name__':'__main__','deadline_ns':deadline_ns}
if owner_lease_fd is not None: scope['owner_lease_fd']=owner_lease_fd
exec(compile(source,'<pinned-owner>','exec'),scope)
'''


def supervise(worker_source, lease_fd, *, allow_start=False, deadline_ns=None,
              share_owner_lease=False):
    """Consumes read lease; opt-in shares it with owner and rejects any lease data."""
    result = dict(ok=False, reason='admission', child_pid=None, ready=False,
                  go_attempted=False, go_sent=False, kill_attempted=False,
                  stdout_eof=False, exit_code=None, output=b'', cleanup_errors=[])
    process = None
    go_read = go_write = None
    output = bytearray()
    prefix = bytearray()
    offset = lease_bytes = 0

    def lease_alive():
        nonlocal lease_bytes
        if share_owner_lease:
            if select.select([lease_fd], [], [], 0)[0]:
                result['reason'] = 'lease_lost'
                return False  # Never consume revocation evidence needed by the owner.
            return True
        try:
            data = os.read(lease_fd, 1025)
        except BlockingIOError:
            return True
        lease_bytes += len(data)
        if not data or lease_bytes > 1024 or data.strip(b'H'):
            result['reason'] = 'lease_lost'
            return False
        return True

    def receive():
        data = os.read(process.stdout.fileno(), 4096)
        if not data:
            result['stdout_eof'] = True
            return
        if not result['ready']:
            needed = len(READY)-len(prefix)
            prefix.extend(data[:needed]); data = data[needed:]
            if not READY.startswith(prefix):
                raise ValueError('invalid child header')
            if len(prefix) == len(READY):
                result['ready'] = True
        room = MAX_OUTPUT-len(output)
        output.extend(data[:room])
        if len(data) > room:
            result['reason'] = 'output_limit'
            raise ValueError('child output cap')
        if data and not result['go_sent']:
            raise ValueError('output before Go')

    try:
        if (allow_start is not True or type(share_owner_lease) is not bool
                or type(worker_source) is not bytes
                or not 0 < len(worker_source) <= MAX_SOURCE
                or type(deadline_ns) is not int
                or not 0 < deadline_ns-time.monotonic_ns() <= 12_000_000_000
                or type(lease_fd) is not int or lease_fd < 3):
            return result
        if (os.getsid(0) != os.getpid() or os.getpgid(0) != os.getpid()
                or threading.current_thread() is not threading.main_thread()
                or threading.active_count() != 1
                or any(signal.getsignal(s) is not signal.SIG_IGN
                       for s in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP, signal.SIGPIPE))
                or signal.getsignal(signal.SIGCHLD) is not signal.SIG_DFL
                or signal.getitimer(signal.ITIMER_REAL) != (0.0, 0.0)):
            return result
        if (not stat.S_ISFIFO(os.fstat(lease_fd).st_mode)
                or fcntl.fcntl(lease_fd, fcntl.F_GETFL) & os.O_ACCMODE != os.O_RDONLY):
            return result
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
        os.set_blocking(lease_fd, False)
        if not lease_alive():
            return result
        go_read, go_write = os.pipe()
        os.set_blocking(go_write, False)
        result['reason'] = 'setup'
        lease_args = [str(lease_fd)] if share_owner_lease else []
        inherited = (go_read, lease_fd) if share_owner_lease else (go_read,)
        process = subprocess.Popen([sys.executable, '-I', '-S', '-B', '-c', BOOTSTRAP, str(go_read), *lease_args],
                                   stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                   stderr=subprocess.DEVNULL, pass_fds=inherited,
                                   start_new_session=True, bufsize=0)
        result['child_pid'] = process.pid
        owned = go_read; go_read = None
        os.close(owned)
        if os.getsid(process.pid) != process.pid or os.getpgid(process.pid) != process.pid:
            raise ValueError('child isolation failed')
        os.set_blocking(process.stdin.fileno(), False)
        os.set_blocking(process.stdout.fileno(), False)
        result['reason'] = 'running'
        while True:
            if time.monotonic_ns() >= deadline_ns:
                result['reason'] = 'deadline'; break
            if not lease_alive():
                break
            code = process.poll()
            if result['stdout_eof'] and code is not None:
                result['reason'] = 'completed' if code == 0 and result['go_sent'] else 'owner_exit'
                break
            reads = [lease_fd] + ([] if result['stdout_eof'] else [process.stdout.fileno()])
            writes = [] if process.stdin.closed else [process.stdin.fileno()]
            if result['ready'] and not result['go_attempted']:
                writes.append(go_write)
            readable, writable, _ = select.select(reads, writes, [],
                min(.05, max(0, (deadline_ns-time.monotonic_ns())/1e9)))
            # Recheck controller first, including coalesced Ready/EOF delivery.
            if not lease_alive():
                break
            if time.monotonic_ns() >= deadline_ns:
                result['reason'] = 'deadline'; break
            if not process.stdin.closed and process.stdin.fileno() in writable:
                count = os.write(process.stdin.fileno(), worker_source[offset:offset+16384])
                if count <= 0:
                    raise ValueError('source write failed')
                offset += count
                if offset == len(worker_source):
                    process.stdin.close()
            if not result['stdout_eof'] and process.stdout.fileno() in readable:
                receive()
            if go_write in writable and result['ready'] and not result['go_attempted']:
                if not lease_alive():
                    break
                if time.monotonic_ns() >= deadline_ns:
                    result['reason'] = 'deadline'; break
                result['go_attempted'] = True
                if os.write(go_write, b'G'+struct.pack('<Q', deadline_ns)) != 9:
                    raise ValueError('uncertain Go write')
                result['go_sent'] = True
                owned = go_write; go_write = None
                os.close(owned)
    except BaseException as error:
        if result['reason'] != 'output_limit':
            result['reason'] = 'watchdog_error'
        result['error_type'] = type(error).__name__
    finally:
        if process is not None:
            try:
                if process.poll() is None:
                    result['kill_attempted'] = True
                    process.kill()  # Only this unreaped direct child; never a caller-supplied PID.
            except BaseException as error:
                result['cleanup_errors'].append(dict(operation='kill', type=type(error).__name__))
            try:
                result['exit_code'] = process.wait(timeout=2)
            except BaseException as error:
                result['cleanup_errors'].append(dict(operation='reap', type=type(error).__name__))
            # Drain only immediately available bounded bytes after termination/reap.
            try:
                while not result['stdout_eof'] and select.select([process.stdout], [], [], 0)[0]:
                    receive()
            except BaseException as error:
                result['cleanup_errors'].append(dict(operation='drain', type=type(error).__name__))
            for stream in (process.stdin, process.stdout):
                try:
                    stream.close()
                except BaseException as error:
                    result['cleanup_errors'].append(dict(operation='pipe_close', type=type(error).__name__))
        for fd in (go_read, go_write, lease_fd if type(lease_fd) is int and lease_fd >= 3 else None):
            if fd is not None:
                try:
                    os.close(fd)
                except BaseException as error:
                    result['cleanup_errors'].append(dict(operation='descriptor_close', type=type(error).__name__))
        result['output'] = bytes(output)
        result['ok'] = (result['reason'] == 'completed' and result['exit_code'] == 0
                        and result['go_sent'] and result['stdout_eof'] and not result['cleanup_errors'])
    return result


if __name__ == '__main__':
    raise SystemExit('Requires pinned standalone supervisor and disarmed rehearsal; no direct invocation.')
