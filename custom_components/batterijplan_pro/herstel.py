"""What the user had on a battery before Pro wrote to it, and putting exactly that back (no Home Assistant imports, HACS review).

Right before the first write to a unit Pro reads every control it may overwrite and keeps the raw state texts (``Book.saved``, stored by the coordinator so it survives a restart).
When Pro hands the unit back those values are written again and then forgotten. Nothing kept: mode and limits are not touched, only Pro's own running command is stopped
(``executor.release_commands``). A kept value is never replaced by a later reading.
"""
from __future__ import annotations

from typing import Any, Callable

try:  # package import (Home Assistant) or flat import (offline tests)
    from . import aansturing, executor, profielen
except ImportError:  # pragma: no cover
    import aansturing  # type: ignore[no-redef]
    import executor  # type: ignore[no-redef]
    import profielen  # type: ignore[no-redef]

# the controls Pro may overwrite, per kind of control (an integration action has no state to read, except the work mode that a timed power command changes: see ``_timed``)
ROLES: dict[str, tuple[str, ...]] = {
    "instelpunt": ("ctl_work_mode", "ctl_direction", "ctl_setpoint_w"),
    "geforceerd": ("ctl_work_mode", "ctl_power_w", "ctl_charge_w", "ctl_discharge_w", "ctl_action"),
    "werkmodus": ("ctl_work_mode", "ctl_limit_charge_w", "ctl_limit_discharge_w"),
}
ROLES_MAXIMA = ("ctl_work_mode", "ctl_setpoint_w", "ctl_limit_charge_w", "ctl_limit_discharge_w")  # a battery that rests by its maxima (``Profile.rust_via_maxima``)
MARSTEK_ROLES = ("mode", "action", "charge_w", "discharge_w")
MODE_ROLES = ("mode", "ctl_work_mode")
ACTION_ROLES = ("action", "ctl_action")
BAD = (None, "", "unknown", "unavailable")
StateGetter = Callable[[str], "str | None"]


def _timed(ext: Any) -> bool:
    """Steered by a power command for a number of seconds that changes the work mode of the battery itself (14-12-2026): that mode is kept and put back."""
    return ext is not None and ext.schrijfwijze == "dienst" and ext.diensten.get("stop") == profielen.PASSIVE_SERVICE


def _stand(ext: Any) -> bool:
    """Only the work mode is kept, and it is always written back, whatever it shows now: the command of Pro changes it by itself."""
    return _timed(ext) or _hub(ext) or profielen.stopknop(ext)  # Indevolt: its stop puts the battery in the mode of Pro too


def _hub(ext: Any) -> bool:
    """(1.0.9) A battery whose every power command switches the work mode by itself: only the work mode is kept (never a set point), and it is always written after the 0 W."""
    return ext is not None and ext.profiel == profielen.HUB_KEY


# the mode the timed command puts the battery in: never kept (Pro cannot tell its own from another one, and it ends by itself)
TIMED_MODE = "passive"


def controls(ctl: dict[str, Any], ext: Any) -> dict[str, str]:
    """entity id -> role of every control of this unit Pro may overwrite (``ext``: a battery of another brand than Marstek, else ``ctl`` of the control map)."""
    src, roles = (ext.ctl, ("ctl_work_mode",) if _stand(ext) else ROLES_MAXIMA if profielen.rust_via_maxima(ext) else ROLES.get(ext.schrijfwijze, ())) if ext is not None else (ctl, MARSTEK_ROLES)
    return {str(src[r]): r for r in roles if src.get(r) and str(src[r]).split(".", 1)[0] in ("number", "select", "switch")}


def read(ctl: dict[str, Any], ext: Any, state: StateGetter, attrs: Any, eigen: str | None, geerfd: bool = False) -> dict[str, str]:
    """The values to keep. Left out: what cannot be read, and what already shows Pro's own control (after a crash): the work mode "Pro steers" of the profile with its set point and
    command, and a charge or discharge Pro's record says it wrote itself. ``geerfd``: the user let Pro take the battery over from someone else; the command that stands on it is
    not what the user had and never comes back: only a work mode that is no command itself, and the limits, are kept."""
    found = controls(ctl, ext)
    out = {eid: str(state(eid)) for eid in found if state(eid) not in BAD}
    by_role = {r: e for e, r in found.items()}
    if _timed(ext):
        return {e: v for e, v in out.items() if v.strip().lower() != TIMED_MODE}
    if ext is not None and (mode := by_role.get("ctl_work_mode")) and mode in out:
        sturen = aansturing.pick_option(ext, "sturen", list(((attrs(mode) if attrs else None) or {}).get("options") or []))
        if sturen is not None and out[mode] == sturen:
            return {}
        if profielen.eigenschap(ext, "stand_eerst"):  # Homevolt: without local mode there is no action and no power to keep; with it on Pro cannot tell its own command from another one
            return {} if out[mode] == "on" else {mode: out[mode]}
    if geerfd:
        out = {e: v for e, v in out.items() if found[e] in MODE_ROLES or found[e].startswith("ctl_limit_")}
        if ext is not None and mode in out:
            opties = list(((attrs(mode) if attrs else None) or {}).get("options") or [])
            eigen_stand = {(ext.opties or {}).get("sturen")} if mode.startswith("switch.") else {aansturing.pick_option(ext, w, opties) for w in ("charge", "discharge")} if ext.schrijfwijze == "werkmodus" else set()
            if out[mode] in eigen_stand:
                del out[mode]
        return out
    if ext is not None and profielen.eigenschap(ext, "stand_nodig"):  # Sessy: in another mode the set point is what the battery regulates itself, not something the user chose
        out = {e: v for e, v in out.items() if found[e] != "ctl_setpoint_w"}
    if ext is not None and profielen.eigenschap(ext, "stand_eerst") and out.get(by_role.get("ctl_action", "")) not in (aansturing.pick_option(ext, w, _opties(attrs, by_role.get("ctl_action", ""))) for w in ("charge", "discharge")):
        out = {e: v for e, v in out.items() if found[e] != "ctl_power_w"}  # at rest its power means nothing
    action = by_role.get("action") or by_role.get("ctl_action")
    woord = _woord(ext, action, out.get(action, ""), attrs) if action else ""
    if eigen in ("charge", "discharge") and action and woord == eigen:
        out = {e: v for e, v in out.items() if found[e] in MODE_ROLES}
    elif action and woord == "charge" and aansturing.eigen_woorden(ext) and ext.ctl.get("ctl_charge_w") and not _num(state(ext.ctl["ctl_charge_w"])):
        out = {e: v for e, v in out.items() if found[e] in MODE_ROLES}  # Fox ESS: forced charging with 0 kW is how Pro holds it still, not what the user had
    return out


def _opties(attrs: Any, eid: str) -> list[str]:
    return list(((attrs(eid) if attrs and eid else None) or {}).get("options") or [])


def _woord(ext: Any, action: str, waarde: str, attrs: Any) -> str:
    """The text of the action control as charge, discharge or stop, also for a battery with its own words."""
    if not aansturing.eigen_woorden(ext):
        return waarde.lower()
    return aansturing.actie_woord(ext, waarde, list(((attrs(action) if attrs else None) or {}).get("options") or []))


def _num(v: Any) -> float | None:
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _differs(eid: str, now: Any, kept: str) -> bool:
    if eid.startswith("number."):
        a, b = _num(now), _num(kept)
        return a is None or b is None or abs(a - b) > 1e-6
    return now != kept


class Book:
    """``saved``: unit -> {entity id: raw state}. ``skip``: units of an installation that already steered before this existed. For a Marstek of Pro's own kind nothing is read until it
    was handed back once. Another brand is read at the first command after the update: what the old version left is better than a battery that stays idle."""

    def __init__(self) -> None:
        self.saved: dict[str, dict[str, str]] = {}
        self.skip: set[str] = set()
        self.proef: set[str] = set()  # units Pro wrote to for its check (zelfcontrole.py) and that are not handed back yet: also after a crash they are
        self._proef_vast: set[str] = set()  # ... as it is stored

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> "Book":
        b = cls()
        d = data or {}
        b.saved = {str(u): {str(e): str(v) for e, v in vals.items()} for u, vals in (d.get("bewaard") or {}).items() if isinstance(vals, dict) and vals}
        b.skip = {str(u) for u in d.get("overslaan") or ()}
        b.proef = {str(u) for u in d.get("proef") or ()}
        b._proef_vast = set(b.proef)
        return b

    def to_dict(self) -> dict[str, Any]:
        self._proef_vast = set(self.proef)
        return {"bewaard": {u: dict(v) for u, v in self.saved.items()}, "overslaan": sorted(self.skip), **({"proef": sorted(self.proef)} if self.proef else {})}

    def proef_nieuw(self) -> bool:
        """Is there something about a check that is not stored yet?"""
        return self.proef != self._proef_vast

    def capture(self, units: set[str], control: dict[str, dict[str, Any]], ext: dict[str, Any], state: StateGetter, attrs: Any, eigen: dict[str, Any], geerfd: Any = ()) -> bool:
        """Keep the values of the units Pro is about to write to for the first time. True when something was added."""
        new = False
        for u in sorted(units - set(self.saved) - {x for x in self.skip if ext.get(x) is None}):
            if u not in control:
                continue
            vals = read(control[u], ext.get(u), state, attrs, eigen.get(u), u in geerfd)
            if u in self.skip:  # after the update: the old version handed a work-mode battery back with both limits on 0; that is not the user's and is not kept
                roles = controls(control[u], ext.get(u))
                vals = {e: v for e, v in vals.items() if not (roles[e].startswith("ctl_limit_") and _num(v) == 0)}
            if vals:
                self.saved[u], new = vals, True
        return new

    def drop(self, units: set[str]) -> None:
        for u in units:
            self.saved.pop(u, None)

    def commands(self, stop: list[Any], units: set[str], control: dict[str, dict[str, Any]], ext: dict[str, Any], state: StateGetter, attrs: Any) -> list[Any]:
        """The writes of a hand-back: the kept values, and for a control without a kept value the stop of Pro's own command (``stop``). Order: a command that was at rest first,
        then the powers, then the direction or a command that was running, the work mode last."""
        out: list[tuple[str, int, Any]] = []
        covered: set[str] = set()  # controls that are back already or get their kept value written: no stop for those
        for u in sorted(units & set(self.saved)):
            roles = controls(control.get(u) or {}, ext.get(u))
            if profielen.rust_via_maxima(ext.get(u)):  # its own order and values: the kept maxima only count when they say something
                out += [(u, 1, executor.Command(w.entity_id, w.domain, w.service, w.data, w.why, u)) for w in aansturing.teruggeven(u, ext[u], state, attrs, self.saved[u])]
                covered |= set(roles)
                continue
            for eid, kept in self.saved[u].items():
                role = roles.get(eid)
                volgt = role == "ctl_power_w" and bool(profielen.eigenschap(ext[u], "stand_eerst")) if ext.get(u) is not None else False  # this power only exists once the action runs again: after it
                if role is None or (state(eid) in BAD and not volgt):
                    continue
                if not _differs(eid, state(eid), kept) and not _stand(ext.get(u)):  # a timed command: the integration reads the mode only every 5th poll (about 5 minutes), so the mode shown can still be the old one: always written
                    covered.add(eid)
                    continue
                a = (attrs(eid) if attrs else None) or {}
                if eid.startswith("number."):
                    v = _num(kept)
                    if v is None:
                        continue
                    lo, hi = _num(a.get("min")), _num(a.get("max"))
                    v = v if lo is None else max(v, lo)
                    v = v if hi is None else min(v, hi)
                    cmd = executor.Command(eid, "number", "set_value", {"value": int(v) if v == int(v) else v}, f"{u}: restore", u)
                    rank = 3 if volgt else 1
                elif eid.startswith("switch."):
                    cmd = executor.Command(eid, "switch", "turn_on" if kept == "on" else "turn_off", {}, f"{u}: restore", u)
                    rank = 3
                else:
                    if a.get("options") and kept not in a["options"]:
                        continue  # the battery no longer offers this option
                    cmd = executor.Command(eid, "select", "select_option", {"option": kept}, f"{u}: restore", u)
                    rank = 3 if role in MODE_ROLES else (0 if role in ACTION_ROLES and _woord(ext.get(u), eid, kept, attrs) not in ("charge", "discharge") else 2)
                out.append((u, rank, cmd))
                covered.add(eid)
        out += [(c.unit, 1, c) for c in stop if c.entity_id not in covered]  # nothing kept, or what was kept can no longer be written
        return [c for _u, _r, c in sorted(out, key=lambda x: (x[0], x[1]))]

    def done(self, units: set[str], cmds: list[Any], sent: list[Any], state: StateGetter) -> None:
        """Forget what is back: written, or already so. A value of an entity that cannot be reached, or whose write failed, stays and is written later."""
        planned, ok = {c.entity_id for c in cmds}, {c.entity_id for c in sent}
        for u in units:
            self.skip.discard(u)
            left = {e: v for e, v in self.saved.get(u, {}).items() if state(e) in BAD or (e in planned and e not in ok)}
            if left:
                self.saved[u] = left
            else:
                self.saved.pop(u, None)
