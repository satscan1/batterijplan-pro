"""The words of ``ems.meldingen.batterijplan_pro``: per open message its title, what it means and what the user can do, in NL, EN and DE (no Home Assistant imports).

The titles, and where they fit the consequences, are the same words as in the messages to the phone (``meldingen.TXT``, ``WAT``, ``NIET_GESTUURD``). No minutes in the text (``sinds`` has the moment), no names
of the user: a battery is its short name (MT1), a sensor is what it measures, never which entity it is."""
from __future__ import annotations

from typing import Any

try:  # package import (Home Assistant) or flat import (offline tests)
    from . import meldingen, vraag
except ImportError:  # pragma: no cover
    import meldingen, vraag  # type: ignore[no-redef]  # noqa: E401

LANGS = ("nl", "en", "de")


def _t(nl: str, en: str, de: str) -> dict[str, str]:
    return {"nl": nl, "en": en, "de": de}


SENSOR = _t("Kijk in Home Assistant of de sensor een waarde geeft.", "Check in Home Assistant whether the sensor gives a value.", "Prüfe in Home Assistant, ob der Sensor einen Wert liefert.")
METER = _t("Kies zo nodig een andere sensor in Instellingen, bij de tegel Meter en zon.", "If needed, choose another sensor in Settings, under the Meter and solar tile.", "Wähle bei Bedarf einen anderen Sensor in den Einstellungen unter der Kachel Zähler und Solar.")
BATTERIJEN = _t("Open Instellingen en kies de tegel Batterijen.", "Open Settings and choose the Batteries tile.", "Öffne die Einstellungen und wähle die Kachel Batterien.")
VERBINDING = _t("Controleer of de batterij aan staat en verbinding heeft.", "Check that the battery is on and connected.", "Prüfe, ob die Batterie eingeschaltet und verbunden ist.")
INTEGRATIE = _t("Kijk in Home Assistant of de integratie van de batterij werkt.", "Check in Home Assistant whether the integration of the battery works.", "Prüfe in Home Assistant, ob die Integration der Batterie funktioniert.")

STAPPEN: dict[str, tuple[dict[str, str], ...]] = {
    "bron:net": (SENSOR, METER),
    "bron:zon": (SENSOR, METER),
    "bron:laadpaal": (SENSOR, _t("Kies zo nodig een andere sensor in Instellingen, bij de tegel EV en grootverbruikers.", "If needed, choose another sensor in Settings, under the EV and large consumers tile.",
                                 "Wähle bei Bedarf einen anderen Sensor in den Einstellungen unter der Kachel E-Auto und Großverbraucher.")),
    "bron:zon_mist": (_t("Controleer of je zonnesensor alle omvormers meetelt.", "Check that your solar sensor counts every inverter.", "Prüfe, ob dein Solarsensor alle Wechselrichter mitzählt."),
                      _t("Kies in Instellingen, bij de tegel Meter en zon, een sensor met de hele opbrengst.", "In Settings, under the Meter and solar tile, choose a sensor with the full output.",
                         "Wähle in den Einstellungen unter der Kachel Zähler und Solar einen Sensor mit dem gesamten Ertrag.")),
    "bron:net_terug": (_t("Kies bij Slimme meter de sensor voor teruglevering.", "Choose the sensor for feed-in at Smart meter.", "Wähle bei Stromzähler den Sensor für die Einspeisung."),),
    "bron:prijs": (_t("Controleer de prijsintegratie in Home Assistant.", "Check the price integration in Home Assistant.", "Prüfe die Preisintegration in Home Assistant."),
                   _t("Of kies een andere prijsbron: open Instellingen, kies de tegel Contract en prijzen en open daar Doet Pro zelf.", "Or choose another price source: open Settings, choose the Contract and prices tile and open Pro does this itself there.",
                      "Oder wähle eine andere Preisquelle: Öffne die Einstellungen, wähle die Kachel Vertrag und Preise und öffne dort Macht Pro selbst.")),
    "netmeter": (_t("Controleer of de netmeter aan staat en verbinding heeft.", "Check that the grid meter is on and connected.", "Prüfe, ob der Netzzähler eingeschaltet und verbunden ist."), SENSOR, METER),
    "batterij": (VERBINDING, INTEGRATIE),
    "sturing": (INTEGRATIE, _t("Kijk in de app van de fabrikant of de batterij opdrachten van buiten toestaat.", "Check in the maker's app whether the battery allows commands from outside.",
                               "Prüfe in der App des Herstellers, ob die Batterie Befehle von außen zulässt.")),
    "volgt_niet": (_t("Kijk of er een CT, de app van de fabrikant of een andere regeling aan staat.", "Check whether a CT, the maker's app or another controller is switched on.",
                      "Prüfe, ob ein CT, die App des Herstellers oder eine andere Regelung eingeschaltet ist."),
                   _t("Zet die uit, zodat alleen Pro deze batterij stuurt.", "Switch it off, so that only Pro steers this battery.", "Schalte sie aus, damit nur Pro diese Batterie steuert.")),
    "een_niet": (_t("Zet de besturingsentiteiten aan in de integratie van de batterij.", "Switch on the control entities in the integration of the battery.", "Schalte die Steuer-Entitäten in der Integration der Batterie ein."), BATTERIJEN),
    "onder_nom": (_t("Kijk bij Opbrengst wat er gebeurde.", "Look at Earnings to see what happened.", "Schau unter Ertrag nach, was passiert ist."),),
    "gestopt": (_t("Zet de andere regeling uit.", "Switch the other controller off.", "Schalte die andere Regelung aus."),
                _t("Laat op het overzicht weten of Pro weer mag sturen.", "Tell Pro on the overview whether it may steer again.", "Sage Pro in der Übersicht, ob es wieder steuern darf.")),
    # no battery is steered at all, by its reason
    "start": (_t("Herstart Home Assistant als dit zo blijft.", "Restart Home Assistant if this stays so.", "Starte Home Assistant neu, wenn das so bleibt."),),
    "ander": (_t("Op het overzicht staat wat je kunt doen.", "The overview shows what you can do.", "In der Übersicht steht, was du tun kannst."),),
    "geen_netmeter": (_t("Kies een netmeter in Instellingen, bij de tegel Meter en zon.", "Choose a grid meter in Settings, under the Meter and solar tile.", "Wähle einen Netzzähler in den Einstellungen unter der Kachel Zähler und Solar."),),
    "geen_batterij": (BATTERIJEN,),
    "niet": (BATTERIJEN,),
}
GEVOLG = {
    "bron:prijs": _t("Zonder prijzen voor vandaag maakt Pro geen plan. Pro probeert het elke paar minuten opnieuw.", "Without prices for today Pro makes no plan. Pro tries again every few minutes.",
                     "Ohne Preise für heute macht Pro keinen Plan. Pro versucht es alle paar Minuten erneut."),
    "batterij": _t("Pro stuurt deze batterij niet tot hij terug is. Heb je meer batterijen, dan gaan die gewoon door.", "Pro does not steer this battery until it is back. If you have more batteries, they keep working as usual.",
                   "Pro steuert diese Batterie nicht, bis sie zurück ist. Hast du mehrere Batterien, arbeiten die anderen normal weiter."),
    "volgt_niet": _t("De batterij doet niet wat Pro vraagt. Pro heeft het drie keer geprobeerd.", "The battery does not do what Pro asks. Pro tried three times.", "Die Batterie tut nicht, was Pro verlangt. Pro hat es dreimal versucht."),
    "een_niet": _t("Pro kan deze batterij niet sturen: {reden}. De andere batterijen werken gewoon door.", "Pro cannot steer this battery: {reden}. The other batteries keep working as usual.",
                   "Pro kann diese Batterie nicht steuern: {reden}. Die anderen Batterien arbeiten normal weiter."),
    "geen_sturing": _t("Sturen staat aan, maar Pro stuurt geen enkele batterij.", "Steer is on, but Pro steers no battery.", "Steuern ist an, aber Pro steuert keine Batterie."),
    "start": _t("Pro is nog niet klaar met starten.", "Pro has not finished starting yet.", "Pro ist noch nicht fertig gestartet."),
    "geen_batterij": _t("Pro vindt geen batterij.", "Pro finds no battery.", "Pro findet keine Batterie."),
    "geen_netmeter": _t("Pro heeft geen netmeter om op te regelen.", "Pro has no grid meter to regulate by.", "Pro hat keinen Netzzähler zum Regeln."),
    "ander": _t("Iets anders stuurt de batterij.", "Something else controls the battery.", "Etwas anderes steuert die Batterie."),
    "onder_nom": _t("De afgelopen twee dagen was het huis met Pro {eur} duurder dan met {nom}.", "Over the last two days the house was {eur} dearer with Pro than with {nom}.", "In den letzten zwei Tagen war das Haus mit Pro {eur} teurer als mit {nom}."),
    "onder_nom_een": _t("Gisteren was het huis met Pro {eur} duurder dan met {nom}.", "Yesterday the house was {eur} dearer with Pro than with {nom}.", "Gestern war das Haus mit Pro {eur} teurer als mit {nom}."),
}
# ---- why it is so: only what Pro is certain of. Not in this table, so empty: bron:zon_mist (Pro only thinks a source is missing), volgt_niet and onder_nom (Pro sees that it happens, not why)
SENSORNAAM = {"net": _t("De netmeter", "The grid meter", "Der Netzzähler"), "zon": _t("De zonsensor", "The solar sensor", "Der Solarsensor"), "laadpaal": _t("De laadpaalsensor", "The EV charger sensor", "Der Ladestationssensor")}
OORZAAK: dict[str, dict[str, str]] = {
    "ontbreekt": _t("{wie} geeft geen waarde meer.", "{wie} no longer gives a value.", "{wie} liefert keinen Wert mehr."),
    "verouderd": _t("{wie} wordt niet meer bijgewerkt.", "{wie} is not being updated any more.", "{wie} wird nicht mehr aktualisiert."),
    "prijs:weg": _t("De prijssensor bestaat niet of is niet beschikbaar.", "The price sensor does not exist or is not available.", "Der Preissensor existiert nicht oder ist nicht verfügbar."),
    "prijs:geen_lijst": _t("De prijssensor heeft geen prijslijst die Pro kan lezen.", "The price sensor has no price list Pro can read.", "Der Preissensor hat keine Preisliste, die Pro lesen kann."),
    "prijs:vandaag": _t("De prijsbron heeft geen prijzen voor vandaag.", "The price source has no prices for today.", "Die Preisquelle hat keine Preise für heute."),
    "prijs:actie": _t("Het lukt niet om de prijzen op te halen bij de prijsbron.", "Fetching the prices from the price source does not work.", "Die Preise lassen sich nicht von der Preisquelle abrufen."),
    "batterij:alles": _t("De laadstand en de besturing van deze batterij geven geen waarde meer.", "The charge level and the controls of this battery no longer give a value.", "Der Ladestand und die Steuerung dieser Batterie liefern keinen Wert mehr."),
    "batterij:deel": _t("De laadstand en een deel van de besturing van deze batterij geven geen waarde meer.", "The charge level and part of the controls of this battery no longer give a value.",
                        "Der Ladestand und ein Teil der Steuerung dieser Batterie liefern keinen Wert mehr."),
    "batterij:soc": _t("De laadstand van deze batterij geeft geen waarde meer.", "The charge level of this battery no longer gives a value.", "Der Ladestand dieser Batterie liefert keinen Wert mehr."),
    "batterij:soc_raar": _t("De laadstand van deze batterij geeft een waarde die niet kan kloppen.", "The charge level of this battery gives a value that cannot be right.", "Der Ladestand dieser Batterie liefert einen Wert, der nicht stimmen kann."),
    "batterij:vermogen": _t("Het vermogen van deze batterij geeft geen waarde meer.", "The power of this battery no longer gives a value.", "Die Leistung dieser Batterie liefert keinen Wert mehr."),
    "batterij:vermogen_raar": _t("Het vermogen van deze batterij geeft een waarde die niet kan kloppen.", "The power of this battery gives a value that cannot be right.", "Die Leistung dieser Batterie liefert einen Wert, der nicht stimmen kann."),
    "batterij:besturing": _t("De besturing van deze batterij is niet beschikbaar in Home Assistant.", "The controls of this battery are not available in Home Assistant.", "Die Steuerung dieser Batterie ist in Home Assistant nicht verfügbar."),
    "sturing:fout": _t("Home Assistant kan de opdracht van Pro niet doorgeven aan de batterij.", "Home Assistant cannot pass Pro's command on to the battery.", "Home Assistant kann den Befehl von Pro nicht an die Batterie weitergeben."),
    "sturing:blijft": _t("De batterij neemt de opdracht van Pro niet aan.", "The battery does not accept Pro's command.", "Die Batterie nimmt den Befehl von Pro nicht an."),
    "gestopt": _t("Iets anders dan Pro heeft de batterij een opdracht gegeven.", "Something other than Pro gave the battery a command.", "Etwas anderes als Pro hat der Batterie einen Befehl gegeben."),
}
PRIJS_T = _t("Geen prijzen voor vandaag", "No prices for today", "Keine Preise für heute")


def _kort(key: str) -> str:
    return key.split(":", 1)[1].upper() if ":" in key else ""


def _titel(lg: str, key: str, soort: str, info: dict[str, Any]) -> str:
    t = meldingen.TXT[lg]
    if key == "bron:prijs":
        return PRIJS_T[lg]
    if soort == "gestopt":
        ruw = vraag.TXT[lg]["stop_t"]
    elif key == "bron:zon_mist":
        ruw = t["mist_t"]
    elif key == "bron:net_terug":
        ruw = t["terug_t"]
    elif soort == "bron":
        ruw = t["bron_t"].format(naam=meldingen.NAMEN[lg].get(key.split(":", 1)[1], "sensor"))
    elif soort == "geen_sturing" and key != soort:
        ruw = t["een_niet_t"].format(naam=_kort(key))
    else:
        ruw = t[("onder_nom_een" if soort == "onder_nom" and info.get("dagen") == 1 else soort) + "_t"].format(naam=_kort(key), nom=meldingen.NOM[lg])
    ruw = ruw.removeprefix("Pro: ")  # the reader already says which app it is
    return ruw[:1].upper() + ruw[1:]


def _waarom(info: dict[str, Any]) -> str:
    w = str(info.get("waarom") or "")
    return w if w in ("start", "ander", "geen_batterij", "geen_netmeter") else "niet"


def _gevolg(lg: str, key: str, soort: str, info: dict[str, Any]) -> str:
    t = meldingen.TXT[lg]
    if key == "bron:zon_mist":
        return t["mist"]
    if key == "bron:net_terug":
        return t["terug"]
    if soort == "bron" and key != "bron:prijs":
        return t["bron_terug" if (info.get("alert") or {}).get("terugval") else "bron_rest"].strip()
    if soort == "netmeter":
        return t["netmeter"]
    if soort == "gestopt":
        return vraag.TXT[lg]["stop"]
    if soort == "sturing":
        return meldingen.WAT[lg].get(str(info.get("wat")), meldingen.WAT[lg]["fout"])
    if soort == "geen_sturing" and key != soort:
        return GEVOLG["een_niet"][lg].format(reden=meldingen._reden(lg, info.get("reden")))
    if soort == "geen_sturing":
        w = _waarom(info)
        rijen = meldingen.niet_gestuurd(lg, [{"id": str(r.get("id") or "").upper(), "reden": r.get("reden")} for r in info.get("niet") or [] if isinstance(r, dict)])  # the short name, never the user's own
        return " ".join(x for x in (GEVOLG["geen_sturing"][lg], GEVOLG[w][lg] if w in GEVOLG else (rijen + "." if rijen else "")) if x)
    if soort == "onder_nom":
        return GEVOLG["onder_nom_een" if info.get("dagen") == 1 else "onder_nom"][lg].format(eur=meldingen._eur(lg, float(info.get("eur") or 0.0)), nom=meldingen.NOM[lg])
    return GEVOLG[key if key in GEVOLG else soort][lg]


def _zin(tekst: str) -> str:
    return tekst[:1].upper() + tekst[1:].rstrip(".") + "."


def oorzaak(key: str, info: dict[str, Any]) -> dict[str, str] | None:
    """Why it is so, in one sentence, or None when Pro does not know for certain."""
    soort, _, wie = key.partition(":")
    wat, reden, onbekend = str(info.get("wat") or ""), str(info.get("reden") or ""), "onbekend"
    if soort == "netmeter" or soort == "bron" and wie in SENSORNAAM:
        naam, code = SENSORNAAM[wie if soort == "bron" else "net"], str((info.get("alert") or {}).get("probleem") or "")
        return {lg: OORZAAK[code][lg].format(wie=naam[lg]) for lg in LANGS} if code in ("ontbreekt", "verouderd") else None
    if key == "bron:prijs":
        code = f"prijs:{info.get('code')}"
    elif soort == "sturing" and wat in ("laden", "ontladen"):
        return {lg: meldingen.WAT[lg][wat] for lg in LANGS}
    elif soort in ("batterij", "sturing"):
        code = f"{soort}:{wat}"
    elif soort == "geen_sturing" and wie:
        return {lg: _zin(meldingen.NIET_GESTUURD[lg][reden]) for lg in LANGS} if reden != onbekend and reden in meldingen.NIET_GESTUURD["nl"] else None
    elif soort == "geen_sturing" and info.get("waarom"):
        w = _waarom(info)
        return dict(GEVOLG[w]) if w in GEVOLG else None
    elif soort == "geen_sturing":
        rijen = [{"id": str(r.get("id") or "").upper(), "reden": r.get("reden")} for r in info.get("niet") or [] if isinstance(r, dict) and r.get("reden") != onbekend and r.get("reden") in meldingen.NIET_GESTUURD["nl"]]
        return {lg: meldingen.niet_gestuurd(lg, rijen) + "." for lg in LANGS} if rijen else None
    else:
        code = key
    return dict(OORZAAK[code]) if code in OORZAAK else None


def _stap_code(key: str, soort: str, info: dict[str, Any]) -> str:
    if key in STAPPEN:
        return key
    if soort == "geen_sturing":
        return _waarom(info) if key == soort else "een_niet" if info.get("reden") == "entiteiten_uit" else "niet"
    return soort if soort in STAPPEN else "bron:net"


def melding(key: str, info: dict[str, Any], sinds: str, soort: str, pad: str) -> dict[str, Any]:
    """One open message. ``soort``: storing, let_op or tip; ``pad``: the address of Pro's dashboard; ``oplosbaar`` is always false for now: nothing can be asked of Pro from outside."""
    s = meldingen.soort_van(key)
    venster = meldingen.VENSTER.get(s, "")
    st = STAPPEN[_stap_code(key, s, info)]
    return {"id": key, "soort": soort, "sinds": sinds, "titel": {lg: _titel(lg, key, s, info) for lg in LANGS}, "gevolg": {lg: _gevolg(lg, key, s, info) for lg in LANGS}, "oorzaak": oorzaak(key, info),
            "stappen": {lg: [x[lg] for x in st] for lg in LANGS}, "open": f"/{pad or meldingen.DEFAULT_PAD}/{meldingen.VIEW}" + (f"?venster={venster}" if venster else ""), "oplosbaar": False}
