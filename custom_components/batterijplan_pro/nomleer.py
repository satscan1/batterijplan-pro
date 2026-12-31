"""Pro learns and adjusts its own Nul-op-de-Meter regulation (own design, no Home Assistant imports).

Nobody has to set anything. Pro measures how tight the grid is held per hour (nomstat.py) and, in small safe steps, adjusts four regulation values:

* ``nom_sprong_w``      from which error the set-point jumps at once (speed)
* ``nom_terugloop_w_s`` how fast the set-point may fall back (damper)
* ``nom_slinger_pct``   the part of a correction that is taken after overshooting (damper)
* ``nom_fijn_pct``      the part of a small error that is corrected per step (gain)

How it works (the state is shown as ``Lerend``, ``Afgesteld`` or ``Opnieuw lerend``):

1. **Measure.** Per full hour Pro notes the quality: score = % of the time inside +-50 W, minus peaks above 300 W per hour, minus swings of the set-point per hour. Only CALM hours count: at least half an hour
   of regulation, the car not charging for long, and time on purpose (hold, solar only) is not in the measurement at all (it is counted apart by nomstat).
2. **Learn.** With a baseline of the last calm hours Pro changes ONE value by ONE small step (inside the limits below) and measures the next calm hours. A step is kept only when the score gets better by
   at least ``MARGIN``; otherwise it goes back to the previous value (and that value is tried the other way next time). A step that makes the first calm hour much worse is taken back at once.
   A step is never started while the car charges or the quarter is on purpose, and the values never leave their limits.
3. **Keep learning until it is good.** Learning does not stop after a day. It goes on, over several days if needed, while the regulation is not good yet. Only when the quality has been good for a longer time
   and the last steps no longer gave a gain does Pro switch to **Afgesteld** (maintenance): then only a small check step now and then (every ``CONTROL_DAYS`` days).
4. **Learn again** (``Opnieuw lerend``) when the quality falls back (clearly below what it was when it was set) or when the batteries change (not on a new season, 29-11-2026).
5. **Everything is visible**: the state and the values, and a log of every change (what, why, effect) in the report. "Terug naar standaard" puts the standard values back and starts learning from the beginning.

All times are timestamps; the module only does arithmetic on what the engine hands in.
"""
from __future__ import annotations

from typing import Any

# key: (standard, lowest, highest, step)
PARAMS: dict[str, tuple[float, float, float, float]] = {
    "nom_sprong_w": (150.0, 80.0, 300.0, 20.0),
    "nom_terugloop_w_s": (1000.0, 400.0, 3000.0, 200.0),
    "nom_slinger_pct": (50.0, 30.0, 80.0, 10.0),
    "nom_fijn_pct": (90.0, 60.0, 100.0, 5.0),  # (23-11-2026) standard 90 (was 70), up to 100: the running sum of the regulator makes a high gain safe
}
ORDER = tuple(PARAMS)
LABEL = {
    "nom_sprong_w": ("sprong vanaf", "jump from", "Sprung ab"),
    "nom_terugloop_w_s": ("terugloop per seconde", "fall-back per second", "Rücklauf pro Sekunde"),
    "nom_slinger_pct": ("slingerdemping", "overshoot damping", "Überschwingdämpfung"),
    "nom_fijn_pct": ("versterking bij kleine fout", "gain for small errors", "Verstärkung bei kleinem Fehler"),
}
LEREND, AFGESTELD, OPNIEUW = "lerend", "afgesteld", "opnieuw_lerend"
TUNER_VERSION = 2  # 1: before 23-11-2026 (gain for small errors 70 % standard, no running sum in the regulator); 2: standard 90 %, the regulator has a running sum

MIN_HOUR_S = 1800.0  # an hour counts when at least this long was regulated (time on purpose is not in it)
MAX_EV_S = 300.0  # and the car charged at most this long in it
BASE_N = 4  # calm hours of baseline before a step
TRIAL_N = 3  # calm hours a step is measured over
MARGIN = 1.5  # score points a step has to gain to stay
EMERGENCY = 25.0  # the first calm hour of a step this much worse than the baseline: back at once
GOOD_SCORE = 75.0  # "good": the mean score of the last calm hours
STABLE_HOURS = 12  # calm hours the quality has to be good for before Pro switches to maintenance
STABLE_REJECTS = 4  # steps in a row without gain (every value was tried)
DROP_POINTS = 10.0  # the quality is this far under what it was when set: learn again
DROP_HOURS = 12
CONTROL_DAYS = 14.0
LOG_MAX = 200
SEASONS = ("winter", "winter", "lente", "lente", "lente", "zomer", "zomer", "zomer", "herfst", "herfst", "herfst", "winter")  # by month 1..12 (meteorological)


def season(month: int) -> str:
    return SEASONS[(int(month) - 1) % 12]


def score(h: dict[str, Any]) -> float | None:
    """The quality of one hour: % inside +-50 W, minus the peaks and the swings per hour; None for a hour that is not calm (too little regulated time, or the car charged long)."""
    s = float(h.get("s") or 0.0)
    if s < MIN_HOUR_S or float(h.get("ev_s") or 0.0) > MAX_EV_S:
        return None
    per_h = 3600.0 / s
    peaks = sum((h.get("pieken") or {}).values())
    v = 100.0 * float(h.get("s50") or 0.0) / s - 1.5 * peaks * per_h - 1.0 * float(h.get("sw") or 0.0) * per_h
    return max(min(v, 100.0), -100.0)


class Tuner:
    def __init__(self) -> None:
        self.upgrade = False  # a stored state of an older regulator: ``feed`` starts learning again with the new standard values (once)
        self.reset(0.0, log=False)
        self.log: list[dict[str, Any]] = []

    # ---- state
    def reset(self, now: float, log: bool = True, why: str = "terug naar standaard") -> None:
        """Standard values, learning from the beginning."""
        if log and getattr(self, "log", None) is not None:
            self.add_log(now, "reset", "", None, None, why, "", "gereset")
        self.state = LEREND
        self.since = now
        self.afgesteld_op: float | None = None
        self.afgesteld_score: float | None = None
        self.values: dict[str, float] = {k: v[0] for k, v in PARAMS.items()}
        self.trial: dict[str, Any] | None = None
        self.base_hours: list[float] = []
        self.recent: list[float] = []  # the scores of the last calm hours (any values)
        self.rejects = 0
        self.direction: dict[str, int] = {k: 1 for k in PARAMS}
        self.idx = 0
        self.last_key: str | None = None  # the last hour that was taken in
        self.last_control: float | None = None
        self.season: str | None = None
        self.units_sig: str | None = None

    def add_log(self, now: float, wat: str, key: str, van: Any, naar: Any, waarom: str, effect: str, besluit: str) -> None:
        self.log.append({"t": int(now), "wat": wat, "param": key, "van": van, "naar": naar, "waarom": waarom, "effect": effect, "besluit": besluit, "toestand": self.state})
        del self.log[:-LOG_MAX]

    def effective(self) -> dict[str, float]:
        """The values the regulation uses now (a step that is being measured is in them)."""
        return dict(self.values)

    # ---- feeding (every quarter)
    def feed(self, now: float, hours: dict[str, dict[str, Any]], current_key: str, month: int, units_sig: str, ev_now: bool, on_purpose_now: bool) -> None:
        """Take in the full hours that are new and decide. ``hours``: nomstat hours (``YYYY-MM-DDTHH`` -> sums); ``current_key``: the running hour (not taken in yet)."""
        if self.since < 1.0:
            self.since = now
        if self.upgrade:
            self._renew(now)
        if self.season is None:
            self.season, self.units_sig = season(month), units_sig
        new = [k for k in sorted(hours) if len(k) == 13 and k < current_key and (self.last_key is None or k > self.last_key)]
        for k in new:
            self.last_key = k
            sc = score(hours[k])
            if sc is None:
                continue
            self.recent = (self.recent + [sc])[-48:]
            self._hour(now, sc)
        self._triggers(now, month, units_sig)
        self._maybe_start(now, ev_now, on_purpose_now)

    def _renew(self, now: float) -> None:
        """The regulator got a running sum and a higher standard gain (23-11-2026): what was learned with the old one says little about the new one. Learn again from the new standard values (once)."""
        self.upgrade = False
        if self.trial is not None:
            self.values[self.trial["key"]] = self.trial["van"]
            self.trial = None
        self.values["nom_fijn_pct"] = PARAMS["nom_fijn_pct"][0]
        self.state, self.since, self.rejects, self.base_hours, self.recent = OPNIEUW, now, 0, [], []
        self.afgesteld_op = self.afgesteld_score = None
        self.add_log(now, "opnieuw leren", "", None, None, "de regelaar is vernieuwd (een lopende som van de fout en een hogere standaardversterking)", "", "gestart")

    def _mean(self, xs: list[float]) -> float:
        return sum(xs) / len(xs) if xs else 0.0

    def _hour(self, now: float, sc: float) -> None:
        if self.trial is not None:
            t = self.trial
            t["uren"].append(sc)
            if len(t["uren"]) == 1 and sc < t["basis"] - EMERGENCY:
                self._finish(now, False, "noodrem: het eerste rustige uur was veel slechter")
            elif len(t["uren"]) >= TRIAL_N:
                gain = self._mean(t["uren"]) - t["basis"]
                self._finish(now, gain >= MARGIN, "")
        else:
            self.base_hours = (self.base_hours + [sc])[-BASE_N * 2:]

    def _finish(self, now: float, keep: bool, note: str) -> None:
        t = self.trial or {}
        key, van, naar = t["key"], t["van"], t["naar"]
        mean = self._mean(t["uren"])
        eff = f"score {t['basis']:.1f} -> {mean:.1f} ({len(t['uren'])} rustige uren)"
        if keep:
            self.add_log(now, "aangepast", key, van, naar, f"{LABEL[key][0]}: een kleine stap om het net strakker te houden", eff, "behouden")
            self.base_hours = list(t["uren"])
            self.rejects = 0
        else:
            self.values[key] = van
            self.direction[key] = -self.direction[key]
            self.add_log(now, "teruggezet", key, naar, van, note or f"{LABEL[key][0]}: de stap maakte het net niet strakker", eff, "teruggedraaid")
            self.base_hours = []
            self.rejects += 1
        self.trial = None
        self.idx = (self.idx + 1) % len(ORDER)

    def _triggers(self, now: float, month: int, units_sig: str) -> None:
        why = None
        if units_sig != self.units_sig:
            why = "de batterijen zijn veranderd"
        elif self.state == AFGESTELD and self.afgesteld_score is not None and len(self.recent) >= DROP_HOURS and self._mean(self.recent[-DROP_HOURS:]) < self.afgesteld_score - DROP_POINTS:
            why = "de kwaliteit loopt terug"
        self.season, self.units_sig = season(month), units_sig
        if why is not None:
            if self.trial is not None:
                self.values[self.trial["key"]] = self.trial["van"]
                self.trial = None
            self.state, self.since, self.rejects, self.base_hours = OPNIEUW, now, 0, []
            self.add_log(now, "opnieuw leren", "", None, None, why, "", "gestart")

    def _stable(self) -> bool:
        return len(self.recent) >= STABLE_HOURS and self._mean(self.recent[-STABLE_HOURS:]) >= GOOD_SCORE and self.rejects >= STABLE_REJECTS

    def _maybe_start(self, now: float, ev_now: bool, on_purpose_now: bool) -> None:
        if self.trial is not None:
            return
        if self.state in (LEREND, OPNIEUW) and self._stable():
            self.state, self.since, self.afgesteld_op = AFGESTELD, now, now
            self.afgesteld_score = self._mean(self.recent[-STABLE_HOURS:])
            self.last_control = now
            self.add_log(now, "afgesteld", "", None, None, "de kwaliteit is al een tijd goed en de laatste stappen gaven geen winst meer", f"score {self.afgesteld_score:.1f}", "onderhoud")
            return
        if self.state == AFGESTELD:
            if self.last_control is not None and now - self.last_control < CONTROL_DAYS * 86400.0:
                return
        if len(self.base_hours) < BASE_N or ev_now or on_purpose_now:
            return  # no baseline yet, or the car charges / the quarter is on purpose: not now
        key = ORDER[self.idx % len(ORDER)]
        std, lo, hi, step = PARAMS[key]
        cur = self.values[key]
        d = self.direction[key]
        new = min(max(cur + d * step, lo), hi)
        if new == cur:  # at a limit: the other way
            d = -d
            self.direction[key] = d
            new = min(max(cur + d * step, lo), hi)
            if new == cur:
                self.idx = (self.idx + 1) % len(ORDER)
                return
        self.values[key] = new
        self.trial = {"key": key, "van": cur, "naar": new, "start": int(now), "uren": [], "basis": self._mean(self.base_hours[-BASE_N:])}
        if self.state == AFGESTELD:
            self.last_control = now
        self.add_log(now, "stap gestart", key, cur, new, f"{LABEL[key][0]}: één kleine stap " + ("(controlestap)" if self.state == AFGESTELD else "om te leren"), f"basis {self.trial['basis']:.1f}", "meten")

    # ---- views and storage
    def view(self, lang: str = "nl") -> dict[str, Any]:
        label = {LEREND: "Lerend", AFGESTELD: "Afgesteld", OPNIEUW: "Opnieuw lerend"}
        return {"toestand": self.state, "tekst": label[self.state], "sinds": None if self.since < 1.0 else int(self.since), "afgesteld_op": None if self.afgesteld_op is None else int(self.afgesteld_op),
                "waarden": {k: round(v, 2) for k, v in self.values.items()}, "standaard": {k: v[0] for k, v in PARAMS.items()}, "grenzen": {k: [v[1], v[2]] for k, v in PARAMS.items()},
                "stap": None if self.trial is None else {"param": self.trial["key"], "van": self.trial["van"], "naar": self.trial["naar"], "uren": len(self.trial["uren"])},
                "log": list(reversed(self.log[-60:]))}

    def to_dict(self) -> dict[str, Any]:
        return {"v": TUNER_VERSION, "state": self.state, "since": self.since, "afgesteld_op": self.afgesteld_op, "afgesteld_score": self.afgesteld_score, "values": self.values, "trial": self.trial, "base_hours": self.base_hours,
                "recent": self.recent, "rejects": self.rejects, "direction": self.direction, "idx": self.idx, "last_key": self.last_key, "last_control": self.last_control, "season": self.season,
                "units_sig": self.units_sig, "log": self.log}

    @classmethod
    def from_dict(cls, d: dict[str, Any] | None) -> "Tuner":
        t = cls()
        if not isinstance(d, dict):
            return t
        try:
            if d.get("state") in (LEREND, AFGESTELD, OPNIEUW):
                t.state = d["state"]
            t.since = float(d.get("since") or 0.0)
            for k, v in (d.get("values") or {}).items():
                if k in PARAMS:
                    t.values[k] = min(max(float(v), PARAMS[k][1]), PARAMS[k][2])  # whatever is stored, the values stay inside the limits
            t.afgesteld_op = d.get("afgesteld_op")
            t.afgesteld_score = d.get("afgesteld_score")
            tr = d.get("trial")
            if isinstance(tr, dict) and tr.get("key") in PARAMS:
                t.trial = {"key": tr["key"], "van": float(tr["van"]), "naar": float(tr["naar"]), "start": int(tr.get("start") or 0), "uren": [float(x) for x in tr.get("uren") or []], "basis": float(tr.get("basis") or 0.0)}
            t.base_hours = [float(x) for x in d.get("base_hours") or []][-BASE_N * 2:]
            t.recent = [float(x) for x in d.get("recent") or []][-48:]
            t.rejects = int(d.get("rejects") or 0)
            for k, v in (d.get("direction") or {}).items():
                if k in PARAMS and v in (1, -1):
                    t.direction[k] = int(v)
            t.idx = int(d.get("idx") or 0) % len(ORDER)
            t.last_key, t.last_control, t.season, t.units_sig = d.get("last_key"), d.get("last_control"), d.get("season"), d.get("units_sig")
            if int(d.get("v") or 1) < TUNER_VERSION and (d.get("state") or d.get("values")):
                t.upgrade = True  # an older regulator: the gain goes to the new standard at once, the rest in ``feed``
                t.values["nom_fijn_pct"] = PARAMS["nom_fijn_pct"][0]
            t.log = [x for x in (d.get("log") or []) if isinstance(x, dict)][-LOG_MAX:]
        except (TypeError, ValueError, KeyError, AttributeError):
            return cls()
        return t
