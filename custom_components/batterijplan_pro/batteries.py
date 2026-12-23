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
from typing import Any, Callable, Iterable

try:  # package import (Home Assistant) or flat import (offline tests)
    from . import celtemp, profielen, warranty
except ImportError:  # pragma: no cover
    import celtemp  # type: ignore[no-redef]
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
# The Marstek integrations that are recognised by the entity registry (platform and key per device), whatever the language or the name of the device. No control role: what is found this way is only read.
MARSTEK_REGISTER = profielen.Reg(("marstek_modbus", "marstek", "marstek_local_api", "omnibattery"), "", False, ("soc", "power"), {
    "soc": ("sensor", ("battery_soc",)), "power": ("sensor", ("battery_power",)), "total": ("sensor", ("battery_total_energy", "battery_rated_capacity")),
    "cutoff": ("number", ("discharging_cutoff_capacity",)), "max_charge": ("number", ("max_charge_power",)), "max_discharge": ("number", ("max_discharge_power",)),
    "energy_in": ("sensor", ("total_charging_energy",)), "energy_out": ("sensor", ("total_discharging_energy",))})
# the control entities of the Marstek integrations that steer over Modbus TCP, by the keys of the entity registry (never by name): platform -> role -> (domain, key)
_TCP_POWER = {"ctl_action": ("select", "force_mode"), "ctl_charge_w": ("number", "set_charge_power"), "ctl_discharge_w": ("number", "set_discharge_power")}
TCP_CONTROL: dict[str, dict[str, tuple[str, str]]] = {
    "marstek_modbus": {"ctl_work_mode": ("switch", "rs485_control_mode"), **_TCP_POWER},
    "omnibattery": {"ctl_work_mode": ("switch", "battery_manual_mode"), **_TCP_POWER},  # it has its own control loop: the manual switch of this one battery first
}


def tcp_control(ents: list[dict[str, Any]]) -> "dict[str, str]":
    """The control entities a device of one of these integrations has: matched on the translation key or the end of the unique id."""
    out: dict[str, str] = {}
    for e in ents:
        eid = str(e.get("entity_id") or "")
        for role, (domain, key) in TCP_CONTROL.get(str(e.get("platform")), {}).items():
            if eid.startswith(domain + ".") and (norm(e.get("translation_key")) == key or norm(e.get("unique_id")).endswith("_" + key)):
                out[role] = eid
    return out


PLUS_IS_LADEN = ("marstek_local_api",)  # its source says plus = charging; of the other two the sign is not proven, so the user can turn it round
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
    nieuw: bool = False  # found only by a way that is newer than the others: it takes its unit key after the batteries that were found before, so no key moves to another battery
    sturing: str | None = None  # key of the profile that steers this battery when the way it was found has no control of its own (Marstek over Modbus TCP)
    passief: "str | None" = None  # the operating-mode select of a Marstek that can be steered with the action of its integration
    vermogen_bron: str | None = None  # "alt": the power entity was found by the registry words (for example ``combined_power``): its sign is then not certain and the user can turn it round
    via: str | None = None  # the device this one hangs under (a child device in a stack of batteries): only the master of a stack has the control entities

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
            via = [e for e in ents if e.get("platform") in MARSTEK_REGISTER.platforms and (e.get("platform") != "omnibattery" or _says(b, ents, dev))] if b.key == "marstek" else []  # that one serves many brands
            got: dict[str, str | None] = {}
            for role, (domain, tail) in b.roles.items():
                cands = sorted(e["entity_id"] for e in ents if str(e["entity_id"]).startswith(domain + ".") and tail.search(str(e["entity_id"]).split(".", 1)[1]))
                got[role] = next((c for c in cands if usable(c)), cands[0] if cands else None)
            vb, nieuw = None, False
            reg = _find_register(via, usable) if via and not (got.get("soc") and got.get("power")) else None  # what the end of the entity id found stays exactly as it was
            if reg is not None:
                nieuw = True
                vb = None if all(e.get("platform") in PLUS_IS_LADEN for e in via) else "alt"
                got = {**{r: None for r in b.roles}, **reg}
            elif not (got.get("soc") and got.get("power")):
                alt = _find_alt(b, ents, dev, usable)
                if alt is None:
                    continue
                got, vb = alt
                if not _says(b, ents, dev):  # recognised by the register names only: read only, and behind the batteries that were found before
                    got, nieuw = {r: (None if r.startswith("ctl_") else v) for r, v in got.items()}, True
            name = str(dev.get("name_by_user") or dev.get("name") or got["soc"])
            typ, kwh = recognise(b, _text(dev.get("model"), dev.get("name_by_user"), dev.get("name"), got["soc"]))
            sturing, passief = None, None
            if b.key == "marstek":  # the Marstek integration that names the released power as a choice of 800 or 2500 W, and the one whose own action can force a power
                version = next((e["entity_id"] for e in ents if str(e["entity_id"]).startswith("select.") and str(e.get("unique_id") or "").endswith("_power_version")), None)
                if version:
                    got = {**got, "max_charge": got.get("max_charge") or version, "max_discharge": got.get("max_discharge") or version}
                local = [e for e in ents if e.get("platform") == "marstek_local_api"]
                passief = next((e["entity_id"] for e in local if str(e["entity_id"]).startswith("select.") and str(e.get("unique_id") or "").endswith("_operating_mode_select")), None)
            tcp = tcp_control(ents) if b.key == "marstek" else {}
            if len(tcp) == 4 and not all(got.get(r) for r in ("ctl_mode", "ctl_action", "ctl_charge_w", "ctl_discharge_w")):
                got = {**{r: v for r, v in got.items() if not r.startswith("ctl_")}, **tcp}
                sturing, vb = profielen.MARSTEK_TCP, "alt"  # plus = charging is the default; the user can turn it round
            out.append(Found(dev_id, name, b.key, b.label, typ, kwh, got, nieuw=nieuw, vermogen_bron=vb, sturing=sturing, passief=passief))
    return sorted(out, key=lambda f: (f.nieuw, f.entities["soc"] or ""))


def _find_register(ents: list[dict[str, Any]], usable: Callable[[str], bool]) -> "dict[str, str | None] | None":
    """The entities of a device of one of the Marstek integrations, by the keys of the entity registry; None without a state of charge and a power."""
    per: dict[str, list[str]] = {}
    for e in ents:
        role = role_of(MARSTEK_REGISTER, e)
        if role:
            per.setdefault(role, []).append(str(e["entity_id"]))
    got = {r: next((c for c in sorted(per.get(r, [])) if usable(c)), min(per[r]) if r in per else None) for r in MARSTEK_REGISTER.roles}
    return got if got["soc"] and got["power"] else None


def _words(e: dict[str, Any]) -> list[str]:
    """What the entity registry says of an entity, as words: the end of the entity id, the unique id, the original name and the translation key."""
    return [w for w in (norm(str(e.get("entity_id") or "").split(".", 1)[-1]), norm(e.get("unique_id")), norm(e.get("original_name")), norm(e.get("translation_key"))) if w]


# the two control entities that together only the Marstek registers have (ESPHome and MQTT), whatever the device is called
MARSTEK_SIGNATURE = (re.compile(r"(^|_)forcible_charge_discharge$"), re.compile(r"(^|_)rs485_control_mode$"))


def _says(b: Brand, ents: list[dict[str, Any]], dev: dict[str, Any]) -> bool:
    """Does the device say the brand: its name, model, maker or an entity id?"""
    text = _text(dev.get("name_by_user"), dev.get("name"), dev.get("model"), dev.get("manufacturer"), *[str(e.get("entity_id")).split(".", 1)[-1] for e in ents])
    return bool(b.hint is not None and b.hint.search(text))


def _find_alt(b: Brand, ents: list[dict[str, Any]], dev: dict[str, Any], usable: Callable[[str], bool]) -> "tuple[dict[str, str | None], str | None] | None":
    """The entities of a device by the registry words of the brand (``Brand.alt_roles``), for a device the strict end-of-id roles do not recognise. The device must say the brand (name, model, maker or
    an entity id), only entities of the allowed platforms count, and every role takes the first pattern that has a hit (a hit with a number now first). None when it has no state of charge and no power."""
    if not b.alt_roles or b.hint is None:
        return None
    pool = [e for e in ents if not b.alt_platforms or e.get("platform") in b.alt_platforms]
    if not _says(b, ents, dev) and not (b.key == "marstek" and all(any(p.search(w) for e in pool for w in _words(e)) for p in MARSTEK_SIGNATURE)):
        return None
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


VERSIES = ("v1", "v2", "v3")  # the versions a user can name for a Venus E of 5.12 kWh: its registers do not tell them apart


def display_profile(f: Found, versie: str = "") -> tuple[Any, str]:
    """(profile, how it was found) for the screens, nothing else: "automatisch" (recognised by itself), "eigen" (described by the user), "onbekend" (the version cannot be told) or ("", None).
    A Marstek battery is recognised by its entities whatever the device is called; its model comes from the type words of the name, else from the capacity the name states (``<model>_5_12kwh_<place>`` =
    5.12 kWh), but only when ONE Marstek profile has that capacity: else the version is unknown until the user names it (``versie``, only used then), else it stays a Marstek of unknown model. Upper or lower case and extra words in the name do not matter (``_text``). This never changes
    how a battery is steered (``spec_from_found`` has its own rules, checked by test_marstek_ongewijzigd.py)."""
    if getattr(f, "profiel_obj", None) is not None:
        return f.profiel_obj, "eigen"
    if f.profiel:
        p = profielen.by_key(f.profiel)
        if p is not None and p.key == profielen.HUB_KEY and f.merk_label and f.merk_label != p.merk_label:
            from dataclasses import replace
            p = replace(p, merk_label=f.merk_label)
        return p, "automatisch"
    if f.merk == "marstek":
        inv = {v: k for k, v in profielen.MARSTEK_TYPE_NAMES.items()}
        p = profielen.by_key(inv.get(f.type or "", ""))
        from dataclasses import replace
        if p is None and f.type_kwh:
            fit = [m for m in profielen.MARSTEK_MODELS if m.capacity_kwh and abs(m.capacity_kwh - float(f.type_kwh)) < 0.02]
            if len(fit) == 1:
                p = fit[0]
            elif fit:
                if versie in VERSIES and versie_kiesbaar(f):
                    base = profielen.by_key("marstek_venus_e_v3" if versie == "v3" else "marstek_venus_e")
                    return replace(base, variant=versie), "eigen"
                models = list(dict.fromkeys(m.model for m in fit))
                return replace(fit[-1], key="marstek_versie_onbekend", model=" / ".join(models), variant="(versie onbekend)", max_charge_w=None, max_discharge_w=None, match=""), "onbekend"
        if p is None:
            p = replace(profielen.MARSTEK_MODELS[-1], key="marstek_onbekend", model="Venus", variant="", capacity_kwh=f.type_kwh, match="")
        return p, "automatisch"
    return None, ""


def alle_profielen() -> list[Any]:
    """(1.2.0) Every profile ``display_profile`` can make from the tables of Pro, by asking it: all profiles, and for a Marstek every type, every capacity and every version the user may name.
    A new model or version is in it by itself. Not in it: a device the user described and the brand a device gives itself, because those are texts of the user or the device."""
    vraag = [Found("", "", p.merk, p.merk_label, profiel=p.key) for p in profielen.PROFILES] + [Found("", "", "marstek", "Marstek", type=t) for t in profielen.MARSTEK_TYPE_NAMES.values()]
    kwh = [None, *sorted({m.capacity_kwh for m in profielen.MARSTEK_MODELS if m.capacity_kwh})]
    out = [display_profile(f)[0] for f in vraag] + [display_profile(Found("", "", "marstek", "Marstek", type_kwh=k), v)[0] for k in kwh for v in ("", *VERSIES)]
    return [p for p in out if p is not None]


def is_venus_e(prof: Any) -> bool:
    """(v1.2.0, K) Is this profile (``display_profile``) a Marstek Venus E, of any version? A Marstek of which the model is not known, a Venus C or D and a B2500 are not."""
    return prof is not None and getattr(prof, "merk", "") == "marstek" and getattr(prof, "model", "") == "Venus E"


def is_marstek_onbekend(prof: Any) -> bool:
    """Is this profile a Marstek of which the model is not known (only "Venus", no model from the name or the capacity)?"""
    return prof is not None and getattr(prof, "merk", "") == "marstek" and getattr(prof, "key", "") in ("marstek_onbekend", profielen.MARSTEK_TCP, profielen.MARSTEK_PASSIVE)


def versie_kiesbaar(f: Found) -> bool:
    """A Marstek Venus E of 5.12 kWh whose name says no version: the user may name it."""
    return f.merk == "marstek" and not f.type and not f.profiel and getattr(f, "profiel_obj", None) is None and bool(f.type_kwh) and abs(float(f.type_kwh) - 5.12) < 0.02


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


def _key_rank(keys: tuple[str, ...], ent: dict[str, Any]) -> int:
    """Which of the keys of a role an entity has: the earlier in the profile, the better (a device that has two entities for one role takes the first key)."""
    cands = {norm(ent.get("translation_key")), norm(ent.get("unique_id")), norm(ent.get("original_name"))} - {""}
    best = [i for i, k in enumerate(keys) if any(c == k or c.endswith("_" + k) for c in cands)]
    return best[0] if best else len(keys)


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
                keys = reg.roles[role][1]
                cands = [str(e["entity_id"]) for _rank, e in sorted(((_key_rank(keys, e), e) for r, e in items if r == role), key=lambda x: (x[0], str(x[1]["entity_id"])))]  # the first key of the profile first
                got[role] = next((c for c in cands if usable(c)), cands[0] if cands else None)
            if reg is profielen.HUB_REG and got.get("ctl_setpoint_w"):  # (1.0.9) the signed set point needs no direction; the unsigned slider only works with one
                uid = next((str(e.get("unique_id") or "") for _r, e in items if e["entity_id"] == got["ctl_setpoint_w"]), "")
                if uid.endswith("signed_power_setpoint"):
                    got["ctl_direction"] = None
                elif not got.get("ctl_direction"):
                    got["ctl_setpoint_w"] = None
            if not all(got.get(r) for r in reg.require):
                continue
            text = " ".join(str(d.get(k) or "") for k in ("model", "name_by_user", "name")) + " " + str(got.get("soc") or "")
            hit = next((p for p in plist if p.match and re.search(p.match, norm(text))), None) or next((p for p in profielen.guess_in(plist, text)), None)
            prof = hit or plist[0]
            name = str(d.get("name_by_user") or d.get("name") or got.get("soc") or prof.label())
            label = prof.merk_label
            if prof.key == profielen.HUB_KEY:  # one integration for many brands: the brand is what the device itself says (never a name of the integration)
                label = _brand_of(d)
                typ = _clean(d.get("model"))
                if not label or label.lower() == "other":  # the user chose "Other" or nothing: the model, else a plain word
                    label = typ or "Thuisbatterij"
                    typ = ""
            else:
                typ = prof.model if hit is None else " ".join(x for x in (prof.model, prof.variant) if x)
            out.append(Found(dev_id if dev_id != "_zonder_apparaat_" else f"{prof.merk}:{got.get('soc')}", name, prof.merk, label, typ,
                             prof.capacity_kwh, got, prof.key, via=str(d.get("via") or "") or None))
    return sorted(out, key=lambda f: f.entities.get("soc") or "")


def _clean(text: Any) -> str:
    """A maker or model text from the device register, cleaned: letters, digits, space, dash and dot, at most 30 characters."""
    return re.sub(r"[^A-Za-z0-9 .\-]+", "", str(text or "")).strip()[:30]


def _brand_of(dev: dict[str, Any]) -> str:
    """The brand a device names itself (its maker), cleaned: letters, digits, space, dash and dot, at most 30 characters; a maker text that looks like the name of an integration is no brand."""
    m = _clean(dev.get("manufacturer"))
    own = profielen.HUB_REG.platforms[0].split("_")[0]  # the maker of the integration itself is no brand of a battery
    return "" if not m or re.search(r"(?i)" + re.escape(own) + r"|integration|battery$", m) else m


def disabled_controls(ents: list[dict[str, Any]]) -> list[str]:
    """Of entities that are switched off: the keys of those that would steer."""
    out: set[str] = set()
    for e in ents:
        for role, (_domain, key) in TCP_CONTROL.get(str(e.get("platform")), {}).items():
            if tcp_control([e]).get(role):
                out.add(key)
        for reg, _plist in _registry_groups():
            if e.get("platform") in reg.platforms and str(role_of(reg, e) or "").startswith("ctl_"):
                out.add(norm(e.get("translation_key")) or norm(e.get("original_name")) or str(e.get("entity_id")))
    return sorted(out)


def aan_te_zetten(ents: list[dict[str, Any]], besturing: bool, temp_sleutels: "Iterable[tuple[str, ...]]" = ()) -> tuple[list[str], bool]:
    """(1.1.2) Of the switched-off entities of one battery: those Pro needs and the INTEGRATION keeps off (their entity ids), and whether one Pro needs was switched off by the user.
    ``besturing``: also the control entities (only when Pro cannot steer the battery now). ``temp_sleutels``: per missing cell temperature the keys its sensor ends with."""
    nodig: dict[str, dict[str, Any]] = {}
    if besturing:
        nodig.update({str(e.get("entity_id")): e for e in ents if disabled_controls([e])})
    for keys in temp_sleutels:
        hit = celtemp.zoek([(str(e.get("entity_id") or ""), str(e.get("unique_id") or "")) for e in ents], keys)
        if hit:
            nodig[hit] = next(e for e in ents if str(e.get("entity_id")) == hit)
    return sorted(k for k, e in nodig.items() if e.get("disabled_by") == "integration"), any(e.get("disabled_by") == "user" for e in nodig.values())


def _victron_control(entities: list[dict[str, Any]], found: list[Found]) -> list[Found]:
    """The set point(s) and the ESS mode of the inverter: one set point, or one per phase of one inverter (the power is then split over them)."""
    for f in found:
        if f.merk != "victron":
            continue
        ours = [(str(e.get("entity_id") or ""), {norm(e.get("translation_key")), norm(e.get("unique_id"))}, str(e.get("unique_id") or ""), e.get("device_id"))
                for e in entities if e.get("platform") in profielen.VICTRON_REG.platforms]
        points = sorted((u, i, d) for i, w, u, d in ours if i.startswith("number.") and any(re.search(r"(vebus_ac_power_setpoint_phase|vebus_ac_power_setpoint_l[123]|vebus_ess_l[123]_acpowersetpoint)$", k) for k in w))
        mode = [i for i, w, _u, _d in ours if i.startswith("select.") and any(re.search(r"(system_ess_mode|settings_ess_mode)$", k) for k in w)]
        phases = [u for u, _i, _d in points if re.search(r"(?i)_l[123](_|$)", u)]
        one_inverter = len({d for _u, _i, d in points}) == 1
        if len(mode) == 1 and (len(points) == 1 or (2 <= len(points) <= 3 and len(phases) == len(points) and one_inverter)):
            f.entities.update({r: i for r, (_u, i, _d) in zip(("ctl_setpoint_w", "ctl_setpoint_l2_w", "ctl_setpoint_l3_w"), points)}, ctl_work_mode=mode[0])
    return found


def find_all(entities: list[dict[str, Any]], devices: dict[str, dict[str, Any]], usable: Callable[[str], bool], passief: "Callable[[], bool] | None" = None, weg: "Any" = ()) -> list[Found]:
    """Every battery found: Marstek (by the end of the entity id, as always) and the other brands (by the entity registry). ``passief``: asks whether Home Assistant knows the action of the Marstek integration
    that forces a power. ``weg``: the devices the user took away."""
    found = sorted([*find(entities, devices, usable), *_victron_control(entities, find_registry(entities, devices, usable))], key=lambda f: (f.nieuw, f.entities.get("soc") or ""))
    found = one_per_battery(found, devices)
    # a Venus that is also steered over Modbus TCP and cannot be matched (that integration gives no address or serial number) may be this very battery: then it is only read, never two routes
    if passief and any(f.passief for f in found) and not any(f.sturing == profielen.MARSTEK_TCP and f.device_id not in weg for f in found) and passief():
        for f in found:
            if f.passief and not f.sturing and not all(f.entities.get(r) for r in ("ctl_mode", "ctl_action", "ctl_charge_w", "ctl_discharge_w")):
                f.entities["ctl_work_mode"], f.sturing, f.vermogen_bron = f.passief, profielen.MARSTEK_PASSIVE, "alt"
    return found


def _identity(dev: dict[str, Any]) -> set[str]:
    """What says which physical thing a device is: its hardware addresses and serial number. Never a name."""
    out = {f"{k}:{str(v).lower()}" for k, v in (dev.get("connections") or ()) if k in ("mac", "bluetooth")}
    serial = str(dev.get("serial") or "").strip().lower()
    return out | ({f"serial:{serial}"} if len(serial) >= 6 else set())


def one_per_battery(found: list[Found], devices: dict[str, dict[str, Any]]) -> list[Found]:
    """(13-12-2026, issue 12) The same battery through two integrations is one battery: the same hardware address or serial number. The route with control entities stays."""
    def controls(f: Found) -> int:
        return sum(1 for r, v in f.entities.items() if r.startswith("ctl_") and v)

    kept: list[tuple[set[str], Found]] = []
    for f in found:
        ids = _identity(devices.get(f.device_id) or {})
        i = next((i for i, (other, o) in enumerate(kept) if ids & other and o.device_id != f.device_id and o.merk in (f.merk, "onbekend")), None)
        if i is None:
            kept.append((ids, f))
        else:
            other, o = kept[i]
            kept[i] = (other | ids, f if controls(f) > controls(o) else o)
    return [f for _ids, f in kept]


# ---- the broad search: any battery, only to read --------------------------------------------------------------------------------------------------------------------------------
# The words of Battery Capacity Pro (its discovery.py, letter for letter): a state of charge in % and a battery power, on one device. Used only when nothing else is found; never steered.
SOC_RE = re.compile(
    r"state_of_charge|(^|_)soc($|_)|battery_level|battery_percent|"
    r"ladezustand|laadtoestand"
)
POWER_RE = re.compile(
    r"battery_power|batt_power|bat_power|battery_dc_power|dc_power|"
    r"batterie_?leistung|akku_?leistung|batterij_?vermogen|accu_?vermogen"
)
EXCLUDE_RE = re.compile(
    r"cutoff|cut_off|limit|min_|_min|max_|_max|target|reserve|setpoint|set_|"
    r"threshold|backup|rated|forcible|force_|minimum|maximum"
)
NOT_HOME_BATTERY_RE = re.compile(
    r"(^|_)(car|auto|vehicle|ev|byd|atto|tesla|model_[3sxy]|zoe|leaf|id_?[3-7]|kona|niro|"
    r"phone|pixel|iphone|galaxy|tablet|ipad|watch|laptop|"
    r"total|totaal|house|huis|sum|som|combined|all|alle|mtall)($|_)"
)
AC_RE = re.compile(r"(^|_)ac($|_)|grid|(^|_)net($|_)|inverter|p1|meter|socket|plug")
SKIP_PLATFORMS = ("mobile_app",)


def _name_start(entity_id: str, pattern: re.Pattern[str]) -> str:
    """The object id up to the matched word, without "battery": venus_garage_battery_power -> venus_garage."""
    obj = entity_id.split(".", 1)[1]
    m = pattern.search(obj)
    return re.sub(r"(battery_?|batt_?|bat_?)$", "", obj[: m.start()] if m else obj).rstrip("_")


def find_broad(entities: list[dict[str, Any]], devices: dict[str, dict[str, Any]], usable: Callable[[str], bool]) -> tuple[list[Found], list[tuple[str, str]]]:
    """(batteries, rejected) per device: a state of charge (%) and a battery power (W) with a value now. ``rejected``: (device, why) for a device that has only one of the two; for the debug log.
    An entity also gives ``unit``, ``device_class``, ``name`` and ``friendly_name``. Kilowatts do not count: Pro reads watts."""
    per: dict[str, dict[str, list[tuple[bool, str]]]] = {}
    loose: dict[str, list[tuple[str, str]]] = {"soc": [], "power": []}  # (role) -> (entity id, device id or ""), for the pairing by name
    for e in entities:
        eid, dev = str(e.get("entity_id") or ""), e.get("device_id")
        if not eid.startswith("sensor.") or e.get("platform") in SKIP_PLATFORMS:
            continue
        text = re.sub(r"[^a-z0-9]+", "_", " ".join(str(x) for x in (eid.split(".", 1)[1], e.get("original_name"), e.get("name"), e.get("friendly_name")) if x).lower())
        if EXCLUDE_RE.search(text) or NOT_HOME_BATTERY_RE.search(text):
            continue
        if e.get("unit") == "%" and (e.get("device_class") == "battery" or SOC_RE.search(text)):
            if dev:
                per.setdefault(str(dev), {}).setdefault("soc", []).append((e.get("device_class") != "battery", eid))
            loose["soc"].append((eid, str(dev or "")))
        elif e.get("unit") == "W" and POWER_RE.search(text) and not AC_RE.search(text):
            if dev:
                per.setdefault(str(dev), {}).setdefault("power", []).append((False, eid))
            loose["power"].append((eid, str(dev or "")))
    out: list[Found] = []
    rejected: list[tuple[str, str]] = []
    for dev_id, got in per.items():
        d = devices.get(dev_id) or {}
        name = str(d.get("name_by_user") or d.get("name") or dev_id)
        pick = {r: next((eid for _x, eid in sorted(got.get(r, [])) if usable(eid)), None) for r in ("soc", "power")}
        if not (pick["soc"] and pick["power"]):
            rejected.append((name, "geen laadniveau in % met een waarde" if not pick["soc"] else "geen batterijvermogen in W met een waarde"))
            continue
        out.append(Found(dev_id, name, "onbekend", "Batterij", None, kwh_in_name(_text(d.get("model"), name)), pick, nieuw=True, vermogen_bron="alt"))
    # Fallback of Battery Capacity Pro (its discovery.py): the same start of the name (template and YAML sensors have no device, some integrations split one battery over two devices)
    used = {e for f in out for e in f.entities.values()}
    powers = sorted((e, d) for e, d in loose["power"] if e not in used and usable(e))
    for soc, dev_id in sorted(loose["soc"]):
        head = _name_start(soc, SOC_RE)
        if not head or soc in used or not usable(soc):
            continue
        power = next((e for e, _d in powers if e not in used and _name_start(e, POWER_RE) == head), None)
        if power is None:
            continue
        used |= {soc, power}
        d = devices.get(dev_id) or {}
        name = str(d.get("name_by_user") or d.get("name") or head.replace("_", " "))
        out.append(Found(dev_id or f"naam:{head}", name, "onbekend", "Batterij", None, kwh_in_name(_text(d.get("model"), name)), {"soc": soc, "power": power}, nieuw=True, vermogen_bron="alt"))
        rejected = [r for r in rejected if r[0] != name]
    return sorted(out, key=lambda f: f.entities.get("soc") or ""), rejected
