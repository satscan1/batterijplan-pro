"""(1.1.2) The window "Check my installation" (no Home Assistant imports): per part green, orange or red, as codes the card puts in plain words. Looks only; it changes nothing."""
from __future__ import annotations

from typing import Any

GROEN, ORANJE, ROOD, GRIJS = "groen", "oranje", "rood", "grijs"  # grey: the user does not have it (a choice)


def _rij(onderdeel: str, kleur: str, code: str, **extra: Any) -> dict[str, Any]:
    return {"onderdeel": onderdeel, "kleur": kleur, "code": code, **extra}


def controle(*, net: str | None, prijzen: bool, prijs_mist: bool, zon: bool, zon_meter: bool = True, batterijen: list[dict[str, Any]], meldingen: bool, ems_aan: bool) -> list[dict[str, Any]]:
    """``net``: the quality of the grid meter (``actueel`` or not), None = no sensor. ``prijzen``: Pro has prices. ``prijs_mist``: the all-in price is not complete. ``zon``: there is a solar forecast. ``zon_meter``: a solar power sensor is set up.
    ``batterijen``: per battery {naam, apparaat, lezen, sturen, fase, aanzetten, bezig, herken}; ``herken``: the user added it, but Pro recognises this battery itself and could steer it then ("een" or "dubbel")."""
    out = [_rij("p1", ROOD, "geen_sensor") if net is None else _rij("p1", GROEN, "ok") if net == "actueel" else _rij("p1", ROOD, "geen_meting")]
    out.append(_rij("prijs", ROOD, "geen_prijzen") if not prijzen else _rij("prijs", ORANJE, "contract_onvolledig") if prijs_mist else _rij("prijs", GROEN, "ok"))
    out.append(_rij("zon", GROEN, "ok") if zon else _rij("zon", ORANJE, "geen_voorspelling") if zon_meter else _rij("zon", GRIJS, "niet_ingesteld"))
    if not batterijen:
        out.append(_rij("batterij", ROOD, "geen_batterij"))
    for b in batterijen:
        wie = {"naam": b.get("naam") or "", "apparaat": b.get("apparaat") or "", "aanzetten": bool(b.get("aanzetten")), "bezig": bool(b.get("bezig"))}
        if b.get("pauze"):
            out.append(_rij("batterij", GRIJS, "op_pauze", **wie, **({} if b["pauze"] is True else {"sinds": b["pauze"]})))
            continue
        if not b.get("lezen"):
            out.append(_rij("batterij", ROOD, "niet_leesbaar", **wie))
        elif not b.get("sturen") and b.get("herken"):
            out.append(_rij("batterij", ORANJE, "zelf_toegevoegd", **wie, herken=b["herken"]))
        elif not b.get("sturen"):
            out.append(_rij("batterij", ORANJE, "niet_stuurbaar", **wie))
        elif wie["aanzetten"]:
            out.append(_rij("batterij", ORANJE, "entiteiten_uit", **wie))
        elif b.get("zelf") == "fout":  # the check of a battery of a new make
            out.append(_rij("batterij", ORANJE, "zelfcontrole_fout", **wie))
        elif b.get("zelf") not in (None, "", "goed", "straks"):
            out.append(_rij("batterij", ORANJE, "zelfcontrole", **wie))
        else:
            out.append(_rij("batterij", GROEN, "ok", **wie))
        if b.get("fase") is not None:  # None = the phase is of no use here (no three phase sensors)
            out.append(_rij("fase", GROEN, "ok", naam=wie["naam"]) if b["fase"] else _rij("fase", ORANJE, "fase_onbekend", naam=wie["naam"]))
    out.append(_rij("meldingen", GROEN, "ok") if meldingen else _rij("meldingen", ORANJE, "geen_toestel"))
    out.append(_rij("ems", GROEN, "aan" if ems_aan else "uit"))
    return out
