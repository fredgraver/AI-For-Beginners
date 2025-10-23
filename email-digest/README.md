# Email Digest for iCloud (Mac.com)

A small Python tool that connects to iCloud Mail via IMAP, filters newsletters/subscriptions, summarizes them, and emails you a daily morning digest.

## Features
- Connects to iCloud Mail (Mac.com, Me.com, iCloud.com) via IMAP
- Filters newsletters/subscriptions and deduplicates threads
- Extracts readable text from HTML emails
- Summarizes using OpenAI API (or fast, offline fallback)
- Generates Markdown + HTML digest
- Sends digest to your inbox via iCloud SMTP
- Simple CLI and `.env` configuration

## Quick Start

1. Create an app-specific password for iCloud Mail.
   - On your Apple ID page, create an app-specific password for "Email Digest".
2. Clone this repo and set up Python 3.9+.
3. Create `.env` (see below) with your credentials.
4. Install and run:

```bash
pip install -e .
email-digest run --days 1 --max 30
```

## .env example

```
ICLOUD_EMAIL=your_name@mac.com
ICLOUD_APP_PASSWORD=xxxx-xxxx-xxxx-xxxx
IMAP_HOST=imap.mail.me.com
IMAP_PORT=993
SMTP_HOST=smtp.mail.me.com
SMTP_PORT=587
DIGEST_TO=your_name@mac.com
DIGEST_FROM=your_name@mac.com
DIGEST_TIMEZONE=America/Los_Angeles
OPENAI_API_KEY=sk-...
MODEL=openai:gpt-4o-mini
NEWSLETTER_FROM_HINTS=newsletter,notify,no-reply,bulletin,digest,updates
NEWSLETTER_LIST_HEADERS=list-id,list-unsubscribe
NEWSLETTER_KEYWORDS=newsletter,digest,roundup,weekly,update
MAX_EMAILS=50
DAYS_BACK=1
```

Notes:
- `ICLOUD_APP_PASSWORD` must be an app-specific password, not your Apple ID password.
- `MODEL` accepts OpenAI model ids; summarization degrades gracefully if unset.
- `NEWSLETTER_*` are comma-separated hints to help filter.

## Scheduling

### Cron on a server

Run daily at 7:30 AM local time:

```
30 7 * * * cd /path/to/email-digest && . .venv/bin/activate && email-digest run --days 1 --max 50 >> digest.log 2>&1
```

### GitHub Actions (headless)

- Store secrets in repository secrets: `ICLOUD_EMAIL`, `ICLOUD_APP_PASSWORD`, `DIGEST_TO`, `OPENAI_API_KEY`.
- The workflow runs the CLI on schedule and sends the digest via SMTP.

## Legal and Safety
- Emails are processed locally; only text snippets are sent to the LLM for summaries.
- Do not include PII in summaries; the tool anonymizes sender names by default.
- Use responsibly within your account’s terms of service.
