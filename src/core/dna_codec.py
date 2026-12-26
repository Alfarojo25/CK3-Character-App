"""
DNA Base64 codec.
Turns a DNA block into a Base64 string and back. Plain DNA text is never changed.
"""

import base64
import binascii
import re

_BASE64_RE = re.compile(r"^[A-Za-z0-9+/=\s]+$")


def encode_dna(dna_text: str) -> str:
    """Return the Base64 string of a DNA block (empty string for empty input)."""
    text = (dna_text or "").strip()
    if not text:
        return ""
    return base64.b64encode(text.encode("utf-8")).decode("ascii")


def decode_dna(text: str) -> str:
    """
    Return plain DNA text.
    If the text is a Base64 string that decodes to a DNA block (has '{' and '='),
    the decoded DNA is returned. Otherwise the text is returned unchanged.
    """
    raw = (text or "").strip()
    if not raw or "genes" in raw or "{" in raw or not _BASE64_RE.match(raw):
        return text
    compact = "".join(raw.split())
    try:
        decoded = base64.b64decode(compact, validate=True).decode("utf-8")
    except (binascii.Error, UnicodeDecodeError, ValueError):
        return text
    return decoded if ("{" in decoded and "=" in decoded) else text
