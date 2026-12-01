"""Fine tuning of the Nul-op-de-Meter regulation per situation, learning all the time (25-11-2026 voorstel 23 deel 4.6; learning without seasons, 
29-11-2026; own design, no Home Assistant imports).

The regulation starts from the values of its profile (``nomprofiel``). This module refines them slowly, inside safe limits, with its OWN set of values per
situation and profile. There are no seasons: the sets keep learning and move along with the house and the weather.

* situation (``Situatie``): ``rustig`` (no sun or steady sun, no big load), ``zon`` (the solar power changes fast: clouds) or ``lasten`` (the house load jumps by
  more than 1000 W: heat pump, induction, the car starting or stopping)

How it learns:

1. **Measure.** Every control step while Pro steers notes, per hour and per situation, the seconds in which Nul op de Meter was really possible (plan O, the car not
   charging, no battery empty or full, not at full power, no test step) and of those the seconds inside +-30 W, the swings between charging and discharging and the
   set-points sent. An hour counts for a situation from ``MIN_S`` possible seconds, and only once.
2. **Try.** A set with ``BASE_N`` counted hours changes ONE value by ONE small step and measures ``TRIAL_N`` hours. The share inside +-30 W must be ``MARGIN`` points
   better than the ``BASE_N`` hours before it. Then it must show that AGAIN: ``BASE_N`` fresh hours with the old value, ``TRIAL_N`` more with the new one. Only
   then the step stays; else it goes back.
3. **Veto.** A step that gives more swings between charging and discharging than the ``BASE_N`` hours with the old value just before it goes back at once; one that
   gives more set-points per minute (over a whole measurement) goes back too. A step that makes its first hour much worse (``EMERGENCY``) goes back at once. (The
   comparison moves along, 29-11-2026: a fixed one from the first hours does not fit another time of the year.)
4. **Maximum.** ``STABLE_REJECTS`` trials in a row without a proven gain: this set is at the best this house gives now. It keeps trying quietly, ``RUST_S`` after
   every trial. The mean of the last ``IJK_N`` counted hours with the kept values is the reference; falls the mean of the last ``IJK_N`` more than ``TERUG_PUNTEN``
   below it, the set searches again.
5. **Limits.** Kp 0.2-0.5, Kd 0-0.15, hysteresis 20-50 W, Ki between half and 1.5 x its start value and never above a limit that falls with the reaction time of the
   battery. The round and the threshold are not learned.

Shown (``stand`` and ``teksten``): "Lerend . aan het meten" (under ``MEET_DAGEN`` days with counted hours), "Lerend . redelijk / goed / zeer goed" (how far the weakest
situation that occurs is towards its maximum) or "Afgesteld . uitstekend" (all of them at the maximum and at least ``AF_DAGEN`` days learned). No percentages.
"""
from __future__ import annotations

import copy
import time
from collections import deque
from datetime import date, timedelta
from typing import Any

try:
    from . import nomprofiel
except ImportError:  # the tests load the module on its own
    import nomprofiel  # type: ignore[no-redef]

SITUATIES = ("rustig", "zon", "lasten")
SIT_LABEL = {"rustig": ("rustig", "calm", "ruhig"), "zon": ("wisselende zon", "changing sun", "wechselnde Sonne"), "lasten": ("grote lasten", "big loads", "große Lasten")}

LAST_W = 1000.0  # the house load changes this much within KIJK_S: big loads
ZON_W = 300.0  # the solar power changes this much within KIJK_S: changing sun
KIJK_S = 60.0
HOUD_S = 120.0  # a situation other than calm holds this long after the last trigger (no flicker)

KNOPPEN = ("nom_kp", "nom_ki", "nom_kd", "nom_hysterese_w")
VAST = {"nom_kp": (0.2, 0.5, 0.05), "nom_kd": (0.0, 0.15, 0.025), "nom_hysterese_w": (20.0, 50.0, 5.0)}  # (lowest, highest, step); Ki is relative to its start value
KI_LO, KI_HI, KI_STEP = 0.5, 1.5, 0.1  # Ki between half and 1.5 x its start value, never above nomprofiel.ki_max
LABEL = {"nom_kp": ("Kp", "Kp", "Kp"), "nom_ki": ("Ki", "Ki", "Ki"), "nom_kd": ("Kd", "Kd", "Kd"), "nom_hysterese_w": ("hysterese", "hysteresis", "Hysterese")}

MIN_S = 900.0  # an hour counts for a situation when it had at least this many possible seconds of it
BASE_N = 6  # counted hours with the old value that a trial is compared with ...
TRIAL_N = 6  # ... and counted hours with the new value
MARGIN = 2.0  # points of the share inside +-30 W; the gain must show twice (29-11-2026: 2 instead of 5, the simulated year learned too little at big loads)
EMERGENCY = 15.0
WIS_TOL = 1.0  # swings per hour more than with the old value just before: veto
WR_TOL = 1.1  # set-points per minute more than this factor x the old value just before: veto
STABLE_REJECTS = 4  # this many trials in a row without a proven gain: the maximum
RUST_S = 86400.0  # at the maximum: this long after a trial before the next one
IJK_N = 12  # counted hours of the reference at the maximum and of the check for falling back
TERUG_PUNTEN = 6.0
MEET_DAGEN = 3  # under this many days with counted hours: "aan het meten"
AF_DAGEN = 14  # "Afgesteld" not before this many days learned
KORT_DAGEN = 30  # a situation occurs when it had ...
KORT_UREN = 6  # ... at least this many counted hours in the last KORT_DAGEN days
DAGEN_MAX = 60  # days kept per set
GEDAAN_N = 48  # the last hours a set already counted (never twice)
LOG_MAX = 200
LEREND, AFGESTELD = "lerend", "afgesteld"
VERSIE = 2

TX_KOP = {LEREND: ("Lerend", "Learning", "Lernend"), AFGESTELD: ("Afgesteld", "Tuned", "Abgestimmt")}
TX_WOORD = {"meten": ("aan het meten", "measuring", "misst noch"), "redelijk": ("redelijk", "fair", "ordentlich"), "goed": ("goed", "good", "gut"),
            "zeer_goed": ("zeer goed", "very good", "sehr gut"), "uitstekend": ("uitstekend", "excellent", "ausgezeichnet")}
RANG = ("redelijk", "goed", "zeer_goed", "uitstekend")
TALEN = ("nl", "en", "de")


def _gem(uren: list[dict[str, Any]]) -> float:
    return sum(x["score"] for x in uren) / len(uren)


def _onrust(uren: list[dict[str, Any]]) -> dict[str, float]:
    """Swings and set-points of these hours: what the veto compares a trial with."""
    n = max(len(uren), 1)
    return {"wis": sum(x.get("wis", 0.0) for x in uren) / n, "wr": sum(x.get("wr", 0.0) for x in uren) / n}


def _uniek(uren: list[Any]) -> list[dict[str, Any]]:
    """The hours without doubles (the same hour key counts once)."""
    uit: dict[str, dict[str, Any]] = {}
    for u in uren:
        if isinstance(u, dict) and "k" in u and "score" in u:
            uit.setdefault(str(u["k"]), u)
    return list(uit.values())


class Situatie:
    """The situation of this moment, from the grid power, the solar power and the battery power (+ charge)."""

    def __init__(self) -> None:
        self.hist: deque[tuple[float, float, float]] = deque()  # (time, house load, solar)
        self.label = "rustig"
        self.tot = 0.0

    def update(self, now: float, grid_w: float | None, sol_w: float | None, bat_w: float | None) -> str:
        if grid_w is None:
            return self.label
        sol = float(sol_w or 0.0)
        last = float(grid_w) + sol - float(bat_w or 0.0)  # what the house uses: grid + sun - what the battery takes
        self.hist.append((now, last, sol))
        while self.hist and now - self.hist[0][0] > KIJK_S:
            self.hist.popleft()
        ls, zs = [x[1] for x in self.hist], [x[2] for x in self.hist]
        nieuw = "lasten" if max(ls) - min(ls) > LAST_W else "zon" if max(zs) - min(zs) > ZON_W else None
        if nieuw is not None:
            if nieuw == "lasten" or self.label != "lasten" or now >= self.tot:
                self.label = nieuw
            self.tot = now + HOUD_S
        elif now >= self.tot:
            self.label = "rustig"
        return self.label


def uitleg(s: dict[str, Any], i: int) -> str:
    """The text behind the (i) of the row Nul op de Meter (NL, EN, DE), in the style of "Verbruik leren", with the stand per situation."""
    tekst = (
        "Pro leert hoe strak hij het net op nul houdt. Hij verandert telkens één regelwaarde een klein stapje en houdt die alleen als het echt beter is. Leren telt alleen in uren waarin Nul op de Meter echt kon.\n\n"
        "Pro leert elke situatie apart:\n- **rustig**: zon en verbruik veranderen weinig\n- **wisselende zon**: wolken, de zonopbrengst springt\n- **grote lasten**: grote verbruikers gaan aan of uit\n\n"
        "**Aan het meten**: minder dan 3 dagen geleerd, of nog te weinig uren.\n\n"
        "**Lerend**: het woord zegt hoe dicht Pro bij zijn eigen beste regeling is:\n- redelijk: net begonnen, kort geleden iets beters gevonden, of hooguit 1 proef op rij zonder winst\n- goed: 2 proeven op rij zonder winst\n- zeer goed: 3 proeven op rij zonder winst, of niets beters meer maar nog geen 14 dagen geleerd\n\n"
        "**Afgesteld · uitstekend**: in elke situatie die voorkomt gaven 4 proeven op rij niets beters, en Pro heeft minstens 14 dagen geleerd.\n\n"
        "De regel toont de situatie die het verst achter is. Winst telt als 6 uur met de nieuwe waarde minstens 2 punten beter zijn dan 6 uur met de oude, twee keer achter elkaar (punten: het deel van de tijd dat het net binnen 30 W van nul blijft). Een situatie telt mee vanaf 6 uur in de laatste 30 dagen.\n\n"
        "Pro leert glijdend door, zodat het met de seizoenen meegaat. Ook afgesteld blijft hij rustig proeven, met 24 uur rust na elke proef. Is het net over de laatste 12 uur meer dan 6 punten minder vaak binnen 30 W dan toen hij afgesteld raakte, dan staat er weer Lerend en zoekt hij opnieuw.",
        "Pro learns how tightly it keeps the grid at zero. Each time it changes one regulation value by a small step and keeps it only when that is really better. Learning counts only in hours in which Zero Grid was really possible.\n\n"
        "Pro learns each situation on its own:\n- **calm**: sun and use change little\n- **changing sun**: clouds, the solar power jumps\n- **big loads**: large appliances switch on or off\n\n"
        "**Measuring**: learned for fewer than 3 days, or too few hours yet.\n\n"
        "**Learning**: the word says how close Pro is to its own best regulation:\n- fair: just started, found something better recently, or at most 1 trial in a row without gain\n- good: 2 trials in a row without gain\n- very good: 3 trials in a row without gain, or nothing better left but not yet learned for 14 days\n\n"
        "**Tuned · excellent**: in every situation that occurs 4 trials in a row gave nothing better, and Pro has learned for at least 14 days.\n\n"
        "The row shows the situation that is furthest behind. A gain counts when 6 hours with the new value are at least 2 points better than 6 hours with the old one, twice in a row (points: the share of time the grid stays within 30 W of zero). A situation counts from 6 hours in the last 30 days.\n\n"
        "Pro keeps learning on a sliding basis, so it moves along with the seasons. When tuned it keeps trying quietly, with 24 hours of rest after every trial. If over the last 12 hours the grid is within 30 W more than 6 points less often than when it became tuned, the row goes back to Learning and Pro searches anew.",
        "Pro lernt, wie straff es das Netz bei null hält. Es ändert jeweils einen Regelwert um einen kleinen Schritt und behält ihn nur, wenn es wirklich besser ist. Lernen zählt nur in Stunden, in denen Null am Zähler wirklich möglich war.\n\n"
        "Pro lernt jede Situation für sich:\n- **ruhig**: Sonne und Verbrauch ändern sich wenig\n- **wechselnde Sonne**: Wolken, der Solarertrag springt\n- **große Lasten**: große Verbraucher schalten ein oder aus\n\n"
        "**Misst noch**: weniger als 3 Tage gelernt oder noch zu wenige Stunden.\n\n"
        "**Lernend**: das Wort sagt, wie nah Pro an seiner eigenen besten Regelung ist:\n- ordentlich: gerade begonnen, kürzlich etwas Besseres gefunden oder höchstens 1 Versuch in Folge ohne Gewinn\n- gut: 2 Versuche in Folge ohne Gewinn\n- sehr gut: 3 Versuche in Folge ohne Gewinn, oder nichts Besseres mehr, aber noch keine 14 Tage gelernt\n\n"
        "**Abgestimmt · ausgezeichnet**: in jeder vorkommenden Situation brachten 4 Versuche in Folge nichts Besseres, und Pro hat mindestens 14 Tage gelernt.\n\n"
        "Die Zeile zeigt die Situation, die am weitesten zurückliegt. Ein Gewinn zählt, wenn 6 Stunden mit dem neuen Wert mindestens 2 Punkte besser sind als 6 Stunden mit dem alten, zweimal nacheinander (Punkte: Anteil der Zeit, in der das Netz innerhalb 30 W um null bleibt). Eine Situation zählt ab 6 Stunden in den letzten 30 Tagen.\n\n"
        "Pro lernt gleitend weiter und geht so mit den Jahreszeiten mit. Auch abgestimmt probiert es ruhig weiter, mit 24 Stunden Pause nach jedem Versuch. Liegt das Netz in den letzten 12 Stunden mehr als 6 Punkte seltener innerhalb 30 W als beim Abstimmen, steht dort wieder Lernend und Pro sucht neu.",
    )[i]
    kop = ("**Stand per situatie** (dagen geleerd: {n})", "**Per situation** (days learned: {n})", "**Stand je Situation** (gelernte Tage: {n})")[i].format(n=s["dagen"])
    regels = []
    for x in s["situaties"]:
        if x["stand"] == "geen":
            w = ("– (niet voorgekomen in de laatste 30 dagen)", "– (not seen in the last 30 days)", "– (in den letzten 30 Tagen nicht vorgekommen)")[i]
        elif x["stand"] == "weinig":
            w = ("te weinig uren ({u} van {m})", "too few hours ({u} of {m})", "zu wenige Stunden ({u} von {m})")[i].format(u=x["uren"], m=KORT_UREN)
        else:
            w = TX_WOORD[x["stand"]][i] + (" · " + ("proef loopt", "trial running", "Versuch läuft")[i] if x["proef"] else "")
        regels.append(f"- {SIT_LABEL[x['id']][i]}: {w}")
    return tekst + "\n\n" + kop + "\n" + "\n".join(regels)


def _ki_grenzen(start_ki: float, ronde: float, reactie: float | None) -> tuple[float, float]:
    cap = max(nomprofiel.ki_max(ronde, reactie), float(start_ki))  # the start value itself is always allowed (5 s: the proven 0.3)
    return round(KI_LO * start_ki, 3), round(min(KI_HI * start_ki, cap), 3)


def grenzen(knop: str, start: dict[str, float], ronde: float, reactie: float | None) -> tuple[float, float, float]:
    if knop == "nom_ki":
        lo, hi = _ki_grenzen(float(start["nom_ki"]), ronde, reactie)
        return lo, max(hi, lo), round(KI_STEP * float(start["nom_ki"]), 3) or 0.01
    return VAST[knop]


class Fijnafstelling:
    def __init__(self) -> None:
        self.sets: dict[str, dict[str, Any]] = {}  # "situatie|profiel" -> {"w": values, "uren": [...], "trial": {...}, "dir": {...}, "idx": int, "rejects": int, "rust_tot": float, "ijk": float|None, "gedaan": [...], "dagen": {...}}
        self.oud: dict[str, Any] = {}  # (29-11-2026) the sets per season of before: stilgezet, kept as they were
        self.acc: dict[str, dict[str, float]] = {}  # the running hour: per situation n / in30 / wis / wr
        self.acc_key: str | None = None
        self.prev: dict[str, Any] = {}  # per situation: last sign of the set-point and the last sent value
        self.log: list[dict[str, Any]] = []
        self.since = 0.0
        self.vast: set[str] = set()  # knobs the user set himself: not learned

    # ---- measuring
    def meet(self, now: float, hour_key: str, sit: str, mogelijk: bool, grid_w: float | None, setpoint_w: float, dt: float) -> list[tuple[str, dict[str, float]]]:
        """One control step while Pro steers. Returns the hours that closed (key, per situation), for ``feed``."""
        closed = []
        if self.acc_key is not None and hour_key != self.acc_key:
            closed.append((self.acc_key, self.acc))
            self.acc = {}
        self.acc_key = hour_key
        if not mogelijk or grid_w is None or dt <= 0:
            return closed
        a = self.acc.setdefault(sit, {"n": 0.0, "in30": 0.0, "wis": 0.0, "wr": 0.0})
        dt = min(dt, 15.0)
        a["n"] += dt
        if abs(grid_w) <= 30.0:
            a["in30"] += dt
        p = self.prev.setdefault(sit, {"sgn": 0, "sent": None, "isgn": 0})
        sgn = 1 if setpoint_w > 50 else -1 if setpoint_w < -50 else 0
        if sgn and p["sgn"] and sgn != p["sgn"]:
            a["wis"] += 1  # a swing of the set-point between charging and discharging ...
        if sgn:
            p["sgn"] = sgn
        ideal = setpoint_w - grid_w  # ... minus the swings the house asks for itself (the sun against the load): what the battery should do to bring the grid to zero
        isg = 1 if ideal > 50 else -1 if ideal < -50 else 0
        if isg and p.get("isgn") and isg != p["isgn"]:
            a["wis"] -= 1
        if isg:
            p["isgn"] = isg
        if p["sent"] is not None and abs(setpoint_w - p["sent"]) >= 1.0:
            a["wr"] += 1
        p["sent"] = setpoint_w
        return closed

    # ---- learning
    def _set(self, key: str, start: dict[str, float]) -> dict[str, Any]:
        st = self.sets.get(key)
        if st is None:
            st = self._leeg({k: float(start[k]) for k in KNOPPEN})
            self.sets[key] = st
        return st

    @staticmethod
    def _leeg(w: dict[str, float]) -> dict[str, Any]:
        return {"w": w, "uren": [], "trial": None, "dir": {k: 1 for k in KNOPPEN}, "idx": 0, "rejects": 0, "rust_tot": 0.0, "ijk": None, "gedaan": [], "dagen": {}}

    def _note(self, now: float, wat: str, key: str, van: Any, naar: Any, waarom: str, effect: str, besluit: str) -> None:
        self.log = (self.log + [{"t": int(now), "wat": wat, "param": key, "van": van, "naar": naar, "waarom": waarom, "effect": effect, "besluit": besluit}])[-LOG_MAX:]

    def feed(self, now: float, closed: list[tuple[str, dict[str, Any]]], profiel: str, start: dict[str, float], ronde: float, reactie: float | None) -> None:
        for hour_key, per_sit in closed:
            for sit, a in per_sit.items():
                if a.get("n", 0.0) < MIN_S:
                    continue
                uur = {"k": hour_key, "score": 100.0 * a["in30"] / a["n"], "wis": max(a["wis"], 0.0) * 3600.0 / a["n"], "wr": a["wr"] * 60.0 / a["n"]}  # wis: the EXTRA swings (more than the house asked for)
                self._hour(now, f"{sit}|{profiel}", sit, uur, start, ronde, reactie)

    def _hour(self, now: float, key: str, sit: str, uur: dict[str, float], start: dict[str, float], ronde: float, reactie: float | None) -> None:
        st = self._set(key, start)
        if uur["k"] in st["gedaan"]:  # (29-11-2026) an hour counts once, also when it is closed a second time after a restart
            return
        st["gedaan"] = (st["gedaan"] + [uur["k"]])[-GEDAAN_N:]
        dag = str(uur["k"])[:10]
        st["dagen"][dag] = st["dagen"].get(dag, 0) + 1
        st["dagen"] = {d: st["dagen"][d] for d in sorted(st["dagen"])[-DAGEN_MAX:]}
        tr = st["trial"]
        if tr is None:
            self._oude_waarde(now, st, sit, uur)
            if len(st["uren"]) >= BASE_N and now >= st["rust_tot"]:
                self._begin(now, key, st, start, ronde, reactie)
            return
        if tr["fase"] == "basis":  # the second round: first fresh hours with the old value
            self._oude_waarde(now, st, sit, uur)
            tr["n"] += 1
            if tr["n"] >= BASE_N:
                tr.update({"basis": _gem(st["uren"][-BASE_N:]), "ref": _onrust(st["uren"][-BASE_N:]), "fase": "nieuw", "uren": []})
                st["w"][tr["param"]] = tr["naar"]
                self._note(now, "herhalen", tr["param"], tr["van"], tr["naar"], f"{SIT_LABEL[sit][0]}: de winst moet zich herhalen", "", "proef")
            return
        tr["uren"].append(uur)
        ref = tr["ref"]
        n = len(tr["uren"])
        wis = sum(x["wis"] for x in tr["uren"]) / n
        wr = sum(x["wr"] for x in tr["uren"]) / n
        score = _gem(tr["uren"])
        if wis > ref["wis"] + WIS_TOL:  # swings between charging and discharging: at once (hunting)
            self._terug(now, key, st, f"meer wisselen tussen laden en ontladen ({wis:.1f} per uur tegen {ref['wis']:.1f})", "veto")
            return
        if n >= TRIAL_N and wr > ref["wr"] * WR_TOL + 0.1:  # more set-points per minute: over the whole trial (one hour is too noisy)
            self._terug(now, key, st, f"meer schakelen ({wr:.1f} opdrachten per minuut tegen {ref['wr']:.1f})", "veto")
            return
        if n == 1 and score < tr["basis"] - EMERGENCY:
            self._terug(now, key, st, f"eerste uur veel slechter ({score:.0f} % tegen {tr['basis']:.0f} %)", "noodrem")
            return
        if n < TRIAL_N:
            return
        if score < tr["basis"] + MARGIN:
            self._terug(now, key, st, f"geen winst ({score:.0f} % tegen {tr['basis']:.0f} %)", "terug")
        elif tr["ronde"] == 1:
            st["w"][tr["param"]] = tr["van"]
            self._note(now, "winst", tr["param"], tr["naar"], tr["van"], f"{SIT_LABEL[sit][0]}: binnen ±30 W {score:.0f} % tegen {tr['basis']:.0f} %, nu eerst de oude waarde opnieuw meten", f"+{score - tr['basis']:.1f} punt", "proef")
            tr.update({"ronde": 2, "fase": "basis", "n": 0, "uren": []})
        else:
            st.update({"trial": None, "rejects": 0, "ijk": None, "rust_tot": 0.0, "uren": tr["uren"][-IJK_N:]})
            self._note(now, "gehouden", tr["param"], tr["van"], tr["naar"], f"{SIT_LABEL[sit][0]}: twee keer beter, binnen ±30 W {score:.0f} % tegen {tr['basis']:.0f} %", f"+{score - tr['basis']:.1f} punt", "gehouden")

    def _oude_waarde(self, now: float, st: dict[str, Any], sit: str, uur: dict[str, float]) -> None:
        """A counted hour with the kept values: it joins the base, and at the maximum it sets or checks the reference."""
        st["uren"] = (st["uren"] + [uur])[-IJK_N:]
        if st["rejects"] < STABLE_REJECTS or len(st["uren"]) < IJK_N:
            return
        gem = _gem(st["uren"])
        if st["ijk"] is None:
            st["ijk"] = gem
        elif gem < st["ijk"] - TERUG_PUNTEN:
            self._note(now, "terugval", "", None, None, f"{SIT_LABEL[sit][0]}: binnen ±30 W {gem:.0f} % tegen {st['ijk']:.0f} % toen de regeling afgesteld raakte, Pro zoekt opnieuw", "", "zoeken")
            st.update({"rejects": 0, "ijk": None, "rust_tot": 0.0})

    def _begin(self, now: float, key: str, st: dict[str, Any], start: dict[str, float], ronde: float, reactie: float | None) -> None:
        for _ in range(len(KNOPPEN) * 2):
            k = KNOPPEN[st["idx"] % len(KNOPPEN)]
            if k in self.vast:
                st["idx"] += 1
                continue
            lo, hi, step = grenzen(k, start, ronde, reactie)
            van = st["w"][k]
            naar = round(min(max(van + st["dir"][k] * step, lo), hi), 3)
            if abs(naar - van) < 1e-9:
                st["dir"][k] = -st["dir"][k]
                naar = round(min(max(van + st["dir"][k] * step, lo), hi), 3)
            if abs(naar - van) > 1e-9:
                st["trial"] = {"param": k, "van": van, "naar": naar, "basis": _gem(st["uren"][-BASE_N:]), "ref": _onrust(st["uren"][-BASE_N:]), "uren": [], "ronde": 1, "fase": "nieuw", "n": 0}
                st["w"][k] = naar
                self._note(now, "stap", k, van, naar, f"{key.split('|')[0]}: proberen", "", "proef")
                return
            st["idx"] += 1

    def _terug(self, now: float, key: str, st: dict[str, Any], waarom: str, besluit: str) -> None:
        tr = st["trial"]
        st["w"][tr["param"]] = tr["van"]
        st["dir"][tr["param"]] = -st["dir"][tr["param"]]
        st["idx"] += 1
        st["rejects"] += 1
        st["trial"] = None
        if st["rejects"] >= STABLE_REJECTS:
            st["rust_tot"] = now + RUST_S
        self._note(now, "terug", tr["param"], tr["naar"], tr["van"], f"{key.split('|')[0]}: {waarom}", "", besluit)

    # ---- use
    def effective(self, sit: str, profiel: str, start: dict[str, float]) -> dict[str, float]:
        st = self.sets.get(f"{sit}|{profiel}")
        if st is None or not st["uren"] and st["trial"] is None:
            return {}
        return dict(st["w"])

    def reset(self, now: float, why: str = "terug naar standaard") -> None:
        self.sets, self.acc, self.acc_key, self.prev = {}, {}, None, {}
        self.since = now
        self._note(now, "standaard", "", None, None, why, "", "standaard")

    def nieuw_profiel(self, now: float, profiel: str, tempo_s: float | None, waarom: str) -> None:
        """A line in the log: the measured pace or reaction time gave another profile (the sets of the old profile are kept)."""
        self._note(now, "profiel", "profiel", None, profiel, waarom, "" if tempo_s is None else f"meter elke {tempo_s:g} s", "profiel")

    def melding(self, now: float, wat: str, tekst: str) -> None:
        self._note(now, wat, "", None, None, tekst, "", wat)

    # ---- what is shown
    def stand(self, profiel: str, vandaag: str) -> dict[str, Any]:
        """Per situation and as a whole how far the learning is. ``vandaag``: the local date (YYYY-MM-DD)."""
        grens = (date.fromisoformat(vandaag) - timedelta(days=KORT_DAGEN - 1)).isoformat()
        sits, dagen = [], set()
        for sit in SITUATIES:
            st = self.sets.get(f"{sit}|{profiel}")
            n = 0
            if st is not None:
                dagen |= set(st["dagen"])
                n = sum(c for d, c in st["dagen"].items() if d >= grens)
            woord = "geen" if n == 0 else "weinig" if n < KORT_UREN else RANG[min(max(st["rejects"] - 1, 0), 3)]
            sits.append({"id": sit, "stand": woord, "uren": n, "proef": bool(st and st["trial"] is not None)})
        tellend = [RANG.index(x["stand"]) for x in sits if x["stand"] in RANG]
        if len(dagen) < MEET_DAGEN or not tellend:
            toestand, woord = LEREND, "meten"
        elif min(tellend) == len(RANG) - 1 and len(dagen) >= AF_DAGEN:
            toestand, woord = AFGESTELD, "uitstekend"
        else:
            toestand, woord = LEREND, RANG[min(min(tellend), len(RANG) - 2)]
        return {"toestand": toestand, "woord": woord, "dagen": len(dagen), "situaties": sits}

    def view(self, sit: str, profiel: str, start: dict[str, float], ronde: float, reactie: float | None, vandaag: str) -> dict[str, Any]:
        s = self.stand(profiel, vandaag)
        regel = {t: f"{TX_KOP[s['toestand']][i]} · {TX_WOORD[s['woord']][i]}" for i, t in enumerate(TALEN)}
        st = self.sets.get(f"{sit}|{profiel}")
        w = dict(st["w"]) if st else {k: float(start[k]) for k in KNOPPEN}
        tr = st["trial"] if st else None
        return {"toestand": s["toestand"], "woord": s["woord"], "tekst": regel["nl"], "nom_regel": regel, "nom_uitleg": {t: uitleg(s, i) for i, t in enumerate(TALEN)},
                "nom_situaties": s["situaties"], "dagen_geleerd": s["dagen"], "sinds": None if self.since < 1.0 else int(self.since), "afgesteld_op": None,
                "waarden": {k: round(v, 3) for k, v in w.items()}, "standaard": {k: start[k] for k in KNOPPEN},
                "grenzen": {k: list(grenzen(k, start, ronde, reactie)[:2]) for k in KNOPPEN},
                "stap": None if tr is None else {"param": tr["param"], "van": tr["van"], "naar": tr["naar"], "uren": len(tr["uren"]) if tr["fase"] == "nieuw" else tr["n"], "ronde": tr["ronde"]},
                "profiel": profiel, "situatie": sit, "ronde_s": ronde, "reactie_s": reactie, "sets": len(self.sets),
                "log": list(reversed(self.log[-60:]))}

    # ---- storage
    def to_dict(self) -> dict[str, Any]:
        """A copy of this moment (29-11-2026): the store is written later than this is made; a shared set with the running hour of before counted that hour twice."""
        return copy.deepcopy({"v": VERSIE, "sets": self.sets, "seizoen_sets": self.oud, "acc": self.acc, "acc_key": self.acc_key, "log": self.log, "since": self.since})

    @classmethod
    def _lees_set(cls, st: Any) -> dict[str, Any] | None:
        if not (isinstance(st, dict) and isinstance(st.get("w"), dict) and all(x in st["w"] for x in KNOPPEN)):
            return None
        uit = cls._leeg({x: float(st["w"][x]) for x in KNOPPEN})
        tr = st.get("trial") if isinstance(st.get("trial"), dict) else None
        if tr is not None:
            tr = {**tr, "uren": _uniek(tr.get("uren") or []), "ronde": int(tr.get("ronde") or 1), "fase": "basis" if tr.get("fase") == "basis" else "nieuw", "n": int(tr.get("n") or 0),
                  "ref": tr["ref"] if isinstance(tr.get("ref"), dict) else _onrust(_uniek(st.get("uren") or [])[-BASE_N:])}
        uit.update({"uren": _uniek(st.get("uren") or [])[-IJK_N:], "trial": tr,
                    "dir": {x: (1 if (st.get("dir") or {}).get(x, 1) >= 0 else -1) for x in KNOPPEN}, "idx": int(st.get("idx") or 0),
                    "rejects": int(st.get("rejects") or 0), "rust_tot": float(st.get("rust_tot") or 0.0), "ijk": None if st.get("ijk") is None else float(st["ijk"]),
                    "gedaan": [str(x) for x in st.get("gedaan") or []][-GEDAAN_N:], "dagen": {str(d): int(c) for d, c in (st.get("dagen") or {}).items()}})
        return uit

    def _zonder_seizoen(self, ruw: dict[str, Any]) -> None:
        """Once : the sets per season become one set per situation and profile. Per situation the latest set with learned values goes on (its values
        and hours); a trial that ran under the old rules stops (the old value is back) and the count of trials starts again. All sets of before stay in ``oud``."""
        groepen: dict[str, list[tuple[str, dict[str, Any]]]] = {}
        for k, st in ruw.items():
            deel = str(k).split("|")
            if len(deel) == 3 and isinstance(st, dict):
                groepen.setdefault(f"{deel[0]}|{deel[2]}", []).append((str(k), st))
        if not groepen:
            return
        self.oud = copy.deepcopy({k: st for g in groepen.values() for k, st in g})
        logdagen = sorted({date.fromtimestamp(x["t"]).isoformat() for x in self.log if x.get("wat") in ("stap", "gehouden", "terug") and isinstance(x.get("t"), (int, float))})
        gestopt = []
        for key, groep in groepen.items():
            kandidaten, uren_alle = [], {}
            for _, ruwe in groep:
                st = self._lees_set(ruwe)
                if st is None:
                    continue
                proef = st["trial"]
                if proef is not None:
                    st["w"][proef["param"]] = proef["van"]
                alle = _uniek(st["uren"] + (proef["uren"] if proef else []))
                uren_alle.update({u["k"]: u for u in alle})
                geleerd = any(abs(st["w"][x] - float(nomprofiel.BASIS[x])) > 1e-9 for x in ("nom_kp", "nom_kd", "nom_hysterese_w"))
                kandidaten.append(((geleerd, max((str(u["k"]) for u in alle), default="")), st, proef))
            if not kandidaten:
                continue
            _, st, proef = max(kandidaten, key=lambda x: x[0])
            if proef is not None:
                gestopt.append(f"{SIT_LABEL.get(key.split('|')[0], (key,))[0]}: {LABEL[proef['param']][0]} terug naar {proef['van']:g}")
            st.update({"trial": None, "rejects": 0, "rust_tot": 0.0, "ijk": None, "gedaan": sorted(uren_alle)[-GEDAAN_N:]})
            dagen = {d: 0 for d in logdagen}
            for k in uren_alle:
                dagen[str(k)[:10]] = dagen.get(str(k)[:10], 0) + 1
            st["dagen"] = {d: dagen[d] for d in sorted(dagen)[-DAGEN_MAX:]}
            self.sets[key] = st
        self._note(time.time(), "vernieuwd", "", None, None, "leren per seizoen is gestopt, de geleerde waarden gaan door" + ("; lopende proef gestopt (" + ", ".join(gestopt) + ")" if gestopt else ""), "", "vernieuwd")

    @classmethod
    def from_dict(cls, d: dict[str, Any] | None) -> "Fijnafstelling":
        f = cls()
        if not isinstance(d, dict):
            return f
        try:
            d = copy.deepcopy(d)
            f.acc = {s: dict(a) for s, a in (d.get("acc") or {}).items() if s in SITUATIES and isinstance(a, dict)}
            f.acc_key = d.get("acc_key")
            f.log = [x for x in (d.get("log") or []) if isinstance(x, dict)][-LOG_MAX:]
            f.since = float(d.get("since") or 0.0)
            f.oud = d.get("seizoen_sets") if isinstance(d.get("seizoen_sets"), dict) else {}
            ruw = d.get("sets") or {}
            for k, st in ruw.items():
                if str(k).count("|") == 1 and (gelezen := cls._lees_set(st)) is not None:
                    f.sets[str(k)] = gelezen
            if int(d.get("v") or 1) < VERSIE:
                f._zonder_seizoen(ruw)
        except (TypeError, ValueError, KeyError, AttributeError, OverflowError, OSError):
            return cls()
        return f
