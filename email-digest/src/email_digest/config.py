from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import timezone
from typing import List, Optional

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    icloud_email: str
    icloud_app_password: str
    imap_host: str = "imap.mail.me.com"
    imap_port: int = 993
    smtp_host: str = "smtp.mail.me.com"
    smtp_port: int = 587
    digest_to: Optional[str] = None
    digest_from: Optional[str] = None
    digest_timezone: str = "UTC"
    openai_api_key: Optional[str] = None
    model: Optional[str] = None
    newsletter_from_hints: List[str] = None
    newsletter_list_headers: List[str] = None
    newsletter_keywords: List[str] = None
    max_emails: int = 50
    days_back: int = 1


def _split_csv(value: Optional[str]) -> List[str]:
    if not value:
        return []
    return [x.strip().lower() for x in value.split(",") if x.strip()]


def get_settings() -> Settings:
    load_dotenv()

    icloud_email = os.getenv("ICLOUD_EMAIL")
    icloud_app_password = os.getenv("ICLOUD_APP_PASSWORD")
    if not icloud_email or not icloud_app_password:
        raise ValueError("ICLOUD_EMAIL and ICLOUD_APP_PASSWORD are required in .env")

    return Settings(
        icloud_email=icloud_email,
        icloud_app_password=icloud_app_password,
        imap_host=os.getenv("IMAP_HOST", "imap.mail.me.com"),
        imap_port=int(os.getenv("IMAP_PORT", "993")),
        smtp_host=os.getenv("SMTP_HOST", "smtp.mail.me.com"),
        smtp_port=int(os.getenv("SMTP_PORT", "587")),
        digest_to=os.getenv("DIGEST_TO", icloud_email),
        digest_from=os.getenv("DIGEST_FROM", icloud_email),
        digest_timezone=os.getenv("DIGEST_TIMEZONE", "UTC"),
        openai_api_key=os.getenv("OPENAI_API_KEY"),
        model=os.getenv("MODEL"),
        newsletter_from_hints=_split_csv(os.getenv("NEWSLETTER_FROM_HINTS")),
        newsletter_list_headers=_split_csv(os.getenv("NEWSLETTER_LIST_HEADERS")),
        newsletter_keywords=_split_csv(os.getenv("NEWSLETTER_KEYWORDS")),
        max_emails=int(os.getenv("MAX_EMAILS", "50")),
        days_back=int(os.getenv("DAYS_BACK", "1")),
    )
