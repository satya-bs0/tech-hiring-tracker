"""HTML -> text and PII scrubbing."""
from __future__ import annotations

import html
import re
from html.parser import HTMLParser

_BLOCK = {"p", "div", "br", "li", "ul", "ol", "h1", "h2", "h3", "h4", "h5", "h6", "tr", "section"}


class _Stripper(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self._skip = 0

    def handle_starttag(self, tag: str, attrs: list) -> None:
        if tag in ("script", "style"):
            self._skip += 1
        elif tag == "li":
            self.parts.append("\n- ")
        elif tag in _BLOCK:
            self.parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in ("script", "style"):
            self._skip = max(0, self._skip - 1)
        elif tag in _BLOCK:
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        if not self._skip:
            self.parts.append(data)


def html_to_text(raw: str | None, *, escaped: bool = False) -> str:
    """Convert HTML to plain text. `escaped=True` for Greenhouse (HTML is entity-escaped)."""
    if not raw:
        return ""
    if escaped:
        raw = html.unescape(raw)
    if "<" in raw and ">" in raw:
        s = _Stripper()
        s.feed(raw)
        s.close()
        raw = "".join(s.parts)
    raw = html.unescape(raw).replace("\xa0", " ")
    raw = re.sub(r"[ \t]+", " ", raw)
    raw = re.sub(r"\n\s*\n+", "\n\n", raw)
    return raw.strip()


_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_PHONE = re.compile(r"(?<!\w)(?:\+?\d[\d\s().-]{8,}\d)(?!\w)")
_PROFILE = re.compile(r"https?://(?:[\w-]+\.)?(?:linkedin\.com/(?:in|pub)|twitter\.com|x\.com|instagram\.com|facebook\.com)/\S+", re.I)
_RECRUITER = re.compile(r"^.*\b(?:recruiter|talent partner|hiring manager|point of contact)\s*[:\-]\s*.*$", re.I | re.M)


def scrub_pii(text: str) -> str:
    """Remove emails, phone numbers, social-profile links and 'Recruiter: Name' lines."""
    text = _EMAIL.sub("[email removed]", text)
    text = _PROFILE.sub("[link removed]", text)
    text = _RECRUITER.sub("", text)
    # Only treat long digit runs as phones, to avoid eating salary ranges / years.
    def phone(m: re.Match) -> str:
        digits = re.sub(r"\D", "", m.group(0))
        return "[phone removed]" if 9 <= len(digits) <= 15 and not re.fullmatch(r"\d{4}\D+\d{4}", m.group(0)) else m.group(0)
    return _PHONE.sub(phone, text)
