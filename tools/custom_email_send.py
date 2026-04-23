"""
Custom tool: email_send
Description: Sends an email using the smtplib from Python's standard library.
Created by Nova: 2026-04-23 02:38 UTC
"""

import smtplib
from email.message import EmailMessage

def run(arg: str) -> str:
    try:
        # Parse the argument string into components
        to_email, subject, body = arg.split(' | ')
        
        # Create the email message
        msg = EmailMessage()
        msg.set_content(body)
        msg['Subject'] = subject
        msg['From'] = 'your-email@example.com'
        msg['To'] = to_email
        
        # Send the email using SMTP
        with smtplib.SMTP('smtp.example.com', 587) as server:
            server.starttls()
            server.login('your-email@example.com', 'your-password')
            server.send_message(msg)
        
        return 'Email sent successfully.'
    except Exception as e:
        return f'Failed to send email: {str(e)}'