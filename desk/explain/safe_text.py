"""Make untrusted text (documents, sources, LLM replies) inert before it is displayed.

Any text that came from the feed or from a model is escaped before it goes into Markdown,
so `<script>`, `<img onerror=...>`, links, images, LaTeX (`$...$`) or headings smuggled
into a document are shown as plain characters and never interpreted. The app never
renders card Markdown with `unsafe_allow_html`.
"""
from __future__ import annotations

import re

# Markdown / HTML metacharacters (CommonMark allows a backslash before any ASCII punctuation).
_MD_SPECIAL = re.compile(r"([\\`*_{}\[\]<>#+!|~$&])")
_LEADING_BLOCK = re.compile(r"^(-|\d+(?=[.)]))")  # would start a list item
_WS = re.compile(r"\s+")
_UNSAFE_ID = re.compile(r"[^\w.:@/ -]")


def md_escape(text: object, max_chars: int = 2000) -> str:
    """Escape for inline Markdown: one line, metacharacters backslash-escaped, length capped."""
    s = _WS.sub(" ", str(text)).strip()
    if len(s) > max_chars:
        s = s[: max_chars - 1] + "…"
    s = _MD_SPECIAL.sub(r"\\\1", s)
    return _LEADING_BLOCK.sub(lambda m: "\\" + m.group(0) if m.group(0) == "-" else m.group(0) + "\\", s)


def md_code(text: object, max_chars: int = 80) -> str:
    """Show an identifier as inline code. Only word characters and . : @ / - survive, so it can
    neither close the code span nor carry markup."""
    s = _UNSAFE_ID.sub("_", _WS.sub(" ", str(text)).strip())[:max_chars]
    return f"`{s}`"
