from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Iterable, List, Optional

from tenacity import retry, stop_after_attempt, wait_exponential

from .config import Settings


@dataclass
class Summary:
    uid: str
    title: str
    highlights: List[str]
    takeaway: Optional[str]
    url: Optional[str]


def _truncate_tokens(text: str, max_chars: int = 5000) -> str:
    # Keep simple char-based truncation to avoid extra deps at runtime
    if len(text) <= max_chars:
        return text
    return text[:max_chars]


def _local_summarize(text: str) -> List[str]:
    # Extremely simple heuristic fallback: first lines that look like headings or bullets
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    bullets: List[str] = []
    for ln in lines:
        if ln.startswith(('- ', '* ', '• ')):
            bullets.append(ln.lstrip('-*• ').strip())
        elif len(ln) < 120 and any(x in ln.lower() for x in ["top", "update", "news", "summary", "what to know", "highlights"]):
            bullets.append(ln)
        if len(bullets) >= 5:
            break
    if not bullets:
        bullets = lines[:3]
    return bullets[:5]


def _openai_client(settings: Settings):
    try:
        from openai import OpenAI
    except Exception:
        return None
    if not settings.openai_api_key:
        return None
    return OpenAI(api_key=settings.openai_api_key)


@retry(reraise=True, stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=8))
def _llm_summarize(client, model: str, text: str) -> List[str]:
    prompt = (
        "Summarize the newsletter content into 3-5 crisp bullet points. "
        "Avoid fluff, extract concrete facts, links, and actionable takeaways. "
        "Return as a JSON array of strings."
    )
    content = _truncate_tokens(text, 9000)
    try:
        resp = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": "You are a concise summarizer."},
                {"role": "user", "content": f"{prompt}\n\nCONTENT:\n{content}"},
            ],
            temperature=0.2,
        )
        text_out = resp.choices[0].message.content or ""
        # Attempt to parse as JSON array
        import json
        try:
            arr = json.loads(text_out)
            if isinstance(arr, list) and all(isinstance(x, str) for x in arr):
                return arr[:5]
        except Exception:
            pass
        # Fallback: split lines
        lines = [ln.strip("- •\t ") for ln in text_out.splitlines() if ln.strip()]
        return lines[:5]
    except Exception:
        raise


def summarize_items(items: Iterable[dict], settings: Settings) -> List[Summary]:
    client = _openai_client(settings)
    model = settings.model or "gpt-4o-mini"
    out: List[Summary] = []
    for it in items:
        text = it.get("text", "")
        title = it.get("subject", "(no subject)")
        url = it.get("url")
        uid = it.get("uid", "")
        bullets: List[str]
        if client is not None:
            try:
                bullets = _llm_summarize(client, model, text)
            except Exception:
                bullets = _local_summarize(text)
        else:
            bullets = _local_summarize(text)
        takeaway = bullets[0] if bullets else None
        out.append(Summary(uid=uid, title=title, highlights=bullets, takeaway=takeaway, url=url))
    return out
