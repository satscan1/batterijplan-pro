"""Sensors of Batterijplan Pro: they only show. (The setting entities and the three back-up buttons only touch Pro's own settings.)"""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
import time
from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorEntityDescription, SensorStateClass
from homeassistant.const import UnitOfEnergy
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import ems_delen, ems_koppeling, ontbreekt
from .const import CARD_VERSIONS_KEY, ISSUE_TRACKER, REPORT_URL, UNIT_KEYS, VERSION, unit_of_key
from .coordinator import ProConfigEntry
from .entity import ProEntity


@dataclass(frozen=True, kw_only=True)
class ProSensorDescription(SensorEntityDescription):
    section: str  # key in coordinator.data


SENSORS: tuple[ProSensorDescription, ...] = (
    ProSensorDescription(key="plan", section="plan", icon="mdi:battery-clock"),
    ProSensorDescription(key="batterij", section="battery", icon="mdi:battery-heart-variant",
                         device_class=SensorDeviceClass.ENERGY_STORAGE, native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
                         state_class=SensorStateClass.MEASUREMENT, suggested_display_precision=2),
    ProSensorDescription(key="verschil_vandaag", section="shadow", icon="mdi:cash-plus", native_unit_of_measurement="EUR",
                         suggested_display_precision=2),
    ProSensorDescription(key="uitvoering", section="uitvoering", icon="mdi:steering"),
    ProSensorDescription(key="piek_maand", section="piek", icon="mdi:chart-areaspline", native_unit_of_measurement="W"),
    ProSensorDescription(key="kwartier", section="kwartier", icon="mdi:timer-sand", native_unit_of_measurement="W"),
    ProSensorDescription(key="verschil_totaal", section="total", icon="mdi:cash-multiple", native_unit_of_measurement="EUR",
                         suggested_display_precision=2),
    # the Live window: the present powers (W, house with EV) and the day overview (self-sufficiency %); only shown, never recorded
    ProSensorDescription(key="live", section="live", icon="mdi:flash", native_unit_of_measurement="W"),
    ProSensorDescription(key="dag", section="dagoverzicht", icon="mdi:chart-bar-stacked", native_unit_of_measurement="%", suggested_display_precision=0),
    ProSensorDescription(key="bronnen", section="bronnen", icon="mdi:source-branch"),  # per source: own measurement, via EMS or calculated
    # the health records of the three units Pro publishes under the EMS Compute Unit Contract (state: gezond | overgeslagen | geblokkeerd | gefaald)
    *(ProSensorDescription(key=f"{k}_health", section=f"{k}_health", icon="mdi:heart-pulse") for k in ("plan", "verschil_vandaag", "verschil_totaal")),
    # the totals of the battery: calculated from the unit lines, only shown
    ProSensorDescription(key="tot_bruikbaar", section="tot_bruikbaar", icon="mdi:battery-heart-variant", native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
                         suggested_display_precision=2),
    ProSensorDescription(key="tot_capaciteit", section="tot_capaciteit", icon="mdi:battery", native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
                         suggested_display_precision=2),
    ProSensorDescription(key="tot_laden", section="tot_laden", icon="mdi:battery-charging", native_unit_of_measurement="W"),
    ProSensorDescription(key="tot_ontladen", section="tot_ontladen", icon="mdi:battery-arrow-down", native_unit_of_measurement="W"),
    # per unit: what Pro would have it do now, and the values in use (own setting, else own entity, else default)
    *(ProSensorDescription(key=f"{kind}_{u.lower()}", section=f"{kind}_{u.lower()}", icon="mdi:battery-sync" if kind == "eenheid" else "mdi:battery-heart-variant")
      for u in UNIT_KEYS for kind in ("eenheid", "grenzen")),
    *(ProSensorDescription(key=f"temperatuur_{u.lower()}", section=f"temperatuur_{u.lower()}", icon="mdi:thermometer") for u in UNIT_KEYS),  # (v1.2 section 4) the cell temperature of each battery, or "geen sensor"
    *(ProSensorDescription(key=f"fase_{u.lower()}", section=f"fase_{u.lower()}", icon="mdi:sine-wave") for u in UNIT_KEYS),
    *(ProSensorDescription(key=f"slijtage_{u.lower()}", section=f"slijtage_{u.lower()}", icon="mdi:battery-sync") for u in UNIT_KEYS),
    *(ProSensorDescription(key=f"bruikbaar_{u.lower()}", section=f"bruikbaar_{u.lower()}", icon="mdi:battery-heart-variant", native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
                           suggested_display_precision=2) for u in UNIT_KEYS),
    ProSensorDescription(key="maandpiek_nu", section="maandpiek_nu", icon="mdi:chart-line-variant", native_unit_of_measurement="kW", suggested_display_precision=2),  # Flanders: the peak of this month that counts (settings)
    ProSensorDescription(key="auto_bron", section="auto_bron", icon="mdi:ev-station"),
    ProSensorDescription(key="fasebewaking", section="fasebewaking", icon="mdi:fuse"),  # phases and main fuse Pro goes by, and whether the guard holds back now
    ProSensorDescription(key="nom_leren", section="nom_leren", icon="mdi:school-outline"),  # the self-learning regulation: Lerend / Afgesteld with a quality word, and the learned values (shown only; status card and Expert)  # the source Pro uses now for "the car charges" (settings, sensors)
    ProSensorDescription(key="piekgrens_nu", section="piekgrens_nu", icon="mdi:speedometer", native_unit_of_measurement="kW", suggested_display_precision=2),  # Flanders: the limit Pro keeps the import under now
)

# Large or fast-changing attributes are read live by the card; they are not written to the recorder database.
UNRECORDED = frozenset({"halve_uren", "oorzaken", "afwijkend", "per_kwartier", "vrij_voor_auto", "zon_dag", "zon_ruw", "zon_bijstelling", "terugprijs", "lab", "terug", "terug_prijs", "terug_zon", "prijs_volgende_kwartieren", "meldingen", "punten", "kwartieren", "dagen", "eenheden", "berekend", "kosten_plan", "kosten_geen", "kosten_zelf",
                        "besparing_geen", "besparing_zelf", "doel_w", "reden_eenheid", "gestuurd", "actie", "nu_kwh", "cycli_30d", "uren_hoog_30d", "uren_laag_30d", "weging", "bewaarniveau", "drempelkosten", "eindwaarde", "eindlading", "stap",
                        "acties_log", "capaciteit", "contractjaar", "perioden", "beste_dag", "acties", "dagboek", "dagen_zonder", "maanden", "verstreken_s", "verbruikt_kwh", "toegestaan_w", "instellingen", "commandos", "eenheden", "nom", "tijdschema", "redenen", "setpoint_w", "regels", "vergelijking", "leren", "onder_kwh", "bruikbaar",
                        "werkelijk_laden", "werkelijk_ontladen", "stroom", "historie", "net_in_max", "net_uit_max", "rest", "prijs", "kwartieren", "totaal", "tijd", "net_w", "zon_w", "huis_w", "ev_w", "batterij_w", "zelfvoorziening_pct", "referentie", "bronnen", "gevonden", "via_ems", "terugval", "auto",
                        "huis_periodes", "huis_blokken", "samen", "standby_w", "per_batterij", "dure_uren", "ems", "laatst_berekend", "bron_tot", "uitbreidingen", "laatste_uitvoering", "laatste_succes", "foutmelding", "duur", "kaarten", "rapport", "nom_strak", "nom_dagen", "nom_leren", "nom_uren", "nom_regel", "nom_uitleg", "nom_situaties", "log", "waarden", "standaard", "grenzen", "laatste_ingreep", "weet", "onderdelen", "delen", "adviezen", "totalen", "huisverbruik_per_uur", "geteld", "slotzin", "leren"})


async def async_setup_entry(hass: HomeAssistant, entry: ProConfigEntry, async_add_entities: AddConfigEntryEntitiesCallback) -> None:
    coord = entry.runtime_data
    ems = [ProEmsSensor(coord, key) for key in (*ems_koppeling.all_sensor_keys(), *ems_delen.sensor_keys())] if coord.ems_aan else []  # koppeling v1.1: only while connected to the EMS (off = these sensors do not exist)
    ems += [ProEmsProfielSensor(coord, key, b) for b in coord.profiel_batterijen() for key in ems_koppeling.profiel_keys(b)] if coord.ems_aan else []  # (v1.2) the profile of each battery: only while connected
    ems += [ProEmsProfielSensor(coord, key, b) for b in coord.temp_batterijen() for key in ems_koppeling.temp_keys(b)] if coord.ems_aan else []  # (v1.2 section 2) the cell temperature of each battery that has a sensor
    ems += [ProEmsProfielSensor(coord, key, b) for b in coord.profiel_batterijen() for wat in ems_delen.PER_BATTERIJ for key in ems_delen.bat_keys(wat, b)] if coord.ems_aan else []  # how full each battery is and its power
    units = coord.unit_keys()
    async_add_entities([*(ProSensor(coord, d) for d in SENSORS if unit_of_key(d.key) in ("", *units)), ProBackupSensor(coord), *ems])


class ProSensor(ProEntity, SensorEntity):
    _platform_domain = "sensor"
    _unrecorded_attributes = UNRECORDED
    entity_description: ProSensorDescription

    def __init__(self, coordinator, description: ProSensorDescription) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description

    def _section(self) -> dict[str, Any]:
        return (self.coordinator.data or {}).get(self.entity_description.section) or {}

    @property
    def native_value(self) -> Any:
        return self._section().get("state")

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        attrs = {k: v for k, v in self._section().items() if k != "state"}
        if self.entity_description.key == "uitvoering":  # which card files this start serves (the cards of an open page compare it with the files they run)
            hass = getattr(self, "hass", None)
            attrs["kaarten"] = dict(hass.data.get(CARD_VERSIONS_KEY) or {}) if hass is not None else {}
            entry = getattr(self.coordinator, "config_entry", None)
            attrs["rapport"] = f"{REPORT_URL}/{entry.entry_id}/full" if entry is not None else None  # the report page (the button signs this path and opens it)
            attrs["rapport_gemaakt"] = getattr(self.coordinator, "report_made", None)  # when the report was last opened (None = not since the start)
            attrs["meld_url"] = ISSUE_TRACKER + "/new"  # where the window Rapport en back-up sends a message (bug, wish, new device)
            attrs["versie"] = VERSION
            attrs["ontbreekt"] = ontbreekt.codes(self.coordinator, time.time())  # the card on top of the dashboard says this in plain words
        return attrs or None

    @property
    def available(self) -> bool:
        return self.native_value is not None or self.entity_description.key in ("plan", "verschil_vandaag", "verschil_totaal", "piek_maand", "kwartier", "uitvoering", "live", "dag", "bronnen", "plan_health", "verschil_vandaag_health", "verschil_totaal_health")


class ProEmsSensor(ProEntity, SensorEntity):
    """A shared datum of the koppeling v1.1 (``ems_<name>``) or its health record (``ems_<name>_health``). The outcome carries NO unit, device class or state class (contract section 21; the unit is in
    the attribute ``eenheid``); its state is never None: ``unavailable`` only while there never was a valid value."""

    _platform_domain = "sensor"
    _unrecorded_attributes = UNRECORDED

    def _section(self) -> dict[str, Any]:
        return (self.coordinator.data or {}).get(self._key) or {}

    @property
    def native_value(self) -> Any:
        return self._section().get("state")

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        return {k: v for k, v in self._section().items() if k != "state"} or None

    @property
    def available(self) -> bool:
        return self._key.endswith("_health") or self.native_value is not None


class ProEmsProfielSensor(ProEmsSensor):
    """(v1.2) The profile datum of one battery (``ems_profiel_<b>``) or its health record (``ems_profiel_<b>_health``): the name carries the battery."""

    def __init__(self, coordinator: ProCoordinator, key: str, batterij: str) -> None:
        super().__init__(coordinator, key)
        naam = ems_delen.bat_naam(key) or ("ems_celtemperatuur" if key.startswith(f"{ems_koppeling.PREFIX}celtemperatuur_") else "ems_profiel")  # (v1.2 section 2) the temperature datum has its own name
        self._attr_translation_key = f"{naam}_health" if key.endswith("_health") else naam
        self._attr_translation_placeholders = {"batterij": batterij.upper()}


class ProBackupSensor(ProEntity, SensorEntity):
    """When the latest back-up of Pro's settings was made (unknown = none yet); how many settings and why are attributes."""

    _platform_domain = "sensor"
    _unrecorded_attributes = frozenset({"vragen"})
    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_icon = "mdi:content-save-cog-outline"

    def __init__(self, coordinator) -> None:
        super().__init__(coordinator, "laatste_backup")

    @property
    def native_value(self):
        from homeassistant.util import dt as dt_util

        made = self.coordinator.backup_meta.get("gemaakt")
        return dt_util.parse_datetime(made) if made else None

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        m = self.coordinator.backup_meta
        return {**({"aantal": m.get("aantal"), "reden": m.get("reden")} if m else {}), "vragen": self.coordinator.vraag_view()}

    @property
    def available(self) -> bool:
        return True
