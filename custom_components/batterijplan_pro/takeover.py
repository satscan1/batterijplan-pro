"""One-time take-over of what the previous version has learned (no Home Assistant imports). It only READS the storage files of 2.x.

Taken over, once at the first start of Pro, when 2.x has it:
* the learned house-use profile (24 hour values and how many times each hour was measured, so the 7 days of learning);
* the forecast quality (the counters the reliability percentage is calculated from);
* the monthly peaks (Flanders), when Pro has none of its own yet;
* the capacity records of the days 2.x measured (own file ``.capacity``): kept apart from Pro's own capacity records, shown under Capaciteit
  with the date they start (see ``capacity.imported_records``).

Not taken over: the earnings counter (2.x compares with another controller, Pro compares with what really happened) and the price history of 2.x
(Pro has Nord Pool as its only price source). After the take-over Pro learns on its own.
Nothing is ever written to 2.x: the functions below open files for reading only.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

BT_KEYS = ("bt_n", "bt_afw", "bt_gem", "bt_bw", "bt_bp", "bt_bk", "bt_blok", "bt_maat")  # forecast quality counters of the profile
TWOX_STORE = "batterijplan"  # storage key of 2.x: ``batterijplan.<entry id>`` (+ ``.peaks``)


def parse_store(text: str) -> dict[str, Any] | None:
    """The ``data`` part of a Home Assistant storage file; None when it is not one or not valid."""
    try:
        doc = json.loads(text)
    except (TypeError, ValueError):
        return None
    data = doc.get("data") if isinstance(doc, dict) else None
    return data if isinstance(data, dict) else None


def read_files(storage_dir: Path | str, entry_id: str) -> dict[str, dict[str, Any] | None]:
    """Read the profile and the peaks of the 2.x entry from its storage files (read only; a missing or broken file gives None)."""
    out: dict[str, dict[str, Any] | None] = {"profile": None, "peaks": None}
    base = Path(storage_dir)
    for what, name, key in (("profile", f"{TWOX_STORE}.{entry_id}", "profile"), ("peaks", f"{TWOX_STORE}.{entry_id}.peaks", None)):
        try:
            data = parse_store((base / name).read_text(encoding="utf-8"))
        except OSError:
            data = None
        if data is not None:
            out[what] = data.get("profile") if key else data
        if out[what] is not None and not isinstance(out[what], dict):
            out[what] = None
    return out


def read_capacity(storage_dir: Path | str, entry_id: str) -> dict[str, Any] | None:
    """The day records of the capacity file of the 2.x entry (``days``), read only; None when the file is missing, broken or has no days."""
    try:
        data = parse_store((Path(storage_dir) / f"{TWOX_STORE}.{entry_id}.capacity").read_text(encoding="utf-8"))
    except OSError:
        return None
    days = (data or {}).get("days")
    return days if isinstance(days, dict) and days else None


def _hours(p: dict[str, Any] | None) -> list[int] | None:
    n = (p or {}).get("n")
    if isinstance(n, list) and len(n) == 24 and isinstance((p or {}).get("uur"), list) and len((p or {}).get("uur")) == 24:
        return [int(x) if isinstance(x, (int, float)) else 0 for x in n]
    return None


def _num(v: Any) -> float:
    try:
        return float(v or 0)
    except (TypeError, ValueError):
        return 0.0


def merge_profile(pro: dict[str, Any] | None, twox: dict[str, Any] | None) -> tuple[dict[str, Any], dict[str, bool]]:
    """Pro's profile with what 2.x has learned more. The hour values come from whoever measured more in total, the forecast quality counters
    from whoever has more measured blocks. Returns the profile and what was taken: ``{"profiel": bool, "kwaliteit": bool}``."""
    merged = dict(pro or {})
    took = {"profiel": False, "kwaliteit": False}
    hx, hp = _hours(twox), _hours(pro)
    if hx is not None and sum(hx) > (sum(hp) if hp is not None else 0):
        merged["uur"], merged["n"] = list(twox["uur"]), list(twox["n"])  # type: ignore[index]
        took["profiel"] = True
    if twox is not None and _num(twox.get("bt_n")) > _num((pro or {}).get("bt_n")):
        for k in BT_KEYS:
            if k in twox:
                merged[k] = twox[k]
        took["kwaliteit"] = True
    return merged, took


def peaks_empty(p: dict[str, Any] | None) -> bool:
    return not p or not (p.get("days") or p.get("months") or p.get("days_nb"))


def take_peaks(pro: dict[str, Any] | None, twox: dict[str, Any] | None) -> dict[str, Any] | None:
    """The 2.x monthly peaks when Pro has none of its own and 2.x has some; else None (keep Pro's)."""
    return dict(twox) if peaks_empty(pro) and not peaks_empty(twox) else None
