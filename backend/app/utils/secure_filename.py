"""Filename sanitization helpers."""

import re
from pathlib import Path

SAFE_FILENAME_PATTERN = re.compile(r"[^A-Za-z0-9._-]+")


def sanitize_filename(filename: str) -> str:
    """Return a safe display filename without path components.

    This function prevents path traversal and strips unusual characters while
    preserving a readable original filename for metadata display.
    """

    name = Path(filename or "evidence").name.strip()
    name = SAFE_FILENAME_PATTERN.sub("_", name)
    name = name.strip("._")
    return name[:180] or "evidence"
