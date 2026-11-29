#!/usr/bin/python3
"""Read synthetic restored data through the disposable Listmonk app."""
import http.cookiejar
import importlib.machinery
import importlib.util
from pathlib import Path

if not Path('/run/listmonk-disposable-test').is_file():
    raise SystemExit('This test requires a disposable container')

loader = importlib.machinery.SourceFileLoader('campaign_fixture', '/work/tests/campaign-journey.py')
spec = importlib.util.spec_from_loader(loader.name, loader)
fixture = importlib.util.module_from_spec(spec)
loader.exec_module(fixture)
client = fixture.opener(http.cookiejar.CookieJar())
fixture.request(client, '/admin/login')
fixture.request(client, '/admin/login', method='POST', form={
    'username': 'admin', 'password': 'test-password-123', 'next': '/admin',
})
lists = fixture.api(client, 'GET', '/api/lists?per_page=all')
if not any(item.get('name') == 'Synthetic test list' for item in lists.get('results', [])):
    raise RuntimeError('The restored list was not visible through Listmonk')
print('PASS: restored administrator login and list readback')
