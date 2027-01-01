"""The executor of Batterijplan Pro (no Home Assistant imports): from the plan, the NOM regulator and the rules to what the
batteries should do now, and the exact writes that would take them there.

It only COMPUTES. ``decide`` returns an Intent (mode, set-point, per unit action and power, the reasons) and ``commands`` the list of writes
(entity, service, value) that would be needed. In shadow mode that list is shown ("Pro would now ...") and nothing else happens; in steer mode
``actuator.py`` (the only place that may write) sends it, after its own checks.

Order of decisions: 1. the plan's action for this quarter; 2. the mode gives a set-point (NOM regulator for self-consumption and solar charging); 3. rules, state-of-charge limits, export
limit and import limit (peak shaving on the quarter average) bend it; 4. the total is spread over the units.
Set-points: positive = charge, negative = discharge (watt, total of all units).
"""
from __future__ import annotations

import dataclasses
import math
from dataclasses import dataclass, field
from typing import Any

try:  # package import (Home Assistant) or flat import (offline tests)
    from . import aansturing, nom, powerocean
except ImportError:  # pragma: no cover
    import powerocean  # type: ignore[no-redef]
    import aansturing  # type: ignore[no-redef]
    import nom  # type: ignore[no-redef]

PLAN_MODE = {"L": "laden_net", "Z": "laden_zon", "O": "zelfverbruik", "V": "verkopen", "H": "stand_by"}
N_INFLATE = nom.ETA_MAX_INFLATE  # the most that is asked over the real power (15 %)
NOM_MARGE_W = 10.0  # the INTERNAL margin of Nul op de Meter: Pro steers to -10 W (a little feed-in) instead of 0 W; the setting and the screen keep saying 0 W (``nom_doel_w``)
MIN_W = 50.0  # below this a unit rests (no flapping on a few watts)
STOP_W = 15.0  # a unit that already works only rests below this (22-11-2026): start at 50 W, stop at 15 W, so a surplus that swings around 50 W does not switch the battery on and off
IDLE_RELAIS_S = 300.0  # (was MIN_RUN_S = 12 s) a unit that has nothing to do keeps its relay on (asked 1 W) this long before it is switched off: no clicking around 0 W, no restart delay when the work comes back
IDLE_W = 1  # the power a unit is asked while it waits (the relay stays on)
WRITE_DIFF_W = 20.0  # a power number is only rewritten when it differs by more than this (was 25; the regulation sends from 20 W, a smaller per-unit limit would swallow it)
REGELAAR_METER, REGELAAR_SPRONG = "meter", "sprong"  # ``nom_regelaar``: "meter" = the regulation on the meter only (standard); "sprong" = the regulation of 22/23-11 with the jump on the battery power (stilgezet, still in the code)


@dataclass
class UnitState:
    key: str
    soc: float | None
    cutoff: float  # %
    max_charge_w: float
    max_discharge_w: float
    power_w: float | None = None  # + charging
    steer: bool = True  # Pro may steer this unit (setting); a unit that is not steered is never written to
    soc_max: float | None = None  # % highest level of this unit (None = the total's highest level)
    capacity_kwh: float = 5.12  # capacity of this unit (the charge spread goes by the room each unit has left)
    wear_w: float = 1.0  # share weight when discharging with units of equal power (wear balance, see wear.py); 1.0 = equal
    hold_pct: float | None = None  # charge level at which this unit stops charging because it was full for long (wear balance); None = no hold
    sell_floor: float | None = None  # % down to which THIS unit may feed in; None = the lowest level of the unit itself (``cutoff``)
    lead: bool = False  # this unit leads now (wear balance, per day or week): at low demand it works alone, see wear.Stager
    near_full: bool = False  # (23-11-2026) within a few % of its highest level (wear.Edges): it does not lead when charging, the day rotation stays as it is
    near_empty: bool = False  # within a few % of its lowest level: it does not lead when discharging
    can_charge_w: float | None = None  # what it takes now when charging (asked W; wear.Edges: measured below what was asked); None = its rated power
    can_discharge_w: float | None = None  # the same for discharging
    ongeldig: bool = False  # (29-11-2026) a value of this unit cannot be used for longer than engine.ONGELDIG_NA_S: it counts as 0 W, is asked to stop and is left out of every limit and total
    warm: bool = False  # (19-12-2026, koppeling v1.2 section 4) relieved because of its temperature (``warmte.Warmte``): it counts as "at its edge" in both directions: it works last, only when the others cannot give the demand
    warm_rang: float = 0.0  # the order among relieved units: the coolest first (the temperature when the relief started)
    warm_mag_niet: bool = False  # a unit with a sensor that is not below the return limit: it may not take over from a relieved unit (it is asked after the units that may)
    cutoff_piek: float | None = None  # % the lowest level WITHOUT the reserve: only peak shaving (Flanders, rule on) may discharge down to it; None = no reserve or no peak rule
    lead_discharge: bool | None = None  # this unit leads its power group when discharging; None = the same as ``lead`` (all units of equal power)
    was_charge_w: float | None = None  # its last measured limit when charging, lapsed but not proven gone (``wear.Edges.was``); None = nothing in doubt
    was_discharge_w: float | None = None  # the same for discharging
    beurt: tuple[int, int] | None = None  # (25-12-2026) its place by charge level this half hour (charging, discharging; 0 = first), with the choice "per half hour" (``wear.soc_order``); None = the leader of the day or week
    ocean: bool = False  # a PowerOcean: it takes a new power slowly and has its own Nul op de Meter (``eigen_of_vast``)
    kracht_w: float | None = None  # its set discharge power, before a limit of the moment (the phase guard) lowers ``max_discharge_w``: the order of discharging goes by this; None = ``max_discharge_w``


@dataclass
class Ronde:
    """Two or more batteries: the one that does the maintenance round now. It is steered as a battery of its own, the others go on as usual (``_decide_ronde``)."""

    key: str
    fase: str  # leeg | vol
    s: dict[str, Any]  # the settings that hold for it
    point: dict[str, Any] | None  # its own plan point for this quarter
    nom_vast: bool
    soc_min: float
    soc_max: float
    reg: Any  # its own regulator (nom.NomRegulator)


@dataclass
class Overname:
    """The plan let the batteries sell or charge from the grid, and now the regulator takes over. A battery needs a few seconds to follow: until then what it still does stands in
    the grid measurement, and that is no surplus (or shortage) for another battery.
    * the first step does not answer the grid but starts from what the house needs without the batteries: the grid less what they did on the order of the plan. A real surplus is charged at once;
    * after that the part of the error that the batteries on their way explain does not count, until they are there and the meter has seen it (``meter_s``), at most until ``tot``: a battery that does not
      stop is not waited for any longer. An error the other way always counts."""

    bat_w: float  # what the steered batteries did on the order of the plan (W, + charge)
    tot: float  # the latest moment the wait ends
    meter_s: float  # how long the meter may be behind
    begonnen: bool = False
    klaar: float | None = None  # since when the batteries do what is asked

    def fout(self, now: float, fout_w: float, asked_w: float, bat_w: float | None) -> float:
        """The part of the error (target - grid) that counts now. ``asked_w``: what is asked of the batteries, ``bat_w``: what they do (None = not known)."""
        if self.klaar is None and bat_w is not None and abs(bat_w - asked_w) <= max(KLAAR_W, KLAAR_DEEL * abs(asked_w)):
            self.klaar = now
        if now >= self.tot or (self.klaar is not None and now - self.klaar >= self.meter_s):
            return fout_w
        onderweg = asked_w - self.bat_w  # they still have to go this way: until then the grid shows an error of the same sign
        if onderweg * fout_w <= 0:
            return fout_w
        return math.copysign(max(abs(fout_w) - abs(onderweg), 0.0), fout_w)


KLAAR_W, KLAAR_DEEL = 100.0, 0.25  # a battery that is this close to what is asked is there (its own measurement can differ by its losses)


@dataclass
class ExecInput:
    now_ts: float
    s: dict[str, Any]  # all Pro settings
    units: list[UnitState]
    soc_total: float | None  # % of the whole battery
    soc_min: float  # % (planner floor incl. margin)
    soc_max: float
    grid_w: float | None  # + import
    battery_w: float | None  # + charging, all units
    point: dict[str, Any] | None  # the plan's point for this quarter
    allowed_import_w: float | None = None  # Flanders: import still allowed this quarter (peak shaving), else None
    ev_charging: bool = False  # the car charges (charger sensor above its limit long enough, rule switched on): the battery does not discharge
    ev_unknown: bool = False  # a charger sensor is chosen but gives no value and the car was not charging: the rule does nothing
    stage: Any = None  # wear.Stager: which units work (one at low demand, the second above a limit); None = all units that can, share together
    nom_vast: bool = False  # fixed contract without peak shaving: there is no plan to follow, the batteries do exactly what Nul op de Meter does (the car rule still applies)
    geen_net: bool = False  # the coordination says nobody has priority: the plan is followed but nothing is charged from the grid
    volg: tuple[float | None, float | None] = (None, None)  # (charge, discharge) what the batteries really give of what is asked (powerlearn.ratio, averaged over the units); the regulator starts from it
    unit_since: dict[str, tuple[str, float]] | None = None  # per unit that works now: (charge | discharge, since when); the start and stop limits of ``spread`` go by it
    unit_idle: dict[str, float] | None = None  # per unit that waits with its relay on (asked IDLE_W): since when; after IDLE_RELAIS_S ``spread`` switches it off
    proef: tuple[str, float] | None = None  # (25-11-2026) the test step for the reaction time (reactietijd.py): (unit, W more charge); only while Pro steers
    nom_stil: bool = False  # (25-11-2026) the regulator waits (during a test step and just after it): the set-point stays
    ev_huis_w: float | None = None  # the car charges and the user chose "house from the battery": the most that may be discharged (house without the car, less a margin); None = nothing
    ev_bat_w: float | None = None  # the car takes part of its energy from the home battery now (experiment on, Pro steers, quarter released): the most that may be discharged (house use now + the released power); None = the rule as before
    ronde: Ronde | None = None  # the battery that does the maintenance round while there are others; ``point`` and the levels are then those of the others, ``battery_w`` and ``grid_w`` still count all
    ontlast: dict[str, float] | None = None  # units that relieve their phase now (fasegrens.py): W asked (+ charge, - discharge, 0 stop); it goes before the plan and every rule
    zelf: dict[str, float] | None = None  # units that are checked before Pro steers them (zelfcontrole.py): W asked (+ charge, - discharge, 0 stop); the others work without them
    overname: Overname | None = None  # the regulator just took over from an order of the plan
    buiten_w: float = 0.0  # W (+ charging) of batteries another party steers now: not part of the grid Pro regulates on


@dataclass
class UnitCmd:
    key: str
    action: str  # stop | charge | discharge
    power_w: int
    controlled: bool = True
    why: str = ""  # niet_gestuurd | offline | leeg | vol | rust | eerst_leeg | ruimte | doorgeschoven (a unit that takes over)
    idle: bool = False  # the unit has nothing to do and waits with its relay on (IDLE_W); it is switched off after IDLE_RELAIS_S
    eigen: bool = False  # a PowerOcean left in (or handed back to) its own mode; ``action`` and ``power_w`` are then what it does


@dataclass
class Intent:
    mode: str
    source: str  # plan | geen_plan
    setpoint_w: float = 0.0
    reasons: list[str] = field(default_factory=list)
    units: list[UnitCmd] = field(default_factory=list)
    nom: dict[str, Any] | None = None


@dataclass
class Command:
    entity_id: str
    domain: str  # number | select
    service: str  # set_value | select_option
    data: dict[str, Any]
    why: str = ""
    unit: str = ""


def _soc_flags(u: UnitState, soc_max: float) -> tuple[bool, bool]:
    """(can discharge, can charge) for one unit by its own state of charge and its own lowest / highest level; unknown = no (never act blind)."""
    if u.soc is None:
        return False, False
    return u.soc > u.cutoff + STOP_PCT, u.soc < _hi(u, soc_max) - STOP_PCT


def sell_floor(u: UnitState, s: dict[str, Any]) -> float:
    """The level (%) down to which this unit may feed in: the lowest level of the unit itself."""
    return float(u.sell_floor) if u.sell_floor is not None else float(u.cutoff)  # (21-11-2026) feeding in goes down to the lowest level of the battery itself: how far it pays is for the plan to decide


def _hi(u: UnitState, soc_max: float) -> float:
    """Highest level for CHARGING this unit now: its own highest level, or the hold level when that is lower."""
    hi = soc_max if u.soc_max is None else u.soc_max
    return min(hi, u.hold_pct) if u.hold_pct is not None else hi


STOP_PCT = 0.5  # (%) a battery is no longer asked to discharge this close above its lowest level (nor to charge this close under its highest); the maintenance round and the plan count it as empty there


def batteries_full(inp: ExecInput) -> bool:
    """Is there nothing left to charge: no battery Pro steers (and knows the level of) can still take charge by its OWN highest level (``_hi``, so also the hold level). The level of all
    together says nothing about that: with one at 99 % and one at 100 % the first still charges. Without such a battery: the level of all together, as before."""
    mine = [u for u in inp.units if u.steer and not u.ongeldig and u.soc is not None]
    if mine:
        return not any(_soc_flags(u, inp.soc_max)[1] for u in mine)
    return inp.soc_total is not None and inp.soc_total >= inp.soc_max - 0.5


def batteries_empty(inp: ExecInput) -> bool:
    """Are the batteries empty: all together at Pro's lowest level (the lowest level plus the safety margin; no extra room), or no steered unit above its own lowest level. Unknown charge levels are not "empty" (that is ``soc_onbekend``)."""
    soc = inp.soc_total
    if soc is None:
        return False
    if soc <= inp.soc_min + 1e-6:  # (the last bit: a level weighed over several batteries)
        return True
    mine = [u for u in inp.units if u.steer and not u.ongeldig]
    return bool(mine) and all(u.soc is not None and not _soc_flags(u, inp.soc_max)[0] for u in mine)


def decide(inp: ExecInput, reg: nom.NomRegulator, steering: bool) -> Intent:
    """What the batteries should do now; units that relieve a phase that threatens to overload stand outside the plan and the regulation as long as it lasts."""
    if inp.buiten_w:
        inp = _zonder_buiten(inp)
    if inp.zelf:
        return _decide_zelf(inp, reg, steering)
    if inp.ronde is not None:
        return _decide_ronde(inp, reg, steering)
    if not inp.ontlast:
        return _decide(inp, reg, steering)
    mee = {u.key: w for u in inp.units for k, w in inp.ontlast.items() if u.key == k and u.steer and not u.ongeldig}
    eigen = sum(float(u.power_w or 0.0) for u in inp.units if u.key in mee)
    rest = [dataclasses.replace(u, steer=False) if u.key in mee else u for u in inp.units]
    intent = _decide(dataclasses.replace(inp, units=rest, ontlast=None, battery_w=None if inp.battery_w is None else inp.battery_w - eigen), reg, steering)
    afname = any(w < 0 for w in mee.values())
    teruglevering = any(w > 0 for w in mee.values())
    out = []
    for uc in intent.units:
        if uc.key in mee:
            w = mee[uc.key]
            act = "charge" if w >= 1 else "discharge" if w <= -1 else "stop"
            out.append(UnitCmd(uc.key, act, int(round(abs(w))), True, "fase_ontlasten"))
        elif inp.point is not None and inp.point.get("action") == "L":
            out.append(uc)  # charging by plan goes on (the guard of its own phase limits it)
        elif (afname and uc.action == "charge") or (teruglevering and uc.action == "discharge"):
            out.append(UnitCmd(uc.key, "stop", 0, uc.controlled, "fase_ontlasten"))  # the batteries of other phases do not take up what the relief gives
        else:
            out.append(uc)
    intent.units = out
    intent.reasons = [*intent.reasons, "fase_ontlasten"]
    return intent


def _zonder_buiten(inp: ExecInput) -> ExecInput:
    """A battery another party steers now is left out: Pro's batteries do not take up what it does (else the energy goes round from one battery to another). The grid is seen without
    its power; the limits of the grid stay those of the real grid, so what it uses of them is taken off."""
    w = inp.buiten_w
    s = inp.s
    if s.get("exportgrens_aan"):
        s = {**s, "exportgrens_w": max(float(s.get("exportgrens_w", 500)) + w, 0.0)}
    return dataclasses.replace(inp, buiten_w=0.0, s=s, grid_w=None if inp.grid_w is None else inp.grid_w - w,
                               allowed_import_w=None if inp.allowed_import_w is None else inp.allowed_import_w - w)


def _decide_zelf(inp: ExecInput, reg: nom.NomRegulator, steering: bool) -> Intent:
    """A battery that is checked gets the step of the check and nothing of the plan; the others are regulated as if it were a load or a source in the house."""
    mee = {u.key: float(inp.zelf[u.key]) for u in inp.units if u.key in inp.zelf}
    eigen = sum(float(u.power_w or 0.0) for u in inp.units if u.key in mee)
    rest = [dataclasses.replace(u, steer=False) if u.key in mee else u for u in inp.units]
    intent = decide(dataclasses.replace(inp, units=rest, zelf=None, battery_w=None if inp.battery_w is None else inp.battery_w - eigen), reg, steering)
    intent.units = [UnitCmd(uc.key, "charge" if (w := mee[uc.key]) >= 1 else "discharge" if w <= -1 else "stop", int(round(abs(w))), True, "zelfcontrole") if uc.key in mee else uc for uc in intent.units]
    return intent


def _watt(uc: UnitCmd) -> float:
    return float(uc.power_w) if uc.action == "charge" else -float(uc.power_w) if uc.action == "discharge" else 0.0


def _decide_ronde(inp: ExecInput, reg: nom.NomRegulator, steering: bool) -> Intent:
    """One battery does the maintenance round, the others keep working. Two decisions, each with its own regulator and its own view of the grid:
    * the battery of the round sees the house and the sun as if it were alone (the grid less what the others do), so it serves the house first and takes the sun first;
    * the others see what that leaves of the house and of the sun. What the round sells is not in it, so they do not store it; what it takes from the grid is not in it either, so they do not fill it.
    The limits of the grid (peak shaving, feed-in) hold for all together: what the round uses of them is taken off for the others."""
    rd = inp.ronde
    x = next((u for u in inp.units if u.key == rd.key), None)
    los = lambda alle, mijn: {k: v for k, v in (alle or {}).items() if (k == rd.key) == mijn} or None  # noqa: E731
    if x is None or not x.steer or x.ongeldig or x.soc is None or inp.grid_w is None or inp.battery_w is None:  # not steered or nothing known about it now: it rests and the others work with the grid as it is
        i = decide(dataclasses.replace(inp, ronde=None, ontlast=los(inp.ontlast, False), units=[dataclasses.replace(u, steer=False) if u is x else u for u in inp.units]), reg, steering)
        if x is not None and x.steer:
            i.units = [UnitCmd(uc.key, "stop", 0, True, "offline") if uc.key == rd.key else uc for uc in i.units]
        return i
    eigen_w = float(x.power_w or 0.0)
    rest_w = inp.battery_w - eigen_w
    kaal = inp.grid_w - inp.battery_w  # the house less the sun, without any battery
    ir = decide(dataclasses.replace(inp, ronde=None, s=rd.s, units=[x], soc_total=x.soc, soc_min=rd.soc_min, soc_max=rd.soc_max, grid_w=kaal + eigen_w, battery_w=eigen_w, point=rd.point, nom_vast=rd.nom_vast, stage=None,
                                    ontlast=los(inp.ontlast, True), proef=inp.proef if inp.proef and inp.proef[0] == rd.key else None), rd.reg, steering)
    cmd = ir.units[0]
    others = [u for u in inp.units if u.key != rd.key]
    if rd.fase == "vol" and cmd.action == "discharge" and cmd.why != "fase_ontlasten":  # only a peak asks this of a battery that is being filled: the others hold the reserve, it helps with what they cannot give
        kan = sum(float(u.max_discharge_w) for u in others if u.steer and not u.ongeldig and u.soc is not None and u.soc > (u.cutoff if u.cutoff_piek is None else u.cutoff_piek) + STOP_PCT)
        w = min(max(kaal - float(inp.allowed_import_w or 0.0) - kan, 0.0), float(cmd.power_w)) if inp.allowed_import_w is not None else 0.0
        cmd = UnitCmd(cmd.key, "discharge" if w >= MIN_W else "stop", int(round(w)) if w >= MIN_W else 0, True, cmd.why)
        rd.reg.apply(_watt(cmd)) if steering and ir.nom is not None else None
    w = _watt(cmd)
    ontlast = cmd.why == "fase_ontlasten"
    if kaal > 0:  # its share of the house: all it can give in the step "empty" (its own regulator does the rest), else what it gives
        kan = min(float(x.max_discharge_w), float(x.can_discharge_w) if x.can_discharge_w is not None else float("inf"))
        blijft = kaal - min(kan if rd.fase == "leeg" and not ontlast and (w < 0 or kaal <= MIN_W) else max(-w, 0.0), kaal)
    else:
        kan = min(float(x.max_charge_w), float(x.can_charge_w) if x.can_charge_w is not None else float("inf"))
        blijft = kaal + min(kan if w > 0 and ir.mode != "laden_net" and not ontlast else max(w, 0.0), -kaal)
    over = kaal + w - blijft  # what the round takes from the grid (+) or gives to it (-)
    over = min(over, 0.0) if w < 0 else max(over, 0.0)  # a battery that gives does not take: what is left is its regulator that is still on its way, or a meter that comes in later than the other
    bewust = ir.mode in ("verkopen", "laden_net")
    s = inp.s
    if s.get("exportgrens_aan") and over < 0:
        s = {**s, "exportgrens_w": max(float(s.get("exportgrens_w", 500)) + over, 0.0)}
    pt = inp.point
    if pt is not None and bewust and (over < -MIN_W and pt.get("action") == "L" or over > MIN_W and pt.get("action") == "V"):  # the others do not store what is sold now, and do not sell what is bought now
        pt = {**pt, "action": "H" if pt["action"] == "L" else "O", "ac_in": 0.0, "ac_out": 0.0}
    min_ = lambda v: None if v is None else max(float(v) - max(-w, 0.0), 0.0)  # noqa: E731
    rest = decide(dataclasses.replace(inp, ronde=None, s=s, units=others, grid_w=blijft + rest_w, battery_w=rest_w, point=pt, allowed_import_w=None if inp.allowed_import_w is None else max(inp.allowed_import_w - max(over, 0.0), 0.0),
                                      ontlast=los(inp.ontlast, False), proef=inp.proef if inp.proef and inp.proef[0] != rd.key else None, ev_huis_w=min_(inp.ev_huis_w), ev_bat_w=min_(inp.ev_bat_w)), reg, steering)
    by = {uc.key: uc for uc in [*rest.units, cmd]}
    eerst, dan = (ir, rest) if abs(w) >= MIN_W and not ontlast else (rest, ir)
    grenzen = ("afnamegrens", "exportgrens", "piek_reserve", "fase_ontlasten", "auto_laadt", "auto_huis")
    out = Intent(mode=eerst.mode, source=eerst.source, setpoint_w=round(sum(_watt(uc) for uc in by.values()), 1), reasons=[*eerst.reasons, *(q for q in dan.reasons if q in grenzen and q not in eerst.reasons)],
                 units=[by[u.key] for u in inp.units], nom=None if bewust and abs(over) >= MIN_W else eerst.nom)  # the grid is not at zero on purpose while the round sells or buys
    return out


def _decide(inp: ExecInput, reg: nom.NomRegulator, steering: bool) -> Intent:
    """What the batteries should do now. ``steering``: the regulator keeps its own state (the battery follows it); in shadow it restarts from the
    measured battery power at every call, so the shown set-point is the correction Pro would apply to what the battery really does now."""
    s = inp.s
    reasons: list[str] = []
    if inp.point is not None and inp.point.get("action") in PLAN_MODE:
        mode, source = PLAN_MODE[inp.point["action"]], "plan"
    elif inp.nom_vast:
        mode, source = "zelfverbruik", "plan"  # a fixed contract: the plan IS Nul op de Meter: no "no plan" note
    else:
        mode, source = "zelfverbruik", "geen_plan"
        reasons.append("geen_plan")
    usable = [u for u in inp.units if u.steer and not u.ongeldig]
    laadt = [u for u in usable if u.soc is None or _soc_flags(u, inp.soc_max)[1]] or usable  # a full battery takes nothing: the regulator does not count its charge power while another can still charge
    max_c = sum(u.max_charge_w for u in laadt)  # (29-11-2026) the regulator never counts beyond what the usable units can do
    max_d = sum(u.max_discharge_w for u in usable)
    if not any(u.steer for u in inp.units):
        reasons.append("geen_eenheid")
    grid, bat = inp.grid_w, inp.battery_w
    sell_now = (inp.point or {}).get("sell")
    meter = s.get("nom_regelaar") == REGELAAR_METER  # (25-11-2026) the regulation on the meter only: the standard of Pro (const.DEFAULTS, always in the settings); without the key the old regulation (stilgezet) as before
    marge = 0.0 if (meter or (sell_now is not None and float(sell_now) < 0)) else NOM_MARGE_W  # on the meter only the aim is 0 W (the hysteresis of 30 W is wider than the old margin)  # the aim is just under zero: a few watts back is better than buying (all-in ~ 40 ct against what feeding in earns); not with a negative feed-in price
    params = nom.NomParams(
        target_w=float(s.get("nom_doel_w", 0)) - marge, hysteresis_w=float(s.get("nom_hysterese_w", 15)), idle_s=float(s.get("nom_idle_s", 5)),
        kp=float(s.get("nom_kp", 0.3)), ki=float(s.get("nom_ki", 0.3)), kd=float(s.get("nom_kd", 0.1)),
        err_damp=float(s.get("nom_demping_fout", 20)) / 100, out_damp=float(s.get("nom_demping_uit", 0)) / 100,
        ff_w=float(s.get("nom_sprong_w", 150)), rate_w_s=float(s.get("nom_terugloop_w_s", 1000)), reversal_frac=float(s.get("nom_slinger_pct", 50)) / 100, fine_gain=float(s.get("nom_fijn_pct", 90)) / 100,
        ronde_s=float(s.get("nom_ronde_s", 5)), niet_voor=float(s.get("nom_niet_voor", 0)) if steering else 0.0, drempel_w=float(s.get("nom_drempel_w", 20)) if meter else 0.0, drempel_pct=float(s.get("nom_drempel_pct", 2)) / 100 if meter else 0.0)
    nominfo: dict[str, Any] | None = None
    leeg = batteries_empty(inp)

    def idle_when_empty(setpoint_w: float) -> float:
        """Empty batteries: the regulator does not go into a discharge it cannot give; it starts from zero again, so nothing builds up (also in shadow: the Live chart
        shows no parts that do nothing). A charge (solar surplus) passes as it is."""
        if not leeg or setpoint_w >= 0:
            return setpoint_w
        reg.reset(0.0)
        if nominfo is not None:
            nominfo["setpoint_w"] = 0
        return 0.0

    def regulate() -> float:
        nonlocal nominfo
        if grid is None:
            reasons.append("geen_netmeting")
            return 0.0
        if not steering and bat is not None:
            reg.reset(bat)  # shadow: start from what the battery really does
        if meter:  # (25-11-2026) on the meter only, one step per round; the battery power is not handed to the regulator
            if inp.nom_stil and steering:
                r = nom.NomResult(round(reg.out, 1), params.target_w - grid, False, "proef")
            elif steering and inp.overname is not None and not inp.overname.begonnen:
                inp.overname.begonnen = True
                reg.begin(inp.now_ts, min(max(params.target_w - grid + inp.overname.bat_w, -max_d), max_c), params.ronde_s)
                r = nom.NomResult(round(reg.out, 1), params.target_w - grid, True)
            else:
                net = grid
                if steering and inp.overname is not None:
                    doen = [u.power_w for u in inp.units if u.steer and not u.ongeldig]
                    net = params.target_w - inp.overname.fout(inp.now_ts, params.target_w - grid, reg.out, None if None in doen else sum(doen))
                r = reg.step_meter(inp.now_ts, net, params, max_c, max_d)
            nominfo = {"fout_w": round(r.error_w), "setpoint_w": round(r.setpoint_w), "vastgehouden": r.held, "sprong": False, "volg_laden": round(reg.eta[1], 3), "volg_ontladen": round(reg.eta[-1], 3),
                       "regelaar": REGELAAR_METER, "profiel": s.get("nom_profiel"), "ronde_s": params.ronde_s, "situatie": s.get("nom_situatie")}
            return idle_when_empty(r.setpoint_w)
        reg.hold_learn = any(u.steer and (((u.power_w or 0.0) > MIN_W and (u.near_full or u.can_charge_w is not None)) or ((u.power_w or 0.0) < -MIN_W and (u.near_empty or u.can_discharge_w is not None))) for u in inp.units)
        reg.seed(*inp.volg)
        r = reg.step(inp.now_ts, grid, params, max_c, max_d, bat)
        nominfo = {"fout_w": round(r.error_w), "setpoint_w": round(r.setpoint_w), "vastgehouden": r.held, "sprong": r.jump, "volg_laden": round(reg.eta[1], 3), "volg_ontladen": round(reg.eta[-1], 3)}
        return idle_when_empty(r.setpoint_w)

    def absorb() -> float:
        """What a mode that must not discharge still does with a solar surplus: charge it in (zero on the meter, never discharging), nothing without the regulator."""
        if not s.get("nom_aan") or source != "plan":
            return 0.0
        raw = regulate()
        if raw < 0 and steering:
            reg.reset(0.0)  # the regulator wants to discharge: it must not wind up while that is not allowed, it restarts from zero when the surplus comes
        if raw > 0:
            reasons.append("vasthouden_zon")
        return max(raw, 0.0)

    pt = inp.point or {}
    plan_w = ((pt.get("ac_in", 0.0) - pt.get("ac_out", 0.0)) / 0.25 * 1000) if pt else 0.0
    use_nom = bool(s.get("nom_aan"))
    if mode == "laden_net":
        u = max_c if source != "plan" or not pt else min(max_c, max(plan_w, 0.0) or max_c)
        reasons.append("laden_net")
    elif mode == "laden_zon":
        u_prev = reg.out if (steering and bat is not None) else None  # what was asked the second before (the shortfall against what the battery gives shows how much more has to be asked)
        u = max(regulate(), 0.0) if use_nom else max(plan_w, 0.0)
        if use_nom and grid is not None and bat is not None:
            surplus_w = float(bat) - float(grid) + NOM_MARGE_W  # solar power minus house load; the battery may take at most this much (REAL power) without importing from the grid
            if surplus_w > 0:
                cap_w = reg.asked(surplus_w)  # (23-11-2026) in ASKED terms: a battery that gives 93 % of the ask has to be asked 7.5 % more to take the surplus in; capped at the surplus itself the lasting gap could never close
                if u_prev is not None:  # the ratio of this power band may not be learned yet: then the measured shortfall of what was asked (never more than 15 % of the surplus) says how much more has to be asked
                    cap_w = max(cap_w, surplus_w + min(max(u_prev - float(bat), 0.0), N_INFLATE * surplus_w))
                if u > cap_w:
                    u = cap_w
        reasons.append("laden_zon")
    elif mode == "verkopen":
        u = -max_d if source != "plan" or not pt else -min(max_d, max(-plan_w, 0.0) or max_d)
        reasons.append("verkopen")
    elif mode in ("stand_by", "stop"):
        u = 0.0
        reasons.append(mode)
        # Hold (plan letter H) means: do NOT discharge, keep the charge. It never means: let solar surplus go to the grid while the battery can take it in (20-11-2026,
        # ): like zero on the meter, the battery charges until the grid is near zero, within its charge power and until it is full. Only a full battery (or one that
        # cannot charge) lets the surplus go. Without the regulator (NOM off) the plan decides and a hold stays at rest.
        if mode == "stand_by":
            if pt.get("terug"):  # (1.1.0, hidden option zon_terug_ochtend) the plan sells the morning surplus on purpose: the battery stays at rest; the engine turns this off at once when the sun disappoints
                reasons.append("zon_terug")
            else:
                u = absorb()
    else:  # zelfverbruik
        u = regulate() if use_nom else plan_w
        reasons.append("nom" if use_nom else "zelfverbruik")

    # without a usable grid meter nothing is steered: the batteries wait on stand-by until the measurement is back. Charging from the grid and feeding in from the plan
    # would otherwise go on without anyone watching the grid; Nul op de Meter already stood still (regulate).
    if grid is None:
        if "geen_netmeting" not in reasons:
            reasons.append("geen_netmeting")
        u = 0.0
        if steering:
            reg.reset(0.0)  # the regulator must not wind up while there is no measurement

    # the car charges: the battery does not discharge into it. Plan: charging from the grid pauses, selling pauses, self-consumption only charges
    # with surplus. Peak shaving below may still step in above the limit.
    auto_bat = False
    if inp.ev_bat_w is not None and steering and mode in ("verkopen", "stand_by", "zelfverbruik"):  # (1.1.0) the car from the home battery: the house first, then the car, never more than the limit, never feeding in for it
        cap_w = max(float(inp.ev_bat_w), 0.0)
        u = regulate() if use_nom else -cap_w
        u = max(u, -cap_w)
        mode, auto_bat = "zelfverbruik", True
        reasons.append("auto_uit_batterij")
    if inp.ev_charging and mode != "laden_zon" and not auto_bat:
        paused = False
        if mode == "laden_net" and source == "plan":
            mode, u, paused = "stand_by", absorb(), True
        elif mode == "verkopen" and (inp.ev_huis_w or 0.0) > 0.0:  # a quarter to discharge: the house comes from the battery, nothing is sold and the car stays on the grid
            mode, u = "zelfverbruik", -inp.ev_huis_w
            reasons.append("auto_huis")
        elif mode == "verkopen":
            mode, u, paused = "stand_by", absorb(), True
        elif mode == "zelfverbruik" and u < 0:
            mag = inp.ev_huis_w or 0.0
            if mag <= 0.0:
                u, paused = 0.0, True
                if steering:
                    reg.reset(0.0)  # the regulator must not wind up while it is held back: it restarts from zero when the car is done
            elif u < -mag:  # the house from the battery, the car from the grid: never more than the house takes (reg.apply below keeps the regulator here)
                u = -mag
                reasons.append("auto_huis")
        if paused:
            reasons.append("auto_laadt")
    elif inp.ev_unknown:
        reasons.append("auto_onbekend")

    # the coordination (priority "geen"): follow the plan, but no charging from the grid (solar surplus is still taken in)
    if inp.geen_net and mode == "laden_net" and source == "plan":
        mode, u = "stand_by", absorb()
        reasons.append("voorrang_geen")

    # rules (the same switches the planner obeys; NOM has to obey them too)
    if not s.get("regel_ontladen", True) and u < 0:
        u, _ = 0.0, reasons.append("regel_ontladen")
    if not s.get("regel_terugleveren", True) and mode == "verkopen":
        u, _ = absorb(), reasons.append("regel_terugleveren")
    if not s.get("regel_laden", True) and mode == "laden_net":
        u, _ = 0.0, reasons.append("regel_laden")
    # a negative feed-in price (contract model): feeding in costs money, so the battery never feeds in; it only takes in what the sun gives (charging is better than selling)
    if mode == "verkopen" and float(pt.get("sell") or 0.0) < 0:
        u, _ = absorb(), reasons.append("terugleverprijs_negatief")
    # state of charge
    soc = inp.soc_total
    if soc is None and inp.units:
        reasons.append("soc_onbekend")
        u = 0.0
    elif soc is not None:
        if leeg and u <= 0:  # empty batteries that do not charge: no discharge, and the reason says so in every mode (also a hold or a plan without discharge)
            u, _ = 0.0, reasons.append("soc_onder")
        if u > 0 and batteries_full(inp):
            u, _ = 0.0, reasons.append("soc_boven")
        # feeding in stops per battery at its own level (see spread); when no steered battery is above its level, nothing is fed in
        if mode == "verkopen" and u < 0 and not any(x.steer and x.soc is not None and x.soc > sell_floor(x, s) for x in inp.units):
            u, _ = absorb(), reasons.append("verkoop_soc")  # nothing to feed in: no discharge, but a surplus is taken in
    # export limit: never push more than the limit to the grid
    if s.get("exportgrens_aan") and grid is not None and bat is not None and u < 0:
        export_new = -(grid + (u - bat))
        over = export_new - float(s.get("exportgrens_w", 500))
        if over > 0:
            u, _ = min(u + over, 0.0), reasons.append("exportgrens")
    # import limit / peak shaving on the quarter average (Flanders): keep the grid import under what is still allowed this quarter
    if inp.allowed_import_w is not None and grid is not None and bat is not None:
        grid_new = grid + (u - bat)
        if grid_new > inp.allowed_import_w:
            u, _ = u - (grid_new - inp.allowed_import_w), reasons.append("afnamegrens")
            if not s.get("regel_ontladen", True) and u < 0:
                u = 0.0
    u = min(max(u, -max_d), max_c)
    if steering and nominfo is not None:
        reg.apply(u)  # (23-11-2026) what the limits left of the set-point goes back to the regulator: it continues from it and its running sum does not wind up behind a limit
    intent = Intent(mode=mode, source=source, setpoint_w=round(u, 1), reasons=reasons, nom=nominfo)
    sp_units = inp.units
    if "afnamegrens" in reasons and any(x.cutoff_piek is not None for x in inp.units):  # peak shaving goes first and may use the reserve: for this moment the units go down to their lowest level without it
        sp_units = [dataclasses.replace(x, cutoff=x.cutoff_piek) if x.cutoff_piek is not None else x for x in inp.units]
        reasons.append("piek_reserve")
    _units = spread(u, sp_units, inp.soc_max, floor_for=(lambda x: sell_floor(x, s)) if mode == "verkopen" else None, stage=inp.stage, now=inp.now_ts, since=inp.unit_since, idle=inp.unit_idle,
                          relay_wait=nominfo is not None and grid is not None and soc is not None and not ({"soc_boven", "soc_onder", "soc_onbekend", "geen_netmeting", "regel_ontladen", "regel_laden", "regel_terugleveren", "afnamegrens", "exportgrens"} & set(reasons)))
    if steering and inp.proef is not None:
        _units = proefstap(_units, inp.proef, sp_units)
        if any(uc.why == "proefstap" for uc in _units):
            reasons.append("proefstap")
    intent.units = _units
    if any(x.ocean and x.steer and not x.ongeldig for x in inp.units):
        eigen_of_vast(inp, intent, reg, steering)
    return intent


ZON_AAN_W = 150.0  # a battery that must not discharge gets its own mode from this solar surplus on; while it charges it keeps it down to 0


def eigen_of_vast(inp: ExecInput, intent: Intent, reg: nom.NomRegulator, steering: bool) -> None:
    """A PowerOcean changes its power at most once a minute, too slow for Nul op de Meter by Pro (it is the only battery of Pro then, see ``Engine.niet_alleen``). So:
    charging from the grid and selling are a fixed power; Nul op de Meter is its own mode; where it must not discharge (keeping, the car, the lowest level of the user)
    it holds still at 1 W, and with a solar surplus it gets its own mode: 1 W would not store the sun, its own mode does and finds nothing to discharge into then."""
    grid, bat, s = inp.grid_w, inp.battery_w, inp.s
    for nr, uc in enumerate(intent.units):
        x = next((u for u in inp.units if u.key == uc.key), None)
        if x is None or not x.ocean or not uc.controlled or x.ongeldig or uc.why == "proefstap":
            continue
        niet_ontladen = (intent.mode in ("stand_by", "stop", "laden_zon", "verkopen", "laden_net") or not s.get("regel_ontladen", True) or inp.ev_charging or bool({"auto_laadt", "auto_huis", "auto_uit_batterij"} & set(intent.reasons))
                         or x.soc is None or x.soc <= x.cutoff + STOP_PCT)
        vast = (intent.mode == "laden_net" and uc.action == "charge") or (intent.mode == "verkopen" and uc.action == "discharge") or (
            uc.action == "discharge" and bool({"auto_huis", "auto_uit_batterij"} & set(intent.reasons)))
        if grid is not None and vast:
            continue
        if grid is not None and niet_ontladen:
            zon = None if bat is None else float(bat) - float(grid)
            terug = bool((inp.point or {}).get("terug"))  # the plan sells the morning surplus on purpose
            if terug or zon is None or zon <= (0.0 if (x.power_w or 0.0) > powerocean.MIN_W else ZON_AAN_W):
                intent.units[nr] = UnitCmd(uc.key, "stop", 0, True, uc.why)
                intent.setpoint_w = 0.0
                if steering:
                    reg.reset(0.0)
                continue
        w = float(x.power_w or 0.0)  # its own mode: what it does now counts as what was asked, so nothing is learned from a difference
        intent.units[nr] = UnitCmd(uc.key, "charge" if w >= MIN_W else "discharge" if w <= -MIN_W else "stop", int(round(abs(w))) if abs(w) >= MIN_W else 0, True, uc.why, eigen=True)
        intent.setpoint_w = round(w, 1)
        if steering:
            reg.reset(w)


def proefstap(units: list[UnitCmd], proef: tuple[str, float], states: list[UnitState]) -> list[UnitCmd]:
    """The test step for the reaction time: the ask of ONE unit gets ``delta`` W more charge (less discharge).
    Only a unit Pro steers; never more than its own limits. The rest is unchanged."""
    key, delta = proef
    st = {u.key: u for u in states}
    out = []
    for uc in units:
        u = st.get(uc.key)
        if uc.key != key or not uc.controlled or u is None or not u.steer or u.ongeldig:
            out.append(uc)
            continue
        signed = (uc.power_w if uc.action == "charge" else -uc.power_w if uc.action == "discharge" else 0) + float(delta)
        signed = min(max(signed, -u.max_discharge_w), u.max_charge_w)
        act = "charge" if signed >= 1 else "discharge" if signed <= -1 else "stop"
        out.append(UnitCmd(uc.key, act, int(round(abs(signed))), True, "proefstap"))
    return out


GROUP_W = 10.0  # units whose power limits differ by less than this count as equal and share the work in proportion


def _fill_discharge(need: float, elig: list[UnitState]) -> dict[str, float]:
    """Discharge: the units with the LOWEST discharge power first, so they are emptied first and the strong units keep their charge for a high
    demand. Units with an equal limit share in proportion to their limit. What a group cannot take goes on to the next group."""
    out: dict[str, float] = {}
    groups: list[list[UnitState]] = []
    for u in sorted(elig, key=lambda x: x.max_discharge_w):
        if groups and abs(groups[-1][0].max_discharge_w - u.max_discharge_w) < GROUP_W:
            groups[-1].append(u)
        else:
            groups.append([u])
    rest = need
    for g in groups:
        cap = sum(_can(u, False) for u in g)
        take = min(rest, cap)
        out.update(_share_capped(take, [(u.key, _can(u, False), u.wear_w) for u in g]))  # equal power: by limit x weight (all 1.0 = by limit)
        rest -= take
    return out


def _share_capped(amount: float, items: list[tuple[str, float, float]]) -> dict[str, float]:
    """Share ``amount`` over (key, limit, weight): in proportion to limit x weight, nobody above its limit (the surplus goes to the others)."""
    out: dict[str, float] = {}
    active = list(items)
    rest = amount
    while active and rest > 1e-6:
        tot = sum(lim * w for _, lim, w in active)
        if tot <= 0:
            break
        share = {k: rest * lim * w / tot for k, lim, w in active}
        capped = [(k, lim) for k, lim, _ in active if share[k] >= lim - 1e-9]
        if not capped:
            out.update({k: out.get(k, 0.0) + v for k, v in share.items()})
            break
        for k, lim in capped:
            out[k] = lim
            rest -= lim
        active = [it for it in active if it[0] not in {k for k, _ in capped}]
    return out


def _fill_charge(need: float, elig: list[UnitState], soc_max: float) -> dict[str, float]:
    """Charge: in proportion to the room each unit still has (kWh up to its highest level), so all units become full at the same moment and as
    much charge power as possible stays available for as long as possible; never above a unit's own charge limit (the surplus goes to the others)."""
    room = {u.key: max(u.capacity_kwh * (_hi(u, soc_max) - float(u.soc or 0)) / 100, 0.0) for u in elig}
    lim = {u.key: _can(u, True) for u in elig}
    out: dict[str, float] = {}
    active = [u.key for u in elig]
    rest = need
    while active and rest > 0.5:
        tot = sum(room[k] for k in active)
        if tot <= 0:
            break
        share = {k: rest * room[k] / tot for k in active}
        capped = [k for k in active if share[k] >= lim[k] - 1e-9]
        if not capped:
            out.update({k: out.get(k, 0.0) + share[k] for k in active})
            rest = 0.0
            break
        for k in capped:  # these are full on their limit: the rest is shared over the others
            out[k] = lim[k]
            rest -= lim[k]
            active.remove(k)
    return out


def _can(u: UnitState, charge: bool) -> float:
    """What a unit can take now (asked W): its rated power, or less when it measured below what was asked (near full or near empty, ``wear.Edges``)."""
    top = u.max_charge_w if charge else u.max_discharge_w
    c = u.can_charge_w if charge else u.can_discharge_w
    return top if c is None else max(min(float(c), top), 0.0)


def _rand(u: UnitState, charge: bool) -> bool:
    """Near its edge in this direction, or relieved because of its temperature (``warm``: the same treatment, in both directions)."""
    return bool(u.near_full if charge else u.near_empty) or u.warm


def _kracht(units: list[UnitState]) -> dict[str, int]:
    """The power group of each unit when discharging: 0 = the lowest discharge power; units within ``GROUP_W`` of each other are one group."""
    out: dict[str, int] = {}
    rang, vorig = -1, None
    w = lambda x: float(x.max_discharge_w if x.kracht_w is None else x.kracht_w)  # noqa: E731
    for u in sorted(units, key=w):
        if vorig is None or w(u) - vorig >= GROUP_W:
            rang += 1
        out[u.key], vorig = rang, w(u)
    return out


def _order(u: UnitState, charge: bool, working: Any = (), kracht: dict[str, int] | None = None) -> tuple:
    """Who goes first: a unit near full (charging) or near empty (discharging) never goes first while another can; then the leader of the day. Among units that are all near
    their edge the one that works goes on (no swapping on one percent): when it takes less than asked, the measured limit brings the other in (``wear.Edges``). Discharging:
    the lowest discharge power first (``kracht``), the turns go only between units of equal power; charging keeps the leader of the day. With the choice "per half hour" (``beurt``) the place by charge level takes the place of the leader."""
    edge = _rand(u, charge)
    voor = u.beurt[0 if charge else 1] if u.beurt is not None else not (u.lead if charge or u.lead_discharge is None else u.lead_discharge)
    return (edge, u.warm_rang if u.warm else 0.0, u.warm_mag_niet, edge and u.key not in working, 0 if charge or kracht is None else kracht.get(u.key, 0), voor, u.key)  # (19-12-2026) a relieved unit is at its edge: last, the coolest of them first; a unit that may not take over comes after the ones that may


def _may(u: UnitState, action: str, soc_max: float) -> bool:
    """May this unit still work in this direction (a full unit does not charge, an empty one does not discharge)? A waiting unit only waits in a direction it can work in."""
    can_dis, can_chg = _soc_flags(u, soc_max)
    return can_chg if action == "charge" else can_dis if action == "discharge" else False


def spread(total_w: float, units: list[UnitState], soc_max: float, floor_for: Any = None, stage: Any = None, now: float = 0.0, since: dict[str, tuple[str, float]] | None = None, idle: dict[str, float] | None = None, relay_wait: bool = True) -> list[UnitCmd]:
    """Spread the total over the units, every unit inside its own limits.
    * Discharge: low discharge power first (emptied first); the strong units keep their charge for a high demand.
    * Charge: by room left, so the units fill up together and the most charge power stays available.
    * A unit that is full, empty, offline (unknown state of charge) or not steered drops out and the others take over.
    * ``stage``: (wear.Stager) one unit works at low demand, the second joins above a limit derived from the losses (20-11-2026); None = every unit that can works.
    * ``floor_for``: when feeding in, a function giving the level (%) down to which a unit may feed in; a unit at or below it drops out (reason verkoop_soc).
    * ``relay_wait`` False: no unit waits (nothing is steered while there is no grid meter or no state of charge, or a limit holds the unit still).
    * ``since`` / ``idle``: a unit that works and has (almost) nothing to do is not switched off at once: it keeps its relay on (asked IDLE_W) for IDLE_RELAIS_S (5 minutes), and works again the moment there is work (23-11-2026)."""
    charge = total_w > 0
    elig: list[UnitState] = []
    why: dict[str, str] = {}
    for u in units:
        if not u.steer:
            why[u.key] = "niet_gestuurd"
            continue
        if u.soc is None or u.ongeldig:
            why[u.key] = "offline"
            continue
        can_dis, can_chg = _soc_flags(u, soc_max)
        if not charge and floor_for is not None and can_dis and u.soc <= floor_for(u):
            why[u.key] = "verkoop_soc"
            continue
        if charge and can_chg or (not charge and can_dis):
            elig.append(u)
        else:
            held = charge and u.hold_pct is not None and float(u.soc) < (u.soc_max if u.soc_max is not None else soc_max) - 0.5
            why[u.key] = "bewaarniveau" if held else "vol" if charge and not can_chg else "leeg" if not charge and not can_dis else "rust"
    need = abs(total_w)
    act = "charge" if charge else "discharge"
    run = {k: t0 for k, (a, t0) in (since or {}).items() if a == act}  # the units that already work in this direction (and since when)
    limit = lambda u: STOP_W if u.key in run else MIN_W  # noqa: E731 - start at 50 W, stop below 15 W
    kracht = _kracht(elig)  # discharging: the lowest discharge power first; the turns go only between units of equal power
    if stage is not None and len(elig) > 1 and need >= min((limit(u) for u in elig), default=MIN_W):
        ordered = sorted(elig, key=lambda u: _order(u, charge, run, kracht))  # the leader first (not a unit near full / near empty)
        work = set(stage.choose(now, charge, need, [(u.key, u.max_charge_w if charge else u.max_discharge_w, _can(u, charge), u.was_charge_w if charge else u.was_discharge_w) for u in ordered],
                                {u.key for u in ordered if _rand(u, charge)}))
        for u in elig:
            if u.key not in work:
                why[u.key] = "te_warm" if u.warm else "rust"
        elig = [u for u in elig if u.key in work]
    share: dict[str, float] = {}
    if need >= min((limit(u) for u in elig), default=MIN_W) and elig:
        cap = sum((u.max_charge_w if charge else u.max_discharge_w) for u in elig)
        need = min(need, cap)
        share = _fill_charge(need, elig, soc_max) if charge else _fill_discharge(need, elig)
        left = need - sum(share.values())
        if left > 0.5:  # (23-11-2026) more than the units take now (near full / near empty): the rest is still asked up to the rated power, so a unit that can take more again shows it
            extra = _share_capped(left, [(u.key, (u.max_charge_w if charge else u.max_discharge_w) - share.get(u.key, 0.0), 1.0) for u in elig if (u.max_charge_w if charge else u.max_discharge_w) - share.get(u.key, 0.0) > 0])
            share = {k: share.get(k, 0.0) + extra.get(k, 0.0) for k in set(share) | set(extra)}
        if share and all(v < limit(u) for u in elig for v in [share.get(u.key, 0.0)]):  # (22-11-2026) a small demand split over several units would leave every share under the rest limit: one unit (the leader) takes it all, nobody rests while there is something to regulate
            first = sorted(elig, key=lambda u: _order(u, charge, run, kracht))[0]
            share = {first.key: min(need, first.max_charge_w if charge else first.max_discharge_w)}
    out: list[UnitCmd] = []
    first_group = min((u.max_discharge_w for u in elig), default=0.0)
    for u in units:
        if not u.steer:
            out.append(UnitCmd(u.key, "stop", 0, controlled=False, why="niet_gestuurd"))
            continue
        p = share.get(u.key, 0.0)
        if p >= limit(u) and p > 0:
            lim = u.max_charge_w if charge else u.max_discharge_w
            reason = "ruimte" if charge else ("eerst_leeg" if abs(u.max_discharge_w - first_group) < GROUP_W and len({round(x.max_discharge_w / GROUP_W) for x in elig}) > 1 else "")
            if not charge and abs(u.wear_w - 1.0) > 1e-9 and any(o is not u and abs(o.max_discharge_w - u.max_discharge_w) < GROUP_W for o in elig):
                reason = "slijtage"  # the share differs from equal because of the wear balance between equal units
            out.append(UnitCmd(u.key, "charge" if charge else "discharge", int(round(min(p, lim))), why=reason))
        elif relay_wait and since is not None and u.key in since and u.key not in why and need < MIN_W and now - (idle or {}).get(u.key, now) < IDLE_RELAIS_S and _may(u, since[u.key][0], soc_max):
            out.append(UnitCmd(u.key, since[u.key][0], IDLE_W, why="", idle=True))  # a working unit with nothing to do waits with its relay on (soft soft stop): it stops after IDLE_RELAIS_S of rest
        else:
            out.append(UnitCmd(u.key, "stop", 0, why=why.get(u.key, "bewaard" if (u in elig and need >= MIN_W) else "rust")))
    return out


def commands(intent: Intent, control: dict[str, dict[str, str | None]], state: Any, ext: dict[str, Any] | None = None, attrs: Any = None, now: float = 0.0, memos: dict[str, Any] | None = None,
             kan_niet: "list[dict[str, Any]] | None" = None) -> list[Command]:
    """The writes that would take the units from their current control state to the intent (only what differs).
    ``control``: per unit key the entity names (mode, action, charge_w, discharge_w); ``state``: entity id -> state text or None.
    ``ext``: per unit key the control description of a battery of another brand than Marstek (``battery.UnitExt``): those units are written by ``aansturing.py``; ``memos``: the pace, only while Pro steers.
    A unit that is not in ``ext`` is written exactly as before. ``kan_niet``: a list that gets one dict for each unit whose wanted value does not fit the number it must be written to (nothing is written then)."""
    out: list[Command] = []
    for uc in intent.units:
        if not uc.controlled:
            continue  # a unit Pro may not steer is never written to
        if ext and uc.key in ext:
            memo = None if memos is None else memos.setdefault(uc.key, aansturing.Memo())
            ws, nope = aansturing.writes_en_nope(uc.key, ext[uc.key], "eigen" if uc.eigen else uc.action, uc.power_w, state, attrs, now, memo)
            if nope is not None and kan_niet is not None:  # (1.1.2) what Pro wants does not fit the number: nothing is written; the caller tells it
                kan_niet.append(nope)
            out += [Command(w.entity_id, w.domain, w.service, w.data, w.why, uc.key) for w in ws]
            continue
        ctl = control.get(uc.key) or {}
        why = f"{uc.key}: {uc.action} {uc.power_w} W"
        if ctl.get("mode") and state(ctl["mode"]) != "enable":  # also at stop (rest, holding): while Pro steers the unit, its control mode stays on, else the battery follows its own mode or CT
            out.append(Command(ctl["mode"], "select", "select_option", {"option": "enable"}, why, uc.key))
        if uc.action == "charge" and ctl.get("charge_w"):
            cur = _num(state(ctl["charge_w"]))
            if cur is None or abs(cur - uc.power_w) > WRITE_DIFF_W:
                out.append(Command(ctl["charge_w"], "number", "set_value", {"value": uc.power_w}, why, uc.key))
        if uc.action == "discharge" and ctl.get("discharge_w"):
            cur = _num(state(ctl["discharge_w"]))
            if cur is None or abs(cur - uc.power_w) > WRITE_DIFF_W:
                out.append(Command(ctl["discharge_w"], "number", "set_value", {"value": uc.power_w}, why, uc.key))
        if ctl.get("action") and state(ctl["action"]) != uc.action:
            out.append(Command(ctl["action"], "select", "select_option", {"option": uc.action}, why, uc.key))
    return out


def release_commands(control: dict[str, dict[str, str | None]], state: Any, only: set[str] | None = None, ext: dict[str, Any] | None = None, attrs: Any = None) -> list[Command]:
    """Hand the units back: forcible action to stop and the forcible powers to 0 (used once when Pro leaves steer mode).
    ``only``: just the units Pro really wrote to (None = all)."""
    out: list[Command] = []
    for key, ctl in control.items():
        if only is not None and key not in only:
            continue
        if ext and key in ext:
            out += [Command(w.entity_id, w.domain, w.service, w.data, w.why, key) for w in aansturing.release_writes(key, ext[key], state, attrs)]
            continue
        for pw in ("charge_w", "discharge_w"):
            if ctl.get(pw) and (_num(state(ctl[pw])) or 0) > 0:
                out.append(Command(ctl[pw], "number", "set_value", {"value": 0}, f"{key}: release", key))
        if ctl.get("action") and state(ctl["action"]) not in ("stop", None):
            out.append(Command(ctl["action"], "select", "select_option", {"option": "stop"}, f"{key}: release", key))
    return out


def _num(v: Any) -> float | None:
    try:
        return float(v)
    except (TypeError, ValueError):
        return None
