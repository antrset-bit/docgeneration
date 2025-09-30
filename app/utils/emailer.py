import os, aiosmtplib
from email.message import EmailMessage

SMTP_HOST = os.environ.get('SMTP_HOST', '')
SMTP_PORT = int(os.environ.get('SMTP_PORT', '587'))
SMTP_USER = os.environ.get('SMTP_USER', '')
SMTP_PASS = os.environ.get('SMTP_PASS', '')
SMTP_FROM = os.environ.get('SMTP_FROM', SMTP_USER or 'noreply@example.com')

async def send_mail(to_addrs, subject, html, attachments=None):
    if isinstance(to_addrs, str): to_addrs = [to_addrs]
    msg = EmailMessage()
    msg['From'] = SMTP_FROM
    msg['To'] = ', '.join(to_addrs)
    msg['Subject'] = subject
    msg.set_content('HTML only')
    msg.add_alternative(html, subtype='html')
    for att in attachments or []:
        data, filename, mimetype = att['data'], att['filename'], att.get('mimetype', 'application/octet-stream')
        maintype, _, subtype = mimetype.partition('/')
        msg.add_attachment(data, maintype=maintype, subtype=subtype, filename=filename)
    if not SMTP_HOST:
        raise RuntimeError('SMTP_HOST not configured')
    await aiosmtplib.send(msg, hostname=SMTP_HOST, port=SMTP_PORT, start_tls=True, username=SMTP_USER, password=SMTP_PASS)
