from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone

from .config import get_settings
from .imap_fetcher import ImapFetcher
from .filtering import clean_mail_items
from .summarizer import summarize_items
from .report import build_markdown, markdown_to_html
from .mailer import send_email


def main() -> None:
    parser = argparse.ArgumentParser(description="Daily newsletter digest for iCloud Mail")
    sub = parser.add_subparsers(dest="cmd", required=True)

    run_p = sub.add_parser("run", help="Fetch, summarize, and email digest")
    run_p.add_argument("--days", type=int, default=None, help="Days back to fetch (override .env)")
    run_p.add_argument("--max", type=int, default=None, help="Max emails to scan (override .env)")
    run_p.add_argument("--no-send", action="store_true", help="Do not send email; print to stdout")

    args = parser.parse_args()

    if args.cmd == "run":
        settings = get_settings()
        days = args.days if args.days is not None else settings.days_back
        max_emails = args.max if args.max is not None else settings.max_emails

        fetcher = ImapFetcher(settings)
        mails = fetcher.fetch_recent(days_back=days, max_emails=max_emails)
        cleaned = clean_mail_items(mails, settings)
        summaries = summarize_items([c.__dict__ for c in cleaned], settings)

        today = datetime.now(timezone.utc).astimezone().strftime("%Y-%m-%d")
        md = build_markdown(summaries, date_label=today)
        html = markdown_to_html(md)
        subject = f"Morning Digest — {today}"

        if args.no_send:
            print(md)
        else:
            send_email(settings, subject=subject, html_body=html, text_body=md)


if __name__ == "__main__":
    main()
