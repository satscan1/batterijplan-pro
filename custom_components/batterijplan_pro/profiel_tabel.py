"""The battery profiles Pro shares with other SatScan apps : the small own table of Pro, taken from the shared database
``satscan-battery-profiles`` (schema 2, set 4). Pro does not carry the database itself and does not fetch it: this table is a copy of what it says about the batteries Pro knows. A test
(``test_ems_profiel.py``) compares every line with the database (``www/mcm-release/satscan-battery-profiles-repo.zip``) so the copy cannot drift unseen. No Home Assistant imports.

A line says per profile of Pro (``profielen.py``): the id in the database, the connection and the variants it was copied from, ``meetbaar`` (``dc`` / ``alleen_ac`` / ``geen`` / ``onbekend``), the
warranty (years, cycles, end-of-life % of the capacity; ``None`` = not known, or the variants of the database disagree) and the roles the connection of the database knows. A profile of Pro that is
not here (EcoFlow, MyGrid, Homevolt, GoodWe, Solis, the supplier, an unknown Marstek) has no profile in the database: ``profiel`` is ``onbekend`` and so is ``meetbaar``.
"""
from __future__ import annotations

from typing import NamedTuple


class Rij(NamedTuple):
    id: str  # profile id in the database, e.g. ``marstek.venus_e``
    verbinding: str  # the connection of the database the roles and ``meetbaar`` come from
    varianten: tuple[str, ...]  # the variants of the database the warranty comes from (empty = none: the warranty is not known for this profile of Pro)
    meetbaar: str  # dc | alleen_ac | geen | onbekend
    garantie: tuple[int | None, int | None, int | None]  # years, cycles, eol_pct
    rollen: tuple[str, ...]  # the roles of that connection in the database


TABEL: dict[str, Rij] = {
    "marstek_b2500_v2": Rij("marstek.b2500", "voltage_current", ('v2',), "dc", (10, 6000, 80), ('soc', 'voltage_dc', 'current_dc')),
    "marstek_venus_e_v4": Rij("marstek.venus_e", "modbus", ('v4',), "dc", (10, 10000, 80), ('soc', 'power_dc', 'energy_charged', 'energy_discharged', 'power_ac', 'cell_temperature_max', 'cell_temperature_min')),
    "marstek_venus_e_max": Rij("marstek.venus_e", "modbus", ('max',), "dc", (10, 10000, 80), ('soc', 'power_dc', 'energy_charged', 'energy_discharged', 'power_ac', 'cell_temperature_max', 'cell_temperature_min')),
    "marstek_venus_e_pro": Rij("marstek.venus_e", "modbus", ('pro',), "dc", (10, 10000, 80), ('soc', 'power_dc', 'energy_charged', 'energy_discharged', 'power_ac', 'cell_temperature_max', 'cell_temperature_min')),
    "marstek_venus_e_v3": Rij("marstek.venus_e", "modbus", ('v3',), "dc", (10, 6000, 80), ('soc', 'power_dc', 'energy_charged', 'energy_discharged', 'power_ac', 'cell_temperature_max', 'cell_temperature_min')),
    "marstek_venus_e": Rij("marstek.venus_e", "modbus", ('v1_v2',), "dc", (10, 6000, 80), ('soc', 'power_dc', 'energy_charged', 'energy_discharged', 'power_ac', 'cell_temperature_max', 'cell_temperature_min')),
    "marstek_versie_onbekend": Rij("marstek.venus_e", "modbus", ('v3', 'v1_v2'), "dc", (10, 6000, 80), ('soc', 'power_dc', 'energy_charged', 'energy_discharged', 'power_ac', 'cell_temperature_max', 'cell_temperature_min')),
    "marstek_venus_d": Rij("marstek.venus_d", "modbus", ('standard',), "dc", (10, 6000, 80), ('soc', 'power_dc', 'energy_charged', 'energy_discharged', 'power_ac', 'cell_temperature_max', 'cell_temperature_min')),
    "marstek_venus_c": Rij("marstek.venus_c", "modbus", ('standard',), "dc", (10, 6000, 80), ('soc', 'power_dc', 'energy_charged', 'energy_discharged', 'power_ac', 'cell_temperature_max', 'cell_temperature_min')),
    "zendure_solarflow_800": Rij("zendure.solarflow", "integration", (), "dc", (None, None, None), ('soc', 'power_dc_charge', 'power_dc_discharge', 'power_ac', 'cell_temperature_max')),
    "zendure_solarflow_1600_ac_plus": Rij("zendure.solarflow", "integration", (), "dc", (None, None, None), ('soc', 'power_dc_charge', 'power_dc_discharge', 'power_ac', 'cell_temperature_max')),
    "zendure_solarflow_2400_ac": Rij("zendure.solarflow", "integration", ('2400_ac',), "dc", (10, 6000, None), ('soc', 'power_dc_charge', 'power_dc_discharge', 'power_ac', 'cell_temperature_max')),
    "zendure_solarflow_ac_plus": Rij("zendure.solarflow", "integration", (), "dc", (None, None, None), ('soc', 'power_dc_charge', 'power_dc_discharge', 'power_ac', 'cell_temperature_max')),
    "zendure_solarflow_pro": Rij("zendure.solarflow", "integration", (), "dc", (None, None, None), ('soc', 'power_dc_charge', 'power_dc_discharge', 'power_ac', 'cell_temperature_max')),
    "anker_solix_official": Rij("anker.solarbank", "official", (), "dc", (None, None, None), ('soc', 'power_dc_charge', 'power_dc_discharge', 'energy_charged', 'energy_discharged')),
    "anker_solarbank_max_ac": Rij("anker.solarbank", "official", ('max_ac',), "dc", (10, 10000, None), ('soc', 'power_dc_charge', 'power_dc_discharge', 'energy_charged', 'energy_discharged')),
    "sessy": Rij("sessy.sessy", "integration", ('5_kwh', '10_kwh'), "dc", (10, 6000, None), ('soc', 'power_dc_charge', 'power_dc_discharge', 'energy_charged', 'energy_discharged')),
    "huawei_luna2000": Rij("huawei.luna2000", "integration", ('5_s0', '10_s0', '15_s0'), "dc", (10, None, None), ('soc', 'power_dc', 'energy_charged', 'energy_discharged', 'cell_temperature_max')),
    "sungrow_sh": Rij("sungrow.sbr", "modbus", (), "dc", (None, None, None), ('soc', 'power_dc', 'cell_temperature_max')),
    "foxess": Rij("foxess.ep5", "modbus", (), "dc", (None, None, None), ('soc', 'power_dc_charge', 'power_dc_discharge', 'energy_charged', 'energy_discharged', 'cell_temperature_max', 'cell_temperature_min')),
    "sigenergy_sigenstor": Rij("sigenergy.sigenstor", "integration", (), "dc", (None, None, None), ('soc', 'power_dc', 'energy_charged', 'energy_discharged')),
    "victron_gx": Rij("victron.gx", "system", (), "dc", (None, None, None), ('soc', 'power_dc')),
    "homewizard_plugin_battery": Rij("homewizard.plugin_battery", "integration", ('standard',), "alleen_ac", (None, None, None), ('soc', 'power_ac')),
    "hoymiles_msa2": Rij("hoymiles.ms_a2", "mqtt", ('standard',), "dc", (None, None, None), ('soc', 'power_dc', 'cell_temperature_max')),
    "hub_batterij": Rij("aecc.hub", "integration", ('standard',), "alleen_ac", (None, None, None), ('soc', 'power_ac', 'energy_charged', 'energy_discharged')),
}


class Temp(NamedTuple):
    """The cell temperature of a connection in the database (koppeling v1.2 section 2): where Pro looks for the sensor and what it is."""
    max_keys: tuple[str, ...]  # the end of the object id or unique id of the sensor of the role ``cell_temperature_max``
    min_keys: tuple[str, ...]  # the same for ``cell_temperature_min`` (empty = the connection has no lowest temperature)
    soort: str  # ``cel`` or ``batterij`` (``soort_temperatuur`` of the connection)
    omrekenen: str  # ``""`` (already degrees C), ``tenth`` (tenths of a degree) or ``decikelvin`` (tenths of a kelvin)


_MARSTEK_T = Temp(("marstek_max_cell_temperature", "max_cell_temperature"), ("marstek_min_cell_temperature", "min_cell_temperature"), "cel", "")
_ZENDURE_T = Temp(("max_temp", "maxtemp"), (), "cel", "decikelvin")
TEMP: dict[str, Temp] = {
    **{k: _MARSTEK_T for k in ("marstek_venus_e_v4", "marstek_venus_e_max", "marstek_venus_e_pro", "marstek_venus_e_v3", "marstek_venus_e", "marstek_versie_onbekend", "marstek_venus_d", "marstek_venus_c")},
    **{k: _ZENDURE_T for k in ("zendure_solarflow_800", "zendure_solarflow_1600_ac_plus", "zendure_solarflow_2400_ac", "zendure_solarflow_ac_plus", "zendure_solarflow_pro")},
    "huawei_luna2000": Temp(("storage_unit_1_battery_temperature",), (), "batterij", ""),
    "sungrow_sh": Temp(("battery_temperature",), (), "batterij", ""),
    "foxess": Temp(("bms_cell_temp_high",), ("bms_cell_temp_low",), "cel", ""),
    "hoymiles_msa2": Temp(("bat_temp",), (), "batterij", "tenth"),
}  # (the database says the same: ``test_ems_celtemp.py`` compares it; the first key of the database comes first, the second Marstek key is the one of the OmniBattery integration)


TEMP_ALS = {"marstek_onbekend": "marstek_versie_onbekend"}  # (1.1.2) a Marstek of unknown model: the same sensor names (the shared database has no row for it)


def temp(profiel_key: str | None) -> Temp | None:
    k = profiel_key or ""
    return TEMP.get(TEMP_ALS.get(k, k))


def rij(profiel_key: str) -> Rij | None:
    return TABEL.get(profiel_key)
