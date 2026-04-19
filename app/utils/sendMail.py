import smtplib
import ssl
from email.message import EmailMessage

from settings import Settings
from utils.log import Log


def sendMail(to, subject, text_content, html_content=None):
    """
    Sends an email using the configured SMTP server.

    Args:
        to (str): Recipient email address.
        subject (str): Email subject.
        text_content (str): Plain text content of the email.
        html_content (str, optional): HTML content of the email. Defaults to None.

    Returns:
        bool: True if email was sent successfully, False otherwise.
    """
    try:
        context = ssl.create_default_context()
        server = smtplib.SMTP(Settings.SMTP_SERVER, Settings.SMTP_PORT)
        server.ehlo()
        server.starttls(context=context)
        server.ehlo()
        server.login(Settings.SMTP_MAIL, Settings.SMTP_PASSWORD)

        mail = EmailMessage()
        mail.set_content(text_content)

        if html_content:
            mail.add_alternative(html_content, subtype="html")

        mail["Subject"] = subject
        mail["From"] = Settings.SMTP_MAIL
        mail["To"] = to

        server.send_message(mail)
        server.quit()

        Log.success(f'Email sent successfully to "{to}"')
        return True

    except smtplib.SMTPAuthenticationError as e:
        Log.error(f'SMTP Authentication Error when sending email to "{to}": {e}')
        return False
    except smtplib.SMTPException as e:
        Log.error(f'SMTP Error when sending email to "{to}": {e}')
        return False
    except Exception as e:
        Log.error(f'Unexpected error when sending email to "{to}": {e}')
        return False
