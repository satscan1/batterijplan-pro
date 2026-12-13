"""The devices the user added or chose for : Pro's own record of them, kept in Pro's own storage.

Four things live here: devices of an unknown model that the user described themselves (entities, kind of control, numbers), the choices of the user for a battery Pro found (the sign of the set point and of
the power: unknown in the profile), the addresses of batteries on an own Modbus connection (Anker), and the simulation of up to nine imitation batteries (proefbord). A simulated battery is NOT a device: it never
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
VIRTUAL = "pro_modbus"  # the prefix of the entity ids of the values read over an own Modbus connection (never a real entity)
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
    return out


class DeviceBook:
    def __init__(self) -> None:
        self.eigen: dict[str, dict[str, Any]] = {}  # id -> description of a device of an unknown model
        self.teken: dict[str, dict[str, str]] = {}  # device id -> {"teken_instelpunt", "teken_batterijvermogen"}: choices for a battery Pro found
        self.modbus: dict[str, dict[str, Any]] = {}  # id -> {"host", "poort", "profiel"}
        self.gezien: dict[str, float] = {}  # device id -> epoch seconds Pro first recognised the battery (only Anker SOLIX: it is first only read for an hour, aansturing.ANKER_MEELEZEN_S)
        self.eenheden: dict[str, dict[str, str]] = {}  # unit key (MT1 ...) -> {"naam", entities}: the batteries an installation set up by hand, in Pro's own storage (battery.units_from_book); never in the code
        self.versie: dict[str, str] = {}  # device id -> the version the user named for a found battery (display only)
        self.weg: dict[str, str] = {}  # (12-12-2026, punt 15) device id -> name: found batteries the user took away; Pro does not use them until they are added again
        self.sim: dict[str, Any] = {"aan": False, "lijst": [], "scenario": "wisselend"}  # the simulation: on or off, the profile keys of the imitation batteries, the scenario

    # ---- storage
    def to_dict(self) -> dict[str, Any]:
        return {"eigen": self.eigen, "teken": self.teken, "modbus": self.modbus, "sim": self.sim, "gezien": self.gezien, "eenheden": self.eenheden, "weg": self.weg, "versie": self.versie}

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
                b.teken[str(k)] = {f: s for f, s in v.items() if f in ("teken_instelpunt", "teken_batterijvermogen") and s in SIGNS}
        b.versie = {str(k): v for k, v in (d.get("versie") or {}).items() if v in batteries.VERSIES}
        for k, v in (d.get("modbus") or {}).items():
            if isinstance(v, dict) and _ID.match(str(k)) and _HOST.match(str(v.get("host") or "")) and profielen.by_key(str(v.get("profiel"))) is not None:
                b.modbus[str(k)] = {"host": str(v["host"]), "poort": int(v.get("poort") or 502), "profiel": str(v["profiel"])}
        for k, v in (d.get("gezien") if isinstance(d.get("gezien"), dict) else {}).items():
            if isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0:
                b.gezien[str(k)] = float(v)
        for k, v in (d.get("eenheden") if isinstance(d.get("eenheden"), dict) else {}).items():
            if isinstance(v, dict) and _UNIT_KEY.match(str(k)):
                one = {f: str(v[f]) for f in UNIT_FIELDS if isinstance(v.get(f), str) and (_MONITOR_START if f == "monitor" else _ENTITY_ID).match(v[f])}
                if one.get("soc") and one.get("power"):
                    one["naam"] = str(v.get("naam") or k)[:40]
                    b.eenheden[str(k)] = one
        b.weg = {str(k): str(v)[:60] for k, v in (d.get("weg") if isinstance(d.get("weg"), dict) else {}).items() if str(k)}
        s = d.get("sim") if isinstance(d.get("sim"), dict) else {}
        b.sim = {"aan": bool(s.get("aan")), "lijst": [str(x) for x in (s.get("lijst") or []) if profielen.by_key(str(x)) is not None][:MAX_SIM],
                 "scenario": str(s.get("scenario")) if s.get("scenario") in ("ontladen", "laden", "wisselend") else "wisselend"}
        return b

    # ---- devices of an unknown model
    def add_eigen(self, data: dict[str, Any], dev_id: str | None = None) -> tuple[str | None, list[str]]:
        prof, problems = profielen.custom_profile(data)
        if prof is None:
            return None, problems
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
        return self.eigen.pop(dev_id, None) is not None

    # ---- the choices for a battery Pro found
    def set_teken(self, device_id: str, teken_instelpunt: str | None = None, teken_batterijvermogen: str | None = None) -> list[str]:
        problems = [f for f, v in (("teken_instelpunt", teken_instelpunt), ("teken_batterijvermogen", teken_batterijvermogen)) if v is not None and v not in SIGNS]
        if problems or not device_id:
            return problems or ["apparaat"]
        cur = self.teken.setdefault(str(device_id), {})
        if teken_instelpunt is not None:
            cur["teken_instelpunt"] = teken_instelpunt
        if teken_batterijvermogen is not None:
            cur["teken_batterijvermogen"] = teken_batterijvermogen
        return []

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
        out = dict(self.teken.get(device_id, {}))
        if device_id.startswith("eigen:"):
            d = self.eigen.get(device_id.split(":", 1)[1], {})
            for src, dst in (("teken_instelpunt", "teken_instelpunt"), ("teken", "teken_batterijvermogen")):
                if d.get(src) in SIGNS:
                    out.setdefault(dst, d[src])
        return out

    # ---- first recognised (Anker: the first hour only reading)
    def note_seen(self, device_id: str, now: float) -> bool:
        """Note the moment a battery was first recognised (never changed afterwards). True when this is new, so the record must be saved."""
        if not device_id or device_id in self.gezien:
            return False
        self.gezien[str(device_id)] = float(now)
        return True

    # ---- own Modbus connection
    def set_modbus(self, dev_id: str, host: str, poort: int = 502, profiel: str = "anker_solarbank_max_ac") -> list[str]:
        p = profielen.by_key(profiel)
        problems = []
        if not _ID.match(str(dev_id)):
            problems.append("id")
        if not _HOST.match(str(host or "")):
            problems.append("adres")
        if p is None or p.transport != "modbus":
            problems.append("profiel")
        if not (1 <= int(poort or 0) <= 65535):
            problems.append("poort")
        if problems:
            return problems
        self.modbus[dev_id] = {"host": str(host), "poort": int(poort), "profiel": profiel}
        return []

    def remove_modbus(self, dev_id: str) -> bool:
        return self.modbus.pop(dev_id, None) is not None

    # ---- the simulation (proefbord)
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
            f = batteries.Found(f"eigen:{k}", f"{prof.merk_label} {prof.model}", "eigen", prof.merk_label, prof.model, prof.capacity_kwh, ents, f"eigen:{k}")
            f.profiel_obj = prof  # the profile the user described (kept on the found battery: it has no key in profielen.PROFILES)
            out.append(f)
        for k, d in self.modbus.items():
            p = profielen.by_key(d["profiel"])
            if p is None:
                continue
            ents = {"soc": f"{VIRTUAL}.{k}.soc", "power": f"{VIRTUAL}.{k}.power", "energy_in": f"{VIRTUAL}.{k}.energy_in", "energy_out": f"{VIRTUAL}.{k}.energy_out", "ctl_modbus": f"{VIRTUAL}:{k}"}
            out.append(batteries.Found(f"modbus:{k}:{d['host']}:{d['poort']}", f"{p.merk_label} {p.model} (Modbus)", p.merk, p.merk_label, " ".join(x for x in (p.model, p.variant) if x), p.capacity_kwh, ents, p.key))
        return out

    def profile_of(self, found: Any) -> Any:
        return getattr(found, "profiel_obj", None)
