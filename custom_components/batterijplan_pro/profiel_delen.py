"""The shared datum ``ems.batterij.profiel_<b>`` of Batterijplan Pro : per battery its profile and what other apps need to take the battery
over (Battery Capacity Pro adds it to its own list). No Home Assistant imports; the table of profiles is ``profiel_tabel.py``.

The state is the profile id of the shared database (``marstek.venus_e``), ``onbekend`` without a profile. Extra attributes: ``apparaat_id`` (device id in Home Assistant or ``geen``), ``profiel``,
``merk``, ``model``, ``rollen`` (per role the entity id in THIS Home Assistant, only roles that exist), ``meetbaar`` (``dc`` / ``alleen_ac`` / ``geen`` / ``onbekend``), ``nominale_capaciteit`` and
``bruikbare_capaciteit`` (kWh, all packs together), ``garantie`` (``{"years", "cycles", "eol_pct"}``, a part that is not known is ``null``, nothing known = ``geen``), ``gestuurd`` (``ja`` / ``nee``) and
``schrijfwijze``. No names, addresses or serial numbers.
"""
from __future__ import annotations

from typing import Any

try:  # package import (Home Assistant) or flat import (offline tests)
    from . import profiel_tabel
except ImportError:  # pragma: no cover
    import profiel_tabel  # type: ignore[no-redef]

CADANS = (3600, "elk uur, en direct na een wijziging")  # a profile hardly ever changes
ONBEKEND = "onbekend"
GEEN = "geen"
LOKAAL = "marstek_local_api"  # a Marstek read over its local API: the database does not say whether that is the DC side (``onbekend``)
SCHRIJF = {"instelpunt": "instelpunt", "marstek": "geforceerd", "geforceerd": "geforceerd", "werkmodus": "werkmodus", "dienst": "dienst"}  # profielen.WRITE_WAYS in plain words
ROL_PRO = (("soc", "soc"), ("energy_in", "energy_charged"), ("energy_out", "energy_discharged"), ("power_charge", "power_dc_charge"), ("power_discharge", "power_dc_discharge"))


def def_van(b: str) -> dict[str, str]:
    """The definition of the shared datum of battery ``b`` (the same form as ``ems_koppeling.DEFS``)."""
    return {"ems_naam": f"ems.batterij.profiel_{b}", "eenheid": GEEN,
            "tekst": ("Welk profiel deze thuisbatterij heeft in de gedeelde database van de SatScan-apps (of onbekend), met het apparaat in Home Assistant, de entiteiten per rol, of de batterij aan de "
                      "gelijkstroomkant te meten is, de capaciteit van alle pakketten samen, de garantie en of Pro de batterij stuurt. Beantwoordt: welke batterij is dit en wat weet Pro ervan.")}


def garantie(rij: profiel_tabel.Rij | None) -> Any:
    if rij is None or all(x is None for x in rij.garantie):
        return GEEN
    return {"years": rij.garantie[0], "cycles": rij.garantie[1], "eol_pct": rij.garantie[2]}


def meetbaar(rij: profiel_tabel.Rij | None, sturing: str = "") -> str:
    if rij is None or sturing == LOKAAL:
        return ONBEKEND
    return rij.meetbaar


def rollen(rij: profiel_tabel.Rij | None, ents: dict[str, str | None]) -> dict[str, str]:
    """Per role of the database the entity id Pro has for it; only the roles the profile knows and the battery has. ``ents``: soc, power, power_charge, power_discharge, energy_in, energy_out.
    The single power entity is ``power_dc`` where the database says the connection has it; ``power_ac`` only where that is the one power the connection has (no DC power at all); else it is left
    out: Pro never guesses which side a power sensor measures."""
    if rij is None:
        return {}
    out: dict[str, str] = {}
    een = "power_dc" if "power_dc" in rij.rollen else "power_ac" if "power_ac" in rij.rollen and "power_dc_charge" not in rij.rollen else ""
    for pro, db in (*ROL_PRO[:1], ("power", een), *ROL_PRO[1:]):
        eid = ents.get(pro)
        if eid and db in rij.rollen:
            out[db] = str(eid)
    for rol in ("cell_temperature_max", "cell_temperature_min"):  # (v1.2 section 2) the temperature sensors found by ``celtemp``: the role has the same name in Pro and in the database
        if ents.get(rol) and rol in rij.rollen:
            out[rol] = str(ents[rol])
    return out


def schrijfwijze(profiel_schrijfwijze: str | None, kan_sturen: bool, leverancier: bool) -> str:
    if not kan_sturen or leverancier or not profiel_schrijfwijze or profiel_schrijfwijze == GEEN:
        return "alleen uitlezen"
    return SCHRIJF.get(profiel_schrijfwijze, "alleen uitlezen")


def bouw(*, profiel_key: str | None, apparaat_id: str, merk: str, model: str, nominaal_kwh: float | None, bruikbaar_kwh: float | None, gestuurd: bool, kan_sturen: bool,
         leverancier: bool, profiel_schrijfwijze: str | None, entiteiten: dict[str, str | None], sturing: str = "") -> tuple[str, dict[str, Any]]:
    """(state, extra attributes) of one battery."""
    rij = profiel_tabel.rij(profiel_key) if profiel_key else None
    extra = {"apparaat_id": apparaat_id or GEEN, "profiel": rij.id if rij else ONBEKEND, "merk": merk or ONBEKEND, "model": model or ONBEKEND, "rollen": rollen(rij, entiteiten),
             "meetbaar": meetbaar(rij, sturing), "nominale_capaciteit": round(float(nominaal_kwh), 3) if nominaal_kwh else None,
             "bruikbare_capaciteit": round(float(bruikbaar_kwh), 3) if bruikbaar_kwh else None, "garantie": garantie(rij), "gestuurd": "ja" if gestuurd else "nee",
             "schrijfwijze": schrijfwijze(profiel_schrijfwijze, kan_sturen, leverancier)}
    return extra["profiel"], extra
