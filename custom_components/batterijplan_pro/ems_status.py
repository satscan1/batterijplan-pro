# Versie: 01--12--2026 14:10 | Map: /config/custom_components/batterijplan_pro/ems_status.py | Tag: [BATTERIJPLAN PRO]
"""Reusable EMS connection status for the status card (no Home Assistant imports).

Four states: GROEN (all fine), ORANJE (connected but something wrong), ROOD (connected but nothing works), GRIJS (off).
The same function and the same four states can be used by EV-Control Pro and Battery Capacity Pro.

The function takes plain dicts and returns a dict with:
  kleur   : "groen" | "oranje" | "rood" | "grijs"
  tekst   : {nl, en, de} — one-line status
  detail  : {nl, en, de} — per-item breakdown for the (i) popup
"""
from __future__ import annotations

from typing import Any

GROEN, ORANJE, ROOD, GRIJS = "groen", "oranje", "rood", "grijs"
KLEUR_HEX = {GROEN: "#66bb6a", ORANJE: "#ff9800", ROOD: "#dc2626", GRIJS: "var(--secondary-text-color)"}

_LABEL = {
    GROEN: {"nl": "alles in orde", "en": "all fine", "de": "alles in Ordnung"},
    ORANJE: {"nl": "verbonden, niet alles werkt", "en": "connected, not everything works", "de": "verbunden, nicht alles funktioniert"},
    ROOD: {"nl": "verbonden, niets gedeeld", "en": "connected, nothing shared", "de": "verbunden, nichts geteilt"},
    GRIJS: {"nl": "uit", "en": "off", "de": "aus"},
}

_STATUS_LABEL = {
    "gezond": {"nl": "ok", "en": "ok", "de": "ok"},
    "geblokkeerd": {"nl": "geblokkeerd", "en": "blocked", "de": "blockiert"},
    "gefaald": {"nl": "fout", "en": "error", "de": "Fehler"},
    "overgeslagen": {"nl": "ok (overgeslagen)", "en": "ok (skipped)", "de": "ok (übersprungen)"},
}


def ems_status(*, aan: bool, eenheden: list[dict[str, Any]], apps: list[str], gelezen: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    """Determine the EMS connection status .

    GREEN: connected, every shared value of Pro is fine and at least one other SatScan app is found. ORANGE: connected but a shared value is blocked, missing or gives an error, or no other SatScan app
    is found. RED: connected but nothing is shared because of errors. GREY: off.

    Args:
        aan: is the EMS switch on
        eenheden: list of dicts with keys ``key``, ``status`` ("gezond"/"geblokkeerd"/"gefaald"/"overgeslagen"), ``fout`` (text)
        apps: the other SatScan apps that are installed (domain names, ``ems_koppeling.APPS``)
        gelezen: the items of ``ems_koppeling.gelezen``: what Pro reads from other apps, with the state of each, shown in the (i).

    Returns dict with kleur, tekst {nl,en,de}, detail {nl,en,de}, hex.
    """
    if not aan:
        return {"kleur": GRIJS, "tekst": _LABEL[GRIJS], "detail": _LABEL[GRIJS], "hex": KLEUR_HEX[GRIJS]}

    problemen: list[dict[str, str]] = []
    gezond_n = 0
    gefaald_n = 0

    for e in eenheden:
        st = e.get("status", "")
        if st in ("gezond", "overgeslagen"):
            gezond_n += 1
        elif e.get("experiment"):  # an experiment that only looks along does not count for the colour; the fault stays visible behind the (i)
            continue
        elif st == "gefaald":
            gefaald_n += 1
            problemen.append(_probleem(e))
        else:
            problemen.append(_probleem(e))

    if not any(d in apps for d in VOOR_GROEN):
        problemen.append(dict(_GEEN_APP))

    if gefaald_n > 0 and gezond_n == 0:
        kleur = ROOD
    elif problemen:
        kleur = ORANJE
    else:
        kleur = GROEN

    tekst = dict(_LABEL[kleur])
    detail = _build_detail(eenheden, apps, gelezen or [])
    return {"kleur": kleur, "tekst": tekst, "detail": detail, "hex": KLEUR_HEX[kleur]}


def _probleem(e: dict[str, Any]) -> dict[str, str]:
    key = e.get("key", "?")
    fout = e.get("fout", "")
    return {"nl": f"{key}: {fout}", "en": f"{key}: {fout}", "de": f"{key}: {fout}"}


_ITEM_STATUS = {
    "ok": {"nl": "actueel", "en": "current", "de": "aktuell"},
    "niet_actueel": {"nl": "niet actueel", "en": "not current", "de": "nicht aktuell"},
    "geen_waarde": {"nl": "geen waarde", "en": "no value", "de": "kein Wert"},
    "contract": {"nl": "ander contract", "en": "other contract", "de": "anderer Vertrag"},
    "niet_gevonden": {"nl": "niet gevonden", "en": "not found", "de": "nicht gefunden"},
}
_HEADER = {"nl": "Wat Pro leest van andere apps:", "en": "What Pro reads from other apps:", "de": "Was Pro von anderen Apps liest:"}
APP_NAMEN = {"hesc_v4": "EV-Control Pro", "marstek_capacity_monitor": "Battery Capacity Pro", "satscan_hub": "EMS Command Pro"}  # every app Pro finds, by its suite name (found by its domain: the name the app has in Home Assistant does not matter, also not when it is still an old one)
VOOR_GROEN = ("hesc_v4", "marstek_capacity_monitor")  # the other SatScan apps of the suite rule "at least one for green"; the coordination app is found and named, never a condition
_GEEN_APP = {"nl": "geen andere SatScan-app gevonden", "en": "no other SatScan app found", "de": "keine andere SatScan-App gefunden"}
_GEVONDEN = {"nl": "Gevonden", "en": "Found", "de": "Gefunden"}
_EXPERIMENT = {"nl": "experiment, telt niet mee voor de kleur", "en": "experiment, does not count for the colour", "de": "Experiment, zählt nicht für die Farbe"}
_LAATSTE = {"nl": "laatste fout", "en": "last fault", "de": "letzter Fehler"}


def andere(apps: list[str]) -> list[str]:
    """The names of the apps Pro found among the installed integrations."""
    return [APP_NAMEN[d] for d in APP_NAMEN if d in apps]


def _build_detail(eenheden: list[dict[str, Any]], apps: list[str], gelezen: list[dict[str, Any]] | None = None) -> dict[str, str]:
    lines: dict[str, list[str]] = {"nl": [], "en": [], "de": []}
    for e in eenheden:
        st = e.get("status", "onbekend")
        lab = _STATUS_LABEL.get(st, {"nl": st, "en": st, "de": st})
        fout = e.get("fout", "")
        key = e.get("key", "?")
        for lang in ("nl", "en", "de"):
            suffix = f" — {fout}" if fout and st not in ("gezond", "overgeslagen") else ""
            exp = f" ({_EXPERIMENT[lang]})" if e.get("experiment") else ""
            lines[lang].append(f"• {key}: {lab[lang]}{suffix}{exp}")
            lf = e.get("laatste_fout")
            if isinstance(lf, dict) and lf.get("tekst"):  # (1.1.0) kept after it is healthy again and over a restart
                lines[lang].append(f"   {_LAATSTE[lang]}: {lf['tekst']} ({str(lf.get('tijd') or '')[:16].replace('T', ' ')})")

    namen = andere(apps)
    for lang in ("nl", "en", "de"):
        lines[lang].append(f"• {_GEVONDEN[lang]}: {', '.join(namen)}" if namen else f"• {_GEEN_APP[lang]}")

    if gelezen:
        for lang in ("nl", "en", "de"):
            lines[lang].append("")
            lines[lang].append(_HEADER[lang])
            for it in gelezen:
                w = it.get("waarde")
                lab = _ITEM_STATUS.get(it.get("status", ""), {"nl": str(it.get("status")), "en": str(it.get("status")), "de": str(it.get("status"))})[lang]
                waarde = f" = {w}" if w not in (None, "") else ""
                bron = f" ({it['entiteit']})" if it.get("entiteit") else ""
                lines[lang].append(f"• {it.get('naam')}{waarde} — {lab}{bron}")

    return {lang: "\n".join(lines[lang]) for lang in ("nl", "en", "de")}
