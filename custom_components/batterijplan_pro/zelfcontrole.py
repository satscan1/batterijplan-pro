"""Does a battery of a make that is new to Pro do what Pro asks? One check before Pro steers it (no Home Assistant imports).

The same step as the test of the phase (``fasetest.py``) and the same quiet moment, but from rest: stop, charge, stop, discharge, stop. Per block the average of the power of the battery itself counts, without the first
seconds in which it follows. How long a block lasts follows from the profile: an integration that reads its battery every 30 seconds needs longer blocks. Judged at the end of every block, so a battery that does something
else is stopped at once. With a power per phase of the grid meter the same measurements tell the phase as well.

Only a battery whose profile asks for it (``Profile.zelfcontrole``) is checked, once per device. Every other battery never comes here.
"""
from __future__ import annotations

from typing import Any

try:  # package import (Home Assistant) or flat import (offline tests)
    from . import fasetest
except ImportError:  # pragma: no cover
    import fasetest  # type: ignore[no-redef]

STAP_W = fasetest.STAP_W
STAP_MIN_W = 200.0  # with less than this the answer of the battery cannot be told from rest
STAPPEN = (0, 1, 0, -1, 0)  # rest, charge, rest, discharge, rest
RAND_S = 15.0  # beside the time between two readings: the battery follows and the meter shows it
SOC_LO, SOC_HI = fasetest.SOC_LO, fasetest.SOC_HI
GOED = fasetest.GEVOLGD  # at least this share of the step: it did what was asked
STIL = fasetest.STIL  # at most this share: it did nothing, or it stopped
OPNIEUW_S = fasetest.NA_MISLUKT_S
MAX_PER_DAG = fasetest.MAX_PER_DAG
CODES = ("laden_verkeerd", "ontladen_verkeerd", "laden_niets", "ontladen_niets", "stopt_niet", "geweigerd")
METEN = "meten"


def tijden(uitlezen_s: float) -> tuple[float, float]:
    """(seconds per block, seconds at its start that do not count) for a battery that is read every ``uitlezen_s`` seconds (0 = as it changes)."""
    if uitlezen_s <= 0:
        return 30.0, fasetest.SKIP_S
    skip = uitlezen_s + RAND_S
    return skip + uitlezen_s + RAND_S, skip


def oordeel(richting: int, w: float, rust: float, stap_w: float) -> str:
    """What one block says: "" = as asked, a code of ``CODES``, or "onduidelijk". ``w``: the average power of the block (+ = charging), ``rust``: that of the first block."""
    d = w - rust
    if richting == 0:
        return "" if abs(d) <= STIL * stap_w else "stopt_niet" if abs(d) >= GOED * stap_w else "onduidelijk"
    d *= richting
    naam = "laden" if richting > 0 else "ontladen"
    return "" if d >= GOED * stap_w else f"{naam}_verkeerd" if d <= -STIL * stap_w else f"{naam}_niets" if d < STIL * stap_w else "onduidelijk"


class Zelfcontrole:
    """One check at a time. ``opdracht(key)`` is what the battery is asked (W, + = charging) instead of a share of the plan."""

    def __init__(self) -> None:
        self.unit: str | None = None
        self.stappen: tuple[float, ...] = ()  # W per block
        self.soort = ""  # "" = the check itself, METEN = the measurement of the power that is set in the battery
        self.nr = 0
        self.t0 = self.begonnen = 0.0
        self.stap_w = STAP_W
        self.blok_s, self.skip_s = tijden(0.0)
        self.fase_mee = False  # the phase is looked for as well: the regulator waits meanwhile
        self.mislukt: float | None = None  # since when the command of this block does not arrive
        self.metingen: list[tuple[int, dict[int, float], float]] = []
        self.uitslag: dict[str, dict[str, Any]] = {}  # unit -> {"apparaat", "stand": goed | fout, "code", "tijd", "meting"} (kept by Pro)
        self.open: set[str] = set()  # units Pro wrote to for a check and that are not handed back yet (kept by Pro before the first write; the same object as ``herstel.Book.proef``)
        self.laatste = 0.0
        self.wacht: dict[str, float] = {}
        self.dag: tuple[str, dict[str, int]] = ("", {})
        self.einde: tuple[str, str, list[list[float]]] = ("", "", [])  # (unit, what was measured as text and as [asked, given] per block) of the check that ended last
        self.plan: Any = None  # what the other batteries do while the phase is looked for as well
        self.vies = False

    # ---- the result
    def van(self, key: str, apparaat: str) -> dict[str, Any] | None:
        """The result of this very device in this place; None = not checked."""
        r = self.uitslag.get(key)
        return r if r is not None and r["apparaat"] == apparaat else None

    def opnieuw(self, key: str) -> None:
        """The button "Opnieuw proberen": as if the battery was not checked yet today."""
        self.uitslag.pop(key, None)
        self.wacht.pop(key, None)
        self.dag[1].pop(key, None)
        self.vies = True

    def beurten(self, key: str, dag: str) -> int:
        return self.dag[1].get(key, 0) if self.dag[0] == dag else 0

    # ---- the check
    def mag(self, key: str, now: float, dag: str) -> bool:
        return self.unit is None and key not in self.open and now >= self.wacht.get(key, 0.0) and self.beurten(key, dag) < MAX_PER_DAG

    def begin(self, key: str, now: float, dag: str, stap_w: float, uitlezen_s: float, fase_mee: bool) -> None:
        if self.dag[0] != dag:
            self.dag = (dag, {})
        self.dag[1][key] = self.dag[1].get(key, 0) + 1
        self.unit, self.soort, self.stap_w, self.fase_mee, self.begonnen = key, "", float(stap_w), fase_mee, now
        self.plan = None
        self.blok_s, self.skip_s = tijden(uitlezen_s)
        self._loop(now, tuple(s * self.stap_w for s in STAPPEN))

    def _loop(self, now: float, stappen: tuple[float, ...]) -> None:
        self.stappen, self.nr, self.t0, self.mislukt, self.metingen = stappen, 0, now, None, []
        self.open.add(self.unit or "")
        self.vies = True

    def meten(self, key: str, now: float, w: float) -> None:
        """Right after a good check: ask ``w`` W (+ = charging) for one block and stop."""
        self.unit, self.soort, self.fase_mee = key, METEN, False
        self._loop(now, (float(w), 0.0))

    def duur_s(self) -> float:
        return self.blok_s * len(self.stappen)

    def opdracht(self) -> dict[str, float] | None:
        """What the batteries of a check are asked now: the running one its block, one that still has to be handed back nothing."""
        out = {k: 0.0 for k in self.open}
        if self.unit is not None:
            out[self.unit] = self.stappen[self.nr]
        return out or None

    def fase_mee_nu(self) -> bool:
        return self.unit is not None and self.fase_mee

    def verzonden(self, key: str, goed: bool, now: float) -> None:
        """Did the command of this step arrive? A block counts from the moment its command did."""
        if key != self.unit:
            return
        if goed and self.mislukt is not None:
            self.t0, self.mislukt = now, None
        elif not goed and self.mislukt is None:
            self.mislukt = now

    def stap(self, now: float, fasen: dict[int, float], bat_w: float) -> tuple[str, str] | None:
        """One control step of the running check. None while it goes on, else (stand, code): ("goed", ""), ("fout", a code), ("onduidelijk", why) or ("gemeten", "")."""
        if self.mislukt is not None:
            return self._klaar(now, "fout", "geweigerd") if now - self.mislukt >= self.blok_s else None
        t = now - self.t0
        if t < self.blok_s:
            if t >= self.skip_s:
                self.metingen.append((self.nr, dict(fasen), float(bat_w)))
            return None
        w = self.gemiddeld(self.nr)
        if w is None:
            return self._klaar(now, "onduidelijk", "te weinig metingen")
        if self.soort == METEN:
            if self.nr == len(self.stappen) - 1:
                return self._klaar(now, "gemeten", "")
        else:
            wat = oordeel(STAPPEN[self.nr], w, 0.0 if self.nr == 0 else float(self.gemiddeld(0) or 0.0), self.stap_w)
            if self.nr == 0 and wat:  # it did not rest to begin with: nothing can be said of what follows
                return self._klaar(now, "onduidelijk", "de batterij stond niet stil")
            if wat:
                return self._klaar(now, "onduidelijk" if wat == "onduidelijk" else "fout", wat if wat != "onduidelijk" else f"te weinig verschil in blok {self.nr + 1}")
            if self.nr == len(self.stappen) - 1:
                return self._klaar(now, "goed", "")
        self.nr, self.t0 = self.nr + 1, now
        return None

    def gemiddeld(self, nr: int) -> float | None:
        w = [b for i, _f, b in self.metingen if i == nr]
        return sum(w) / len(w) if w else None

    def fase(self) -> tuple[int | None, str]:
        """The phase out of the measurements of a check that was good."""
        rij = [m for m in self.metingen if set(m[1]) == {1, 2, 3}]
        return fasetest.beoordeel(rij, self.stap_w) if self.fase_mee else (None, "")

    def meting(self) -> str:
        """What was measured, for the log and the report: asked and given per block."""
        return "; ".join(f"{self.stappen[i]:+.0f} W: {'geen meting' if (w := self.gemiddeld(i)) is None else f'{w:+.0f} W'}" for i in range(min(self.nr + 1, len(self.stappen))))

    def _klaar(self, now: float, stand: str, code: str) -> tuple[str, str]:
        paren = [[round(self.stappen[i]), round(w)] for i in range(min(self.nr + 1, len(self.stappen))) if (w := self.gemiddeld(i)) is not None]
        self.einde = (self.unit or "", self.meting(), paren)
        if stand == "onduidelijk":
            self.wacht[self.unit or ""] = now + OPNIEUW_S
        self.unit, self.laatste, self.vies = None, now, True
        return stand, code

    def bewaar(self, key: str, apparaat: str, stand: str, code: str, now: float) -> None:
        self.uitslag[key] = {"apparaat": apparaat, "stand": stand, "code": code, "tijd": now, "meting": self.einde[1], "blokken": self.einde[2]}
        self.vies = True

    def afbreken(self, now: float, telt: bool = True) -> str | None:
        """Stop the running check without a result (the moment is not quiet or safe any more). The battery stays in ``open`` until it is handed back."""
        key = self.unit
        if key is not None:
            if not telt:
                self.dag[1][key] = max(self.dag[1].get(key, 1) - 1, 0)
            self._klaar(now, "onduidelijk", "")
        return key

    def los(self, keys: Any) -> None:
        """These units are handed back, or steered by Pro from here on."""
        for k in keys:
            self.open.discard(k)


def uit_opslag(d: Any) -> dict[str, dict[str, Any]]:
    """The stored results; anything Pro does not know is left out, so that battery is checked again."""
    out: dict[str, dict[str, Any]] = {}
    for k, v in (d if isinstance(d, dict) else {}).items():
        if isinstance(v, dict) and v.get("apparaat") and (v.get("stand") == "goed" or v.get("stand") == "fout" and v.get("code") in CODES):
            out[str(k)] = {"apparaat": str(v["apparaat"]), "stand": v["stand"], "code": str(v.get("code") or ""), "tijd": float(v.get("tijd") or 0), "meting": str(v.get("meting") or ""), "blokken": [[float(a), float(b)] for a, b in v.get("blokken") or []]}
    return out
