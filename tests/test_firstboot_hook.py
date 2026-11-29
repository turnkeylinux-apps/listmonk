"""Exercise the real firstboot hook with synthetic credentials."""

import hashlib
import os
import pty
import shlex
import subprocess
import tempfile
import unittest
from pathlib import Path


HOOK = Path(__file__).resolve().parents[1] / 'overlay/usr/lib/inithooks/firstboot.d/40listmonk'


class FirstbootHookTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.config = self.root / 'inithooks.conf'
        defaults = self.root / 'defaults'
        defaults.write_text('INITHOOKS_CONF=' + shlex.quote(str(self.config)) + '\n' +
                            'INITHOOKS_PATH=' + shlex.quote(str(self.root)) + '\n')
        self.hook = self.root / '40listmonk'
        self.hook.write_text(HOOK.read_text().replace('/etc/default/inithooks', str(defaults)))
        bindir = self.root / 'bin'
        bindir.mkdir()
        helper = bindir / 'listmonk-setup'
        helper.write_text('#!/bin/bash\n'
                          'if [[ -t 0 ]]; then tty=yes; else tty=no; fi\n'
                          'IFS= read -r value <&3\n'
                          'printf "%s\\n%s\\n%s\\n" "$tty" "$value" "$*" > "$CAPTURE"\n')
        helper.chmod(0o755)
        self.capture = self.root / 'capture'

    def write_config(self, text, marked=False):
        self.config.write_text(text)
        if marked:
            digest = hashlib.sha256(text.encode()).hexdigest()
            Path(str(self.config) + '.headless-generated.sha256').write_text(digest + '  -\n')

    def run_hook(self, interactive=False):
        env = dict(os.environ, CAPTURE=str(self.capture))
        env.pop('_TURNKEY_INIT', None)
        if interactive:
            env['_TURNKEY_INIT'] = '1'
            master, slave = pty.openpty()
            try:
                return subprocess.run(['bash', str(self.hook)], stdin=slave, env=env,
                                      text=True, capture_output=True, timeout=10)
            finally:
                os.close(master)
                os.close(slave)
        return subprocess.run(['bash', str(self.hook)], stdin=subprocess.DEVNULL,
                              env=env, text=True, capture_output=True, timeout=10)

    def test_unchanged_generated_default_defers_without_calling_helper(self):
        self.write_config('export AUTO_RUN=TRUE APP_DOMAIN=DEFAULT APP_PASS=synthetic\n', marked=True)
        result = self.run_hook()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('first interactive login', result.stdout)
        self.assertFalse(self.capture.exists())

    def test_explicit_complete_preseed_is_applied_without_terminal(self):
        self.write_config('export AUTO_RUN=TRUE APP_DOMAIN=news.example.org '
                          'APP_EMAIL=admin@example.org APP_PASS=synthetic\n')
        result = self.run_hook()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.capture.read_text().splitlines(), [
            'no', 'synthetic', '--pass-fd 3 --domain news.example.org --email admin@example.org'])

    def test_changed_generated_preseed_is_not_silently_deferred(self):
        self.write_config('export AUTO_RUN=TRUE APP_DOMAIN=DEFAULT APP_PASS=synthetic\n', marked=True)
        self.config.write_text('export AUTO_RUN=TRUE APP_DOMAIN=DEFAULT APP_PASS=changed\n')
        result = self.run_hook()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(self.capture.exists())

    def test_interactive_hook_keeps_terminal_on_standard_input(self):
        self.write_config('export APP_DOMAIN=DEFAULT APP_PASS=synthetic\n')
        result = self.run_hook(interactive=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.capture.read_text().splitlines()[0:2], ['yes', 'synthetic'])


if __name__ == '__main__':
    unittest.main()
