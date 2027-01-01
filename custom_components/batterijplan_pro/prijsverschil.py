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


def _paar(pts: list[dict[str, Any]], rt: float, veld: str) -> tuple[float, dict[str, Any], dict[str, Any]]:
    """The cheap quarter and the later quarter that together leave most after the loss, with the later one valued at ``veld`` (``buy`` or ``sell``)."""
    laag = pts[0]
    best: tuple[float, dict[str, Any], dict[str, Any]] | None = None
    for p in pts[1:]:
        rest = float(p[veld]) - float(laag["buy"]) / rt  # what is left of this pair after the loss, per delivered kWh: the same sum as the planner makes
        if best is None or rest > best[0]:
            best = (rest, laag, p)
        if float(p["buy"]) < float(laag["buy"]):
            laag = p
    assert best is not None
    return best


def bereken(points: list[dict[str, Any]], round_trip: float, threshold_eur: float, anders: list[dict[str, Any]] | None = None, terugleveren: bool = False,
            slijtage_eur: float = 0.0) -> dict[str, Any] | None:
    """``points``: the quarters of the plan (``t``, ``buy`` and ``sell`` EUR/kWh, ``action``, ``ac_out``), in time order. ``anders``: the quarters in which Pro really differs from Nul op de Meter
    (``afwijkend``; [] = Pro does what Nul op de Meter does). ``threshold_eur``: what has to be left per kWh, of which ``slijtage_eur`` is wear. None when there are fewer than two quarters.

    Two separate sums, because without netting the purchase price is nearly always the higher one and one sum would never show feeding in: the top-level figures are for own use and count only the
    purchase price; ``terug`` counts only the feed-in price and is there only when the plan really feeds in and that pays."""
    pts = [p for p in points if p.get("buy") is not None]
    if len(pts) < 2:
        return None
    rt = min(max(float(round_trip), 0.05), 1.0)
    thr = float(threshold_eur)
    ct = lambda v: round(float(v) * 100, 1)  # noqa: E731

    def som(paar: tuple[float, dict[str, Any], dict[str, Any]], veld: str) -> dict[str, Any]:
        _, a, b = paar
        verlies = max(float(a["buy"]), 0.0) * (1.0 / rt - 1.0)
        # the difference and the sum are worked out from the figures as they are shown, so the reader gets the same result; whether it pays is decided with the exact ones (``genoeg``)
        laag, hoog = ct(a["buy"]), ct(b[veld])
        return {"laag": {"t": a["t"], "ct": laag}, "hoog": {"t": b["t"], "ct": hoog}, "verschil_ct": round(hoog - laag, 1), "verlies_ct": ct(verlies), "nodig_ct": round(ct(verlies) + ct(thr), 1)}

    eigen = _paar(pts, rt, "buy")
    rest = eigen[0]
    terugregel = None
    verkoop = [p for p in pts if p.get("sell") is not None]
    if terugleveren and len(verkoop) > 1 and any(p.get("action") == "V" for p in verkoop):
        paar = _paar(verkoop, rt, "sell")
        if paar[0] > thr + 1e-12:
            terugregel = som(paar, "sell")
    anders = list(anders or [])
    eerste = lambda actie: next((p for p in anders if p.get("action") == actie), None)  # noqa: E731
    laden, vast, terug = eerste("L"), eerste("H"), eerste("V")

    def levering(vanaf: Any) -> Any:
        uit = [p for p in pts if p["t"] > vanaf and float(p.get("ac_out") or 0.0) > 0.001]
        return max(uit, key=lambda p: float(p["buy"]))["t"] if uit else None
    levert = None
    if not anders:
        soort = "te_klein" if rest <= thr + 1e-12 else "wint_niets"
    elif laden is not None:
        soort, levert = "laadt", levering(laden["t"])
    elif terug is not None:
        opbrengst = lambda p: float(p.get("sell") or p.get("buy") or 0.0)  # noqa: E731
        soort, levert = "terug", max((p for p in anders if p.get("action") == "V"), key=opbrengst)["t"]
    elif vast is not None:
        soort, levert = "houdt", levering(vast["t"])
    else:
        soort, levert = "anders", anders[0]["t"]
    return {**som(eigen, "buy"), "drempel_ct": ct(thr), "minimaal_ct": round(ct(thr) - ct(slijtage_eur), 1), "slijtage_ct": ct(slijtage_eur), "rendement_pct": round(rt * 100, 1),
            "genoeg": rest > thr + 1e-12, "soort": soort, "laadt": laden["t"] if soort == "laadt" else None, "levert": levert, "terug": terugregel, "tot": pts[-1]["t"]}
