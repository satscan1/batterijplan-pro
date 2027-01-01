"""What Pro writes to a battery of another brand than Marstek, per kind of control (no Home Assistant imports).

``writes`` turns what the executor wants of one unit (stop, charge or discharge, in W) into plain writes ``Write(entity_id, domain, service, data, why)``; ``executor.commands`` wraps them in its
own ``Command``. Marstek never comes here: it keeps ``executor.commands`` as it was.

Kind 1 (set point): a work mode that hands control to Pro (when the brand has one), a direction select when the brand has one (then the set point is a power, never negative), else ONE signed number
(the sign by ``teken_instelpunt``; a battery that does not rest at a set point of 0 has its own order, see ``_regelpunt``). Kind 2 (forced charge or discharge): a mode that hands control to Pro (when there is one), the power number(s), then the action select. Kind 3 (work mode and limits):
the work mode and the limits for charging and discharging, only per quarter. Actions (Huawei): the action of the integration with the device, a duration in minutes and the power; stop is its own action.
Kind 4: nothing is ever written.

Option texts are the ones the profile knows when the entity offers them, else the ones the entity itself offers that say what is meant (``profielen.propose_options``); no text is invented: when no option
fits nothing is written for that step. A power number whose unit is kW gets the power in kW. A value is cut to the ``min`` and ``max`` of the number. Never written to a unit that cannot be steered
(``can_steer``). Nothing is written faster than the round of the regulation and never faster than the battery may have (``profielen.Tempo``), except a stop or another direction: those always go through.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Callable

try:  # package import (Home Assistant) or flat import (offline tests)
    from . import powerocean, profielen
except ImportError:  # pragma: no cover
    import powerocean  # type: ignore[no-redef]
    import profielen  # type: ignore[no-redef]

WRITE_DIFF_W = 20.0  # a power is only rewritten when it differs by more than this (as for Marstek, was 25)
DURATION_MIN = 10  # minutes of a forced charge or discharge by an action: it ends by itself, so a lost connection hands the battery back
REFRESH_FRACTION = 0.7  # an action with a duration is repeated after this part of the duration
ACTION_SERVICES = frozenset({"indevolt.charge", "indevolt.discharge", "huawei_solar.forcible_charge", "huawei_solar.forcible_discharge", "huawei_solar.forcible_charge_soc", "huawei_solar.forcible_discharge_soc", "huawei_solar.stop_forcible_charge", profielen.PASSIVE_SERVICE})  # the actions Pro may call
PASSIVE_S = 300  # seconds of a forced power by the action of the Marstek integration: it ends by itself; sent again after ``PASSIVE_WEER_S``
PASSIVE_WEER_S = 180  # three rounds of a minute: together with a step of the regulator, not in between (1.2.1; was 150)
REGELPUNT_WACHT_S = 4.5  # a target sent before the control point stands is ignored (measured: 3 s is enough): the first control step after about one poll of the integration (5 s)
OPNIEUW_S, STOP_OPNIEUW_S = 30.0, 10.0  # what Pro sent counts as the value for this long, whatever the entity still shows (a slow poll); a stop is sent again sooner
PHASE_ROLES = ("ctl_setpoint_l2_w", "ctl_setpoint_l3_w")
StateGetter = Callable[[str], "str | None"]
AttrGetter = Callable[[str], "dict[str, Any]"]


@dataclass(frozen=True)
class Write:
    entity_id: str  # an entity, or "device:<id>" for an action on a device
    domain: str
    service: str
    data: dict[str, Any]
    why: str = ""


@dataclass
class Memo:
    """What Pro wrote last to one unit (only kept while Pro steers): for the pace and for the actions, whose state Pro cannot read."""

    ts: float = 0.0
    action: str = ""
    power_w: float = 0.0
    mode_ts: float = 0.0  # when the work mode was last changed (kind 3: only per quarter)
    tempo_s: float | None = None  # the control round of this moment, the pace of the writes too (set by the engine before each step; 0 = as fast as this battery may: a test step)
    grens: frozenset[int] = frozenset()  # the limits that were hit and are not answered by a write yet: -1 = less from the grid (peak, phase), 1 = less to the grid (feed-in, phase)
    haast: bool = False  # the write that is due now gives relief at such a limit: it never waits longer than in 1.2.0 (``grens_s``)
    grens_w: tuple[float, float] | None = None  # PowerOcean: the charge and discharge limit of the user
    po: dict[str, Any] = field(default_factory=dict)  # PowerOcean: where its sequence of writes stands (``powerocean.stap``)
    gezonden: dict[str, tuple[float, float]] = field(default_factory=dict)  # per set point that has to be repeated (``Profile.herhaal_s``): the last value and when it was sent

    soc_laag: float | None = None  # only for a battery whose command does not end by itself: the lowest and the highest level of the user, set by the engine before each step. The battery
    soc_hoog: float | None = None  # stops there by itself, also when Home Assistant is gone
    soc_doel: int | None = None  # ... and the one that was sent last

    geschreven: dict[str, tuple[Any, float]] = field(default_factory=dict)  # only for a battery that rests by its maxima: per control the last value Pro sent and when

    def noteer(self, writes: Any, now: float) -> None:
        """What was really sent, per control."""
        self.geschreven.update({w.entity_id: (w.data.get("value", w.data.get("option")), now) for w in writes})

    def commit(self, action: str, power_w: float, now: float) -> None:
        """Note what was written: called only AFTER the writes were really sent (a write that failed or was dropped is not noted, so it is tried again)."""
        self.ts, self.action, self.power_w, self.mode_ts = now, action, abs(float(power_w)), now
        self.grens, self.haast = frozenset(), False

    @property
    def signed_w(self) -> float:
        """What was written last (W, + = charge)."""
        return self.power_w * {"charge": 1.0, "discharge": -1.0}.get(self.action, 0.0)


def num(v: Any) -> float | None:
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def kind_of(ext: Any) -> dict[str, Any]:
    return profielen.KINDS[ext.soort]


def min_interval_s(ext: Any, memo: Memo | None = None) -> float | None:
    """The shortest time between two writes to one unit: the round of the regulation (with another pace the regulator counts on while nothing happens, and swings), never under the fastest pace of this battery.
    A battery that only gets a work mode keeps its quarter of an hour. Relief at a limit waits no longer than it did in 1.2.0. None: never written."""
    t = profielen.tempo(ext)
    if t is None:
        return None
    if memo is not None and memo.haast:
        return min(t.min_s, float(kind_of(ext)["grens_s"]))
    return t.min_s if not t.mee else max(t.start_s if memo is None or memo.tempo_s is None else memo.tempo_s, t.min_s)


def can_steer(ext: Any) -> bool:
    """Can Pro steer this unit at all? Not when it is read only, steered by the supplier, or lacks the entities (or the sign of the set point) its kind needs, and not when something holds it back
    (``UnitExt.blok``, a sign that is wrong or not certain, or no mode to charge and discharge with). The confirmation by the user is a separate check."""
    return not getattr(ext, "blok", "") and kan_schrijven(ext)


def kan_schrijven(ext: Any) -> bool:
    """Is everything there to write to this unit? Also true for a unit that is held back: that one is only handed back."""
    if ext is None or ext.leverancier or ext.soort == profielen.KIND_READONLY or ext.schrijfwijze == "geen":
        return False
    c = ext.ctl
    if profielen.stopknop(ext):
        return bool(c.get("ctl_stop") and c.get("ctl_work_mode") and ext_device(ext))  # without its button Pro could not stop it
    if ext.schrijfwijze == "dienst":
        return bool(ext.diensten.get("stop") and (ext.diensten.get("charge") or ext.diensten.get("discharge")))
    if profielen.rust_via_maxima(ext) and not all(c.get(r) for r in ("ctl_work_mode", "ctl_limit_charge_w", "ctl_limit_discharge_w")):
        return False  # without the maxima it cannot be put at rest
    if not c.get("ctl_work_mode") and _van_profiel(ext, "stand_nodig"):
        return False  # Sessy: the set point does nothing without its Power Strategy
    if ext.schrijfwijze == "ocean":
        return bool(c.get("ctl_opdracht") and c.get("ctl_setpoint_w"))
    if ext.schrijfwijze == "instelpunt":
        return bool(c.get("ctl_setpoint_w")) and (bool(c.get("ctl_direction")) or ext.teken_instelpunt in (profielen.SIGN_CHARGE_PLUS, profielen.SIGN_CHARGE_MINUS))
    if ext.schrijfwijze == "geforceerd":
        return bool(c.get("ctl_action")) and bool(c.get("ctl_power_w") or (c.get("ctl_charge_w") and c.get("ctl_discharge_w")))
    if ext.schrijfwijze == "werkmodus":
        return bool(c.get("ctl_work_mode"))
    return False


def why_not(ext: Any) -> str:
    """The reason a unit cannot be steered, for the screen (empty when it can)."""
    if ext is None:
        return "geen_besturing"
    if ext.leverancier:
        return "leverancier"
    if ext.soort == profielen.KIND_READONLY or ext.schrijfwijze == "geen":
        return "alleen_uitlezen"
    if getattr(ext, "blok", ""):
        return ext.blok
    if ext.schrijfwijze == "instelpunt" and not ext.ctl.get("ctl_setpoint_w"):
        return "instelpunt_ontbreekt"
    if ext.schrijfwijze == "instelpunt" and not ext.ctl.get("ctl_direction") and ext.teken_instelpunt not in (profielen.SIGN_CHARGE_PLUS, profielen.SIGN_CHARGE_MINUS):
        return "teken_onbekend"
    return "" if can_steer(ext) else "entiteiten_ontbreken"


BESTURING_WEG = ("entiteiten_uit", "entiteiten_ontbreken", "instelpunt_ontbreekt")  # the codes that mean: the control itself is gone, nobody chose this


def not_steered_reason(unit: Any, *, switch_on: bool, confirmed: bool, off: list[str] | None = None, dubbel: bool = False, alleen: bool = False) -> str:
    """(21-12-2026) Why Pro does not steer this unit although Steer is on, as a code the screens, the report and the messages put in plain words:
    ``entiteiten_uit`` (the control entities are switched off in the integration), ``entiteiten_ontbreken``, ``instelpunt_ontbreekt``, ``teken_onbekend``, ``alleen_uitlezen``, ``leverancier``,
    ``teken_verkeerd``, ``teken_twijfel``, ``stand_ontbreekt`` (``UnitExt.blok``), ``teken_verkeerd_plus``, ``vermogen_verkeerd``, ``vermogen_verkeerd_plus``, ``vermogen_ontbreekt`` (the same), ``stuurgetal_dubbel`` (another battery hangs on the same control: Pro steers that one), ``niet_alleen`` (a PowerOcean next to another battery: Pro steers it only when it is the only one),
    ``niet_bevestigd`` (a battery Pro found: not confirmed for this device yet, Shadow was kept) or ``schakelaar_uit`` (the steer switch of this unit is off). Empty when nothing is in the way."""
    ext = getattr(unit, "ext", None)
    if ext is not None:
        why = why_not(ext)
    else:
        why = "" if (getattr(unit, "ctl_mode", None) and getattr(unit, "ctl_action", None) and getattr(unit, "ctl_charge_w", None) and getattr(unit, "ctl_discharge_w", None)) else "entiteiten_ontbreken"
    if why in ("entiteiten_ontbreken", "instelpunt_ontbreekt") and off:
        return "entiteiten_uit"
    if why:
        return why
    if not confirmed:
        return "niet_bevestigd"
    if dubbel:
        return "stuurgetal_dubbel"
    if alleen:
        return "niet_alleen"
    return "" if switch_on else "schakelaar_uit"


def _van_profiel(ext: Any, naam: str) -> Any:
    """A property only of a battery Pro recognised itself (not of one the user added with its entities)."""
    return profielen.eigenschap(ext, naam) if ext is not None and profielen.by_key(ext.profiel) is not None else None


STUUR_ROLES = ("ctl_setpoint_w", *PHASE_ROLES, "ctl_power_w", "ctl_charge_w", "ctl_discharge_w", "ctl_action")


def stuurgetallen(ent: dict[str, Any], schrijfwijze: str) -> set[str]:
    """The controls that carry the command to a battery (``ent``: role -> entity id). Two batteries that share one of them would each get the command of the other."""
    rollen = {"instelpunt": STUUR_ROLES[:3], "geforceerd": STUUR_ROLES[3:], "werkmodus": ("ctl_work_mode",)}.get(schrijfwijze, ())
    return {str(ent[r]) for r in rollen if ent.get(r)}


def stuurgetallen_van(unit: Any) -> set[str]:
    """The same for a unit of the engine; a Marstek of Pro's own kind has no ``ext``."""
    ext = getattr(unit, "ext", None)
    if ext is not None:
        return stuurgetallen(ext.ctl, ext.schrijfwijze)
    return {str(e) for e in (getattr(unit, f, None) for f in ("ctl_action", "ctl_charge_w", "ctl_discharge_w")) if e}


def eigen_woorden(ext: Any) -> bool:
    """Has this battery its own words for a forced action, and a mode of its own to give it back (Fox ESS, the EMS mode of GoodWe)?"""
    return bool(ext is not None and ext.schrijfwijze == "geforceerd" and "terug" in (profielen.eigenschap(ext, "opties") or {}))


def actie_woord(ext: Any, waarde: Any, options: list[str] | tuple[str, ...]) -> str:
    """What the action control says: "charge", "discharge" or "stop" (at rest or giving back) for a battery with its own words, else the text itself."""
    w = str(waarde if waarde is not None else "").strip().lower()
    if eigen_woorden(ext):
        for what in ("charge", "discharge", "stop", "terug"):
            if (o := pick_option(ext, what, options)) is not None and o.strip().lower() == w:
                return "stop" if what == "terug" else what
    return w


def pick_option(ext: Any, what: str, options: list[str] | tuple[str, ...]) -> str | None:
    """The option of a select entity for ``what`` (charge, discharge, stop, self, sturen, los): the text the profile knows when the entity offers it (also ignoring case), else what the entity offers that says
    what is meant. Never a text the entity does not offer."""
    opts = [str(o) for o in options or ()]
    prof = profielen.by_key(ext.profiel)
    soort = profielen.van_platform(ext)  # added by the user, but Pro knows the integration: for holding and giving back its own words come first (Fox ESS: Disable is not holding)
    if soort is not None and what in ("stop", "terug") and "terug" in soort.opties:
        for want in (soort.opties[what], soort.opties_oud.get(what)):
            if want in opts:
                return want
    for want in ((ext.opties or {}).get(what), prof.opties_oud.get(what) if prof is not None else None):
        if not want:
            continue
        for o in opts:
            if o == want:
                return o
        for o in opts:
            if o.strip().lower() == want.strip().lower():
                return o
    own = (ext.opties or {}).get(what) if prof is None else None
    if own:  # a device the user added keeps the text of the day it was added: the text the same profile has in the other version of the integration counts too, unless the set point would work the other way round
        for p in profielen.PROFILES:
            pair = (p.opties.get(what), p.opties_oud.get(what))
            if own in pair and (p.teken_instelpunt is None or p.teken_instelpunt == ext.teken_instelpunt):
                for o in opts:
                    if o in pair:
                        return o
    if soort is not None and soort.opties.get(what) in opts:
        return soort.opties[what]
    if what in ("sturen", "los", "terug"):
        return None  # only what the profile knows: a mode that hands control over is never guessed
    return profielen.propose_options(opts).get(what)


def mag_weg(ext: Any, state: StateGetter) -> set[str]:
    """The controls that may be unavailable while the battery is simply there: Homevolt has its action only in local mode and its power only while it charges or discharges."""
    if ext is not None and ext.schrijfwijze == "ocean":  # the command word can only be written: its state is "unknown" while the battery is there
        woord = ext.ctl.get("ctl_opdracht") or ""
        return {woord} if woord and state(woord) not in (None, "unavailable") else set()
    if profielen.stopknop(ext):  # the state of a button is the moment it was pressed: "unknown" until the first time, so only "unavailable" says it is gone
        knop = ext.ctl.get("ctl_stop") or ""
        return {knop} if knop and state(knop) not in (None, "unavailable") else set()
    if ext is None or not profielen.eigenschap(ext, "stand_eerst"):
        return set()
    stand, actie, getal = (ext.ctl.get(r) or "" for r in ("ctl_work_mode", "ctl_action", "ctl_power_w"))
    if stand:
        return {actie, getal} - {""} if state(stand) in ("on", "off") else set()
    return {getal} - {""} if state(actie) not in (None, "", "unknown", "unavailable") else set()


STAAT = object()  # compare with the state of the entity


class _Ctx:
    def __init__(self, ext: Any, state: StateGetter, attrs: AttrGetter | None, now: float, memo: Memo | None, key: str, why: str) -> None:
        self.ext, self.state, self.attrs, self.now, self.memo, self.key, self.why = ext, state, attrs, now, memo, key, why
        self.out: list[Write] = []
        self.nope: dict[str, Any] | None = None  # (1.1.2) the number cannot take what Pro wants: nothing is written, this says why (see ``number``)

    def options(self, eid: str) -> list[str]:
        try:
            return list((self.attrs(eid) or {}).get("options") or []) if self.attrs else []
        except (AttributeError, TypeError):
            return []

    def select(self, role: str, what: str) -> None:
        """Make the select of this role show the option for ``what`` (only when it does not now)."""
        eid = self.ext.ctl.get(role)
        if not eid:
            return
        if eid.startswith("switch."):  # a control mode that is a switch: on hands control to Pro
            if what == "sturen" and self.state(eid) != "on":
                self.out.append(Write(eid, "switch", "turn_on", {}, self.why))
            return
        opt = pick_option(self.ext, what, self.options(eid))
        if opt is not None and self.state(eid) != opt:
            self.out.append(Write(eid, "select", "select_option", {"option": opt}, self.why))

    def number(self, role: str, watts: float, cur: Any = STAAT, alleen_kijken: bool = False) -> None:
        """Write a power in W to the number of this role (in kW when its unit says so), cut to its own limits, only when it differs enough from its state now (``cur``: from this value instead; None = always).
        ``alleen_kijken``: write nothing, only see whether the number can take it (``nope``)."""
        eid = self.ext.ctl.get(role)
        if not eid:
            return
        a = (self.attrs(eid) or {}) if self.attrs else {}
        unit = str(a.get("unit_of_measurement") or "").lower()
        per = 1000.0 if unit == "kw" else ((self.ext.eenheid_besturing_w or 1.0) if unit == "" else 1.0)  # the unit of the number itself decides; with no unit the profile says (Fox ESS: kW)
        val = watts / per
        lo, hi = num(a.get("min")), num(a.get("max"))
        if (val < 0 and lo is not None and lo >= 0) or (val > 0 and hi is not None and hi <= 0):  # the number has no range for the sign Pro needs (no negative value where one is needed): nothing is written, it is told
            self.nope = {"unit": self.key, "entiteit": eid, "min": lo, "max": hi, "gewenst": round(val, 3), "eenheid": unit or "W"}
            return
        if alleen_kijken:
            return
        if lo is not None:
            val = max(val, lo)  # a value beyond a limit of the right sign stays cut to it, as before
        if hi is not None:
            val = min(val, hi)
        val = round(val, 3) if per != 1.0 else round(val)
        cur = num(self.state(eid) if cur is STAAT else cur)
        stap = float(profielen.eigenschap(self.ext, "schrijf_stap_w") or 0.0)
        if stap:  # GoodWe: only in its own steps, and only when the wish is a whole step away
            if cur is None or abs(cur - val) * per >= stap:
                self.out.append(Write(eid, "number", "set_value", {"value": round(val * per / stap) * stap / per}, self.why))
            return
        threshold = 0.0 if watts == 0 else WRITE_DIFF_W  # a power of 0 is always written when the number is not 0 yet
        if cur is None or abs(cur - val) * per > threshold:
            self.out.append(Write(eid, "number", "set_value", {"value": val}, self.why))


def _too_soon(ext: Any, memo: Memo | None, now: float, action: str) -> bool:
    """Pace: not faster than ``min_interval_s``. A stop always goes through."""
    if memo is None or action == "stop" or not memo.ts:
        return False
    gap = min_interval_s(ext, memo)
    return gap is not None and now - memo.ts < gap


def writes(key: str, ext: Any, action: str, power_w: float, state: StateGetter, attrs: AttrGetter | None = None, now: float = 0.0, memo: Memo | None = None) -> list[Write]:
    return writes_en_nope(key, ext, action, power_w, state, attrs, now, memo)[0]


def writes_en_nope(key: str, ext: Any, action: str, power_w: float, state: StateGetter, attrs: AttrGetter | None = None, now: float = 0.0, memo: Memo | None = None) -> tuple[list[Write], dict[str, Any] | None]:
    """The writes that take one unit to (action, power). ``memo``: given only while Pro really steers (shadow shows what Pro would write, without the pace); it is only READ here: the caller notes what was written with ``Memo.commit`` once the writes were really sent. Empty when the unit cannot be steered."""
    if ext.schrijfwijze == "ocean":  # its own sequence, one step per round (``powerocean.stap``); "eigen": hand it back to its own mode
        return (_ocean(key, ext, action, power_w, state, now, memo) if can_steer(ext) and action in ("stop", "charge", "discharge", "eigen") else []), None
    if not can_steer(ext) or action not in ("stop", "charge", "discharge"):
        return [], None
    why = f"{key}: {action} {int(power_w)} W"
    p = 0.0 if action == "stop" else abs(float(power_w))
    ctx = _Ctx(ext, state, attrs, now, memo, key, why)
    if ext.schrijfwijze == "dienst":
        out = _action_writes(key, ext, action, p, now, memo, why, state)
    elif _too_soon(ext, memo, now, action) and not _mode_changes(ext, ctx, action):
        out = []
    elif ext.schrijfwijze == "instelpunt":
        out = _regelpunt(ctx, action, p) if profielen.rust_via_maxima(ext) else _setpoint(ctx, action, p)
    elif ext.schrijfwijze == "geforceerd":
        out = _forced(ctx, action, p)
    elif ext.schrijfwijze == "werkmodus":
        out = _workmode(ctx, action, p, memo, now)
    else:
        out = []
    if ctx.nope is not None:  # something cannot be written: not a half step either (no mode change without the power)
        return [], {**ctx.nope, "actie": action}
    return out, None  # the memo is not changed here: Memo.commit is called after the writes were sent


def _ocean(key: str, ext: Any, action: str, power_w: float, state: StateGetter, now: float, memo: Memo | None) -> list[Write]:
    wil = None if action == "eigen" else abs(float(power_w)) * (1 if action == "charge" else -1 if action == "discharge" else 0)
    po = {} if memo is None else memo.po  # shadow keeps nothing: it shows the first step
    if memo is not None and wil and memo.grens_w is not None:
        wil = min(wil, memo.grens_w[0]) if wil > 0 else max(wil, -memo.grens_w[1])
    why = f"{key}: {action} {int(power_w)} W"
    return [Write(ext.ctl[rol], "number", "set_value", {"value": w}, why) for rol, w in powerocean.stap(po, ext, wil, state, now)]


def _mode_changes(ext: Any, ctx: _Ctx, action: str) -> bool:
    """A change of direction is never held back by the pace (the battery would work against the wish): the action or direction select differs from what is wanted."""
    if profielen.rust_via_maxima(ext):
        return ctx.memo is not None and (_onaf(ctx) or ctx.memo.action not in ("", action))
    if ext.schrijfwijze == "geforceerd":
        eid = ext.ctl.get("ctl_action")
        opt = pick_option(ext, action, ctx.options(eid)) if eid else None
        if action != "stop" and profielen.eigenschap(ext, "stand_eerst") and (
                (str(ext.ctl.get("ctl_work_mode") or "").startswith("switch.") and ctx.state(ext.ctl["ctl_work_mode"]) != "on") or not num(ctx.state(ext.ctl.get("ctl_power_w") or ""))):
            return True  # not taken over completely yet: the next step does not wait for the pace
        return bool(eid and opt is not None and ctx.state(eid) != opt and action != "stop")
    if ext.schrijfwijze == "instelpunt" and ext.ctl.get("ctl_direction") and action != "stop":
        eid = ext.ctl["ctl_direction"]
        opt = pick_option(ext, action, ctx.options(eid))
        return opt is not None and ctx.state(eid) != opt
    if ext.schrijfwijze == "instelpunt" and action != "stop":  # (1.2.1) one signed number: the direction is what Pro wrote last
        return ctx.memo is not None and ctx.memo.action not in ("", action)
    return False


def _setpoint(ctx: _Ctx, action: str, p: float) -> list[Write]:
    ext = ctx.ext
    if _van_profiel(ext, "stand_nodig") and pick_option(ext, "sturen", ctx.options(ext.ctl["ctl_work_mode"])) is None:
        return []  # no half step: without that mode the set point does nothing
    ctx.select("ctl_work_mode", "sturen")  # hand control to Pro (the option the profile knows); also at stop: while Pro steers, the control mode stays on
    if ext.ctl.get("ctl_direction"):  # the set point is a power; the direction is a select of its own
        if action != "stop":
            ctx.select("ctl_direction", action)
        ctx.number("ctl_setpoint_w", p)
        return ctx.out
    plus_charge = ext.teken_instelpunt == profielen.SIGN_CHARGE_PLUS
    signed = 0.0 if action == "stop" else (p if (action == "charge") == plus_charge else -p)
    phases = [r for r in ("ctl_setpoint_w", *PHASE_ROLES) if ext.ctl.get(r)]
    for r in phases:  # one set point per phase: each its share
        ctx.number(r, signed / len(phases))
    return ctx.out


def _onaf(ctx: _Ctx) -> bool:
    """The battery is not (or no longer) fully taken over: its control point is not Pro's, or Pro did not send its maxima, or not its target after the control point."""
    c, g = ctx.ext.ctl, ctx.memo.geschreven if ctx.memo is not None else {}
    punt, doel = c["ctl_work_mode"], c["ctl_setpoint_w"]
    return (ctx.state(punt) != pick_option(ctx.ext, "sturen", ctx.options(punt)) or any(c[r] not in g for r in ("ctl_limit_charge_w", "ctl_limit_discharge_w", "ctl_setpoint_w"))
            or (punt in g and g[doel][1] <= g[punt][1]))


def _regelpunt(ctx: _Ctx, action: str, p: float) -> list[Write]:
    """EcoFlow STREAM. A target of 0 W is no rest (with solar left over it charges at full power): rest is both maxima on 0. A negative target is the LEAST it discharges, so the maximum of the
    direction gets the wanted power as well. A maximum that was written as 0 blocks. The order is therefore: the maximum of the wanted direction, the other one on 0, the control point, then the target; a target from before
    the control point is ignored, so it follows in a later step, when the control point stands. As long as EcoFlow regulates itself the maxima read 0 without blocking: at every take-over they are written, whatever they show.
    Without a memo (Shadow): everything in its order."""
    ext, m, now, c = ctx.ext, ctx.memo, ctx.now, ctx.ext.ctl
    g = {} if m is None else m.geschreven
    punt, doel = c["ctl_work_mode"], c["ctl_setpoint_w"]
    opt = pick_option(ext, "sturen", ctx.options(punt))
    if opt is None:
        return []  # no half step: without its control point nothing Pro sets here counts
    plus = action == "charge"
    eerst, dan = ("ctl_limit_charge_w", "ctl_limit_discharge_w") if plus else ("ctl_limit_discharge_w", "ctl_limit_charge_w")
    top = num(((ctx.attrs(c[eerst]) if ctx.attrs else None) or {}).get("max"))
    if top is not None and top > 0 and str((ctx.attrs(c[eerst]) or {}).get("unit_of_measurement") or "").lower() != "kw":
        p = min(p, top)  # the target is never above the maximum
    signed = 0.0 if action == "stop" else (p if plus == (ext.teken_instelpunt == profielen.SIGN_CHARGE_PLUS) else -p)
    ctx.number("ctl_setpoint_w", signed, alleen_kijken=True)
    if ctx.nope is not None:
        return []
    staat, sinds = ctx.state(punt) == opt, now - g[punt][1] if punt in g else None
    opnieuw = STOP_OPNIEUW_S if action == "stop" else OPNIEUW_S
    if sinds is not None and m.action == action and c[eerst] in g and c[dan] in g and (sinds < REGELPUNT_WACHT_S or (not staat and sinds < opnieuw)):
        return []  # the control point is on its way
    over = not staat and (sinds is None or sinds >= opnieuw)  # take over (again)

    def nu(eid: str) -> Any:
        """What the control stands on as far as Pro knows; None = not known, so it is written."""
        if over or (m is not None and eid not in g):
            return None
        return g[eid][0] if eid in g and now - g[eid][1] < opnieuw else ctx.state(eid)

    ctx.number(eerst, p, nu(c[eerst]))
    ctx.number(dan, 0.0, nu(c[dan]))
    if over:
        ctx.out.append(Write(punt, "select", "select_option", {"option": opt}, ctx.why))
    if m is None:
        ctx.number("ctl_setpoint_w", signed, nu(doel))
    elif staat and (sinds is None or sinds >= REGELPUNT_WACHT_S):
        ctx.number("ctl_setpoint_w", signed, None if doel not in g or (punt in g and g[doel][1] <= g[punt][1]) else nu(doel))
    return ctx.out


def teruggeven(key: str, ext: Any, state: StateGetter, attrs: AttrGetter | None = None, bewaard: "dict[str, str] | None" = None) -> list[Write]:
    """Hand an EcoFlow STREAM back: the target on 0, the maxima on what they were (``bewaard``), then the control point on none. A kept maximum of 0 says nothing (that is what they read while EcoFlow
    regulates) and would block when it is written: then the highest the number can take. The maxima are always written: a 0 of Pro cannot be told from that reading."""
    ctx, c, oud = _Ctx(ext, state, attrs, 0.0, None, key, f"{key}: release"), ext.ctl, bewaard or {}
    er = lambda e: state(e) not in (None, "", "unknown", "unavailable")  # noqa: E731
    if er(c["ctl_setpoint_w"]):
        ctx.number("ctl_setpoint_w", 0.0, None)
    for e in (c["ctl_limit_charge_w"], c["ctl_limit_discharge_w"]):
        was, top = num(oud.get(e)), num(((attrs(e) if attrs else None) or {}).get("max"))
        v = was if was is not None and was > 0 and (top is None or was <= top) else top
        if v is not None and er(e):
            ctx.out.append(Write(e, "number", "set_value", {"value": int(v) if v == int(v) else v}, ctx.why))
    los = pick_option(ext, "los", ctx.options(c["ctl_work_mode"]))
    if los is not None and er(c["ctl_work_mode"]) and state(c["ctl_work_mode"]) != los:
        ctx.out.append(Write(c["ctl_work_mode"], "select", "select_option", {"option": los}, ctx.why))
    return ctx.out


def instelpunten(ext: Any) -> list[str]:
    """The set point entities of a unit (one, or one per phase)."""
    return [ext.ctl[r] for r in ("ctl_setpoint_w", *PHASE_ROLES) if ext.ctl.get(r)]


def _stand_eerst(ctx: _Ctx, action: str, p: float) -> list[Write]:
    """Homevolt. Its action only exists while local mode is on, so that comes first and the rest follows in the next round. Its power only exists while it charges or discharges, and 0 W means
    "no limit": the action first, then the power, never 0. Holding still is the action idle alone. Without a memo (Shadow): everything in its order."""
    c = ctx.ext.ctl
    ctx.select("ctl_work_mode", "sturen")
    if ctx.memo is not None and (ctx.out or ctx.state(c["ctl_action"]) in (None, "", "unknown", "unavailable")):
        return ctx.out
    ctx.select("ctl_action", action)
    if action != "stop":
        ctx.number("ctl_power_w", max(p, 1.0), STAAT if num(ctx.state(c.get("ctl_power_w") or "")) else None)
    return ctx.out


def _forced(ctx: _Ctx, action: str, p: float) -> list[Write]:
    ext = ctx.ext
    if profielen.eigenschap(ext, "stand_eerst") and ext.ctl.get("ctl_power_w"):
        return _stand_eerst(ctx, action, p)
    ctx.select("ctl_work_mode", "sturen")  # also at stop (rest, holding)
    c = ext.ctl
    if c.get("ctl_power_w"):
        if action != "stop" or not profielen.eigenschap(ext, "schrijf_stap_w"):  # GoodWe holds by its mode alone: the power stays as it is, one write less
            ctx.number("ctl_power_w", p if action != "stop" else 0.0)
    else:
        if action == "charge":
            ctx.number("ctl_charge_w", p)
        elif action == "discharge":
            ctx.number("ctl_discharge_w", p)
        else:
            ctx.number("ctl_charge_w", 0.0)
            ctx.number("ctl_discharge_w", 0.0)
    ctx.select("ctl_action", action)
    return ctx.out


def _workmode(ctx: _Ctx, action: str, p: float, memo: Memo | None, now: float) -> list[Write]:  # (read only: the memo is noted by Memo.commit after sending)
    """Work mode and limits: the mode only per quarter (a change of mode is slow), the limits with it; a stop is a hold and always goes through."""
    ext = ctx.ext
    what = {"charge": "charge", "discharge": "discharge", "stop": "stop"}[action]
    if memo is not None and action != "stop" and memo.mode_ts and now - memo.mode_ts < (min_interval_s(ext, memo) or 0.0) and memo.action == action:
        return []
    ctx.select("ctl_work_mode", what)
    if action == "charge":
        ctx.number("ctl_limit_charge_w", p)
    elif action == "discharge":
        ctx.number("ctl_limit_discharge_w", p)
    return ctx.out


SOC_BODEM, SOC_LAAG = 5, 10  # %: the integration refuses a level under the first; the second when nothing is known
STIL_WEER_S = 120.0  # after this long a battery that still charges or discharges while Pro stopped it gets its stop again (two rounds, four polls)
KNOP_MAX_W = 10800.0  # the highest power the actions take


def soc_doel(action: str, memo: Memo | None) -> int:
    """The level at which the battery stops by itself: discharging the lowest, charging the highest one of the user. Never under what the integration accepts."""
    laag = max(SOC_BODEM, math.ceil(SOC_LAAG if memo is None or memo.soc_laag is None else memo.soc_laag))
    if action == "discharge":
        return min(laag, 100)
    return min(100, max(laag, math.floor(100 if memo is None or memo.soc_hoog is None else memo.soc_hoog)))


def _knop_writes(ext: Any, action: str, p: float, now: float, memo: Memo | None, state: StateGetter | None, why: str) -> list[Write]:
    """Indevolt: charge and discharge are actions with a power and a level, stop is a button. A command does not end by itself, so it is only sent again when it changes, or when
    the battery shows for a while that it does something else."""
    kant = str((state(getattr(ext, "power_richting", None)) if state is not None and getattr(ext, "power_richting", None) else None) or "").strip().lower()
    if action == "stop":
        if memo is not None and memo.ts and memo.action == "stop" and not (kant in ("charging", "discharging") and now - memo.ts >= STIL_WEER_S):
            return []
        return [Write(ext.ctl["ctl_stop"], *profielen.KNOP.split(".", 1), {}, why)]
    svc = ext.diensten.get(action)
    if not svc or svc not in ACTION_SERVICES:
        return []
    doel = soc_doel(action, memo)
    if memo is not None and memo.ts and memo.action == action:
        oud = now - memo.ts
        volgt = kant == {"charge": "charging", "discharge": "discharging"}[action]
        if oud < (min_interval_s(ext, memo) or 0.0) or (abs(memo.power_w - p) <= WRITE_DIFF_W and memo.soc_doel == doel and (volgt or not kant or oud < DURATION_MIN * 60 * REFRESH_FRACTION)):
            return []
    return [Write(f"device:{ext_device(ext)}", *svc.split(".", 1), {"power": int(round(min(max(p, 0.0), KNOP_MAX_W))), "target_soc": doel}, why)]


def _action_writes(key: str, ext: Any, action: str, p: float, now: float, memo: Memo | None, why: str, state: StateGetter | None = None) -> list[Write]:
    """An action of the integration with the device: forced charge or discharge for ``DURATION_MIN`` minutes with the power; stop is its own action. Repeated after part of the duration, and when the power changes."""
    dev = f"device:{ext_device(ext)}"
    if profielen.stopknop(ext):
        return _knop_writes(ext, action, p, now, memo, state, why)
    svc = ext.diensten.get(action)
    if not svc or svc not in ACTION_SERVICES:
        return []
    dom, name = svc.split(".", 1)
    if svc == profielen.PASSIVE_SERVICE:  # one action for charge, discharge and rest (0 W); negative = charge; repeated before it runs out, also at rest
        if memo is not None and memo.ts and memo.action == action and (now - memo.ts < (min_interval_s(ext, memo) or 0.0) or (abs(memo.power_w - p) <= WRITE_DIFF_W and now - memo.ts < PASSIVE_WEER_S)):
            return []
        return [Write(dev, dom, name, {"power": int(round(-p if action == "charge" else p)), "duration": PASSIVE_S}, why)]
    if memo is not None:
        if action == "stop":
            if memo.action == "stop" and memo.ts:
                return []  # already stopped by Pro: do not repeat the action
        elif memo.action == action and abs(memo.power_w - p) <= WRITE_DIFF_W and memo.ts and now - memo.ts < DURATION_MIN * 60 * REFRESH_FRACTION:
            return []
        elif memo.ts and now - memo.ts < (min_interval_s(ext, memo) or 0.0) and memo.action == action:
            return []
    data: dict[str, Any] = {} if action == "stop" else {"duration": DURATION_MIN, "power": int(round(p))}
    return [Write(dev, dom, name, data, why)]


def ext_device(ext: Any) -> str:
    return str(getattr(ext, "device_id", "") or ext.extra.get("device_id", ""))


def release_writes(key: str, ext: Any, state: StateGetter, attrs: AttrGetter | None = None) -> list[Write]:
    """Stop Pro's own running command when it hands the unit back: power to 0, a forced action to stop. The mode and the limits are NOT touched: what the user
    had is put back from what was kept before the first write (``herstel.py``); without that they stay as they are. An integration action hands back by its own stop; a timed power command (``PASSIVE_SERVICE``) gets none."""
    if not kan_schrijven(ext):  # a unit that is held back (``blok``) is handed back all the same
        return []
    why = f"{key}: release"
    ctx = _Ctx(ext, state, attrs, 0.0, None, key, why)
    if ext.schrijfwijze == "ocean":  # the command word on its own mode; nothing else of this battery is ever put back
        return [Write(ext.ctl["ctl_opdracht"], "number", "set_value", {"value": powerocean.EIGEN}, why)]
    if profielen.stopknop(ext):  # always: its command would go on until the level is reached
        return [Write(ext.ctl["ctl_stop"], *profielen.KNOP.split(".", 1), {}, why)]
    if ext.schrijfwijze == "dienst":
        svc = ext.diensten.get("stop")
        if svc == profielen.PASSIVE_SERVICE:  # no mode is chosen here: what the user had is put back from what was kept (``herstel.py``); without that the command ends by itself after PASSIVE_S
            return []
        return [Write(f"device:{ext_device(ext)}", *svc.split(".", 1), {}, why)] if svc in ACTION_SERVICES else []
    if profielen.rust_via_maxima(ext):
        return teruggeven(key, ext, state, attrs)
    if ext.schrijfwijze == "instelpunt":
        for r in ("ctl_setpoint_w", *PHASE_ROLES):
            ctx.number(r, 0.0)
    elif ext.schrijfwijze == "geforceerd":
        eid = ext.ctl.get("ctl_action")
        terug = eigen_woorden(ext) and pick_option(ext, "terug", ctx.options(eid)) is not None
        stand_eerst = bool(profielen.eigenschap(ext, "stand_eerst"))  # Homevolt: 0 W would mean "no limit", and the action only exists while local mode is on
        for r in () if stand_eerst or (terug and profielen.eigenschap(ext, "schrijf_stap_w")) else ("ctl_power_w", "ctl_charge_w", "ctl_discharge_w"):
            ctx.number(r, 0.0)
        if not stand_eerst or state(eid) not in (None, "", "unknown", "unavailable"):
            ctx.select("ctl_action", "terug" if terug else "stop")  # giving back is not holding still: the battery regulates itself again
        mode = ext.ctl.get("ctl_work_mode") or ""
        if mode.startswith("switch.") and state(mode) == "on":  # nothing kept: the switch goes off, the battery runs by itself again (what was kept wins, see herstel.py)
            ctx.out.append(Write(mode, "switch", "turn_off", {}, why))
    elif ext.schrijfwijze == "werkmodus":  # here the mode IS the command: only a mode that charges or discharges is put on stop
        eid = ext.ctl["ctl_work_mode"]
        if state(eid) in [o for what in ("charge", "discharge") if (o := pick_option(ext, what, ctx.options(eid))) is not None]:
            ctx.select("ctl_work_mode", "stop")
    return ctx.out


def pace_view(ext: Any, ronde_s: float = 5.0, gemeten_s: float | None = None) -> dict[str, Any]:
    """What the screens show of the way a unit is regulated: the kind, how fast it reacts (``bron``: "gemeten", else a design value) and how often Pro really adjusts it (``elke_s``: the control round, a quarter
    of an hour for a work mode). ``ext`` None: a Marstek over RS485 (ESPHome) or MQTT."""
    k = profielen.KINDS[profielen.KIND_SETPOINT] if ext is None else kind_of(ext)
    t = profielen.tempo(ext)
    elke = float(ronde_s) if ext is None else None if t is None else t.min_s if not t.mee else max(float(ronde_s), t.min_s)
    reactie = t.start_s if t is not None and ext.profiel == profielen.MARSTEK_TCP else k["reactie_s"]
    return {"soort": profielen.KIND_SETPOINT if ext is None else ext.soort, "reactie_s": reactie if gemeten_s is None else gemeten_s, "min_interval_s": None if t is None else t.min_s, "per_seconde": k["per_seconde"],
            "bron": k["bron"] if gemeten_s is None else "gemeten", "elke_s": elke}
