"""Back-up, restore and back to standard values of Pro's OWN settings (pure functions, no Home Assistant imports).

A back-up holds the settings of Pro's own entry (contract, prices, sources, batteries, rules, regulator). The stored file is treated as untrusted when it is read
back: only known settings come out, every value goes through settings.validate, and what Pro steers (the main switch, the steer switch and the confirmation of each battery) and the
state of the first start are never part of a back-up. The plan, the yield and the history are not settings and stay where they are.
"""
from __future__ import annotations

import math
from datetime import date
from typing import Any

try:  # package import (Home Assistant) or flat import (offline tests)
    from . import const as C
    from .settings import SETTING_DEFS, SettingDef, entity_value, validate
except ImportError:  # pragma: no cover
    import const as C  # type: ignore[no-redef]
    from settings import SETTING_DEFS, SettingDef, entity_value, validate  # type: ignore[no-redef]

VERSION = 1
KEEP_COPIES = 10  # the dated copies Pro keeps next to the latest back-up
NEVER = (C.CONF_STEER_MODE, C.CONF_SETUP_DONE, C.CONF_FIRST_DONE, C.CONF_LAYOUT, *C.STEER_UNIT_KEYS.values(), *C.CONFIRM_UNIT_KEYS.values())  # what Pro steers (the confirmation that Pro may steer a battery it found is a steering permission too) and the first start: a back-up never changes these
# The tuning ("afstelling"): the regulator of zero on the meter, and the thresholds of "the car charges" (22-12-2026, J3: no longer the price difference, Pro sets that itself). Sources, contract, prices and batteries stay.
TUNING = (C.CONF_NOM_TARGET, C.CONF_NOM_HYST, C.CONF_NOM_IDLE, C.CONF_NOM_KP, C.CONF_NOM_KI, C.CONF_NOM_KD, C.CONF_NOM_ERR_DAMP, C.CONF_NOM_OUT_DAMP,
          C.CONF_EV_ON_W, C.CONF_EV_ON_S, C.CONF_EV_OFF_W, C.CONF_EV_OFF_MIN)


def _merk_belasting(v: Any) -> bool:
    return v == "" or v in C.TAX_NEW_1_2_0


def _merk_profiel(v: Any) -> bool:
    try:
        return v == "" or date.fromisoformat(str(v)).isoformat() == v
    except ValueError:
        return False


# A hidden mark that says how a setting is meant travels with that setting: mark -> (the setting, is this a valid mark). A back-up from before 1.2.0 has none: the amounts of the
# supplier in it are then those of an older profile and stay as they are.
MERKEN = {C.CONF_ENERGY_TAX_FIXED: (C.CONF_ENERGY_TAX, _merk_belasting), C.CONF_PROFILE_DAY: (C.CONF_SUPPLIER, _merk_profiel)}


def collect(settings: dict[str, Any]) -> dict[str, Any]:
    """The settings that go into a back-up (option key -> value)."""
    return {**{d.opt: settings[d.opt] for d in SETTING_DEFS if not d.runtime and d.opt not in NEVER and settings.get(d.opt) is not None},
            **{m: settings[m] for m, (opt, _) in MERKEN.items() if settings.get(m) is not None and settings.get(opt) is not None}}


def make(items: dict[str, Any], created: str, reason: str) -> dict[str, Any]:
    return {"versie": VERSION, "gemaakt": created, "reden": reason, "aantal": len([k for k in items if k not in MERKEN]), "items": items}


def _as_entity_value(d: SettingDef, v: Any) -> Any:
    """The value in the form settings.validate expects, or an error for anything that is not the right type (a file is never trusted)."""
    if d.platform == "number":
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
            raise ValueError(d.key)
        return float(v) * d.scale
    if d.platform == "switch":
        if not isinstance(v, bool):
            raise ValueError(d.key)
        return v
    if not isinstance(v, str):
        raise ValueError(d.key)
    return v


def clean(body: Any) -> dict[str, Any] | None:
    """The valid settings of a back-up (option key -> value to store); None when the file is not a back-up. Unknown, retired or forbidden keys and invalid values are left out."""
    items = body.get("items") if isinstance(body, dict) else None
    if not isinstance(items, dict):
        return None
    out: dict[str, Any] = {}
    for d in SETTING_DEFS:
        if d.runtime or d.opt in NEVER or d.opt not in items:
            continue
        try:
            out[d.opt] = validate(d, _as_entity_value(d, items[d.opt]))
        except (ValueError, TypeError, OverflowError):
            continue
    for m, (opt, geldig) in MERKEN.items():
        if opt in out and isinstance(items.get(m), str) and geldig(items[m]):
            out[m] = items[m]
        elif m == C.CONF_PROFILE_DAY and out.get(opt):
            out[m] = ""
    return out


def changes(current: dict[str, Any], wanted: dict[str, Any]) -> dict[str, Any]:
    """Only what differs from the current settings."""
    return {k: v for k, v in wanted.items() if current.get(k) != v}


def verschil(current: dict[str, Any], items: dict[str, Any] | None) -> list[list[Any]]:
    """(22-12-2026, v1.2.0, P) What Restore would really change now: [[key of the setting, what its entity shows then]]. For the question the settings window asks first."""
    wil = changes(current, items or {})
    return [[d.key, dan] for d in SETTING_DEFS if d.opt in wil for dan in (entity_value(d, {**current, **wil}),) if dan != entity_value(d, current)]


def standard() -> dict[str, Any]:
    """The tuning at its standard values (option key -> value)."""
    return {k: C.DEFAULTS[k] for k in TUNING}


def add(data: dict[str, Any] | None, body: dict[str, Any], latest: bool = True) -> dict[str, Any]:
    """The stored data with a new back-up: it is also the latest one unless ``latest`` is false (a safety copy that leaves the latest back-up alone)."""
    data = data if isinstance(data, dict) else {}
    copies = [body, *[c for c in (data.get("kopieen") or []) if isinstance(c, dict)]][:KEEP_COPIES]
    return {"laatste": body if latest else data.get("laatste"), "kopieen": copies}


def meta(data: dict[str, Any] | None) -> dict[str, Any]:
    """What the sensor shows about the latest back-up ({} = none yet)."""
    b = (data or {}).get("laatste") if isinstance(data, dict) else None
    if not isinstance(b, dict) or not b.get("gemaakt"):
        return {}
    return {"gemaakt": str(b["gemaakt"]), "aantal": int(b.get("aantal") or 0), "reden": str(b.get("reden") or "")}
