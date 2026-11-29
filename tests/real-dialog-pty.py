#!/usr/bin/python3
"""Exercise the firstboot hook and actual dialog frontend in a disposable guest.

The database operation is stubbed; this test checks terminal and password-fd
handling, not Listmonk installation or a complete user journey.
"""

import errno
import fcntl
import json
import os
from pathlib import Path
import pty
import select
import shlex
import signal
import struct
import tempfile
import termios
import time


ROOT = Path(__file__).resolve().parents[1]
HOOK = ROOT / 'overlay/usr/lib/inithooks/firstboot.d/40listmonk'
HELPER = ROOT / 'overlay/usr/lib/inithooks/bin/listmonk-setup'
PASSWORD = 'Synthetic-Owner-642!'
ADDRESS = 'news.example.test'
EMAIL = 'admin@example.test'


def main():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / 'bin').mkdir()
        (root / 'defaults').write_text(
            'INITHOOKS_CONF=' + shlex.quote(str(root / 'config')) + '\n' +
            'INITHOOKS_PATH=' + shlex.quote(str(root)) + '\n')
        hook = root / 'hook'
        hook.write_text(HOOK.read_text().replace('/etc/default/inithooks', str(root / 'defaults')))
        driver = root / 'bin/listmonk-setup'
        driver.write_text('''#!/usr/bin/python3
import importlib.machinery, importlib.util, json, os, sys
from pathlib import Path
from libinithooks import onboarding
onboarding.email_default = lambda value: value
onboarding.observe = lambda *args, **kwargs: None
loader = importlib.machinery.SourceFileLoader('listmonk_setup_pty', os.environ['REAL_HELPER'])
spec = importlib.util.spec_from_loader(loader.name, loader)
module = importlib.util.module_from_spec(spec)
loader.exec_module(module)
module.READY = Path(os.environ['NO_READY'])
def capture(password, domain, email):
    Path(os.environ['RESULT']).write_text(json.dumps({
        'password_matches': password == os.environ['EXPECTED_PASSWORD'],
        'domain': domain, 'email': email, 'stdin_is_tty': sys.stdin.isatty()}))
module.setup = capture
module.main()
''')
        driver.chmod(0o755)
        env = dict(os.environ, TERM='xterm', _TURNKEY_INIT='1', REAL_HELPER=str(HELPER),
                   NO_READY=str(root / 'not-ready'), RESULT=str(root / 'result'),
                   EXPECTED_PASSWORD=PASSWORD)
        pid, master = pty.fork()
        if pid == 0:
            os.execve('/bin/bash', ['/bin/bash', str(hook)], env)
        fcntl.ioctl(master, termios.TIOCSWINSZ, struct.pack('HHHH', 35, 120, 0, 0))
        expected = [(b'Enter the password', PASSWORD),
                    (b'Confirm password', PASSWORD),
                    (b'Enter the hostname', ADDRESS),
                    (b'Enter the administrator email', EMAIL)]
        buffer = b''
        index = 0
        deadline = time.monotonic() + 30
        status = None
        try:
            while time.monotonic() < deadline:
                ready, _, _ = select.select([master], [], [], 0.2)
                if ready:
                    try:
                        data = os.read(master, 65536)
                    except OSError as error:
                        if error.errno != errno.EIO:
                            raise
                        data = b''
                    buffer += data
                    if index < len(expected) and expected[index][0] in buffer:
                        os.write(master, expected[index][1].encode() + b'\n')
                        index += 1
                        buffer = b''
                finished, result = os.waitpid(pid, os.WNOHANG)
                if finished:
                    status = result
                    break
            if status is None:
                os.kill(pid, signal.SIGKILL)
                os.waitpid(pid, 0)
                raise AssertionError(f'dialog timed out at prompt {index + 1}')
        finally:
            os.close(master)
        if not os.WIFEXITED(status) or os.WEXITSTATUS(status) != 0:
            raise AssertionError(f'dialog failed after {index} prompts')
        observed = json.loads((root / 'result').read_text())
        assert index == 4 and observed == {'password_matches': True, 'domain': ADDRESS,
                                          'email': EMAIL, 'stdin_is_tty': True}, observed
        print('REAL_DIALOG_PASSWORD_CONFIRM_ADDRESS_EMAIL_PTY=PASS')


if __name__ == '__main__':
    main()
