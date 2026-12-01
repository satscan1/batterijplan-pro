"""Finds the solar forecast by itself (no Home Assistant imports): plug and play, in every language.

The forecast Pro reads has the layout of Solcast: a sensor with the attribute ``detailedForecast``, a list of ``{period_start, pv_estimate}``. Entity ids
and names follow the language Home Assistant had when the sensor was made (``forecast_today``, ``voorspelling_vandaag``, ``prognose_heute``), so Pro does not
match on a name alone: a sensor counts when it has the layout, or when it belongs to the Solcast integration. The sensors of today come first, then tomorrow,
then the further days. When nothing is found Pro says so and the user picks a sensor (``candidates`` lists every sensor with the layout).
"""
from __future__ import annotations

from typing import Any

SOLCAST_PLATFORMS = ("solcast_solar",)
SOLCAST_WORDS = ("solcast",)  # the name of the integration is the same in every language
TODAY = ("today", "vandaag", "heute", "aujourd", "hoy", "oggi", "idag", "dzis", "dnes")
TOMORROW = ("tomorrow", "morgen", "demain", "manana", "domani", "imorgon", "jutro", "zitra")
MAX_IDS = 8


def has_layout(attrs: dict[str, Any] | None) -> bool:
    """True when the attributes carry a Solcast style detailed forecast (a list whose first item has ``period_start`` and ``pv_estimate``)."""
    lst = (attrs or {}).get("detailedForecast")
    return isinstance(lst, list) and bool(lst) and isinstance(lst[0], dict) and "period_start" in lst[0] and "pv_estimate" in lst[0]


def _rank(eid: str, name: str) -> int:
    text = f"{eid} {name}".lower()
    if any(w in text for w in TODAY):
        return 0
    if any(w in text for w in TOMORROW):
        return 1
    return 2


def detect(items: list[tuple[str, str, dict[str, Any] | None, str]]) -> list[str]:
    """The forecast sensors to read. ``items``: (entity id, friendly name, attributes, integration platform) of every candidate sensor.

    A sensor is taken when it has the layout of a detailed forecast, or when it belongs to the Solcast integration (also when it is unavailable at this moment).
    Pro's own sensors never count. Order: today, tomorrow, the rest; at most ``MAX_IDS``."""
    found: list[tuple[int, str]] = []
    for eid, name, attrs, platform in items:
        if not eid.startswith("sensor.") or eid.startswith("sensor.batterijplan_pro"):
            continue
        if has_layout(attrs) or platform in SOLCAST_PLATFORMS:
            found.append((_rank(eid, name or ""), eid))
    found.sort()
    out: list[str] = []
    for _r, eid in found:
        if eid not in out:
            out.append(eid)
    return out[:MAX_IDS]


def candidates(items: list[tuple[str, str, dict[str, Any] | None, str]]) -> list[str]:
    """Every sensor with the forecast layout (what the user can choose from when nothing was found), today first."""
    return detect([(e, n, a, "") for e, n, a, _p in items if has_layout(a)])
