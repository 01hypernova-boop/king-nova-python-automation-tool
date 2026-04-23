"""
Custom tool: send_email
Description: Sends an email using SMTP with the provided configuration.
Created by Nova: 2026-04-22 22:02 UTC
"""

def run(arg):
    import smtplib
    from email.mime.text import MIMEText
    import json

    # Parse arguments
    args = json.loads(arg)
    port = args['port']
    smtp_server = args['smtp_server']
    login = args['login']
    password = args['password']
    sender_email = args['sender_email']
    receiver_email = args['receiver_email']
    subject = args['subject']
    text = args['text']

    # Create MIMEText object
    message = MIMEText(text, 'plain')
    message['Subject'] = subject
    message['From'] = sender_email
    message['To'] = receiver_email

    # Send the email
    with smtplib.SMTP(smtp_server, port) as server:
        server.starttls()
        server.login(login, password)
        server.sendmail(sender_email, receiver_email, message.as_string())

    return 'Email sent successfully'