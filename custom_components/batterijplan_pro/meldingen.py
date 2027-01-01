"""Messages to the mobile app (no Home Assistant imports): what is told, when, to whom and in which words.

Three parts live here:

* ``Meldingen``: the choices of the user (the phones, one switch per kind of problem, the daily update and its time), kept in Pro's own storage together with what was already told;
* ``Demping``: the damping, so that the same problem is not told again and again: a problem must last a while, it is told once, and when it is over Pro tells that it is fine again. What
  was told is kept in storage, so a restart does not tell a lasting problem a second time;
* the words (NL, EN, DE) of every message, the daily update and the summary of the plan for today.

Nothing here sends anything: ``pushmelding.py`` is the one place that does, and only to a phone the user chose.
"""
from __future__ import annotations

import re
from datetime import datetime
from typing import Any

try:  # package import (Home Assistant) or flat import (offline tests)
    from . import tijd, vraag
except ImportError:  # pragma: no cover
    import tijd  # type: ignore[no-redef]
    import vraag  # type: ignore[no-redef]

SOORTEN = ("gestopt", "bron", "netmeter", "batterij", "sturing", "volgt_niet", "geen_sturing", "onder_nom")  # the kinds of problem, each with its own switch
WACHT_S = {"bron": 120.0, "netmeter": 300.0, "batterij": 600.0, "sturing": 300.0, "volgt_niet": 300.0, "geen_sturing": 600.0, "onder_nom": 0.0, "gestopt": 0.0}  # how long a problem must last before it is told (a blink is no problem)
WACHT_KEY = {"bron:net": 300.0, "bron:laadpaal": 600.0, "bron:prijs": 2700.0, "netmeter:uitval": 120.0}  # one problem with its own wait: an ESPHome update of the meter, a charger that sleeps, prices that Pro reads again every half hour
PER_BATTERIJ = ("batterij", "sturing", "volgt_niet")  # the kinds that are about one battery, what comes first goes first: one cause gives one message
MIN_TUSSEN_S = 1800.0  # the same problem is not told again within this time after it was told (a problem that comes and goes)
NOM_DREMPEL_EUR = 0.10  # "under Zero on the Meter": the last two days together (net saving plus the value of the stored charge) more than this much dearer than Zero on the Meter


def gelijk(voordeel: float) -> bool:
    """(21-12-2026) Display only: a day difference of -0.01 .. -0.04 euro (after the stored charge is counted) is shown as "no difference"; plus amounts are always shown."""
    r = round(float(voordeel), 2)
    return -0.04 <= r <= 0.0


def onder_nom(gisteren: dict[str, Any], eergisteren: dict[str, Any] | None) -> tuple[bool, float | None, int]:
    """(1.0.1) The message "under Zero on the Meter" judges yesterday and the day before TOGETHER (the plan looks 24-48 hours ahead: a cost on day 1 may pay on day 2). Each argument is
    ``Engine.melding_dag`` of that day. Returns (judged, amount, days): ``judged`` False = yesterday compared too little, the state stays as it was; ``amount`` = how much dearer (None = not
    over the threshold); ``days`` = 2, or 1 when the day before has too little to compare (the first day after the installation): then only yesterday counts.
    A day with a maintenance charge (``onderhoud``) does not count: that round costs money on purpose."""
    def goed(d: dict[str, Any] | None) -> bool:
        return d is not None and not d.get("onderhoud") and d.get("voordeel") is not None and d.get("vergeleken", 0) >= MIN_KWARTIEREN
    if not goed(gisteren):
        return False, None, 1
    dagen = 2 if goed(eergisteren) else 1
    voordeel = float(gisteren["voordeel"]) + (float(eergisteren["voordeel"]) if dagen == 2 and eergisteren is not None else 0.0)
    return True, (round(-voordeel, 2) if -voordeel > NOM_DREMPEL_EUR else None), dagen
MIN_KWARTIEREN = 48  # and at least 12 hours of yesterday compared
DEFAULT_TIJD = "08:00"
DEFAULT_PAD = "batterijplan-pro"  # the address of Pro's own dashboard (panel.DASHBOARD_URL); the card sends its own address, so the proef board gets its own
VIEW = "pro"  # the path of the one view of that dashboard (dashboard.py and the proef board): the tap goes straight to the view, so no redirect can drop the window name
MAX_TOESTELLEN = 8
DAG_VENSTER_UREN = 6  # a daily update that was due while Home Assistant was away is still sent when it starts within this many hours after the time
VENSTER = {"bron": "instellingen", "netmeter": "instellingen", "batterij": "meters", "sturing": "meters", "volgt_niet": "meters", "geen_sturing": "instellingen", "onder_nom": "opbrengst", "gestopt": "", "dag": "", "test": ""}  # the window the tap opens
_DIENST = re.compile(r"^mobile_app_[a-z0-9_]{1,80}$")
_TIJD = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
_PAD = re.compile(r"^[a-z0-9][a-z0-9-]{0,59}$")


class Meldingen:
    """The choices of the user and what was told. Nothing is sent as long as no phone is chosen."""

    def __init__(self) -> None:
        self.toestellen: list[str] = []  # the notify actions (``mobile_app_<phone>``) the user chose
        self.aan: dict[str, bool] = {s: True for s in SOORTEN}
        self.dag_aan = True
        self.dag_tijd = DEFAULT_TIJD
        self.pad = ""  # the address of the dashboard the tap opens ("" = Pro's own)
        self.laatste_dag = ""  # the day of the last daily update (ISO date)
        self.told: list[str] = []  # the problems told and not yet over
        self.last: dict[str, float] = {}  # per problem: when it was told last
        self.nom_onder: float | None = None  # the last two days together under Zero on the Meter: by how many euro (None = not)
        self.nom_dagen = 2  # how many days that amount covers (1 = only yesterday: the first day after the installation)
        self.bezorgd: dict[str, Any] | None = None  # the last message that was handed to at least one phone without an error: only {"soort", "ts"} and, when it said that the problem is over, "weer": True; never its text or the phone (None = none yet)

    # ---- storage
    def to_dict(self) -> dict[str, Any]:
        return {"toestellen": self.toestellen, "aan": self.aan, "dag_aan": self.dag_aan, "dag_tijd": self.dag_tijd, "pad": self.pad, "laatste_dag": self.laatste_dag,
                "gemeld": self.told, "laatst": self.last, "nom_onder": self.nom_onder, "nom_dagen": self.nom_dagen, "bezorgd": self.bezorgd}

    @classmethod
    def from_dict(cls, d: Any) -> "Meldingen":
        m = cls()
        d = d if isinstance(d, dict) else {}
        m.toestellen = [x for x in dict.fromkeys(str(t) for t in (d.get("toestellen") or []) if isinstance(t, str)) if _DIENST.match(x)][:MAX_TOESTELLEN]
        for k in SOORTEN:
            if isinstance((d.get("aan") or {}).get(k), bool):
                m.aan[k] = d["aan"][k]
        m.dag_aan = d["dag_aan"] if isinstance(d.get("dag_aan"), bool) else True
        m.dag_tijd = d["dag_tijd"] if isinstance(d.get("dag_tijd"), str) and _TIJD.match(d["dag_tijd"]) else DEFAULT_TIJD
        m.pad = d["pad"] if isinstance(d.get("pad"), str) and _PAD.match(d["pad"]) else ""
        m.laatste_dag = str(d.get("laatste_dag") or "")[:10]
        m.told = [k for k in (d.get("gemeld") or []) if isinstance(k, str) and k.split(":", 1)[0] in SOORTEN][:64]
        m.last = {k: float(v) for k, v in (d.get("laatst") or {}).items() if isinstance(k, str) and isinstance(v, (int, float)) and k.split(":", 1)[0] in SOORTEN}
        n = d.get("nom_onder")
        m.nom_onder = float(n) if isinstance(n, (int, float)) and not isinstance(n, bool) else None
        m.nom_dagen = 1 if d.get("nom_dagen") == 1 else 2
        b = d.get("bezorgd") if isinstance(d.get("bezorgd"), dict) else {}  # not there in a file from before 1.2.0
        m.bezorg(b.get("soort"), b.get("ts"), b.get("weer") is True)  # a file of an older version does not say whether it was over: shown as before
        return m

    def bezorg(self, soort: Any, ts: Any, weer: bool = False) -> None:
        """A message of this kind (one of ``SOORTEN``, or ``dag`` for the daily update) was handed to a phone at this moment; ``weer``: it said that the problem is over. Anything else, such as the test message, is not kept."""
        if soort in (*SOORTEN, "dag") and isinstance(ts, (int, float)) and not isinstance(ts, bool) and 0 < ts < 4e9:  # (a moment, not a damaged number)
            self.bezorgd = {"soort": soort, "ts": int(ts), **({"weer": True} if weer and soort in SOORTEN else {})}

    def zet(self, data: dict[str, Any]) -> list[str]:
        """Apply a change of the choices; only what is in ``data``. Returns the problems (empty = done); with a problem nothing is changed."""
        problems: list[str] = []
        new: dict[str, Any] = {}
        if "toestellen" in data:
            t = data["toestellen"]
            if not isinstance(t, list) or any(not isinstance(x, str) or not _DIENST.match(x) for x in t):
                problems.append("toestellen")
            elif len(set(t)) > MAX_TOESTELLEN:
                problems.append("te_veel")
            else:
                new["toestellen"] = list(dict.fromkeys(t))
        if "aan" in data:
            a = data["aan"]
            if not isinstance(a, dict) or any(k not in SOORTEN or not isinstance(v, bool) for k, v in a.items()):
                problems.append("aan")
            else:
                new["aan"] = {**self.aan, **a}
        if "dag_aan" in data:
            if isinstance(data["dag_aan"], bool):
                new["dag_aan"] = data["dag_aan"]
            else:
                problems.append("dag_aan")
        if "dag_tijd" in data:
            if isinstance(data["dag_tijd"], str) and _TIJD.match(data["dag_tijd"]):
                new["dag_tijd"] = data["dag_tijd"]
            else:
                problems.append("dag_tijd")
        if "pad" in data:
            if isinstance(data["pad"], str) and (data["pad"] == "" or _PAD.match(data["pad"])):
                new["pad"] = data["pad"]
            else:
                problems.append("pad")
        if problems:
            return problems
        for k, v in new.items():
            setattr(self, k, v)
        return []

    def actief(self) -> set[str]:
        """The kinds of problem that are told now: none as long as no phone is chosen."""
        return {k for k, v in self.aan.items() if v} if self.toestellen else set()


VRAAG_TAG = "bp_pro_gestopt"


def soort_van(key: str) -> str:
    return key.split(":", 1)[0]


def wacht_s(key: str) -> float:
    """How long this problem must last before it is told: its own wait (``WACHT_KEY``), else the one of its kind."""
    return WACHT_KEY.get(key, WACHT_S[soort_van(key)])


class Demping:
    """When to tell, once, and when to say that it is fine again. ``step(now, present, actief)`` gets the problems that exist now (key -> kind) and the kinds that are told, and returns
    the actions: ("meld", key, kind) and ("herstel", key, kind). A problem is told when it lasted ``WACHT_S`` of its kind, once, and not within ``MIN_TUSSEN_S`` of the last time it was told.
    A kind that is switched off (or no phone chosen) is not consumed: the problem is told as soon as the kind is on again and the problem is still there."""

    def __init__(self, told: Any = (), last: dict[str, float] | None = None) -> None:
        self.first: dict[str, float] = {}
        self.told: set[str] = set(told)
        self.last: dict[str, float] = dict(last or {})

    def vergeet(self, key: str) -> None:
        """It is over but not solved (the user switched Steer off): nothing is told, also not that it is fine again."""
        self.told.discard(key)
        self.first.pop(key, None)

    def step(self, now: float, present: dict[str, str], actief: set[str]) -> list[tuple[str, str, str]]:
        out: list[tuple[str, str, str]] = []
        for key, soort in present.items():
            if soort not in actief:
                self.first.pop(key, None)
                continue
            t0 = self.first.setdefault(key, now)
            if key in self.told or now - t0 < wacht_s(key) or now - self.last.get(key, -1e18) < MIN_TUSSEN_S:
                continue
            self.told.add(key)
            self.last[key] = now
            out.append(("meld", key, soort))
        for key in [k for k in self.first if k not in present]:
            del self.first[key]
        for key in sorted(self.told):
            soort = soort_van(key)
            if key not in present or soort not in actief:
                self.told.discard(key)
                if soort in actief and key not in present:
                    out.append(("herstel", key, soort))
        for key in [k for k, t in self.last.items() if now - t > 86400.0]:
            del self.last[key]
        return out


# ---- the words
_LANGS = ("nl", "en", "de")
NAMEN = {"nl": {"net": "netmeter", "zon": "zonsensor", "laadpaal": "laadpaalsensor"}, "en": {"net": "grid meter", "zon": "solar sensor", "laadpaal": "EV charger sensor"},
         "de": {"net": "Netzzähler", "zon": "Solarsensor", "laadpaal": "Ladestationssensor"}}
NOM = {"nl": "Nul op de Meter", "en": "Zero Grid", "de": "Null am Zähler"}
TXT: dict[str, dict[str, str]] = {
    "nl": {
        "bron_t": "Pro: de {naam} valt weg",
        "bron_ver": "De {naam} is al {min} minuten niet bijgewerkt.",
        "bron_weg": "De {naam} geeft geen waarde meer.",
        "bron_terug": " Pro gebruikt je eigen meting als vervanging.",
        "bron_rest": " Pro rekent verder zonder deze meting.",
        "bron_ok_t": "Pro: de {naam} werkt weer",
        "bron_ok": "De {naam} geeft weer een actuele waarde.",
        "mist_t": "Pro: je zonnemeting mist een bron",
        "mist": "Je zonnemeting mist waarschijnlijk een omvormer of bron: je levert meer terug dan zon en ontladende batterijen kunnen geven. Pro leert je huisverbruik op die momenten niet.",
        "mist_ok_t": "Pro: je zonnemeting klopt weer",
        "terug_t": "Pro: teruglevering ontbreekt waarschijnlijk",
        "terug": "Je netmeter blijft op 0 terwijl zon en batterij meer geven dan je huis kan gebruiken. Kies bij Slimme meter de sensor voor teruglevering.",
        "terug_ok_t": "Pro: de teruglevering is er weer",
        "terug_ok": "Pro ziet weer wat je teruglevert.",
        "mist_ok": "De teruglevering past weer bij je zonnemeting.",
        "netmeter_t": "Pro: de netmeter ontbreekt, batterijen op stand-by",
        "netmeter": "Pro krijgt geen waarde meer van de netmeter. De batterijen blijven veilig op stand-by tot de meting terug is.",
        "netmeter_ok_t": "Pro: de netmeter werkt weer",
        "netmeter_ok": "De netmeter geeft weer een waarde. Pro stuurt de batterijen weer.",
        "uitval_t": "Pro: stroomuitval, de batterijen draaien op noodstroom",
        "uitval": "De netmeter is weg en een batterij meldt dat hij los van het net draait. Pro stuurt nu niets en gaat vanzelf verder als de stroom terug is.",
        "uitval_ok_t": "Pro: de stroom is terug",
        "uitval_ok": "De stroomuitval is voorbij. Pro gaat weer gewoon verder.",
        "batterij_t": "Pro: batterij {naam} niet bereikbaar",
        "batterij": "Batterij {naam} is al {min} minuten niet bereikbaar of geeft geen waarde. Pro stuurt deze batterij niet tot hij terug is en plant intussen met de andere batterijen. Zodra hij terug is, rekent Pro meteen een nieuw plan.",
        "batterij_ok_t": "Pro: batterij {naam} is er weer",
        "batterij_ok": "Batterij {naam} is weer bereikbaar.",
        "sturing_t": "Pro: opdracht aan batterij {naam} niet uitgevoerd",
        "sturing": "Een opdracht van Pro aan batterij {naam} lukt niet. {wat}",
        "sturing_ok_t": "Pro: batterij {naam} luistert weer",
        "sturing_ok": "Opdrachten aan batterij {naam} komen weer aan.",
        "volgt_niet_t": "Pro: batterij {naam} volgt Pro niet",
        "volgt_niet": "Batterij {naam} doet niet wat Pro vraagt. {wat}Pro heeft het drie keer geprobeerd. Staat er een CT, de app van de fabrikant of een andere regeling aan?",
        "volgt_niet_ok_t": "Pro: batterij {naam} volgt Pro weer",
        "volgt_niet_ok": "Batterij {naam} doet weer wat Pro vraagt.",
        "een_niet_t": "Pro: batterij {naam} wordt niet gestuurd",
        "een_niet": "Sturen staat aan, maar Pro kan batterij {naam} al {min} minuten niet sturen: {reden}. De andere batterijen werken gewoon door. Open Instellingen en kies de tegel Batterijen.",
        "een_niet_ok_t": "Pro: batterij {naam} wordt weer gestuurd",
        "een_niet_ok": "Pro kan batterij {naam} weer sturen.",
        "geen_sturing_t": "Pro: geen batterij wordt gestuurd",
        "geen_sturing": "Sturen staat aan, maar Pro stuurt al {min} minuten geen enkele batterij. {reden}",
        "geen_sturing_ok_t": "Pro: stuurt weer",
        "geen_sturing_ok": "Pro stuurt weer een batterij.",
        "onder_nom_t": "Pro: twee dagen duurder dan {nom}",
        "onder_nom": "De afgelopen twee dagen was het huis met Pro {eur} duurder dan met {nom}. Kijk bij Opbrengst wat er gebeurde.",
        "onder_nom_een_t": "Pro: gisteren duurder dan {nom}",
        "onder_nom_een": "Gisteren was het huis met Pro {eur} duurder dan met {nom}. Kijk bij Opbrengst wat er gebeurde.",
        "onder_nom_ok_t": "Pro: weer beter dan {nom}",
        "onder_nom_ok": "De afgelopen twee dagen was Pro niet duurder dan {nom}.",
        "dag_t": "Pro: overzicht van gisteren",
        "dag_voor": "Gisteren {eur} {beter} dan {nom}.",
        "dag_geen": "Gisteren nog geen vergelijking met {nom}.",
        "dag_gelijk": "Gisteren gelijk aan {nom}.",
        "goedkoper": "goedkoper",
        "duurder": "duurder",
        "dag_bat": "{naam}: {inn} kWh geladen, {uit} kWh ontladen, {cyc} cycli.",
        "dag_plan": "Plan voor vandaag: {plan}.",
        "dag_plan_geen": "Plan voor vandaag: nog niet beschikbaar.",
        "laden": "laden",
        "ontladen": "ontladen",
        "vasthouden": "vasthouden",
        "test_t": "Pro: testmelding",
        "test": "Dit is een testmelding van Batterijplan Pro. Als je dit leest, komen de meldingen aan.",
    },
    "en": {
        "bron_t": "Pro: the {naam} has dropped out",
        "bron_ver": "The {naam} has not been updated for {min} minutes.",
        "bron_weg": "The {naam} no longer gives a value.",
        "bron_terug": " Pro now uses your own measurement instead.",
        "bron_rest": " Pro carries on without this measurement.",
        "bron_ok_t": "Pro: the {naam} works again",
        "bron_ok": "The {naam} gives a current value again.",
        "mist_t": "Pro: your solar measurement misses a source",
        "mist": "Your solar measurement probably misses an inverter or source: you feed in more than solar and discharging batteries can give. At those moments Pro does not learn your house use.",
        "mist_ok_t": "Pro: your solar measurement fits again",
        "terug_t": "Pro: feed-in is probably missing",
        "terug": "Your grid meter stays at 0 while solar and battery give more than your house can use. Choose the sensor for feed-in at Smart meter.",
        "terug_ok_t": "Pro: feed-in is there again",
        "terug_ok": "Pro sees again what you feed in.",
        "mist_ok": "The feed-in fits your solar measurement again.",
        "netmeter_t": "Pro: the grid meter is missing, batteries on standby",
        "netmeter": "Pro no longer gets a value from the grid meter. The batteries stay safely on standby until the measurement is back.",
        "netmeter_ok_t": "Pro: the grid meter works again",
        "netmeter_ok": "The grid meter gives a value again. Pro steers the batteries again.",
        "uitval_t": "Pro: power cut, the batteries run on emergency power",
        "uitval": "The grid meter is gone and a battery says it runs separately from the grid. Pro sends nothing now and carries on by itself when the power is back.",
        "uitval_ok_t": "Pro: the power is back",
        "uitval_ok": "The power cut is over. Pro carries on as usual.",
        "batterij_t": "Pro: battery {naam} not reachable",
        "batterij": "Battery {naam} has not been reachable, or has given no value, for {min} minutes. Pro does not steer this battery until it is back and plans with the other batteries meanwhile. As soon as it is back, Pro calculates a new plan.",
        "batterij_ok_t": "Pro: battery {naam} is back",
        "batterij_ok": "Battery {naam} is reachable again.",
        "sturing_t": "Pro: command to battery {naam} not carried out",
        "sturing": "A command from Pro to battery {naam} does not work. {wat}",
        "sturing_ok_t": "Pro: battery {naam} listens again",
        "sturing_ok": "Commands to battery {naam} arrive again.",
        "volgt_niet_t": "Pro: battery {naam} does not follow Pro",
        "volgt_niet": "Battery {naam} does not do what Pro asks. {wat}Pro tried three times. Is a CT, the maker's app or another controller switched on?",
        "volgt_niet_ok_t": "Pro: battery {naam} follows Pro again",
        "volgt_niet_ok": "Battery {naam} does what Pro asks again.",
        "een_niet_t": "Pro: battery {naam} is not steered",
        "een_niet": "Steer is on, but for {min} minutes Pro has not been able to steer battery {naam}: {reden}. The other batteries keep working as usual. Open Settings and choose the Batteries tile.",
        "een_niet_ok_t": "Pro: battery {naam} is steered again",
        "een_niet_ok": "Pro can steer battery {naam} again.",
        "geen_sturing_t": "Pro: no battery is steered",
        "geen_sturing": "Steer is on, but Pro has not steered any battery for {min} minutes. {reden}",
        "geen_sturing_ok_t": "Pro: steering again",
        "geen_sturing_ok": "Pro steers a battery again.",
        "onder_nom_t": "Pro: two days dearer than {nom}",
        "onder_nom": "Over the last two days the house was {eur} dearer with Pro than with {nom}. Look at Earnings to see what happened.",
        "onder_nom_een_t": "Pro: yesterday dearer than {nom}",
        "onder_nom_een": "Yesterday the house was {eur} dearer with Pro than with {nom}. Look at Earnings to see what happened.",
        "onder_nom_ok_t": "Pro: better than {nom} again",
        "onder_nom_ok": "Over the last two days Pro was not dearer than {nom}.",
        "dag_t": "Pro: overview of yesterday",
        "dag_voor": "Yesterday {eur} {beter} than {nom}.",
        "dag_geen": "Yesterday no comparison with {nom} yet.",
        "dag_gelijk": "Yesterday the same as {nom}.",
        "goedkoper": "cheaper",
        "duurder": "dearer",
        "dag_bat": "{naam}: {inn} kWh charged, {uit} kWh discharged, {cyc} cycles.",
        "dag_plan": "Plan for today: {plan}.",
        "dag_plan_geen": "Plan for today: not available yet.",
        "laden": "charging",
        "ontladen": "discharging",
        "vasthouden": "holding",
        "test_t": "Pro: test message",
        "test": "This is a test message from Batterijplan Pro. If you read this, the messages arrive.",
    },
    "de": {
        "bron_t": "Pro: {naam} fällt aus",
        "bron_ver": "Der {naam} wurde seit {min} Minuten nicht aktualisiert.",
        "bron_weg": "Der {naam} liefert keinen Wert mehr.",
        "bron_terug": " Pro nutzt jetzt deine eigene Messung als Ersatz.",
        "bron_rest": " Pro rechnet ohne diese Messung weiter.",
        "bron_ok_t": "Pro: {naam} funktioniert wieder",
        "bron_ok": "Der {naam} liefert wieder einen aktuellen Wert.",
        "mist_t": "Pro: deiner Solarmessung fehlt eine Quelle",
        "mist": "Deiner Solarmessung fehlt wahrscheinlich ein Wechselrichter oder eine Quelle: du speist mehr ein, als Sonne und entladende Batterien liefern können. In diesen Momenten lernt Pro deinen Hausverbrauch nicht.",
        "mist_ok_t": "Pro: deine Solarmessung passt wieder",
        "terug_t": "Pro: die Einspeisung fehlt wahrscheinlich",
        "terug": "Dein Netzzähler bleibt bei 0, während Solar und Batterie mehr liefern, als dein Haus nutzen kann. Wähle bei Stromzähler den Sensor für die Einspeisung.",
        "terug_ok_t": "Pro: die Einspeisung ist wieder da",
        "terug_ok": "Pro sieht wieder, was du einspeist.",
        "mist_ok": "Die Einspeisung passt wieder zu deiner Solarmessung.",
        "netmeter_t": "Pro: Netzzähler fehlt, Batterien im Standby",
        "netmeter": "Pro bekommt keinen Wert mehr vom Netzzähler. Die Batterien bleiben sicher im Standby, bis die Messung zurück ist.",
        "netmeter_ok_t": "Pro: Netzzähler funktioniert wieder",
        "netmeter_ok": "Der Netzzähler liefert wieder einen Wert. Pro steuert die Batterien wieder.",
        "uitval_t": "Pro: Stromausfall, die Batterien laufen mit Notstrom",
        "uitval": "Der Netzzähler ist weg und eine Batterie meldet, dass sie getrennt vom Netz läuft. Pro sendet jetzt nichts und macht von selbst weiter, wenn der Strom zurück ist.",
        "uitval_ok_t": "Pro: der Strom ist zurück",
        "uitval_ok": "Der Stromausfall ist vorbei. Pro macht normal weiter.",
        "batterij_t": "Pro: Batterie {naam} nicht erreichbar",
        "batterij": "Batterie {naam} ist seit {min} Minuten nicht erreichbar oder liefert keinen Wert. Pro steuert diese Batterie nicht, bis sie zurück ist, und plant inzwischen mit den anderen Batterien. Sobald sie zurück ist, berechnet Pro sofort einen neuen Plan.",
        "batterij_ok_t": "Pro: Batterie {naam} ist wieder da",
        "batterij_ok": "Batterie {naam} ist wieder erreichbar.",
        "sturing_t": "Pro: Befehl an Batterie {naam} nicht ausgeführt",
        "sturing": "Ein Befehl von Pro an Batterie {naam} klappt nicht. {wat}",
        "sturing_ok_t": "Pro: Batterie {naam} hört wieder zu",
        "sturing_ok": "Befehle an Batterie {naam} kommen wieder an.",
        "volgt_niet_t": "Pro: Batterie {naam} folgt Pro nicht",
        "volgt_niet": "Batterie {naam} tut nicht, was Pro verlangt. {wat}Pro hat es dreimal versucht. Ist ein CT, die App des Herstellers oder eine andere Regelung eingeschaltet?",
        "volgt_niet_ok_t": "Pro: Batterie {naam} folgt Pro wieder",
        "volgt_niet_ok": "Batterie {naam} tut wieder, was Pro verlangt.",
        "een_niet_t": "Pro: Batterie {naam} wird nicht gesteuert",
        "een_niet": "Steuern ist an, aber Pro kann Batterie {naam} seit {min} Minuten nicht steuern: {reden}. Die anderen Batterien arbeiten normal weiter. Öffne die Einstellungen und wähle die Kachel Batterien.",
        "een_niet_ok_t": "Pro: Batterie {naam} wird wieder gesteuert",
        "een_niet_ok": "Pro kann Batterie {naam} wieder steuern.",
        "geen_sturing_t": "Pro: keine Batterie wird gesteuert",
        "geen_sturing": "Steuern ist an, aber Pro steuert seit {min} Minuten keine einzige Batterie. {reden}",
        "geen_sturing_ok_t": "Pro: steuert wieder",
        "geen_sturing_ok": "Pro steuert wieder eine Batterie.",
        "onder_nom_t": "Pro: zwei Tage teurer als {nom}",
        "onder_nom": "In den letzten zwei Tagen war das Haus mit Pro {eur} teurer als mit {nom}. Schau unter Ertrag nach, was passiert ist.",
        "onder_nom_een_t": "Pro: gestern teurer als {nom}",
        "onder_nom_een": "Gestern war das Haus mit Pro {eur} teurer als mit {nom}. Schau unter Ertrag nach, was passiert ist.",
        "onder_nom_ok_t": "Pro: wieder besser als {nom}",
        "onder_nom_ok": "In den letzten zwei Tagen war Pro nicht teurer als {nom}.",
        "dag_t": "Pro: Überblick von gestern",
        "dag_voor": "Gestern {eur} {beter} als {nom}.",
        "dag_geen": "Gestern noch kein Vergleich mit {nom}.",
        "dag_gelijk": "Gestern gleich wie {nom}.",
        "goedkoper": "günstiger",
        "duurder": "teurer",
        "dag_bat": "{naam}: {inn} kWh geladen, {uit} kWh entladen, {cyc} Zyklen.",
        "dag_plan": "Plan für heute: {plan}.",
        "dag_plan_geen": "Plan für heute: noch nicht verfügbar.",
        "laden": "Laden",
        "ontladen": "Entladen",
        "vasthouden": "Halten",
        "test_t": "Pro: Testnachricht",
        "test": "Das ist eine Testnachricht von Batterijplan Pro. Wenn du das liest, kommen die Meldungen an.",
    },
}


def lang_of(lang: Any) -> str:
    lg = str(lang or "nl")[:2].lower()
    return lg if lg in _LANGS else "en"


NIET_GESTUURD = {
    "nl": {"niet_alleen": "er doet nog een andere batterij mee, en Pro stuurt deze alleen als hij de enige is", "entiteiten_uit": "de besturingsentiteiten staan uit in de integratie", "entiteiten_ontbreken": "de besturingsentiteiten ontbreken", "instelpunt_ontbreekt": "het instelpunt van het apparaat ontbreekt",
           "teken_onbekend": "het teken van het instelpunt is nog niet gekozen", "alleen_uitlezen": "Pro kan hem alleen uitlezen", "leverancier": "je leverancier stuurt deze batterij",
           "niet_bevestigd": "je hebt nog niet bevestigd dat Pro hem mag sturen (hij staat nog op Schaduw)", "schakelaar_uit": "de stuurschakelaar van deze batterij staat uit",
           "teken_verkeerd": "plus staat ingesteld als laden, maar bij deze batterij is plus ontladen", "teken_verkeerd_plus": "plus staat ingesteld als ontladen, maar bij deze batterij is plus laden",
           "vermogen_verkeerd": "bij het vermogen staat plus ingesteld als laden, maar bij deze batterij is plus ontladen",
           "vermogen_verkeerd_plus": "bij het vermogen staat plus ingesteld als ontladen, maar bij deze batterij is plus laden", "vermogen_ontbreekt": "Pro ziet het vermogen van deze batterij niet",
           "teken_twijfel": "het is niet zeker of plus bij deze batterij laden of ontladen is",
           "stand_ontbreekt": "de integratie heeft geen stand om deze batterij te laden of te ontladen", "stuurgetal_dubbel": "een andere batterij gebruikt dezelfde besturing, en Pro stuurt die", "niet_alleen": "er doet nog een andere batterij mee, en Pro stuurt deze alleen als hij de enige is", "leverancier_nu": "Je leverancier stuurt deze batterij nu. Pro gaat vanzelf verder als die klaar is.", "zelfcontrole": "Pro controleert deze batterij eerst", "zelfcontrole_fout": "de controle van deze batterij ging niet goed", "onbekend": "reden onbekend"},
    "en": {"niet_alleen": "another battery takes part, and Pro only steers this one when it is the only one", "entiteiten_uit": "the control entities are switched off in the integration", "entiteiten_ontbreken": "the control entities are missing", "instelpunt_ontbreekt": "the set point of the device is missing",
           "teken_onbekend": "the sign of the set point is not chosen yet", "alleen_uitlezen": "Pro can only read it", "leverancier": "your supplier steers this battery",
           "niet_bevestigd": "you have not confirmed yet that Pro may steer it (it is still on Shadow)", "schakelaar_uit": "the steer switch of this battery is off",
           "teken_verkeerd": "plus is set as charging, but on this battery plus is discharging", "teken_verkeerd_plus": "plus is set as discharging, but on this battery plus is charging",
           "vermogen_verkeerd": "for the power, plus is set as charging, but on this battery plus is discharging",
           "vermogen_verkeerd_plus": "for the power, plus is set as discharging, but on this battery plus is charging", "vermogen_ontbreekt": "Pro cannot see the power of this battery",
           "teken_twijfel": "it is not certain whether plus means charging or discharging on this battery",
           "stand_ontbreekt": "the integration has no mode to charge or discharge this battery", "stuurgetal_dubbel": "another battery uses the same control, and Pro steers that one", "niet_alleen": "another battery takes part, and Pro only steers this one when it is the only one", "leverancier_nu": "Your supplier is steering this battery now. Pro goes on by itself when it is done.", "zelfcontrole": "Pro checks this battery first", "zelfcontrole_fout": "the check of this battery failed", "onbekend": "reason unknown"},
    "de": {"niet_alleen": "eine weitere Batterie macht mit, und Pro steuert diese nur, wenn sie die einzige ist", "entiteiten_uit": "die Steuer-Entitäten sind in der Integration ausgeschaltet", "entiteiten_ontbreken": "die Steuer-Entitäten fehlen", "instelpunt_ontbreekt": "der Sollwert des Geräts fehlt",
           "teken_onbekend": "das Vorzeichen des Sollwerts ist noch nicht gewählt", "alleen_uitlezen": "Pro kann sie nur lesen", "leverancier": "dein Anbieter steuert diese Batterie",
           "niet_bevestigd": "du hast noch nicht bestätigt, dass Pro sie steuern darf (sie steht noch auf Schatten)", "schakelaar_uit": "der Steuerschalter dieser Batterie ist aus",
           "teken_verkeerd": "Plus ist als Laden eingestellt, aber bei dieser Batterie bedeutet Plus Entladen", "teken_verkeerd_plus": "Plus ist als Entladen eingestellt, aber bei dieser Batterie bedeutet Plus Laden",
           "vermogen_verkeerd": "bei der Leistung ist Plus als Laden eingestellt, aber bei dieser Batterie bedeutet Plus Entladen",
           "vermogen_verkeerd_plus": "bei der Leistung ist Plus als Entladen eingestellt, aber bei dieser Batterie bedeutet Plus Laden", "vermogen_ontbreekt": "Pro sieht die Leistung dieser Batterie nicht",
           "teken_twijfel": "es ist nicht sicher, ob Plus bei dieser Batterie Laden oder Entladen bedeutet",
           "stand_ontbreekt": "die Integration hat keinen Modus zum Laden oder Entladen dieser Batterie", "stuurgetal_dubbel": "eine andere Batterie verwendet dieselbe Steuerung, und Pro steuert diese", "niet_alleen": "eine weitere Batterie macht mit, und Pro steuert diese nur, wenn sie die einzige ist", "leverancier_nu": "Dein Anbieter steuert diese Batterie gerade. Pro macht von selbst weiter, wenn er fertig ist.", "zelfcontrole": "Pro prüft diese Batterie zuerst", "zelfcontrole_fout": "die Prüfung dieser Batterie ist fehlgeschlagen", "onbekend": "Grund unbekannt"},
}  # (21-12-2026) why a battery is not steered although Steer is on: the code of ``aansturing.not_steered_reason`` in plain words


GEWEIGERD = {
    "nl": {"stuurgetal_dubbel": "Niet toegevoegd. {naam} wordt al met dezelfde besturing gestuurd. Pro stuurt batterijen die een besturing delen als één batterij.",
           "teken_verkeerd": "Niet toegevoegd. Bij deze batterij is plus ontladen en min laden. Kies bij het instelpunt dat plus ontladen is.",
           "teken_verkeerd_plus": "Niet toegevoegd. Bij deze batterij is plus laden en min ontladen. Kies bij het instelpunt dat plus laden is.",
           "vermogen_verkeerd": "Niet toegevoegd. Bij het vermogen van deze batterij is plus ontladen en min laden. Kies bij het vermogen dat plus ontladen is.",
           "vermogen_verkeerd_plus": "Niet toegevoegd. Bij het vermogen van deze batterij is plus laden en min ontladen. Kies bij het vermogen dat plus laden is.",
           "afwezig_volgorde": "De laatste dag ligt voor de eerste dag. Er is niets gewijzigd.", "afwezig_wacht": "Pro is nog niet klaar met starten. Probeer het over een paar minuten opnieuw.",
           "afwezig_voorbij": "Kies alleen dagen die voorbij zijn, dus tot en met gisteren.", "afwezig_te_lang": "Kies dagen van hoogstens 35 dagen terug. Pro bewaart niet meer.",
           "afwezig_te_weinig": "Er blijven te weinig dagen over om het huisprofiel opnieuw op te bouwen. Er is niets gewijzigd."},
    "en": {"stuurgetal_dubbel": "Not added. {naam} is already steered with the same control. Pro steers batteries that share a control as one battery.",
           "teken_verkeerd": "Not added. On this battery plus is discharging and minus is charging. Choose at the set point that plus is discharging.",
           "teken_verkeerd_plus": "Not added. On this battery plus is charging and minus is discharging. Choose at the set point that plus is charging.",
           "vermogen_verkeerd": "Not added. For the power of this battery, plus is discharging and minus is charging. Choose at the power that plus is discharging.",
           "vermogen_verkeerd_plus": "Not added. For the power of this battery, plus is charging and minus is discharging. Choose at the power that plus is charging.",
           "afwezig_volgorde": "The last day is before the first day. Nothing was changed.", "afwezig_wacht": "Pro has not finished starting yet. Try again in a few minutes.",
           "afwezig_voorbij": "Choose only days that are over, so up to and including yesterday.", "afwezig_te_lang": "Choose days at most 35 days back. Pro does not keep more.",
           "afwezig_te_weinig": "Too few days are left to build the house profile again. Nothing was changed."},
    "de": {"stuurgetal_dubbel": "Nicht hinzugefügt. {naam} wird schon mit derselben Steuerung gesteuert. Pro steuert Batterien, die sich eine Steuerung teilen, als eine Batterie.",
           "teken_verkeerd": "Nicht hinzugefügt. Bei dieser Batterie bedeutet Plus Entladen und Minus Laden. Wähle beim Sollwert, dass Plus Entladen ist.",
           "teken_verkeerd_plus": "Nicht hinzugefügt. Bei dieser Batterie bedeutet Plus Laden und Minus Entladen. Wähle beim Sollwert, dass Plus Laden ist.",
           "vermogen_verkeerd": "Nicht hinzugefügt. Bei der Leistung dieser Batterie bedeutet Plus Entladen und Minus Laden. Wähle bei der Leistung, dass Plus Entladen ist.",
           "vermogen_verkeerd_plus": "Nicht hinzugefügt. Bei der Leistung dieser Batterie bedeutet Plus Laden und Minus Entladen. Wähle bei der Leistung, dass Plus Laden ist.",
           "afwezig_volgorde": "Der letzte Tag liegt vor dem ersten Tag. Es wurde nichts geändert.", "afwezig_wacht": "Pro ist noch nicht fertig gestartet. Versuche es in ein paar Minuten erneut.",
           "afwezig_voorbij": "Wähle nur Tage, die vorbei sind, also bis einschließlich gestern.", "afwezig_te_lang": "Wähle Tage, die höchstens 35 Tage zurückliegen. Pro bewahrt nicht mehr auf.",
           "afwezig_te_weinig": "Es bleiben zu wenige Tage übrig, um das Hausprofil neu aufzubauen. Es wurde nichts geändert."},
}  # what Pro itself refuses: the screen shows only this text


def geweigerd(lang: Any, problems: list[str]) -> str:
    """What the screen says when Pro itself refuses something; "" for the other codes (these stay in the log)."""
    for p in problems:
        code, _, naam = str(p).partition(":")
        if code in GEWEIGERD["nl"]:
            return GEWEIGERD[lang_of(lang)][code].format(naam=naam)
    return ""


WAT = {
    "nl": {"fout": "Pro heeft het drie keer geprobeerd, maar Home Assistant kon hem niet doorgeven. Pro blijft het proberen.", "blijft": "Pro heeft het drie keer geprobeerd, maar de batterij neemt hem niet aan. Pro blijft het proberen.",
           "laden": "De batterij neemt een opdracht om te laden niet aan via de integratie.", "ontladen": "De batterij neemt een opdracht om te ontladen niet aan via de integratie.",
           "doet": "Gevraagd: {a}, gemeten: {m}. ", "charge": "laden met {w} W", "discharge": "ontladen met {w} W", "stop": "rust", "niets": "niets",
           "tegel": "Open Instellingen en kies de tegel Batterijen.", "start": "Pro is nog niet klaar met starten. Herstart Home Assistant als dit zo blijft.", "geen_batterij": "Pro vindt geen batterij. Open Instellingen en kies de tegel Batterijen.",
           "geen_netmeter": "Pro heeft geen netmeter om op te regelen. Open Instellingen en kies de tegel Meter en zon.", "ander": "Iets anders stuurt {namen}. Op het overzicht staat wat je kunt doen.", "de batterij": "de batterij"},
    "en": {"fout": "Pro tried three times, but Home Assistant could not pass it on. Pro keeps trying.", "blijft": "Pro tried three times, but the battery does not accept it. Pro keeps trying.",
           "laden": "The battery does not accept a command to charge through the integration.", "ontladen": "The battery does not accept a command to discharge through the integration.",
           "doet": "Asked: {a}, measured: {m}. ", "charge": "charging at {w} W", "discharge": "discharging at {w} W", "stop": "rest", "niets": "nothing",
           "tegel": "Open Settings and choose the Batteries tile.", "start": "Pro has not finished starting yet. Restart Home Assistant if this stays so.", "geen_batterij": "Pro finds no battery. Open Settings and choose the Batteries tile.",
           "geen_netmeter": "Pro has no grid meter to regulate by. Open Settings and choose the Meter and solar tile.", "ander": "Something else controls {namen}. The overview shows what you can do.", "de batterij": "the battery"},
    "de": {"fout": "Pro hat es dreimal versucht, aber Home Assistant konnte ihn nicht weitergeben. Pro versucht es weiter.", "blijft": "Pro hat es dreimal versucht, aber die Batterie nimmt ihn nicht an. Pro versucht es weiter.",
           "laden": "Die Batterie nimmt einen Befehl zum Laden über die Integration nicht an.", "ontladen": "Die Batterie nimmt einen Befehl zum Entladen über die Integration nicht an.",
           "doet": "Verlangt: {a}, gemessen: {m}. ", "charge": "Laden mit {w} W", "discharge": "Entladen mit {w} W", "stop": "Ruhe", "niets": "nichts",
           "tegel": "Öffne die Einstellungen und wähle die Kachel Batterien.", "start": "Pro ist noch nicht fertig gestartet. Starte Home Assistant neu, wenn das so bleibt.", "geen_batterij": "Pro findet keine Batterie. Öffne die Einstellungen und wähle die Kachel Batterien.",
           "geen_netmeter": "Pro hat keinen Netzzähler zum Regeln. Öffne die Einstellungen und wähle die Kachel Zähler und Solar.", "ander": "Etwas anderes steuert {namen}. In der Übersicht steht, was du tun kannst.", "de batterij": "die Batterie"},
}  # why steering a battery fails, or why Pro steers no battery at all


def _doet(lg: str, w: float, leeg: str) -> str:
    """A power (+ charging) as "ontladen met 800 W"; ``leeg``: the word for nothing."""
    return WAT[lg][leeg] if abs(w) < 25 else WAT[lg]["charge" if w > 0 else "discharge"].format(w=_num(lg, abs(w), 0))


def _wat(lg: str, soort: str, info: dict[str, Any]) -> str:
    """The reason in the message about a battery that gets no command through or does not follow."""
    if soort == "sturing":
        return WAT[lg].get(str(info.get("wat")), WAT[lg]["fout"])
    a, m = info.get("gevraagd"), info.get("gemeten")
    return "" if a is None or m is None else WAT[lg]["doet"].format(a=_doet(lg, a, "stop"), m=_doet(lg, m, "niets"))


def _geen_sturing_reden(lg: str, info: dict[str, Any]) -> str:
    t, waarom = WAT[lg], str(info.get("waarom") or "")
    if waarom == "ander":
        namen = [str(n) for n in info.get("namen") or []]
        return t["ander"].format(namen={"nl": " en ", "en": " and ", "de": " und "}[lg].join(namen) or t["de batterij"])
    if waarom in t:
        return t[waarom]
    return niet_gestuurd(lg, info.get("niet")) + (". " if info.get("niet") else "") + t["tegel"]


def _reden(lg: str, code: object) -> str:
    """The reason as part of a longer sentence: one that is a whole sentence of its own gives up its full stop."""
    return NIET_GESTUURD[lg].get(str(code), NIET_GESTUURD[lg]["onbekend"]).rstrip(".")


def niet_gestuurd(lang: Any, rijen: Any) -> str:
    """One line per battery that is not steered: "<name>: <reason>", for the message, the report and the tooltip. ``rijen``: the list ``uitvoering.sturing.niet``."""
    lg = lang_of(lang)
    return "; ".join(f"{r.get('naam') or r.get('id')}: {_reden(lg, r.get('reden'))}" for r in (rijen or []) if isinstance(r, dict))


def _num(lg: str, v: float, dec: int = 1) -> str:
    s = f"{v:.{dec}f}"
    return s.replace(".", ",") if lg in ("nl", "de") else s


def _eur(lg: str, v: float) -> str:
    return "€" + _num(lg, abs(v), 2)


def bericht(actie: str, key: str, info: dict[str, Any], lang: Any) -> dict[str, Any]:
    """The message for one action of the damping ("meld" or "herstel") of problem ``key``. ``info`` is what was known about the problem
    (``alert`` of a source, ``naam`` of a battery, ``min`` the minutes, ``eur`` the amount under Zero on the Meter)."""
    lg = lang_of(lang)
    t = TXT[lg]
    soort = soort_van(key)
    ok = actie == "herstel"
    nm = info.get("naam") or key.split(":", 1)[-1].upper()
    nom = NOM[lg]
    if key == "bron:prijs":  # (1.0.9) no prices for today
        titel = {"nl": ("Pro: geen prijzen voor vandaag", "Pro: de prijzen zijn er weer"), "en": ("Pro: no prices for today", "Pro: the prices are back"), "de": ("Pro: keine Preise für heute", "Pro: die Preise sind wieder da")}[lg][ok]
        tekst = {"nl": "Pro heeft weer prijzen en maakt een plan.", "en": "Pro has prices again and makes a plan.", "de": "Pro hat wieder Preise und macht einen Plan."}[lg] if ok else str((info.get("tekst") or {}).get(lg) or "")
    elif key in ("bron:zon_mist", "bron:net_terug"):
        pre = ("mist" if key == "bron:zon_mist" else "terug") + ("_ok" if ok else "")
        titel, tekst = t[pre + "_t"], t[pre]
    elif soort == "bron":
        a = info.get("alert") or {}
        naam = NAMEN[lg].get(a.get("soort"), a.get("soort") or "sensor")
        if ok:
            titel, tekst = t["bron_ok_t"].format(naam=naam), t["bron_ok"].format(naam=naam)
        else:
            wat = t["bron_ver"].format(naam=naam, min=a.get("minuten")) if a.get("probleem") == "verouderd" and a.get("minuten") is not None else t["bron_weg"].format(naam=naam)
            titel, tekst = t["bron_t"].format(naam=naam), wat + (t["bron_terug"] if a.get("terugval") else t["bron_rest"])
    elif key == "netmeter:uitval":  # a real power cut: the grid meter is gone and a battery says so
        titel, tekst = t["uitval" + ("_ok" if ok else "") + "_t"], t["uitval" + ("_ok" if ok else "")]
    elif soort == "geen_sturing" and key != soort:  # one of several batteries lost its control
        pre = "een_niet" + ("_ok" if ok else "")
        titel = t[pre + "_t"].format(naam=nm)
        tekst = t[pre].format(naam=nm, min=info.get("min", ""), reden=_reden(lg, info.get("reden")))
    elif soort == "geen_sturing":
        pre = "geen_sturing" + ("_ok" if ok else "")
        titel = t[pre + "_t"]
        tekst = t[pre].format(min=info.get("min", ""), reden=_geen_sturing_reden(lg, info))
    elif soort in ("netmeter", "batterij", "sturing", "volgt_niet", "onder_nom"):
        eur = _eur(lg, float(info.get("eur") or 0.0))
        pre = soort + ("_ok" if ok else "") + ("_een" if soort == "onder_nom" and not ok and info.get("dagen") == 1 else "")
        titel = t[pre + "_t"].format(naam=nm, nom=nom)
        tekst = t[pre].format(naam=nm, min=info.get("min", ""), nom=nom, eur=eur, wat=_wat(lg, soort, info) if soort in ("sturing", "volgt_niet") else "")
    else:
        titel, tekst = key, key
    return {"titel": titel, "tekst": tekst, "tag": "bp_pro_" + re.sub(r"[^a-z0-9_]", "_", key.lower()), "venster": VENSTER.get(soort, ""), "dringend": not ok, "soort": soort}


def vraag_bericht(fase: str, v: vraag.Vraag, info: dict[str, Any], lang: Any) -> dict[str, Any]:
    """(25-12-2026, v1.2.2) Pro stepped out ("stop"), the question whether Pro may steer again ("vraag", with two buttons) or that Pro steers again ("weer"). One tag, so each takes the place of the one before."""
    lg = lang_of(lang)
    titel, tekst = vraag.tekst(lg, fase, v, info)
    return {"titel": titel, "tekst": tekst, "tag": VRAAG_TAG, "venster": VENSTER["gestopt"], "dringend": fase != "weer", "soort": "gestopt", "acties": vraag.acties(lg, v) if fase == "vraag" else []}


def weg_bericht(soort: str, naar: list[str]) -> dict[str, Any]:
    """Takes the message about ``soort`` off the phones that still show it; nothing new appears there."""
    return {"weg": True, "tag": "bp_pro_" + soort, "naar": list(naar)}


def test_bericht(lang: Any) -> dict[str, Any]:
    t = TXT[lang_of(lang)]
    return {"titel": t["test_t"], "tekst": t["test"], "tag": "bp_pro_test", "venster": "", "dringend": False}


def plan_segmenten(punten: list[tuple[float, str]], dag: str, tz: str, stap_s: float = 900.0, min_punten: int = 2, maximaal: int = 5) -> list[tuple[str, str, str]]:
    """The plan of one day in plain stretches: [(what, from "HH:MM", to "HH:MM")], what = "laden" (from the grid or from solar), "ontladen" (for own use or feeding in) or "vasthouden".
    ``punten``: (start of the quarter in seconds since 1970, action letter). Stretches shorter than ``min_punten`` quarters are left out; at most ``maximaal`` stretches."""
    cat = {"L": "laden", "Z": "laden", "O": "ontladen", "V": "ontladen", "H": "vasthouden"}
    zone = tijd.zone(tz)
    rows = [(float(t), cat[a]) for t, a in sorted(punten) if a in cat and datetime.fromtimestamp(float(t), zone).date().isoformat() == dag]
    runs: list[list[Any]] = []
    for t, c in rows:
        if runs and runs[-1][0] == c and abs(t - runs[-1][2] - stap_s) < 1.0:
            runs[-1][2], runs[-1][3] = t, runs[-1][3] + 1
        else:
            runs.append([c, t, t, 1])

    def hm(ts: float) -> str:
        d = datetime.fromtimestamp(ts, zone)
        return "24:00" if d.hour == 0 and d.minute == 0 and d.date().isoformat() != dag else f"{d:%H:%M}"

    return [(c, hm(a), hm(b + stap_s)) for c, a, b, n in runs if n >= min_punten][:maximaal]


def dag_bericht(lang: Any, voordeel: float | None, vergeleken: int, eenheden: list[dict[str, Any]], plan: list[tuple[str, str, str]]) -> dict[str, Any]:
    """The daily update: yesterday's saving against Zero on the Meter, kWh charged and discharged and the cycles per battery, and the plan for today in a few words."""
    lg = lang_of(lang)
    t = TXT[lg]
    nom = NOM[lg]
    regels: list[str] = []
    if voordeel is None or vergeleken < 1:
        regels.append(t["dag_geen"].format(nom=nom))
    elif gelijk(voordeel):
        regels.append(t["dag_gelijk"].format(nom=nom))
    else:
        regels.append(t["dag_voor"].format(eur=_eur(lg, voordeel), beter=t["goedkoper"] if voordeel >= 0 else t["duurder"], nom=nom))
    for e in eenheden:
        regels.append(t["dag_bat"].format(naam=e["naam"], inn=_num(lg, e["in"]), uit=_num(lg, e["uit"]), cyc=_num(lg, e["cycli"], 2)))
    if plan:
        regels.append(t["dag_plan"].format(plan=" · ".join(f"{t[c]} {a}–{b}" for c, a, b in plan)))
    else:
        regels.append(t["dag_plan_geen"])
    return {"titel": t["dag_t"], "tekst": "\n".join(regels), "tag": "bp_pro_dag", "venster": VENSTER["dag"], "dringend": False, "soort": "dag"}


def payload(b: dict[str, Any], pad: str) -> dict[str, Any]:
    """What goes to the app: title, text and what a tap does (the Companion app opens the address: ``url`` on iOS, ``clickAction`` on Android). The tag makes a later message about the same
    problem replace the earlier one on the phone. A problem is time-sensitive and goes through at once; the rest is quiet."""
    adres = "/" + (pad if _PAD.match(pad or "") else DEFAULT_PAD) + "/" + VIEW + (f"?venster={b['venster']}" if b.get("venster") else "")
    if b.get("weg"):  # the command of the app to remove a message
        return {"message": "clear_notification", "data": {"tag": b["tag"]}}
    data: dict[str, Any] = {"tag": b["tag"], "group": "batterijplan_pro", "url": adres, "clickAction": adres}
    if b.get("dringend"):
        data.update({"push": {"interruption-level": "time-sensitive"}, "ttl": 0, "priority": "high"})
    if b.get("acties"):
        data["actions"] = b["acties"]
    return {"title": b["titel"], "message": b["tekst"], "data": data}
