"""The devices the user added or chose for (no Home Assistant imports): Pro's own record of them, kept in Pro's own storage.

Four things live here: devices of an unknown model that the user described themselves (entities, kind of control, numbers), the choices of the user for a battery Pro found (the sign of the set point and of
the power: unknown in the profile), and the simulation of up to nine imitation batteries (demo board). A simulated battery is NOT a device: it never
becomes a ``Found`` and never reaches the adapter, the control map or the actuator (see ``simulatie.py``).
"""
from __future__ import annotations

import re
from typing import Any

try:  # package import (Home Assistant) or flat import (offline tests)
    from . import batteries, profielen
except ImportError:  # pragma: no cover
    import batteries  # type: ignore[no-redef]
    import profielen  # type: ignore[no-redef]

MAX_SIM = 9
MAX_OWN = 9
_ID = re.compile(r"^[a-z][a-z0-9_]{0,23}$")
_UNIT_KEY = re.compile(r"^MT[1-9]$")
_ENTITY_ID = re.compile(r"^[a-z_]+\.[a-z0-9_]+$")
_MONITOR_START = re.compile(r"^[a-z_]+\.[a-z0-9_]*$")  # the start of entity ids (``sensor.<start>``), not a whole entity id
UNIT_FIELDS = ("soc", "power", "cutoff", "nominal", "max_charge", "max_discharge", "ctl_mode", "ctl_action", "ctl_charge_w", "ctl_discharge_w", "measured", "temp", "energy_in", "energy_out",
               "monitor", "status", "grid_fault", "backup")  # the entity fields of a unit set up by hand (same as battery.UNIT_ENTITY_FIELDS)
_HOST = re.compile(r"^(?:\d{1,3}(?:\.\d{1,3}){3}|[A-Za-z0-9](?:[A-Za-z0-9.-]{0,62}[A-Za-z0-9])?)$")
SIGNS = (profielen.SIGN_CHARGE_PLUS, profielen.SIGN_CHARGE_MINUS)


def _keep(data: dict[str, Any]) -> dict[str, Any]:
    """The part of the description of a device that is kept: only known fields, text cut to a sensible length."""
    out: dict[str, Any] = {"merk": str(data.get("merk") or "")[:40], "model": str(data.get("model") or "")[:40], "soort": data.get("soort"),
                           "entiteiten": {str(k): str(v)[:120] for k, v in (data.get("entiteiten") or {}).items() if v},
                           "opties": {str(k): str(v)[:60] for k, v in (data.get("opties") or {}).items() if v}}
    for f in profielen.NUMERIC_FIELDS:
        if data.get(f) not in (None, "", 0, "0"):
            out[f] = data[f]
    if data.get("leverancier"):
        out["leverancier"] = True
    if data.get("teken") in SIGNS:
        out["teken"] = data["teken"]
    if data.get("teken_instelpunt") in SIGNS:
        out["teken_instelpunt"] = data["teken_instelpunt"]
        if data.get("richting_ok") == data["teken_instelpunt"]:
            out["richting_ok"] = data["richting_ok"]  # the user said that this direction is right although Pro had its doubts
    return out


class DeviceBook:
    def __init__(self) -> None:
        self.eigen: dict[str, dict[str, Any]] = {}  # id -> description of a device of an unknown model
        self.teken: dict[str, dict[str, str]] = {}  # device id -> {"teken_instelpunt", "teken_batterijvermogen"}: choices for a battery Pro found
        self.eenheden: dict[str, dict[str, str]] = {}  # unit key (MT1 ...) -> {"naam", entities}: the batteries an installation set up by hand, in Pro's own storage (battery.units_from_book); never in the code
        self.versie: dict[str, str] = {}  # device id -> the version the user named for a found battery (display only)
        self.marstek: dict[str, dict[str, Any]] = {}  # device id -> {"code", "kwh"}: what a Marstek said about its model, kept for when its sensors are away for a moment (batteries.marstek_gegevens)
        self.weg: dict[str, str] = {}  # device id -> name: found batteries the user took away; Pro does not use them until they are added again
        self.plek: list[tuple[int, str]] = []  # where a device the user added stood before Pro recognised that battery itself: (place in the list, device id). "" = a place that stays empty.
        # So every battery keeps its number (MT1 ...) and with it its settings and what Pro learned of it
        self.niet_zelfde: list[list[str]] = []  # pairs [battery through the API, battery over Modbus TCP] the user said are not the same one
        self.vragen: dict[str, dict[str, Any]] = {}  # per type of battery what was answered to "share your profile": {"tot": time} (later) or {"nooit": True}
        self.sim: dict[str, Any] = {"aan": False, "lijst": [], "scenario": "wisselend"}  # the simulation: on or off, the profile keys of the imitation batteries, the scenario

    # ---- storage
    def to_dict(self) -> dict[str, Any]:
        return {"eigen": self.eigen, "teken": self.teken, "sim": self.sim, "eenheden": self.eenheden, "weg": self.weg, "versie": self.versie, "marstek": self.marstek, "niet_zelfde": self.niet_zelfde, "vragen": self.vragen, "plek": [{"n": n, "apparaat": a} for n, a in self.plek]}

    @classmethod
    def from_dict(cls, d: Any) -> "DeviceBook":
        b = cls()
        d = d if isinstance(d, dict) else {}
        for k, v in (d.get("eigen") or {}).items():
            prof, problems = profielen.custom_profile(v) if isinstance(v, dict) else (None, ["vorm"])
            if prof is not None and _ID.match(str(k)):
                b.eigen[str(k)] = _keep(v)
        for k, v in (d.get("teken") or {}).items():
            if isinstance(v, dict):
                b.teken[str(k)] = {f: s for f, s in v.items() if f in ("teken_instelpunt", "teken_batterijvermogen", "richting_ok") and s in SIGNS}
        b.versie = {str(k): v for k, v in (d.get("versie") or {}).items() if v in batteries.VERSIES}
        for k, v in (d.get("marstek") if isinstance(d.get("marstek"), dict) else {}).items():
            if isinstance(v, dict):
                g = {**({"code": v["code"]} if v.get("code") in batteries.MODELCODES else {}), **({"kwh": float(v["kwh"])} if isinstance(v.get("kwh"), (int, float)) and 0 < v["kwh"] < 1000 else {})}
                if g:
                    b.marstek[str(k)] = g
        for k, v in (d.get("eenheden") if isinstance(d.get("eenheden"), dict) else {}).items():
            if isinstance(v, dict) and _UNIT_KEY.match(str(k)):
                one = {f: str(v[f]) for f in UNIT_FIELDS if isinstance(v.get(f), str) and (_MONITOR_START if f == "monitor" else _ENTITY_ID).match(v[f])}
                if one.get("soc") and one.get("power"):
                    one["naam"] = str(v.get("naam") or k)[:40]
                    b.eenheden[str(k)] = one
        b.weg = {str(k): str(v)[:60] for k, v in (d.get("weg") if isinstance(d.get("weg"), dict) else {}).items() if str(k)}
        b.plek = sorted((int(p["n"]), str(p.get("apparaat") or "")) for p in (d.get("plek") if isinstance(d.get("plek"), list) else []) if isinstance(p, dict) and isinstance(p.get("n"), int) and p["n"] >= 0)
        b.niet_zelfde = [[str(x), str(y)] for x, y in (p for p in (d.get("niet_zelfde") if isinstance(d.get("niet_zelfde"), list) else []) if isinstance(p, list) and len(p) == 2)]
        b.vragen = {str(k)[:100]: ({"nooit": True} if v.get("nooit") else {"tot": float(v["tot"])}) for k, v in (d.get("vragen") if isinstance(d.get("vragen"), dict) else {}).items()
                    if isinstance(v, dict) and (v.get("nooit") or isinstance(v.get("tot"), (int, float)))}
        s = d.get("sim") if isinstance(d.get("sim"), dict) else {}
        b.sim = {"aan": bool(s.get("aan")), "lijst": [str(x) for x in (s.get("lijst") or []) if profielen.by_key(str(x)) is not None][:MAX_SIM],
                 "scenario": str(s.get("scenario")) if s.get("scenario") in ("ontladen", "laden", "wisselend") else "wisselend"}
        return b

    # ---- devices of an unknown model
    def add_eigen(self, data: dict[str, Any], dev_id: str | None = None) -> tuple[str | None, list[str]]:
        prof, problems = profielen.custom_profile(data)
        if prof is None:
            return None, problems
        ents = data.get("entiteiten") or {}
        if prof.soort == profielen.KIND_FORCED and not ents.get("ctl_power_w") and bool(ents.get("ctl_charge_w")) != bool(ents.get("ctl_discharge_w")):
            return None, ["vermogen_een_kant"]  # only for a new device: one number for both is ``ctl_power_w``, else both sides are needed
        if dev_id is None:
            n = 1
            while f"eigen{n}" in self.eigen:
                n += 1
            dev_id = f"eigen{n}"
        if not _ID.match(dev_id) or (dev_id not in self.eigen and len(self.eigen) >= MAX_OWN):
            return None, ["id"]
        self.eigen[dev_id] = _keep(data)
        return dev_id, []

    def remove_eigen(self, dev_id: str) -> bool:
        if dev_id not in self.eigen:
            return False
        rij = self.rij()
        self.eigen.pop(dev_id)
        self.teken.pop(f"eigen:{dev_id}", None)  # the next device with this id starts without the answers for this one
        self._plekken([x for x in rij if x != dev_id])
        self.vergeet_paar(f"eigen:{dev_id}")
        return True

    # ---- a battery through the API next to one over Modbus TCP: "not the same one" is kept
    def andere(self, api: str, tcp: str) -> None:
        if [api, tcp] not in self.niet_zelfde:
            self.niet_zelfde.append([api, tcp])

    def vergeet_paar(self, device_id: str) -> None:
        self.niet_zelfde = [p for p in self.niet_zelfde if device_id not in p]

    # ---- a battery Pro recognises itself, in the place of the device the user added for it
    def rij(self) -> "list[str | tuple[str]]":
        """The devices the user added in their order (ids), with the batteries that took over a place: ``(device id,)``, or ``("",)`` for a place that stays empty."""
        out: list[Any] = list(self.eigen)
        for n, a in self.plek:
            out.insert(min(n, len(out)), (a,))
        return out

    def _plekken(self, rij: "list[Any]") -> None:
        self.plek = [(n, x[0]) for n, x in enumerate(rij) if isinstance(x, tuple)]

    def laat_herkennen(self, dev_id: str, apparaat: str) -> bool:
        """The device the user added goes; the battery Pro finds itself (``apparaat``, a device id) takes its place. "" = that battery has a place of its own already: this one stays empty."""
        if dev_id not in self.eigen:
            return False
        rij = [("",) if apparaat and x == (apparaat,) else (apparaat,) if x == dev_id else x for x in self.rij()]
        self.eigen.pop(dev_id)
        self.teken.pop(f"eigen:{dev_id}", None)
        self.vergeet_paar(f"eigen:{dev_id}")
        self._plekken(rij)
        return True

    # ---- the choices for a battery Pro found
    def set_teken(self, device_id: str, teken_instelpunt: str | None = None, teken_batterijvermogen: str | None = None) -> list[str]:
        problems = [f for f, v in (("teken_instelpunt", teken_instelpunt), ("teken_batterijvermogen", teken_batterijvermogen)) if v is not None and v not in SIGNS]
        if problems or not device_id:
            return problems or ["apparaat"]
        cur = self.teken.setdefault(str(device_id), {})
        if teken_instelpunt is not None:
            cur["teken_instelpunt"] = cur["richting_ok"] = teken_instelpunt  # the user answered the question about the direction
        if teken_batterijvermogen is not None:
            cur["teken_batterijvermogen"] = teken_batterijvermogen
        return []

    def richting_ok(self, device_id: str) -> bool:
        """Did the user say that the direction of the set point of this battery is right? The answer to the question goes before what was filled in with the device."""
        d = self.teken.get(device_id) or {}
        if not d.get("teken_instelpunt") and device_id.startswith("eigen:"):
            d = self.eigen.get(device_id.split(":", 1)[1]) or {}
        return bool(d.get("richting_ok")) and d.get("richting_ok") == d.get("teken_instelpunt")

    def set_versie(self, device_id: str, versie: str) -> list[str]:
        """The version of a found battery, named by the user ("" = forget)."""
        if not device_id or versie not in ("", *batteries.VERSIES):
            return ["versie" if device_id else "apparaat"]
        if versie:
            self.versie[str(device_id)] = versie
        else:
            self.versie.pop(str(device_id), None)
        return []

    def overrides(self, device_id: str) -> dict[str, str]:
        out = {f: s for f, s in self.teken.get(device_id, {}).items() if f != "richting_ok"}
        if device_id.startswith("eigen:"):
            d = self.eigen.get(device_id.split(":", 1)[1], {})
            for src, dst in (("teken_instelpunt", "teken_instelpunt"), ("teken", "teken_batterijvermogen")):
                if d.get(src) in SIGNS:
                    out.setdefault(dst, d[src])
        return out

    # ---- the simulation (demo board)
    def set_simulatie(self, aan: bool | None = None, lijst: list[str] | None = None, scenario: str | None = None) -> list[str]:
        problems = []
        if scenario is not None and scenario not in ("ontladen", "laden", "wisselend"):
            problems.append("scenario")
        if lijst is not None:
            if len(lijst) > MAX_SIM:
                problems.append("te_veel")
            if any(profielen.by_key(str(x)) is None for x in lijst):
                problems.append("profiel")
        if problems:
            return problems
        if scenario is not None:
            self.sim["scenario"] = scenario
        if aan is not None:
            self.sim["aan"] = bool(aan)
        if lijst is not None:
            self.sim["lijst"] = [str(x) for x in lijst]
        return []

    # ---- as found batteries (what the engine works with)
    def found(self) -> list[batteries.Found]:
        out: list[batteries.Found] = []
        for k, d in self.eigen.items():
            prof, _ = profielen.custom_profile({**d, "opties": d.get("opties"), })
            if prof is None:
                continue
            ents = {r: eid for r, eid in d.get("entiteiten", {}).items() if eid}
            f = batteries.Found(f"eigen:{k}", prof.label(), "eigen", prof.merk_label, prof.model, prof.capacity_kwh, ents, f"eigen:{k}")
            f.profiel_obj = prof  # the profile the user described (kept on the found battery: it has no key in profielen.PROFILES)
            out.append(f)
        return out

    def profile_of(self, found: Any) -> Any:
        return getattr(found, "profiel_obj", None)
