from __future__ import annotations

from datetime import datetime
from typing import Iterable, List

from .summarizer import Summary


def build_markdown(summaries: Iterable[Summary], date_label: str) -> str:
    lines: List[str] = []
    lines.append(f"# Morning Digest — {date_label}\n")
    for s in summaries:
        header = f"## {s.title}"
        if s.url:
            header += f" — [{s.url}]({s.url})"
        lines.append(header)
        for b in s.highlights:
            lines.append(f"- {b}")
        lines.append("")
    if not summaries:
        lines.append("No newsletter items found today.")
    return "\n".join(lines).strip() + "\n"


def markdown_to_html(md: str) -> str:
    # Minimalist conversion using Python stdlib to avoid heavy deps; rely on email clients rendering Markdown-like text fine.
    import html
    html_lines: List[str] = ["<html><body>"]
    for line in md.splitlines():
        if line.startswith("# "):
            html_lines.append(f"<h1>{html.escape(line[2:].strip())}</h1>")
        elif line.startswith("## "):
            html_lines.append(f"<h2>{html.escape(line[3:].strip())}</h2>")
        elif line.startswith("- "):
            # Simple bullet aggregation
            if not html_lines or not html_lines[-1].endswith("<ul>"):
                html_lines.append("<ul>")
            html_lines.append(f"<li>{html.escape(line[2:].strip())}</li>")
        elif line.strip() == "":
            if html_lines and html_lines[-1] == "<ul>":
                html_lines.append("</ul>")
            html_lines.append("<br/>")
        else:
            html_lines.append(f"<p>{html.escape(line)}</p>")
    if html_lines and html_lines[-1] == "<ul>":
        html_lines.append("</ul>")
    html_lines.append("</body></html>")
    return "\n".join(html_lines)
