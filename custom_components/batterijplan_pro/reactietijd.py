"""The reaction time of each battery, and the small test step .

Reaction time = the time from a new ask (the power entity of the battery gets a new value, whoever wrote it) to the moment the measured battery power shows
half of that change. A battery on RS485/Modbus reacts in a few seconds, one through an app or cloud can take tens of seconds. Pro uses the slowest battery
that works for the control round (``nomprofiel.ronde_s``).

Passively first : ``ReactieMeter`` measures it from the ordinary jumps of the ask that happen anyway (a kettle, a cloud; also while
another regulation steers and Pro is in shadow, because the ask is read from the entities). Only when there were too few usable jumps does Pro use the
TEST STEP (``Proefstap``): one battery, 150 W more charge (or less discharge) for 30 s, three times, only while Pro really steers and every condition of
``mag_proefstap`` holds; when a condition breaks during the step, the old ask comes back at once and the measurement does not count.
"""
from __future__ import annotations

import statistics
from typing import Any

SPRONG_W = 300.0  # a change of the ask this big is a usable jump
STIL_W = 150.0  # at the moment of the jump the battery has to be near the old ask (it was not still on its way)
MAX_S = 120.0  # a battery that has not shown half the jump after this long: the jump is not counted
KEEP = 20
MIN_N = 5  # at least this many measurements before the median counts
OUD_S = 30 * 86400.0  # a measurement older than this is not used any more


def _mediaan(xs: list[float]) -> float | None:
    return round(statistics.median(xs), 1) if xs else None


class ReactieMeter:
    """Per battery. ``vraag(ts, w)``: a new ask (+ charge / - discharge, 0 = stop); ``meting(ts, w)``: a new measured battery power (+ charge)."""

    def __init__(self) -> None:
        self.ask: float | None = None
        self.mw: float | None = None
        self.open: tuple[float, float, float] | None = None  # (time of the jump, old ask, new ask)
        self.samples: list[tuple[float, float, str]] = []  # (time, seconds, "sprong" | "proef")
        self.herzien_vanaf: float = 0.0  # measurements before this moment do not count (firmware update, other meter): measure again

    def vraag(self, ts: float, w: float) -> None:
        w = float(w)
        old = self.ask
        self.ask = w
        if old is None or abs(w - old) < SPRONG_W:
            if self.open and (w - self.open[2]) * (self.open[2] - self.open[1]) < 0:
                self.open = None  # the ask turned back before the battery showed the jump: does not count
            return
        if self.mw is None or abs(self.mw - old) > STIL_W:
            self.open = None
            return
        self.open = (ts, old, w)

    def meting(self, ts: float, w: float) -> None:
        self.mw = float(w)
        o = self.open
        if o is None:
            return
        t0, a, b = o
        if ts - t0 > MAX_S:
            self.open = None
            return
        if (self.mw - a) * (b - a) >= 0.5 * (b - a) ** 2:  # half of the jump reached
            self.add(ts, ts - t0, "sprong")
            self.open = None

    def add(self, now: float, s: float, bron: str) -> None:
        if 0.0 < s <= MAX_S:
            self.samples = (self.samples + [(now, round(s, 1), bron)])[-KEEP:]

    def geldig(self, now: float) -> list[float]:
        return [s for t, s, _ in self.samples if t >= self.herzien_vanaf and now - t <= OUD_S]

    def reactie_s(self, now: float) -> float | None:
        xs = self.geldig(now)
        return _mediaan(xs) if len(xs) >= MIN_N else None

    def proef_nodig(self, now: float) -> bool:
        """Too few usable jumps in the last days: the test step may help."""
        return len(self.geldig(now)) < MIN_N

    def herzien(self, now: float) -> None:
        """Measure again (a firmware update, another connection): older measurements stop counting."""
        self.herzien_vanaf = now

    def to_dict(self) -> dict[str, Any]:
        return {"samples": [list(x) for x in self.samples], "herzien_vanaf": self.herzien_vanaf}

    @classmethod
    def from_dict(cls, d: dict[str, Any] | None) -> "ReactieMeter":
        m = cls()
        d = d or {}
        m.samples = [(float(x[0]), float(x[1]), str(x[2])) for x in (d.get("samples") or []) if len(x) == 3][-KEEP:]
        m.herzien_vanaf = float(d.get("herzien_vanaf") or 0.0)
        return m


# ---------------------------------------------------------------------------------------------------------------------------------- the test step

PROEF_W = 150.0  # the step: 150 W more charge or less discharge (never feed-in because of it)
PROEF_S = 30.0  # how long the step lasts
PAUZE_S = 120.0  # rest between two steps
HERHAAL = 3
SPREIDING = 0.5  # three outcomes that differ more than this (fraction of the median) do not count
NA_UUR_S = 3600.0  # never within an hour after a previous test round
MAX_PER_DAG = 3
SOC_LO, SOC_HI = 20.0, 90.0
RUST_S, RUST_SPRONG_W, RUST_BAND_W = 120.0, 300.0, 100.0
GRENS_MARGE_W = 500.0
HANDMATIG_S = 900.0
STAP_MODI = ("zelfverbruik", "stand_by")  # plan O (Nul op de Meter) or H (hold); never while charging from the grid or selling by plan


def mag_proefstap(c: dict[str, Any]) -> tuple[bool, str]:
    """May the test step start now? ``c``: the situation (see the keys). Returns (yes/no, the first reason why not)."""
    nee = [
        (not c.get("sturen"), "schaduw"),  # in shadow Pro writes nothing, so no test step either
        (bool(c.get("blokkade")), "andere_regeling"),
        (bool(c.get("stroomstoring")), "stroomstoring"),
        (bool(c.get("auto_laadt")), "auto_laadt"),
        (bool(c.get("negatieve_prijs")), "negatieve_prijs"),
        (bool(c.get("piek_actief")) or (c.get("netgrens_ruimte_w") is not None and c["netgrens_ruimte_w"] < GRENS_MARGE_W), "netgrens"),
        (c.get("modus") not in STAP_MODI, "plan"),
        (c.get("soc") is None or not (SOC_LO <= float(c["soc"]) <= SOC_HI), "laadniveau"),
        (not c.get("bronnen_vers", False), "meting_oud"),
        (c.get("rustig_s") is None or float(c["rustig_s"]) < RUST_S, "niet_rustig"),
        (c.get("net_afwijking_w") is None or abs(float(c["net_afwijking_w"])) > RUST_BAND_W, "niet_rustig"),
        (not c.get("kwaliteit_ok", False), "kwaliteit"),
        (c.get("sinds_vorige_s") is not None and float(c["sinds_vorige_s"]) < NA_UUR_S, "te_kort_na_vorige"),
        (int(c.get("rondes_vandaag") or 0) >= MAX_PER_DAG, "genoeg_vandaag"),
        (c.get("sinds_handmatig_s") is not None and float(c["sinds_handmatig_s"]) < HANDMATIG_S, "handmatig"),
    ]
    for cond, why in nee:
        if cond:
            return False, why
    return True, ""


class Proefstap:
    """One test round on one battery: ``HERHAAL`` steps of ``PROEF_W`` for ``PROEF_S`` with ``PAUZE_S`` between. ``delta(unit, now)`` is what the executor adds
    to the ask of that unit (W, + = more charge); ``meting``/``net`` hand in the measured battery power and the grid power with their time stamps."""

    def __init__(self) -> None:
        self.unit: str | None = None
        self.start: float | None = None
        self.n = 0
        self.basis_b: float | None = None
        self.basis_n: float | None = None
        self.t_bat: float | None = None
        self.t_net: float | None = None
        self.uit_bat: list[float] = []
        self.uit_net: list[float] = []
        self.laatste: float | None = None  # end of the last test round
        self.dag: str | None = None
        self.rondes_dag = 0
        self.log: list[str] = []

    @property
    def actief(self) -> bool:
        return self.unit is not None

    def begin(self, unit: str, now: float, dag: str) -> None:
        if self.dag != dag:
            self.dag, self.rondes_dag = dag, 0
        self.unit, self.n, self.uit_bat, self.uit_net = unit, 0, [], []
        self.rondes_dag += 1
        self._stap(now)

    def _stap(self, now: float) -> None:
        self.start, self.basis_b, self.basis_n, self.t_bat, self.t_net = now, None, None, None, None
        self.n += 1

    def in_stap(self, now: float) -> bool:
        return self.actief and self.start is not None and 0.0 <= now - self.start < PROEF_S

    def delta(self, unit: str, now: float) -> float:
        return PROEF_W if unit == self.unit and self.in_stap(now) else 0.0

    def stil_regelaar(self, now: float) -> bool:
        """During the step and 10 s after it the regulator of Nul op de Meter waits (it must not fight the step), and the seconds are not measured."""
        return self.actief and self.start is not None and 0.0 <= now - self.start < PROEF_S + 10.0

    def meting(self, unit: str, ts: float, w: float) -> None:
        if unit != self.unit or self.start is None:
            return
        if ts < self.start:
            self.basis_b = float(w)
        elif self.t_bat is None and self.basis_b is not None and float(w) - self.basis_b >= 0.5 * PROEF_W and ts - self.start < PROEF_S:
            self.t_bat = ts - self.start

    def net(self, ts: float, w: float) -> None:
        if self.start is None or not self.actief:
            return
        if ts < self.start:
            self.basis_n = float(w)
        elif self.t_net is None and self.basis_n is not None and float(w) - self.basis_n >= 0.5 * PROEF_W and ts - self.start < PROEF_S:
            self.t_net = ts - self.start  # the grid shows the step (more import, or less feed-in)

    def afbreken(self, now: float, why: str) -> None:
        self.log.append(f"afgebroken: {why}")
        self.unit, self.start, self.laatste = None, None, now

    def tick(self, now: float) -> tuple[float, float | None] | None:
        """Moves the round on. Returns (reaction time of the battery, of the whole chain up to the grid meter) when the round is done and the three steps agree; else None."""
        if not self.actief or self.start is None:
            return None
        if now - self.start < PROEF_S + PAUZE_S:
            return None
        if self.t_bat is not None:
            self.uit_bat.append(self.t_bat)
        if self.t_net is not None:
            self.uit_net.append(self.t_net)
        if self.n < HERHAAL:
            self._stap(now)
            return None
        unit, self.unit, self.start, self.laatste = self.unit, None, None, now
        if len(self.uit_bat) < HERHAAL:
            self.log.append(f"{unit}: niet alle stappen gemeten")
            return None
        m = statistics.median(self.uit_bat)
        if m <= 0 or (max(self.uit_bat) - min(self.uit_bat)) > SPREIDING * m:
            self.log.append(f"{unit}: uitkomsten te verschillend")
            return None
        return round(m, 1), (round(statistics.median(self.uit_net), 1) if len(self.uit_net) == HERHAAL else None)

    def to_dict(self) -> dict[str, Any]:
        return {"laatste": self.laatste, "dag": self.dag, "rondes_dag": self.rondes_dag}

    @classmethod
    def from_dict(cls, d: dict[str, Any] | None) -> "Proefstap":
        p = cls()
        d = d or {}
        p.laatste, p.dag, p.rondes_dag = d.get("laatste"), d.get("dag"), int(d.get("rondes_dag") or 0)
        return p
