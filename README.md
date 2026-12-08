# Site Alert Tool

Plug-and-forget site monitoring. Detects if sites are down with reason.

## Quick Setup (2 min)

```bash
cd /path/to/site-alert-tool
pip install -r requirements.txt

# Edit sites.yaml - add your sites and alert channels
nano sites.yaml

# Test
python monitor.py
```

## Alert Configuration

Edit `sites.yaml`:

```yaml
sites:
  - name: "My Site"
    url: "https://example.com"
    alert_channels:
      email: "you@domain.com"
      webhook: "https://hooks.slack.com/services/..."

alerts:
  frequency: "2m"
  timeout: "10s"
  retries: 2
```

## GitHub Actions Deployment (Recommended)

Add `.github/workflows/monitor.yml`:

```yaml
name: Site Monitor
on:
  schedule:
    - cron: '*/2 * * * *'  # Every 2 minutes
  workflow_dispatch:

jobs:
  monitor:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: '3.11'
      - run: pip install -r requirements.txt
      - run: python monitor.py
        env:
          EMAIL_USER: ${{ secrets.EMAIL_USER }}
          EMAIL_PASS: ${{ secrets.EMAIL_PASS }}
```

Add secrets in repo settings:
- `EMAIL_USER` - your email
- `EMAIL_PASS` - Gmail app password

## Email Setup (Gmail)

Use App Passwords:
1. Google Account → Security → 2FA → App passwords
2. Generate "Mail" app password
3. Add to GitHub repo secrets or `sites.yaml` SMTP config

## Failure Reasons Detected

- DNS resolution failed
- Connection refused
- Request timeout
- SSL certificate error
- HTTP 4xx/5xx errors

## API Key/Secret Support

For production, add SMTP config in `sites.yaml`:

```yaml
smtp:
  host: "smtp.gmail.com"
  port: 587
  username: "your-email@gmail.com"
  password: "your-app-password"
```

Or use environment variables:
- `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASS`