import ssl
from unittest.mock import MagicMock

from app.core.config import settings
from app.services import email as email_service


def test_smtp_starttls_verifies_server_certificate(monkeypatch):
    smtp = MagicMock()
    smtp.__enter__.return_value = smtp
    monkeypatch.setattr(email_service.smtplib, 'SMTP', lambda *args, **kwargs: smtp)
    monkeypatch.setattr(settings, 'smtp_use_tls', True)
    monkeypatch.setattr(settings, 'smtp_user', None)
    monkeypatch.setattr(settings, 'smtp_password', None)

    email_service.send_password_reset_email(
        'user@example.com',
        'https://app.example.com/reset-password?token=test-token',
    )

    smtp.starttls.assert_called_once()
    context = smtp.starttls.call_args.kwargs['context']
    assert isinstance(context, ssl.SSLContext)
    assert context.verify_mode == ssl.CERT_REQUIRED
    assert context.check_hostname
    smtp.send_message.assert_called_once()
