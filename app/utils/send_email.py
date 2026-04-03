import smtplib
import ssl
from email.message import EmailMessage
from settings import Settings
from utils.log import Log


def send_email(to_email, subject, plain_text_content, html_content=None):
    """
    Sends an email using the configured SMTP server.
    
    Args:
        to_email (str): Recipient's email address.
        subject (str): Email subject.
        plain_text_content (str): Plain text version of the email content.
        html_content (str, optional): HTML version of the email content. Defaults to None.
    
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
        mail.set_content(plain_text_content)
        
        if html_content:
            mail.add_alternative(html_content, subtype='html')
        
        mail['Subject'] = subject
        mail['From'] = Settings.SMTP_MAIL
        mail['To'] = to_email
        
        server.send_message(mail)
        server.quit()
        
        Log.success(f'Email sent successfully to {to_email}')
        return True
        
    except smtplib.SMTPAuthenticationError as auth_error:
        Log.error(f'SMTP Authentication Error: {auth_error}')
        return False
    except smtplib.SMTPException as smtp_error:
        Log.error(f'SMTP Error: {smtp_error}')
        return False
    except Exception as general_error:
        Log.error(f'Email sending failed: {general_error}')
        return False
