from __future__ import annotations

import email
import imaplib
import re
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from email.header import decode_header, make_header
from typing import Iterable, List, Optional, Tuple

from .config import Settings


@dataclass
class MailItem:
    uid: str
    date: datetime
    subject: str
    from_addr: str
    to_addr: str
    html: Optional[str]
    text: Optional[str]


def _decode(value: str) -> str:
    try:
        return str(make_header(decode_header(value)))
    except Exception:
        return value


def _get_body(msg: email.message.Message) -> Tuple[Optional[str], Optional[str]]:
    html: Optional[str] = None
    text: Optional[str] = None
    if msg.is_multipart():
        for part in msg.walk():
            content_type = part.get_content_type()
            disposition = str(part.get("Content-Disposition", "")).lower()
            if "attachment" in disposition:
                continue
            charset = part.get_content_charset() or "utf-8"
            try:
                payload = part.get_payload(decode=True)
                if payload is None:
                    continue
                content = payload.decode(charset, errors="replace")
            except Exception:
                continue
            if content_type == "text/html" and html is None:
                html = content
            elif content_type == "text/plain" and text is None:
                text = content
    else:
        content_type = msg.get_content_type()
        charset = msg.get_content_charset() or "utf-8"
        payload = msg.get_payload(decode=True)
        if payload is not None:
            content = payload.decode(charset, errors="replace")
            if content_type == "text/html":
                html = content
            elif content_type == "text/plain":
                text = content
    return html, text


class ImapFetcher:
    def __init__(self, settings: Settings):
        self.settings = settings

    def _connect(self) -> imaplib.IMAP4_SSL:
        imap = imaplib.IMAP4_SSL(self.settings.imap_host, self.settings.imap_port)
        imap.login(self.settings.icloud_email, self.settings.icloud_app_password)
        return imap

    def fetch_recent(self, days_back: int, max_emails: int) -> List[MailItem]:
        since_date = (datetime.now(timezone.utc) - timedelta(days=days_back)).strftime("%d-%b-%Y")
        imap = self._connect()
        try:
            imap.select("INBOX")
            status, data = imap.search(None, f'(SINCE {since_date})')
            if status != "OK":
                return []
            ids = data[0].split()
            ids = ids[-max_emails:]
            items: List[MailItem] = []
            for num in reversed(ids):
                status, msg_data = imap.fetch(num, "(RFC822 UID)")
                if status != "OK" or not msg_data:
                    continue
                # msg_data is a list of tuples; find the RFC822 part
                raw_bytes = None
                uid = None
                for part in msg_data:
                    if isinstance(part, tuple) and b"RFC822" in part[0]:
                        raw_bytes = part[1]
                    if isinstance(part, bytes) and part.startswith(b"UID"):
                        uid = part.decode(errors="ignore")
                if raw_bytes is None:
                    # some servers return only (b'num (RFC822 {size}', bytes, b')')
                    for part in msg_data:
                        if isinstance(part, tuple) and isinstance(part[1], (bytes, bytearray)):
                            raw_bytes = part[1]
                if raw_bytes is None:
                    continue
                msg = email.message_from_bytes(raw_bytes)
                date_tuple = email.utils.parsedate_tz(msg.get("Date"))
                date = datetime.now(timezone.utc)
                if date_tuple:
                    date = datetime.fromtimestamp(email.utils.mktime_tz(date_tuple), tz=timezone.utc)
                subject = _decode(msg.get("Subject", ""))
                from_addr = _decode(msg.get("From", ""))
                to_addr = _decode(msg.get("To", ""))
                html, text = _get_body(msg)
                items.append(MailItem(uid=str(num.decode()), date=date, subject=subject, from_addr=from_addr, to_addr=to_addr, html=html, text=text))
            return items
        finally:
            try:
                imap.logout()
            except Exception:
                pass
