"""Instellingen in tegelvorm, en het venster Rapport en de knoppenrij daarbij : dezelfde opbouw voor het proefbord en het echte scherm (no Home Assistant imports).

Eerst stond dit als script op het proefbord (``batterijplan_pro_docs/proefbord/maak_tegels_instellingen.py``); nu staat het hier, zodat het echte scherm (``dashboard.build``) en het proefbord
(dat script, een dunne aanroep van dit bestand) uit een en dezelfde code komen. Sinds 21-11-2026 hebben het proefbord en het echte scherm dezelfde tegels (Contractmodel, Batterijprofielen en Meldingen ook);
het enige verschil is de Simulatie in de tekst en de kaart van Batterijprofielen, die alleen op het proefbord staat.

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
    from . import contractmodel, leveranciers, meldingen
    from . import settings as SET
    from . import tegels_tekst as TT
except ImportError:  # pragma: no cover
    import const as C  # type: ignore[no-redef]
    import contractmodel  # type: ignore[no-redef]
    import leveranciers  # type: ignore[no-redef]
    import meldingen  # type: ignore[no-redef]
    import settings as SET  # type: ignore[no-redef]
    import tegels_tekst as TT  # type: ignore[no-redef]

OUD_MT_RIJEN: list[dict[str, Any]] = [{'type': 'section', 'name': 'Batterij 1'}, {'entity': 'sensor.batterijplan_pro_bruikbaar_mt1', 'name': 'Batterij 1 – Bruikbare capaciteit'}, {'entity': 'sensor.batterijplan_pro_eenheid_mt1', 'name': 'Batterij 1 – Pro laat hem nu doen'}, {'entity': 'sensor.batterijplan_pro_slijtage_mt1', 'name': 'Batterij 1 – Slijtage (30 dagen)'}, {'entity': 'sensor.batterijplan_pro_grenzen_mt1', 'name': 'Batterij 1 – In gebruik'}, {'entity': 'sensor.batterijplan_pro_temperatuur_mt1', 'name': 'Batterij 1 – Celtemperatuur'}, {'type': 'section', 'name': 'Batterij 2'}, {'entity': 'sensor.batterijplan_pro_bruikbaar_mt2', 'name': 'Batterij 2 – Bruikbare capaciteit'}, {'entity': 'sensor.batterijplan_pro_eenheid_mt2', 'name': 'Batterij 2 – Pro laat hem nu doen'}, {'entity': 'sensor.batterijplan_pro_slijtage_mt2', 'name': 'Batterij 2 – Slijtage (30 dagen)'}, {'entity': 'sensor.batterijplan_pro_grenzen_mt2', 'name': 'Batterij 2 – In gebruik'}, {'entity': 'sensor.batterijplan_pro_temperatuur_mt2', 'name': 'Batterij 2 – Celtemperatuur'}]  # de rijen per batterij van het oude venster Sensoren (MT1, MT2): de tegel Batterijen


TYPE_TEGELS = "custom:batterijplan-pro-proef-tegels"  # het element van het proefbord; het echte scherm gebruikt "custom:batterijplanpro-tegels" (zie ECHT_TEGELS)
ECHT_TEGELS = "custom:batterijplanpro-tegels"
VOET = {"naam": "Instelscherm van Home Assistant", "pad": "/config/integrations/integration/batterijplan_pro"}
KORT = {  # korte naam voor de samenvattingsregel en de waarschuwing (alleen waar de volledige naam te lang is)
    "text.batterijplan_pro_sensor_net": "Netsensor", "text.batterijplan_pro_sensor_zon": "Zonsensor", "text.batterijplan_pro_sensor_ev": "Laadpaalsensor", "text.batterijplan_pro_sensor_warmtepomp": "Warmtepompsensor",
    "text.batterijplan_pro_sensor_ev_aan": "Aan/uit-sensor", "text.batterijplan_pro_sensor_zon_vandaag": "Zonvoorspelling vandaag", "text.batterijplan_pro_sensor_zon_morgen": "Zonvoorspelling morgen",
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
EXPERIMENTEN_TEGEL = {"type": "tegel", "naam": "Experimenten", "som": "regels", "rows": [
    {"entity": EXP_AUTO, "name": "Auto uit thuisbatterij (knop in het menu)", "hint": "Aan en Pro op Sturen: de thuisbatterij ontlaadt 's nachts echt voor het huis en de auto, als EV-Control Pro de auto zo plant. Uit of in Schaduw: Pro rekent alleen."},
    {"entity": EXP_SLIJT, "name": "Batterijen afwisselen (tegel in Instellingen)", "hint": "De verdeling over de batterijen is nieuw (20-11-2026)."}],
    "info": "Onderdelen die Pro nog uitprobeert. Met de schakelaar bepaal je of zo'n onderdeel in het menu staat. Alleen het menu verandert: het onderdeel zelf blijft werken. Staat een schakelaar uit, dan verdwijnt de knop of tegel; zet je hem weer aan, dan is hij terug. Uitzondering: bij Auto uit thuisbatterij zet de schakelaar ook het sturen aan. Experimenten nu: de knop Auto uit thuisbatterij en de tegel Batterijen afwisselen."}
WISSEL_TEGEL = {"type": "tegel", "naam": "Batterijen afwisselen", "som": "wissel", "element": "wissel", "experiment": EXP_SLIJT,
                "info": "Bij weinig vraag werkt één batterij; bij meer vraag komen er batterijen bij. Welke batterij voorgaat, wisselt per dag of per week (jouw keuze). Kent Pro de cycli van alle batterijen en kunnen ze evenveel vermogen leveren, dan gaat de batterij met de minste cycli vaker voorop."}


APPARATEN_INFO = ("Per batterij die Pro vindt: welk profiel erbij hoort, hoe Pro hem aanstuurt (instelpunt, geforceerd laden of ontladen, werkmodus met grenzen, of alleen uitlezen), hoe snel hij reageert en of Nul op de Meter per seconde kan of alleen per kwartier. "
                  "Wat Pro niet weet, staat er als onbekend, vul in; Pro rekent nooit met een verzonnen getal. Een apparaat van een onbekend model beschrijf je hier zelf")
APPARATEN_EXT = ", en onder Simulatie bootst Pro batterijen na om te laten zien wat het zou schrijven. In de simulatie wordt nooit iets naar een batterij gestuurd. (klus G, alleen proefbord)"
APPARATEN_INFO_PROEF = APPARATEN_INFO + APPARATEN_EXT
APPARATEN_INFO_ECHT = APPARATEN_INFO + "."  # (21-11-2026) the simulation (imitation batteries) stays on the demo board only
APPARATEN_TEGEL = {"type": "tegel", "naam": "Batterijprofielen", "som": "apparaten", "element": "apparaten", "info": APPARATEN_INFO_PROEF}

MELDINGEN_TEGEL = {"type": "tegel", "naam": "Meldingen", "som": "meldingen", "element": "meldingen", "breed": 900,
                   "info": ("Pro stuurt meldingen naar de mobiele app: bij problemen (sensor of bron weg, netmeter weg, batterij niet bereikbaar, opdracht niet uitgevoerd, besparing onder Nul op de Meter) en elke dag een korte update. "
                            "Je kiest de toestellen, zet elke soort melding apart aan of uit en stelt het tijdstip van de update in. Elke melding komt één keer, daarna volgt een melding als het weer goed is. "
                            "Zonder gekozen toestel wordt er niets verstuurd. Tik op een melding en het juiste venster van Pro opent.")}

EMS_TEGEL = {"type": "tegel", "naam": "Aansluiten op EMS", "som": "ems", "element": "ems",  # koppeling v1.1 stap A : alleen op het proefbord
             "info": ("Pro kan zijn gegevens delen met andere SatScan-apps (het EMS) en de capaciteit en de cycli van de batterijen daar lezen. Standaard staat dit uit: dan werkt Pro zoals altijd, zonder extra sensoren en zonder iets van andere apps te lezen. "
                      "Vindt Pro een andere SatScan-app, dan vraagt hij of hij mag aansluiten; bij nee blijft het uit en vraagt hij het niet nog eens. Pro publiceert en leest alleen: er wordt niets mee aangestuurd.")}

LAADPAAL_NAAM = "Laadpaal / auto"
LAADPAAL_INFO = ("Heb je een laadpaal of een elektrische auto? Zet dit dan op ja: Pro houdt er dan rekening mee dat de batterij niet leegloopt in je auto zolang die laadt. Heb je geen auto, zet het dan op nee. "
                 "Welke sensor de laadpaal meldt kies je onder Sensoren, de drempels (wanneer de auto \"laadt\") staan onder Expert, Auto laadt.")

NOM_NAAM = "Nul op de Meter"
NOM_UITLEG = ("**NOM (Nul op de Meter)** is een begrip en een streven, geen norm die altijd gehaald wordt. De batterij probeert wat het huis van het net haalt zo dicht mogelijk bij nul te houden. "
              "Het verbruik van een huis is niet fijn te voorspellen en de regeling reageert pas als het verbruik verandert. De meter schommelt dus rond nul en dat is normaal.")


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
    """de gegevens voor de knop Terug naar standaard in de pop-up van een tegel met een element van zichzelf (Slijtage verdelen, Meldingen): de teksten en wat er teruggezet
    wordt, op de tegel zelf. ``rows``: de instellingen van Pro die teruggaan (met hun standaardwaarde uit const.DEFAULTS); ``meldingen_std``: de keuzes van de meldingen. Zonder deze gegevens op de tegel (het echte scherm) geen knop."""
    d = {k: v for k, v in standaard_teksten(naam, t, naam_nl).items() if k != "name"}
    if rows:
        d["acties"] = standaard_knop(rows, naam, t, naam_nl)["acties"]
    if meldingen_std:
        d["meldingen"] = meldingen_std
    return d


def standaard_knop(rows, naam=None, t=None, naam_nl=None):
    """de knop Terug naar standaard onderaan de pop-up van een tegel: elke
    instelling van de tegel gaat terug op zijn standaardwaarde (uit const.DEFAULTS). Vraagt eerst bevestiging. Geeft None als de tegel geen instelling met een standaardwaarde heeft."""
    naam = naam or NOM_NAAM
    t = t or (lambda s: s)
    naam_nl = naam_nl or naam  # de Nederlandse naam van de tegel beslist of het om het contract gaat; ``naam`` is de naam zoals de tegel hem toont
    acties = []
    for e in standaard_ids(rows):
        dom, _, n = e.partition(".")
        v = C.DEFAULTS[n.removeprefix("batterijplan_pro_")]
        if dom == "switch":
            acties.append({"domein": "switch", "dienst": "turn_on" if v else "turn_off", "data": {"entity_id": e}})
        elif dom == "select":
            acties.append({"domein": "select", "dienst": "select_option", "data": {"entity_id": e, "option": v}})
        else:
            acties.append({"domein": "number", "dienst": "set_value", "data": {"entity_id": e, "value": v}})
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
    """De nieuwe rijsoorten van de UI-ronde van 20-11-2026 (20-11-2026): het prijsverschil met de schakelaar erboven (punt 7), de bonus overdag met de keuze automatisch of vaste uren (punt 9);
    de schakelaar Slijtage verdelen verdwijnt uit de lijst (die wordt een tegel, punt 8)."""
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
    """The facts a tile shows; a choice comes with the words of its options in the language of the tile (30-11-2026, : else the tile showed the stored value, "dynamisch" in English)."""
    woorden = ((tr or TR_NL).get("entity") or {}).get("select") or {}
    uit = []
    for e, k in lijst or []:
        st = (woorden.get(e.split("batterijplan_pro_", 1)[-1]) or {}).get("state") if e.startswith("select.") else None
        uit.append({"entity": e, "kort": k, **({"labels": dict(st)} if st else {})})
    return uit


def rendement_rijen(d, tr):
    """(klus C, 20-11-2026) de regel Rendement heen en terug per batterij in de details van elke batterij, voor de stuurregel."""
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
                "info": t("Een profiel zet alle onderdelen van het contract in een keer op de beginwaarden van die leverancier. De waarden zijn van {stand}; een leverancier past ze vaak aan. Pas een waarde aan als jouw contract anders is.").format(stand=leveranciers.STAND),
                "blokken": cm_blokken(),
                "belasting": {land: {str(j): w for j, w in jaren.items()} for land, jaren in C.TAXES.items()},  # (besluit B) wat Pro zelf invult bij Geen profiel (eigen invoer)
                "profielen": [{"naam": n, **({"label": t(n)} if t(n) != n else {}), "land": p["land"], "notitie": t(leveranciers.NOTES.get(n, "")), "waarden": {ent(k): v for k, v in leveranciers.apply(n).items()}}  # naam = de sleutel van de keuze (die blijft in elke taal), label = de naam in de taal
                              for n, p in leveranciers.PROFIELEN.items()]}

    return oud, tr, t, rij, als, niet, cm_rij


DYN = [[{"entity": "select.batterijplan_pro_contract_soort", "state": ["dynamisch"]}]]  # een rij alleen bij een dynamisch contract
VAST = [[{"entity": "select.batterijplan_pro_contract_soort", "state": ["vast"]}]]  # een rij alleen bij een vast contract
TXT_VOLGT = ("Bij een vast contract betaalt je leverancier soms een terugleverprijs die de beurs volgt. Zet dit aan als dat bij jou zo is: Pro rekent dan per kwartier met de marktprijs (zonder btw) maal de factor plus de opslag. "
             "De prijs voor stroom die je afneemt blijft vast.")
TXT_EIGEN = 'Voor een contract dat Pro nog niet kent. Kies een sensor met de prijzen per uur of per kwartier voor vandaag en morgen (zoals Nord Pool of ENTSO-e). Pro neemt de prijs over zoals de sensor hem geeft, alles inbegrepen, en rekent er geen belasting, opslag of btw bij. Heeft de sensor geen prijzen vooruit, dan gebruikt Pro hem niet en rekent het gewoon zelf. Leeg laten = Pro rekent zelf.'
TXT_FACTOR = "De factor op de marktprijs. 1,00 is de marktprijs zelf; 0,94 betekent 94 % van de marktprijs. Je vindt hem in de voorwaarden van je contract."
TXT_OPSLAG_CT = ("Het bedrag in cent per kWh dat erbij komt (plus) of eraf gaat (min), bijvoorbeeld −1,133. Pro rekent per kwartier: marktprijs maal factor plus opslag. "
                 "Is de uitkomst negatief, dan levert de batterij niet terug en gaat het zonne-overschot de batterij in.")
PRO_BRON = ("Pro vult dit zelf in: het land uit Home Assistant, wat de prijs bevat uit de instelling van Nord Pool, de btw en de energiebelasting uit de tabel van Pro voor jouw land en dit jaar. "
            "Pas het alleen aan als je contract echt anders is; dan staat er eigen waarde.")


def contract_stap1(rows0, tr=None, t=None):
    """Stap 1 in de tegel Contract (Basis): alleen wat op de eerste bladzijde van je contract staat. Soort contract en ingangsdatum;
    bij dynamisch de leverancier (het profiel vult de rest) en alleen zonder profiel de opslag en de teruglevering; bij vast de rijen zoals 2.x (tarief, prijzen, terugleververgoeding);
    in Belgie de regio. Wat Pro zelf vindt (land, wat de prijs bevat) staat in stap 2; de knop Contract aanpassen opent de tegel Contractmodel. Er verdwijnt geen instelling."""
    oud, tr, t, rij, als, niet, cm_rij = _cm_hulp(rows0, tr, t)
    naar_stap2 = {ent("prijs_basis"), ent("prijs_land"), ent("leverancier")}  # land en prijsbasis: Door Pro ingevuld; de leverancier: de profielkeuze hieronder
    eerst = [r for r in rows0 if r.get("entity") in (ent("contract_soort"), ent("contract_start"))]
    vast = [{**r, "toon": {"als": VAST}} for r in rows0 if r.get("entity") and r.get("entity") not in naar_stap2 and r not in eerst]  # alleen bij vast (bij dynamisch niet zichtbaar, docs 25)
    namen = list(leveranciers.PROFIELEN)
    geen_profiel = [[*DYN[0], als("leverancier", "", "unknown")], [*DYN[0], niet("leverancier", *namen)]]  # Geen profiel (eigen invoer) of een eigen naam: de opslag en de teruglevering
    lev = {**cm_rij(), "toon": {"als": DYN}}
    vrij = [{**r, "toon": {"als": geen_profiel}} for r in rows0 if r.get("entity") == ent("leverancier")]  # zonder profiel: een eigen naam van de leverancier (alleen ter info), zoals voorheen
    eigen = [*vrij, rij("opslag", "", geen_profiel), rij("teruglever_basis", "", geen_profiel, name="Waarover je betaald wordt"),
             rij("teruglever_toeslag", "", [[*g, als("teruglever_basis", "markt_opslag", "afname_zonder_eb", "automatisch")] for g in geen_profiel])]
    regio = {"type": "regio", "name": "Regio", "vl": ent("vlaanderen"), "volg": [ent("vlaanderen")], "toon": {"als": [[{"entity": "@land", "state": ["be"]}]]},
             "info": "Vlaanderen betaalt mee op de maandpiek (capaciteitstarief); Wallonië heeft een tijdsafhankelijk nettarief."}
    knop = {"type": "knop", "stijl": "stippel", "name": "Contract aanpassen", "knop": "Contract aanpassen", "tegel": t("Contractmodel"),
            "uitleg": t("Alle onderdelen van je contract: afname, teruglevering, bonus, bodem, nettarief, vaste vergoeding en wat Pro zelf invult. Alleen nodig als je contract afwijkt van het profiel.")}
    vast_volgt = [[*VAST[0], als("teruglever_volgt_beurs", "on")]]
    volgt = [rij("teruglever_volgt_beurs", "", VAST, info=TXT_VOLGT), rij("teruglever_factor", "", vast_volgt, info=TXT_FACTOR), rij("teruglever_opslag_ct", "", vast_volgt, info=TXT_OPSLAG_CT)]  # (1.0.1) feed-in of a fixed contract that follows the market
    eigenp = [rij(k, "", pick=True, pick_kind="prijs", info=TXT_EIGEN) for k in ("eigen_prijs_inkoop", "eigen_prijs_teruglever")]  # (1.0.1) own price sensors, any contract
    return [*eerst, lev, *eigen, *vast, *volgt, *eigenp, regio, knop]


def contractmodel_tegel(oude_rijen, tr=None, t=None, basis_rijen=None):
    """(klus F, 20-11-2026; sinds 21-11-2026 ook op het echte scherm) de tegel Contractmodel: vervangt de tegel Dynamisch contract. Elk onderdeel (blok) is alleen zichtbaar als het relevant is (land van Home Assistant,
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
                    "info": "De bonus geldt overdag. Kies Overdag = zonsopkomst tot zonsondergang (Pro rekent die tijden zelf uit voor elke dag) of vaste uren."}
    cm_rij = cm_rij_f()
    cm_rij["kolom"] = "l"  # on a wide screen the tile is in two columns: left the contract and what you pay for taking from the grid and what you are paid for feeding in (Teruglevering), right the bonus, the floor, the German rules, the network tariff, the region and the fixed fee; the rows after a row with a column stay in it
    # Soort contract staat in stap 1 (tegel Contract); hier een regel die zegt welk contract het is, en bij vast de keuze vast of variabel
    rows = [cm_rij,
            {"type": "cmkort", "name": "Je contract", "contract": ent("contract_soort"), "soort": ent("vast_soort"), "lev": ent("leverancier"), "volg": [ent("contract_soort"), ent("vast_soort"), ent("leverancier")],
             "info": "Het soort contract en de leverancier kies je in de tegel Contract (Basis). Wisselen van soort zet de regels op de standaard van dat contract."},
            {"entity": ent("alles_tonen"), "name": tr["entity"]["switch"]["alles_tonen"]["name"], "info": "Pro toont alleen de onderdelen die voor jouw land, regio en contract gelden. Met deze schakelaar zie je ze allemaal."},
            rij("vast_soort", "prijsbasis", VAST, info="Vast: een prijs voor de hele looptijd. Variabel: een prijs die de leverancier per periode aanpast; Pro rekent met de prijs die jij invult en jij houdt hem bij."),
            kop("Wat je betaalt bij afname", "afname", "l"), rij("marktprijs_factor", "afname"), rij("opslag", "afname"),
            kop("Tijdsafhankelijk nettarief", "nettarief", "r"), rij("nettarief_aan", "nettarief", info="Een bedrag per kWh bovenop de afnameprijs in bepaalde uren (hoog tarief) en een ander bedrag erbuiten. Alleen waar je netbeheerder dat rekent (bijvoorbeeld Wallonië of Duitsland met Modul 3)."),
            *[rij(k, "nettarief", [[als("nettarief_aan", "on")]]) for k in ("nettarief_hoog", "nettarief_laag", "nettarief_van", "nettarief_tot")],
            kop("Teruglevering", "teruglever", "l"), rij("teruglever_basis", "teruglever", name="Waarover je betaald wordt", info="Marktprijs: de kale marktprijs. Marktprijs plus toeslag: een vast bedrag erbij (of eraf: terugleverkosten). Vast: een vast bedrag per kWh. Maandindex: een bedrag dat de hele maand gelijk is. Afnameprijs zonder energiebelasting: de marktprijs met btw plus de toeslag; tot en met 31-12-2026 komt de energiebelasting erbij tot je eigen verbruik (saldering)."),
            rij("marktprijs_factor_terug", "teruglever", [*basis_toeslag, [als("teruglever_basis", "markt")]]),
            rij("teruglever_toeslag", "teruglever", basis_toeslag), rij("toeslag_trap_kwh", "teruglever", basis_toeslag, nul="geen plafond", info="Sommige contracten betalen tot een aantal kWh teruglevering per jaar een toeslag en daarboven een andere. Zonder plafond (een toeslag voor alle teruglevering) laat je dit op 0 staan; dan staat er geen plafond."),
            rij("toeslag_boven", "teruglever", [[als("teruglever_basis", "markt_opslag"), niet("toeslag_trap_kwh", 0)], [als("teruglever_basis", "automatisch"), niet_land("de"), niet("toeslag_trap_kwh", 0)]]),
            rij("teruglever_opslag_pct", "teruglever", [[als("teruglever_basis", "markt", "markt_opslag", "automatisch"), als("bonus_aan", "off")]], info="Betaalt je contract bij teruglevering de marktprijs plus een percentage? Vul dat hier in. Staat de terugleverbonus hieronder aan, dan vul je het percentage daar in: deze regel verdwijnt dan, zodat het percentage maar een keer geteld wordt."),
            rij("teruglever_maandindex", "teruglever", [[als("teruglever_basis", "maandindex")]], info="Het bedrag per kWh dat de maandindex van de beurs betaalt. Pro heeft daar geen bron voor: vul de laatste bekende waarde in."),
            {**rij("teruglever_vast", "teruglever", basis_vast, info="Vast terugleveringstarief per kWh (Duitsland: de EEG-vergoeding)."), "landen": ["de"]},  # (26-11-2026) Alles tonen: alleen in Duitsland
            kop("Bonus op de teruglevering", "bonus", "r"), rij("bonus_aan", "bonus", name="Bonus gebruiken", info="Een percentage extra op de terugleververgoeding, binnen een tijdvenster en onder voorwaarden (hieronder)."),
            rij("teruglever_bonus", "bonus", bonus_aan, name="Bonus in procent"), bonusvenster,
            rij("bonus_alleen_positief", "bonus", bonus_aan, info="Aan: de bonus telt alleen als de basis (marktprijs plus toeslag) positief is. Uit: het percentage telt over de grootte van de basis."),
            rij("bonus_max_kwh", "bonus", bonus_aan, info="De bonus telt tot dit aantal kWh teruglevering per jaar. Staat dit op 0, dan is er geen plafond."),
            rij("bonus_jaar", "bonus", met_plafond, info="Welk jaar telt voor de plafonds in kWh: het kalenderjaar of het contractjaar (vanaf de ingangsdatum van je contract)."),
            rij("teruglever_beginstand_kwh", "bonus", met_plafond, info="Pro telt zelf wat je teruglevert vanaf de eerste keer dat Pro draait. Wat je daarvoor dit jaar al teruggeleverd hebt, vul je hier in."),
            rij("bonus_max_basis", "bonus", bonus_aan, info="De bonus wordt berekend over de basis tot hoogstens dit bedrag per kWh. Staat dit op 0, dan is er geen maximum."),
            rij("bonus_ook_batterij", "bonus", bonus_aan, info="Aan (standaard): de bonus telt ook als de stroom uit de batterij komt; de meter ziet het verschil niet. Uit: Pro telt de bonus alleen over het zonne-overschot."),
            kop("Teruglevering bij vast contract", "vasteterug", "r"), rij("teruglever_volgt_beurs", "vasteterug", info=TXT_VOLGT),
            rij("teruglever_factor", "vasteterug", [[als("teruglever_volgt_beurs", "on")]], info=TXT_FACTOR), rij("teruglever_opslag_ct", "vasteterug", [[als("teruglever_volgt_beurs", "on")]], info=TXT_OPSLAG_CT),
            kop("Eigen prijssensoren", "eigenprijs"), rij("eigen_prijs_inkoop", "eigenprijs", pick=True, pick_kind="prijs", info=TXT_EIGEN), rij("eigen_prijs_teruglever", "eigenprijs", pick=True, pick_kind="prijs", info=TXT_EIGEN),
            kop("Bodem bij negatieve terugleverprijs", "bodem", "r"), rij("teruglever_bodem_aan", "bodem", info="Sommige contracten betalen nooit minder dan een ondergrens, ook niet bij een negatieve marktprijs (België: nooit negatief, of minimaal 0,01)."),
            rij("teruglever_bodem", "bodem", [[als("teruglever_bodem_aan", "on")]]),
            kop("Duitsland: vaste vergoeding en invoedgrens", "eeg", "r"), rij("eeg_geen_bij_negatief", "eeg", info="Voor nieuwe installaties: geen vergoeding in kwartieren met een negatieve marktprijs."),
            rij("invoedgrens_pct", "eeg", info="De invoedgrens als percentage van het piekvermogen van je panelen (60 voor nieuwe installaties). 100 = geen grens."), rij("zon_kwp", "eeg"),
            {**kop("Door Pro ingevuld", "pro", "r"), "klap": True, "sub": "land, prijsbasis, btw en energiebelasting", "info": PRO_BRON},  # dicht tot je erop tikt
            rij("prijs_land", "pro"), rij("prijs_basis", "pro", DYN),
            rij("btw", "pro", DYN, pro="btw"), rij("energiebelasting", "pro", DYN, pro="energiebelasting"),
            kop("Regio in België", "regio", "r"), {"type": "regio", "name": "Regio", "vl": ent("vlaanderen"), "volg": [ent("vlaanderen")], "toon": {"blok": "regio"},
                                                    "info": "Vlaanderen betaalt mee op de maandpiek (capaciteitstarief); Wallonië heeft een tijdsafhankelijk nettarief."},
            kop("Vaste vergoeding", "vast", "r"), rij("vaste_kosten_maand", "vast", info="Wat je leverancier per maand vast rekent. Het verandert geen keuze van Pro en komt dus niet in het plan; het staat hier voor het overzicht.")]
    feiten = [{"entity": ent("teruglever_basis"), "kort": "Teruglevering", "labels": dict(tr["entity"]["select"]["teruglever_basis"]["state"])}, {"entity": ent("btw"), "kort": "Btw"}, {"entity": ent("opslag"), "kort": "Opslag"}]
    return {"type": "tegel", "naam": "Contractmodel", "som": "algemeen", "breed": 1100, "rows": rows, "feiten": feiten,
            "info": "Het contract in bouwstenen: wat je betaalt bij afname, waarover je betaald wordt bij teruglevering, de bonus en zijn voorwaarden, de bodem, het nettarief en de vaste vergoeding. Elk onderdeel is alleen zichtbaar als het voor jouw land en contract geldt (of bij Alles tonen). Kies eerst je leverancier: het profiel zet alles op de beginwaarden."}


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
    """De nieuwe kaart uit de kaart Instellingen en de kaart Sensoren van het echte scherm. ``met_nieuw``: met de tegels Contractmodel, Batterijprofielen en Meldingen (alles wat het proefbord heeft).
    ``echt``: het echte scherm, sinds 21-11-2026 met dezelfde tegels als het proefbord; het enige verschil is de tekst van Batterijprofielen zonder de Simulatie (die blijft op het proefbord).
    ``lang``, ``tr``: de taal en de vertaalbestanden ervan . ``inst`` en ``sens`` komen dan al in die taal uit ``dashboard.build_basis``;
    wat alleen in dit bestand staat wordt vertaald door ``tegels_tekst``. De onderdelen worden op hun plaats herkend (``NL_SECTIES``), want hun namen verschillen per taal."""
    t = TT.vertaler(lang)
    assert len(inst["tabs"]) == len(TABS_NL), "Basis, Standaard en Expert"
    tabs = dict(zip(TABS_NL, inst["tabs"]))

    def secties(tab):  # [(Nederlandse naam, sectierij, rijen)] van een tabblad
        lijst = [(s, rows) for s, rows in split(tabs[tab]["rows"]) if s]
        assert len(lijst) == len(NL_SECTIES[tab]), (tab, [s["name"] for s, _ in lijst])
        return [(n, s, rows) for n, (s, rows) in zip(NL_SECTIES[tab], lijst)]

    nieuw = []
    knop = lambda n, naam, r: met_standaard(naam, r, t, n)  # Terug naar standaard in elke tegel met instellingen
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
    std = [{"type": "kop", "naam": "Sensoren en bronnen"},
           {"type": "tegel", "naam": "Bronnen", "element": "bronnen", "som": "bronnen"},
           {"type": "tegel", "naam": "Sensoren", "som": "sensoren", "breed": 900, "info": sens.get("info", ""), "rows": sensor_rows,
            "feiten": [{"entity": "sensor.batterijplan_pro_auto_bron", "kort": "Auto laadt via"}]},
           {"type": "tegel", "naam": "Batterijen", "som": "eenheden", "rows": oud_mt_vertaald(mt, t), "info": "Per batterij: wat Pro hem nu laat doen, de bruikbare capaciteit, de slijtage, de grenzen waarmee Pro rekent en de celtemperatuur (de hoogste cel in °C, of geen sensor). Wordt een batterij te warm, dan staat er ontlast: te warm; de grens stel je in bij Batterijen afwisselen (Expert)."},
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
             *([EMS_TEGEL] if met_nieuw else []), *([meldingen_tegel] if met_nieuw else [])]
    nieuw.insert(0, {"naam": tabs["Basis"]["naam"], "sub": tabs["Basis"].get("sub", ""), "info": tabs["Basis"].get("info", ""), "items": basis})
    nieuw.append({"naam": tabs["Standaard"]["naam"], "sub": tabs["Standaard"].get("sub", ""), "info": tabs["Standaard"].get("info", ""), "items": std})
    # Expert: een tegel bij veel instellingen, een kaart bij een paar; de gestippelde knop onderaan
    exp, stip = [], []
    for n, s, rows in secties("Expert"):
        knoppen = [r for r in rows if r.get("type") == "knop" and r.get("stijl") == "stippel"]
        rest = [r for r in rows if r not in knoppen]
        stip += [{"type": "knopstip", "naam": r.get("name", ""), "rows": [r]} for r in knoppen]
        if met_nieuw and n == "Dynamisch contract":  # (klus F, 20-11-2026) the tile Dynamisch contract is replaced by the tile Contractmodel (on the real screen since 21-11-2026)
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
        if n == NOM_NAAM:  # (UI-ronde punt 11) the explanation: NOM is a notion and an aim, not a norm
            tegel["info"] = NOM_UITLEG
        exp.append(tegel)
        if n == "Batterij en plan":  # (UI-ronde 20-11-2026, punt 8) the switch Slijtage verdelen is a tile of its own with a pop-up
            exp.append(wissel_tegel)
        if n == "Vlaanderen":  # (UI-ronde punt 6) the tile Experimenten next to Vlaanderen
            exp.append({**EXPERIMENTEN_TEGEL, "rows": knop("Experimenten", t("Experimenten"), EXPERIMENTEN_TEGEL["rows"])})
    nieuw.append({"naam": tabs["Expert"]["naam"], "sub": tabs["Expert"].get("sub", ""), "info": tabs["Expert"].get("info", ""), "items": exp + stip})
    kaart = {"type": soort, "title": inst["title"], "icon": inst["icon"], "taal": inst["taal"], "foot": VOET, "tabs": nieuw}
    return kaart if lang == "nl" else TT.vertaal(kaart, t)


def sens_echt_melding(knoppen, kn_sens):
    """De entiteit waarvan een lege waarde de stip geeft: die van de knop Sensoren (die verdwijnt), of die al op de knop Instellingen stond."""
    return kn_sens.get("melding") or next((b.get("melding") for b in knoppen if b["naam"] == "instellingen" and b.get("melding")), "text.batterijplan_pro_sensor_net")


def rapport_kaart(taal: str, soort: str) -> dict[str, Any]:
    """Het venster Rapport: het element Rapport met Melden en zonder het blok Back-up (back-up is een tegel in Instellingen). ``soort``: het voorvoegsel van het element."""
    return {"type": soort + "rapport", "taal": taal, "uitvoering": "sensor.batterijplan_pro_uitvoering", "backup": "sensor.batterijplan_pro_laatste_backup"}


def pas_toe(cfg: dict[str, Any], oud_rijen: list[dict[str, Any]], nieuw: bool, voorvoegsel: str, tegels: str, echt: bool = False, tr: dict[str, Any] | None = None, lang: str = "nl") -> None:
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
    kn_inst["kaarten"] = [maak(inst, sens, nieuw, tegels, echt, tr, lang)]
    kn_inst["breed"] = 1100
    kn_inst["melding"] = kn_sens.get("melding") or kn_inst.get("melding") or "text.batterijplan_pro_sensor_net"
    for b in knoppen:
        if b["naam"] == "auto_thuisbatterij":
            b["experiment"] = EXP_AUTO
    knoppen[:] = [b for b in knoppen if b["naam"] != "sensoren"]


def oud_rijen(units: Any) -> list[dict[str, Any]]:
    """The rows per battery of the tile Batterijen: the two of the old window and, for every further battery that is there, the same four rows."""
    uit = list(OUD_MT_RIJEN)
    if "MT2" not in units:  # (punt 15) a new installation with one battery: no rows of a second one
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
    """Het echte scherm: de nieuwe vorm met alle tegels van het proefbord , sinds 21-11-2026 ook in het Engels en het Duits."""
    if tr and lang == "nl":
        TR_NL.update(tr)  # the names of the settings of the tile Contractmodel come from the Dutch translation
    pas_toe(cfg, oud_rijen(units), True, "custom:batterijplanpro-", ECHT_TEGELS, True, tr or TR_NL, lang)
