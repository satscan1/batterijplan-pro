# Versie: 23--11--2026 11:13 | Map: /config/custom_components/batterijplan_pro/nomhist.py | Tag: [BATTERIJPLAN PRO]
"""Uurgeschiedenis Nul op de Meter .

Per volledig uur een samenvatting van de NOM-kwaliteit, 7 dagen bewaard in eigen storage (1x per uur schrijven).
De schakelaar Uurgeschiedenis NUL op de Meter (Expert) bepaalt of er bijgehouden wordt; uit = niets schrijven,
bestaande uren blijven staan (geen verwijdering).

Velden per uur:
  uur           YYYY-MM-DDTHH
  s             seconden geregeld (excl. bewust)
  p50           % tijd binnen ±50 W
  p100          % tijd binnen ±100 W
  pieken        aantal pieken > 300 W
  sw            setpoint-schommelingen
  gem_w         gemiddeld netvermogen t.o.v. 0 W (alleen geregelde tijd, niet bewust)
  piek_plus     grootste piek naar boven (W, positief)
  piek_min      grootste piek naar beneden (W, negatief)
  ev            auto laadde (bool)
  sb_s          seconden bewust afnemen
  plan          plan-acties dat uur (bijv. "OOZ")
  leer_mee      meetelde voor het leren (nomleer.score is not None)
  leerstap      actieve leerstap (param + richting) of None
  toestand      leertoestand (lerend/afgesteld/opnieuw_lerend)
  oordeel       goed/matig/slecht

Bij herstart is het lopende uur kwijt (acceptabel; de accumulator wordt niet bewaard): zo'n uur krijgt gem_w, piek_plus en piek_min op None (onbekend) en plan ''.
"""
from __future__ import annotations

from typing import Any

try:
    from . import nomleer
except ImportError:
    import nomleer  # type: ignore[no-redef]

KEEP_S = 7 * 86400.0
MIN_S = 60.0
GOOD = 75.0
FAIR = 50.0


def oordeel_score(p50: float) -> str:
    if p50 >= GOOD:
        return "goed"
    if p50 >= FAIR:
        return "matig"
    return "slecht"


OORDEEL_KLEUR = {"goed": "#66bb6a", "matig": "#ff9800", "slecht": "#dc2626"}
OORDEEL_TEKST = {
    "goed": {"nl": "goed", "en": "good", "de": "gut"},
    "matig": {"nl": "matig", "en": "fair", "de": "mäßig"},
    "slecht": {"nl": "slecht", "en": "poor", "de": "schlecht"},
}


class Accumulator:
    """Running-hour accumulator, fed every control step. Not persisted.

    The hour is closed by ``Engine.tune`` once per quarter, AFTER the control steps of the new hour have started (23-11-2026): the figures of a finished hour therefore wait in ``done``
    (the last few hours) and are fetched by key. Before this the first step of the new hour emptied the accumulator and the hour was closed with zeros and no plan."""

    KEEP_DONE = 3

    def __init__(self) -> None:
        self.done: dict[str, dict[str, Any]] = {}  # finished hours (key -> view), waiting for ``close_hour``
        self.reset()

    def reset(self) -> None:
        self.key: str | None = None
        self.s = 0.0
        self.sum_w = 0.0
        self.max_w = 0.0
        self.min_w = 0.0
        self.plans: list[str] = []
        self.ev_any = False

    def _roll(self, key: str) -> None:
        """Another hour starts: what the running hour gathered goes to ``done`` (when it gathered something) and the accumulator starts again."""
        if self.key is not None and self.key != key and (self.s > 0 or self.plans):
            self.done[self.key] = self.view()
            for old in sorted(self.done)[:-self.KEEP_DONE]:
                del self.done[old]
        if self.key != key:
            self.reset()
            self.key = key

    def sample(self, key: str, dt_s: float, grid_w: float, bewust: bool, ev_active: bool) -> None:
        self._roll(key)
        self.s += dt_s
        self.sum_w += grid_w * dt_s
        if grid_w > self.max_w:
            self.max_w = grid_w
        if grid_w < self.min_w:
            self.min_w = grid_w
        if ev_active:
            self.ev_any = True

    def add_plan(self, action: str, key: str | None = None) -> None:
        """The plan action of an hour; ``key``: that hour (the quarter step knows it), so an action never lands in the hour before."""
        if key is not None and key != self.key:
            if key in self.done:  # an hour that is already finished: its plan is complete
                return
            self._roll(key)
        if not self.plans or self.plans[-1] != action:
            self.plans.append(action)

    def view(self, key: str | None = None) -> dict[str, Any] | None:
        """The figures of the running hour, or of the finished hour ``key``; None when that hour is not known."""
        if key is not None and key != self.key:
            return self.done.get(key)
        return {
            "gem_w": round(self.sum_w / self.s, 1) if self.s > 0 else 0.0,
            "piek_plus": round(self.max_w, 0),
            "piek_min": round(self.min_w, 0),
            "ev": self.ev_any,
            "plan": "".join(self.plans),
        }


class NomHist:
    def __init__(self) -> None:
        self.hours: dict[str, dict[str, Any]] = {}

    def close_hour(self, key: str, nomstat_hour: dict[str, Any], acc: Accumulator, tuner_state: str, tuner_trial: dict[str, Any] | None) -> None:
        """Close a finished hour from nomstat and the accumulator."""
        h = nomstat_hour
        s = float(h.get("s") or 0.0)
        if s < MIN_S:
            return
        p50 = round(100.0 * float(h.get("s50") or 0.0) / s, 1)
        p100 = round(100.0 * float(h.get("s100") or 0.0) / s, 1)
        pieken = sum((h.get("pieken") or {}).values())
        av = acc.view(key) or {"gem_w": None, "piek_plus": None, "piek_min": None, "ev": False, "plan": ""}  # an hour the accumulator does not know (a restart in between): unknown, not 0
        leer_mee = nomleer.score(h) is not None
        leerstap = None
        if tuner_trial and tuner_trial.get("key"):
            d = tuner_trial.get("naar", 0) - tuner_trial.get("van", 0)
            leerstap = f"{tuner_trial['key']} {'↑' if d > 0 else '↓'}"
        self.hours[key] = {
            "s": round(s),
            "p50": p50,
            "p100": p100,
            "pieken": pieken,
            "sw": int(h.get("sw") or 0),
            "gem_w": av["gem_w"],
            "piek_plus": av["piek_plus"],
            "piek_min": av["piek_min"],
            "ev": av["ev"],
            "sb_s": round(float(h.get("sb") or 0.0)),
            "plan": av["plan"],
            "leer_mee": leer_mee,
            "leerstap": leerstap,
            "toestand": tuner_state,
            "oordeel": oordeel_score(p50),
        }

    def prune(self, now: float) -> None:
        cutoff = now - KEEP_S
        from datetime import datetime
        try:
            from . import tijd
        except ImportError:  # pragma: no cover
            import tijd  # type: ignore[no-redef]
        for key in list(self.hours):
            if len(key) != 13:
                del self.hours[key]
                continue
            try:
                t = datetime.strptime(key, "%Y-%m-%dT%H").replace(tzinfo=tijd.zone("UTC")).timestamp()
            except (ValueError, KeyError):
                del self.hours[key]
                continue
            if t < cutoff:
                del self.hours[key]

    def rows(self, limit: int = 48) -> list[dict[str, Any]]:
        out = []
        for key in sorted(self.hours, reverse=True):
            r = self.hours[key]
            out.append({"uur": key, **r})
            if len(out) >= limit:
                break
        return out

    def summary(self, date_prefix: str) -> dict[str, Any] | None:
        """Summary for a day (YYYY-MM-DD prefix). Weighted by seconds."""
        s_tot, s50_tot, pieken_tot, n = 0.0, 0.0, 0, 0
        for key, h in self.hours.items():
            if key[:10] != date_prefix:
                continue
            s = float(h.get("s") or 0)
            s_tot += s
            s50_tot += s * float(h.get("p50") or 0.0) / 100.0
            pieken_tot += int(h.get("pieken") or 0)
            n += 1
        if s_tot < MIN_S or n == 0:
            return None
        p50 = round(100.0 * s50_tot / s_tot, 1)
        return {"dag": date_prefix, "uren": n, "s": round(s_tot), "p50": p50, "pieken": pieken_tot, "oordeel": oordeel_score(p50)}

    def to_dict(self) -> dict[str, Any]:
        return {"hours": self.hours}

    @classmethod
    def from_dict(cls, d: dict[str, Any] | None) -> "NomHist":
        b = cls()
        if not isinstance(d, dict):
            return b
        for key, h in (d.get("hours") or {}).items():
            if isinstance(h, dict) and len(str(key)) == 13:
                h = dict(h)
                if h.get("gem_w") == 0 and not h.get("piek_plus") and not h.get("piek_min") and int(h.get("pieken") or 0) > 0:
                    h["gem_w"] = h["piek_plus"] = h["piek_min"] = None  # (23-11-2026) hours written with the empty accumulator: peaks but no peak value is impossible, so the figures are unknown, not 0
                b.hours[str(key)] = h
        return b
