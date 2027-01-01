"""The question "share the profile of your battery": for which battery Pro asks it, and what the filled-in form holds. No Home Assistant imports.

Pro asks it for a battery it has no profile for, and for a battery whose profile has not been tried enough in practice. It never sends anything: the screen shows the whole
message first and then opens the form on GitHub, where the user presses send.

The message holds no name the user gave (entity, device, area, home or person), no serial number, no address and no token. Sensors are therefore never named by their
entity id: only by the fixed key of the integration, or by the technical words of its unique id.
"""
from __future__ import annotations

import re
from typing import Any, Iterable

try:  # package import (Home Assistant) or flat import (offline tests)
    from . import profielen
except ImportError:  # pragma: no cover
    import profielen  # type: ignore[no-redef]

# profiles that run in daily practice. Every other profile counts as "not tried enough": without proof a profile is not well tried.
GOED = frozenset({"marstek_venus_e"})

LATER_S = 7 * 24 * 3600
MAX_SENSORS = 120

_ID = re.compile(r"(https?://\S+|www\.\S+|\b\d{1,3}(?:\.\d{1,3}){3}\b|[\w.+-]+@[\w-]+\.[\w.-]+|\b(?:[0-9a-f]{2}[:-]){5}[0-9a-f]{2}\b|-?\b\d{1,3}\.\d{3,}\b|\b(?:[0-9a-f]{1,4}:){3,}[0-9a-f:]+)", re.I)
_USER_MADE = ("template", "group", "mqtt", "esphome", "")  # platforms on which the user can write names, options, make and model


def _serial(word: str) -> bool:
    """A serial number, a token or a key: a long word with figures in it."""
    n = sum(c.isdigit() for c in word)
    return (len(word) >= 10 and n >= 4) or n >= 7 or (len(word) >= 20 and n >= 1) or (len(word) >= 8 and bool(re.fullmatch(r"[0-9a-fA-F]+", word)))


def own_words(names: Iterable[Any]) -> frozenset[str]:
    """The words of the names the user gave: they may not appear in the message. Words that name a make or a technical thing stay."""
    keep = set(profielen._WORDS) | {w for p in profielen.PROFILES for w in re.findall(r"[^\W_]+", f"{p.merk} {p.merk_label} {p.model} {p.variant}".lower())}
    return frozenset(w for n in names for w in re.findall(r"[^\W_]+", str(n or "").lower()) if len(w) >= 3 and w not in keep)


def schoon(text: Any, eigen: frozenset[str] = frozenset(), limit: int = 60) -> str:
    """A text for the message with everything that can point to a person or a home replaced by "…"."""
    out = _ID.sub("…", str(text or "").strip()[:200])
    parts = re.split(r"([^\W_]+)", out)
    out = "".join("…" if i % 2 and (t.lower() in eigen or _serial(t)) else t for i, t in enumerate(parts))
    return re.sub(r"…(?:[\s_\-.:/,]*…)+", "…", out)[:limit].strip()


def stand(prof: Any, merk: str, toegevoegd: bool) -> str:
    """"geen" (no profile), "weinig" (not tried enough) or "" (no question)."""
    if toegevoegd or merk == "onbekend" or getattr(prof, "key", "") == "hub_batterij":  # the generic profile says nothing about this battery
        return "geen"
    if prof is None:
        return "" if merk == "marstek" else "geen"  # a Marstek whose model is not read (yet) can be a well tried one: ask nothing
    if prof.leverancier or prof.key in GOED:
        return ""
    return "weinig"


def soort(st: str, prof: Any, merk: str, model: str, apparaat: str) -> str:
    """One question per type: the profile, or else make and model; without either, the device."""
    if st == "weinig":
        return f"weinig:{prof.key}"
    naam = re.sub(r"[^a-z0-9]+", "_", f"{merk} {model}".lower()).strip("_")
    return f"geen:{naam or apparaat}"[:100]


def mag(keuze: Any, nu: float) -> bool:
    """May Pro ask (again)? ``keuze``: what the user answered for this type."""
    if not isinstance(keuze, dict):
        return True
    if keuze.get("nooit"):
        return False
    tot = keuze.get("tot")
    return not (isinstance(tot, (int, float)) and nu < tot)


def formulier(items: list[dict[str, Any]], device: dict[str, Any] | None, merk: str, model: str, eigen: frozenset[str]) -> dict[str, str]:
    """The fields of the form "New device": ``brand``, ``model``, ``integration``, ``sensors``, ``side``. ``items``: the entities of the device as ``coordinator._device_items``
    gives them; their entity ids are only used for the domain. ``merk`` and ``model`` are those of the profile Pro knows ("" = take what the integration reports)."""
    d = device or {}
    platforms = sorted({str(e.get("platform") or "") for e in items})
    own = any(p in _USER_MADE or p.startswith("input_") for p in platforms)
    eigen = eigen - {w for p in platforms for w in re.findall(r"[^\W_]+", p.lower())}  # the name of the integration is no name the user gave
    brand = merk or ("" if own else schoon(d.get("manufacturer"), eigen, 40))
    mdl = model or ("" if own else schoon(d.get("model"), eigen, 40))
    sw = str(d.get("sw_version") or "").strip()[:30]
    if not own and re.fullmatch(r"[vV]?\d{1,4}(\.\d{1,4}){1,4}", sw) and not re.match(r"(10|192\.168|172)\.", sw):
        mdl = f"{mdl} (firmware {sw})".strip()
    rows: list[str] = []
    for e in items:
        domain = str(e.get("entity_id") or "").split(".", 1)[0]
        platform = str(e.get("platform") or "")
        user_made = platform in _USER_MADE or platform.startswith("input_")
        key = "" if user_made else schoon(e.get("translation_key"), eigen)
        if not key and e.get("unique_id"):
            key = schoon(profielen.mask_id(schoon(e["unique_id"], limit=200)), eigen)  # clean first: masking would break the patterns
        cell = [schoon(domain, frozenset(), 20), key or "…"]
        unit, klass = str(e.get("unit") or ""), str(e.get("device_class") or "")
        if re.fullmatch(r"[^\s\d.@:]{1,6}\d?", unit) and unit.lower() not in eigen:  # a unit and a class are short fixed words; anything else stays out
            cell.append(unit)
        if re.fullmatch(r"[a-z_]{1,30}", klass):
            cell.append(klass)
        lo, hi = e.get("min"), e.get("max")
        if all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in (lo, hi)):
            cell.append(f"{lo:g}..{hi:g}")
        if e.get("options") and not user_made:
            cell.append("options: " + ", ".join(schoon(o, eigen, 30) for o in list(e["options"])[:12]))
        rows.append(" | ".join(cell))
    rows.sort()
    return {"brand": brand, "model": mdl, "integration": ", ".join(schoon(p, frozenset(), 40) for p in platforms if p)[:120],
            "sensors": "\n".join(rows[:MAX_SENSORS]), "side": "I do not know"}
