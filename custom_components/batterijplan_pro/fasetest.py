"""Which phase is a battery on? A short test step with one battery, read on the grid meter per phase (no Home Assistant imports).

The test step itself is the one of the reaction time (``executor.proefstap``): the ask of ONE battery gets W more or less while the regulator waits, so the other batteries stay as they are.
Five blocks: rest, more charge, rest, more discharge, rest. Per block the average of the three phases and of the battery counts, without the first ``SKIP_S`` seconds. The phase that moves along with
the battery in BOTH directions, while the other two stay quiet, is its phase. Anything else is no result: nothing is assumed and it is tried again later.
"""
from __future__ import annotations

from typing import Any

STAP_W = 600.0
BLOKKEN = ((20.0, 0), (30.0, 1), (20.0, 0), (30.0, -1), (20.0, 0))  # (seconds, direction: + = more charge)
DUUR_S = sum(s for s, _r in BLOKKEN)
SKIP_S = 10.0  # the battery and the meter need this long to follow
GEVOLGD = 0.5  # the battery itself must move at least this share of the step
MEE = 0.7  # the phase of the battery moves at least this share of what the battery moved
STIL = 0.25  # the other phases move at most this share
ONRUSTIG_W = 200.0  # the rest blocks differ more than this on a phase: the house was not quiet
RUST_S, RUST_BAND_W = 60.0, 200.0  # before the start: the house use stayed within this band this long
NA_MISLUKT_S = 600.0  # no clear result: try this battery again after ten minutes 
TUSSEN_S = 600.0  # between two tests, whatever the battery
MAX_PER_DAG = 6  # tries per battery per day
KWARTIER_S, MARGE_S = 900.0, 30.0  # the plan changes per quarter: the whole test fits in the running one 
SOC_LO, SOC_HI = 20.0, 80.0


def blok(t: float) -> tuple[int, float] | None:
    """(number of the block, seconds in it) at ``t`` seconds after the start; None when the test is over."""
    for i, (duur, _r) in enumerate(BLOKKEN):
        if t < duur:
            return i, t
        t -= duur
    return None


def past_in_kwartier(now: float) -> bool:
    return KWARTIER_S - now % KWARTIER_S >= DUUR_S + MARGE_S


def beoordeel(metingen: list[tuple[int, dict[int, float], float]], stap_w: float = STAP_W) -> tuple[int | None, str]:
    """``metingen``: (block, {phase: W}, battery W, + = charging) after the first seconds of each block. Returns (the phase, "") or (None, why not)."""
    per: list[list[tuple[dict[int, float], float]]] = [[] for _ in BLOKKEN]
    for i, fasen, bat in metingen:
        per[i].append((fasen, bat))
    if not all(per):
        return None, "te_weinig_metingen"
    fase = {p: [sum(f[p] for f, _b in rij) / len(rij) for rij in per] for p in (1, 2, 3)}
    bat = [sum(b for _f, b in rij) / len(rij) for rij in per]
    laad, ontlaad = bat[1] - (bat[0] + bat[2]) / 2, bat[3] - (bat[2] + bat[4]) / 2
    if laad < GEVOLGD * stap_w or ontlaad > -GEVOLGD * stap_w:
        return None, "batterij_volgt_niet"
    if any(max(m[0], m[2], m[4]) - min(m[0], m[2], m[4]) > ONRUSTIG_W for m in fase.values()):
        return None, "onrustig"
    d1 = {p: m[1] - (m[0] + m[2]) / 2 for p, m in fase.items()}
    d2 = {p: m[3] - (m[2] + m[4]) / 2 for p, m in fase.items()}
    past = [p for p in fase if d1[p] >= MEE * laad and d2[p] <= MEE * ontlaad and all(abs(d1[q]) <= STIL * laad and abs(d2[q]) <= -STIL * ontlaad for q in fase if q != p)]
    return (past[0], "") if len(past) == 1 else (None, "onduidelijk")


def meting(metingen: list[tuple[int, dict[int, float], float]]) -> str:
    """What was measured, for the log: the average per block and how far battery and phases moved, so every result can be checked by hand. "" when a block has no sample."""
    per: list[list[tuple[dict[int, float], float]]] = [[] for _ in BLOKKEN]
    for i, fasen, bat in metingen:
        per[i].append((fasen, bat))
    if not all(per):
        return ""
    rijen = [("batterij", [sum(b for _f, b in rij) / len(rij) for rij in per])] + [(f"fase {p}", [sum(f[p] for f, _b in rij) / len(rij) for rij in per]) for p in (1, 2, 3)]
    blokken = "; ".join(f"{naam} " + "/".join(f"{w:.0f}" for w in m) for naam, m in rijen)
    schuif = ["; ".join(f"{naam} {m[i] - (m[i - 1] + m[i + 1]) / 2:+.0f}" for naam, m in rijen) for i in (1, 3)]
    return f"W per blok (rust/meer laden/rust/meer ontladen/rust): {blokken}. Verschuiving bij laden: {schuif[0]}. Bij ontladen: {schuif[1]}."


class Fasetest:
    """One test at a time. ``delta(now)`` is what the executor adds to the ask of ``unit`` (W, + = more charge)."""

    def __init__(self) -> None:
        self.unit: str | None = None
        self.start = 0.0
        self.metingen: list[tuple[int, dict[int, float], float]] = []
        self.laatste = 0.0  # end of the last test
        self.meting = ""  # what the last finished test measured
        self.plan: Any = None  # what Pro was doing when the test started; a change ends the test
        self.pogingen: dict[str, int] = {}  # tests without a result since the last one with (kept by Pro)
        self.wacht: dict[str, float] = {}  # per unit: not before this moment
        self.dag: tuple[str, dict[str, int]] = ("", {})
        self._huis: list[tuple[float, float]] = []

    def rustig(self, now: float, huis_w: float | None) -> bool:
        """Did the house use (grid minus batteries) stay within the band for ``RUST_S``? Called every step."""
        if huis_w is None:
            self._huis = []
            return False
        self._huis.append((now, huis_w))
        while len(self._huis) > 1 and self._huis[1][0] <= now - RUST_S:
            self._huis.pop(0)
        w = [x for _t, x in self._huis]
        return self._huis[0][0] <= now - RUST_S and max(w) - min(w) <= RUST_BAND_W

    def mag(self, unit: str, now: float, dag: str) -> bool:
        n = self.dag[1].get(unit, 0) if self.dag[0] == dag else 0
        return self.unit is None and now - self.laatste >= TUSSEN_S and now >= self.wacht.get(unit, 0.0) and n < MAX_PER_DAG

    def begin(self, unit: str, now: float, dag: str) -> None:
        if self.dag[0] != dag:
            self.dag = (dag, {})
        self.dag[1][unit] = self.dag[1].get(unit, 0) + 1
        self.unit, self.start, self.metingen, self.plan = unit, now, [], None

    def delta(self, now: float) -> float:
        b = blok(now - self.start) if self.unit else None
        return 0.0 if b is None else BLOKKEN[b[0]][1] * STAP_W

    def meet(self, now: float, fasen: dict[int, float], bat_w: float) -> None:
        b = blok(now - self.start)
        if b is not None and b[1] >= SKIP_S and set(fasen) == {1, 2, 3}:
            self.metingen.append((b[0], dict(fasen), float(bat_w)))

    def klaar(self, now: float) -> tuple[str, int | None, str] | None:
        """(unit, phase or None, why not) once the time is up; None while it runs."""
        if self.unit is None or now - self.start < DUUR_S:
            return None
        unit, (fase, waarom) = self.unit, beoordeel(self.metingen)
        self.meting = meting(self.metingen)
        if fase:
            self.pogingen.pop(unit, None)
        else:
            self.pogingen[unit] = self.pogingen.get(unit, 0) + 1
        self._einde(now, None if fase else NA_MISLUKT_S)
        return unit, fase, waarom

    def afbreken(self, now: float, telt: bool = True) -> str | None:
        """Stop the running test; ``telt`` False (the plan changed): not one of the tries of the day."""
        unit = self.unit
        if unit is not None:
            if not telt:
                self.dag[1][unit] -= 1
            self._einde(now, TUSSEN_S)
        return unit

    def _einde(self, now: float, wacht_s: float | None) -> None:
        if wacht_s is not None and self.unit:
            self.wacht[self.unit] = now + wacht_s
        self.unit, self.metingen, self.laatste = None, [], now


def uit_opslag(d: Any) -> dict[str, dict[str, Any]]:
    """The stored results: {unit: {"fase": 1..3, "tijd": timestamp, "apparaat": device id, "meting": what was measured}}; anything else is left out, so is a result without its
    measurement (from before 13-12-2026: it cannot be checked, that battery is tested again)."""
    return {str(k): {"fase": v["fase"], "tijd": float(v.get("tijd") or 0), "apparaat": str(v.get("apparaat") or ""), "meting": str(v["meting"])}
            for k, v in (d if isinstance(d, dict) else {}).items() if isinstance(v, dict) and v.get("fase") in (1, 2, 3) and v.get("meting")}
