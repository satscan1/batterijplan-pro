"""Battery recognition per brand and type (no Home Assistant imports): which batteries are in Home Assistant, and what is known of them beforehand.

Pro looks at the entities of every device. A brand says, per role (state of charge, power, lowest level, power limits, capacity), by which end of the entity name it recognises the
entity. A device that has the state of charge and the power of a brand is a battery of that brand. The type of the battery (from the name of the device, or from what the
name says about the capacity) gives the capacity and the warranty beforehand (the table in ``warranty.py``); every other value comes from the battery's own entities, so
nothing is invented: what Pro cannot find stays "automatic" (0) in the settings.

A found battery is read and calculated along in Shadow. It is steered only after the user confirmed it : its four control
entities (the roles ``ctl_*``) are found here by name and used by the executor only then. A new brand is one more ``Brand`` in ``BRANDS``: its roles and the words of its types.

An entity is given as ``{"entity_id", "device_id", "platform", "unit", "device_class"}``; ``device`` as ``{"id", "name", "model"}``.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Callable

try:  # package import (Home Assistant) or flat import (offline tests)
    from . import profielen, warranty
except ImportError:  # pragma: no cover
    import profielen  # type: ignore[no-redef]
    import warranty  # type: ignore[no-redef]

ROLES = ("soc", "power", "cutoff", "max_charge", "max_discharge", "total", "ctl_mode", "ctl_action", "ctl_charge_w", "ctl_discharge_w", "temp", "energy_in", "energy_out")  # ctl_*: the entities that steer the battery (names only); temp: the coldest cell (read only, for learning the real power)


@dataclass(frozen=True)
class Brand:
    key: str
    label: str
    roles: dict[str, tuple[str, re.Pattern[str]]]  # role -> (entity domain, end of the object id)
    types: tuple[tuple[re.Pattern[str], str, float | None], ...] = ()  # (pattern in the text of the device, type name, nominal kWh): the first that matches counts
    alt_roles: dict[str, tuple[str, tuple[re.Pattern[str], ...]]] = field(default_factory=dict)  # role -> (entity domain, patterns on object id / unique id / original name / translation key, first pattern wins): only for a device the strict roles do not recognise
    hint: re.Pattern[str] | None = None  # text of the device (name, model, maker) or of an entity id of it that says "this is that brand": required before the alternative roles are used
    alt_platforms: tuple[str, ...] = ()  # platforms whose entities may be matched by the alternative roles


def _r(domain: str, tail: str) -> tuple[str, re.Pattern[str]]:
    return domain, re.compile(tail + "$")


def _alt(domain: str, *pats: str) -> tuple[str, tuple[re.Pattern[str], ...]]:
    return domain, tuple(re.compile(p) for p in pats)


# Marstek over ESPHome (RS485) and over MQTT is recognised by what the entity registry says (platform, original name, unique id, translation key) and not by the
# end of the entity id: the name of the device is the user's own (``marstek_m1``, ``marstek_venus_e_1``). Used only for a device the strict roles do not recognise, and only when the device says Marstek.
MARSTEK_ALT: dict[str, tuple[str, tuple[re.Pattern[str], ...]]] = {
    "soc": _alt("sensor", r"(^|_)battery_(state_of_charge|soc)$", r"(^|_)(state_of_charge|soc)$"),
    "power": _alt("sensor", r"(^|_)battery_power$", r"(^|_)combined_power$", r"(^|_)battery_combined_power$"),
    "total": _alt("sensor", r"(^|_)battery_total_energy$"),
    "cutoff": _alt("number", r"(^|_)discharging_cutoff_capacity$", r"(^|_)discharge_cutoff(_capacity)?$"),
    "max_charge": _alt("number", r"(^|_)max_charge_power$"),
    "max_discharge": _alt("number", r"(^|_)max_discharge_power$"),
    "ctl_mode": _alt("select", r"(^|_)rs485_control_mode$", r"(^|_)rs485_mode$", r"(^|_)(user_)?work_mode$", r"(^|_)control_mode$"),
    "ctl_action": _alt("select", r"(^|_)forcible_charge_discharge$", r"(^|_)forcible_(charge_)?mode$", r"(^|_)force_?(charge_discharge|mode)$", r"(^|_)charge_discharge(_mode)?$"),
    "ctl_charge_w": _alt("number", r"(^|_)forcible_charge_power$", r"(^|_)force_charge_power$", r"(^|_)set_charge_power$"),
    "ctl_discharge_w": _alt("number", r"(^|_)forcible_discharge_power$", r"(^|_)force_discharge_power$", r"(^|_)set_discharge_power$"),
    "temp": _alt("sensor", r"(^|_)min_cell_temperature$", r"(^|_)cell_temperature$"),
    "energy_in": _alt("sensor", r"(^|_)total_charging_energy$"),
    "energy_out": _alt("sensor", r"(^|_)total_discharging_energy$"),
}
MARSTEK = Brand(  # built from the Marstek profiles (profielen.py, klus G): the same roles and the same words of the types, letter for letter (test_marstek_ongewijzigd.py)
    "marstek", "Marstek Venus",
    {role: _r(domain, tail) for role, (domain, tail) in profielen.marstek_roles().items()},
    tuple((re.compile(pat), name, kwh) for pat, name, kwh in profielen.marstek_types()),  # the order of the words of the types and the capacities: the table of warranty.py
    MARSTEK_ALT, re.compile(r"marstek|venus|hm2mqtt|hame_?relay"), ("esphome", "mqtt"),
)
BRANDS: tuple[Brand, ...] = (MARSTEK,)
TYPE_MAX_W: dict[str, float] = profielen.marstek_type_max_w()  # (Venus E v3: 2500 W) highest charge and discharge power per type (W): only what is certain; used when the power-limit entity has no ``max`` attribute
_KWH_IN_NAME = re.compile(r"(?:^|_)(\d{1,2})_(\d{1,3})_?kwh(?:$|_)")


@dataclass
class Found:
    """One battery found: its device, brand, type and the entities per role (None = not found)."""

    device_id: str
    naam: str
    merk: str
    merk_label: str
    type: str | None = None  # the type recognised (e.g. "Venus E"), None = not known
    type_kwh: float | None = None  # the nominal capacity of the type or the one in the name of the device
    entities: dict[str, str | None] = field(default_factory=dict)
    profiel: str | None = None  # key of the profile (profielen.py) of a battery found in the entity registry; None for Marstek (found by the end of the entity id)
    profiel_obj: Any = field(default=None, repr=False, compare=False)  # the profile itself, for a device the user described (it has no key in profielen.PROFILES); never shown
    vermogen_bron: str | None = None  # "alt": the power entity was found by the registry words (for example ``combined_power``): its sign is then not certain and the user can turn it round

    @property
    def type_w(self) -> float | None:
        """The highest charge and discharge power of the type (None = not known)."""
        return TYPE_MAX_W.get(self.type or "")

    def as_dict(self) -> dict[str, Any]:
        return {"device_id": self.device_id, "naam": self.naam, "merk": self.merk, "merk_label": self.merk_label, "type": self.type, "type_kwh": self.type_kwh,
                "entiteiten": {k: v for k, v in self.entities.items() if v}, "profiel": self.profiel, "vermogen_bron": self.vermogen_bron}


def _text(*parts: Any) -> str:
    return re.sub(r"[^a-z0-9]+", "_", " ".join(str(p) for p in parts if p).lower()).strip("_")


def kwh_in_name(text: str) -> float | None:
    """The capacity a device name states, e.g. ``<model>_5_12kwh_<place>`` = 5.12 kWh; only when that capacity is a known one (a table capacity)."""
    m = _KWH_IN_NAME.search(text)
    if not m:
        return None
    v = float(f"{m.group(1)}.{m.group(2)}")
    return v if warranty.model_of(v) is not None else None


def recognise(brand: Brand, text: str) -> tuple[str | None, float | None]:
    """(type, nominal kWh) of a battery of this brand from the text of its device; the capacity the name states wins over the one of the type."""
    named = kwh_in_name(text)
    for pat, name, kwh in brand.types:
        if pat.search(text):
            return name, named if named is not None else kwh
    return None, named


def find(entities: list[dict[str, Any]], devices: dict[str, dict[str, Any]], usable: Callable[[str], bool], brands: tuple[Brand, ...] = BRANDS) -> list[Found]:
    """The batteries found, in a fixed order (by the entity of the state of charge). Per device and brand: every role takes the entity that has a usable state, else the first by name;
    a device is a battery when it has both a state of charge and a power. ``usable``: has this entity a number now?"""
    per_dev: dict[str, list[dict[str, Any]]] = {}
    for e in entities:
        if e.get("device_id"):
            per_dev.setdefault(str(e["device_id"]), []).append(e)
    out: list[Found] = []
    for dev_id, ents in per_dev.items():
        dev = devices.get(dev_id) or {}
        for b in brands:
            got: dict[str, str | None] = {}
            for role, (domain, tail) in b.roles.items():
                cands = sorted(e["entity_id"] for e in ents if str(e["entity_id"]).startswith(domain + ".") and tail.search(str(e["entity_id"]).split(".", 1)[1]))
                got[role] = next((c for c in cands if usable(c)), cands[0] if cands else None)
            vb = None
            if not (got.get("soc") and got.get("power")):
                alt = _find_alt(b, ents, dev, usable)
                if alt is None:
                    continue
                got, vb = alt
            name = str(dev.get("name_by_user") or dev.get("name") or got["soc"])
            typ, kwh = recognise(b, _text(dev.get("model"), dev.get("name_by_user"), dev.get("name"), got["soc"]))
            out.append(Found(dev_id, name, b.key, b.label, typ, kwh, got, vermogen_bron=vb))
    return sorted(out, key=lambda f: f.entities["soc"] or "")


def _words(e: dict[str, Any]) -> list[str]:
    """What the entity registry says of an entity, as words: the end of the entity id, the unique id, the original name and the translation key."""
    return [w for w in (norm(str(e.get("entity_id") or "").split(".", 1)[-1]), norm(e.get("unique_id")), norm(e.get("original_name")), norm(e.get("translation_key"))) if w]


def _find_alt(b: Brand, ents: list[dict[str, Any]], dev: dict[str, Any], usable: Callable[[str], bool]) -> "tuple[dict[str, str | None], str | None] | None":
    """The entities of a device by the registry words of the brand (``Brand.alt_roles``), for a device the strict end-of-id roles do not recognise. The device must say the brand (name, model, maker or
    an entity id), only entities of the allowed platforms count, and every role takes the first pattern that has a hit (a hit with a number now first). None when it has no state of charge and no power."""
    if not b.alt_roles or b.hint is None:
        return None
    text = _text(dev.get("name_by_user"), dev.get("name"), dev.get("model"), dev.get("manufacturer"), *[str(e.get("entity_id")).split(".", 1)[-1] for e in ents])
    if not b.hint.search(text):
        return None
    pool = [e for e in ents if not b.alt_platforms or e.get("platform") in b.alt_platforms]
    got: dict[str, str | None] = {r: None for r in b.roles}
    which: dict[str, int] = {}
    for role, (domain, pats) in b.alt_roles.items():
        for i, pat in enumerate(pats):
            cands = sorted(str(e["entity_id"]) for e in pool if str(e["entity_id"]).startswith(domain + ".") and any(pat.search(w) for w in _words(e)))
            if cands:
                got[role] = next((c for c in cands if usable(c)), cands[0])
                which[role] = i
                break
    if not (got.get("soc") and got.get("power")):
        return None
    return got, ("alt" if which.get("power", 0) > 0 else None)  # the first power pattern (``battery_power``) has the Marstek sign; a ``combined_power`` is not sure


def unit_for(f: Found, all_units: Any, by_device: dict[str, Any]) -> Any:
    """The unit of Pro that is this found battery, or None: by device id; else by an entity they share (a battery set up by hand has no device id); else by the place in the name of the unit
    (``MT1 <place>``): the entities of a unit set up by hand are not always the ones found, but the place is in the name of both (21-11-2026). Display only."""
    if f.device_id in by_device:
        return by_device[f.device_id]
    mine = {str(v) for v in f.entities.values() if v}
    for u in all_units:
        if mine & {x for x in (u.soc, u.power, u.ctl_mode, u.ctl_action, u.max_charge, u.max_discharge) if x}:
            return u
    words = _text(f.naam, f.entities.get("soc")).split("_")
    hits = [u for u in all_units if str(u.name).split(" ")[-1].lower() in words]
    return hits[0] if len(hits) == 1 else None


def display_profile(f: Found) -> tuple[Any, str]:
    """(profile, how it was found) for the screens, nothing else: "automatisch" (recognised by itself), "eigen" (described by the user), "ingesteld" (an own Modbus link) or ("", None).
    A Marstek battery is recognised by its entities whatever the device is called; its model comes from the type words of the name, else from the capacity the name states (``<model>_5_12kwh_<place>`` =
    5.12 kWh = the first Marstek profile with that capacity), else it stays a Marstek of unknown model. Upper or lower case and extra words in the name do not matter (``_text``). This never changes
    how a battery is steered (``spec_from_found`` has its own rules, checked by test_marstek_ongewijzigd.py)."""
    if getattr(f, "profiel_obj", None) is not None:
        return f.profiel_obj, "eigen"
    if f.profiel:
        return profielen.by_key(f.profiel), ("ingesteld" if str(f.device_id).startswith("modbus:") else "automatisch")
    if f.merk == "marstek":
        inv = {v: k for k, v in profielen.MARSTEK_TYPE_NAMES.items()}
        p = profielen.by_key(inv.get(f.type or "", ""))
        if p is None and f.type_kwh:
            p = next((m for m in profielen.MARSTEK_MODELS if m.capacity_kwh and abs(m.capacity_kwh - float(f.type_kwh)) < 0.02), None)
        if p is None:
            from dataclasses import replace
            p = replace(profielen.MARSTEK_MODELS[-1], key="marstek_onbekend", model="Venus", variant="", capacity_kwh=f.type_kwh, match="")
        return p, "automatisch"
    return None, ""


def nominal_of(found: Found, nominal_entity_kwh: float | None) -> float | None:
    """The capacity to use beforehand: what the battery itself reports (when it does), else what its type or its name says."""
    if nominal_entity_kwh is not None and nominal_entity_kwh > 0:
        return nominal_entity_kwh
    return found.type_kwh


# ---- recognition in the entity registry (brands other than Marstek) ----------------------------------------------------------------------------------------------------------------
# Not by the entity id (it depends on the name of the device) but by the platform, and per role the translation key, the end of the unique id or the original name; grouped per device.
# An entity can be given as {"entity_id", "device_id", "platform", "translation_key", "unique_id", "original_name"}.
def norm(text: Any) -> str:
    return re.sub(r"[^a-z0-9]+", "_", str(text or "").lower()).strip("_")


def role_of(reg: "profielen.Reg", ent: dict[str, Any]) -> str | None:
    """The role an entity has for a brand: the role whose LONGEST key equals the translation key, the unique id or the original name, or ends the unique id (after an underscore)."""
    eid = str(ent.get("entity_id") or "")
    domain = eid.split(".", 1)[0]
    cands = {norm(ent.get("translation_key")), norm(ent.get("unique_id")), norm(ent.get("original_name"))} - {""}
    best, found = 0, None
    for role, (doms, keys) in reg.roles.items():
        for k in keys:
            if len(k) > best and any(c == k or c.endswith("_" + k) for c in cands):
                best, found = len(k), (role, doms)
    if found is None or domain not in found[1].split("|"):
        return None  # the longest key decides, whatever the domain: "minimum_state_of_charge" of a sensor is not the "state_of_charge" of the battery
    return found[0]


def _registry_groups() -> list[tuple["profielen.Reg", list["profielen.Profile"]]]:
    groups: list[tuple[profielen.Reg, list[profielen.Profile]]] = []
    for p in profielen.PROFILES:
        if p.registry is None:
            continue
        for reg, plist in groups:
            if reg is p.registry:
                plist.append(p)
                break
        else:
            groups.append((p.registry, [p]))
    return groups


def find_registry(entities: list[dict[str, Any]], devices: dict[str, dict[str, Any]], usable: Callable[[str], bool]) -> list[Found]:
    """The batteries of the brands that are recognised by the entity registry: per device (and per brand) the entities by role; a device counts when it has every role the brand requires.
    The profile is the one whose words fit the device (``profielen.guess``), else the first model of the brand: its capacity and limits are unknown anyway (None)."""
    out: list[Found] = []
    for reg, plist in _registry_groups():
        per_dev: dict[str, list[tuple[str, dict[str, Any]]]] = {}
        for e in entities:
            if reg.platforms and e.get("platform") not in reg.platforms:
                continue
            role = role_of(reg, e)
            if role is None:
                continue
            dev = e.get("device_id")
            if not dev:
                if not reg.zonder_apparaat:
                    continue
                dev = "_zonder_apparaat_"
            per_dev.setdefault(str(dev), []).append((role, e))
        for dev_id, items in per_dev.items():
            d = devices.get(dev_id) or {}
            if reg.device_model and not re.search(reg.device_model, str(d.get("model") or ""), re.I):
                continue
            got: dict[str, str | None] = {}
            for role in reg.roles:
                cands = sorted(str(e["entity_id"]) for r, e in items if r == role)
                got[role] = next((c for c in cands if usable(c)), cands[0] if cands else None)
            if not all(got.get(r) for r in reg.require):
                continue
            text = " ".join(str(d.get(k) or "") for k in ("model", "name_by_user", "name")) + " " + str(got.get("soc") or "")
            hit = next((p for p in plist if p.match and re.search(p.match, norm(text))), None) or next((p for p in profielen.guess_in(plist, text)), None)
            prof = hit or plist[0]
            name = str(d.get("name_by_user") or d.get("name") or got.get("soc") or prof.label())
            out.append(Found(dev_id if dev_id != "_zonder_apparaat_" else f"{prof.merk}:{got.get('soc')}", name, prof.merk, prof.merk_label, prof.model if hit is None else " ".join(x for x in (prof.model, prof.variant) if x),
                             prof.capacity_kwh, got, prof.key))
    return sorted(out, key=lambda f: f.entities.get("soc") or "")


def find_all(entities: list[dict[str, Any]], devices: dict[str, dict[str, Any]], usable: Callable[[str], bool]) -> list[Found]:
    """Every battery found: Marstek (by the end of the entity id, as always) and the other brands (by the entity registry)."""
    return sorted([*find(entities, devices, usable), *find_registry(entities, devices, usable)], key=lambda f: f.entities.get("soc") or "")
