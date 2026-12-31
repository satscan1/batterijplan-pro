"""Profiles of the Nul-op-de-Meter regulation per meter pace (own design, principles only, no Home Assistant imports).

What counts is not the DSMR version of the meter but the REAL pace at which the grid measurement arrives in Home Assistant (a meter can measure every second
while the integration passes a value on every few seconds). Pro measures that pace itself, passively, from the readings that arrive (``TempoMeter``),
measures the reaction time of each battery (``reactietijd.py``) and chooses the profile itself; the user only sees the outcome (a line in the learning log).

Profiles:

* ``p1_5``   the grid measurement arrives every ~5 s: the proven values (Kp 0.3, Ki 0.3, Kd 0.1, error damped 20 %, output 0 %, hysteresis 30 W, threshold 20 W and 2 %, round 5 s)
* ``p1_1``   every ~1 s (P1)
* ``p1_10``  every ~10 s
* ``snel``   a fast meter (current clamps, the meter of the battery maker): ~1 s without the delay of a P1 meter

The control round is the pace of the meter, but never shorter than the reaction time of the slowest battery that works (a regulator that steps more often
than the battery follows starts to swing). The integrating part counts per round, so it is scaled with the round (the same strength per second as the proven
values at 5 s), but never above ``KI_MAX_RONDE`` per round (the simulation of 25-11-2026: above it the regulator overshoots when the battery follows within one round).
"""
from __future__ import annotations

import math
from collections import deque
from typing import Any

P1_1, P1_5, P1_10, SNEL = "p1_1", "p1_5", "p1_10", "snel"
PROFIELEN = (P1_1, P1_5, P1_10, SNEL)
LABEL = {
    P1_1: ("P1 per 1 s", "P1 every 1 s", "P1 jede 1 s"),
    P1_5: ("P1 per 5 s", "P1 every 5 s", "P1 alle 5 s"),
    P1_10: ("P1 per 10 s", "P1 every 10 s", "P1 alle 10 s"),
    SNEL: ("snelle meter", "fast meter", "schneller Zähler"),
}
TEMPO = {P1_1: 1.0, P1_5: 5.0, P1_10: 10.0, SNEL: 1.0}

# the proven values, at a round of 5 s
BASIS = {"nom_kp": 0.3, "nom_ki": 0.3, "nom_kd": 0.1, "nom_demping_fout": 20.0, "nom_demping_uit": 0.0, "nom_hysterese_w": 30.0}
BASIS_RONDE_S = 5.0
DREMPEL_W, DREMPEL_PCT = 20.0, 0.02  # a new set-point is only sent when it differs from the last one sent by at least 20 W AND at least 2 % (fixed, not learned)
KI_MAX_RONDE = 0.6  # never more integrating part per round than this (simulation 25-11-2026)
RONDE_MIN_S, RONDE_MAX_S = 4.0, 30.0  # (simulation 25-11-2026) a round under 4 s gives more changes per minute than the proven method (1 s meter, battery 2 s: 5.0 against 3.3) for hardly any gain: the bar 'no extra switching'
REACTIE_STANDAARD_S = 3.0  # Marstek over RS485 (ESPHome) or MQTT until it is measured; every other battery starts with the pace of its profile (``profielen.Tempo``)
RONDE_KWARTIER_S = 30.0  # the round with a battery that only gets a work mode per quarter (its own pace does not count for the others)
RONDE_TRAAG_MAX_S = 120.0  # the longest round for a battery that is not a Marstek over RS485 or MQTT (a longer reaction cannot be measured, reactietijd.MAX_S)

# platforms (integrations) of a fast meter: current clamps and meters of battery makers; an unknown platform counts as P1 (the most cautious)
SNELLE_PLATFORMS = frozenset({"shelly", "iotawatt", "emporia_vue", "sense", "refoss", "growatt_server", "solaredge_modbus", "victron", "zendure_ha"})


def profiel_voor(tempo_s: float | None, platform: str | None = None) -> str:
    """The profile for a measured pace (s between two readings in HA) and the platform of the grid sensor."""
    if tempo_s is None:
        return P1_5
    if tempo_s <= 2.5:
        return SNEL if (platform or "") in SNELLE_PLATFORMS else P1_1
    if tempo_s <= 7.5:
        return P1_5
    return P1_10


def ronde_s(tempo_s: float | None, reactie_s: float | None) -> float:
    """The control round: the pace of the meter, never shorter than the reaction time of the battery, rounded to half seconds."""
    t = max(float(tempo_s or BASIS_RONDE_S), float(reactie_s or 0.0), RONDE_MIN_S)
    return min(math.ceil(t * 2.0) / 2.0, RONDE_MAX_S)


def ronde_traag_s(s: float) -> float:
    """The round a battery with a pace of its own asks for (half seconds, at most ``RONDE_TRAAG_MAX_S``)."""
    return min(math.ceil(s * 2.0) / 2.0, RONDE_TRAAG_MAX_S)


# (1.2.1) a round longer than 30 s (a battery that is written once a minute, or that reacts slowly): the battery has done all of the last step before the next one, so one step takes nearly the whole error, by the
# integrating part alone. Smaller steps would make it slower than 1.2.0, which counted two steps of 30 s for each write (shown by simulation).
KI_LANG, KI_LANG_TRAAG = 0.9, 0.8
KI_MAX_TRAAG = 0.45  # the battery needs at least half a round to follow: never more than this per round (21 deel 11.2: hunting from 0.6 at 5 s delay)


def ki_max(ronde: float, reactie_s: float | None) -> float:
    """The highest integrating part per round that is safe with this battery: lower when the battery needs half a round or more to follow."""
    traag = (reactie_s or 0.0) >= 0.5 * ronde
    if ronde > RONDE_MAX_S:
        return KI_LANG_TRAAG if traag else KI_LANG
    return KI_MAX_TRAAG if traag else KI_MAX_RONDE


def ki_voor_ronde(ki_5s: float, ronde: float, reactie_s: float | None = None) -> float:
    """The integrating part per round: the same strength per second as ``ki_5s`` at a round of 5 s, never above ``ki_max``. At the proven round of 5 s the proven value stays."""
    v = float(ki_5s) * ronde / BASIS_RONDE_S
    return round(v if abs(ronde - BASIS_RONDE_S) < 1e-9 else min(v, ki_max(ronde, reactie_s)), 3)


def startwaarden(profiel: str, ronde: float, reactie_s: float | None = None) -> dict[str, float]:
    """The start values of a profile at a round (the learning starts from these). The new regulator takes one step per round, so ``nom_ki`` is the integrating
    part per round; ``nom_idle_s`` is the round."""
    v = dict(BASIS)
    v["nom_ki"] = ki_voor_ronde(BASIS["nom_ki"], ronde, reactie_s)
    v["nom_idle_s"] = ronde
    if ronde > RONDE_MAX_S:
        v.update({"nom_kp": 0.0, "nom_kd": 0.0, "nom_demping_fout": 0.0})
    return v


class TempoMeter:
    """The pace of the grid measurement, passively from the readings that arrive. A reading with the same value as before counts too when HA reports it
    (``state_reported``); without those reports a regulator that holds the grid at 0 W makes the meter look slower than it is, so the pace is a LOW percentile
    of the intervals (the smallest common interval), not the mean."""

    N = 240  # the last intervals
    MIN_N = 30
    PCT = 0.2

    def __init__(self) -> None:
        self.ts: deque[float] = deque(maxlen=self.N + 1)

    def add(self, ts: float) -> None:
        if self.ts and ts - self.ts[-1] < 0.3:  # the same reading twice (a change and a report of it)
            return
        self.ts.append(float(ts))

    def tempo(self) -> float | None:
        if len(self.ts) < self.MIN_N + 1:
            return None
        iv = sorted(b - a for a, b in zip(self.ts, list(self.ts)[1:]))
        x = iv[int(self.PCT * (len(iv) - 1))]
        return round(x * 2.0) / 2.0 if x < 3 else float(round(x))

    def to_dict(self) -> dict[str, Any]:
        return {"ts": list(self.ts)[-60:]}

    @classmethod
    def from_dict(cls, d: dict[str, Any] | None) -> "TempoMeter":
        t = cls()
        for x in (d or {}).get("ts") or []:
            t.add(float(x))
        return t


class Keuze:
    """Pro chooses the profile itself. A new measurement only changes the profile when it points to another profile for ``WISSEL_S`` without a break
    (a short disturbance of the meter does not switch); the change is one line in the learning log."""

    WISSEL_S = 3600.0

    def __init__(self) -> None:
        self.profiel: str | None = None
        self.tempo_s: float | None = None
        self.kandidaat: str | None = None
        self.sinds: float | None = None

    def update(self, now: float, tempo_s: float | None, platform: str | None) -> str | None:
        """Returns the new profile when it changed (also the first time), else None."""
        if tempo_s is None:
            return None
        p = profiel_voor(tempo_s, platform)
        if self.profiel is None:
            self.profiel, self.tempo_s = p, tempo_s
            return p
        if p == self.profiel:
            self.kandidaat = self.sinds = None
            self.tempo_s = tempo_s
            return None
        if p != self.kandidaat:
            self.kandidaat, self.sinds = p, now
            return None
        if now - (self.sinds or now) >= self.WISSEL_S:
            self.profiel, self.tempo_s, self.kandidaat, self.sinds = p, tempo_s, None, None
            return p
        return None

    def to_dict(self) -> dict[str, Any]:
        return {"profiel": self.profiel, "tempo_s": self.tempo_s}

    @classmethod
    def from_dict(cls, d: dict[str, Any] | None) -> "Keuze":
        k = cls()
        d = d or {}
        k.profiel = d.get("profiel") if d.get("profiel") in PROFIELEN else None
        k.tempo_s = d.get("tempo_s")
        return k
