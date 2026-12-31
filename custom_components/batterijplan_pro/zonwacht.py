"""The solar measurement when it drops out or misses a source (no Home Assistant imports).

* An inverter that switches off takes its sensor with it. Between sunset and sunrise a missing solar sensor is 0 W and nothing is told. By day it is 0 W too (an inverter sometimes does
  not start on a dark day), after a short time of holding the last valid value; it is told only when it stayed away for hours while the forecast clearly expects production.
* More feed-in than solar plus discharging batteries can give means the solar measurement misses an inverter or another source: after 10 minutes the house use is not learned, after
  30 minutes it is told .

``ZonWacht`` holds the state; the engine steps it once per sample, the source layer only reads the result.
"""
from __future__ import annotations

from typing import Any

ECHT, VAST, NACHT, DAG_NUL = "echt", "vast", "nacht", "dag_nul"
VAST_S = 300.0  # a short drop-out: the last valid value is held this long
LICHT_KW = 0.3  # the forecast "clearly expects production" from this power
WEG_MELD_S = 3 * 3600.0  # this long away (counted only while the forecast is that high) before it is told
NACHT_KW = 0.05  # without a known place: below this forecast it counts as night
SPRONG_W = 5000.0  # a jump upwards of more than this has to last before it is believed
SPRONG_S = 60.0
KWP_MARGE = 1.3  # with the kWp of the panels filled in: more than this times kWp is not possible
STAP_MAX_S = 120.0  # a longer gap between two samples does not count as time
MIST_MARGE_W = 200.0  # the feed-in may be this much (plus MIST_MARGE_PCT of the solar) above solar + discharging: slow inverter sensors
MIST_MARGE_PCT = 0.10
MIST_GAT_S = 120.0  # a shorter interruption does not restart the clock
MIST_LEREN_S = 600.0  # the user: after 10 minutes the house use is not learned
MIST_MELD_S = 1680.0  # the user: a message after 30 minutes; the phone (``meldingen.WACHT_S``) and Home Assistant (``SourceWatch.AFTER_S``) each wait another 120 s
MIST_HOUD_S = 36 * 3600.0  # the message stays this long after the last time it was seen (so a cloudy afternoon does not tell it again the next morning)


class ZonWacht:
    def __init__(self) -> None:
        self.stand: tuple[float, str] | None = None  # (W, ECHT | VAST | NACHT | DAG_NUL); None = not stepped yet
        self.lang_weg = False  # away long enough to be told; stays until a valid value is back
        self.mist_gemeld = False
        self._weg_s = 0.0
        self._mist_laatst = 0.0  # the last time the missing source was seen for MIST_MELD_S
        self._goed: tuple[float, float] | None = None  # (time, W) of the last valid value
        self._sprong: float | None = None  # since when a jump upwards is seen
        self._vorige: float | None = None
        self._mist_sinds: float | None = None
        self._mist_tot = 0.0

    def stap(self, now: float, w: float | None, dag: bool, kw: float, kwp: float = 0.0) -> tuple[float, str]:
        """``w``: what the chosen sensor (or the own measurement) says now, None = nothing; ``dag``: between sunrise and sunset; ``kw``: the forecast for now."""
        dt = 0.0 if self._vorige is None else min(max(now - self._vorige, 0.0), STAP_MAX_S)
        self._vorige = now
        if w is not None:
            w = max(w, 0.0)
            self._weg_s, self.lang_weg = 0.0, False
            last = self._goed[1] if self._goed else None
            impossible = kwp > 0 and w > kwp * 1000 * KWP_MARGE
            jump = last is not None and w - last > SPRONG_W
            if jump and not impossible:
                self._sprong = now if self._sprong is None else self._sprong
                jump = now - self._sprong < SPRONG_S
            if impossible or jump:
                self.stand = (last or 0.0, VAST)
            else:
                self._sprong = None
                self._goed = (now, w)
                self.stand = (w, ECHT)
            return self.stand
        self._sprong = None
        if not dag:
            self._goed = None  # the value of before the night says nothing about the morning
            self.stand = (0.0, NACHT)
            return self.stand
        if kw >= LICHT_KW:
            self._weg_s += dt
            if self._weg_s >= WEG_MELD_S:
                self.lang_weg = True
        if self._goed is not None and now - self._goed[0] <= VAST_S:
            self.stand = (self._goed[1], VAST)
        else:
            self.stand = (0.0, DAG_NUL)
        return self.stand

    def mist(self, now: float, export_w: float, zon_w: float, ontladen_w: float) -> bool:
        """One sample of the check for a missing source. True = it has lasted MIST_LEREN_S: the house use must not be learned now."""
        if export_w > zon_w + ontladen_w + MIST_MARGE_W + MIST_MARGE_PCT * zon_w:
            if self._mist_sinds is None or now - self._mist_tot > MIST_GAT_S:
                self._mist_sinds = now
            self._mist_tot = now
        if self._mist_sinds is None or now - self._mist_tot > MIST_GAT_S:
            self._mist_sinds = None
            return False
        duur = now - self._mist_sinds
        if duur >= MIST_MELD_S and self._mist_tot == now:
            self.mist_gemeld, self._mist_laatst = True, now
        return duur >= MIST_LEREN_S

    def verloop(self, now: float) -> None:
        if self.mist_gemeld and now - self._mist_laatst > MIST_HOUD_S:
            self.mist_gemeld = False

    # ---- storage: only what a restart must not forget, in coarse steps so it is not written every sample
    def to_dict(self) -> dict[str, Any]:
        return {"lang_weg": self.lang_weg, "weg_s": int(self._weg_s // 600 * 600), "mist": self.mist_gemeld, "mist_op": int(self._mist_laatst // 3600 * 3600)}

    def herstel(self, d: Any) -> None:
        if not isinstance(d, dict):
            return
        self.lang_weg = bool(d.get("lang_weg"))
        self.mist_gemeld = bool(d.get("mist"))
        self._weg_s = float(d.get("weg_s") or 0.0)
        self._mist_laatst = float(d.get("mist_op") or 0.0)
