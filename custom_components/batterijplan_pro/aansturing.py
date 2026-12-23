"""What Pro writes to a battery of another brand than Marstek, per kind of control .

``writes`` turns what the executor wants of one unit (stop, charge or discharge, in W) into plain writes ``Write(entity_id, domain, service, data, why)``; ``executor.commands`` wraps them in its
own ``Command``. Marstek never comes here: it keeps ``executor.commands`` as it was (test_marstek_ongewijzigd.py).

Kind 1 (set point): a work mode that hands control to Pro (when the brand has one), a direction select when the brand has one (then the set point is a power, never negative), else ONE signed number
(the sign by ``teken_instelpunt``). Kind 2 (forced charge or discharge): a mode that hands control to Pro (when there is one), the power number(s), then the action select. Kind 3 (work mode and limits):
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
    from . import profielen
except ImportError:  # pragma: no cover
    import profielen  # type: ignore[no-redef]

WRITE_DIFF_W = 20.0  # a power is only rewritten when it differs by more than this (as for Marstek; 25-11-2026, voorstel 23: was 25)
DURATION_MIN = 10  # minutes of a forced charge or discharge by an action: it ends by itself, so a lost connection hands the battery back
REFRESH_FRACTION = 0.7  # an action with a duration is repeated after this part of the duration
ACTION_SERVICES = frozenset({"huawei_solar.forcible_charge", "huawei_solar.forcible_discharge", "huawei_solar.forcible_charge_soc", "huawei_solar.forcible_discharge_soc", "huawei_solar.stop_forcible_charge", profielen.PASSIVE_SERVICE})  # the actions Pro may call 
PASSIVE_S = 300  # seconds of a forced power by the action of the Marstek integration: it ends by itself; sent again after ``PASSIVE_WEER_S``
PASSIVE_WEER_S = 180  # three rounds of a minute: together with a step of the regulator, not in between (1.2.1; was 150)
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
    """Can Pro steer this unit at all? Not when it is read only, steered by the supplier, or lacks the entities (or the sign of the set point) its kind needs. The confirmation by the user is a separate check."""
    if ext is None or ext.leverancier or ext.soort == profielen.KIND_READONLY or ext.schrijfwijze == "geen":
        return False
    c = ext.ctl
    if ext.schrijfwijze == "dienst":
        return bool(ext.diensten.get("stop") and (ext.diensten.get("charge") or ext.diensten.get("discharge")))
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
    if ext.schrijfwijze == "instelpunt" and not ext.ctl.get("ctl_setpoint_w"):
        return "instelpunt_ontbreekt"
    if ext.schrijfwijze == "instelpunt" and not ext.ctl.get("ctl_direction") and ext.teken_instelpunt not in (profielen.SIGN_CHARGE_PLUS, profielen.SIGN_CHARGE_MINUS):
        return "teken_onbekend"
    return "" if can_steer(ext) else "entiteiten_ontbreken"


def not_steered_reason(unit: Any, *, switch_on: bool, confirmed: bool, off: list[str] | None = None) -> str:
    """(21-12-2026) Why Pro does not steer this unit although Steer is on, as a code the screens, the report and the messages put in plain words:
    ``entiteiten_uit`` (the control entities are switched off in the integration), ``entiteiten_ontbreken``, ``instelpunt_ontbreekt``, ``teken_onbekend``, ``alleen_uitlezen``, ``leverancier``,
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
    return "" if switch_on else "schakelaar_uit"


def pick_option(ext: Any, what: str, options: list[str] | tuple[str, ...]) -> str | None:
    """The option of a select entity for ``what`` (charge, discharge, stop, self, sturen, los): the text the profile knows when the entity offers it (also ignoring case), else what the entity offers that says
    what is meant. Never a text the entity does not offer."""
    opts = [str(o) for o in options or ()]
    want = (ext.opties or {}).get(what)
    if want:
        for o in opts:
            if o == want:
                return o
        for o in opts:
            if o.strip().lower() == want.strip().lower():
                return o
    if what in ("sturen", "los"):
        return None  # only what the profile knows: a mode that hands control over is never guessed
    return profielen.propose_options(opts).get(what)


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

    def number(self, role: str, watts: float) -> None:
        """Write a power in W to the number of this role (in kW when its unit says so), cut to its own limits, only when it differs enough from its state now."""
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
        if lo is not None:
            val = max(val, lo)  # a value beyond a limit of the right sign stays cut to it, as before
        if hi is not None:
            val = min(val, hi)
        val = round(val, 3) if per != 1.0 else round(val)
        cur = num(self.state(eid))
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
    if not can_steer(ext) or action not in ("stop", "charge", "discharge"):
        return [], None
    why = f"{key}: {action} {int(power_w)} W"
    p = 0.0 if action == "stop" else abs(float(power_w))
    ctx = _Ctx(ext, state, attrs, now, memo, key, why)
    if ext.schrijfwijze == "dienst":
        out = _action_writes(key, ext, action, p, now, memo, why)
    elif _too_soon(ext, memo, now, action) and not _mode_changes(ext, ctx, action):
        out = []
    elif ext.schrijfwijze == "instelpunt":
        out = _setpoint(ctx, action, p)
    elif ext.schrijfwijze == "geforceerd":
        out = _forced(ctx, action, p)
    elif ext.schrijfwijze == "werkmodus":
        out = _workmode(ctx, action, p, memo, now)
    else:
        out = []
    if ctx.nope is not None:  # something cannot be written: not a half step either (no mode change without the power)
        return [], {**ctx.nope, "actie": action}
    return out, None  # the memo is not changed here: Memo.commit is called after the writes were sent


def _mode_changes(ext: Any, ctx: _Ctx, action: str) -> bool:
    """A change of direction is never held back by the pace (the battery would work against the wish): the action or direction select differs from what is wanted."""
    if ext.schrijfwijze == "geforceerd":
        eid = ext.ctl.get("ctl_action")
        opt = pick_option(ext, action, ctx.options(eid)) if eid else None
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


def _forced(ctx: _Ctx, action: str, p: float) -> list[Write]:
    ext = ctx.ext
    ctx.select("ctl_work_mode", "sturen")  # also at stop (rest, holding)
    c = ext.ctl
    if c.get("ctl_power_w"):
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


def _action_writes(key: str, ext: Any, action: str, p: float, now: float, memo: Memo | None, why: str) -> list[Write]:
    """An action of the integration with the device: forced charge or discharge for ``DURATION_MIN`` minutes with the power; stop is its own action. Repeated after part of the duration, and when the power changes."""
    dev = f"device:{ext_device(ext)}"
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
    """Stop Pro's own running command when it hands the unit back: power to 0, a forced action to stop. The mode and the limits are NOT touched : what the user
    had is put back from what was kept before the first write (``herstel.py``); without that they stay as they are. An integration action hands back by its own stop; a timed power command (``PASSIVE_SERVICE``) gets none."""
    if not can_steer(ext):
        return []
    why = f"{key}: release"
    ctx = _Ctx(ext, state, attrs, 0.0, None, key, why)
    if ext.schrijfwijze == "dienst":
        svc = ext.diensten.get("stop")
        if svc == profielen.PASSIVE_SERVICE:  # no mode is chosen here: what the user had is put back from what was kept (``herstel.py``); without that the command ends by itself after PASSIVE_S
            return []
        return [Write(f"device:{ext_device(ext)}", *svc.split(".", 1), {}, why)] if svc in ACTION_SERVICES else []
    if ext.schrijfwijze == "instelpunt":
        for r in ("ctl_setpoint_w", *PHASE_ROLES):
            ctx.number(r, 0.0)
    elif ext.schrijfwijze == "geforceerd":
        for r in ("ctl_power_w", "ctl_charge_w", "ctl_discharge_w"):
            ctx.number(r, 0.0)
        ctx.select("ctl_action", "stop")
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
