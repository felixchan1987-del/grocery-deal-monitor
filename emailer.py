"""Send the digest email via Gmail SMTP using an App Password loaded from .env."""
import os
import smtplib
from email.mime.application import MIMEApplication
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from dotenv import load_dotenv

load_dotenv()

GMAIL_USER = os.environ.get("GMAIL_USER")
GMAIL_APP_PASSWORD = os.environ.get("GMAIL_APP_PASSWORD")
EMAIL_TO = os.environ.get("EMAIL_TO")


def send_digest_email(subject, html_body, attachment_html=None, attachment_filename="full_digest.html"):
    if not (GMAIL_USER and GMAIL_APP_PASSWORD and EMAIL_TO):
        raise RuntimeError(
            "Missing GMAIL_USER / GMAIL_APP_PASSWORD / EMAIL_TO. "
            "Copy .env.example to .env and fill them in."
        )

    msg = MIMEMultipart("mixed")
    msg["Subject"] = subject
    msg["From"] = GMAIL_USER
    msg["To"] = EMAIL_TO

    body_part = MIMEMultipart("alternative")
    body_part.attach(MIMEText(html_body, "html", "utf-8"))
    msg.attach(body_part)

    if attachment_html:
        attachment = MIMEApplication(attachment_html.encode("utf-8"), _subtype="html")
        attachment.add_header("Content-Disposition", "attachment", filename=attachment_filename)
        msg.attach(attachment)

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(GMAIL_USER, GMAIL_APP_PASSWORD)
        server.sendmail(GMAIL_USER, [EMAIL_TO], msg.as_string())
