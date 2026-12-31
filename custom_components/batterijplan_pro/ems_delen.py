"""What Batterijplan Pro shares besides the older shared data: the definitions and the calculations, without Home Assistant. ``ems_deler.py`` is the part that reads Pro and
keeps the values; ``ems_koppeling.py`` has the older shared data.

Rules for every value here: unknown is empty (``None``), never 0 and never made up; every time has its zone; lists run from old to new; only with "Aansluiten op EMS" on; only to read.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta, tzinfo
from typing import Any, Callable, Iterable

try:  # package import (Home Assistant) or flat import (offline tests)
    from . import ems_koppeling, live, meldingen, nomstat, weet
except ImportError:  # pragma: no cover
    import ems_koppeling, live, meldingen, nomstat, weet  # type: ignore[no-redef]  # noqa: E401

KWARTIER = 900
KWARTIEREN = 96  # the history: 24 hours back, without the quarter that runs now
DAGEN = 30
GEEN = "geen"  # the state of a value that has nothing to say now (a state is never None); the attribute that belongs to it is None
SNEL, MELD = 30, 60  # ``reken``: how often (seconds) Pro itself works these out; the rest every five minutes. What is shared when: ``ems_poort.py``
_N = ("ems_naam", "eenheid")

DEFS: dict[str, dict[str, Any]] = {
    "geschiedenis": {"ems_naam": "ems.batterij.geschiedenis", "eenheid": GEEN, "uit": (*_N, "prijsbasis", "kwartieren"),
                     "tekst": "Wat de batterijen het laatste hele kwartier echt deden (zelfde letters als het plan), met in 'kwartieren' de laatste 24 uur per kwartier, naast wat het plan toen zei. Beantwoordt: wat deden de batterijen?"},
    "nog_te_besparen": {"ems_naam": "ems.batterij.nog_te_besparen", "eenheid": "EUR", "uit": (*_N, "prijsbasis", "tot"),
                        "tekst": "Wat het plan van nu tot het einde van de bekende prijzen ('tot') oplevert tegenover Nul op de Meter, in euro. Beantwoordt: wat is er nog te besparen?"},
    "sturing": {"ems_naam": "ems.batterij.sturing", "eenheid": "%", "uit": (*_N, "gelukt_pct", "dagen", "oorzaken"),
                "tekst": "Het deel van de tijd dat Pro vandaag stuurde waarin de batterijen de opdracht volgden, met in 'dagen' de laatste 30 dagen. Beantwoordt: lukt het sturen?"},
    "zon_vermogen": {"ems_naam": "ems.zon.vermogen", "eenheid": "W", "domein": "zon", "reken": SNEL, "uit": _N, "tekst": "Wat de zonnepanelen nu leveren, in watt. Beantwoordt: hoeveel zon is er nu?"},
    "huis_vermogen": {"ems_naam": "ems.huis.vermogen", "eenheid": "W", "domein": "huis", "reken": SNEL, "uit": _N, "tekst": "Wat het huis nu verbruikt, zonder de auto, in watt. Beantwoordt: hoeveel verbruikt het huis nu?"},
    "net_vermogen": {"ems_naam": "ems.net.vermogen", "eenheid": "W", "domein": "net", "reken": SNEL, "uit": _N, "tekst": "Het vermogen op de netmeter nu, in watt: plus is afname, min is teruglevering. Beantwoordt: neemt het huis nu af of levert het terug?"},
    "stroomverdeling": {"ems_naam": "ems.net.stroomverdeling", "eenheid": "W", "domein": "net", "reken": SNEL, "uit": (*_N, "zon_huis", "zon_bat", "zon_net", "zon_auto", "net_huis", "net_bat", "net_auto", "bat_huis", "bat_net", "bat_auto", "zon_w", "huis_w", "net_w", "batterij_w", "auto_w"),
                        "tekst": "Waar de stroom nu heen gaat, in watt, zoals het venster Live, met de vermogens van zon, huis, net, batterij en auto uit dezelfde meting. De waarde is wat het huis nu verbruikt. Beantwoordt: waar gaat de stroom nu naartoe?"},
    "resttijd": {"ems_naam": "ems.batterij.resttijd", "eenheid": GEEN, "reken": MELD, "uit": (*_N, "min", "kwh"),
                 "tekst": "Of de batterijen samen nu laden, ontladen of rusten, met in 'min' de minuten tot vol of leeg bij dit vermogen (leeg bij rust) en in 'kwh' de bruikbare lading nu. Beantwoordt: hoe lang gaat dit nog door?"},
    "huis_dagen": {"ems_naam": "ems.huis.dagen", "eenheid": "dagen", "domein": "huis", "uit": (*_N, "dagen"),
                   "tekst": "Hoeveel dagen er in 'dagen' staan: per dag de zon, het huis zonder de auto, de afname en de teruglevering in kWh. Beantwoordt: wat verbruikte het huis per dag?"},
    "zon_voorspelling": {"ems_naam": "ems.zon.voorspelling", "eenheid": "kWh", "domein": "zon", "uit": (*_N, "dagen", "halve_uren"),
                         "tekst": "De verwachte opbrengst van de zonnepanelen vandaag in kWh, met de dagen en de halve uren die bekend zijn. Beantwoordt: hoeveel zon wordt er verwacht?"},
    "meldingen": {"ems_naam": "ems.meldingen.batterijplan_pro", "eenheid": GEEN, "domein": "meldingen", "reken": MELD, "uit": (*_N, "meldingen"),
                  "tekst": "Hoeveel meldingen van Batterijplan Pro nu open staan (0 = niets), met per melding wat er is en wat de gebruiker kan doen. Beantwoordt: moet de gebruiker iets doen?"},
    "controle": {"ems_naam": "ems.controle.batterijplan_pro", "eenheid": GEEN, "domein": "controle", "reken": MELD, "uit": (*_N, "onderdelen"),
                 "tekst": "Hoeveel onderdelen van 'Controleer mijn installatie' oranje of rood zijn, met in 'onderdelen' elk onderdeel. Beantwoordt: klopt de installatie?"},
    "rapport": {"ems_naam": "ems.rapport.batterijplan_pro", "eenheid": GEEN, "domein": "rapport", "uit": (*_N, "versie", "delen"),
                "tekst": "De cijfers van het rapport van Pro, per stuk met kolommen en rijen. De waarde is het tijdstip waarop ze gemaakt zijn. Beantwoordt: wat staat er in het rapport?"},
    "capaciteit_behoefte": {"ems_naam": "ems.batterij.capaciteit_behoefte", "eenheid": "kWh", "uit": (*_N, "beschikbaar_kwh", "perioden", "totalen", "slotzin"),
                            "tekst": "Wat er nu aan batterij beschikbaar is en wat het huis nodig had, per dag, week, maand, kwartaal en jaar, zoals het venster Capaciteit. Beantwoordt: past de batterij bij het huis?"},
    "advies": {"ems_naam": "ems.batterij.advies", "eenheid": GEEN, "uit": (*_N, "leren", "adviezen", "huisverbruik_per_uur"),
               "tekst": "Wat het venster Advies laat zien: hoe ver Pro is met leren, de adviezen en het geleerde huisverbruik per uur. De waarde is het aantal adviezen waar iets aan te passen is. Beantwoordt: is er iets aan te passen?"},
}
KEYS = tuple(DEFS)
PER_BATTERIJ = ("soc", "vermogen")  # per battery: ``ems.batterij.soc_<b>`` and ``ems.batterij.vermogen_<b>``


def bat_def(wat: str, b: str) -> dict[str, Any]:
    """The definition of a shared datum of battery ``b`` (``mt1``)."""
    if wat == "soc":
        return {"ems_naam": f"ems.batterij.soc_{b}", "eenheid": "%", "reken": SNEL, "uit": (*_N, "apparaat_id", "profiel", "lading_kwh", "gemeten_op"),
                "tekst": "Hoe vol deze thuisbatterij nu is in procenten, met de bruikbare lading in kWh. Beantwoordt: hoe vol is deze batterij?"}
    return {"ems_naam": f"ems.batterij.vermogen_{b}", "eenheid": "W", "reken": SNEL, "uit": (*_N, "apparaat_id", "profiel", "lading_kwh", "gemeten_op"),
            "tekst": "Het vermogen van deze thuisbatterij nu in watt: plus is laden, min is ontladen. Beantwoordt: wat doet deze batterij nu?"}


def bat_keys(wat: str, b: str) -> tuple[str, str]:
    return ems_koppeling.sensor_key(f"{wat}_{b}"), ems_koppeling.health_key(f"{wat}_{b}")


def bat_naam(key: str) -> str | None:
    """The name of the entity (translation key) of a sensor key of one battery, None when it is another sensor."""
    k = key.removesuffix("_health")
    return next((f"{ems_koppeling.PREFIX}{w}" for w in PER_BATTERIJ if k.startswith(f"{ems_koppeling.PREFIX}{w}_mt")), None)


def sensor_keys() -> tuple[str, ...]:
    return tuple(x for k in KEYS for x in (ems_koppeling.sensor_key(k), ems_koppeling.health_key(k)))


def tekst_tijd(zone: tzinfo) -> Callable[[float], str]:
    return lambda t: datetime.fromtimestamp(t, zone).isoformat()


def _lading(level: Any, onder: float | None) -> float | None:
    """The kWh above the lowest level, as every screen of Pro shows it."""
    return None if level is None or onder is None else round(max(float(level) - onder, 0.0), 3)


# ---- the reason per quarter of the plan: only what the app itself says about a quarter (the letter of the action, and that the plan sells the sun of the morning)
REDENEN: dict[str, dict[str, str]] = {
    "laden_net": {"nl": "De batterij wordt van het net geladen.", "en": "The battery is charged from the grid.", "de": "Die Batterie wird aus dem Netz geladen."},
    "ontladen": {"nl": "De batterij levert aan het huis.", "en": "The battery supplies the house.", "de": "Die Batterie versorgt das Haus."},
    "vasthouden": {"nl": "De lading wordt bewaard voor een nog duurder moment.", "en": "The charge is kept for a more expensive moment.", "de": "Die Ladung wird für einen teureren Moment aufbewahrt."},
    "leeg": {"nl": "De batterij is leeg, het huis draait op het net of de zon.", "en": "The battery is empty, the house runs on the grid or the sun.", "de": "Die Batterie ist leer, das Haus läuft mit Strom aus dem Netz oder von der Sonne."},
    "terugleveren": {"nl": "De batterij levert terug aan het net.", "en": "The battery delivers back to the grid.", "de": "Die Batterie liefert ans Netz zurück."},
    "alleen_zon": {"nl": "De batterij laadt alleen van de zon en ontlaadt niet.", "en": "The battery only charges from the sun and does not discharge.", "de": "Die Batterie lädt nur mit Solarstrom und entlädt nicht."},
    "zon_terug": {"nl": "De zon van de ochtend gaat naar het net.", "en": "The morning sun goes to the grid.", "de": "Die Sonne vom Morgen geht ins Netz."},
}
REDEN_VAN = {"L": "laden_net", "O": "ontladen", "H": "vasthouden", "V": "terugleveren", "Z": "alleen_zon"}


def reden(punt: dict[str, Any], lading: float | None = None) -> str | None:
    """``lading``: the usable kWh at the end of the quarter. Holding with nothing in the battery is not keeping a charge: then the battery is empty."""
    if punt.get("terug"):
        return "zon_terug"
    code = REDEN_VAN.get(str(punt.get("action") or ""))
    return "leeg" if code == "vasthouden" and lading == 0 else code


def plan_erbij(kwartieren: list[dict[str, Any]], punten: list[dict[str, Any]], onder: float | None, tijd_tekst: Callable[[float], str], anders: Iterable[Any] = ()) -> dict[str, Any]:
    """``kwartieren`` of ``ems.batterij.plan`` with, per quarter, ``lading_kwh`` (the usable kWh at the end of it) ``reden`` and ``afwijkend`` (Pro
    steers differently from Nul op de Meter in it; ``anders``: ``Engine.afwijkend_t``); and ``redenen``: the words of every code that is used."""
    bij = {tijd_tekst(float(p["t"])): p for p in punten}
    af = {tijd_tekst(float(t)) for t in anders}
    rijen = []
    for k in kwartieren:
        p = bij[k["tijd"]]
        kwh = _lading(p.get("level"), onder)
        rijen.append({**k, "lading_kwh": kwh, "reden": reden(p, kwh), "afwijkend": k["tijd"] in af})
    return {"kwartieren": rijen, "redenen": {c: dict(REDENEN[c]) for c in REDENEN if any(r["reden"] == c for r in rijen)}}


# ---- the last 24 hours
def geschiedenis(nu: float, verleden: Iterable[list[Any]], rijen: Iterable[dict[str, Any]], niveaus: dict[int, float], prijzen: Iterable[list[Any]], zon: Iterable[list[Any]], heeft_zon: bool,
                 laag: float | None, bruikbaar: float | None, onder: float | None, tijd_tekst: Callable[[float], str]) -> list[dict[str, Any]]:
    """The 96 quarters before the one that runs now, every one of them, also when nothing happened or nothing is known (then its fields are empty). ``verleden``: ``Engine.past_view``; ``rijen``: the settled
    quarters of the shadow book (``bat``: the measured change of the stored energy, ``ap``: the letter of the plan when the quarter began); ``niveaus``: quarter start -> stored kWh that was measured then;
    ``prijzen`` and ``zon``: ``past_prices`` (EUR/kWh) and ``past_solar`` (kW). ``laag`` / ``bruikbaar``: the range of the plan (kWh), so ``laadstand_pct`` means the same as in the plan; ``onder``: the
    kWh below the lowest level, so ``lading_kwh`` is what the app shows. Both are of the END of the quarter: the level the next quarter began with."""
    q0 = int(nu // KWARTIER) * KWARTIER
    van = {int(r[0]): r for r in verleden}
    begin = {**{int(t): float(v) for t, v in niveaus.items() if v is not None}, **{t: float(r[1]) for t, r in van.items() if r[1] is not None}}
    rij = {int(r["t"]): r for r in rijen}
    prijs, sol = {int(p[0]): p[1] for p in prijzen}, {int(z[0]): z[1] for z in zon}
    uit = []
    for t in range(q0 - KWARTIEREN * KWARTIER, q0, KWARTIER):
        r, eind = rij.get(t) or {}, begin.get(t + KWARTIER)
        pct = None if eind is None or laag is None or not bruikbaar else round(min(max(100.0 * (eind - laag) / bruikbaar, 0.0), 100.0), 1)
        uit.append({"tijd": tijd_tekst(t), "stand": van[t][3] if t in van and van[t][3] else None, "plan_stand": r.get("ap"), "kwh": None if r.get("bat") is None else round(float(r["bat"]), 3),
                    "lading_kwh": _lading(eind, onder), "laadstand_pct": pct, "prijs_ct": None if prijs.get(t) is None else round(float(prijs[t]) * 100, 2),
                    "zon_kwh": None if not heeft_zon or sol.get(t) is None else round(float(sol[t]) / 4, 3)})
    return uit


# ---- the days
def laatste_dagen(vandaag: str, n: int = DAGEN) -> list[str]:
    d = date.fromisoformat(vandaag)
    return [(d - timedelta(days=i)).isoformat() for i in range(n - 1, -1, -1)]


def huis_dagen(dagen: dict[str, list[dict[str, Any]]], vandaag: str, heeft_zon: bool) -> list[dict[str, Any]]:
    """Per day of the last 30 what Pro measured, with the sums of the day overview (``live.day``); the list begins at the first day Pro has. ``gemeten_kwartieren``: how many quarters the sums are made of
    (a whole day has 96); a day in between without one is empty."""
    lijst = [d for d in laatste_dagen(vandaag) if any(k <= d for k in dagen if dagen[k])]
    uit = []
    for d in lijst:
        rij = dagen.get(d) or []
        t = live.day(rij, {})["totaal"] if rij else None
        uit.append({"datum": d, "zon_kwh": t["zon"] if t and heeft_zon else None, "huis_kwh": t["huis"] if t else None, "net_in_kwh": t["net_in"] if t else None, "net_uit_kwh": t["net_uit"] if t else None,
                    "gemeten_kwartieren": len(rij)})
    return uit


def zon_voorspelling(pv_kw: dict[int, float], nu: float, zone: tzinfo) -> tuple[float | None, dict[str, Any]]:
    """The forecast as it came in (half hours, kW), from today on: kWh per half hour and per day. The total of a day only when the forecast holds that whole day (``weet.dag_kwh``, as the app)."""
    vandaag, tt = datetime.fromtimestamp(nu, zone).date(), tekst_tijd(zone)
    uren = [(t, float(v)) for t, v in sorted(pv_kw.items()) if v is not None and datetime.fromtimestamp(t, zone).date() >= vandaag]
    dagen = [{"datum": d.isoformat(), "kwh": weet.dag_kwh(pv_kw, d, zone)} for d in sorted({datetime.fromtimestamp(t, zone).date() for t, _v in uren})]
    return weet.dag_kwh(pv_kw, vandaag, zone), {"dagen": dagen, "halve_uren": [{"tijd": tt(t), "kwh": round(v * 0.5, 3)} for t, v in uren]}


# ---- does the steering work
class Volgteller:
    """How long Pro steered per day and how long of it a battery did not follow, with the limit Pro already has (``Engine.volgt_niet``: more than 150 W apart for five minutes or longer). A stretch that
    reaches the five minutes counts from its beginning. Kept for 31 days; days from before this version are not known."""

    MAX_STAP_S = 30.0  # a longer gap between two looks was not seen, so it does not count

    def __init__(self) -> None:
        self.dagen: dict[str, list[float]] = {}  # day -> [seconds steered, seconds not followed]
        self._laatst: float | None = None
        self._sinds: float | None = None  # since when Pro steers without a break (nothing from before it counts as not followed)
        self._niet_tot = 0.0

    def stap(self, nu: float, dag: str, dag_begin: float, stuurt: bool, episodes: Iterable[tuple[float, float]]) -> None:
        """``episodes``: (start, last seen) of the batteries that do not follow for five minutes or longer."""
        vorig, self._laatst = self._laatst, nu
        if not stuurt:
            self._sinds = None
            return
        if self._sinds is None or vorig is None or not 0 <= nu - vorig <= self.MAX_STAP_S:
            self._sinds = nu
            return
        d = self.dagen.setdefault(dag, [0.0, 0.0])
        d[0] += min(nu - vorig, nu - dag_begin)
        for t0, laatst in sorted(episodes):
            van = max(t0, self._niet_tot, self._sinds, dag_begin)
            if laatst > van:
                d[1] += laatst - van
                self._niet_tot = laatst
        d[1] = min(d[1], d[0])
        for oud in sorted(self.dagen)[:-(DAGEN + 1)]:
            del self.dagen[oud]

    def pct(self, dag: str) -> float | None:
        s, niet = self.dagen.get(dag, (0.0, 0.0))
        return None if s <= 0 else round(100.0 * (s - niet) / s, 1)

    def to_dict(self) -> dict[str, list[float]]:
        return {d: [round(a), round(b)] for d, (a, b) in self.dagen.items()}

    def herstel(self, d: Any) -> None:
        for k, v in (d if isinstance(d, dict) else {}).items():
            if isinstance(v, (list, tuple)) and len(v) == 2 and all(isinstance(x, (int, float)) for x in v):
                self.dagen[str(k)[:10]] = [float(v[0]), float(v[1])]


def sturing_dagen(teller: Volgteller, nom: Iterable[dict[str, Any]], vandaag: str) -> list[dict[str, Any]]:
    """The last 30 days, every one of them. ``nom``: ``nomstat.days``: the share of the time within the wide limit (100 W, without import on purpose) and the peaks above 300 W with their causes."""
    per = {str(x["dag"]): x for x in nom}
    uit = []
    for d in laatste_dagen(vandaag):
        n = per.get(d) or {}
        weet_n = n.get("p100") is not None
        uit.append({"datum": d, "gelukt_pct": teller.pct(d), "nul_op_de_meter_pct": n.get("p100"), "afwijkingen": n.get("pieken"), "per_oorzaak": {c: int((n.get("oorzaken") or {}).get(c, 0)) for c in nomstat.CAUSES} if weet_n else None})
    return uit


# ---- the messages
SOORT = {"netmeter": "storing", "batterij": "storing", "sturing": "storing", "geen_sturing": "storing", "bron": "let_op", "volgt_niet": "let_op", "gestopt": "let_op", "onder_nom": "tip"}
SOORT_KEY = {"bron:prijs": "storing"}
GEEN_ACTIE = ("netmeter:uitval",)  # a power cut: the user can do nothing in Pro, it goes on by itself


class Openstaand:
    """The messages that are open now, whether the phone gets them or not: a problem is open once it lasted as long as the phone waits for it (``meldingen.wacht_s``) and is gone as soon as Pro sees that it is
    over. Kept over a restart with the moment it began."""

    def __init__(self) -> None:
        self.eerst: dict[str, float] = {}
        self.open: dict[str, float] = {}  # key -> since when

    def stap(self, nu: float, aanwezig: Iterable[str], nieuw: bool, weg: bool) -> bool:
        """``nieuw``: a problem may be opened now (not in the quiet time after a start); ``weg``: Pro looks well enough to say that something is over. True when the list changed."""
        er = {k for k in aanwezig if k not in GEEN_ACTIE and (k in SOORT_KEY or meldingen.soort_van(k) in SOORT)}
        was = dict(self.open)
        for k in er:
            t0 = self.eerst.setdefault(k, self.open.get(k, nu))
            if nieuw and k not in self.open and nu - t0 >= meldingen.wacht_s(k):
                self.open[k] = t0
        self.eerst = {k: t for k, t in self.eerst.items() if k in er}
        if weg:
            self.open = {k: t for k, t in self.open.items() if k in er}
        return self.open != was

    def to_dict(self) -> dict[str, float]:
        return {k: round(t) for k, t in self.open.items()}

    def herstel(self, d: Any) -> None:
        self.open = {str(k): float(v) for k, v in (d if isinstance(d, dict) else {}).items() if isinstance(v, (int, float)) and meldingen.soort_van(str(k)) in SOORT}


def meld_soort(key: str) -> str:
    return SOORT_KEY.get(key) or SOORT[meldingen.soort_van(key)]
