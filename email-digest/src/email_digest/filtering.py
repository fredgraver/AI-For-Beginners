from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable, List, Optional

from bs4 import BeautifulSoup
import html2text as html2text_lib

from .imap_fetcher import MailItem
from .config import Settings


@dataclass
class CleanMail:
    uid: str
    subject: str
    sender: str
    date_iso: str
    url: Optional[str]
    text: str


def is_newsletter(mail: MailItem, settings: Settings) -> bool:
    subject = (mail.subject or "").lower()
    from_addr = (mail.from_addr or "").lower()

    # Heuristics: List headers present? From hints? Keywords in subject?
    list_headers = settings.newsletter_list_headers or []
    from_hints = settings.newsletter_from_hints or []
    keywords = settings.newsletter_keywords or []

    if any(hint in from_addr for hint in from_hints):
        return True
    if any(kw in subject for kw in keywords):
        return True

    # Basic RFC2919/2369 header hints are not accessible here (we do not parse headers beyond common fields)
    # so we rely on from/subject and typical content structure.

    # If the HTML contains many <a> links or sections, likely a newsletter
    html = mail.html or ""
    if html:
        a_count = html.lower().count("<a ")
        section_like = html.lower().count("<table") + html.lower().count("<section")
        if a_count >= 8 or section_like >= 4:
            return True

    return False


def extract_primary_link(html: str) -> Optional[str]:
    try:
        soup = BeautifulSoup(html, "lxml")
        # Prefer canonical / primary CTA links
        for selector in [
            'link[rel="canonical"]',
            'a[aria-label*="read" i]',
            'a[href*="/story" i]',
            'a[href*="/article" i]',
            'a[href*="utm_" i]',
            'a[href]']:
            node = soup.select_one(selector)
            if node and node.get("href"):
                href = node.get("href")
                if href.startswith("http"):
                    return href
        return None
    except Exception:
        return None


def html_to_text(html: str) -> str:
    converter = html2text_lib.HTML2Text()
    converter.ignore_links = False
    converter.ignore_images = True
    converter.body_width = 0
    text = converter.handle(html)
    # Normalize excessive whitespace
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def clean_mail_items(mails: Iterable[MailItem], settings: Settings) -> List[CleanMail]:
    cleaned: List[CleanMail] = []
    for m in mails:
        if not is_newsletter(m, settings):
            continue
        text = m.text or (html_to_text(m.html) if m.html else "")
        if not text.strip():
            continue
        url = extract_primary_link(m.html) if m.html else None
        cleaned.append(
            CleanMail(
                uid=m.uid,
                subject=m.subject.strip(),
                sender=m.from_addr.strip(),
                date_iso=m.date.isoformat(),
                url=url,
                text=text,
            )
        )
    return cleaned
