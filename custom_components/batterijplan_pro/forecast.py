"""Finds the solar forecast by itself (no Home Assistant imports): plug and play, in every language.

The forecast Pro reads has the layout of Solcast: a sensor with the attribute ``detailedForecast``, a list of ``{period_start, pv_estimate}``. Entity ids
and names follow the language Home Assistant had when the sensor was made (``forecast_today``, ``voorspelling_vandaag``, ``prognose_heute``), so Pro does not
match on a name alone: a sensor counts when it has the layout, or when it belongs to the Solcast integration. The sensors of today come first, then tomorrow,
then the further days. When nothing is found Pro says so and the user picks a sensor (``candidates`` lists every sensor with the layout).
"""
from __future__ import annotations

from datetime import datetime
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


# ---- the standard solar forecast of Home Assistant ------------------------------------------------------------------------------------------------------------
# Order of reading: the sensor the user chose, then the Solcast layout (above), then the energy platform: an integration that gives ``async_get_solar_forecast`` (Forecast.Solar and others) returns
# ``{"wh_hours": {time: Wh}}``, the energy of the period that starts at that time (an hour; a shorter period when the keys are closer together). Pro turns it into the same shape as Solcast:
# kW per half hour (start of the half hour in seconds -> average power).
HALF_HOUR = 1800


def _ts(key: Any) -> float | None:
    if isinstance(key, datetime):
        return key.timestamp()
    if isinstance(key, (int, float)) and not isinstance(key, bool):
        return float(key)
    try:
        return datetime.fromisoformat(str(key).replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def wh_hours_to_kw(wh_hours: Any) -> dict[int, float]:
    """``wh_hours`` ({time: Wh of the period that starts then}) as kW per half hour. The length of a period is the distance to the next key (the shortest distance for the last one; an hour when there is
    only one key); the energy of a period is spread over the half hours it covers. A value that is not a number is left out."""
    rows: list[tuple[float, float]] = []
    if isinstance(wh_hours, dict):
        for k, v in wh_hours.items():
            t = _ts(k)
            try:
                wh = float(v)
            except (TypeError, ValueError):
                continue
            if t is not None and wh >= 0:
                rows.append((t, wh))
    rows.sort()
    if not rows:
        return {}
    gaps = [b[0] - a[0] for a, b in zip(rows, rows[1:]) if b[0] > a[0]]
    last = min(gaps) if gaps else 3600.0
    kwh: dict[int, float] = {}
    for i, (t, wh) in enumerate(rows):
        length = (rows[i + 1][0] - t) if i + 1 < len(rows) and rows[i + 1][0] > t else last
        length = min(max(length, 60.0), 6 * 3600.0)
        s = int(t // HALF_HOUR * HALF_HOUR)
        while s < t + length:
            overlap = min(s + HALF_HOUR, t + length) - max(s, t)
            if overlap > 0:
                kwh[s] = kwh.get(s, 0.0) + wh / 1000.0 * overlap / length
            s += HALF_HOUR
    return {s: round(e / 0.5, 4) for s, e in sorted(kwh.items())}


def add_kw(*series: dict[int, float]) -> dict[int, float]:
    """The sum of several forecasts (for example an east and a west array), per half hour."""
    out: dict[int, float] = {}
    for sr in series:
        for t, v in sr.items():
            out[t] = round(out.get(t, 0.0) + v, 4)
    return out


def choose(from_sensors: dict[int, float], from_energy: dict[int, float]) -> tuple[dict[int, float], str]:
    """The forecast in use and where it comes from: ``sensor`` (the chosen sensor or Solcast) when it holds anything, else ``energie`` (the energy platform), else empty."""
    if from_sensors:
        return from_sensors, "sensor"
    if from_energy:
        return from_energy, "energie"
    return {}, ""
