#!/usr/bin/env python3
"""Site Alert Tool - Monitors sites and sends alerts on failure"""

import yaml
import requests
import socket
import ssl
from datetime import datetime
from urllib.parse import urlparse
from typing import Dict, Any, Optional
from alert import send_alert
import os

def load_config(config_path: str = "sites.yaml") -> Dict[str, Any]:
    """Load sites configuration"""
    with open(config_path, 'r') as f:
        return yaml.safe_load(f)

def check_ssl_cert(hostname: str, timeout: int = 10) -> Optional[str]:
    """Check SSL certificate validity, return error message if invalid"""
    try:
        context = ssl.create_default_context()
        with socket.create_connection((hostname, 443), timeout=timeout) as sock:
            with context.wrap_socket(sock, server_hostname=hostname) as ssock:
                cert = ssock.getpeercert()
                # Check expiry (simplified - actual date check)
                return None
    except ssl.SSLCertVerificationError as e:
        return f"SSL certificate error: {e}"
    except Exception as e:
        return f"SSL check failed: {e}"

def check_site(url: str, timeout: int = 10) -> Dict[str, Any]:
    """Check if site is up, return status and failure reason"""
    result = {
        'url': url,
        'status': 'up',
        'reason': None,
        'timestamp': datetime.now().isoformat()
    }

    try:
        response = requests.get(url, timeout=timeout, allow_redirects=True, verify=True)

        if response.status_code >= 500:
            result['status'] = 'down'
            result['reason'] = f"Server error: HTTP {response.status_code}"
        elif response.status_code >= 400:
            result['status'] = 'down'
            result['reason'] = f"Client error: HTTP {response.status_code}"
        elif response.status_code == 0:
            result['status'] = 'down'
            result['reason'] = "Connection failed"

    except requests.exceptions.Timeout:
        result['status'] = 'down'
        result['reason'] = "Request timeout"
    except requests.exceptions.ConnectionError as e:
        result['status'] = 'down'
        result['reason'] = "Connection refused"
    except requests.exceptions.SSLError as e:
        result['status'] = 'down'
        result['reason'] = f"SSL error: {str(e)[:100]}"
    except requests.exceptions.RequestException as e:
        result['status'] = 'down'
        result['reason'] = str(e)[:100]

    return result

def check_dns(domain: str) -> bool:
    """Check if domain resolves"""
    try:
        socket.gethostbyname(domain)
        return True
    except socket.gaierror:
        return False

def check_all_sites(config: Dict[str, Any]) -> list:
    """Check all configured sites"""
    results = []
    timeout = int(config.get('alerts', {}).get('timeout', '10s').replace('s', ''))
    retries = config.get('alerts', {}).get('retries', 2)

    for site in config.get('sites', []):
        name = site['name']
        url = site['url']

        # Parse domain for DNS check
        parsed = urlparse(url)
        domain = parsed.netloc.split(':')[0]

        # DNS check
        if not check_dns(domain):
            results.append({
                'name': name,
                'url': url,
                'status': 'down',
                'reason': 'DNS resolution failed',
                'timestamp': datetime.now().isoformat()
            })
            continue

        # HTTP check
        result = check_site(url, timeout=timeout)
        result['name'] = name
        results.append(result)

    return results

def send_alerts(results: list, config: Dict[str, Any]) -> None:
    """Send alerts for down sites"""
    # Get SMTP config from environment variables
    smtp_config = {
        "host": os.environ.get("SMTP_HOST", "smtp.gmail.com"),
        "port": int(os.environ.get("SMTP_PORT", "587")),
        "username": os.environ.get("EMAIL_USER", ""),
        "password": os.environ.get("EMAIL_PASS", "")
    }

    for result in results:
        if result['status'] == 'down':
            site_info = next((s for s in config.get('sites', []) if s['name'] == result['name']), None)
            if not site_info:
                continue

            channels = site_info.get('alert_channels', {})

            # Email alert
            if 'email' in channels:
                email_payload = {
                    'email': channels['email'],
                    'subject': f"⚠️ {result['name']} is DOWN",
                    'message': f"""Site: {result['name']}
URL: {result['url']}
Status: {result['status']}
Reason: {result['reason']}
Time: {result['timestamp']}
"""
                }
                send_alert('email', email_payload, smtp_config)

            # Webhook alert
            if 'webhook' in channels:
                webhook_payload = {
                    'webhook': channels['webhook'],
                    'title': f"Site Alert: {result['name']} DOWN",
                    'message': f"**{result['name']}** is down\n🔗 {result['url']}\n❌ {result['reason']}\n⏰ {result['timestamp']}"
                }
                send_alert('webhook', webhook_payload)

def main():
    """Main entry point"""
    try:
        config = load_config()
        results = check_all_sites(config)
        send_alerts(results, config)

        # Print results
        for r in results:
            status = "[OK]" if r['status'] == 'up' else "[DOWN]"
            print(f"{status} {r['name']}: {r['status']}")
            if r['reason']:
                print(f"     {r['reason']}")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    main()