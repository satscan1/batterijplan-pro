"""A battery the user put on pause: Pro does not steer it and does not count it in the plan, until it is switched on again by hand.

A paused battery may be unplugged, or its integration switched off. Pro must then keep its place: the settings of a battery hang on its unit key (MT1, MT2 ...), and a
battery that is gone would otherwise hand its key, and with it the pause, to the next one. So Pro stores what it knows of a paused battery and puts it back while it is not found."""
from __future__ import annotations

import dataclasses
from typing import Any

try:
    from .battery import UnitExt, UnitSpec
except ImportError:  # loaded as a plain module (tests)
    from battery import UnitExt, UnitSpec  # type: ignore[no-redef]


def bewaar(spec: UnitSpec) -> dict[str, Any]:
    """The description of one unit as plain data."""
    return dataclasses.asdict(spec)


def herstel(data: Any) -> UnitSpec | None:
    """The unit back from ``bewaar`` (None when the data cannot be read: then the battery simply stays away)."""
    try:
        d = {f.name: data[f.name] for f in dataclasses.fields(UnitSpec) if f.name in data}
        ext = d.get("ext")
        if ext:
            d["ext"] = UnitExt(**{f.name: ext[f.name] for f in dataclasses.fields(UnitExt) if f.name in ext})
        d["noodstroom"] = tuple((str(e), tuple(v)) for e, v in (d.get("noodstroom") or ()))
        return UnitSpec(**d)
    except (TypeError, KeyError, ValueError):
        return None


def plaatsen(gevonden: "list[Any]", bewaard: "dict[str, dict[str, Any]]", keys: "tuple[str, ...]") -> "list[Any]":
    """The list of found batteries with every paused battery at its own place: a battery that is not found leaves its place empty (None), so the others keep their key."""
    vast: dict[int, Any] = {}
    for key, info in bewaard.items():
        dev = str(info.get("device_id") or "")
        if key in keys and dev:
            vast[keys.index(key)] = next((f for f in gevonden if f is not None and f.device_id == dev), None)
    if not vast:
        return gevonden
    weg = {str(i.get("device_id") or "") for i in bewaard.values()} - {""}
    rest = iter([f for f in gevonden if f is None or f.device_id not in weg])
    uit: list[Any] = []
    for n in range(max(len(gevonden), max(vast) + 1)):
        uit.append(vast[n] if n in vast else next(rest, None))
    return [*uit, *rest]


def vul_aan(units: "tuple[UnitSpec, ...]", bewaard: "dict[str, dict[str, Any]]") -> "tuple[UnitSpec, ...]":
    """``units`` plus every paused battery that is not there now, from what Pro stored of it."""
    er = {u.key for u in units}
    apparaten = {u.device_id for u in units if u.device_id}
    extra = [s for k, i in bewaard.items() if k not in er and str(i.get("device_id") or "") not in apparaten - {""} and (s := herstel(i.get("spec"))) is not None]
    return tuple(sorted((*units, *extra), key=lambda u: (len(u.key), u.key))) if extra else units
