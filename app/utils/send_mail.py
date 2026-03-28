import smtplib
import ssl
from email.message import EmailMessage
from settings import Settings
from utils.log import Log


def send_email(to_email, subject, plain_content, html_content=None):
    """
    通用邮件发送函数，包含错误处理

    参数:
        to_email (str): 收件人邮箱地址
        subject (str): 邮件主题
        plain_content (str): 纯文本邮件内容
        html_content (str, optional): HTML格式邮件内容，默认为None

    返回:
        bool: 邮件发送成功返回True，失败返回False
    """
    try:
        context = ssl.create_default_context()
        server = smtplib.SMTP(Settings.SMTP_SERVER, Settings.SMTP_PORT)
        server.ehlo()
        server.starttls(context=context)
        server.ehlo()
        server.login(Settings.SMTP_MAIL, Settings.SMTP_PASSWORD)

        mail = EmailMessage()
        mail.set_content(plain_content)
        
        if html_content:
            mail.add_alternative(html_content, subtype="html")
        
        mail["Subject"] = subject
        mail["From"] = Settings.SMTP_MAIL
        mail["To"] = to_email

        server.send_message(mail)
        server.quit()
        
        Log.success(f"邮件成功发送至: {to_email}")
        return True
    
    except smtplib.SMTPAuthenticationError:
        Log.error(f"SMTP认证错误: 无法连接到邮件服务器，邮箱配置无效")
        return False
    except smtplib.SMTPException as e:
        Log.error(f"SMTP错误: {str(e)}")
        return False
    except Exception as e:
        Log.error(f"发送邮件时发生未知错误: {str(e)}")
        return False
