"""Forced charging and discharging of a PowerOcean (no Home Assistant imports).

Of the local integration of EcoFlow are written: the command word (``reg_0215``, write only) and the set point (``reg_023a``, plus = charging). The status (``reg_0211``) tells what the battery does.
The integration itself keeps the heartbeat going, so a command stays until Pro takes it back: 0 in the command word hands the battery back. When Home Assistant goes away the battery returns by itself within a minute.

Holding still is a set point of 1 W. The backup reserve (``reg_0217``) is only read, as the level the battery never goes below: written, it would stay when Home Assistant is gone, and too high a value
makes the battery charge from the grid. Every change goes the same way, one step per control round, each checked against what the battery reports: 0, the set point, then 48.
"""
from __future__ import annotations

from typing import Any, Callable

PROFIEL = "ecoflow_powerocean"
PLATFORM = "ha_ecoflow_official"
SCHRIJFWIJZE = "ocean"
EIGEN, BATTERIJ = 0, 48  # the only two values Pro ever writes to the command word (bits 4-7: 0 = own mode, 3 = battery control)
VAST_W = 1  # holding still: battery control with a set point of 1 W of charging. 0 is never written
MIN_W = 50  # the smallest power asked otherwise
HOUD_NA_S, HOUD_S, HOUD_BAND_W = 15.0, 15.0, 150.0  # while holding: from HOUD_NA_S on, the measured power averaged over HOUD_S stays within this band
MAX_W = 5000.0  # the most Pro ever asks, whatever the battery and the user allow
# An Ocean 2 cannot be told apart by what the integration says about its model, and the way it takes a write has not been measured. So only the serial numbers of which the
# model is known are steered; every other PowerOcean is only read.
SERIE_BEKEND = ("HJ31",)
STAP_S = 30.0  # the battery has this long to show that a step arrived
ANDERS_NA_S = 60.0  # a running power is changed at most this often (every change hands the battery back for a moment)
WISSEL_NA_S = 15.0  # between holding, charging and discharging it is changed sooner
ANDERS_W, ANDERS_DEEL = 100.0, 0.10  # and only when the wish differs by more than this
VERMOGEN_NA_S = 45.0  # from then on the measured power has to match what was asked
ROLLEN = ("soc", "power", "ctl_setpoint_w", "ctl_opdracht", "status", "total", "max_in", "max_uit")  # without one of these the battery is only read


def serie_bekend(serie: Any) -> bool:
    return str(serie or "").strip().upper().startswith(SERIE_BEKEND)


def _getal(v: Any) -> float | None:
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    return x if x == x and abs(x) != float("inf") else None


def _heel(v: Any) -> int | None:
    x = _getal(v)
    return None if x is None or x != int(x) else int(x)


def _in(x: float | None, lo: float, hi: float) -> bool:
    return x is not None and lo <= x <= hi


def gewone_volgorde(capaciteit: Any) -> bool:
    """Do the 32 bit numbers arrive the right way round? The capacity tells: a battery of some kWh, not that number times 65536."""
    return _in(_getal(capaciteit), 1000.0, 200000.0)


def lees(ext: Any, state: Callable[[str], Any]) -> dict[str, Any]:
    """What the battery says. ``fout``: why nothing may be asked of it now ("" = fine)."""
    c, x = ext.ctl, ext.extra
    st = _heel(state(x.get("status", "")))
    sp = _heel(state(c.get("ctl_setpoint_w", "")))
    max_in, max_uit = _getal(state(x.get("max_in", ""))), _getal(state(x.get("max_uit", "")))
    out: dict[str, Any] = {"fout": "", "sp": sp, "max_in": max_in, "max_uit": max_uit, "modus": 0, "hand": False, "w": _getal(state(x.get("vermogen", "")))}
    if not gewone_volgorde(state(x.get("capaciteit", ""))):
        out["fout"] = "volgorde"
    elif st is None or not 0 <= st <= 0xFFFF:
        out["fout"] = "status"
    else:
        out["modus"], out["hand"] = (st >> 7) & 0xF, bool(st & 0x800)
        if st & 0x2:
            out["fout"] = "storing"
        elif st & 0x1:
            out["fout"] = "van_het_net"
        elif not _in(max_in, 1.0, 100000.0) or not _in(max_uit, 1.0, 100000.0):
            out["fout"] = "grens"
        elif out["w"] is None or abs(out["w"]) > 50000.0:
            out["fout"] = "vermogen"
    return out


def grens(ext: Any, state: Callable[[str], Any], laden: bool, eigen_w: float | None) -> float:
    """The most that may be asked now: the lowest of the user's limit, what the battery reports and what Pro allows. Unknown = 0 = nothing."""
    gemeld = lees(ext, state)["max_in" if laden else "max_uit"]
    if eigen_w is None or gemeld is None or eigen_w <= 0 or gemeld <= 0:
        return 0.0
    return min(float(eigen_w), gemeld, MAX_W)


def toegestaan(sleutel: str, value: Any, max_w: float | None) -> bool:
    """The last check before a write leaves Pro. ``sleutel``: the register of the entity."""
    if sleutel == "reg_0215":
        return type(value) is int and value in (EIGEN, BATTERIJ)
    if sleutel == "reg_023a":
        return type(value) is int and (value == VAST_W or abs(value) >= MIN_W) and max_w is not None and abs(value) <= min(max_w, MAX_W)
    return False  # every other register of this battery is never written


def omgedraaid(w: int) -> int:
    """The same 32 bit number with its two words the other way round (1 reads as 65536)."""
    u = w & 0xFFFFFFFF
    u = ((u << 16) | (u >> 16)) & 0xFFFFFFFF
    return u - 0x100000000 if u >= 0x80000000 else u


def gelijk(gelezen: int | None, doel: int) -> bool:
    """Did the set point arrive? The read back value may have its words the other way round; it is only compared, never used as a power."""
    return gelezen is not None and gelezen in (doel, omgedraaid(doel))


def _anders(oud: int, nieuw: int) -> float | None:
    """After how many seconds a running command may be changed to this one; None = it stays."""
    if (oud == VAST_W) != (nieuw == VAST_W) or (oud > 0) != (nieuw > 0):
        return WISSEL_NA_S
    return ANDERS_NA_S if abs(nieuw - oud) > max(ANDERS_W, ANDERS_DEEL * abs(oud)) else None


def stap(po: dict[str, Any], ext: Any, wil_w: float | None, state: Callable[[str], Any], now: float, soc: float | None = None) -> list[tuple[str, int]]:
    """One control step. ``wil_w``: what Pro wants (+ = charging, 0 = hold still, None = its own mode). ``po``: where the sequence stands (kept by the caller, {} = nothing running).
    Returns the writes as (role, value). ``po["fout"]`` is set when a step failed or the battery did something else: the caller stops steering it."""
    m = lees(ext, state)
    fase, doel = po.get("fase", ""), po.get("doel", 0)
    los = not m["hand"] or m["modus"] == 0
    aan = m["hand"] and m["modus"] == 3
    terug = [("ctl_opdracht", EIGEN)]

    def zet(f: str, **k: Any) -> None:
        po.update(fase=f, sinds=now, **k)

    def mislukt(code: str) -> list[tuple[str, int]]:
        po.clear()
        po["fout"] = code
        return terug

    if po.get("fout"):
        return []
    w = wil_w or 0.0
    grens_w = min(MAX_W, (m["max_in"] if w >= 0 else m["max_uit"]) or 0.0)
    wil = int(min(abs(w), grens_w)) * (1 if w > 0 else -1)
    if abs(wil) < MIN_W:
        wil = VAST_W
    if wil_w is None or m["fout"]:  # its own mode; also when it may not be steered now
        if fase == "" and (los or m["fout"] == "status"):
            return []
        if fase == "terug":
            if los and not m["fout"]:
                po.clear()
            elif now - po["sinds"] >= STAP_S:
                zet("terug")
                return terug
            return []
        zet("terug", doel=0)
        return terug

    if fase == "loopt":
        if not aan:
            return mislukt("overgenomen")  # the heartbeat stopped, or somebody else took over
        if not gelijk(m["sp"], doel):
            return mislukt("instelpunt")
        if doel == VAST_W:
            if not _blijft_stil(po, m["w"], now):
                return mislukt("stopt_niet")
        elif now - po["sinds"] >= VERMOGEN_NA_S:
            code = _vermogen_klopt(doel, m["w"], soc)
            if code:
                return mislukt(code)
        na = _anders(doel, wil)
        if abs(doel) > grens_w and doel != VAST_W:
            na = 0.0  # above what is allowed now: at once
        if na is None or now - po["gezet"] < na:
            return []
        fase = ""
    if fase in ("", "terug"):
        zet("nul", doel=wil, gezet=now)
        return terug
    te_laat = now - po["sinds"] >= STAP_S
    if fase == "nul":
        if los:
            if gelijk(m["sp"], doel):
                zet("aan")
                return [("ctl_opdracht", BATTERIJ)]
            zet("punt")
            return [("ctl_setpoint_w", doel)]
        return mislukt("niet_los") if te_laat else []
    if fase == "punt":
        if gelijk(m["sp"], doel):
            zet("aan")
            return [("ctl_opdracht", BATTERIJ)]
        return mislukt("instelpunt") if te_laat else []
    if aan and gelijk(m["sp"], doel):
        zet("loopt", houd=[])
        return []
    if te_laat:  # "hartslag": the mode is there but manual control is not active
        return mislukt("hartslag" if m["modus"] == 3 and not m["hand"] else "niet_aan")
    return []


def _blijft_stil(po: dict[str, Any], w: float | None, now: float) -> bool:
    """While holding: the measured power, averaged over the last HOUD_S, stays within the band."""
    if w is None or now - po["sinds"] < HOUD_NA_S:
        return True
    rij = po.setdefault("houd", [])
    rij.append((now, w))
    while rij and now - rij[0][0] > HOUD_S:
        rij.pop(0)
    return now - po["sinds"] < HOUD_NA_S + HOUD_S or abs(sum(x for _t, x in rij) / len(rij)) <= HOUD_BAND_W


def _vermogen_klopt(doel: int, w: float | None, soc: float | None) -> str:
    """The measured battery power against what was asked: the direction and the size. "" = fine."""
    if w is None:
        return "vermogen"
    gedaan = w * (1 if doel > 0 else -1)
    naam = "laden" if doel > 0 else "ontladen"
    if gedaan < -100.0:
        return f"{naam}_verkeerd"
    if gedaan > 1.25 * abs(doel) + 150.0:
        return f"{naam}_te_veel"
    rand = soc is not None and (soc >= 95.0 if doel > 0 else soc <= 10.0)  # nearly full or empty: less is normal
    return "" if rand or gedaan >= 0.7 * abs(doel) - 150.0 else f"{naam}_niets"


def meldcode(code: str) -> str:
    """The failure in the words of the check of a new battery (``zelfcontrole.CODES``), which the screens know."""
    if code.startswith(("laden_", "ontladen_")):
        return code.replace("_te_veel", "_verkeerd")
    return "stopt_niet" if code in ("niet_los", "stopt_niet") else "geweigerd"
