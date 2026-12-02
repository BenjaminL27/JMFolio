"""The tags of a comic, read from its Tags field. This module has no user interface.

The field is one line of text that people and programs write in their own ways. It is read, never changed.
"""
import re
import unicodedata

# What separates one tag from the next: the enumeration comma, commas, semicolons, vertical bars and
# slashes, in half and full width, and line breaks.
BREAKS = "、，,;；|｜/／\n\r"
TAG = re.compile(f"[^{re.escape(BREAKS)}]+")
# Stands for "no tags" where a tag's key is expected.
NONE = ""


def tag_key(name):
    """What makes two spellings one tag: case and full or half width do not count, nor does spacing."""
    return " ".join(unicodedata.normalize("NFKC", str(name)).casefold().split())


def tag_spans(text):
    """Each tag in text as (start, end, key), in order; a tag written twice is given once."""
    text = str(text or "")
    spans, seen = [], set()
    for match in TAG.finditer(text):
        word = match.group()
        stripped = word.strip()
        key = tag_key(stripped)
        if not key or key in seen:
            continue
        seen.add(key)
        start = match.start() + word.index(stripped)
        spans.append((start, start + len(stripped), key))
    return spans


def split_tags(text):
    """The tags in text as {key: spelling}, in order."""
    text = str(text or "")
    return {key: " ".join(text[start:end].split()) for start, end, key in tag_spans(text)}
