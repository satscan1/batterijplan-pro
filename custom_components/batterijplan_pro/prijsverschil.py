"""The fixed line "Prijsverschil" of the card Briefing and plan (no Home Assistant imports): the pair of a cheap quarter and a LATER dear quarter in the known price window that leaves most after the loss,
what Pro needs before it trades, and where the plan differs from Nul op de Meter. The prices are those of the plan itself, and "what Pro does" is the same comparison as "Waar Pro bijstuurt" on the
card: a quarter counts when the action differs AND the battery really moves differently, so the line always agrees with what stands next to it.

What the planner needs per delivered kWh: price later - price earlier / round trip > threshold. As a difference of the two prices: more than the threshold plus the loss
(price earlier x (1 / round trip - 1)).
"""
from __future__ import annotations

from typing import Any


VERSCHIL_KWH = 0.05  # a quarter in which the battery moves this much differently than at Nul op de Meter counts (as on the card)


def bijgestuurd(points: list[dict[str, Any]], referentie: list[dict[str, Any]], begin: float | None, delta0: float, onder: float) -> list[dict[str, Any]]:
    """The one rule for "a quarter in which Pro steers differently": the chart colours these quarters, the shared plan marks them and the line "Prijsverschil" counts them. The action
    differs AND the battery really moves differently. ``begin``: the usable kWh now (above the lowest level), None = not known (then the first quarter cannot be told); ``delta0``: what Pro holds more than
    the imaginary battery of Nul op de Meter now; ``onder``: the kWh below the lowest level."""
    ref = {p["t"]: p for p in referentie}
    prev_p = None if begin is None else float(begin)
    prev_r = None if prev_p is None else prev_p - float(delta0)
    uit: list[dict[str, Any]] = []
    for q in points:
        r = ref.get(q["t"])
        lp = max(float(q.get("level") or 0.0) - onder, 0.0)
        lr = lp if r is None else max(float(r.get("level") or 0.0) - onder, 0.0)
        if r is not None and prev_p is not None and prev_r is not None and r.get("action") != q.get("action") and abs((lp - prev_p) - (lr - prev_r)) >= VERSCHIL_KWH:
            uit.append(q)
        prev_p, prev_r = lp, lr
    return uit


def afwijkend(points: list[dict[str, Any]], referentie: list[dict[str, Any]], level0: float, delta0: float, onder: float) -> list[dict[str, Any]]:
    """``bijgestuurd`` with ``level0``: the stored kWh now."""
    return bijgestuurd(points, referentie, max(float(level0) - onder, 0.0), delta0, onder)


def bereken(points: list[dict[str, Any]], round_trip: float, threshold_eur: float, anders: list[dict[str, Any]] | None = None, terugleveren: bool = False) -> dict[str, Any] | None:
    """``points``: the quarters of the plan (``t``, ``buy`` EUR/kWh, ``action``, ``ac_out``), in time order. ``anders``: the quarters in which Pro really differs from Nul op de Meter (``afwijkend``;
    [] = Pro does what Nul op de Meter does). None when there are fewer than two quarters."""
    pts = [p for p in points if p.get("buy") is not None]
    if len(pts) < 2:
        return None
    rt = min(max(float(round_trip), 0.05), 1.0)
    def levert_op(p: dict[str, Any]) -> float:  # what a delivered kWh is worth in that quarter: the purchase it saves, or the feed-in price when that is higher and feeding in is allowed
        v = float(p["buy"])
        return max(v, float(p["sell"])) if terugleveren and p.get("sell") is not None else v
    laag = pts[0]
    best: tuple[float, dict[str, Any], dict[str, Any]] | None = None
    for p in pts[1:]:
        rest = levert_op(p) - float(laag["buy"]) / rt  # what is left of this pair after the loss, per delivered kWh: the same sum as the planner makes
        if best is None or rest > best[0]:
            best = (rest, laag, p)
        if float(p["buy"]) < float(laag["buy"]):
            laag = p
    assert best is not None
    rest, a, b = best
    verschil = levert_op(b) - float(a["buy"])
    verlies = max(float(a["buy"]), 0.0) * (1.0 / rt - 1.0)
    nodig = float(threshold_eur) + verlies
    anders = list(anders or [])
    eerste = lambda actie: next((p for p in anders if p.get("action") == actie), None)  # noqa: E731
    laden, vast, terug = eerste("L"), eerste("H"), eerste("V")

    def levering(vanaf: Any) -> Any:
        uit = [p for p in pts if p["t"] > vanaf and float(p.get("ac_out") or 0.0) > 0.001]
        return max(uit, key=lambda p: float(p["buy"]))["t"] if uit else None
    levert = None
    if not anders:
        soort = "te_klein" if rest <= float(threshold_eur) + 1e-12 else "wint_niets"
    elif laden is not None:
        soort, levert = "laadt", levering(laden["t"])
    elif terug is not None:
        soort, levert = "terug", max((p for p in anders if p.get("action") == "V"), key=lambda p: float(p.get("buy") or 0.0))["t"]
    elif vast is not None:
        soort, levert = "houdt", levering(vast["t"])
    else:
        soort, levert = "anders", anders[0]["t"]
    ct = lambda v: round(float(v) * 100, 1)  # noqa: E731
    return {"laag": {"t": a["t"], "ct": ct(a["buy"])}, "hoog": {"t": b["t"], "ct": ct(levert_op(b))}, "verschil_ct": ct(verschil), "verlies_ct": ct(verlies), "drempel_ct": ct(threshold_eur),
            "nodig_ct": ct(nodig), "rendement_pct": round(rt * 100, 1), "genoeg": rest > float(threshold_eur) + 1e-12, "soort": soort, "laadt": laden["t"] if soort == "laadt" else None, "levert": levert, "tot": pts[-1]["t"]}
