"""Simulation of imitation batteries (demo board; no Home Assistant imports).

Up to nine imitation batteries of different types from the profiles are steered by Pro's own executor and writers against a small model of a battery, to SHOW what Pro would write per kind of control:
which writes, how often (the pace of the kind), how fast the battery follows, and where the charge ends. Nothing here is real:

* an imitation battery is never a device, never a ``Found``, never in ``engine.adapter.units``, ``control_map()`` or the list of entities the actuator accepts; its entity ids start with ``sim.`` and cannot be in
  that list (a test checks it with the simulation on and off);
* this module does not import ``actuator`` and cannot send anything;
* where a profile does not know a value (capacity, power, option texts, the sign of the set point) the simulation takes an EXAMPLE value and says so (``voorbeeld``): the real unit is never given such a value.
"""
from __future__ import annotations

from typing import Any

try:  # package import (Home Assistant) or flat import (offline tests)
    from . import aansturing, executor, profielen
except ImportError:  # pragma: no cover
    import aansturing  # type: ignore[no-redef]
    import executor  # type: ignore[no-redef]
    import profielen  # type: ignore[no-redef]

MAX_SIM = 9
PREFIX = "sim."
EXAMPLE_KWH = 5.0  # capacity taken when the profile does not know it (example value)
EXAMPLE_W = 2500.0  # power taken when the profile does not know it (example value)
STEP_S = 10.0
SCENARIOS: dict[str, list[tuple[int, float]]] = {  # (seconds, total W: + charging, - discharging)
    "ontladen": [(900, -2000.0)],
    "laden": [(900, 3000.0)],
    "wisselend": [(120, 1500.0), (120, -1000.0), (120, 500.0), (120, 0.0), (120, -2500.0), (120, 800.0), (120, -300.0), (60, 0.0)],
}
GENERIC_OPTIONS = ["Stop", "Charge", "Discharge", "Self use"]  # option texts of a select the profile knows nothing of (example)


def example_fields(p: profielen.Profile) -> dict[str, bool]:
    """Which values of this imitation battery are examples because the profile does not know them."""
    return {"capaciteit": p.capacity_kwh is None, "vermogen": p.max_charge_w is None or p.max_discharge_w is None, "teken_instelpunt": p.schrijfwijze == "instelpunt" and p.teken_instelpunt is None,
            "optietekst": p.schrijfwijze in ("instelpunt", "geforceerd", "werkmodus") and not p.opties}


class _Sim:
    def __init__(self, idx: int, p: profielen.Profile) -> None:
        self.id = f"S{idx}"
        self.p = p
        self.cap = float(p.capacity_kwh or EXAMPLE_KWH)
        self.max_c = float(p.max_charge_w or EXAMPLE_W)
        self.max_d = float(p.max_discharge_w or EXAMPLE_W)
        self.soc = 50.0
        self.power = 0.0  # W, + charging
        self.target = 0.0
        self.state: dict[str, str] = {}
        self.attrs: dict[str, dict[str, Any]] = {}
        self.memo = aansturing.Memo()
        self.writes = 0
        self.first: list[list[Any]] = []
        self.control: dict[str, str | None] = {}
        self.ext: Any = None
        self.reaction = float(p.value("reaction_s") or 5.0)
        self.tempo_min_s = p.tempo_min_s if p.tempo_min_s is not None else p.kind()["tempo_min_s"]
        e = lambda role: f"{PREFIX}{self.id}.{role}"  # noqa: E731
        self.e = e
        sw = p.schrijfwijze
        opts = list(dict.fromkeys([*p.opties.values(), *GENERIC_OPTIONS])) if p.opties or sw in ("instelpunt", "geforceerd", "werkmodus") else []
        if sw == "marstek":
            self.control = {"mode": e("mode"), "action": e("action"), "charge_w": e("charge_w"), "discharge_w": e("discharge_w")}
            self.state = {self.control["mode"]: "disable", self.control["action"]: "stop", self.control["charge_w"]: "0", self.control["discharge_w"]: "0"}
            return
        ctl: dict[str, str] = {}
        if sw == "instelpunt":
            ctl["ctl_setpoint_w"] = e("setpoint")
            if "ctl_work_mode" in (p.registry.roles if p.registry else {}):
                ctl["ctl_work_mode"] = e("mode")
            if "ctl_direction" in (p.registry.roles if p.registry else {}):
                ctl["ctl_direction"] = e("direction")
            if p.rust_via_maxima:
                ctl["ctl_limit_charge_w"], ctl["ctl_limit_discharge_w"] = e("limit_c"), e("limit_d")
        elif sw == "geforceerd":
            ctl["ctl_action"] = e("action")
            roles = p.registry.roles if p.registry else {}
            if "ctl_power_w" in roles or not ("ctl_charge_w" in roles):
                ctl["ctl_power_w"] = e("power")
            else:
                ctl["ctl_charge_w"], ctl["ctl_discharge_w"] = e("charge_w"), e("discharge_w")
            if "ctl_work_mode" in roles and "ctl_power_w" in roles:
                ctl["ctl_work_mode"] = e("mode")
        elif sw == "werkmodus":
            ctl["ctl_work_mode"], ctl["ctl_limit_charge_w"], ctl["ctl_limit_discharge_w"] = e("mode"), e("limit_c"), e("limit_d")
        elif p.diensten.get("stop") == profielen.KNOP:  # two actions and a button
            ctl["ctl_work_mode"], ctl["ctl_stop"] = e("mode"), e("stop")
        for role, eid in ctl.items():
            if role in ("ctl_work_mode", "ctl_direction", "ctl_action"):
                self.attrs[eid] = {"options": opts}
                self.state[eid] = opts[-1] if opts else ""
            elif eid.startswith(PREFIX):
                self.state[eid] = "0"
                self.attrs[eid] = {"unit_of_measurement": "kW"} if p.eenheid_besturing_w == 1000.0 else {}
        self.ext = _make_ext(p, ctl, sw, self.id)


def _make_ext(p: profielen.Profile, ctl: dict[str, str], sw: str, sid: str) -> Any:
    try:
        from . import battery
    except ImportError:  # pragma: no cover
        import battery  # type: ignore[no-redef]
    soort = profielen.KIND_READONLY if sw == "ocean" else p.soort  # the write sequence of a PowerOcean is not imitated here: shown as read only
    return battery.UnitExt(profiel=p.key, soort=soort, schrijfwijze=sw, ctl=ctl, opties=dict(p.opties), diensten=dict(p.diensten),
                           teken_instelpunt=p.teken_instelpunt or (profielen.SIGN_CHARGE_PLUS if sw == "instelpunt" else None), eenheid_besturing_w=p.eenheid_besturing_w, leverancier=p.leverancier,
                           extra={"device_id": f"{PREFIX}{sid}"})


def _apply(sim: _Sim, cmds: list[tuple[str, str, str, dict[str, Any]]]) -> None:
    """What a write does to the imitation battery: its fake entities take the value (nothing outside this object changes)."""
    for eid, _dom, svc, data in cmds:
        if svc == "set_value":
            sim.state[eid] = str(data["value"])
        elif svc == "select_option":
            sim.state[eid] = str(data["option"])
        elif svc in ("turn_on", "turn_off"):
            sim.state[eid] = "on" if svc == "turn_on" else "off"


def _target_from_state(sim: _Sim) -> float:
    """What the imitation battery is ordered to do now, from its fake entities (+ charging)."""
    p, st = sim.p, sim.state
    num = lambda eid: float(st.get(eid) or 0)  # noqa: E731
    if p.schrijfwijze == "marstek":
        c = sim.control
        if st.get(c["mode"]) != "enable":
            return 0.0
        return num(c["charge_w"]) if st.get(c["action"]) == "charge" else -num(c["discharge_w"]) if st.get(c["action"]) == "discharge" else 0.0
    return sim.target


def run(profile_keys: list[str], scenario: str = "wisselend", house_w: float | None = None) -> dict[str, Any]:
    """Run the imitation batteries through a scenario of total power wishes; returns what the screen shows. ``profile_keys``: at most nine, in order."""
    keys = [k for k in profile_keys if profielen.by_key(k) is not None][:MAX_SIM]
    plan = SCENARIOS.get(scenario) or SCENARIOS["wisselend"]
    sims = [_Sim(i + 1, profielen.by_key(k)) for i, k in enumerate(keys)]  # type: ignore[arg-type]
    steerable = [s for s in sims if (s.p.schrijfwijze == "marstek") or (s.ext is not None and aansturing.can_steer(s.ext))]
    t = 0.0
    scale = max(1, len(steerable))  # the wishes of the scenario are per battery: with more batteries the total is larger
    for secs, total0 in plan:
        total = total0 * scale
        end = t + secs
        while t < end:
            states = [executor.UnitState(s.id, s.soc, 10.0, s.max_c, s.max_d, s.power, True, 100.0, s.cap) for s in steerable]
            cmds_by = {c.key: c for c in executor.spread(total, states, 100.0)} if states else {}
            for s in steerable:
                uc = cmds_by.get(s.id)
                if uc is None:
                    continue
                ws = _writes(s, uc.action, float(uc.power_w), t)
                if ws:
                    _apply(s, ws)
                    if s.ext is not None:
                        s.memo.commit(uc.action, float(uc.power_w), t + 1000.0)  # the imitation "send" always succeeds: note it as the engine does after a real send
                        s.memo.noteer([aansturing.Write(*w) for w in ws], t + 1000.0)
                    s.writes += len(ws)
                    for w in ws:
                        if len(s.first) < 6:
                            s.first.append([int(t), w[0].split(".", 1)[-1] if w[0].startswith(PREFIX) else w[0], w[2], w[3]])
                if s.p.schrijfwijze == "marstek":
                    s.target = _target_from_state(s)
                else:
                    s.target = (uc.power_w if uc.action == "charge" else -uc.power_w if uc.action == "discharge" else 0.0) if ws or s.writes else 0.0
            for s in sims:  # the model: the battery follows what it is ordered, with its own reaction time; the charge follows the power (lowest 10 %, highest 100 %)
                if s not in steerable:
                    continue
                k = min(1.0, STEP_S / max(s.reaction, 1.0))
                s.power += (max(-s.max_d, min(s.max_c, s.target)) - s.power) * k
                s.soc = max(10.0, min(100.0, s.soc + s.power * STEP_S / 3600.0 / 1000.0 / s.cap * 100.0))
            t += STEP_S
    rows = [_row(s, s in steerable) for s in sims]
    return {"scenario": scenario, "scenarios": list(SCENARIOS), "aantal": len(rows), "max": MAX_SIM, "batterijen": rows, "duur_s": int(t),
            "voorbeeld": True, "tekst": "simulatie: er wordt niets naar een batterij gestuurd"}


def _writes(s: _Sim, action: str, power_w: float, now: float) -> list[tuple[str, str, str, dict[str, Any]]]:
    """The writes for one imitation battery, through the same code that writes a real one (Marstek through the executor as before, the others through aansturing)."""
    if s.p.schrijfwijze == "marstek":
        it = executor.Intent("x", "plan", 0.0, [], [executor.UnitCmd(s.id, action, int(power_w), True)])
        return [(c.entity_id, c.domain, c.service, c.data) for c in executor.commands(it, {s.id: s.control}, s.state.get)]
    ws = aansturing.writes(s.id, s.ext, action, power_w, s.state.get, lambda e: s.attrs.get(e, {}), now + 1000.0, s.memo)
    return [(w.entity_id, w.domain, w.service, w.data) for w in ws]


def _row(s: _Sim, steerable: bool) -> dict[str, Any]:
    p = s.p
    why = "" if steerable else ("leverancier" if p.leverancier else (aansturing.why_not(s.ext) if s.ext is not None else "alleen_uitlezen"))
    kind = p.kind()
    return {"id": s.id, "profiel": p.key, "label": p.label(), "soort": p.soort, "schrijfwijze": p.schrijfwijze, "gestuurd": steerable, "reden_niet": why,
            "per_seconde": kind["per_seconde"], "reactie_s": p.value("reaction_s"), "min_interval_s": s.tempo_min_s,
            "capaciteit_kwh": round(s.cap, 2), "max_laden_w": round(s.max_c), "max_ontladen_w": round(s.max_d),
            "schrijfacties": s.writes, "eerste_acties": s.first, "vermogen_eind_w": round(s.power), "soc_eind": round(s.soc, 1), "voorbeeld": example_fields(p)}
