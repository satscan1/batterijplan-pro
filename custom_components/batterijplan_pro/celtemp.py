"""The shared datum ``ems.batterij.celtemperatuur_<b>`` of Batterijplan Pro: per battery that has a temperature sensor the HIGHEST cell
temperature in degrees C (one decimal), with the lowest one, and whether it is a cell or a battery temperature. No Home Assistant imports; the table is ``profiel_tabel.TEMP``.

Never the temperature of a MOS, a circuit board, an inverter, a PV cooler or a transformer: only the sensors the shared database names for the role ``cell_temperature_max`` (and ``_min``).
Cadence 60 seconds, 300 seconds for the Hoymiles MS-A2 (its sensor updates slowly).
"""
from __future__ import annotations

from typing import Any, Iterable

try:  # package import (Home Assistant) or flat import (offline tests)
    from . import profiel_tabel
except ImportError:  # pragma: no cover
    import profiel_tabel  # type: ignore[no-redef]

REKEN_S, REKEN_S_LANGZAAM = 60, 300  # how often (seconds) the sensor is read for the shared value
LANGZAAM = ("hoymiles_msa2",)  # Pro profiles whose temperature sensor is slow
GEEN = "geen"
BAD = ("unknown", "unavailable", "none", "None", "", "nan")
MIN_C, MAX_C = -40.0, 100.0  # outside this a reading is not a temperature of a battery


def reken_s(profiel_key: str | None) -> int:
    return REKEN_S_LANGZAAM if profiel_key in LANGZAAM else REKEN_S


def def_van(b: str) -> dict[str, str]:
    """The definition of the shared datum of battery ``b`` (the same form as ``ems_koppeling.DEFS``)."""
    return {"ems_naam": f"ems.batterij.celtemperatuur_{b}", "eenheid": "°C",
            "tekst": ("De hoogste celtemperatuur van deze thuisbatterij in graden Celsius, met de laagste en of het een celtemperatuur of een batterijtemperatuur is. Nooit de temperatuur van een MOS, "
                      "printplaat, omvormer of transformator. Beantwoordt: hoe warm is deze batterij?")}


def _einde(tekst: str, sleutels: Iterable[str]) -> bool:
    t = tekst.lower().replace(" ", "_").replace(".", "")
    return any(t.endswith(k) for k in sleutels)


def zoek(entiteiten: Iterable[tuple[str, str]], sleutels: Iterable[str]) -> str | None:
    """The sensor among ``entiteiten`` ((entity id, unique id) of the sensors of one battery) that the keys of the database name: the end of the object id or of the unique id. The first key of the
    database counts first (a longer, more exact key before the shorter one); ``None`` when none matches."""
    lst = [(e, u) for e, u in entiteiten if e.startswith("sensor.")]
    for k in sleutels:
        for e, u in lst:
            if _einde(e.split(".", 1)[1], (k,)) or _einde(str(u or ""), (k,)):
                return e
    return None


def omrekenen(waarde: float, hoe: str) -> float:
    """To degrees C: ``tenth`` = tenths of a degree, ``decikelvin`` = tenths of a kelvin."""
    if hoe == "tenth":
        return waarde / 10.0
    if hoe == "decikelvin":
        return waarde / 10.0 - 273.15
    return waarde


def lees(tekst: Any, hoe: str) -> float | None:
    """One sensor state as degrees C, ``None`` when it is not a number or not a temperature of a battery."""
    if tekst is None or str(tekst) in BAD:
        return None
    try:
        c = omrekenen(float(tekst), hoe)
    except (TypeError, ValueError):
        return None
    return round(c, 1) if MIN_C <= c <= MAX_C else None


def waarde(profiel_key: str | None, tekst: Any) -> float | None:
    """The highest cell temperature in degrees C from the state of its sensor (converted as the database says), None without a value or without a temperature role for this profile."""
    t = profiel_tabel.temp(profiel_key)
    return lees(tekst, t.omrekenen) if t is not None else None


def bouw(profiel_key: str, apparaat_id: str, hoogste: Any, laagste: Any) -> tuple[float, dict[str, Any]] | str:
    """(state, extra attributes) of one battery, or the reason (text) why there is no temperature now. ``hoogste`` and ``laagste``: the states of the two sensors (``laagste`` may be None)."""
    t = profiel_tabel.temp(profiel_key)
    if t is None:
        return "geen temperatuursensor"
    hi = lees(hoogste, t.omrekenen)
    if hi is None:
        return "temperatuursensor geeft geen waarde"
    lo = lees(laagste, t.omrekenen) if laagste is not None and t.min_keys else None
    return hi, {"apparaat_id": apparaat_id or GEEN, "profiel": profiel_tabel.rij(profiel_key).id if profiel_tabel.rij(profiel_key) else "onbekend", "laagste_celtemperatuur": lo if lo is not None else GEEN,
                "soort_temperatuur": t.soort}
