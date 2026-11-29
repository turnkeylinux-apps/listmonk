#!/usr/bin/python3
"""Exercise Listmonk in a disposable container with a local-only mail sink."""

import email
import html
import http.cookiejar
import json
import os
import queue
import re
import ssl
import urllib.parse
import urllib.request
from email import policy
from pathlib import Path

from aiosmtpd.controller import Controller

if not Path('/run/listmonk-disposable-test').is_file():
    raise SystemExit('This test requires a disposable container')

ADDRESS = 'sink@example.invalid'
ORIGIN = 'https://lists.example.org'
BASE = 'https://127.0.0.1'
messages = queue.Queue()


class Sink:
    async def handle_RCPT(self, server, session, envelope, address, options):
        if address.lower() != ADDRESS:
            return '550 Only the synthetic recipient is accepted'
        envelope.rcpt_tos.append(address)
        return '250 Accepted'

    async def handle_DATA(self, server, session, envelope):
        messages.put(envelope.original_content)
        return '250 Stored in local test sink'


class LocalRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        target = urllib.parse.urlsplit(newurl)
        if target.hostname == 'lists.example.org' and target.scheme == 'https':
            newurl = BASE + urllib.parse.urlunsplit(('', '', target.path, target.query, target.fragment))
        elif target.hostname != '127.0.0.1' or target.scheme != 'https':
            raise RuntimeError('Refusing redirect outside the local fixture')
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def opener(cookies):
    # The test's certificate is self-signed; no outside network is used.
    return urllib.request.build_opener(
        urllib.request.ProxyHandler({}),
        urllib.request.HTTPSHandler(context=ssl._create_unverified_context()),
        LocalRedirect(),
        urllib.request.HTTPCookieProcessor(cookies))


def request(client, path, *, method='GET', payload=None, form=None):
    headers = {'Host': 'lists.example.org', 'Origin': ORIGIN}
    data = None
    if payload is not None:
        headers['Content-Type'] = 'application/json'
        data = json.dumps(payload).encode()
    elif form is not None:
        headers['Content-Type'] = 'application/x-www-form-urlencoded'
        data = urllib.parse.urlencode(form).encode()
    req = urllib.request.Request(BASE + path, data=data, method=method, headers=headers)
    with client.open(req, timeout=10) as response:
        return response.read()


def api(client, method, path, payload=None):
    response = json.loads(request(client, path, method=method, payload=payload))
    return response['data']


def run():
    sink_port = int(os.environ.get('LISTMONK_TEST_SINK_PORT', '25'))
    if sink_port not in (25, 2525):
        raise RuntimeError('Unsupported local test sink port')
    controller = Controller(Sink(), hostname='127.0.0.1', port=sink_port)
    controller.start()
    try:
        admin = opener(http.cookiejar.CookieJar())
        request(admin, '/admin/login')
        request(admin, '/admin/login', method='POST', form={
            'username': 'admin', 'password': 'test-password-123', 'next': '/admin',
        })
        # The authenticated API call confirms the session, not just the login page.
        api(admin, 'GET', '/api/lists?per_page=all')
        mailing_list = api(admin, 'POST', '/api/lists', {
            'name': 'Synthetic test list', 'type': 'private', 'optin': 'single',
            'tags': [], 'description': 'Local test recipient only',
        })
        subscriber = api(admin, 'POST', '/api/subscribers', {
            'email': ADDRESS, 'name': 'Test Reader', 'status': 'enabled',
            'lists': [mailing_list['id']], 'preconfirm_subscriptions': True,
        })
        campaign = api(admin, 'POST', '/api/campaigns', {
            'name': 'Synthetic test campaign', 'subject': 'Listmonk local test',
            'lists': [mailing_list['id']], 'type': 'regular', 'content_type': 'html',
            'body': '<p>Hello {{ .Subscriber.Name }}</p><a href="{{ UnsubscribeURL }}">Unsubscribe</a>',
            'from_email': 'admin@example.org', 'messenger': 'email', 'template_id': 1,
            'tags': [],
        })
        preview = request(admin, '/api/campaigns/%d/preview' % campaign['id'])
        if b'Hello' not in preview:
            raise RuntimeError('Campaign preview did not contain the message')
        api(admin, 'PUT', '/api/campaigns/%d/status' % campaign['id'], {'status': 'running'})
        try:
            raw = messages.get(timeout=90)
        except queue.Empty as exc:
            raise RuntimeError('The local SMTP sink did not receive the campaign') from exc
        message = email.message_from_bytes(raw, policy=policy.default)
        if message['Subject'] != 'Listmonk local test':
            raise RuntimeError('The received message had an unexpected subject')
        body = message.get_body(preferencelist=('html', 'plain'))
        if body is None or 'Hello Test Reader' not in body.get_content():
            raise RuntimeError('The received message did not contain the personalized content')
        links = re.findall(r'https://lists\.example\.org/subscription/[^\s<>"\']+',
                           html.unescape(body.get_content()))
        if not links:
            links = re.findall(r'https://lists\.example\.org/subscription/[^\s<>"\']+',
                               str(message.get('List-Unsubscribe', '')))
        if not links:
            raise RuntimeError('The received message did not contain an unsubscribe link')
        link = urllib.parse.urlsplit(links[0])
        path = link.path + ('?' + link.query if link.query else '')
        public = opener(http.cookiejar.CookieJar())
        request(public, path)
        request(public, path, method='POST', form={})
        state = api(admin, 'GET', '/api/subscribers/%d' % subscriber['id'])
        subscriptions = state.get('lists', [])
        if not any(item.get('id') == mailing_list['id'] and
                   item.get('subscription_status') == 'unsubscribed' for item in subscriptions):
            raise RuntimeError('The subscriber did not become unsubscribed')
        print('PASS: admin login, list, subscriber, preview, local-sink receipt and unsubscribe')
    finally:
        controller.stop()


if __name__ == '__main__':
    run()
