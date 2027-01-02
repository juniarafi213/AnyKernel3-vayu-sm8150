#!/usr/bin/env python3
"""Send an AnyKernel ZIP, or discover chat IDs without printing message bodies."""
import argparse
import getpass
import hashlib
import io
import json
import os
from pathlib import Path
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
import uuid


def request(token, method, data=None, content_type=None):
    if not re.fullmatch(r'[0-9]+:[A-Za-z0-9_-]+', token):
        raise RuntimeError('Invalid bot token format')
    headers = {'Content-Type': content_type} if content_type else {}
    req = urllib.request.Request(f'https://api.telegram.org/bot{token}/{method}', data=data, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=180) as response:
            result = json.load(response)
    except urllib.error.HTTPError as error:
        raise RuntimeError(f'Telegram HTTP {error.code}; check bot token, group ID and document permissions') from None
    except (urllib.error.URLError, TimeoutError):
        raise RuntimeError('Telegram network request failed; ZIP remains available in Actions artifacts') from None
    except (ValueError, OSError):
        raise RuntimeError('Telegram returned an invalid response') from None
    if not isinstance(result, dict) or not result.get('ok'):
        raise RuntimeError('Telegram rejected the request; check bot token, group ID and document permissions')
    return result.get('result')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['send', 'chat-id'])
    parser.add_argument('--package-dir', type=Path)
    args = parser.parse_args()
    token = os.environ.get('TELEGRAM_BOT_TOKEN', '').strip()
    if args.action == 'chat-id':
        token = token or getpass.getpass('Bot token (hidden): ').strip()
        if not token:
            raise RuntimeError('Bot token is required')
        webhook = request(token, 'getWebhookInfo')
        if webhook.get('url'):
            raise RuntimeError('Webhook is active. Read chat.id from your existing bot handler; webhook was left unchanged')
        updates = request(token, 'getUpdates', urllib.parse.urlencode({'timeout': 0, 'limit': 100}).encode())
        groups = set()
        for update in updates:
            for key in ('message', 'edited_message', 'my_chat_member'):
                event = update.get(key, {})
                chat = event.get('chat', {})
                if chat.get('type') in ('group', 'supergroup'):
                    groups.add((str(chat['id']), str(event.get('message_thread_id', ''))))
        for chat_id, topic in sorted(groups):
            print(f'TELEGRAM_CHAT_ID={chat_id}' + (f' TELEGRAM_MESSAGE_THREAD_ID={topic}' if topic else ''))
        if not groups:
            print('No group update found. Send /build@your_bot_username in your group, then retry.')
        return 0
    chat_id = os.environ.get('TELEGRAM_CHAT_ID', '').strip()
    topic = os.environ.get('TELEGRAM_MESSAGE_THREAD_ID', '').strip()
    if not token or not chat_id:
        print('::notice::Telegram skipped: set TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID repository secrets')
        return 0
    if not args.package_dir:
        parser.error('--package-dir is required for send')
    packages = sorted(args.package_dir.glob('*.zip'))
    if len(packages) != 1:
        raise RuntimeError('Expected exactly one AnyKernel ZIP')
    package = packages[0]
    if package.stat().st_size > 50_000_000:
        raise RuntimeError('ZIP exceeds Telegram cloud upload limit; download it from Actions artifacts')
    digest = hashlib.sha256(package.read_bytes()).hexdigest()
    caption = (f'E404 scheduler test - vayu/bhima\n{package.name}\nSHA256: {digest}\n'
               f'{os.environ.get("BUILD_RUN_URL", "")}\nBoot and gaming tests pending.')
    fields = {'chat_id': chat_id, 'caption': caption}
    if topic:
        if not topic.isdigit() or int(topic) < 1:
            raise RuntimeError('TELEGRAM_MESSAGE_THREAD_ID must be a positive integer')
        fields['message_thread_id'] = topic
    boundary = 'AnyKernel' + uuid.uuid4().hex
    body = io.BytesIO()
    for name, value in fields.items():
        body.write(f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode())
    body.write((f'--{boundary}\r\nContent-Disposition: form-data; name="document"; '
                f'filename="{package.name}"\r\nContent-Type: application/zip\r\n\r\n').encode())
    body.write(package.read_bytes())
    body.write(f'\r\n--{boundary}--\r\n'.encode())
    request(token, 'sendDocument', body.getvalue(), f'multipart/form-data; boundary={boundary}')
    print('AnyKernel ZIP delivered to configured Telegram group.')
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (RuntimeError, OSError) as error:
        print(f'::error::{error}', file=sys.stderr)
        sys.exit(1)
