"""The power that is set in the battery itself, when its integration does not say it.

A battery can often do more than its owner set in the app of the maker (800 W instead of 2500 W). Where the integration gives no highest power, Pro only knew the factory value of the model. Here Pro keeps what it
MEASURED, per device and per direction, and ``battery.own_limit`` uses it as the lasting limit of that battery (source "gemeten").

* A battery that is new to Pro: right after its check (zelfcontrole.py) Pro asks the highest power once, only discharging. That one counts at once (``actief``).
* In ordinary use (``leer``): Pro asks more than comes out, steadily. Down only after this was seen on ``DAGEN`` different days; the limit is then the most that came out on those days.
* Up: at most once a week, for one minute, and only while the house asks more, Pro asks more than the limit (``proef``). What comes out is the new limit; a battery that simply follows has no such limit any more.

Three things that stay apart: ``wear.Edges.caps`` is a shortage of this moment (it lapses after four minutes), ``powerlearn`` how much of a command arrives, this the lasting limit. No Home Assistant in here."""

from __future__ import annotations

import math
from typing import Any

LADEN, ONTLADEN = "laden_w", "ontladen_w"
TEKORT = 0.85  # less than this share of what is asked is not the ordinary loss of the inverter
MIN_W = 100.0  # below this it did not really work: off line, a fault
STEVIG_S = 60.0  # what comes out must be the same this long ...
STEVIG_LEES = 4.0  # ... and at least this many readings of a battery that is read slowly
SPEELT_W, SPEELT = 50.0, 0.06  # "the same": within this much of the mean
DAGEN = 3  # down only after this many different days
VERGEET_DAGEN = 30  # a day longer ago than this does not count any more
WEEK_S = 7 * 86400.0  # looked at again at most once in this time, per battery and direction
PROEF_S = 60.0
VRAAGT = 0.25  # the house asks clearly more: this share of the limit on top of it ...
VRAAGT_S = 20.0  # ... for this long
STAP_W = 50.0  # a set power is a round number: what came out is rounded up to this
SOC_LO, SOC_HI = 20.0, 80.0


def rond(w: float) -> float:
    """What came out, as a set power: the next ``STAP_W`` up (a few W of loss do not make it lower)."""
    return math.ceil((w - 5.0) / STAP_W) * STAP_W


def zonder_verlies(got: float, verhouding: float | None) -> float:
    """What came out in the terms of what is asked. A ratio under ``TEKORT`` is no loss but a shortage (learned before the limit was known): not used."""
    return got / verhouding if verhouding and TEKORT <= verhouding <= 1.0 / TEKORT else got


class Eigengrens:
    """``rijen``: unit key -> {"apparaat", "laden_w": {...}, "ontladen_w": {...}}; per direction ``w`` (the limit, None = none), ``tijd`` (when it was set), ``dagen`` ({day: W}, seen lower) and ``proef`` (when last asked more)."""

    def __init__(self) -> None:
        self.rijen: dict[str, dict[str, Any]] = {}
        self.vies = False  # something to store
        self.veranderd: list[tuple[str, str, float | None, float | None]] = []  # (key, direction, was, is) since the engine last looked
        self._loop: dict[tuple[str, str], list[float]] = {}  # the steady shortage that runs: [since, sum, n, least asked]
        self._meer: dict[tuple[str, str], list[float]] = {}  # it gives more than its limit: the same
        self._wil: dict[tuple[str, str], float] = {}  # since when the house asks clearly more than the limit
        self.bezig: tuple[str, str, float, float] | None = None  # (key, direction, until, W it may go to)

    # ---- asking
    def _rij(self, key: str, apparaat: str, richting: str) -> dict[str, Any]:
        r = self.rijen.get(key)
        if r is None or r["apparaat"] != apparaat:  # another device: nothing of the old one holds
            r = self.rijen[key] = {"apparaat": apparaat}
        return r.setdefault(richting, {"w": None, "tijd": 0.0, "dagen": {}, "proef": 0.0})

    def van(self, key: str, apparaat: str) -> dict[str, float]:
        """The measured limits of this very device: {"laden_w": W, "ontladen_w": W}, only what is known."""
        r = self.rijen.get(key)
        if not apparaat or r is None or r["apparaat"] != apparaat:
            return {}
        return {k: float(r[k]["w"]) for k in (LADEN, ONTLADEN) if (r.get(k) or {}).get("w")}

    def proef_w(self, key: str, richting: str, now: float) -> float | None:
        """How far it may go for the look of once a week; None = no look now."""
        b = self.bezig
        return b[3] if b is not None and b[:2] == (key, richting) and now < b[2] else None

    # ---- measuring
    def _zet(self, key: str, apparaat: str, richting: str, w: float | None, now: float) -> None:
        d = self._rij(key, apparaat, richting)
        was, d["w"], d["tijd"], d["dagen"], self.vies = d["w"], w, now, {}, True
        if was != w:
            self.veranderd.append((key, richting, was, w))
        for x in (self._loop, self._meer, self._wil):
            x.pop((key, richting), None)

    def actief(self, key: str, apparaat: str, gevraagd: float, gegeven: float, now: float) -> float | None:
        """The one measurement after the check of a new battery (discharging, W without a sign). Returns the limit, or None when it did what was asked or nothing that counts."""
        if not apparaat or gegeven < MIN_W or gegeven >= TEKORT * gevraagd:
            return None
        self._zet(key, apparaat, ONTLADEN, min(rond(gegeven), gevraagd), now)
        return self.van(key, apparaat).get(ONTLADEN)

    def _stevig(self, loop: dict[tuple[str, str], list[float]], k: tuple[str, str], now: float, w: float, vraag: float, duur: float) -> tuple[float, float] | None:
        """(mean of what came out, least asked) once it was the same for ``duur`` s."""
        x = loop.get(k)
        if x is not None and abs(w - x[1] / x[2]) > max(SPEELT_W, SPEELT * x[1] / x[2]):
            x = None
        if x is None:
            loop[k] = [now, w, 1.0, vraag]
            return None
        x[1], x[2], x[3] = x[1] + w, x[2] + 1.0, min(x[3], vraag)
        return (x[1] / x[2], x[3]) if now - x[0] >= duur else None

    def leer(self, now: float, dag: str, rows: list[dict[str, Any]]) -> None:
        """One control step in ordinary use. Per unit that Pro steers: ``key``, ``apparaat``, ``asked_w`` (+ charge, - discharge, of the step before), ``measured_w`` (+ charging), ``verhouding`` (what it normally gives of
        what is asked, None = unknown), ``cap_w`` (the shortage of this moment, asked W, or None), ``top_w`` (the highest power without a measured limit: the model, or less when the user set less), ``soc``,
        ``koud``, ``uitlezen_s``, ``meer_w`` (what the house still asks on top, W), ``mag`` (per direction: may be measured, so the integration gives no highest power)."""
        gezien = set()
        for r in rows:
            a, m = float(r.get("asked_w") or 0.0), r.get("measured_w")
            key, ri = str(r["key"]), LADEN if a > 0 else ONTLADEN
            soc = r.get("soc")
            if not a or m is None or not r.get("apparaat") or not r["mag"].get(ri) or soc is None or not SOC_LO <= float(soc) <= SOC_HI or r.get("koud"):
                continue
            k = (key, ri)
            gezien.add(k)
            self._een(now, dag, r, k, abs(a), float(m) if a > 0 else -float(m))
        for x in (self._loop, self._meer, self._wil):
            for k in [k for k in x if k not in gezien]:
                x.pop(k)
        if self.bezig is not None and (now >= self.bezig[2] or self.bezig[:2] not in gezien):
            self.bezig = None

    def _een(self, now: float, dag: str, r: dict[str, Any], k: tuple[str, str], vraag: float, gegeven: float) -> None:
        d = self._rij(k[0], r["apparaat"], k[1])
        duur = max(STEVIG_S, STEVIG_LEES * float(r.get("uitlezen_s") or 0.0))
        w, grens, cap, top = zonder_verlies(gegeven, r.get("verhouding")), d["w"], r.get("cap_w"), float(r["top_w"])
        # more than the limit: up at once, with what came out; it simply does what is asked = there is no such limit any more
        if grens is not None and w > grens + max(SPEELT_W, SPEELT * grens):
            uit = self._stevig(self._meer, k, now, w, vraag, duur / 2)
            if uit is not None:
                self._zet(*self._wie(k, r), None if uit[0] >= TEKORT * uit[1] or rond(uit[0]) >= top else rond(uit[0]), now)
                self.bezig = None
            return
        self._meer.pop(k, None)
        # less than is asked, and steadily so. The regulation lowers what it asks to the shortage of this moment (``cap_w``): that is the same shortage going on
        if w >= MIN_W and (w < TEKORT * vraag or cap is not None and k in self._loop and vraag >= TEKORT * float(cap)):
            uit = self._stevig(self._loop, k, now, w, vraag, duur)
            if uit is not None and w < TEKORT * min(top, grens or top):
                self._dag_erbij(now, dag, r, k, d, uit[0])
        else:
            self._loop.pop(k, None)
            if d["dagen"] and w > max(d["dagen"].values()) + max(SPEELT_W, SPEELT * w):  # it gives more than what was seen on those days: they say nothing
                d["dagen"], self.vies = {}, True
        # once a week, while the house asks more
        if grens is None or self.bezig is not None:
            return
        if vraag < 0.9 * grens or float(r.get("meer_w") or 0.0) < max(VRAAGT * grens, SPEELT_W) or top < (1 + VRAAGT) * grens or now - max(d["tijd"], d["proef"]) < WEEK_S:
            self._wil.pop(k, None)
        elif now - self._wil.setdefault(k, now) >= VRAAGT_S:
            self.bezig, d["proef"], self.vies = (k[0], k[1], now + max(PROEF_S, duur), top), now, True
            self._wil.pop(k, None)

    @staticmethod
    def _wie(k: tuple[str, str], r: dict[str, Any]) -> tuple[str, str, str]:
        return k[0], str(r["apparaat"]), k[1]

    def _dag_erbij(self, now: float, dag: str, r: dict[str, Any], k: tuple[str, str], d: dict[str, Any], w: float) -> None:
        oud = d["dagen"].get(dag)
        if oud is not None and w <= oud + 1.0:
            return
        d["dagen"][dag], self.vies = round(w, 1), True
        for x in sorted(d["dagen"])[:-DAGEN]:
            d["dagen"].pop(x)
        if len(d["dagen"]) >= DAGEN:
            self._zet(*self._wie(k, r), rond(max(d["dagen"].values())), now)

    def opruimen(self, dag_grens: str) -> None:
        """Days before ``dag_grens`` (ISO) do not count any more."""
        for r in self.rijen.values():
            for ri in (LADEN, ONTLADEN):
                d = r.get(ri)
                for x in [x for x in (d or {}).get("dagen", {}) if x < dag_grens]:
                    d["dagen"].pop(x)
                    self.vies = True


def uit_opslag(d: Any) -> dict[str, dict[str, Any]]:
    """The stored measurements; anything Pro does not know is left out and measured again."""
    out: dict[str, dict[str, Any]] = {}
    for key, r in (d if isinstance(d, dict) else {}).items():
        if not isinstance(r, dict) or not r.get("apparaat"):
            continue
        rij: dict[str, Any] = {"apparaat": str(r["apparaat"])}
        for ri in (LADEN, ONTLADEN):
            v = r.get(ri)
            try:
                if isinstance(v, dict):
                    w = v.get("w")
                    rij[ri] = {"w": float(w) if w and float(w) >= MIN_W else None, "tijd": float(v.get("tijd") or 0.0), "proef": float(v.get("proef") or 0.0),
                               "dagen": {str(a): float(b) for a, b in (v.get("dagen") or {}).items() if float(b) >= MIN_W}}
            except (TypeError, ValueError, AttributeError):
                rij.pop(ri, None)
        out[str(key)] = rij
    return out
