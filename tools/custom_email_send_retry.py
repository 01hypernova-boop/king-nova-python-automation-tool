"""
Custom tool: email_send_retry
Description: Sends an email with retries in case of failure.
Created by Nova: 2026-04-23 01:50 UTC
"""

import smtplib
from email.message import EmailMessage

MAX_RETRIES = 3
RETRY_DELAY = 5  # seconds

def run(arg: str) -> str:
    try:
        to, subject, body = arg.split('|')
        from_email = 'your-email@example.com'  # Replace with your email
        password = 'your-password'  # Replace with your password or use environment variables for security
        smtp_server = 'smtp.example.com'  # Replace with your SMTP server
        port = 587  # Replace with your SMTP port

        msg = EmailMessage()
        msg.set_content(body)
        msg['Subject'] = subject.strip()
        msg['From'] = from_email
        msg['To'] = to.strip()

        for attempt in range(MAX_RETRIES):
            try:
                with smtplib.SMTP(smtp_server, port) as server:
                    server.starttls()
                    server.login(from_email, password)
                    server.send_message(msg)
                return 'Email sent successfully'
            except Exception as e:
                if attempt < MAX_RETRIES - 1:
                    import time
                    time.sleep(RETRY_DELAY)
                else:
                    return f'Failed to send email after {MAX_RETRIES} attempts. Error: {str(e)}'
    except Exception as e:
        return f'Error processing input: {str(e)}'