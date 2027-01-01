"""Instellingen in tegelvorm, en het venster Rapport en de knoppenrij daarbij: dezelfde opbouw voor het voorbeeldbord en het echte scherm (no Home Assistant imports).

Het staat hier, zodat het echte scherm (``dashboard.build``) en het voorbeeldbord
uit een en dezelfde code komen. Sinds 21-11-2026 hebben het voorbeeldbord en het echte scherm dezelfde tegels (Contractmodel, Batterijprofielen en Meldingen ook);
het enige verschil is de Simulatie in de tekst en de kaart van Batterijprofielen, die alleen op het voorbeeldbord staat.

De instellingen zelf komen uit ``dashboard.build('nl')`` (het echte scherm); alleen de vorm is anders:
  Basis     = kaarten met de instellingen direct erin (Contract, Vlaanderen)
  Standaard = Sensoren en bronnen (tegels Bronnen, Sensoren, Batterijen), daarna Batterij, Regels en Back-up als tegel
  Expert    = per blok een tegel (veel instellingen) of een kaart (een paar), de gestippelde knop Eerste start opnieuw doorlopen eronder
De tegels Bronnen, Sensoren en Batterijen nemen de rijen van het oude venster Sensoren over (``OUD_SENSOREN_RIJEN``). Sinds 21-11-2026 hebben het Engelse en het Duitse scherm dezelfde opbouw: de
tekst in dit bestand staat in het Nederlands en wordt per taal vertaald door ``tegels_tekst`` (wat uit de vertaalbestanden en ``dashboard.TXT`` komt, is al in de taal van ``dashboard.build_basis``); de
onderdelen worden op hun plaats herkend (``NL_SECTIES``), want hun namen verschillen per taal.
"""
from __future__ import annotations

import re
from typing import Any

try:  # package import (Home Assistant) or flat import (offline tests)
    from . import const as C
    from . import contractmodel, indeling, leveranciers, meldingen
    from . import settings as SET
    from . import tegels_tekst as TT
except ImportError:  # pragma: no cover
    import const as C  # type: ignore[no-redef]
    import contractmodel  # type: ignore[no-redef]
    import indeling  # type: ignore[no-redef]
    import leveranciers  # type: ignore[no-redef]
    import meldingen  # type: ignore[no-redef]
    import settings as SET  # type: ignore[no-redef]
    import tegels_tekst as TT  # type: ignore[no-redef]

OUD_MT_RIJEN: list[dict[str, Any]] = [{'type': 'section', 'name': 'Batterij 1'}, {'entity': 'sensor.batterijplan_pro_bruikbaar_mt1', 'name': 'Batterij 1 – Bruikbare capaciteit'}, {'entity': 'sensor.batterijplan_pro_eenheid_mt1', 'name': 'Batterij 1 – Pro laat hem nu doen'}, {'entity': 'sensor.batterijplan_pro_slijtage_mt1', 'name': 'Batterij 1 – Slijtage (30 dagen)'}, {'entity': 'sensor.batterijplan_pro_grenzen_mt1', 'name': 'Batterij 1 – In gebruik'}, {'entity': 'sensor.batterijplan_pro_temperatuur_mt1', 'name': 'Batterij 1 – Celtemperatuur'}, {'type': 'section', 'name': 'Batterij 2'}, {'entity': 'sensor.batterijplan_pro_bruikbaar_mt2', 'name': 'Batterij 2 – Bruikbare capaciteit'}, {'entity': 'sensor.batterijplan_pro_eenheid_mt2', 'name': 'Batterij 2 – Pro laat hem nu doen'}, {'entity': 'sensor.batterijplan_pro_slijtage_mt2', 'name': 'Batterij 2 – Slijtage (30 dagen)'}, {'entity': 'sensor.batterijplan_pro_grenzen_mt2', 'name': 'Batterij 2 – In gebruik'}, {'entity': 'sensor.batterijplan_pro_temperatuur_mt2', 'name': 'Batterij 2 – Celtemperatuur'}]  # de rijen per batterij van het oude venster Sensoren (MT1, MT2): de tegel Batterijen


TYPE_TEGELS = "custom:batterijplan-pro-proef-tegels"  # het element van het voorbeeldbord; het echte scherm gebruikt "custom:batterijplanpro-tegels" (zie ECHT_TEGELS)
ECHT_TEGELS = "custom:batterijplanpro-tegels"
KORT = {  # korte naam voor de samenvattingsregel en de waarschuwing (alleen waar de volledige naam te lang is)
    "text.batterijplan_pro_sensor_net": "Netsensor", "text.batterijplan_pro_sensor_net_terug": "Terugleversensor", "text.batterijplan_pro_sensor_zon": "Zonsensor", "text.batterijplan_pro_sensor_ev": "Laadpaalsensor", "text.batterijplan_pro_sensor_warmtepomp": "Warmtepompsensor",
    "text.batterijplan_pro_sensor_ev_aan": "Aan/uit-sensor of schakelaar", "text.batterijplan_pro_sensor_zon_vandaag": "Zonvoorspelling vandaag", "text.batterijplan_pro_sensor_zon_morgen": "Zonvoorspelling morgen",
    "text.batterijplan_pro_prijs_sensor": "Prijssensor", "text.batterijplan_pro_sensor_net_eigen": "Eigen netsensor", "text.batterijplan_pro_sensor_zon_eigen": "Eigen zonsensor",
    "text.batterijplan_pro_sensor_ev_eigen": "Eigen laadpaalsensor", "text.batterijplan_pro_sensor_maandpiek": "Maandpiek-sensor", "text.batterijplan_pro_eigen_prijs_inkoop": "Eigen sensor inkoopprijs", "text.batterijplan_pro_eigen_prijs_teruglever": "Eigen sensor terugleverprijs",
}
FEITEN = {  # per blok: de belangrijkste waarden op de tegel (entiteit, korte naam)
    "Contract": [("select.batterijplan_pro_contract_soort", "Contract"), ("text.batterijplan_pro_leverancier", "Leverancier"), ("text.batterijplan_pro_contract_start", "Vanaf")],  # (26-11-2026) Dynamisch · Zonneplan · vanaf 10-12-2026
    "Minimale reserve": [("number.batterijplan_pro_minimale_reserve_kwh", "Minimaal")],  # in the place of the tile Doelen en grenzen, which is gone
    "Batterij en plan": [("number.batterijplan_pro_rendement", "Rendement")],
    "Dynamisch contract": [("number.batterijplan_pro_btw", "BTW"), ("number.batterijplan_pro_opslag", "Opslag")],
    "Auto laadt": [("number.batterijplan_pro_auto_aan_w", "Aan boven"), ("number.batterijplan_pro_auto_uit_w", "Uit onder")],
    "Nul op de Meter": [("switch.batterijplan_pro_nom_aan", "Regeling"), ("number.batterijplan_pro_nom_doel_w", "Doel"), ("switch.batterijplan_pro_nom_uurgeschiedenis", "Uurgeschiedenis")],
    "Vlaanderen": [("sensor.batterijplan_pro_maandpiek_nu", "Piek deze maand"), ("sensor.batterijplan_pro_piekgrens_nu", "Grens nu")],
}


PLAN = "sensor.batterijplan_pro_plan"
EXP_AUTO, EXP_SLIJT = "switch.batterijplan_pro_experiment_auto_thuisbatterij", "switch.batterijplan_pro_experiment_slijtage"
AUTO_UREN_LABELS = {f"{h:02d}": f"{h:02d}:00" for h in range(24)}  # the hours of the night window of the car (21-12-2026, 1.2)
EXPERIMENTEN_TEGEL = {"type": "tegel", "naam": "Experimenten", "som": "regels", "rows": [
    {"entity": EXP_AUTO, "name": "Auto uit thuisbatterij (knop in het menu)", "hint": "Je auto krijgt 's nachts stroom uit de thuisbatterij, als de zon die de volgende dag weer aanvult. Dat werkt alleen als Pro op Sturen staat en EV-Control Pro de auto dan laat laden. Staat dit uit of staat Pro op Schaduw, dan laat Pro alleen zien wat er had gekund."},
    {"entity": "select.batterijplan_pro_auto_nacht_van", "name": "Nachtvenster auto: van", "labels": AUTO_UREN_LABELS, "hint": "Buiten de uren die je hier kiest, krijgt de auto niets. Ze staan los van de uren waarin je stroom goedkoper is."},
    {"entity": "select.batterijplan_pro_auto_nacht_tot", "name": "Nachtvenster auto: tot", "labels": AUTO_UREN_LABELS},
    {"entity": EXP_SLIJT, "name": "Batterijen afwisselen (tegel in Instellingen)"}],
    "info": "Onderdelen die Pro nog uitprobeert. Met de schakelaar bepaal je of zo'n onderdeel in het menu staat. Alleen het menu verandert: het onderdeel zelf blijft werken. Staat een schakelaar uit, dan verdwijnt de knop of tegel; zet je hem weer aan, dan is hij terug. Uitzondering: bij Auto uit thuisbatterij zet de schakelaar ook het sturen aan. Experimenten nu: de knop Auto uit thuisbatterij en de tegel Batterijen afwisselen."}
WISSEL_TEGEL = {"type": "tegel", "naam": "Batterijen afwisselen", "som": "wissel", "element": "wissel", "experiment": EXP_SLIJT, "stijl": "exp",
                "info": "@uWissel"}


APPARATEN_INFO = ("Per batterij zie je welk type Pro herkent, of Pro hem bedient of alleen meekijkt, en hoe snel hij reageert. Een snelle batterij houdt je meter elke seconde bij nul, een trage alleen gemiddeld over een kwartier. Weet Pro iets niet, dan staat er onbekend. Vul het dan zelf in; Pro verzint nooit een getal. Staat je batterij er niet bij, voeg hem dan toe onder Meer, bij Batterijen toevoegen of weghalen")
APPARATEN_EXT = ", en onder Simulatie bootst Pro batterijen na om te laten zien wat het zou schrijven. In de simulatie wordt nooit iets naar een batterij gestuurd."
APPARATEN_INFO_PROEF = APPARATEN_INFO + APPARATEN_EXT
APPARATEN_INFO_ECHT = APPARATEN_INFO + "."  # (21-11-2026) the simulation (imitation batteries) stays on the demo board only
APPARATEN_TEGEL = {"type": "tegel", "naam": "Batterijprofielen", "som": "apparaten", "element": "apparaten", "info": APPARATEN_INFO_PROEF}

MELDINGEN_TEGEL = {"type": "tegel", "naam": "Meldingen", "som": "meldingen", "element": "meldingen", "breed": 900,
                   "info": ("Pro stuurt een bericht naar je telefoon als er iets mis is, bijvoorbeeld als een batterij of je stroommeter niet meer antwoordt. Je kunt ook elke dag een korte samenvatting krijgen, op een tijd die jij kiest. Elke soort zet je apart aan of uit.\n\nBij een storing krijg je één bericht, en nog een als het weer goed is. Tik je erop, dan opent het juiste venster. Kies je geen telefoon, dan stuurt Pro niets.")}

EMS_TEGEL = {"type": "tegel", "naam": "Aansluiten op EMS", "som": "ems", "element": "ems",  # gedeelde gegevens tussen SatScan-apps: alleen op het voorbeeldbord
             "info": ("Gebruik je nog een SatScan-app, dan kunnen die app en Pro gegevens delen. Dat heet het EMS. Voorbeeld: Battery Capacity Pro meet hoeveel stroom er echt in je batterij past, en Pro rekent dan met dat getal.\n\nStandaard staat dit uit en werkt Pro helemaal zelfstandig. Vindt Pro zo'n app, dan vraagt Pro één keer of het mag aansluiten. Er worden alleen gegevens gedeeld: die app bedient je batterijen niet. Pro kan met die gegevens wel iets anders kiezen.")}

LAADPAAL_NAAM = "Laadpaal / auto"
LAADPAAL_INFO = ("Zet dit op ja als je een elektrische auto of een laadpaal hebt. Je thuisbatterij loopt dan niet leeg in je auto. Voorbeeld: een batterij van 5 kWh is al na ongeveer twee uur leeg als hij 2,5 kW aan de auto geeft. Heb je geen auto, zet het dan op nee. In deze tegel kies je ook waaraan Pro ziet dat de auto laadt.")

NOM_NAAM = "Nul op de Meter"
NOM_UITLEG = ("**Nul op de Meter** betekent: de batterij geeft of neemt precies zoveel stroom dat je bijna niets van het net haalt en bijna niets teruglevert. Voorbeeld: je huis vraagt 600 W, dan geeft de batterij 600 W.\n\nHelemaal nul lukt nooit. Zet je een waterkoker aan, dan merkt Pro dat pas als hij aan staat. Je meter schommelt dan even, en dat is normaal.")


STANDAARD_ENT = ("entity", "auto", "tot", "lev", "contract", "soort", "vl")  # de sleutels van een rij waarin een instelling staat (ook de samengestelde rijen: prijsverschil, bonus, contract)
STANDAARD_NIET = ("stuur_mt1", "stuur_mt2")  # nooit met Terug naar standaard: wat Pro laat sturen is geen waarde maar een keuze van de gebruiker (en de hoofdschakelaar is een runtime-instelling)
STANDAARD_PERSOONLIJK = ("Contract", "Contractmodel")  # de waarden zijn je eigen contract: de vraag zegt dat ze daarmee verloren gaan


def standaard_ids(rows):
    """De instellingen (number, switch, select) in de rijen van een tegel die een standaardwaarde hebben (const.DEFAULTS), op volgorde en zonder dubbelen. Niet: bronnen (text), sensoren, de
    sturing per batterij (``STANDAARD_NIET``), instellingen die alleen tijdens het draaien bestaan (runtime)."""
    def lopen(lijst):  # alleen de instelling van de rij zelf (en van de rijen in de details van een batterij): nooit een entiteit uit een voorwaarde (beschikbaar, toon) of uit een lijst om te volgen
        for r in lijst or []:
            if not isinstance(r, dict):
                continue
            for k in STANDAARD_ENT:
                if isinstance(r.get(k), str):
                    yield r[k]
            for u in r.get("units") or []:
                yield from lopen(u.get("rows"))
    out = []
    for e in lopen(rows):
        dom, _, naam = e.partition(".")
        key = naam.removeprefix("batterijplan_pro_")
        d = SET.BY_KEY.get(key)
        if dom in ("number", "switch", "select") and key in C.DEFAULTS and key not in STANDAARD_NIET and d is not None and not d.runtime and e not in out:
            out.append(e)
    return out


def standaard_teksten(naam, t, naam_nl):
    """De teksten van de knop Terug naar standaard voor de tegel ``naam`` (in de taal van ``t``)."""
    vraag = t("Alle instellingen van {naam} terugzetten naar de standaardwaarden?").format(naam=naam) + (t(" Je eigen contractgegevens gaan daarmee verloren.") if naam_nl in STANDAARD_PERSOONLIJK else "")
    return {"name": t("Terug naar standaard"), "hint": t("Zet alle instellingen van {naam} terug op de waarden die Pro zelf kiest.").format(naam=naam), "knop": t("Terug naar standaard"), "vraag": vraag}


def standaard_element(naam_nl, naam, t, rows=None, meldingen_std=None):
    """(eerst alleen op het voorbeeldbord) de gegevens voor de knop Terug naar standaard in de pop-up van een tegel met een element van zichzelf (Slijtage verdelen, Meldingen): de teksten en wat er teruggezet
    wordt, op de tegel zelf. ``rows``: de instellingen van Pro die teruggaan (met hun standaardwaarde uit const.DEFAULTS); ``meldingen_std``: de keuzes van de meldingen. Zonder deze gegevens op de tegel (het echte scherm) geen knop."""
    d = {k: v for k, v in standaard_teksten(naam, t, naam_nl).items() if k != "name"}
    if rows:
        d["acties"] = standaard_knop(rows, naam, t, naam_nl)["acties"]
    if meldingen_std:
        d["meldingen"] = meldingen_std
    return d


def standaard_knop(rows, naam=None, t=None, naam_nl=None):
    """(voor alle tegels met instellingen sinds 21-11-2026, eerst alleen op het voorbeeldbord) de knop Terug naar standaard onderaan de pop-up van een tegel: elke
    instelling van de tegel gaat terug op zijn standaardwaarde (uit const.DEFAULTS). Vraagt eerst bevestiging. Geeft None als de tegel geen instelling met een standaardwaarde heeft."""
    naam = naam or NOM_NAAM
    t = t or (lambda s: s)
    naam_nl = naam_nl or naam  # de Nederlandse naam van de tegel beslist of het om het contract gaat; ``naam`` is de naam zoals de tegel hem toont
    acties, land = [], []
    for e in standaard_ids(rows):
        dom, _, n = e.partition(".")
        if n.removeprefix("batterijplan_pro_") in SET.LAND_KEYS:  # the standard depends on the country (energy tax: empty, Pro's own table): together, through Pro's own service
            land.append(n.removeprefix("batterijplan_pro_"))
            continue
        v = C.DEFAULTS[n.removeprefix("batterijplan_pro_")]
        if dom == "switch":
            acties.append({"domein": "switch", "dienst": "turn_on" if v else "turn_off", "data": {"entity_id": e}})
        elif dom == "select":
            acties.append({"domein": "select", "dienst": "select_option", "data": {"entity_id": e, "option": v}})
        else:
            acties.append({"domein": "number", "dienst": "set_value", "data": {"entity_id": e, "value": v}})
    if land:
        acties.append({"domein": C.DOMAIN, "dienst": "automatisch", "data": {"velden": land}})
    if naam_nl == NOM_NAAM and acties:  # the values Pro learned himself go back too: the standard values, learning from the beginning
        acties.append({"domein": "button", "dienst": "press", "data": {"entity_id": "button.batterijplan_pro_nom_leren_reset"}})
    if not acties:
        return None
    return {"type": "knop", **standaard_teksten(naam, t, naam_nl), "acties": acties, "standaard": True}


def met_standaard(naam, rows, t=None, naam_nl=None):
    """De rijen van een tegel met de knop Terug naar standaard erachter (of ongewijzigd als de tegel geen instelling heeft of de knop er al staat)."""
    if any(isinstance(r, dict) and r.get("standaard") for r in rows):
        return rows
    k = standaard_knop(rows, naam, t, naam_nl)
    return [*rows, k] if k else rows


def ui_ronde(blok, rows, t=None, naam=None):
    """De nieuwe rijsoorten voor de instellingen: het prijsverschil met de schakelaar erboven, de bonus overdag met de keuze automatisch of vaste uren;
    de schakelaar Slijtage verdelen verdwijnt uit de lijst (die wordt een tegel)."""
    out = []
    if blok == NOM_NAAM:
        rows = [*rows, standaard_knop(rows, naam or NOM_NAAM, t, NOM_NAAM)]
    for r in rows:
        e = r.get("entity")
        if e == "number.batterijplan_pro_prijsverschil":
            out.append({"type": "prijsverschil", "name": r.get("name", "Prijsverschil om te ontladen"), "entity": e, "auto": "switch.batterijplan_pro_prijsverschil_auto", "plan": PLAN, "info": r.get("info", "")})
        elif e in ("switch.batterijplan_pro_prijsverschil_auto", "switch.batterijplan_pro_slijtage_aan"):
            continue
        elif e == "number.batterijplan_pro_bonus_van":
            out.append({"type": "bonus", "name": "Wanneer geldt de bonus", "entity": e, "tot": "number.batterijplan_pro_bonus_tot", "auto": "switch.batterijplan_pro_bonus_auto", "plan": PLAN,
                        "info": "De bonus op de terugleververgoeding geldt overdag. Kies Overdag = zonsopkomst tot zonsondergang (Pro rekent die tijden zelf uit voor elke dag) of vaste uren."})
        elif e == "number.batterijplan_pro_bonus_tot":
            continue
        else:
            out.append(r)
    return out


def walk(o):
    if isinstance(o, dict):
        yield o
        for v in o.values():
            yield from walk(v)
    elif isinstance(o, list):
        for v in o:
            yield from walk(v)


def split(rows):
    """[(sectierij, [rijen])]: de rijen van een tabblad per sectie; rijen voor de eerste sectie horen bij (None, ...)."""
    out = []
    for r in rows:
        if r.get("type") == "section":
            out.append((r, []))
        else:
            if not out:
                out.append((None, []))
            out[-1][1].append(r)
    return out


def feiten(naam, lijst, tr=None):
    """The facts a tile shows; a choice comes with the words of its options in the language of the tile (else the tile showed the stored value, "dynamisch" in English)."""
    woorden = ((tr or TR_NL).get("entity") or {}).get("select") or {}
    uit = []
    for e, k in lijst or []:
        st = (woorden.get(e.split("batterijplan_pro_", 1)[-1]) or {}).get("state") if e.startswith("select.") else None
        uit.append({"entity": e, "kort": k, **({"labels": dict(st)} if st else {})})
    return uit


def rendement_rijen(d, tr):
    """de regel Rendement heen en terug per batterij in de details van elke batterij, voor de stuurregel."""
    namen = tr["entity"]["number"]
    for o in walk(d):
        if isinstance(o, dict) and o.get("type") == "batterijen":
            for u in o.get("units", []):
                ent = f"number.batterijplan_pro_{u['key'].lower()}_rendement"
                if not any(r.get("entity") == ent for r in u["rows"]):
                    u["rows"].insert(len(u["rows"]) - 1, {"entity": ent, "name": namen[f"{u['key'].lower()}_rendement"]["name"]})


TR_NL: dict = {}  # de Nederlandse namen van de entiteiten (translations/nl.json), gezet in verwerk()


def ent(key):
    """Entiteit-id van een instelling (sleutel = optiesleutel)."""
    d = SET.BY_KEY[key]
    return f"{d.platform}.batterijplan_pro_{key}"


def cm_blokken(ids=None):
    """De blokken van het contractmodel (contractmodel.py) als gegevens voor de kaart: de kaart werkt per blok uit of het getoond wordt (land, regio, contract, Alles tonen, een instelling die al in gebruik is)."""
    return [{"id": b["id"], "naam": b["naam"], "landen": b["landen"], "contracten": b["contracten"], "regio": b["regio"], "neutraal": {ent(k): v for k, v in b["neutraal"].items()}}
            for b in contractmodel.BLOKKEN if ids is None or b["id"] in ids]


def volgt_blokken(ids):
    """een tegel die dezelfde regel volgt als de blokken van het contractmodel: alleen zichtbaar als een van deze blokken relevant is. De Belgische tegel Vlaanderen is er een van."""
    return {"toon": {"blokken": list(ids)}, "cm": {"tonen": ent("alles_tonen"), "contract": ent("contract_soort"), "vl": ent("vlaanderen"), "blokken": cm_blokken(ids)}}


def _cm_hulp(oude_rijen, tr=None, t=None):
    """De bouwstenen van de rijen van het contract (de tegel Contractmodel en, sinds 26-11-2026, stap 1 in de tegel Contract): een rij per instelling met de naam uit de vertaalbestanden,
    voorwaarden (als, niet) en de rij Leverancier met de profielen. Dezelfde gegevens voor beide tegels."""
    oud = {r.get("entity"): r for r in oude_rijen if r.get("entity")}
    tr = tr or TR_NL  # de vertaalbestanden van de taal van de tegel (21-11-2026: ook Engels en Duits)
    t = t or (lambda s: s)

    def rij(key, blok, als=None, **kw):
        d = SET.BY_KEY[key]
        naam = tr["entity"][d.platform][key]["name"]
        nul = None
        m = re.search(r"\s*\(([^,()]*),\s*0 = ([^)]*)\)", naam) or re.search(r"()\s*\(0 = ([^)]*)\)", naam)
        if m:  # (21-11-2026) geen "(..., 0 = ...)" meer in het label: de eenheid blijft, wat 0 betekent staat als gewone tekst op de plek van de waarde
            naam = naam[:m.start()] + (f" ({m.group(1).strip()})" if m.group(1).strip() else "") + naam[m.end():]
            nul = m.group(2).strip()
        r = {"entity": ent(key), "name": naam}
        if nul:
            r["nul"] = nul
        if d.platform == "select":
            r["labels"] = dict(tr["entity"]["select"][key]["state"])
        if oud.get(r["entity"], {}).get("info"):
            r["info"] = oud[r["entity"]]["info"]
        r["toon"] = {**({"blok": blok} if blok else {}), **({"als": als} if als else {})}
        r.update(kw)
        return r

    def als(key, *states):  # een voorwaarde: de entiteit heeft een van deze standen
        return {"entity": ent(key), "state": list(states)}

    def niet(key, *waarden):  # de entiteit is gevuld en is geen van deze waarden
        return {"entity": ent(key), "niet": list(waarden)}

    def cm_rij():
        return {"type": "cm", "name": "Leverancier", "stand": leveranciers.STAND, "lev": ent("leverancier"), "tonen": ent("alles_tonen"), "contract": ent("contract_soort"), "vl": ent("vlaanderen"),
                "volg": [ent("leverancier"), ent("alles_tonen"), ent("contract_soort"), ent("vlaanderen"), ent("prijs_land"), ent("vast_soort")],
                "info": t("@uLev").format(stand=leveranciers.STAND),
                "blokken": cm_blokken(),
                "belasting": {land: {str(j): w for j, w in jaren.items()} for land, jaren in C.TAXES.items()},  # wat Pro zelf invult bij Geen profiel (eigen invoer)
                "profielen": [{"naam": n, **({"label": t(n)} if t(n) != n else {}), **({"soort": leveranciers.SOORT[n]} if n in leveranciers.SOORT else {}), **({"kort": t(leveranciers.KORT[n])} if n in leveranciers.KORT else {}), **({"onzeker": True} if leveranciers.onzeker(n) else {}), **({"regel": leveranciers.eigen_regel(n)} if leveranciers.eigen_regel(n) else {}), "land": p["land"], "notitie": " ".join(x for x in (t(leveranciers.NOTES.get(n, "")), leveranciers.wijziging(n, getattr(t, "taal", "nl"))) if x), "waarden": {ent(k): v for k, v in leveranciers.apply(n).items()},
                               **({"vanaf": {leveranciers.INGANG: {ent(k): v for k, v in leveranciers.VANAF_2027[n].items()}}} if n in leveranciers.VANAF_2027 else {})}  # naam = de sleutel van de keuze (die blijft in elke taal), label = de naam in de taal
                              for n, p in leveranciers.PROFIELEN.items()]}

    return oud, tr, t, rij, als, niet, cm_rij


DYN = [[{"entity": "select.batterijplan_pro_contract_soort", "state": ["dynamisch"]}]]  # een rij alleen bij een dynamisch contract
VAST = [[{"entity": "select.batterijplan_pro_contract_soort", "state": ["vast"]}]]  # een rij alleen bij een vast contract
TXT_VOLGT = ("[[vast:Zet dit aan als je stroomprijs vast is, maar je voor teruglevering de beursprijs krijgt. Pro kijkt dan elk kwartier wat je krijgt: de beursprijs zonder btw, met het deel en het bedrag die je hieronder invult. Wat je zelf voor stroom betaalt, blijft gelijk.]]")
TXT_EIGEN = 'Voor een contract dat Pro nog niet kent. Kies een sensor met de prijzen per uur of per kwartier voor vandaag en morgen (zoals Nord Pool of ENTSO-e). Pro neemt de prijs over zoals de sensor hem geeft, alles inbegrepen, en rekent er geen belasting, opslag of btw bij. Heeft de sensor geen prijzen vooruit, dan gebruikt Pro hem niet en rekent het gewoon zelf. Leeg laten = Pro rekent zelf.'
TXT_FACTOR = "[[vast:Het deel van de beursprijs dat je krijgt. 1,00 is de hele beursprijs, 0,94 is 94 %. Voorbeeld: bij 0,94 en een beursprijs van 10 ct krijg je 9,4 ct. Je vindt dit in de voorwaarden van je contract.]]"
TXT_OPSLAG_CT = ("[[vast:Het bedrag in cent dat er voor elke kWh bij komt, of met een min eraf gaat, bijvoorbeeld −1,133. Kom je daarmee onder nul, dan levert de batterij niet terug. Zonnestroom die je over hebt, gaat dan de batterij in.]]")
PRO_BRON = ("Dit vult Pro zelf in: je land, de btw, de belasting van dit jaar, en of je prijsbron al de hele prijs geeft. Pas het alleen aan als het bij jou echt anders is. Dan staat er eigen waarde bij.")


def contract_stap1(rows0, tr=None, t=None):
    """Stap 1 in de tegel Contract (Basis): alleen wat op de eerste bladzijde van je contract staat. Soort contract en ingangsdatum;
    bij dynamisch de leverancier (het profiel vult de rest) en alleen zonder profiel de opslag en de teruglevering; bij vast de rijen zoals 2.x (tarief, prijzen, terugleververgoeding);
    in Belgie de regio. Wat Pro zelf vindt (land, wat de prijs bevat) staat in stap 2; de knop Contract aanpassen opent de tegel Contractmodel. Er verdwijnt geen instelling."""
    oud, tr, t, rij, als, niet, cm_rij = _cm_hulp(rows0, tr, t)
    naar_stap2 = {ent("prijs_basis"), ent("prijs_land"), ent("leverancier")}  # land en prijsbasis: Door Pro ingevuld; de leverancier: de profielkeuze hieronder
    eerst = [r for r in rows0 if r.get("entity") in (ent("contract_soort"), ent("contract_start"))]
    vast = [{**r, "toon": {"als": VAST}} for r in rows0 if r.get("entity") and r.get("entity") not in naar_stap2 and r not in eerst]  # alleen bij vast (bij dynamisch niet zichtbaar)
    namen = list(leveranciers.PROFIELEN)
    geen_profiel = [[*DYN[0], als("leverancier", "", "unknown")], [*DYN[0], niet("leverancier", *namen)]]  # Geen profiel (eigen invoer) of een eigen naam: de opslag en de teruglevering
    lev = {**cm_rij(), "toon": {"als": DYN}}
    vrij = [{**r, "toon": {"als": geen_profiel}} for r in rows0 if r.get("entity") == ent("leverancier")]  # zonder profiel: een eigen naam van de leverancier (alleen ter info), zoals voorheen
    eigen = [*vrij, rij("opslag", "", geen_profiel), rij("teruglever_basis", "", geen_profiel, name="Waarover je betaald wordt"),
             rij("teruglever_toeslag", "", [[*g, als("teruglever_basis", "markt_opslag", "afname_zonder_eb", "automatisch")] for g in geen_profiel])]
    regio = {"type": "regio", "name": "Regio", "vl": ent("vlaanderen"), "volg": [ent("vlaanderen")], "toon": {"als": [[{"entity": "@land", "state": ["be"]}]]},
             "info": "@uVl"}
    knop = {"type": "knop", "stijl": "stippel", "name": "Contract aanpassen", "knop": "Contract aanpassen", "tegel": t("Contractmodel"),
            "uitleg": t("Alle onderdelen van je contract: afname, teruglevering, bonus, bodem, nettarief, vaste vergoeding en wat Pro zelf invult. Alleen nodig als je contract afwijkt van het profiel.")}
    vast_volgt = [[*VAST[0], als("teruglever_volgt_beurs", "on")]]
    volgt = [rij("teruglever_volgt_beurs", "", VAST, info=TXT_VOLGT), rij("teruglever_factor", "", vast_volgt, info=TXT_FACTOR), rij("teruglever_opslag_ct", "", vast_volgt, info=TXT_OPSLAG_CT)]  # (1.0.1) feed-in of a fixed contract that follows the market
    eigenp = [rij(k, "", pick=True, pick_kind="prijs", info=TXT_EIGEN) for k in ("eigen_prijs_inkoop", "eigen_prijs_teruglever")]  # (1.0.1) own price sensors, any contract
    return [*eerst, lev, *eigen, *vast, *volgt, *eigenp, regio, knop]


def contractmodel_tegel(oude_rijen, tr=None, t=None, basis_rijen=None):
    """(sinds 21-11-2026 ook op het echte scherm) de tegel Contractmodel: vervangt de tegel Dynamisch contract. Elk onderdeel (blok) is alleen zichtbaar als het relevant is (land van Home Assistant,
    regio in Belgie, contract), of bij Alles tonen, of als een instelling ervan al in gebruik is; de tabel en de leveranciersprofielen komen uit contractmodel.py en leveranciers.py
    (dezelfde gegevens als de tests). De instellingen die al in het echte scherm staan (btw, opslag, belasting, toeslag, percentage, bonus, vast tarief) houden hun uitleg.
    stap 2 van het contract: Soort contract staat in stap 1 (hier een regel Je contract), het blok Door Pro ingevuld (dicht) met land, prijsbasis, btw en energiebelasting."""
    oud, tr, t, rij, als, niet, cm_rij_f = _cm_hulp([*oude_rijen, *(basis_rijen or [])], tr, t)  # de uitleg van land en prijsbasis komt uit de rijen van Basis

    def kop(naam, blok, kolom=None):
        return {"type": "section", "name": naam, "toon": {"blok": blok}, **({"kolom": kolom} if kolom else {})}

    land = lambda *c: {"entity": "@land", "state": list(c)}  # noqa: E731
    niet_land = lambda *c: {"entity": "@land", "niet": list(c)}  # noqa: E731
    basis_toeslag = [[als("teruglever_basis", "markt_opslag", "afname_zonder_eb")], [als("teruglever_basis", "automatisch"), niet_land("de")]]  # market plus add-on (automatic = the Netherlands and the others)
    basis_vast = [[als("teruglever_basis", "vast")], [als("teruglever_basis", "automatisch"), land("de")]]  # fixed compensation (automatic in Germany)
    bonus_aan = [[als("bonus_aan", "on")]]
    met_plafond = [[als("bonus_aan", "on"), niet("bonus_max_kwh", 0)], [niet("toeslag_trap_kwh", 0)]]  # a limit in kWh is in use: the year and the start value matter
    bonusvenster = {"type": "bonus", "name": "Wanneer geldt de bonus", "entity": ent("bonus_van"), "tot": ent("bonus_tot"), "auto": ent("bonus_auto"), "plan": PLAN, "toon": {"blok": "bonus", "als": bonus_aan},
                    "info": "Sommige leveranciers geven overdag een percentage extra op wat je teruglevert. Voorbeeld: bij 10 % bonus en een prijs van 8 ct krijg je 8,8 ct. De bonus geldt van zonsopkomst tot zonsondergang (die tijden weet Pro zelf) of in uren die jij kiest."}
    cm_rij = cm_rij_f()
    cm_rij["kolom"] = "l"  # (columns made equally long 23-11-2026) on a wide screen the tile is in two columns: left the contract and what you pay for taking from the grid and what you are paid for feeding in (Teruglevering), right the bonus, the floor, the German rules, the network tariff, the region and the fixed fee; the rows after a row with a column stay in it
    # Soort contract staat in stap 1 (tegel Contract); hier een regel die zegt welk contract het is, en bij vast de keuze vast of variabel
    rows = [cm_rij,
            {"type": "cmkort", "name": "Je contract", "contract": ent("contract_soort"), "soort": ent("vast_soort"), "lev": ent("leverancier"), "volg": [ent("contract_soort"), ent("vast_soort"), ent("leverancier")],
             "info": "Het soort contract en de leverancier kies je in de tegel Contract (Basis). Wisselen van soort zet de regels op de standaard van dat contract."},
            {"entity": ent("alles_tonen"), "name": tr["entity"]["switch"]["alles_tonen"]["name"], "info": "Pro toont alleen wat bij jouw land en contract hoort. Met deze schakelaar zie je alles."},
            rij("vast_soort", "prijsbasis", VAST, info="@uSoort"),
            kop("Wat je betaalt bij afname", "afname", "l"), rij("marktprijs_factor", "afname"), rij("opslag", "afname"),
            kop("Tijdsafhankelijk nettarief", "nettarief", "r"), rij("nettarief_aan", "nettarief", info="Rekent je netbeheerder in drukke uren meer dan in rustige uren? Zet dit dan aan en vul beide bedragen in. Pro telt ze op bij je stroomprijs en laadt dus liever in de rustige uren. Voorbeeld: 8 ct per kWh in de drukke uren en 3 ct daarbuiten."),
            *[rij(k, "nettarief", [[als("nettarief_aan", "on")]]) for k in ("nettarief_hoog", "nettarief_laag", "nettarief_van", "nettarief_tot")],
            kop("Teruglevering", "teruglever", "l"), rij("teruglever_basis", "teruglever", name="Waarover je betaald wordt", info="[[dyn:**Automatisch**: Pro kiest wat bij je land hoort.\n\n**Marktprijs**: je krijgt de beursprijs.\n\n**Toeslag**: de beursprijs, met een vast bedrag erbij of eraf.\n\n**Maandindex**: de hele maand hetzelfde bedrag.\n\n**Vast bedrag**: altijd hetzelfde bedrag per kWh.\n\n**Afnameprijs zonder energiebelasting**: de beursprijs met btw, plus of min het bedrag dat je hieronder invult.[[nl: Tot je eigen verbruik krijg je ook de energiebelasting terug (salderen).\n\nSalderen stopt op 1-1-2027. Daarna vergoedt je leverancier tot 2030 minstens 50 % van het kale leveringstarief: de stroomprijs zonder belasting.]]]]"),
            rij("marktprijs_factor_terug", "teruglever", [*basis_toeslag, [als("teruglever_basis", "markt")]]),
            rij("teruglever_toeslag", "teruglever", basis_toeslag), rij("toeslag_trap_kwh", "teruglever", basis_toeslag, nul="geen plafond", info="Sommige leveranciers geven tot een aantal kWh per jaar een ander bedrag dan daarna. Vul dat aantal hier in. Voorbeeld: tot 5.000 kWh krijg je 3 ct extra en daarna 1 ct. Krijg je altijd hetzelfde bedrag, laat dit dan op 0."),
            rij("toeslag_boven", "teruglever", [[als("teruglever_basis", "markt_opslag"), niet("toeslag_trap_kwh", 0)], [als("teruglever_basis", "automatisch"), niet_land("de"), niet("toeslag_trap_kwh", 0)]]),
            rij("teruglever_opslag_pct", "teruglever", [[als("teruglever_basis", "markt", "markt_opslag", "automatisch"), als("bonus_aan", "off")], [als("teruglever_basis", "markt", "markt_opslag", "automatisch"), niet("teruglever_opslag_pct", 0)]], info="@uPct"),
            rij("teruglever_maandindex", "teruglever", [[als("teruglever_basis", "maandindex")]], info="Bij jouw contract krijg je de hele maand hetzelfde bedrag per kWh. Vul dat hier in, bijvoorbeeld 7 ct. Pro kan het niet zelf opzoeken: neem het laatste bedrag dat je leverancier noemt."),
            {**rij("teruglever_vast", "teruglever", basis_vast, info="Het vaste bedrag dat je voor elke teruggeleverde kWh krijgt, bijvoorbeeld 7,8 ct.[[de: In Duitsland heet dit de EEG-vergoeding.]]"), "landen": ["de"]},  # (26-11-2026) Alles tonen: alleen in Duitsland
            kop("Bonus op de teruglevering", "bonus", "r"), rij("bonus_aan", "bonus", name="Bonus gebruiken"),
            rij("teruglever_bonus", "bonus", bonus_aan, name="Bonus in procent"), bonusvenster,
            rij("bonus_alleen_positief", "bonus", bonus_aan, info="Aan: geen bonus als de prijs onder nul is. Uit: de bonus telt altijd."),
            rij("bonus_max_kwh", "bonus", bonus_aan, info="Na zoveel kWh in een jaar stopt de bonus. 0 is geen grens."),
            rij("bonus_jaar", "bonus", met_plafond, info="Kalenderjaar telt vanaf 1 januari, contractjaar vanaf de dag dat je contract begon."),
            rij("teruglever_beginstand_kwh", "teruglever", met_plafond, info="Pro telt zelf wat je teruglevert, vanaf de dag dat je met Pro begon. Leverde je dit jaar daarvoor al terug, vul dat dan hier in. Voorbeeld: staat er op je eerste dag al 1.200 kWh voor dit jaar op de teller, dan is dat 1200.[[zonneplan: Bij Zonneplan vult Pro dit zelf in met de sensor Teruggeleverd dit jaar. Die telt ook wat je in het donker teruglevert, dus het getal kan iets te hoog zijn. Je kunt het aanpassen.]]"),
            rij("bonus_max_basis", "bonus", bonus_aan, info="Is de prijs hoger dan dit bedrag, dan krijg je de bonus alleen over dit bedrag. 0 is geen maximum."),
            rij("bonus_ook_batterij", "bonus", bonus_aan, info="Aan (standaard): ook stroom uit je batterij krijgt de bonus, want de meter ziet het verschil niet. Uit: alleen zonnestroom die je over hebt."),
            kop("Teruglevering bij vast contract", "vasteterug", "r"), rij("teruglever_volgt_beurs", "vasteterug", info=TXT_VOLGT),
            rij("teruglever_factor", "vasteterug", [[als("teruglever_volgt_beurs", "on")]], info=TXT_FACTOR), rij("teruglever_opslag_ct", "vasteterug", [[als("teruglever_volgt_beurs", "on")]], info=TXT_OPSLAG_CT),
            kop("Eigen prijssensoren", "eigenprijs"), rij("eigen_prijs_inkoop", "eigenprijs", pick=True, pick_kind="prijs", info=TXT_EIGEN), rij("eigen_prijs_teruglever", "eigenprijs", pick=True, pick_kind="prijs", info=TXT_EIGEN),
            kop("Bodem bij negatieve terugleverprijs", "bodem", "r"), rij("teruglever_bodem_aan", "bodem", info="Soms spreekt je leverancier af dat je nooit minder krijgt dan een bepaald bedrag. Voorbeeld: dat bedrag is 1 ct en de beursprijs zakt naar −3 ct. Dan krijg je toch 1 ct."),
            rij("teruglever_bodem", "bodem", [[als("teruglever_bodem_aan", "on")]]),
            kop("Duitsland: vaste vergoeding en invoedgrens", "eeg", "r"), rij("eeg_geen_bij_negatief", "eeg", info="Dit geldt voor nieuwe installaties. Is de beursprijs onder nul, dan krijg je in dat kwartier niets voor teruglevering."),
            rij("invoedgrens_pct", "eeg", info="Soms mag je maar een deel terugleveren van wat je panelen kunnen; bij nieuwe installaties is dat 60 %. Voorbeeld: met 10 kWp aan panelen mag je dan hooguit 6 kW terugleveren. 100 is geen grens."), rij("zon_kwp", "eeg", info="@uKwp"),
            {**kop("Door Pro ingevuld", "pro", "r"), "klap": True, "sub": "land, prijsbasis, btw en energiebelasting", "info": PRO_BRON},  # dicht tot je erop tikt
            rij("prijs_land", "pro"), rij("prijs_basis", "pro", DYN),
            rij("btw", "pro", DYN, pro="btw"), rij("energiebelasting", "pro", DYN, pro="energiebelasting"),
            kop("Regio in België", "regio", "r"), {"type": "regio", "name": "Regio", "vl": ent("vlaanderen"), "volg": [ent("vlaanderen")], "toon": {"blok": "regio"},
                                                    "info": "@uVl"},
            kop("Vaste vergoeding", "vast", "r"), rij("vaste_kosten_maand", "vast", info="Het vaste bedrag dat je leverancier elke maand rekent, hoeveel stroom je ook gebruikt. Pro doet er niets anders door; het staat hier alleen zodat je alles bij elkaar hebt.")]
    feiten = [{"entity": ent("teruglever_basis"), "kort": "Teruglevering", "labels": dict(tr["entity"]["select"]["teruglever_basis"]["state"])}, {"entity": ent("btw"), "kort": "Btw"}, {"entity": ent("opslag"), "kort": "Opslag"}]
    return {"type": "tegel", "naam": "Contractmodel", "som": "algemeen", "breed": 1100, "rows": rows, "feiten": feiten,
            "info": "Hier staat wat je betaalt voor stroom en wat je krijgt als je teruglevert. Kies eerst je leverancier; Pro vult dan de bedragen in. Je ziet alleen wat bij jouw land en contract hoort. Kloppen de bedragen, dan kiest Pro de beste momenten om te laden."}


TABS_NL = ("Basis", "Standaard", "Expert")
NL_SECTIES = {"Basis": ("Contract", "Vlaanderen"), "Standaard": ("Batterij", "Aansluiting", "Regels", "Back-up"),
              "Expert": ("Batterij en plan", "Dynamisch contract", "Minimale reserve", "Auto laadt", "Nul op de Meter", "Vlaanderen")}  # (21-11-2026) de volgorde van de onderdelen is in elke taal dezelfde; de Nederlandse naam beslist wat een onderdeel is


def oud_mt_vertaald(rijen, t):
    """De rijen per batterij van de tegel Batterijen met de naam van de batterij (blijft) en de omschrijving (vertaald): "Batterij 1 – Bruikbare capaciteit"."""
    def woord(n):  # a battery without a name of its own ("Batterij 3") gets the word of the language
        return re.sub(r"^Batterij (?=[1-9])", lambda _m: t("Batterij") + " ", n)

    uit = []
    for r in rijen:
        n = woord(r.get("name", ""))
        r = {**r, "name": n} if "name" in r else r
        uit.append({**r, "name": n.split(" – ")[0] + " – " + t(n.split(" – ", 1)[1])} if r.get("type") != "section" and " – " in n else r)
    return uit


def maak(inst, sens, met_nieuw=True, soort=TYPE_TEGELS, echt=False, tr=None, lang="nl"):
    """De nieuwe kaart uit de kaart Instellingen en de kaart Sensoren van het echte scherm. ``met_nieuw``: met de tegels Contractmodel, Batterijprofielen en Meldingen (alles wat het voorbeeldbord heeft).
    ``echt``: het echte scherm, sinds 21-11-2026 met dezelfde tegels als het voorbeeldbord; het enige verschil is de tekst van Batterijprofielen zonder de Simulatie (die blijft op het voorbeeldbord).
    ``lang``, ``tr``: de taal en de vertaalbestanden ervan (Engels en Duits krijgen dezelfde opbouw). ``inst`` en ``sens`` komen dan al in die taal uit ``dashboard.build_basis``;
    wat alleen in dit bestand staat wordt vertaald door ``tegels_tekst``. De onderdelen worden op hun plaats herkend (``NL_SECTIES``), want hun namen verschillen per taal."""
    t = TT.vertaler(lang)
    assert len(inst["tabs"]) == len(TABS_NL), "Basis, Standaard en Expert"
    tabs = dict(zip(TABS_NL, inst["tabs"]))

    def secties(tab):  # [(Nederlandse naam, sectierij, rijen)] van een tabblad
        lijst = [(s, rows) for s, rows in split(tabs[tab]["rows"]) if s]
        assert len(lijst) == len(NL_SECTIES[tab]), (tab, [s["name"] for s, _ in lijst])
        return [(n, s, rows) for n, (s, rows) in zip(NL_SECTIES[tab], lijst)]

    nieuw = []
    knop = lambda n, naam, r: met_standaard(naam, r, t, n)  # (sinds 22-11-2026 ook op het echte scherm) Terug naar standaard in elke tegel met instellingen
    # Standaard: de sensoren en bronnen, dan batterij, regels en back-up
    rows_s = sens["rows"]
    kop = [i for i, r in enumerate(rows_s) if r.get("type") == "section"][1]  # het blok Batterij in het echte scherm (het tweede onderdeel); zie hieronder voor het oude venster
    sensor_rows = []
    for r in rows_s[:kop]:
        r = dict(r)
        if r.get("entity") in KORT:
            r["kort"] = KORT[r["entity"]]
        if r.get("entity") == "text.batterijplan_pro_sensor_net":
            r["verplicht"] = True
            r["kolom"] = "l"  # two columns on a wide screen: left the measurements, right from the solar forecast on
        if r.get("entity") == ent(C.CONF_SOLAR_TODAY):
            r["kolom"] = "r"
        sensor_rows.append(r)
    mt = []
    ingaan = False
    for r in sens["_oud_rows"]:
        if r.get("type") == "section":
            ingaan = bool(re.match(r"(?:MT|Batterij |Battery |Batterie )[1-9]", r["name"]))  # the section of one battery (its name differs per installation)
        if ingaan:
            mt.append(r)
    apparaten = {**APPARATEN_TEGEL, "info": t(APPARATEN_INFO) + ("." if echt else t(APPARATEN_EXT))}  # (21-11-2026) op het echte scherm geen Simulatie
    meldingen_tegel = {**MELDINGEN_TEGEL, "standaard": standaard_element("Meldingen", t("Meldingen"), t, meldingen_std={"aan": {k: True for k in meldingen.SOORTEN}, "dag_aan": True, "dag_tijd": meldingen.DEFAULT_TIJD})}
    wissel_tegel = {**WISSEL_TEGEL, "standaard": standaard_element("Batterijen afwisselen", t("Batterijen afwisselen"), t, rows=[{"entity": ent("slijtage_aan")}, {"entity": ent("slijtage_wissel")}, {"entity": ent("te_warm_vanaf")}])}
    check_tegel = {"type": "tegel", "naam": "Controleer mijn installatie", "element": "check", "som": "check",  # (1.1.2) looks only; since 22-12-2026 the sixth tile of Basis, next to Meldingen
                   "info": "Pro kijkt je installatie voor je na. Groen is goed, oranje vraagt aandacht en rood moet je oplossen. Er staat bij waar je dat doet. Kijken verandert niets."}
    std = [{"type": "kop", "naam": "Sensoren en bronnen"},
           {"type": "tegel", "naam": "Bronnen", "element": "bronnen", "som": "bronnen"},
           {"type": "tegel", "naam": "Sensoren", "som": "sensoren", "breed": 900, "info": sens.get("info", ""), "rows": sensor_rows,
            "feiten": [{"entity": "sensor.batterijplan_pro_auto_bron", "kort": "Auto laadt via"}]},
           {"type": "tegel", "naam": "Batterijen", "som": "eenheden", "rows": oud_mt_vertaald(mt, t), "info": "Per batterij zie je wat Pro hem nu laat doen, hoeveel stroom erin past, hoeveel hij gebruikt is en hoe warm hij is. Wordt een batterij te warm, dan staat er 'ontlast: te warm' en neemt een andere batterij het over. Vanaf welke temperatuur dat gebeurt, kies je onder Meer, bij Te warm vanaf."},
           *([apparaten] if met_nieuw else []),
           *([meldingen_tegel] if met_nieuw else []),
           {"type": "kop", "naam": "Batterij, regels en back-up"}]
    # Basis is vijf tegels: Contract, Laadpaal / auto (ja of nee), Batterijen, Aansluiten op EMS en Meldingen. Ze komen uit Standaard (Batterijen, Meldingen) of zijn nieuw
    # (Laadpaal / auto, Aansluiten op EMS op het echte scherm); de tegel Vlaanderen van Basis verhuist naar Expert (daar stond al een tegel Vlaanderen): niets verdwijnt.
    basis_secties = secties("Basis")
    (n0, s0, rows0), (n1, s1, rows1) = basis_secties[0], basis_secties[1]  # Contract, Vlaanderen (de schakelaar Vlaanderen)
    regel_auto = ent(C.CONF_RULE_EV)
    bat_tegel = next(i for i in std if i.get("naam") == "Batterijen")
    laadpaal_rij = {"entity": regel_auto, "name": "Rekening houden met de auto"}  # a plain name, not the technical name of the switch
    bij_auto = ent(C.CONF_EV_HOUSE)
    auto_rijen: list[dict[str, Any]] = []
    soms = {"Batterij": "batterijen", "Regels": "regels", "Back-up": "backup"}
    std_rest = [i for i in std if i is not bat_tegel and i not in (meldingen_tegel, EMS_TEGEL)]
    std[:] = std_rest
    for n, s, rows in secties("Standaard"):
        if n == "Regels":
            auto_rijen = [r for r in rows if r.get("entity") == bij_auto]
            rows = [r for r in rows if r.get("entity") not in (regel_auto, bij_auto)]  # de schakelaar Auto laadt verhuist naar de tegel Laadpaal / auto in Basis
        it = {"type": "tegel", "naam": s["name"], "som": soms.get(n, "algemeen"), "rows": knop(n, s["name"], rows)}
        if n == "Batterij":
            tot = next((r.get("totaal") for r in rows if r.get("type") == "batterijen"), None)
            if tot:
                it["feiten"] = [{"entity": tot, "kort": "Samen bruikbaar"}]
        std.append(it)
    laadpaal = {"type": "tegel", "naam": LAADPAAL_NAAM, "som": "algemeen", "info": LAADPAAL_INFO, "rows": knop("Laadpaal / auto", LAADPAAL_NAAM, [laadpaal_rij, *auto_rijen])}
    stap1 = contract_stap1(rows0, tr, t) if met_nieuw else rows0  # stap 1 van het contract; de knop Contract aanpassen opent de tegel Contractmodel (stap 2)
    basis = [{"type": "tegel", "naam": s0["name"], "som": "algemeen", "rows": knop(n0, s0["name"], stap1), "feiten": feiten(s0["name"], FEITEN.get(n0), tr)}, laadpaal, bat_tegel,
             *([EMS_TEGEL] if met_nieuw else []), *([meldingen_tegel] if met_nieuw else []), check_tegel]
    nieuw.insert(0, {"naam": tabs["Basis"]["naam"], "sub": tabs["Basis"].get("sub", ""), "info": tabs["Basis"].get("info", ""), "items": basis})
    nieuw.append({"naam": tabs["Standaard"]["naam"], "sub": tabs["Standaard"].get("sub", ""), "info": tabs["Standaard"].get("info", ""), "items": std})
    # Expert: een tegel bij veel instellingen, een kaart bij een paar; de gestippelde knop onderaan
    exp, stip = [], []
    for n, s, rows in secties("Expert"):
        knoppen = [r for r in rows if r.get("type") == "knop" and r.get("stijl") == "stippel"]
        rest = [r for r in rows if r not in knoppen]
        stip += [{"type": "knopstip", "naam": r.get("name", ""), "rows": [r]} for r in knoppen]
        if met_nieuw and n == "Dynamisch contract":  # the tile Dynamisch contract is replaced by the tile Contractmodel (on the real screen since 21-11-2026)
            ct = contractmodel_tegel(rest, tr, t, rows0)
            ct["rows"] = knop("Contractmodel", t(ct["naam"]), ct["rows"])
            ct["verborgen"] = True  # niet meer in het overzicht van Expert: alleen te openen met Contract aanpassen in de tegel Contract (stap 1); geen instelling verdwijnt
            exp.append(ct)
            continue
        if n == "Vlaanderen":
            rest = [*rows1, *rest]  # (23-11-2026) de schakelaar Vlaanderen stond in Basis; die tegel is weg, de schakelaar staat nu bovenaan deze tegel
        rest = knop(n, s["name"], ui_ronde(n, rest, t, s["name"]))
        tegel = {"type": "tegel", "naam": s["name"], "som": "algemeen", "rows": rest, "feiten": feiten(s["name"], FEITEN.get(n), tr)}
        if n == "Vlaanderen":  # the Belgian tile: hidden elsewhere, the same rule as in Basis
            tegel.update(volgt_blokken(("regio", "capaciteit")))
        if n == NOM_NAAM:  # the explanation: NOM is a notion and an aim, not a norm
            tegel["info"] = NOM_UITLEG
        exp.append(tegel)
        if n == "Batterij en plan":  # the switch Slijtage verdelen is a tile of its own with a pop-up
            exp.append(wissel_tegel)
        if n == "Vlaanderen":  # the tile Experimenten next to Vlaanderen
            exp.append({**EXPERIMENTEN_TEGEL, "rows": knop("Experimenten", t("Experimenten"), EXPERIMENTEN_TEGEL["rows"])})
    nieuw.append({"naam": tabs["Expert"]["naam"], "sub": tabs["Expert"].get("sub", ""), "info": tabs["Expert"].get("info", ""), "items": exp + stip})
    kaart = {"type": soort, "title": inst["title"], "icon": inst["icon"], "taal": inst["taal"], "tabs": nieuw}
    return kaart if lang == "nl" else TT.vertaal(kaart, t)


def sens_echt_melding(knoppen, kn_sens):
    """De entiteit waarvan een lege waarde de stip geeft: die van de knop Sensoren (die verdwijnt), of die al op de knop Instellingen stond."""
    return kn_sens.get("melding") or next((b.get("melding") for b in knoppen if b["naam"] == "instellingen" and b.get("melding")), "text.batterijplan_pro_sensor_net")


def rapport_kaart(taal: str, soort: str) -> dict[str, Any]:
    """Het venster Rapport: het element Rapport met Melden en zonder het blok Back-up (back-up is een tegel in Instellingen). ``soort``: het voorvoegsel van het element."""
    return {"type": soort + "rapport", "taal": taal, "uitvoering": "sensor.batterijplan_pro_uitvoering", "backup": "sensor.batterijplan_pro_laatste_backup"}


def pas_toe(cfg: dict[str, Any], oud_rijen: list[dict[str, Any]], nieuw: bool, voorvoegsel: str, tegels: str, echt: bool = False, tr: dict[str, Any] | None = None, lang: str = "nl",
            units: Any = ("MT1", "MT2")) -> None:
    """Zet de knoppenrij van ``cfg`` (de uitkomst van ``dashboard.build('nl')``) in de nieuwe vorm, ter plaatse: de knop Rapport opent het venster Rapport, de knop Instellingen toont de tegels, de knop
    Sensoren verdwijnt (alles ervan staat in de tegels; de stip bij een lege netsensor verhuist naar Instellingen) en de knop Capaciteit is een experiment. ``voorvoegsel``: "custom:batterijplanpro-" of
    "custom:batterijplan-pro-proef-" (de elementen)."""
    knoppen = next(o for o in walk(cfg) if isinstance(o, dict) and isinstance(o.get("knoppen"), list))["knoppen"]
    kn_inst = next(b for b in knoppen if b["naam"] == "instellingen")
    kn_sens = next(b for b in knoppen if b["naam"] == "sensoren")
    inst = next(c for c in walk(kn_inst) if isinstance(c, dict) and str(c.get("type", "")).endswith("-velden") and c.get("tabs"))  # het venster met de drie tabbladen (zijn titel verschilt per taal)
    sens_echt = next(c for c in walk(kn_sens) if isinstance(c, dict) and str(c.get("type", "")).endswith("-velden"))
    sens = {"rows": sens_echt["rows"], "info": sens_echt.get("info", ""), "_oud_rows": oud_rijen}
    kn_rap = next(b for b in knoppen if b["naam"] == "rapport")
    kn_rap.pop("rapport", None)
    kn_rap["breed"] = 760
    kn_rap["kaarten"] = [rapport_kaart(inst["taal"], voorvoegsel)]
    kaart = maak(inst, sens, nieuw, tegels, echt, tr, lang)
    kn_inst["kaarten"] = [indeling.maak(kaart, tr or TR_NL, lang, units) if echt else kaart]  # het echte scherm: negen tegels per onderwerp; de tegels van vroeger zijn de bron van de rijen
    kn_inst["breed"] = 1100
    kn_inst["melding"] = kn_sens.get("melding") or kn_inst.get("melding") or "text.batterijplan_pro_sensor_net"
    for b in knoppen:
        if b["naam"] == "auto_thuisbatterij":
            b["experiment"] = EXP_AUTO
            b["auto_nodig"] = True  # (1.1.2) the button is not in the menu while Pro is sure there is no car
    knoppen[:] = [b for b in knoppen if b["naam"] != "sensoren"]


def oud_rijen(units: Any) -> list[dict[str, Any]]:
    """The rows per battery of the tile Batterijen: the two of the old window and, for every further battery that is there, the same four rows."""
    uit = list(OUD_MT_RIJEN)
    if "MT2" not in units:  # a new installation with one battery: no rows of a second one
        uit = [r for r in uit if not (str(r.get("entity", "")).endswith("_mt2") or r.get("name") == "Batterij 2")]
    for u in units:
        if u in ("MT1", "MT2"):
            continue
        k, naam = u.lower(), f"Batterij {u[2:]}"
        uit.append({"type": "section", "name": naam})
        uit += [{"entity": f"sensor.batterijplan_pro_{soort}_{k}", "name": f"{naam} – {wat}"} for soort, wat in (("bruikbaar", "Bruikbare capaciteit"), ("eenheid", "Pro laat hem nu doen"),
                ("slijtage", "Slijtage (30 dagen)"), ("grenzen", "In gebruik"), ("temperatuur", "Celtemperatuur"))]
    return uit


def echt(cfg: dict[str, Any], tr: dict[str, Any] | None = None, lang: str = "nl", units: Any = ("MT1", "MT2")) -> None:
    """Het echte scherm: de nieuwe vorm met alle tegels van het voorbeeldbord (Contractmodel, Batterijprofielen en Meldingen sinds 21-11-2026), sinds 21-11-2026 ook in het Engels en het Duits."""
    if tr and lang == "nl":
        TR_NL.update(tr)  # the names of the settings of the tile Contractmodel come from the Dutch translation
    pas_toe(cfg, oud_rijen(units), True, "custom:batterijplanpro-", ECHT_TEGELS, True, tr or TR_NL, lang, units)
