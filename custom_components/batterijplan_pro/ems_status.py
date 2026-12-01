# Versie: 22--11--2026 21:00 | Map: /config/custom_components/batterijplan_pro/ems_status.py | Tag: [BATTERIJPLAN PRO]
"""Reusable EMS connection status for the status card (no Home Assistant imports).

Four states: GROEN (all fine), ORANJE (connected but something wrong), ROOD (connected but nothing works), GRIJS (off).
The same function and the same four states can be used by HESC, Capacity Monitor and the Hub.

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


def ems_status(*, aan: bool, eenheden: list[dict[str, Any]], hub_gevonden: bool, apps: list[str], hub: dict[str, Any] | None = None, gelezen: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    """Determine the EMS connection status.

    Args:
        aan: is the EMS switch on
        eenheden: list of dicts with keys ``key``, ``status`` ("gezond"/"geblokkeerd"/"gefaald"/"overgeslagen"), ``fout`` (text)
        hub_gevonden: True when satscan_hub is in the installed apps
        apps: list of installed app domain names (from scan)
        hub: (23-11-2026) what ``ems_koppeling.gelezen`` says about the Hub: ``gevonden``, ``aanwezig`` ("ja"/"nee"/None), ``gezond`` (True/False/None), ``contract_getal``. The Hub is found when it is an installed
             app OR a unit with ``ems.coordinatie.aanwezig`` exists (the proof Hub is a set of template sensors, no integration); GREEN needs aanwezig "ja" and a healthy unit.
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
        elif st == "gefaald":
            gefaald_n += 1
            problemen.append(_probleem(e))
        else:
            problemen.append(_probleem(e))

    hub = hub or {}
    hub_gevonden = bool(hub_gevonden or hub.get("gevonden"))
    if not hub_gevonden and apps:
        problemen.append({"nl": "EMS Command Pro niet gevonden", "en": "EMS Command Pro not found", "de": "EMS Command Pro nicht gefunden"})
    elif hub.get("gevonden") and "satscan_hub" not in apps:  # the Hub is there as units: it has to say it is there and be healthy
        if hub.get("aanwezig") != "ja":
            problemen.append({"nl": "EMS Command Pro meldt niet 'aanwezig'", "en": "EMS Command Pro does not say 'present'", "de": "EMS Command Pro meldet nicht 'vorhanden'"})
        elif hub.get("gezond") is False:
            problemen.append({"nl": "EMS Command Pro is niet gezond", "en": "EMS Command Pro is not healthy", "de": "EMS Command Pro ist nicht gesund"})
        elif hub.get("status") not in (None, "ok"):
            problemen.append({"nl": "EMS Command Pro: waarde niet actueel", "en": "EMS Command Pro: value not current", "de": "EMS Command Pro: Wert nicht aktuell"})

    if gefaald_n > 0 and gezond_n == 0:
        kleur = ROOD
    elif problemen:
        kleur = ORANJE
    else:
        kleur = GROEN

    tekst = dict(_LABEL[kleur])
    detail = _build_detail(eenheden, hub_gevonden, apps, hub, gelezen or [])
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
_GETAL = {
    "nl": "• Let op (EMS Command Pro): contract_versie is het getal 1.1; de Koppelstandaard vraagt de tekst \"1.1\". Pro accepteert beide; pas EMS Command Pro aan zodat ook andere apps hem lezen.",
    "en": "• Note (EMS Command Pro): contract_versie is the number 1.1; the Koppelstandaard asks for the text \"1.1\". Pro accepts both; adjust EMS Command Pro so other apps read it too.",
    "de": "• Hinweis (EMS Command Pro): contract_versie ist die Zahl 1.1; der Koppelstandaard verlangt den Text \"1.1\". Pro akzeptiert beides; passe EMS Command Pro an, damit auch andere Apps den Wert lesen.",
}


def _build_detail(eenheden: list[dict[str, Any]], hub_gevonden: bool, apps: list[str], hub: dict[str, Any] | None = None, gelezen: list[dict[str, Any]] | None = None) -> dict[str, str]:
    hub = hub or {}
    lines: dict[str, list[str]] = {"nl": [], "en": [], "de": []}
    for e in eenheden:
        st = e.get("status", "onbekend")
        lab = _STATUS_LABEL.get(st, {"nl": st, "en": st, "de": st})
        fout = e.get("fout", "")
        key = e.get("key", "?")
        for lang in ("nl", "en", "de"):
            suffix = f" — {fout}" if fout and st not in ("gezond", "overgeslagen") else ""
            lines[lang].append(f"• {key}: {lab[lang]}{suffix}")

    if apps or hub.get("gevonden"):
        ja = {"nl": "gevonden", "en": "found", "de": "gefunden"}
        nee = {"nl": "niet gevonden", "en": "not found", "de": "nicht gefunden"}
        for lang in ("nl", "en", "de"):
            extra = ""
            if hub.get("gevonden"):
                extra = f" ({hub.get('aanwezig') or '?'}" + ("" if hub.get("gezond") is None else (", gezond" if hub.get("gezond") else ", niet gezond")) + ")" if lang == "nl" else \
                        f" ({hub.get('aanwezig') or '?'}" + ("" if hub.get("gezond") is None else (", healthy" if hub.get("gezond") else ", not healthy")) + ")" if lang == "en" else \
                        f" ({hub.get('aanwezig') or '?'}" + ("" if hub.get("gezond") is None else (", gesund" if hub.get("gezond") else ", nicht gesund")) + ")"
            lines[lang].append(f"• EMS Command Pro: {(ja if hub_gevonden else nee)[lang]}{extra}")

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
        if any(i.get("contract_getal") for i in gelezen if str(i.get("naam", "")).startswith("ems.coordinatie.")):
            for lang in ("nl", "en", "de"):
                lines[lang].append(_GETAL[lang])

    return {lang: "\n".join(lines[lang]) for lang in ("nl", "en", "de")}
