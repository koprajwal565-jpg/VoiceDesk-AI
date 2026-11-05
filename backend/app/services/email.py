import ssl
import smtplib
from email.message import EmailMessage

from app.core.config import settings


def send_password_reset_email(email: str, reset_url: str) -> None:
    message = EmailMessage()
    message['Subject'] = 'Reset your VoiceDesk AI password'
    message['From'] = settings.smtp_from_email
    message['To'] = email
    message.set_content(
        'We received a request to reset your VoiceDesk AI password. '
        f'Use this link within {settings.password_reset_expire_minutes} minutes:\n\n{reset_url}\n\n'
        'If you did not request this change, you can ignore this email.'
    )

    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=5) as smtp:
        if settings.smtp_use_tls:
            smtp.starttls(context=ssl.create_default_context())
        if settings.smtp_user and settings.smtp_password:
            smtp.login(settings.smtp_user, settings.smtp_password)
        smtp.send_message(message)
