#!/usr/bin/env python3
"""Alert delivery module - sends notifications via email and webhooks"""

import smtplib
import json
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import requests
from typing import Optional, Dict, Any

def send_email(to_email: str, subject: str, body: str, smtp_config: Optional[Dict] = None) -> bool:
    """Send email alert via SMTP or Gmail (requires app password)"""
    if smtp_config is None:
        smtp_config = {
            'host': 'smtp.gmail.com',
            'port': 587,
            'username': 'your-email@gmail.com',
            'password': 'your-app-password'
        }

    try:
        msg = MIMEMultipart()
        msg['From'] = smtp_config['username']
        msg['To'] = to_email
        msg['Subject'] = subject
        msg.attach(MIMEText(body, 'plain'))

        with smtplib.SMTP(smtp_config['host'], smtp_config['port']) as server:
            server.starttls()
            server.login(smtp_config['username'], smtp_config['password'])
            server.send_message(msg)
        return True
    except Exception as e:
        print(f"Email failed: {e}")
        return False

def send_webhook(webhook_url: str, message: str, title: str = "Site Alert") -> bool:
    """Send webhook notification (Slack, Discord, etc.)"""
    try:
        payload = {
            "text": message,
            "title": title
        }
        requests.post(webhook_url, json=payload, timeout=10)
        return True
    except Exception as e:
        print(f"Webhook failed: {e}")
        return False

def send_alert(channel: str, payload: Dict[str, Any], smtp_config: Optional[Dict] = None) -> bool:
    """Send alert via specified channel"""
    success = False

    if channel == 'email' and 'email' in payload:
        success = send_email(
            to_email=payload['email'],
            subject=payload.get('subject', 'Site Alert'),
            body=payload.get('message', ''),
            smtp_config=smtp_config
        )
    elif channel == 'webhook' and 'webhook' in payload:
        success = send_webhook(
            webhook_url=payload['webhook'],
            message=payload.get('message', ''),
            title=payload.get('title', 'Site Alert')
        )

    return success