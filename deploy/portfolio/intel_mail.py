"""Email delivery for institutional trial sign-in. Configuration is server-only."""
import hashlib
import hmac
import os
import re
import smtplib
import ssl
from email.message import EmailMessage


def address(value):
    if not isinstance(value, str) or len(value) > 160:
        raise ValueError('email')
    value = value.strip().lower()
    if not re.fullmatch(r"[a-z0-9][a-z0-9.!#$%&'*+/=?^_{}|~-]*@[a-z0-9-]+(?:\.[a-z0-9-]+)+", value):
        raise ValueError('email')
    return value


def configured():
    return (len(os.environ.get('INTEL_OTP_KEY', '')) >= 32
            and all(os.environ.get('INTEL_SMTP_' + key) for key in ('HOST', 'USER', 'PASSWORD')))


def verifier(challenge, code):
    return hmac.new(os.environ['INTEL_OTP_KEY'].encode(), f'{challenge}:{code}'.encode(),
                    hashlib.sha256).hexdigest()


def send_code(recipient, code):
    sender = address(os.environ['INTEL_SMTP_USER'])
    message = EmailMessage()
    message['From'] = sender
    message['To'] = recipient
    message['Subject'] = '情报引擎试用登录验证码'
    message.set_content(f'你的情报引擎验证码为 {code}，10 分钟内有效，只能使用一次。\n'
                        '如非本人操作，可忽略这封邮件。请勿转发验证码。')
    with smtplib.SMTP_SSL(os.environ['INTEL_SMTP_HOST'], 465, timeout=5,
                          context=ssl.create_default_context()) as client:
        client.login(sender, os.environ['INTEL_SMTP_PASSWORD'])
        client.send_message(message)
