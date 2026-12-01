"""Turns prices, the learned house use and the solar forecast into the planner's quarters (no Home Assistant imports)."""
from __future__ import annotations

from collections.abc import Callable
from datetime import datetime

try:  # package import (Home Assistant) or flat import (offline tests)
    from .planner import HOURS, Quarter
except ImportError:  # pragma: no cover
    from planner import HOURS, Quarter  # type: ignore[no-redef]

try:  # package import (Home Assistant) or flat import (offline tests)
    from . import tijd
except ImportError:  # pragma: no cover
    import tijd  # type: ignore[no-redef]


def solar_kw_at(pv_kw: dict[int, float], t: int) -> float:
    """Solar power (kW) at quarter start ``t`` from a forecast keyed by half-hour start (Solcast)."""
    return float(pv_kw.get(t // 1800 * 1800, 0.0) or 0.0)


def build_quarters(series: list[tuple[int, float, float]], profile_w: list[float | None], fallback_w: float,
                   pv_kw: dict[int, float], tz: str, limit_kwh: float | None = None,
                   use_w: dict[int, float] | None = None, offpeak: "Callable[[int], bool] | None" = None) -> list[Quarter]:
    """Quarters of the plan window: expected use from the learned hour profile (W per hour of day, fallback when an
    hour is not learned yet), expected solar from the forecast. ``use_w`` (quarter start -> W) overrides the profile."""
    z = tijd.zone(tz)
    have = len(profile_w) == 24
    out: list[Quarter] = []
    for t, buy, sell in series:
        h = datetime.fromtimestamp(t, z).hour
        w = profile_w[h] if (have and isinstance(profile_w[h], (int, float))) else fallback_w
        if use_w is not None and t in use_w:
            w = use_w[t]
        out.append(Quarter(t=t, buy=buy, sell=sell, use=max(float(w), 0.0) / 1000 * HOURS,
                           solar=max(solar_kw_at(pv_kw, t), 0.0) * HOURS, limit=limit_kwh, offpeak=bool(offpeak(t)) if offpeak else False))
    return out
