"""Is something else steering the battery? (no Home Assistant imports).

Pro recognises it by itself, whatever the other controller is (another regulation, an app of a maker, an automation), without any setting:

1. a command of someone else: a control of a battery Pro steers is set to charge or discharge, or to a power, by a context that is not Pro's own;
2. before Pro starts: a battery stands on a forced charge or discharge that is not Pro's own last command;
3. while Pro steers: a value Pro wrote is changed by someone else (the coordinator checks that against what it wrote).

Only real commands count: the same value written again, a stop or power 0, or only the control mode, is not "something else steers". Nor is a direction (charge or discharge) without a power beside it
(26-12-2026, GH-27): there is an integration that shows the sign of its set point as a direction and jumps to "charge" by itself as soon as the set point is 0.

Pro does not start while there was such a command in the last ``START_QUIET_S`` or a battery stands on a command of someone else. Does someone take over while Pro steers, then Pro steps out and
begins again by itself after ``RESUME_QUIET_S`` without such a command, at most once per local day; a second take-over that day stays until the user uses the switch again.
 A battery that stays on a forced charge or discharge of someone else would keep Pro out for ever. So when the user himself sets Steer off and on again, Pro may take the
batteries over (``mag``), after the same ``START_QUIET_S`` without a command of someone else. Only the switch in the hands of the user gives this right: no restart, reload, automation or quiet time does.
Every time Pro steps out it says so, and after 10 quiet minutes it asks whether it may steer again (``vraag``): Yes gives that same right, No keeps Pro away until the switch is used.
Pro remembers the last forced action it wrote itself per unit (``eigen``), so that after a hard restart its own command is not taken for someone else's.
"""
from __future__ import annotations

from typing import Any

try:  # package import (Home Assistant) or flat import (offline tests)
    from .vraag import Vraag
except ImportError:  # pragma: no cover
    from vraag import Vraag  # type: ignore[no-redef]

START_QUIET_S = 600.0  # 10 minutes without a command of someone else before Pro starts
RESUME_QUIET_S = 1800.0  # 30 quiet minutes after a take-over before Pro begins again by itself (once per day)
WORKING = ("charge", "discharge")
IDLE_TEXT = ("", "stop", "idle", "standby", "stand_by", "off", "none", "0", "0.0", "unknown", "unavailable")
POWER_ROLES = {"charge_w": "charge", "discharge_w": "discharge", "ctl_charge_w": "charge", "ctl_discharge_w": "discharge", "ctl_setpoint_w": None, "ctl_power_w": None}
ACTION_ROLES = ("action", "ctl_action", "ctl_direction")
GEEN_AFZENDER = "dienst zonder gebruiker"  # settings.door_from_context: nobody asked for it through Home Assistant (the integration reported it)


def _num(v: Any) -> float | None:
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def working(value: Any) -> bool:
    """Is this an action that lets the battery work (not a stop)?"""
    return str(value if value is not None else "").strip().lower() not in IDLE_TEXT


def role_of(ctl: dict[str, Any], entity_id: str) -> str | None:
    """The control role of an entity within the control entities of one unit (None = not a control of this unit)."""
    return next((r for r, e in ctl.items() if e == entity_id), None)


def rust_richting(ctl: dict[str, Any], entity_id: str, state: Any) -> bool:
    """(GH-27) Is this the direction of a battery whose set point asks for no power now (under 1 W, or not known)? Then the direction says nothing: it is no command, whoever changed it.
    A direction without a set point of its own keeps counting."""
    if role_of(ctl, entity_id) != "ctl_direction" or not ctl.get("ctl_setpoint_w"):
        return False
    v = _num(state(ctl["ctl_setpoint_w"]))
    return v is None or not abs(v) >= 1.0


def is_command(ctl: dict[str, Any], entity_id: str, value: Any, state: Any, woord: Any = None, stil: float = 1.0) -> bool:
    """Does this new value of a control ask the battery to charge or discharge? ``state``: entity id -> state text (to see which direction is in force). ``woord``: for a battery with its
    own words, the text of its action control as charge, discharge, stop or the text itself; ``stil``: a power under this value (in the unit of the control) is no power."""
    role = role_of(ctl, entity_id)
    if woord is not None and role in ("ctl_action", "ctl_power_w", "ctl_charge_w", "ctl_discharge_w"):
        a = woord(value if role == "ctl_action" else state(ctl["ctl_action"]))
        punt = ctl.get("ctl_power_w") or ctl.get(f"ctl_{a}_w")
        v = _num(value) if punt == entity_id else _num(state(punt)) if punt else None
        if role != "ctl_action" and punt != entity_id:
            return False  # the power of the other direction, or no action at all: it does nothing
        return working(a) and (a not in WORKING or v is None or abs(v) >= stil)
    if role in ACTION_ROLES:
        return working(value) and not rust_richting(ctl, entity_id, state)
    if role in POWER_ROLES:
        v = _num(value)
        if v is None or abs(v) < 1.0:
            return False
        action = ctl.get("action") or ctl.get("ctl_action")
        if POWER_ROLES[role] is None or not action:
            return True
        return str(state(action) or "").lower() == POWER_ROLES[role]  # the power of the other direction does nothing: no command
    return False  # the control mode, limits, a target level: no command to charge or discharge


def forced_action(ctl: dict[str, Any], state: Any, woord: Any = None, stil: float = 1.0) -> str | None:
    """The forced charge or discharge the battery stands on now (None = at rest, or this kind of control has no forced action that can be read)."""
    action = ctl.get("action") or ctl.get("ctl_action")
    if not action:
        return None
    a = str(state(action) or "").lower() if woord is None else woord(state(action))
    if a not in WORKING:
        return None
    power = ctl.get(f"{a}_w") or ctl.get(f"ctl_{a}_w") or ctl.get("ctl_power_w")
    if power and (_num(state(power)) or 0.0) < stil:
        return None
    return a


# (13-12-2026, GH-18) a change that nobody asked for through Home Assistant (no user, no automation: the integration reports a value) is often not a command at all: a poll that was still under way
# shows the value from before, a number is rounded, the battery ends a command by itself. So such a change counts only when it is not one of Pro's own recent values, and only the second time.
OWN_RECENT_S = 60.0  # about two polls of an integration
STRIKE_S = 600.0
PERSIST_S = 90.0  # a foreign value that simply stays this long is a command too (a poll that was under way has corrected itself by then)


def near(want: Any, got: Any, step: float = 0.0) -> bool:
    """Is it the same value? A number within 1, or within the step of the control (a battery rounds to its own steps)."""
    try:
        return abs(float(want) - float(got)) < max(1.0, float(step or 0.0) + 0.5)
    except (TypeError, ValueError):
        return str(want).strip().lower() == str(got).strip().lower()


class Echo:
    """What Pro itself wrote (and what stood there just before), per control entity, and the first strikes per unit. In memory only."""

    def __init__(self) -> None:
        self.recent: dict[str, list[tuple[float, Any]]] = {}
        self.strikes: dict[str, float] = {}

    def wrote(self, now: float, entity: str, value: Any, before: Any = None) -> None:
        """``before`` only at Pro's first write to this entity: later it may be the value of the other system, and that may never count as Pro's own."""
        rows = [(t, v) for t, v in self.recent.get(entity, []) if now - t < OWN_RECENT_S]
        rows += [(now, x) for x in (before, value) if x is not None]
        self.recent[entity] = rows[-40:]

    def foreign(self, now: float, unit: str, entity: str, got: Any, step: float = 0.0) -> bool:
        """A value reported without a user or an automation: is it really someone else?"""
        if any(now - t < OWN_RECENT_S and near(v, got, step) for t, v in self.recent.get(entity, [])):
            return False
        first = self.strikes.get(unit)
        if first is None or now - first >= STRIKE_S:
            self.strikes[unit] = now
            return False
        del self.strikes[unit]
        return True

    def clear(self) -> None:
        self.recent.clear()
        self.strikes.clear()


class Ander:
    """What Pro knows about a controller beside itself. Persisted: ``eigen`` (Pro's last forced action per unit), ``conflict`` and ``hervat_dag``; the last command seen is only kept in memory."""

    def __init__(self) -> None:
        self.eigen: dict[str, str | None] = {}  # unit -> the last charge or discharge Pro wrote ("charge" | "discharge"), "stop" once seen at rest; None = not Pro's any more
        self.conflict: dict[str, Any] | None = None  # a take-over while steering: {"t", "vast", "eenheden", "laatst"}
        self.hervat_dag = ""  # the local day Pro began again by itself (at most once per day)
        self.laatst: float | None = None  # the last command of someone else (this run)
        self.wat: dict[str, Any] | None = None  # what changed, for the report: {"t", "eenheid", "entiteit", "oud", "nieuw", "door"}
        self.uit = False  # the user himself set Steer off (kept): setting it on again gives the right to take over
        self.mag: set[str] = set()  # the units Pro may take over although they stand on a command of someone else (kept); used up as soon as Pro begins
        self.over: set[str] = set()  # (this run) the units of ``mag`` Pro began with and did not write to yet
        self.geerfd: set[str] = set()  # (this run) of those: what stands there is of someone else and is never put back
        self.vraag: Vraag | None = None  # (kept) Pro stepped out: what is said about it and the question whether Pro may steer again
        self.geladen: float | None = None  # when this memory was loaded: what happened before that Pro did not see
        self.oud = False  # this memory was written by a version that still counted a direction without a power

    # ---- Pro's own commands
    def eigen_commando(self, unit: str, action: Any) -> bool:
        """Pro wrote this action to the unit. Only a charge or discharge is noted on writing; that the unit is at rest is noted when it is seen (``rust``): a stop that never arrived then still leaves
        the battery on a command Pro knows as its own. True when the stored value changed (then it is saved)."""
        a = str(action).lower()
        if a not in WORKING or self.eigen.get(unit, "?") == a:
            return False
        self.eigen[unit] = a
        return True

    def rust(self, unit: str) -> None:
        """The unit is seen at rest (no forced charge or discharge): nothing of Pro stands on it any more."""
        if unit in self.eigen:
            self.eigen[unit] = "stop"

    def zaai(self, unit: str, action: str | None) -> bool:
        """The first run with this memory, for an installation that was steering: what the battery stands on now is Pro's own (nothing is known yet). Only for a unit without a record."""
        if unit in self.eigen:
            return False
        self.eigen[unit] = action or "stop"
        return True

    def vreemd_gedwongen(self, forced: dict[str, str | None]) -> list[str]:
        """The units that stand on a forced charge or discharge that is not Pro's own."""
        return sorted(k for k, a in forced.items() if a is not None and self.eigen.get(k) != a)

    # ---- someone else
    def vreemd(self, now: float, unit: str, entity: str, old: Any, new: Any) -> bool:
        """A command of someone else. True when it is the first one after a quiet period (worth a line in the log)."""
        first = self.laatst is None or now - self.laatst >= START_QUIET_S
        self.laatst = now
        if self.conflict is not None:
            self.conflict["laatst"] = now
        if first or self.wat is None:
            self.wat = {"t": int(now), "eenheid": unit, "entiteit": entity, "oud": old, "nieuw": new, "door": ""}
        return first

    def recent(self, now: float) -> bool:
        return self.laatst is not None and now - self.laatst < START_QUIET_S

    def overname(self, now: float, day: str, unit: str, entity: str, old: Any, new: Any) -> None:
        """Someone else takes over while Pro steers: Pro steps out. A second time on a day Pro already began again by itself stays until the switch is used."""
        self.laatst = now
        self.wat = {"t": int(now), "eenheid": unit, "entiteit": entity, "oud": old, "nieuw": new, "door": ""}
        prev = self.conflict or {}
        self.conflict = {"t": prev.get("t", now), "vast": bool(prev.get("vast")) or self.hervat_dag == day, "eenheden": sorted({*prev.get("eenheden", []), unit}), "laatst": now}
        self.eigen[unit] = None  # what this unit stands on now is not Pro's
        self.mag.clear()
        self.over.discard(unit)
        self.geerfd.discard(unit)
        if self.vraag is None or self.vraag.stand != "open":
            self.vraag = Vraag(now, self.vraag.naar if self.vraag is not None else ())

    def vals_alarm(self, richtingen: set[str]) -> bool:
        """(26-12-2026, GH-27) Once, for a take-over an older version kept: Pro stepped out because one of these directions changed without a user or an automation, what the integration does by itself at a set point of 0.
        That was no take-over: it goes, and Pro checks and begins as after any restart. True when it went. Not when the user answered No: that was his own choice."""
        c, w = self.conflict, self.wat
        if not self.oud or c is None or w is None or w.get("entiteit") not in richtingen or w.get("door") != GEEN_AFZENDER or c["eenheden"] != [w.get("eenheid")]:
            return False
        if self.vraag is not None and self.vraag.stand == "nee":
            return False
        self.conflict = self.wat = self.laatst = None
        self.hervat_dag, self.oud = "", False  # beginning again by itself was used up by the same false alarm
        self._vraag_dicht()
        return True

    def mag_hervatten(self, now: float, forced: dict[str, str | None]) -> bool:
        c = self.conflict
        if c is None or c.get("vast"):
            return False
        return now - max(float(c.get("laatst") or 0.0), self.laatst or 0.0) >= RESUME_QUIET_S and not self.vreemd_gedwongen(forced)

    def hervat(self, day: str) -> None:
        self.hervat_dag = day
        self.conflict = None

    def schakelaar(self, aan: bool = True, was_aan: bool = True, gebruiker: bool = False, units: Any = ()) -> None:
        """The switch is used: a fresh start after a take-over. The 10 quiet minutes before starting stay. Set off and on again by the user himself (``gebruiker``): Pro may take ``units`` over.
        A take-over that waits for the switch counts as off: after a restart the switch stands on Shadow by itself."""
        stap, self.conflict = self.conflict is not None, None
        self._vraag_dicht()
        if not aan:
            self.mag.clear()
            self.uit = self.uit or was_aan or stap if gebruiker else self.uit and not was_aan
        elif not was_aan:
            self.mag = set(units) if gebruiker and (self.uit or stap) else set()
            self.uit = False

    # ---- the question (``vraag``)
    def _vraag_dicht(self) -> None:
        if self.vraag is not None and self.vraag.stand in ("open", "nee"):
            self.vraag.stand = "dicht"

    def stil(self, now: float) -> bool:
        """After a take-over: nothing else steered for ``START_QUIET_S`` that Pro saw."""
        c = self.conflict
        return c is not None and now - max(float(c.get("laatst") or 0.0), self.laatst or 0.0) >= START_QUIET_S

    def vraag_fase(self, now: float) -> str | None:
        """What there is to say: "stop" (Pro stepped out), "vraag" (it is quiet: may Pro steer again?) or None. After a restart a question that was asked stays; a new command of someone else makes it wait again."""
        v = self.vraag
        if v is None or v.stand != "open" or self.conflict is None:
            return None
        if self.stil(now):
            v.gevraagd = True
            return "vraag"
        return "vraag" if v.gevraagd and self.geladen is not None and max(float(self.conflict.get("laatst") or 0.0), self.laatst or 0.0) <= self.geladen else "stop"

    def ja(self, units: Any) -> None:
        """Yes: the same right as the switch off and on again by the user. Right after a restart Pro still waits the 10 minutes it did not see."""
        self.schakelaar(True, False, True, units)

    def nee(self) -> None:
        """No: Pro stays away, also after the quiet time and a restart, until the user uses the switch."""
        if self.conflict is not None and self.vraag is not None:
            self.vraag.stand, self.conflict["vast"] = "nee", True

    def begin(self) -> None:
        """Pro begins to steer: the right is used up."""
        if self.vraag is not None:
            self.vraag.stand = "weer"
        self.over, self.mag, self.geerfd = set(self.mag), set(), set()

    def neem_over(self, units: set[str], forced: dict[str, str | None]) -> set[str]:
        """The units (of ``units``: steered and there) Pro takes over now with what someone else left on them: from here on that is Pro's own, so a release stops it and a restart knows it."""
        nieuw = set()
        for u in self.over & units:
            a = forced.get(u)
            if (a is not None and self.eigen.get(u) != a) or self.eigen.get(u, "") is None:
                self.eigen[u] = a or "stop"
                nieuw.add(u)
        self.geerfd |= nieuw
        return nieuw

    def geschreven(self, units: set[str]) -> None:
        self.over -= units
        self.geerfd -= units

    def klaar(self) -> None:
        self.over, self.geerfd = set(), set()

    def _nog_vreemd(self, forced: dict[str, str | None]) -> set[str]:
        """The units that stand on a command of someone else and that Pro may not take over."""
        return set(self.vreemd_gedwongen(forced)) - self.mag

    def _vrij_vanaf(self, forced: dict[str, str | None]) -> float:
        """From when Pro may start: after the quiet time. For a battery Pro takes over the time before the start of Pro does not count: Pro did not see it."""
        return max(self.laatst or 0.0, (self.geladen or 0.0) if self.vreemd_gedwongen(forced) else 0.0) + START_QUIET_S

    def blokkade(self, now: float, steering: bool, forced: dict[str, str | None]) -> str | None:
        """The reason Pro may not steer now: ``ander_stuurt`` (it passes by itself), ``ander_stuurt_vast`` (the switch has to be used) or None."""
        if self.conflict is not None:
            return "ander_stuurt_vast" if self.conflict.get("vast") else "ander_stuurt"
        if not steering and (now < self._vrij_vanaf(forced) or self._nog_vreemd(forced)):
            return "ander_stuurt"
        return None

    def uitleg(self, now: float, forced: dict[str, str | None], staat: dict[str, str | None]) -> dict[str, Any] | None:
        """What the screens say with a blockade: per battery the forced action of someone else it stands on (``staat``: read with the words of its brand), whether the switch has to go off and on (``schakel``),
        from when Pro begins when it only waits (``begint``), and where the question stands (``vraag``: "straks" = Pro asks once it is quiet, "open", "nee" or None)."""
        if self.blokkade(now, False, forced) is None:
            return None
        c, vreemd = self.conflict, set(self.vreemd_gedwongen(forced))
        raak = vreemd | set(c["eenheden"] if c else ()) | ({self.wat["eenheid"]} if self.wat and self.recent(now) else set())
        schakel = bool(self._nog_vreemd(forced))
        if schakel or (c and c.get("vast")):
            begint = None
        else:
            begint = int(self._vrij_vanaf(forced) if c is None else max(float(c.get("laatst") or 0.0), self.laatst or 0.0) + RESUME_QUIET_S)
        vraag = "nee" if c and self.vraag is not None and self.vraag.stand == "nee" else {"stop": "straks", "vraag": "open"}.get(self.vraag_fase(now) or "")
        return {"batterijen": [{"id": k, "staat": a} for k in sorted(raak) if (a := forced.get(k) if k in vreemd else staat.get(k))], "schakel": schakel, "begint": begint, "vraag": vraag}

    def view(self) -> dict[str, Any] | None:
        """For the report: what changed last, whether it stays, and from when Pro may begin again by itself."""
        if self.wat is None:
            return None
        c = self.conflict
        return {**self.wat, "uitgestapt": c is not None, "vast": bool(c and c.get("vast")),
                "weer_vanaf": None if c is None or c.get("vast") else int(float(c.get("laatst") or 0.0) + RESUME_QUIET_S)}

    # ---- storage (only what has to survive a restart; written only when it changes)
    def to_dict(self) -> dict[str, Any]:
        c = None if self.conflict is None else {k: self.conflict[k] for k in ("t", "vast", "eenheden", "laatst")}
        return {"eigen": dict(self.eigen), "conflict": c, "hervat_dag": self.hervat_dag, "wat": self.wat if self.conflict is not None else None, "uit": self.uit, "mag": sorted(self.mag),
                "vraag": None if self.vraag is None else self.vraag.to_dict(), "richting": 1}

    def stored_key(self) -> tuple[Any, ...]:
        """What makes a new write worthwhile: the own actions, the take-over and the day. Not the time of the last command of someone else."""
        c = self.conflict
        return (tuple(sorted(self.eigen.items(), key=lambda x: x[0])), None if c is None else (c["t"], c["vast"], tuple(c["eenheden"])), self.hervat_dag, self.uit, tuple(sorted(self.mag)), None if self.vraag is None else self.vraag.sleutel())

    @classmethod
    def from_dict(cls, d: dict[str, Any] | None, now: float | None = None) -> "Ander":
        """``now``: the moment of loading. The quiet time of a stored take-over counts again from here: what happened while Pro was not running is not known."""
        a = cls()
        a.geladen = now
        if not isinstance(d, dict):
            return a
        a.oud = not d.get("richting")
        a.uit = d.get("uit") is True
        a.mag = {str(x) for x in d["mag"]} if isinstance(d.get("mag"), list) else set()
        if isinstance(d.get("eigen"), dict):
            a.eigen = {str(k): (None if v is None else str(v)) for k, v in d["eigen"].items()}
        c = d.get("conflict")
        if isinstance(c, dict) and c.get("t") is not None:
            a.conflict = {"t": float(c["t"]), "vast": bool(c.get("vast")), "eenheden": [str(x) for x in c.get("eenheden") or []], "laatst": float(c.get("laatst") or c["t"])}
            if now is not None:
                a.conflict["laatst"] = max(a.conflict["laatst"], float(now))
            a.laatst = a.conflict["laatst"]
        a.vraag = Vraag.from_dict(d.get("vraag"))
        if a.conflict is None:
            a._vraag_dicht()
        a.hervat_dag = str(d.get("hervat_dag") or "")
        if isinstance(d.get("wat"), dict):
            a.wat = dict(d["wat"])
        return a
