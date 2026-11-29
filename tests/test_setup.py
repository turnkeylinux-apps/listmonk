import importlib.machinery
import importlib.util
import os
import tempfile
import unittest
import sys
import types
from pathlib import Path
from unittest import mock


PATH = Path(__file__).resolve().parents[1] / 'overlay/usr/lib/inithooks/bin/listmonk-setup'
loader = importlib.machinery.SourceFileLoader('listmonk_setup', str(PATH))
spec = importlib.util.spec_from_loader(loader.name, loader)
setup = importlib.util.module_from_spec(spec)
loader.exec_module(setup)


class SetupTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.ready = root / 'ready'
        self.progress = root / 'progress'
        self.patches = [mock.patch.object(setup, 'READY', self.ready),
                        mock.patch.object(setup, 'IN_PROGRESS', self.progress)]
        for item in self.patches:
            item.start()
            self.addCleanup(item.stop)
        self.cache = mock.Mock()
        library = types.ModuleType('libinithooks')
        library.inithooks_cache = self.cache
        modules = mock.patch.dict(sys.modules, {'libinithooks': library})
        modules.start()
        self.addCleanup(modules.stop)

    def test_unexpected_database_is_preserved_and_stays_private(self):
        with mock.patch.object(setup, 'db_exists', side_effect=[True, False]), \
                mock.patch.object(setup, 'psql') as psql:
            with self.assertRaisesRegex(RuntimeError, 'existing Listmonk database'):
                setup.setup('safe-password', 'news.example.org', 'admin@example.org')
        psql.assert_not_called()
        self.assertFalse(self.ready.exists())
        self.assertFalse(self.progress.exists())

    def test_interrupted_final_database_requires_original_password(self):
        self.progress.touch()
        with mock.patch.object(setup, 'db_exists', side_effect=[True, False]), \
                mock.patch.object(setup, 'verify_admin', return_value=False), \
                mock.patch.object(setup.subprocess, 'run') as run:
            with self.assertRaisesRegex(RuntimeError, 'original administrator password'):
                setup.setup('other-password', 'news.example.org', 'admin@example.org')
        self.assertFalse(self.ready.exists())
        self.assertTrue(self.progress.exists())
        run.assert_not_called()

    def test_fresh_install_renames_verified_staging_before_exposure(self):
        commands = []
        with mock.patch.object(setup, 'db_exists', side_effect=[False, False]), \
                mock.patch.object(setup, 'psql', side_effect=lambda db, sql: commands.append((db, sql))), \
                mock.patch.object(setup, 'initial_settings') as settings, \
                mock.patch.object(setup, 'verify_admin', return_value=True), \
                mock.patch.object(setup, 'verify_configuration', return_value=True), \
                mock.patch.object(setup, 'start_service') as start, \
                mock.patch.object(setup.subprocess, 'run') as run:
            setup.setup('safe-password', 'news.example.org', 'admin@example.org')
        self.assertTrue(self.ready.exists())
        self.assertFalse(self.progress.exists())
        self.assertEqual(commands, [('postgres', 'CREATE DATABASE listmonk_setup OWNER listmonk;'),
                                    ('postgres', 'ALTER DATABASE listmonk_setup RENAME TO listmonk;')])
        settings.assert_called_once_with('https://news.example.org', 'admin@example.org')
        first = run.call_args_list[0]
        self.assertNotIn('safe-password', first.args[0])
        self.assertEqual(first.kwargs['env']['LISTMONK_ADMIN_PASSWORD'], 'safe-password')
        for name in ('ROOT_PASS', 'DB_PASS', 'HUB_APIKEY'):
            self.assertNotIn(name, first.kwargs['env'])
        start.assert_called_once_with()
        self.cache.write.assert_any_call('APP_DOMAIN', 'news.example.org')
        self.cache.write.assert_any_call('APP_EMAIL', 'admin@example.org')

    def test_installer_does_not_inherit_provisioning_credentials(self):
        with mock.patch.dict(os.environ, {'ROOT_PASS': 'root-sentinel',
                                          'DB_PASS': 'db-sentinel',
                                          'HUB_APIKEY': 'hub-sentinel'}), \
                mock.patch.object(setup, 'db_exists', side_effect=[False, False]), \
                mock.patch.object(setup, 'psql'), \
                mock.patch.object(setup, 'initial_settings'), \
                mock.patch.object(setup, 'verify_admin', return_value=True), \
                mock.patch.object(setup, 'verify_configuration', return_value=True), \
                mock.patch.object(setup, 'start_service'), \
                mock.patch.object(setup.subprocess, 'run') as run:
            setup.setup('owner-password', 'news.example.org', 'admin@example.org')
        env = run.call_args_list[0].kwargs['env']
        self.assertEqual(env['LISTMONK_ADMIN_PASSWORD'], 'owner-password')
        self.assertEqual(env['LISTMONK_db__database'], 'listmonk_setup')
        self.assertTrue({'ROOT_PASS', 'DB_PASS', 'HUB_APIKEY'}.isdisjoint(env))

    def test_psql_does_not_inherit_provisioning_credentials(self):
        with mock.patch.dict(os.environ, {'ROOT_PASS': 'root-sentinel',
                                          'DB_PASS': 'db-sentinel',
                                          'HUB_APIKEY': 'hub-sentinel'}), \
                mock.patch.object(setup.subprocess, 'run') as run:
            run.return_value.stdout = '1\n'
            self.assertEqual(setup.psql('postgres', 'SELECT 1;'), '1')
        env = run.call_args.kwargs['env']
        self.assertEqual((env['USER'], env['HOME']), ('postgres', '/var/lib/postgresql'))
        self.assertTrue({'ROOT_PASS', 'DB_PASS', 'HUB_APIKEY'}.isdisjoint(env))

    def test_complete_preseed_uses_password_fd_without_terminal(self):
        reader, writer = os.pipe()
        os.write(writer, b'owner-password\n')
        os.close(writer)
        with mock.patch.object(sys, 'argv', ['listmonk-setup', '--pass-fd', str(reader),
                '--domain', 'news.example.org', '--email', 'admin@example.org']), \
                mock.patch.object(sys.stdin, 'isatty', return_value=False), \
                mock.patch.object(setup, 'setup') as invoke:
            setup.main()
        invoke.assert_called_once_with('owner-password', 'news.example.org', 'admin@example.org')

    def test_missing_preseed_without_terminal_fails_without_dialog(self):
        with mock.patch.object(sys, 'argv', ['listmonk-setup', '--domain', 'DEFAULT']), \
                mock.patch.object(sys.stdin, 'isatty', return_value=False), \
                mock.patch.object(setup, 'setup') as invoke:
            with self.assertRaises(SystemExit) as stopped:
                setup.main()
        self.assertEqual(stopped.exception.code, 1)
        invoke.assert_not_called()

    def test_interactive_address_and_email_prompt_with_password_fd(self):
        reader, writer = os.pipe()
        os.write(writer, b'owner-password\n')
        os.close(writer)
        dialog = mock.Mock()
        dialog.get_input.return_value = 'news.example.org'
        dialog.get_email.return_value = 'admin@example.org'
        module = types.ModuleType('libinithooks.dialog_wrapper')
        module.Dialog = mock.Mock(return_value=dialog)
        with mock.patch.dict(sys.modules, {'libinithooks.dialog_wrapper': module}), \
                mock.patch.object(sys, 'argv', ['listmonk-setup', '--pass-fd', str(reader),
                                               '--domain', 'DEFAULT']), \
                mock.patch.object(sys.stdin, 'isatty', return_value=True), \
                mock.patch.object(setup, 'setup') as invoke:
            setup.main()
        invoke.assert_called_once_with('owner-password', 'news.example.org', 'admin@example.org')

    def test_failed_start_retries_without_reinstalling(self):
        with mock.patch.object(setup, 'db_exists', side_effect=[False, False]) as exists, \
                mock.patch.object(setup, 'psql') as psql, \
                mock.patch.object(setup, 'initial_settings'), \
                mock.patch.object(setup, 'verify_admin', return_value=True), \
                mock.patch.object(setup, 'verify_configuration', return_value=True), \
                mock.patch.object(setup.subprocess, 'run'), \
                mock.patch.object(setup, 'start_service', side_effect=[RuntimeError('failed'), None]) as start:
            with self.assertRaisesRegex(RuntimeError, 'failed'):
                setup.setup('safe-password', 'news.example.org', 'admin@example.org')
            self.assertTrue(self.ready.exists())
            self.assertFalse(self.progress.exists())
            setup.setup('', '', '')
        self.assertEqual(start.call_count, 2)
        self.assertEqual(exists.call_count, 2)
        self.assertEqual(psql.call_count, 2)

    def test_cache_failure_keeps_public_gate_closed(self):
        self.cache.write.side_effect = OSError('cache unavailable')
        with mock.patch.object(setup, 'db_exists', side_effect=[False, False]), \
                mock.patch.object(setup, 'psql'), \
                mock.patch.object(setup, 'initial_settings'), \
                mock.patch.object(setup, 'verify_admin', return_value=True), \
                mock.patch.object(setup, 'verify_configuration', return_value=True), \
                mock.patch.object(setup, 'start_service') as start, \
                mock.patch.object(setup.subprocess, 'run'):
            with self.assertRaises(OSError):
                setup.setup('safe-password', 'news.example.org', 'admin@example.org')
        self.assertFalse(self.ready.exists())
        self.assertTrue(self.progress.exists())
        start.assert_not_called()

    def test_interrupted_final_database_requires_original_address(self):
        self.progress.touch()
        with mock.patch.object(setup, 'db_exists', side_effect=[True, False]), \
                mock.patch.object(setup, 'verify_admin', return_value=True), \
                mock.patch.object(setup, 'verify_configuration', return_value=False), \
                mock.patch.object(setup.subprocess, 'run') as run:
            with self.assertRaisesRegex(RuntimeError, 'original address and email'):
                setup.setup('safe-password', 'other.example.org', 'admin@example.org')
        self.assertFalse(self.ready.exists())
        self.assertTrue(self.progress.exists())
        run.assert_not_called()

    def test_install_failure_never_exposes_service(self):
        with mock.patch.object(setup, 'db_exists', side_effect=[False, False]), \
                mock.patch.object(setup, 'psql'), \
                mock.patch.object(setup.subprocess, 'run', side_effect=OSError('failure')):
            with self.assertRaises(OSError):
                setup.setup('safe-password', 'news.example.org', 'admin@example.org')
        self.assertFalse(self.ready.exists())
        self.assertTrue(self.progress.exists())

    def test_host_rejects_urls_and_supports_ip_literals(self):
        self.assertEqual(setup.host_url('192.0.2.1'), 'https://192.0.2.1')
        self.assertEqual(setup.host_url('2001:db8::1'), 'https://[2001:db8::1]')
        for host in ('https://example.org', 'example.org/path', 'user@example.org'):
            with self.subTest(host=host), self.assertRaises(ValueError):
                setup.host_url(host)

    def test_password_matches_login_and_database_limits(self):
        for password in (' leading space', 'trailing space ', 'x' * 73):
            with self.subTest(password_length=len(password)), \
                    mock.patch.object(setup, 'db_exists') as exists, \
                    self.assertRaises(ValueError):
                setup.setup(password, 'news.example.org', 'admin@example.org')
            exists.assert_not_called()
            self.assertFalse(self.ready.exists())


if __name__ == '__main__':
    unittest.main()
