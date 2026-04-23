"""
Custom tool: send_partnership_email
Description: Sends a partnership email to a specified recipient.
Created by Nova: 2026-04-22 21:54 UTC
"""

import smtplib
from email.message import EmailMessage

def run(arg: str) -> str:
    try:
        # Parse the argument string
        parts = arg.split(' | ')
        priority, task_description, recipient, subject, body = parts
        
        # Set up the SMTP server and login credentials
        smtp_server = 'smtp.example.com'
        smtp_port = 587
        sender_email = 'your-email@example.com'
        sender_password = 'your-password'
        
        # Create the email message
        msg = EmailMessage()
        msg.set_content(body)
        msg['Subject'] = subject
        msg['From'] = sender_email
        msg['To'] = recipient
        
        # Send the email
        with smtplib.SMTP(smtp_server, smtp_port) as server:
            server.starttls()
            server.login(sender_email, sender_password)
            server.send_message(msg)
        
        return 'Email sent successfully.'
    except Exception as e:
        return f'Error: {str(e)}'