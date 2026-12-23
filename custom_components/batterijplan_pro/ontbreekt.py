"""What Pro still misses, said on top of its own dashboard by a built-in card of Home Assistant.

A built-in ``markdown`` card, on purpose: Pro's own cards are scripts that a page only loads when it is (re)loaded after Pro was added. Until then the browser shows an error
tile for each of them and nothing Pro draws itself can be read. The markdown card needs no script of Pro: it reads the list ``ontbreekt`` of the sensor ``uitvoering``.
"""
from __future__ import annotations

import json
import logging
from typing import Any

try:  # package import (Home Assistant) or flat import (offline tests)
    from . import const as C
except ImportError:  # pragma: no cover
    import const as C  # type: ignore[no-redef]

_LOGGER = logging.getLogger(__name__)
SENSOR = f"sensor.{C.DOMAIN}_uitvoering"  # Pro's own two entities
SETUP = f"switch.{C.DOMAIN}_{C.CONF_SETUP_DONE}"


def codes(coordinator: Any, now: float) -> list[str]:
    """``_codes``, never raising: it runs while the sensor ``uitvoering`` is written, which also carries the report and the report button."""
    try:
        return _codes(coordinator, now)
    except Exception:  # noqa: BLE001
        _LOGGER.debug("what is missing could not be worked out", exc_info=True)
        return []


def _codes(coordinator: Any, now: float) -> list[str]:
    """What is missing now, each thing looked at on its own (the plan stops at the first problem, this list does not). Empty = nothing to say."""
    from . import prices

    data = coordinator.data or {}
    if not data.get("live"):
        return ["start"]  # nothing has been read yet
    eng = coordinator.engine
    out: list[str] = []
    if not getattr(eng.adapter, "units", ()):
        out.append("batterij")
    elif (data.get("plan") or {}).get("reden") == "batterij onbekend":
        out.append("batterij_leeg")
    if data["live"].get("net_w") is None:
        out.append("net")
    if not prices.series_from_now(eng.price_model(), now, eng.raw):
        out.append("prijs")
    return out


_TX: dict[str, dict[str, Any]] = {
    "nl": {  # "titel": the subject of the new report, already written as part of an address
        "kop": "Batterijplan Pro is nog niet compleet",
        "setup": "Het instellen is nog niet afgerond: doorloop de stappen hieronder.",
        "start": "Pro start nog. Wacht een minuut.",
        "batterij": "**Geen batterij gevonden.** Controleer of de integratie van je batterij werkt en waarden geeft. Of voeg hem zelf toe: Instellingen › Batterijen › Meer. Staat je merk er niet bij, meld dan een nieuw apparaat.",
        "batterij_leeg": "**De batterij geeft nu geen waarden.** Controleer het laadniveau en het vermogen in de integratie van je batterij.",
        "net": "**Geen netmeting.** Kies de sensor van je slimme meter, of controleer of die waarden geeft: Instellingen › Meter en zon.",
        "prijs": "**Geen prijzen.** Controleer je contract en prijssensor: Instellingen › Contract en prijzen.",
        "herlaad": "Zie je hieronder foutblokken (‘Configuratiefout’)? Laad de pagina dan opnieuw (F5, of sluit de app en open hem weer). Blijft het zo, stuur dan een melding.",
        "melden": "Iets melden", "apparaat": "Nieuw apparaat melden", "titel": "%5BNieuw%20apparaat%5D%20",
    },
    "en": {
        "kop": "Batterijplan Pro is not complete yet",
        "setup": "Setup is not finished: go through the steps below.",
        "start": "Pro is still starting. Wait a minute.",
        "batterij": "**No battery found.** Check that your battery's integration works and gives values. Or add it yourself: Settings › Batteries › More. If your brand is not listed, report a new device.",
        "batterij_leeg": "**The battery gives no values now.** Check the state of charge and the power in your battery's integration.",
        "net": "**No grid reading.** Choose the sensor of your smart meter, or check that it gives values: Settings › Meter and solar.",
        "prijs": "**No prices.** Check your contract and price sensor: Settings › Contract and prices.",
        "herlaad": "Do you see error tiles below (‘Configuration error’)? Then reload the page (F5, or close the app and open it again). If they stay, send a report.",
        "melden": "Report something", "apparaat": "Report new device", "titel": "%5BNew%20device%5D%20",
    },
    "de": {
        "kop": "Batterijplan Pro ist noch nicht vollständig",
        "setup": "Die Einrichtung ist noch nicht abgeschlossen: folge den Schritten unten.",
        "start": "Pro startet noch. Warte eine Minute.",
        "batterij": "**Keine Batterie gefunden.** Prüfe, ob die Integration deiner Batterie läuft und Werte liefert. Oder füge sie selbst hinzu: Einstellungen › Batterien › Mehr. Ist deine Marke nicht dabei, melde ein neues Gerät.",
        "batterij_leeg": "**Die Batterie liefert gerade keine Werte.** Prüfe Ladestand und Leistung in der Integration deiner Batterie.",
        "net": "**Keine Netzmessung.** Wähle den Sensor deines Stromzählers oder prüfe, ob er Werte liefert: Einstellungen › Zähler und Solar.",
        "prijs": "**Keine Preise.** Prüfe Vertrag und Preissensor: Einstellungen › Vertrag und Preise.",
        "herlaad": "Siehst du unten Fehlerkacheln? Dann lade die Seite neu (F5, oder die App schließen und wieder öffnen). Bleiben sie, sende eine Meldung.",
        "melden": "Etwas melden", "apparaat": "Neues Gerät melden", "titel": "%5BNeues%20Ger%C3%A4t%5D%20",
    },
}


def card(lang: str) -> dict[str, Any]:
    """The card for the top of the dashboard: hidden (``show_empty``) when the setup is finished and nothing is missing."""
    t = _TX.get(lang, _TX["en"])
    texts = {k: t[k] for k in ("start", "batterij", "batterij_leeg", "net", "prijs")}
    new = C.ISSUE_TRACKER + "/new"
    content = (
        "{% set o = state_attr('" + SENSOR + "', 'ontbreekt') or [] %}"
        "{% set s = is_state('" + SETUP + "', 'off') %}"
        "{% set t = " + json.dumps(texts, ensure_ascii=False) + " %}"
        "{% if o or s %}\n"
        "**" + t["kop"] + "**\n\n"
        "{% if s %}- " + t["setup"] + "\n{% endif %}"
        "{% for c in o %}- {{ t.get(c, c) }}\n{% endfor %}\n"
        + t["herlaad"] + "\n\n"
        "[" + t["melden"] + "](" + new + ") · [" + t["apparaat"] + "](" + new + "?title=" + t["titel"] + ")\n"
        "{% endif %}"
    )
    return {"type": "markdown", "content": content, "show_empty": False, "grid_options": {"columns": "full"}}
