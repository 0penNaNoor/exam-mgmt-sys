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

def send_daily_reminder(student_name, student_email, exam_name, exam_date, start_time, end_time, examiner_name, instructions, meeting_link=None):
    """Send examination reminder to student."""
    subject = f"Reminder: Upcoming Examination - {exam_name}"
    meeting_info = f"<p><strong>Meeting / Room Link:</strong> <a href='{meeting_link}'>{meeting_link}</a></p>" if meeting_link else ""
    html_content = f"""
    <div style="font-family: Arial, sans-serif; max-width: 600px; margin: auto; padding: 20px; border: 1px solid #ddd; border-radius: 8px;">
        <h2 style="color: #198754;">Upcoming Examination Reminder</h2>
        <p>Dear <strong>{student_name}</strong>,</p>
        <p>This is a reminder for your upcoming examination slot:</p>
        <table style="width: 100%; border-collapse: collapse; margin: 15px 0;">
            <tr><td style="padding: 6px; font-weight: bold; width: 35%;">Examination:</td><td style="padding: 6px;">{exam_name}</td></tr>
            <tr><td style="padding: 6px; font-weight: bold;">Date & Time:</td><td style="padding: 6px;">{exam_date} from {start_time} to {end_time}</td></tr>
            <tr><td style="padding: 6px; font-weight: bold;">Assigned Examiner:</td><td style="padding: 6px;">{examiner_name}</td></tr>
            {f"<tr><td style='padding: 6px; font-weight: bold;'>Meeting Link:</td><td style='padding: 6px;'><a href='{meeting_link}'>{meeting_link}</a></td></tr>" if meeting_link else ""}
        </table>
        <div style="background: #fff3cd; padding: 12px; border-left: 4px solid #ffc107; margin: 15px 0;">
            <strong>Instructions:</strong><br>
            {instructions or 'Please be ready 10 minutes prior to your scheduled time with valid student identification.'}
        </div>
        <p>Best regards,<br><strong>Examination Management Team</strong></p>
    </div>
    """
    return send_email(student_email, subject, html_content)

def send_monthly_report_email(admin_email, report_html):
    """Send monthly HTML examination report to admin."""
    subject = "Monthly Examination Performance Report - Examination Management Portal"
    return send_email(admin_email, subject, report_html)
