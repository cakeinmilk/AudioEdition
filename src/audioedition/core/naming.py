"""Exported filename rules.

The output format MUST stay identical to KARDS 3.01 (AudioEdition's predecessor at Richmond Talking
News), because people downstream rely on it:

    <NN>_<cleaned original filename>

* NN is the 1-based position, zero-padded to two digits (01, 02 ... 99, 100, 101 ...).
* In the original filename:
    - each run of whitespace becomes a single underscore  ("A  B" -> "A_B")
    - "&" becomes "+"
    - "…" (the single ellipsis character) is removed
  Everything else, including the extension's case, is kept as-is.

tests/test_naming.py pins this behaviour against the 3.01 implementation.
"""

import re

_PATTERN = re.compile(r"\s+|&|…")


def _replace(match: re.Match[str]) -> str:
    text = match.group(0)
    if text.isspace():
        return "_"
    if text == "&":
        return "+"
    return ""


def clean_filename(filename: str) -> str:
    """Apply the 3.01 character substitutions to a filename (not a path)."""
    return _PATTERN.sub(_replace, filename)


def numbered_filename(position: int, filename: str) -> str:
    """Return the exported name for the track at 1-based ``position``."""
    if position < 1:
        raise ValueError("position is 1-based")
    return f"{position:02d}_{clean_filename(filename)}"
