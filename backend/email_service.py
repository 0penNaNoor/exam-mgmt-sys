import os
import smtplib
import logging
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from config import Config

logger = logging.getLogger(__name__)

SENT_EMAILS = []

def send_email(to_email, subject, html_content, text_content=None, is_testing=False):
    """
    Send an email via Gmail SMTP.
    If in testing mode or credentials are not configured, records to SENT_EMAILS and logs.
    """
    email_record = {
        'to': to_email,
        'subject': subject,
        'html': html_content,
        'text': text_content or ''
    }
    SENT_EMAILS.append(email_record)

    if is_testing or os.getenv('TESTING', 'False').lower() in ['true', '1'] or not Config.MAIL_USERNAME or not Config.MAIL_PASSWORD:
        logger.info(f"[MOCK EMAIL SENT] To: {to_email} | Subject: {subject}")
        return True

    try:
        msg = MIMEMultipart('alternative')
        msg['Subject'] = subject
        msg['From'] = Config.MAIL_DEFAULT_SENDER or Config.MAIL_USERNAME
        msg['To'] = to_email

        if text_content:
            part1 = MIMEText(text_content, 'plain')
            msg.attach(part1)

        part2 = MIMEText(html_content, 'html')
        msg.attach(part2)

        server = smtplib.SMTP(Config.MAIL_SERVER, Config.MAIL_PORT, timeout=15)
        if Config.MAIL_USE_TLS:
            server.starttls()
        server.login(Config.MAIL_USERNAME, Config.MAIL_PASSWORD)
        server.sendmail(msg['From'], [to_email], msg.as_string())
        server.quit()
        logger.info(f"[REAL EMAIL SENT] To: {to_email} | Subject: {subject}")
        return True
    except Exception as e:
        logger.error(f"Failed to send email to {to_email}: {e}")
        return False

def send_examiner_credentials(name, email, password):
    """Notify examiner of newly created account with credentials."""
    subject = "Your Examiner Account - MAD-2 Examination Management Portal"
    html_content = f"""
    <div style="font-family: Arial, sans-serif; max-width: 600px; margin: auto; padding: 20px; border: 1px solid #ddd; border-radius: 8px;">
        <h2 style="color: #0d6efd;">Welcome to Examination Management Portal</h2>
        <p>Dear <strong>{name}</strong>,</p>
        <p>An examiner account has been created for you by the System Administrator.</p>
        <div style="background: #f8f9fa; padding: 15px; border-radius: 6px; margin: 15px 0;">
            <p style="margin: 0;"><strong>Login URL:</strong> <a href="http://127.0.0.1:5000">http://127.0.0.1:5000</a></p>
            <p style="margin: 5px 0 0 0;"><strong>Email:</strong> {email}</p>
            <p style="margin: 5px 0 0 0;"><strong>Temporary Password:</strong> <code style="color: #d63384;">{password}</code></p>
        </div>
        <p>Please log in and create examination availability slots during the scheduled slot creation period.</p>
        <p>Best regards,<br><strong>Examination Control Division</strong></p>
    </div>
    """
    return send_email(email, subject, html_content, f"Welcome {name}. Email: {email}, Password: {password}")

