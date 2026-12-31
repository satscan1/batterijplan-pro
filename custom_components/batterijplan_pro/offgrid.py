"""Power cut rule (no Home Assistant imports): during a power cut Pro sends NOTHING to the batteries and does not put them on stand-by.

The Marstek Venus E has an emergency power output (EPS / backup port, the register "Backup Function", 41200: 0 = on). A household can run its essential loads on that output. In a power cut the battery has to run
that output by itself; a command from Pro (a stand-by, a forced charge, a release) has no business in that moment. So:

* ``uitval``: the grid meter is gone (no usable measurement) AND a battery says it is off the grid. "Says" means: its inverter state is the backup state (code 4 / "Backup Mode") or a fault, or its own
  grid-undervoltage flag is on. A grid meter that drops out alone (a dongle that is rebooted) is NOT a power cut: Pro does what it always did (the batteries wait on stand-by).
* After the cut the rule stays on for ``NAWACHT_S`` (5 minutes): the grid meter is back before the battery has left its backup state, and a write right at the end of a backup event is what the battery
  integrations avoid too. In that time Pro still sends nothing.

* A battery Pro found by itself says it through the entity of its integration (``REGELS``, ``koppel``): recognised by the platform and the fixed key, never by a name, and only the
  exact values the source of that integration gives for "off the grid". Anything else (unknown, unavailable, a value that is not in the table) is never a power cut. No setting. What is not in the table: as before.


"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Callable, Iterable

NAWACHT_S = 300.0  # after the last moment of a power cut Pro still sends nothing for this long
BACKUP_STATEN = ("backup mode", "backup", "fault", "off-grid", "offgrid")  # the texts of an inverter state that mean: the battery is running on its own (the Venus table has 4 = Backup Mode; some integrations call 4 "Fault")
BACKUP_CODE = 4  # the inverter state code 4 (the same in both tables)
AAN = ("on", "true", "ja", "1")


def unit_meldt(status: Any, grid_fault: Any) -> bool:
    """Does this battery say it is off the grid? ``status``: the inverter state (text or number); ``grid_fault``: the state of its grid-undervoltage flag."""
    if grid_fault is not None and str(grid_fault).strip().lower() in AAN:
        return True
    if status is None:
        return False
    s = str(status).strip().lower()
    if s in BACKUP_STATEN:
        return True
    try:
        return float(s) == BACKUP_CODE
    except ValueError:
        return False


@dataclass(frozen=True)
class Regel:
    """Where a battery of one brand says that it is off the grid."""

    merk: str  # the brand of the battery Pro found (profielen.Profile.merk)
    platforms: tuple[str, ...]
    keys: tuple[str, ...]  # translation key, end of the unique id or original name, in lower case with underscores
    waarden: tuple[str, ...]  # the exact states (lower case) that mean: off the grid
    domein: str = "sensor"
    via: bool = False  # the entity is on the device the battery hangs under (the inverter), not on the battery


# Every key and value is read in the source of the integration (25-12-2026).
REGELS: tuple[Regel, ...] = (
    Regel("marstek", ("marstek_modbus", "omnibattery"), ("inverter_state",), ("backup mode",)),
    Regel("marstek", ("esphome",), ("inverter_state",), ("backup mode", "fault")),  # the usual ESPHome configuration calls code 4 "Fault"; it is the code the other two call "Backup Mode"
    Regel("marstek", ("esphome",), ("grid_undervoltage",), ("on",), domein="binary_sensor"),
    Regel("zendure", ("zendure_ha",), ("grid_state", "gridstate"), ("0",)),  # 0 = not connected, 1 = connected
    Regel("anker", ("anker_solix_official",), ("power_station_status",), ("off_grid",)),
    Regel("huawei", ("huawei_solar",), ("state_3_0",), ("off-grid",), via=True),
    Regel("sungrow", ("sungrow_modbus", "template"), ("sungrow_inverter_state", "sg_inverter_state"), ("running_off_grid", "off_grid_charge", "running (off-grid)", "off-grid charge")),
    Regel("foxess", ("foxess_modbus",), ("inverter_state",), ("off grid / eps", "off grid")),
    Regel("foxess", ("foxess_modbus",), ("grid_status",), ("grid lost",)),
    Regel("sigenergy", ("sigen",), ("plant_on_off_grid_status",), ("off_grid_auto", "off_grid_manual")),
    Regel("victron", ("victron_gx",), ("system_ac_active_input_source",), ("not_connected",)),
    Regel("victron", ("victron",), ("system_input_source",), ("not_connected",)),
    Regel("ecoflow", ("ha_ecoflow_official",), ("reg_2400",), ("0",)),  # only the STREAM models have this register; 0 = off grid, 1 = on grid
    Regel("goodwe", ("goodwe",), ("work_mode", "energy_mode"), ("normal (off-grid)",)),
)


def _norm(text: Any) -> str:
    return re.sub(r"[^a-z0-9]+", "_", str(text or "").lower()).strip("_")


def _past(regel: Regel, ent: dict[str, Any]) -> bool:
    if ent.get("platform") not in regel.platforms or not str(ent.get("entity_id") or "").startswith(regel.domein + "."):
        return False
    words = {_norm(ent.get(k)) for k in ("translation_key", "unique_id", "original_name")} - {""}
    return any(w == k or w.endswith("_" + k) for w in words for k in regel.keys)


def koppel(found: Iterable[Any], entities: list[dict[str, Any]]) -> None:
    """Give every battery Pro found (``batteries.Found``) the entities that say it is off the grid, each with the values that mean it. A battery without a rule or without the entity gets nothing: as before."""
    for f in found:
        uit: list[tuple[str, tuple[str, ...]]] = []
        for regel in REGELS:
            if regel.merk != f.merk:
                continue
            dev = f.via if regel.via else f.device_id
            if not dev:
                continue
            zonder = str(dev).startswith(f"{f.merk}:")  # a package of template entities has no device (batteries.find_registry)
            uit += [(str(e["entity_id"]), regel.waarden) for e in entities if _past(regel, e) and (not e.get("device_id") if zonder else e.get("device_id") == dev)]
        f.noodstroom = tuple(sorted(uit))


def meldt_los(state: Callable[[str], Any], noodstroom: Iterable[tuple[str, tuple[str, ...]]]) -> bool:
    """Does a battery Pro found say it is off the grid? Only an exact value of the table counts."""
    return any(str(state(eid)).strip().lower() in waarden for eid, waarden in noodstroom)


class Uitval:
    """The power cut state: ``actief(now, net_weg, meldingen)`` is True during a cut and for ``NAWACHT_S`` after it."""

    def __init__(self) -> None:
        self.laatst: float | None = None  # the last moment the cut was seen (grid meter gone and a battery off the grid)
        self.sinds: float | None = None  # when this cut began (None = no cut now or in the wait after it)

    def actief(self, now: float, net_weg: bool, meldingen: list[bool]) -> bool:
        if net_weg and any(meldingen):
            if self.laatst is None or now - self.laatst > NAWACHT_S:
                self.sinds = now
            self.laatst = now
            return True
        if self.laatst is not None and now - self.laatst <= NAWACHT_S:
            return True  # the wait after the cut
        self.laatst = self.sinds = None
        return False

    def view(self, now: float) -> dict[str, Any]:
        on = self.laatst is not None and now - self.laatst <= NAWACHT_S
        return {"actief": on, "sinds": None if not on or self.sinds is None else int(self.sinds), "nawacht": bool(on and self.laatst is not None and now - self.laatst > 1.0)}
