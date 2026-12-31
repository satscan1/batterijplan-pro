"""Maintenance charge (no Home Assistant imports).

A battery is best off when it now and then goes completely empty and then to 100 %: the reading of its charge level then stays right. With the setting "Onderhoudslading" at 1, 2, 3 or 4 weeks, Pro does ONE round
when the battery did not go through one by itself during that period:
  1. empty: really discharging, the house first and the rest to the grid in the dearest quarters, ready within ``LEEG_DOEL_S``; when the battery may not feed in only with Nul op de Meter.
     Down to the lowest level of the battery itself (the "Laagste lading" of the settings counts, the minimum reserve and the safety margin do not); at most ``LEEG_S``, and when
     it will not get empty in that time only until its lowest point;
  2. full: without standing empty for long (planner.RONDE_WACHT) on to 100 %, also with a lower "Hoogste lading"; a limit that is set in the battery itself stays; at most ``VOL_S``.
After that the reserve and the highest level count again. Flanders with peak shaving: the reserve stays, so only step 2. Every battery is counted by itself (``tel``): empty and after that 100 %, seen by Pro.
Battery Capacity Pro calls 95 % full, so its "last full charge" only counts for the time before Pro counted rounds.

Two or more batteries: ONE at a time does the round, the others keep working as usual. ``beurt`` says who: the one that had it longest ago. The time for one turn is
``tijden``: with many batteries and a short period Pro looks for a moment less long and a step lasts less long, so all of them have their turn within the period; batteries that became due together begin that much
earlier. A battery that drops out in its round for ``LOS_S``, or is not steered any more, gives its turn to the next one and goes to the end of the queue.

When the round is planned: at the CHEAPEST moment of the whole plan, with the sun, from the grid or both. One rule for every contract, with and without solar panels. The
planner itself chooses (planner.py, "full once"): the purchase price per quarter, the expected sun, what the house needs itself, the feed-in price, the losses and the wear are all in it. After the
full moment the battery works as usual again. This module only says from when it is due, how long Pro may wait for a better moment and what decides between moments with the same cost:
  - a fixed contract: at night, full at 06:00 (what is missing next to the sun: while the sun shines); otherwise the earliest moment;
  - are the prices of tomorrow not known yet, Pro waits for them (unless the charge costs next to nothing), at most ``GEDULD_S`` after it became due;
  - a moment that was chosen may move to a cheaper one within those days; after that it only comes forward, never later.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any

WEEK_S = 7 * 86400
QUARTER = 900
NIGHT_START_HOUR, NIGHT_END_HOUR = 23, 6  # a fixed contract: with the same cost the charge is at night and the battery is full at 06:00
GEDULD_S = 3 * 86400  # how long Pro may look for a better moment after the charge became due
WACHT_EUR = 0.01  # while the prices of tomorrow are not known: only a charge that costs no more than this extra
WACHT_KW = 16  # quarters an empty battery waits at most for the charge (planner.RONDE_WACHT)
LEEG_DOEL_S = 12 * 3600  # (24-12-2026) when the battery may feed in, the step "empty" is planned to be ready within this time; 6 hours costs up to 6 cents more per round, 24 hours saves hardly anything (at most 1.5 cents)
LEEG_REST_PCT = 0.5  # ... and with this much left it is done: too little to ask of a battery, and while the sun covers the house nothing takes it out, so it would stand still until the sun is gone
LEEG_S = 86400  # the step "empty" lasts at most a day (a house that uses little): then the battery is filled from where it is
VOL_S = 86400  # the step "full" too: a battery that does not get to 100 % does not keep the round open
LOS_S = 3600  # not steered for this long: a running round is dropped and planned again
VOL_PCT = 99.0  # from here on a battery counts as full
LEEG_BIJ = 1.5  # % above the level where Pro stops by itself: that counts as empty
MARGE_MAX = 10.0  # % the safety margin counts for at most in that
DWING_KWARTIEREN = 96  # after the days to look: that a round does not fit can only be said with a day of prices (or a day later, when they do not come)
MORGEN_KWARTIEREN = 48  # the prices of tomorrow count as known when the plan holds at least this many quarters of it


def weeks(value: Any) -> int:
    """The setting as a number of weeks: 0 = off (anything that is not 1 to 4)."""
    try:
        w = int(str(value).strip())
    except (TypeError, ValueError):
        return 0
    return w if 1 <= w <= 4 else 0


def parse_time(text: Any) -> float | None:
    """The moment of a text such as ``2026-11-20T14:03:00+01:00`` or ``2026-11-20 14:03:00`` (a number is taken as seconds since 1970); None when it cannot be read."""
    if text is None:
        return None
    if isinstance(text, (int, float)) and not isinstance(text, bool):
        return float(text) if text > 1e9 else None
    s = str(text).strip()
    if not s or s.lower() in ("unknown", "unavailable", "none", "nan"):
        return None
    try:
        d = datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        return None
    return d.timestamp() if d.tzinfo is not None else d.astimezone().timestamp()


def last_full(own: float | None, monitor: Any = None) -> float | None:
    """When the battery was last full: the most recent of Pro's own moment and that of Battery Capacity Pro (a text; several units: pass the most recent)."""
    cands = [x for x in (own, parse_time(monitor)) if x is not None]
    return max(cands) if cands else None


def leeg_pct(laagste: float, marge_pct: float) -> float:
    """Up to this charge level a battery that got there by itself counts as empty: its own lowest level, plus the safety margin where Pro normally stops."""
    return laagste + min(max(marge_pct, 0.0), MARGE_MAX) + LEEG_BIJ


def tel(st: dict[str, Any], soc: float, leeg: float, vol: float, periode_s: float, alleen_vol: bool, now: float) -> None:
    """Note for one battery what it does by itself. ``st``: "leeg" (last seen empty), "rond" (the last round: empty and after that full, within ``periode_s``)."""
    if 0.0 < soc <= leeg:
        st["leeg"] = now
    if soc >= vol:
        t0 = st.get("leeg")
        if alleen_vol or (t0 is not None and t0 > (st.get("rond") or 0.0) and now - t0 <= periode_s):
            st["rond"] = now


def ref(st: dict[str, Any], monitor: float | None) -> float:
    """The moment a battery is counted from: its last round, else what was known when Pro began to count rounds ("sinds", or the last full charge of Battery Capacity Pro before that moment "over")."""
    if st.get("rond"):
        return float(st["rond"])
    basis = float(st.get("sinds") or 0.0)
    return max(basis, monitor) if monitor is not None and monitor <= float(st.get("over") or 0.0) else basis


def due(n_weeks: int, last_full_ts: float | None, since_ts: float | None, now: float) -> bool:
    """Is a maintenance charge due? Off = never. Without a known moment of a full battery the start of Pro's own counting (``since_ts``) is the reference: a new installation waits one period."""
    if n_weeks <= 0:
        return False
    ref = last_full_ts if last_full_ts is not None else since_ts
    return ref is not None and now - ref >= n_weeks * WEEK_S


def tijden(n_weeks: int, aantal: int) -> tuple[float, float]:
    """(how long Pro may look for a moment, how long the steps "empty" and "full" may last each), in seconds, with ``aantal`` batteries that all have to have a turn within the period."""
    deel = max(n_weeks, 1) * WEEK_S / max(aantal, 1)
    return min(GEDULD_S, deel), min(LEEG_S, deel / 2)


def beurt(n_weeks: int, rij: list[tuple[str, float, bool]], now: float) -> str | None:
    """Which battery is next: ``rij`` = (key, the moment it is counted from, did it drop out of its last round). None = nobody is due. The one that had it longest ago goes first. When more of them become due close
    after each other the first one begins as many turns earlier, so the last one is not late. A battery that dropped out waits until nobody else is due."""
    if n_weeks <= 0:
        return None
    geduld = tijden(n_weeks, len(rij))[0]
    for groep in ([x for x in rij if not x[2]], [x for x in rij if x[2]]):
        op_rij = sorted((ref_, key) for key, ref_, _mis in groep if ref_ > 0)
        if any(now >= ref_ + n_weeks * WEEK_S - i * geduld for i, (ref_, _k) in enumerate(op_rij)):
            return op_rij[0][1]
    return None


def eis(starts: list[int], zon_over: list[bool], tz: Any, fixed_contract: bool, zoekt_sinds: float, gekozen: float | None, now: float, geduld: float = GEDULD_S, stap: float = LEEG_S) -> dict[str, Any]:
    """What the planner gets for a charge that is due. ``starts``: the quarters of the plan; ``zon_over``: per quarter, is there a solar surplus; ``zoekt_sinds``: since when Pro looks for a moment; ``gekozen``: the moment (end of a quarter) the last plan
    chose. Returns ``uiterlijk`` (quarter index or None), ``hoogstens`` (EUR or None: only when it costs no more than this), ``extra`` (per quarter the hair that chooses between equal costs) and
    ``termijn`` (the last moment Pro may wait until)."""
    termijn = zoekt_sinds + geduld
    vast_moment = gekozen if gekozen is not None and gekozen > now else None
    grens = max(termijn, vast_moment) if vast_moment is not None else termijn  # after the term a chosen moment does not move to later any more
    kort = geduld < GEDULD_S  # many batteries, a short period: a turn has to be over in time
    if kort and vast_moment is None and grens <= now:
        grens = now + 2 * stap
    einden = [t + QUARTER for t in starts]
    uiterlijk = None
    if grens > now:
        binnen = [i for i, e in enumerate(einden) if e <= grens]
        uiterlijk = binnen[-1] if binnen and binnen[-1] < len(starts) - 1 else None
    vandaag = datetime.fromtimestamp(now, tz).date()
    morgen = sum(1 for t in starts if datetime.fromtimestamp(t, tz).date() > vandaag) >= MORGEN_KWARTIEREN
    wacht = not fixed_contract and not morgen and vast_moment is None and bool(einden) and termijn > einden[-1]
    dwing_na = zoekt_sinds + max(geduld - 2 * stap, 0.0) if kort else termijn  # so when no whole round fits before that it begins at once
    dwing = now >= dwing_na and (len(starts) >= DWING_KWARTIEREN or now >= dwing_na + min(86400, stap))
    return {"uiterlijk": uiterlijk, "hoogstens": WACHT_EUR if wacht else None, "extra": _haar(starts, zon_over, tz, fixed_contract), "termijn": termijn, "dwing": dwing, "hard": kort and dwing or now >= termijn + min(86400, stap)}


def eerst(n: int) -> tuple[float, ...]:
    """The hair for the earliest quarter."""
    return tuple(1e-7 * i for i in range(n))


def _haar(starts: list[int], zon_over: list[bool], tz: Any, fixed_contract: bool) -> tuple[float, ...]:
    """A hair (EUR per kWh) that never decides between different costs: a fixed contract at night and then the last quarters before 06:00, but what is missing next to the sun
    while the sun still fills (not kept waiting all evening for the night); otherwise the earliest quarter."""
    if not fixed_contract:
        return eerst(len(starts))
    nacht_van = lambda t: datetime.fromtimestamp(t - NIGHT_END_HOUR * 3600, tz).date()  # noqa: E731 - a night belongs to the day before it
    out = []
    for t, zon in zip(starts, zon_over):
        later = 3e-5 * (nacht_van(t) - nacht_van(starts[0])).days  # the first night, not the next one: otherwise the charge would move on every day
        if zon:
            out.append(later)
            continue
        d = datetime.fromtimestamp(t, tz)
        nacht = d.hour >= NIGHT_START_HOUR or d.hour < NIGHT_END_HOUR
        out.append(later + (1e-6 * (((NIGHT_END_HOUR - d.hour) % 24) * 4 - d.minute // 15) if nacht else 1e-4))
    return tuple(out)


def bron(points: list[dict[str, Any]], tot: int) -> str:
    """Where the full charge that ends at index ``tot`` comes from, counted from the lowest level before it: "zon", "net" or "beide" (less than a tenth is not named)."""
    laagst = min(range(tot + 1), key=lambda i: (points[i]["level"], -i))
    deel = points[laagst:tot + 1]
    net = sum(max(min(p["ac_in"], p["net"]), 0.0) for p in deel)
    alles = sum(p["ac_in"] for p in deel)
    if net <= 0.1 * alles:
        return "zon"
    return "net" if net >= 0.9 * alles else "beide"
