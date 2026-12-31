"""Hidden options of Batterijplan Pro (no Home Assistant imports).

A hidden option is switched on only by a file in the Home Assistant folder, ``batterijplan_pro_lab.json``, for example ``{"zon_terug_ochtend": true}``. There are no entities and no screen
for it, and it is not in the manual. Without the file (or with a file that cannot be read) Pro behaves as it does without any hidden option. The report only says which options are on.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

LAB_FILE = "batterijplan_pro_lab.json"
ZON_TERUG_OCHTEND = "zon_terug_ochtend"  # sell the solar surplus of the morning instead of storing it, when the sun of the rest of the day fills the battery anyway (zonterug.py)
OPTIES = (ZON_TERUG_OCHTEND,)


def parse(text: str | None) -> dict[str, bool]:
    """The options that are on, from the text of the file. Only the known names with the value true count; anything else (also a broken file) gives no option."""
    if not text:
        return {}
    try:
        data = json.loads(text)
    except ValueError:
        return {}
    if not isinstance(data, dict):
        return {}
    return {k: True for k in OPTIES if data.get(k) is True}


def read(path: str) -> dict[str, bool]:
    """Read the file (blocking: call it in the executor). A missing or unreadable file gives no option."""
    try:
        return parse(Path(path).read_text(encoding="utf-8")[:65536])
    except OSError:
        return {}


def names(opts: dict[str, Any] | None) -> list[str]:
    return sorted(k for k, v in (opts or {}).items() if v)
