"""Coordinator of Batterijplan Pro: reads Home Assistant, calls the engine, stores the results. It controls nothing.

All reading goes through ``hass.states.get``; there is no service call, no event firing and no state writing of other
entities anywhere in Pro.
"""
from __future__ import annotations

import asyncio
import copy
import logging
import math
import re
import time
from datetime import date, datetime, timezone
from typing import Any

from homeassistant.components import persistent_notification
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EVENT_HOMEASSISTANT_STOP
from homeassistant.core import Context, Event, HomeAssistant, callback
from homeassistant.helpers import device_registry as dr, entity_registry as er
from homeassistant.helpers import event as ha_event
from homeassistant.helpers.event import async_call_later, async_track_state_change_event, async_track_time_change, async_track_time_interval
from homeassistant.helpers.start import async_at_started
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util import dt as dt_util

from datetime import timedelta

from .const import (CONF_WEAR_MELD,
    CONF_BONUS_YEAR, CONF_FEED_START_KWH,
    AANZETTEN_WACHT_S, CONF_AWAY_FROM, CONF_AWAY_TO,
    CONF_OWN_BUY, CONF_OWN_SELL, CONF_FIRST_DONE as C_FIRST_DONE, CONF_LAYOUT as C_LAYOUT,
    CENTRAL_PRICE_SENSOR, CONF_ENERGY_TAX,
    SPREAD_LEARNING, CONF_SUPPLIER, CONF_EMS_AANSLUITEN, CONF_EMS_GEVRAAGD, CONF_PRICE_SENSOR, CONF_SENSOR_EV, CONF_SENSOR_NET, CONF_SENSOR_SOLAR, CONF_SOLAR_TODAY, CONF_SOLAR_TOMORROW, CARD_VERSIONS_KEY, DEFAULTS, DOMAIN,
    CONF_STEER_MODE, PROFILE_ENTITY_2X, SOLCAST_FALLBACK, STEER_ACTIVE,
    STEER_SHADOW, STEER_UNIT_KEYS, PAUSE_UNIT_KEYS, STORAGE_VERSION, UNIT_KEYS, CONFIRM_UNIT_KEYS, VERSION, effective_country, unit_opt, units_present, CONF_VOORZICHTIG, VOORZICHTIG_W,
)

ECHO_S = 60.0  # after Pro stepped back: a late report (no user, no automation) of a value Pro itself wrote is no command of someone else
NUL_NA_WEG_S = 60.0  # a battery with a take-over flag but none to read: this long after its return a set point of 0 is still its own
UITGESTELD_S = 2.0  # a change on a battery with such a flag is judged this much later at the earliest: the flag of the same reading is in by then
ZELF_TERUG_S = 30.0  # between two tries to hand a battery back after its check
BACK_GRACE_S = 60.0  # after a battery is back: for this long the values it restores itself are no conflict
from .engine import Engine, _f
from . import celtemp, profiel_delen, profiel_tabel, actuator, aansturing, afwezig, ander, apparaten, backup, batteries, battery, capacity, contract, eigengrens, ems_delen, ems_deler, ems_koppeling, ems_poort, fasegrens, fasetest, feedin, forecast, pricefetch, prices, pricesrc, suite, takeover, zelfcontrole
from . import ems_status, geschiedenis, herstel, installatiecheck, lab, meldgegevens, meldingen, nomhist, nomleer, nomopslag, nomregeling, offgrid, opslag, overgenomen, pauze, profielen, pushmelding, simulatie, terugprijs, vraag, weet
from . import profielvraag
from . import sources as shared_source
from . import leveranciers, tijd
from . import settings as pro_settings

_LOGGER = logging.getLogger(__name__)
# what the tile Contract and prices may ask: the screen has to know whether the user (or a profile) really filled it in, or that it still is the start value of Pro
INGEVULD = frozenset({"contract_soort", "opslag", "prijs_vast", "prijs_dag", "prijs_nacht", "terugleverprijs_vast", "teruglever_basis", "teruglever_toeslag", "teruglever_maandindex", "teruglever_vast", "bonus_aan"})
STEER_NEW_KEY = "sturen_1_0_3"  # in Pro's own storage: confirmations given while a battery could only be read have been cleared once
NEW_STEERED = (profielen.MARSTEK_TCP, profielen.MARSTEK_PASSIVE, "sigenergy_sigenstor", "victron_gx")  # ways of control that did not exist before 1.0.3
LEGE_PLAATSEN_KEY = "lege_plaatsen_1_2_2"  # in Pro's own storage: the 800 W of the places without a battery has been taken away once
MIGRATED_KEY = "bevestiging_gemigreerd"  # in Pro's own storage: the one-time confirmation of the found batteries of an existing installation has been done
PUSH_EVERY_S = 30.0
FAST_MIN_S = 1.0  # tight Nul op de Meter: at most one fast control step per second (the meter gives one reading a second at best; the battery needs about 3 s to follow a jump)
FALLBACK_NA_S = 120.0  # a price source without prices ahead this long: another one is read
def _ts(state: Any) -> float:
    """(25-11-2026) The time of a state itself (``last_updated``), else now."""
    lu = getattr(state, "last_updated", None)
    return lu.timestamp() if lu is not None else time.time()


HERHAAL_RUST_S = 60.0  # a repeated set point that did not arrive: this long no repeat
FAST_PUSH_S = 5.0  # a fast step rebuilds the data for the screen only when the last time was this long ago
SLOW_EVERY_S = 3300.0  # the slow data (the learned profile, wear, the learned real power) is written about once an hour; the quarter timer that finds it due runs at a quarter, so this is a bit under an hour. Plan, execution (action log) and the sessions of the quarter stay per quarter
VRAAG_WACHT_S = 5.0  # a moment before Pro tells that it stepped out, so that batteries that are changed together are in one message
MELD_STIL_S = 900.0  # after a start or a reload nothing goes to the phone for this long, counted from the moment Pro really runs (its batteries and the grid meter are there), or from the start when they do not come
POGING_NA_S = 30.0  # a battery that does something else for this long, or a control that does not take its value: Pro writes the whole command again ...
POGINGEN_S = (0.0, 60.0, 180.0)  # ... at once, after one and after three minutes; five minutes after the first try it is told (``meldingen.WACHT_S``)
GEEN_STURING_WACHT_S = 300.0  # while Pro only waits until something else is quiet: told after this plus the normal wait, so 15 minutes
STAND_HOUD_S = 90.0  # a control Pro did not have to write again for this long is no failed command any more
MELD_START_S = 90.0  # after a start the messages wait this long: the sources and batteries must have been looked at once before Pro can say that something is gone
STURING_VERS_S = 120.0  # a failed command counts as a problem while it failed within this time

ProConfigEntry = ConfigEntry["ProCoordinator"]

# the three units Pro publishes under the EMS Compute Unit Contract: key -> (section in the data, what it calculates)
CU_KEYS = ("plan", "verschil_vandaag", "verschil_totaal")
CU_SECTION = {"plan": "plan", "verschil_vandaag": "shadow", "verschil_totaal": "total"}
CU_TEXT = {"plan": "Het optimale batterijplan van Batterijplan Pro voor de komende uren op prijs, zon en geleerd verbruik: welke actie per kwartier.",
           "verschil_vandaag": "Voordeel van Batterijplan Pro vandaag: de netkosten van Nul op de Meter (een batterij die alleen zonoverschot opslaat en een tekort dekt, door Pro zelf berekend) min de kosten van Pro, op dezelfde gemeten stromen en prijzen (positief = Pro was goedkoper).",
           "verschil_totaal": "Voordeel van Batterijplan Pro over alle bewaarde dagen tegenover Nul op de Meter (de opbrengst van Pro)."}
CU_CADANS = (900, "elk kwartier, plus bij een wijziging van prijzen of instellingen")
CU_OWNER = "batterijplan_pro"
CU_DOMAIN = "batterij"


def _same(want: Any, got: Any) -> bool:
    """Is the value a control shows the value that was written? A number with a tolerance of 1."""
    try:
        return abs(float(want) - float(got)) < 1.0
    except (TypeError, ValueError):
        return str(want) == str(got)



def _short(text: Any) -> str:
    """A maker or model text for a proposal: letters, digits, space, dash and dot, at most 30 characters (it is only shown and, after the user confirmed, used as the brand and model of the added device)."""
    return re.sub(r"[^A-Za-z0-9 .\-]+", "", str(text or "")).strip()[:30]


GESCHIEDENIS_PAUZES = (60, 120, 420, 900, None)  # seconds to the next try of the fill from the history; after the last one it stops
NA_KWARTIER_S = 60.0  # so long after the end of the quarter of the start the history has all of it

class ProCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """One coordinator, push-driven (timers and state changes)."""

    config_entry: ProConfigEntry

    def __init__(self, hass: HomeAssistant, entry: ProConfigEntry) -> None:
        super().__init__(hass, _LOGGER, config_entry=entry, name=DOMAIN, update_interval=None)
        self._store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}")
        self._sstore: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}.shadow")  # the OLD single file of the shadow comparison: since 21-11-2026 only read (once, for the move), never written again
        self._nstore: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}.nom")  # the state of the shadow comparison and NOM, with the marker of the new layout
        self._ndays: dict[int, Store[dict[str, Any]]] = {}  # the day files ("slots") of the shadow comparison and NOM (see nomopslag.py), made when they are needed
        self._pstore: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}.peaks")
        self._wstore: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}.wear")
        self.report_made: str | None = None  # when the report page was last opened (set by the view in __init__.py); shown in the window Rapport en back-up
        self._xstore: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}.vermogen")  # the learned real power per battery unit
        self._astore: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}.acties")
        self._cstore: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}.capaciteit")
        self._vstore: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}.prijsverschil")
        self._ystore: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}.kostprijs")  # what the content of each battery cost
        self._kstore: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}.teruglevering")  # the kWh fed in per day (limits in kWh of the contract model)
        self._lstore: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}.lopend")  # the running quarter, for after a restart
        self._bstore: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, f"{DOMAIN}.backup")  # no entry id in the name: the back-up is still there when Pro is removed and added again
        self.backup_meta: dict[str, Any] = {}  # what the sensor shows about the latest back-up
        self._backup_items: dict[str, Any] | None = None  # the settings in it, for the question before Restore (what would change)
        self._bk_busy = False
        self._saver = opslag.Saver()  # what was handed to each store the last time: only what really changed is written
        self._slow_at = 0.0  # when the slow data was handed over the last time
        self._profile_snap: dict[str, Any] | None = None  # the learned profile as of the last slow write (the main file carries it, and is written more often for other reasons)
        self._weg_snap: dict[str, Any] | None = None  # the same for the absence profile
        self._cap_busy = False
        self._spr_busy = False
        self.engine: Engine | None = None
        self._unsub: list[Any] = []
        self._ctl_unsub: Any = None  # the listener for writes of another system to the control entities (``_sync_control_listener``)
        self._ctl_watch: list[str] = []
        self._busy = False
        self._rerun = False  # a recalculation was asked while one ran (e.g. the prices of tomorrow came in): run once more when it is done, instead of waiting for the next quarter
        self._recalc_pending = False
        self._last_push = 0.0
        self._herhaal_bezig, self._herhaal_na, self._herhaal_ctx = False, {}, Context()  # the repeated set points (``_repeat_round``): one context of its own, for all of them
        self._fast_busy, self._fast_last = False, 0.0  # tight Nul op de Meter: a fast control step runs (never two at once) and when the last one started
        self._price_id = ""
        self._epv: dict[int, float] = {}  # the solar forecast of the energy platform (kW per half hour) and when it was asked (monotonic)
        self._epv_at = 0.0
        self._epv_entries: list[str] = []  # (1.2.0) the config entries that forecast came from
        self._pf: list[dict[str, Any]] = []  # the price sources found (see price_found)
        self._pf_at = 0.0
        self._fetch_busy = False
        self._price_bad_since: float | None = None  # since when the preferred price source gives no prices ahead
        self._price_unsub: Any = None
        self._price_watched: list[str] = []
        self._fetched: dict[str, Any] = {"sleutel": "", "rijen": [], "deler": 1.0, "om": 0.0, "poging": 0.0}  # the rows of the last answer of a price action (see pricefetch.py): source, rows, divisor, when it worked, when it was tried
        self.book = apparaten.DeviceBook()  # the devices the user added, the choices for found batteries and the simulation; Pro's own storage
        self._dstore: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}.apparaten")
        self.mld = meldingen.Meldingen()  # messages to the mobile app: the choices of the user and what was told; Pro's own storage
        self._mstore: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}.meldingen")
        self.pauze_boek: dict[str, dict[str, Any]] = {}  # the batteries on pause: since when, and what Pro knows of them (see pauze.py); Pro's own storage
        self._pzstore: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}.pauze")
        self._hstore: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}.nomhist")  # hour history NOM quality (7 days, 1x/hour)
        self._demping = meldingen.Demping()
        self._meld_info: dict[str, dict[str, Any]] = {}  # per problem: what was known about it the last time it was seen (for the words of the message that it is over)
        self._meld_open = False  # the quiet time after the start is over: messages may go to the phone
        self._loopt_mono: float | None = None  # since when Pro really runs: its batteries and the grid meter are there
        self._start_ts = time.time()
        self._meld_nu: set[str] = set()  # the problems that exist now, told or not
        self._pogingen: dict[str, list[Any]] = {}  # unit -> [since, tries]: its whole command was written again
        self._standen: dict[str, list[Any]] = {}  # control -> [value Pro wants, since when it does not take it, when Pro wrote it last]
        self._een_niet: dict[str, float] = {}  # per battery: since when its control is gone while Pro steers the others
        self._geen_sturing_t0 = 0.0  # since when Steer is on and no battery is steered (the message "geen_sturing")
        self._sturing_fail: dict[str, float] = {}  # unit key -> when a command to it failed last (cleared when a command to it arrives)
        self._started_mono = time.monotonic()
        self.vorige_versie = ""
        self._test_at = 0.0
        self._test_res: dict[str, Any] | None = None
        self._sim_cache: tuple[Any, Any] = (None, None)  # (list, scenario) -> the result of the simulation
        self._bf: list[batteries.Found] = []  # the batteries found (see found_batteries)
        self._bf_rij: list[batteries.Found | None] = []  # the same, with the places that stay empty (None): what the unit keys are given to
        self._herkenbaar: dict[str, dict[str, Any]] = {}  # a device the user added -> the same battery as Pro finds it itself, when that way can be steered (``_zoek_herkenbaar``)
        self._bf_at = 0.0
        self._ac: dict[str, str] = {}  # power entity of a battery -> its sensor at the grid side
        self._pv: dict[str, tuple[tuple[str, ...], tuple[str, ...]]] = {}  # entity of a battery -> its own solar inputs
        self._verbinding: dict[str, str] = {}  # entity of a battery -> the sensor with the quality of its connection
        self._bf_log: Any = None
        self._missing: list[str] = []
        self._confirm_migrated = False
        self._wissel_gemeld = False  # (22-12-2026) the one message "Batterijen afwisselen is uitgezet" was given (kept in the storage)
        self._signature: tuple[Any, ...] = ()
        self.steer_requested = STEER_SHADOW  # the main switch now; every start begins in shadow and the stored choice is applied once Home Assistant has started
        self._mode_saved = STEER_SHADOW  # the choice of the user (Shadow / Steer), kept in Pro's own storage and restored after a restart
        self._steering = False  # Pro really steers now (requested and no other controller active)
        self._commanded = False  # Pro has written to the batteries since it started steering (so a release is due when it stops)
        self.blockers: list[str] = []
        self.started_on = dt_util.now().date().isoformat()  # the day Pro first started (kept in Pro's own storage)
        self.takeover: dict[str, Any] | None = None  # what was taken over once from 2.x (None = not decided yet)
        self.source_2x: tuple[str, str] | None = None  # (storage folder, entry id) of the learned data to read once; set by async_setup_entry, None = no 2.x
        self._lock = asyncio.Lock()  # one control cycle at a time (a tick, a change of a control and the main switch can arrive together)
        self._nu_wacht = False  # a cycle asked for by a change of a control, still waiting for its turn
        self._own_ctx: dict[str, None] = {}  # context ids of Pro's own writes, the newest last (see ``_own``)
        self._intended: dict[str, Any] = {}  # control entity -> the value Pro last wrote
        self._pending: dict[str, tuple[float, str, str, str, Any]] = {}  # control entity -> (since, got, before, unit, context): a reported foreign value that may still correct itself
        self._echoes = ander.Echo()  # what Pro wrote a moment ago: an old value reported back is no command of someone else
        self._written_units: set[str] = set()  # units Pro wrote to since it started steering (only those get a release)
        self.watch = shared_source.SourceWatch()  # when to tell a failed source in Home Assistant and when to take the message away
        self._put_back: dict[str, Any] = {}  # what the last hand-backs wrote: a late report of it is Pro's own too
        self._keuze_terug = False  # the choice Steer came back at the start (``ander.vals_alarm``) and still has to be kept
        self._put_back_tot = 0.0  # until when a set point that was handed back may still show its earlier power
        self._echo: tuple[float, dict[str, Any]] = (0.0, {})  # (until, what Pro had written) for ``ECHO_S``
        self.ander = ander.Ander()  # is something else steering the battery? A take-over while steering, Pro's own last forced action per unit
        self._ander_store: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}.ander")  # written only when that changes
        self._fstore: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}.fasegrens")  # only read
        self._ander_saved: tuple[Any, ...] | None = None
        self.herstel = herstel.Book()  # (12-12-2026) what the user had on a battery before Pro wrote to it, put back when Pro hands it over
        self._hbstore: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}.herstel")
        self._ander_zaai = False  # the first run with this memory for an installation that was steering: what the batteries stand on now is Pro's own
        self._away: dict[str, float] = {}  # unit key -> when it dropped out (a battery that is away for a moment, e.g. an ESPHome update: Pro waits, it does not stop)
        self._zelf_terug_t: dict[str, float] = {}  # unit key -> when Pro last tried to hand it back after its check
        self._back_until: dict[str, float] = {}  # unit key -> until when the values a returning battery restores are no conflict
        self._vlag: dict[str, overgenomen.Vlag] = {}  # unit key -> the flag of a battery that says another party steers it (overgenomen.py)
        self._uitgesteld: dict[str, tuple[float, str, str, Any]] = {}  # entity -> (when, unit, value before, context): a change on such a battery, judged after its flag has been read
        self._weer: set[str] = set()  # units whose whole command is written again after another party let go of them
        self._later_terug: set[str] = set()  # units Pro let go of while another party had them: handed back when it is done
        self._suite_at = 0.0
        self._estore: Store[dict[str, Any]] = Store(hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}.ems")  # koppeling v1.1: the last value of each shared datum (passed on after a restart)
        self._ems = {k: ems_koppeling.Eenheid(k) for k in ems_koppeling.KEYS}  # the shared data (only used while connected to the EMS)
        self.delen = ems_deler.Deler(self)  # the shared data that came with version 1.2.2
        self._ems_prof: dict[str, ems_koppeling.Eenheid] = {}  # (v1.2) per battery (``mt1``) the shared datum ``ems.batterij.profiel_<b>``: its profile and what other apps need to take it over
        self._ems_prof_bron: dict[str, list[dict[str, Any]]] = {}  # per battery the ``bronnen`` of that datum
        self._ems_temp: dict[str, ems_koppeling.Eenheid] = {}  # (v1.2 section 2) per battery with a temperature sensor the shared datum ``ems.batterij.celtemperatuur_<b>``
        self._ems_temp_bron: dict[str, list[dict[str, Any]]] = {}
        self._ems_temp_ts: dict[str, float] = {}  # per battery when its temperature was written (60 s, the Hoymiles 300 s)
        self._aan_bezig: dict[str, float] = {}  # (1.1.2) per device until when the switched-on entities are being loaded
        self._aan_herlaad: Any = None  # the planned reload of Pro after the button Aanzetten
        self.weet = weet.Weet(self, er, dr)  # what Pro knows for certain, for the second line under a setting
        self._temp_zoek: dict[str, tuple[float, Any]] = {}  # per unit the result of the search for its temperature sensor (kept 5 minutes)
        self._ems_temp_saved = 0.0  # the temperatures are kept at most every 15 minutes (one value more or less hardly matters after a restart)
        self._ems_poort = ems_poort.Poort()  # what goes to the sensors: a change at once, only other times once per five minutes
        self._ems_bewaard = 0.0  # when the shared data was kept (storage) by its own round the last time
        self._ems_prof_at = 0.0  # when the profiles were looked at the last time (at most once a minute)
        self._ems_info: dict[str, Any] = {"gevonden": False, "apps": [], "ems_namen": 0}  # is there something to connect to (looked at once a minute, also while not connected)
        self._ems_map: dict[str, str] = {}  # ems_naam -> entity id of the units of other apps (only built while connected)
        self._ems_scan_at = 0.0
        self._ems_at = 0.0  # when the shared data was calculated the last time
        self._ems_plan_seen: Any = None
        self._ems_ok_ts: dict[str, float] = {}
        self._cu: dict[str, dict[str, Any]] = {k: {"uitvoering": None, "succes": None, "duur": "n.v.t.", "status": "overgeslagen", "fout": "geen", "aantal": 0, "gebeurtenis": "herstel", "trigger": None}
                                               for k in CU_KEYS}  # runtime figures of the three published units (the health records)
        self.data = self._build_data()

    # ---- settings and sources (read only)
    @property
    def settings(self) -> dict[str, Any]:
        return {**DEFAULTS, **dict(self.config_entry.data), **dict(self.config_entry.options)}

    def setting_value(self, definition: Any) -> Any:
        """What a setting entity shows now."""
        if definition.runtime:
            return self._mode_saved  # the choice of the user: only the user changes it (a start, a reload or a dropped battery never shows Shadow)
        if definition.opt == CONF_ENERGY_TAX and self.engine is not None:
            return self.engine.energy_tax_now()  # empty = Pro's table: the screen shows the amount of this year
        return pro_settings.entity_value(definition, {**self.settings, **leveranciers.nog(self.settings, pro_settings.vandaag(self.hass))})  # (1.2.0) the amounts of the supplier profile that count today

    def clamp_setting(self, key: str, value: float) -> float:
        """The lowest level of a battery (the field in its pop-up) is never set lower than the battery itself keeps (read from the battery); 0 stays 0 = automatic."""
        m = re.fullmatch(r"(mt\d+)_soc_min", key)
        eng = self.engine
        if m is None or eng is None or eng.reading is None or not value or float(value) <= 0:
            return value
        held = next((u.cutoff_batt for u in eng.reading.units if u.key.lower() == m.group(1)), None)
        return max(float(value), float(held)) if held is not None else value

    def country(self) -> str:
        """The country the prices and the off-peak hours follow: the one chosen in the settings, else the country of Home Assistant."""
        return effective_country(self.settings, self.hass.config.country)

    def reload_signature(self) -> tuple[Any, ...]:
        """The settings that need a reload when they change (sources, battery adapter); everything else is applied live."""
        return tuple(self.settings.get(k) for k in pro_settings.RELOAD_KEYS)

    async def async_afwezig(self, van: str, tot: str) -> None:
        """The absence in Pro's own settings, both days at once ("" / "" = not away; no last day = until it is cleared)."""
        first, last = date.fromisoformat(van) if van else None, date.fromisoformat(tot) if tot else None  # an impossible date (30 February) is refused here
        if first and last and last < first:
            raise ValueError("afwezig_volgorde")
        await pro_settings.async_set_settings(self.hass, self.config_entry, {CONF_AWAY_FROM: van, CONF_AWAY_TO: tot}, "dienst zonder gebruiker")

    async def async_afwezig_achteraf(self, van: str, tot: str) -> dict[str, Any]:
        """Days that are over (at most 35 days back) were days away: they stay out of everything that learns and the house profile is built again without them."""
        eng = self.engine
        if eng is None:
            raise ValueError("afwezig_wacht")
        first, last = date.fromisoformat(van), date.fromisoformat(tot or van)  # an impossible date is refused here
        vandaag = dt_util.now().date()
        if last < first:
            raise ValueError("afwezig_volgorde")
        if last >= vandaag:
            raise ValueError("afwezig_voorbij")
        if (vandaag - first).days > 35:
            raise ValueError("afwezig_te_lang")
        dagen = {(first + timedelta(days=i)).isoformat() for i in range((last - first).days + 1)}
        res = eng.herbouw_profiel(dagen)
        if res["gelukt"]:
            eng.actions.add(time.time(), "afwezig_achteraf", "afwezig achteraf", value=len(dagen), unit="dagen",
                            why=f"{first.isoformat()} t/m {last.isoformat()}: huisprofiel opnieuw opgebouwd uit {res['dagen_gebruikt']} dagen, gemiddeld {res['verschil_w']} W verschil")
            self._save_now(urgent=True)
            self.request_recalculate()
        else:
            raise ValueError("afwezig_te_weinig")
        return res

    @callback
    def apply_settings(self) -> None:
        """Settings changed (dashboard, form): use them at once, recalculate, refresh every entity."""
        self.note_settings()
        if self.engine is not None:
            self.engine.pro = self.settings
            self._pauze_bij()
        self._push()
        self.request_recalculate()

    def _pauze_bij(self) -> None:
        """Keep what Pro stores of the paused batteries in step with the switches: since when, and what is needed to show them while they are away."""
        eng = self.engine
        if eng is None:
            return
        units = {u.key: u for u in getattr(eng.adapter, "units", ())}
        changed = False
        for key, opt in PAUSE_UNIT_KEYS.items():
            if not self.settings.get(opt):
                changed = self.pauze_boek.pop(key, None) is not None or changed
            elif key in units and key not in self.pauze_boek:
                u = units[key]
                self.pauze_boek[key] = {"sinds": int(time.time()), "device_id": u.device_id, "naam": u.name, "spec": pauze.bewaar(u)}
                self._pauze_stil(key)
                changed = True
        if changed:
            self._pzstore.async_delay_save(lambda: {"batterijen": self.pauze_boek}, 1)

    def _pauze_stil(self, key: str) -> None:
        """A battery goes on pause: what was wrong with it is not told as "it works again", and nothing of it stays open."""
        for k in [k for k in self._demping.told if k.endswith(f":{key}") or k == "geen_sturing"]:
            self._demping.told.discard(k)
            self._demping.last.pop(k, None)
        for d in (self._away, self._sturing_fail, self._een_niet, self._back_until):
            d.pop(key, None)
        self._meld_save()

    def _pauze_view(self, eng: Any) -> list[dict[str, Any]]:
        """The paused batteries for the screens and the report. ``vast``: Pro still holds a value on it and gives it back as soon as it can."""
        rows = {u.key: u for u in (eng.reading_alle.units if eng.reading_alle is not None else [])}
        out = []
        for u in getattr(eng.adapter, "units", ()):
            if u.key not in eng.pauze:
                continue
            rd = rows.get(u.key)
            bereikbaar = self._state(u.soc) not in (None, "unavailable", "unknown", "")
            out.append({"id": u.key, "naam": u.name, "sinds": (self.pauze_boek.get(u.key) or {}).get("sinds"), "capaciteit_kwh": round(u.nominal if not rd else rd.nominal, 2),
                        "soc": None if rd is None else rd.soc, "vermogen_w": None if rd is None else rd.power_w, "bereikbaar": bereikbaar, "vast": u.key in set(self.herstel.saved) | self._written_units})
        return out

    def note_settings(self, fallback: str = "onbekend") -> None:
        """Every change of the contract or a rule as a row in the action log: old, new, time and who (noted by the writer; else ``fallback``).
        The first time (no known values yet) only the values are noted. The log is written at once, so the known values survive a restart."""
        eng = self.engine
        if eng is None:
            return
        writers = pro_settings.take_writers(self.hass, self.config_entry.entry_id)
        new = self.settings
        if not eng.actions.stand:
            eng.actions.stand = {k: new.get(k) for k in pro_settings.CONTRACT_LOG_KEYS if k in new}
            changed = []
        else:
            ents = {d.opt: f"{d.platform}.{DOMAIN}_{d.key}" for d in pro_settings.SETTING_DEFS}
            changed = eng.actions.setting_changes(time.time(), eng.actions.stand, new, pro_settings.CONTRACT_LOG_KEYS, writers, fallback, ents.get)
        self._log_save()
        if changed:
            _LOGGER.info("Batterijplan Pro: contract or rules changed: %s", ", ".join(changed))

    def _log_save(self) -> None:
        eng = self.engine
        if eng is not None:
            self.hass.async_create_task(self._astore.async_save(eng.actions.to_dict()))

    # ---- the main switch (Shadow / Steer) and the control cycle
    # ---- is something else steering the battery?
    def _forced(self, eng: Engine) -> dict[str, str | None]:
        """Per steered unit that can be read: the forced charge or discharge the battery stands on now (None = at rest)."""
        out: dict[str, str | None] = {}
        for key, ctl in eng.control_map().items():
            action = ctl.get("action") or ctl.get("ctl_action")
            if not action or not self._steered_unit(key) or self._state(action) in (None, "unavailable", "unknown"):
                continue
            out[key] = ander.forced_action(ctl, self._state, **self._taal(eng, key))
        return out

    def _taal(self, eng: Engine, unit: str | None) -> dict[str, Any]:
        """For a battery with its own words for a forced action (Fox ESS, the EMS mode of GoodWe): how to read them, and from which value its power counts (under 1 W, also when the number is in kW)."""
        ext = eng.exts().get(unit or "")
        if not aansturing.eigen_woorden(ext):
            return {}
        actie, punt = ext.ctl["ctl_action"], ext.ctl.get("ctl_power_w") or ext.ctl.get("ctl_charge_w") or ""
        opties = list((self._attrs(actie) or {}).get("options") or [])
        eenheid = str((self._attrs(punt) or {}).get("unit_of_measurement") or "").lower()
        return {"woord": lambda v: aansturing.actie_woord(ext, v, opties), "stil": 0.001 if eenheid == "kw" or (not eenheid and ext.eenheid_besturing_w) else 1.0}

    def _opdracht(self, eng: Engine, unit: str, eid: str, waarde: Any) -> bool:
        """Is this new value of a control a command to charge or discharge?"""
        ctl, ext = eng.control_map().get(unit) or {}, eng.exts().get(unit)
        if ext is not None and profielen.eigenschap(ext, "stand_nodig") and ander.role_of(ctl, eid) == "ctl_setpoint_w" and (stand := ext.ctl.get("ctl_work_mode")):
            if self._state(stand) != aansturing.pick_option(ext, "sturen", list((self._attrs(stand) or {}).get("options") or [])):
                return False  # Sessy regulates itself in this mode and moves its set point: nobody gave a command
        return ander.is_command(ctl, eid, waarde, self._state, **self._taal(eng, unit))

    def _blockers(self, eng: Engine, now: float) -> list[str]:
        """Why Pro does not steer now. Also: begin again by itself after the quiet time of a take-over (at most once a day)."""
        a = self.ander
        forced: dict[str, str | None] = {} if self._steering else {k: v for k, v in self._forced(eng).items() if not self._overgenomen(k)}
        if self._ander_zaai and forced:
            for key, action in forced.items():
                a.zaai(key, action)
            self._ander_zaai = any(self._steered_unit(k) and k not in a.eigen for k, c in eng.control_map().items() if c.get("action") or c.get("ctl_action"))
        for key, action in forced.items():
            if action is None:
                a.rust(key)
        if not self._steering and a.mag_hervatten(now, forced):
            a.hervat(dt_util.now().date().isoformat())
            self._log_note(lambda: eng.actions.add(now, "modus", "weer vanzelf na 30 rustige minuten"))
        reason = a.blokkade(now, self._steering, forced)
        a.vraag_fase(now)  # quiet long enough: the question is there from now on (kept)
        self._ander_save()
        return [reason] if reason else []

    def _blokkade_uitleg(self, eng: Engine) -> dict[str, Any] | None:
        """With a blockade, for the status card and the report: what each battery stands on, what the user can do, and from when Pro begins when it only waits."""
        return None if self._steering or self.steer_requested != STEER_ACTIVE else self._ander_uitleg(eng)

    def _unit_namen(self, eng: Engine) -> dict[str, str]:
        return {u.key: str(getattr(u, "name", "") or u.key) for u in getattr(eng.adapter, "units", ())}

    def _actie_woord(self, eng: Engine, unit: str, entity: str, waarde: Any) -> str | None:
        """An option of the action control of this battery as "charge", "discharge" or "stop", also with the words of another brand; None = not known."""
        ctl, ext = eng.control_map().get(unit) or {}, eng.exts().get(unit)
        if ander.role_of(ctl, entity) not in ander.ACTION_ROLES:
            return None
        if str(waarde).lower() in ander.WORKING:
            return str(waarde).lower()
        if ext is not None:
            opties = list((self._attrs(entity) or {}).get("options") or [])
            for w in (*ander.WORKING, "stop"):
                if (o := aansturing.pick_option(ext, w, opties)) is not None and o == waarde:
                    return w
        return "stop" if str(waarde).lower() in ("stop", "idle", "standby", "stand_by") else None

    def _ander_uitleg(self, eng: Engine) -> dict[str, Any] | None:
        exts, staat = eng.exts(), {}
        for key, ctl in eng.control_map().items():
            actie, ext = ctl.get("ctl_action"), exts.get(key)
            if actie and ext is not None and self._steered_unit(key):  # another brand has its own words for it
                opties = list((self._attrs(actie) or {}).get("options") or [])
                staat[key] = next((w for w in ander.WORKING if (o := aansturing.pick_option(ext, w, opties)) is not None and o == self._state(actie)), None)
        uit = self.ander.uitleg(time.time(), self._forced(eng), staat)
        if uit is not None:
            namen = self._unit_namen(eng)
            uit["batterijen"] = [{**b, "naam": namen.get(b["id"], b["id"])} for b in uit["batterijen"]]
        return uit

    # ---- Pro stepped out: what changed, and the question whether Pro may steer again (``vraag``), on the overview and on the phone
    def _vraag_wijziging(self, eng: Engine, now: float, unit: str, entity: str, oud: Any, nieuw: Any, context: Any) -> None:
        """Something else changed a control while (or right after) Pro stepped out: kept for the words of the message. Who only as a user or an automation, never a name."""
        v = self.ander.vraag
        if v is None or v.stand != "open" or not unit:
            return
        rol = ander.role_of(eng.control_map().get(unit) or {}, entity)
        if rol in ander.ACTION_ROLES:
            oud, nieuw = self._actie_woord(eng, unit, entity, oud), self._actie_woord(eng, unit, entity, nieuw)
        v.wijzig(now, unit, entity, rol, oud, nieuw, str((self._attrs(entity) or {}).get("unit_of_measurement") or "W"), vraag.wie_van(pro_settings.door_from_context(self.hass, context, ems=self.ems_aan)))

    def _vraag_info(self, eng: Engine, now: float) -> dict[str, Any]:
        """What the words need beside the changes: the names, what each battery still stands on and from when Pro begins by itself."""
        uitleg = self._ander_uitleg(eng) or {}
        return {"now": now, "tz": eng.tz, "namen": self._unit_namen(eng), "staat": {b["id"]: b["staat"] for b in uitleg.get("batterijen") or []}, "begint": uitleg.get("begint"), "stil": self.ander.stil(now)}

    def _vraag_view(self, eng: Engine) -> dict[str, Any] | None:
        """For the overview: that Pro stepped out, or the question, in every language. Not when Pro steers, and gone as soon as it was answered."""
        now = time.time()
        fase = None if self._steering else self.ander.vraag_fase(now)
        v = self.ander.vraag
        return None if fase is None or v is None else vraag.beeld(fase, v, self._vraag_info(eng, now))

    def _vraag_berichten(self, eng: Engine, now: float, lang: str) -> list[dict[str, Any]]:
        """What goes to the phone now: that Pro stepped out, the question (each once per time Pro steps out, with the same tag), that Pro steers again, or only taking away what still stands there."""
        a, m, v = self.ander, self.mld, self.ander.vraag
        if v is None:
            return []
        uit: list[dict[str, Any]] = []
        aan = "gestopt" in m.actief()

        def meld(fase: str) -> None:
            uit.append(meldingen.vraag_bericht(fase, v, self._vraag_info(eng, now), lang))
            v.naar = sorted({*v.naar, *m.toestellen})

        if self._steering or v.stand == "weer":
            if self._steering:
                if v.verteld and aan:
                    meld("weer")
                weg = [d for d in v.naar if not (v.verteld and aan and d in m.toestellen)]
                if weg:
                    uit.append(meldingen.weg_bericht("gestopt", weg))
                a.vraag = None
        elif v.stand != "open":
            if v.naar:
                uit.append(meldingen.weg_bericht("gestopt", v.naar))
                v.naar = []
        elif aan:
            fase = a.vraag_fase(now)
            if fase == "vraag" and "vraag" not in v.verteld:
                meld("vraag")
                v.verteld.append("vraag")
            elif fase == "stop" and not v.verteld and now - v.t >= VRAAG_WACHT_S:
                meld("stop")
                v.verteld.append("stop")
        self._ander_save()
        return uit

    async def async_antwoord(self, vraag_id: str, keuze: str, van: str) -> bool:
        """The answer of the user on the question. Only for the question that is there now, and only while it is quiet: an old message, a second tap, or a command of something else just before it changes nothing."""
        eng, a = self.engine, self.ander
        now = time.time()
        if eng is None or a.vraag is None or a.vraag.id != vraag_id or keuze not in ("ja", "nee") or self._steering or a.vraag_fase(now) != "vraag":
            _LOGGER.debug("Batterijplan Pro: an answer that belongs to no question that is open now")
            return False
        if keuze == "ja":
            self.steer_requested = self._mode_saved = STEER_ACTIVE
            a.ja([k for k in eng.control_map() if self._steered_unit(k)])
        else:
            a.nee()
        ja = keuze == "ja"
        self._log_note(lambda: eng.actions.add(now, "modus", "mag Pro weer sturen: ja" if ja else "mag Pro weer sturen: nee", why=f"antwoord van een gebruiker ({van})"))
        self._ander_save()
        self._save_now(urgent=True)
        await self._control()
        return True

    @callback
    def _telefoon_antwoord(self, event: Event) -> None:
        """A button on a message of the mobile app. Every app on every phone uses this event: only the codes of Pro itself count."""
        a = vraag.antwoord_van((event.data or {}).get("action"))
        if a is not None:
            self.hass.async_create_task(self.async_antwoord(a[1], a[0], "telefoon"))

    def _ander_save(self) -> None:
        """Write the memory of ``ander`` only when it changed (own actions, a take-over): a few dozen small writes a day at most."""
        key = self.ander.stored_key()
        if key != self._ander_saved:
            self._ander_saved = key
            self._ander_store.async_delay_save(self.ander.to_dict, 1)

    def _own(self, ctx_id: str) -> None:
        self._own_ctx[ctx_id] = None
        while len(self._own_ctx) > 400:
            del self._own_ctx[next(iter(self._own_ctx))]

    def _own_actions(self, eng: Engine, cmds: list[Any]) -> None:
        """Remember the forced actions Pro writes, per unit (so a battery that stands on Pro's own command after a restart is not taken for someone else's)."""
        actions = {c.get("action") or c.get("ctl_action"): k for k, c in eng.control_map().items() if c.get("action") or c.get("ctl_action")}
        for c in cmds:
            unit = actions.get(c.entity_id)
            if unit is not None:
                waarde, taal = c.data.get("option", c.data.get("value")), self._taal(eng, unit)
                self.ander.eigen_commando(unit, taal["woord"](waarde) if taal else waarde)
        self._ander_save()

    def _ander_log(self, eng: Engine, now: float, context: Any, why: str) -> None:
        """A line in the action log (Report): which value someone else changed, from what to what, and who."""
        w = self.ander.wat
        if w is None:
            return
        door = pro_settings.door_from_context(self.hass, context, ems=self.ems_aan)
        w["door"] = door
        self._log_note(lambda: eng.actions.add(now, "blokkade", "iets anders stuurt", entity=w["entiteit"], value=f"{w['oud']} naar {w['nieuw']}", why=f"door {door}; {why}", unit=w["eenheid"]))
        uid = getattr(context, "user_id", None)
        row = eng.actions.rows[-1] if eng.actions.rows else None

        async def naam() -> None:  # the name of the user, only for the log
            try:
                user = await self.hass.auth.async_get_user(uid)
            except Exception:  # noqa: BLE001
                return
            if user is None or not user.name or row is None:
                return
            w["door"] = f"gebruiker: {user.name}"
            row["waarom"] = f"door {w['door']}; {why}"

        if uid and door == "gebruiker":
            self.hass.async_create_task(naam())

    @property
    def steer_active(self) -> str:
        return STEER_ACTIVE if self._steering else STEER_SHADOW

    async def async_set_runtime(self, key: str, value: Any, gebruiker: bool = False) -> None:
        """``gebruiker``: a user did it himself (not an automation or another app): only then off and on again lets Pro take a battery over from someone else (``ander``)."""
        if key != CONF_STEER_MODE or value not in (STEER_SHADOW, STEER_ACTIVE):
            raise ValueError(f"{key}={value} is not a runtime setting")
        was_aan = self._mode_saved == STEER_ACTIVE
        self.steer_requested = value
        self._mode_saved = value
        self._save_now(urgent=True)  # the choice is kept
        units = [k for k in self.engine.control_map() if self._steered_unit(k)] if self.engine is not None else []
        self.ander.schakelaar(value == STEER_ACTIVE, was_aan, gebruiker, units)  # using the switch is a fresh start after a take-over
        self._ander_save()
        await self._control()  # a change takes effect at once; leaving Steer hands the batteries back immediately

    # ---- back-up of Pro's own settings (the buttons Back-up, Restore and Standard values): only Pro's own entry and Pro's own storage
    async def async_button(self, key: str) -> None:
        if self._bk_busy:
            return
        self._bk_busy = True
        try:
            if key == "backup_maken":
                await self.async_backup("handmatig")
            elif key == "backup_terugzetten":
                await self.async_restore()
            elif key == "afstelling_standaard":
                await self.async_reset_tuning()
            elif key == "nom_leren_reset":
                await self.async_reset_nom_leren()
        finally:
            self._bk_busy = False

    async def async_backup(self, reason: str, latest: bool = True) -> None:
        body = backup.make(backup.collect(self.settings), dt_util.now().isoformat(timespec="seconds"), reason)
        data = backup.add(await self._bstore.async_load(), body, latest)
        await self._bstore.async_save(data)
        self._backup_gelezen(data)
        self.async_update_listeners()

    def _backup_gelezen(self, data: dict[str, Any] | None) -> None:
        self.backup_meta = backup.meta(data)
        self._backup_items = backup.clean((data or {}).get("laatste")) if isinstance(data, dict) else None

    def vraag_view(self) -> dict[str, Any]:
        """What the settings window has to know before it asks "is this what you want": what Restore would change, whether Pro learned anything about
        Zero Grid (that is lost with a reset), the rules that change along with another kind of contract (also to put them back), and since which day the supplier profile changes along by itself. Never kept in the history."""
        nu = self.settings
        return {"verschil": backup.verschil(nu, self._backup_items) if self._backup_items is not None else None,
                "geleerd": bool(self.engine is not None and self.engine.geleerd()),
                "contractregels": {soort: pro_settings.rules_for_switch(nu, {pro_settings.C.CONF_CONTRACT: soort}) for soort in pro_settings.C.RULES_PER_CONTRACT}, "profiel_dag": str(nu.get(pro_settings.C.CONF_PROFILE_DAY) or ""),
                "ingevuld": [d.key for d in pro_settings.SETTING_DEFS if d.key in INGEVULD and d.opt in self.config_entry.options]}

    async def async_automatisch(self, velden: Any, door: str = "") -> None:
        """Put settings whose standard depends on the country back, in one write (settings.automatisch)."""
        await pro_settings.async_set_settings(self.hass, self.config_entry, pro_settings.automatisch(self.settings, velden, self.hass.config.country), door)

    async def async_restore(self) -> None:
        items = backup.clean((await self._bstore.async_load() or {}).get("laatste"))
        if items is None:
            _LOGGER.warning("Batterijplan Pro: restore not possible, there is no back-up yet")
            return
        await self.async_backup("voor terugzetten", latest=False)  # a copy of what is now in use, the latest back-up stays what it was
        await pro_settings.async_set_settings(self.hass, self.config_entry, backup.changes(self.settings, items), "Pro zelf (Back-up terugzetten)", couple=False)  # the back-up puts back its own rules
        _LOGGER.info("Batterijplan Pro: settings put back from the back-up of %s", self.backup_meta.get("gemaakt"))

    async def async_reset_nom_leren(self) -> None:
        """Terug naar standaard for the self-learning regulation: the standard values, learning from the beginning (a line in the log of the report)."""
        if self.engine is not None:
            self.engine.reset_tuner(time.time())
            self._save_now()
        self.async_update_listeners()  # the button on the screen is grey at once: nothing learned any more
        _LOGGER.info("Batterijplan Pro: the learned regulation values are back to standard")

    async def async_reset_tuning(self) -> None:
        await self.async_backup("voor standaardwaarden")  # first a back-up, so this can be undone with Restore
        await pro_settings.async_set_settings(self.hass, self.config_entry, backup.changes(self.settings, backup.clean({"items": backup.standard()}) or {}), "Pro zelf (standaardwaarden)")
        if self.engine is not None:
            self.engine.reset_tuner(time.time())
        self.async_update_listeners()
        _LOGGER.info("Batterijplan Pro: tuning back to the standard values")

    async def _control(self, fast: bool = False) -> None:
        if not fast:
            self._watch_battery()
        """One control cycle: compute what the batteries should do and show it; send it only when Pro really steers. Never two at once. ``fast``: started by a new reading of the grid meter:
        the same computation and the same writes, but the screen data is only rebuilt when it is a few seconds old (the ten second tick does that)."""
        async with self._lock:
            self._nu_wacht = False  # this cycle reads from here on: a change after this asks for a next one
            await self._control_locked(fast)

    async def _control_locked(self, fast: bool = False) -> None:
        eng = self.engine
        if eng is None:
            return
        self._sync_control_listener()
        self._lees_vlaggen(eng, time.time())
        self._beoordeel_uitgesteld(eng, time.time())
        if self._steering:
            self._check_pending(eng, time.time())
        prev_blockers = list(self.blockers)
        self.blockers = self._blockers(eng, time.time())
        self._log_note(lambda: eng.actions.add(time.time(), "blokkade", ",".join(self.blockers) or "geen", why="was: " + (",".join(prev_blockers) or "geen"))
                       if sorted(prev_blockers) != sorted(self.blockers) and self.steer_requested == STEER_ACTIVE else None)
        want = self.steer_requested == STEER_ACTIVE and not self.blockers
        if self._steering and not want:  # fall back to doing nothing at once; hand back what Pro forced
            await self._stop_steering()
        elif want and not self._steering:
            self._steering = True
            self.ander.begin()
            eng.nom.reset()
            self._log_note(lambda: eng.actions.add(time.time(), "modus", "sturen gestart"))
        await self._give_back_pending(eng)
        now = time.time()
        self._track_away(eng, now)
        if self._steering and self.ander.over:  # what someone else left on these batteries is Pro's from here on: written over, stopped at a release, and never put back
            self._written_units |= self.ander.neem_over({u for u in self.ander.over if self._steered_unit(u) and u not in self._away and not self._overgenomen(u)}, self._forced(eng))
            self._ander_save()
        if self._mode_saved == STEER_SHADOW:
            eng.ronde_stop()  # the user chose Shadow: a running maintenance round is let go of at once (a blockade or a restart only pauses it)
        eng.opnieuw = self._poging(eng, now)
        if self._steering:
            eng.opnieuw |= self._weer - set(self._away)  # just back from the other party
        eng.zelf_weg = set(self._away)
        _intent, cmds = eng.control_step(now, self._steering)
        if eng.maint_vies:
            eng.maint_vies = False
            self._save_now()  # the step of the maintenance round: a restart in the middle goes on from there
        if eng.zelf.vies or eng.eigengrens.vies:
            eng.zelf.vies = eng.eigengrens.vies = False
            self._save_now()  # the result of a check
        away = set(self._away) if self._steering else set()
        cmds = [c for c in cmds if c.unit not in eng.wacht]  # another party has this battery: nothing is written to it
        cmds = [c for c in cmds if c.unit not in away  # a battery that is away gets nothing written (it is not there; it is written again as soon as it is back) ...
                or (c.unit in eng.uit and self._state(c.entity_id) not in (None, "unavailable", "unknown"))]  # ... except (29-11-2026) the stop of a battery that is left out and whose controls still answer
        if self._steering and cmds and self._pending:  # each command of an Indevolt switches its mode by itself: while it is not clear who changed that mode, no new charge or discharge (a stop may)
            wacht = {k for k, x in eng.exts().items() if profielen.stopknop(x) and x.ctl.get("ctl_work_mode") in self._pending}
            cmds = [c for c in cmds if c.unit not in wacht or c.domain == "button"]
        if self._steering and cmds:
            ctx = Context()
            self._own(ctx.id)
            had = {c.entity_id: self._intended.get(c.entity_id) for c in cmds}
            for c in cmds:  # what Pro expects to find afterwards: a different value from someone else is a conflict
                value = c.data.get("value", c.data.get("option", {"turn_on": "on", "turn_off": "off"}.get(c.service)))
                if c.domain == "button":
                    continue  # the state of a button is a moment, not a value to keep an eye on
                self._intended[c.entity_id] = value
                self._echoes.wrote(time.time(), c.entity_id, value, self._state(c.entity_id) if had[c.entity_id] is None else None)
            self._richting_volgt(eng, cmds)
            if self.herstel.capture({c.unit for c in cmds if c.unit}, eng.control_map(), eng.exts(), self._state, self._attrs, self.ander.eigen, self.ander.geerfd) or self.herstel.proef_nieuw():
                await self._hbstore.async_save(self.herstel.to_dict())  # before the first write: a crash right after it still has what the user had
            self._own_actions(eng, cmds)
            sent: list[Any] = []
            gevraagd = {c.unit for c in cmds if c.unit}
            eng.vraag_noteren(gevraagd, now)
            n_sent = await actuator.async_send(self.hass, cmds, self._allowed_control(), steering=True, context=ctx, done=sent)
            self._note_failed(cmds, sent, now)
            if eng.zelf.unit in gevraagd:
                eng.zelf.verzonden(eng.zelf.unit, all(c in sent for c in cmds if c.unit == eng.zelf.unit), now)
            self._note_standen(sent, had, now)
            self._stand_volgt(eng, sent)
            for key in gevraagd - {c.unit for c in sent}:
                if eng.nr.tempos.get(key) is not None:
                    eng.nr.vraag_terug(key)
            for c in cmds:  # (13-12-2026, GH-18) what was not sent is not expected either: the battery still shows the earlier value
                if c not in sent:
                    if had[c.entity_id] is None:
                        self._intended.pop(c.entity_id, None)
                    else:
                        self._intended[c.entity_id] = had[c.entity_id]
            self._weer -= {c.unit for c in sent}
            if n_sent:
                eng.commit_sent(sent, now)  # the pace of the writes counts from what was really sent
                self._log_note(lambda: [eng.actions.command(time.time(), c.entity_id, f"{c.domain}.{c.service}", c.data.get("value", c.data.get("option")), c.why, c.unit) for c in cmds])
                self._commanded = True
                self._written_units |= {c.unit for c in cmds if c.unit}
                self.ander.geschreven({c.unit for c in sent if c.unit})
        if not fast or time.time() - self._last_push >= FAST_PUSH_S:
            self._push()

    def _start_pending(self) -> list[str]:
        """The saved choice is Steer, but Pro is not up yet (right after a start): shown as 'starting', not as Shadow."""
        return ["start"] if self._mode_saved == STEER_ACTIVE and self.steer_requested != STEER_ACTIVE and self.ander.conflict is None else []

    def _waiting(self) -> list[dict[str, Any]]:
        """The batteries Pro waits for now (away, e.g. during an update), with the time they dropped out. Only while Pro steers."""
        return [{"id": k, "sinds": int(t0)} for k, t0 in sorted(self._away.items())] if self._steering else []

    def _unit_entities(self, eng: Engine) -> dict[str, list[str]]:
        """Per unit key the entities that tell whether the battery is there: its control entities and its state of charge."""
        return {u.key: [e for e in (u.ctl_mode, u.ctl_action, u.ctl_charge_w, u.ctl_discharge_w, u.soc, *(u.ext.ctl.values() if u.ext is not None else ())) if e and ":" not in e] for u in eng.adapter.units}  # (not "device:<id>" or : those are no entities and would count as "away" for ever)

    def _unit_of(self, eng: Engine, entity_id: str) -> str | None:
        for key, ents in self._unit_entities(eng).items():
            if entity_id in ents:
                return key
        return None

    def _steered_unit(self, key: str) -> bool:
        opt = STEER_UNIT_KEYS.get(key)
        on = bool(self.settings.get(opt, True)) if opt else True
        return on and (self.engine is None or self.engine.can_steer(key))  # a found battery that is not confirmed is never steered

    def _sturing_view(self, eng: Engine) -> dict[str, Any]:
        """(21-12-2026) How many of Pro's batteries are steered now, and for each one that is not, why (code, see ``aansturing.not_steered_reason``). Shown only: the knoppenbalk, the report and the message "geen_sturing"."""
        units = [u for u in getattr(eng.adapter, "units", ()) if u.key not in eng.pauze]  # a paused battery is no battery that "is not steered"
        niet: list[dict[str, Any]] = []
        for u in units:
            if self._steered_unit(u.key):
                if u.key in eng.wacht:
                    niet.append({"id": u.key, "naam": str(getattr(u, "name", "") or u.key), "reden": "leverancier_nu"})
                elif eng.zelf_nodig(u.key):  # Pro checks this battery first, or the check was not good: not steered yet
                    niet.append({"id": u.key, "naam": str(getattr(u, "name", "") or u.key), "reden": "zelfcontrole_fout" if (eng.zelf_view(u.key) or {}).get("stand") == "fout" else "zelfcontrole"})
                continue
            opt = STEER_UNIT_KEYS.get(u.key)
            code = aansturing.not_steered_reason(u, switch_on=bool(self.settings.get(opt, True)) if opt else True, confirmed=eng.confirmed(u.key),
                                                 off=self._besturing_uit(u.device_id) if getattr(u, "device_id", "") else None, dubbel=eng.dubbel_van(u.key) is not None, alleen=eng.niet_alleen(u.key)) or "onbekend"
            niet.append({"id": u.key, "naam": str(getattr(u, "name", "") or u.key), "reden": code})
        return {"totaal": len(units), "gestuurd": len(units) - len(niet), "niet": niet}

    def _track_away(self, eng: Engine, now: float) -> None:
        """A battery that drops out for a moment (an ESPHome update, a restart of the battery) is no conflict and no reason to leave Steer: Pro keeps the
        choice, shows 'waiting for batteries', writes nothing to it and writes its values again when it is back. The times go in the action log."""
        exts = eng.exts()
        away = {k: [e for e in ents if self._state(e) in (None, "unavailable", "unknown") and e not in aansturing.mag_weg(exts.get(k), self._state)] for k, ents in self._unit_entities(eng).items()}
        away = {k: v for k, v in away.items() if v and self._steered_unit(k)}
        logging_on = self._steering and self.steer_requested == STEER_ACTIVE
        hm = lambda t: datetime.fromtimestamp(t, dt_util.now().tzinfo).strftime("%H:%M:%S")  # noqa: E731
        ents_of = self._unit_entities(eng)
        for k in away:
            if k not in self._away:
                self._away[k] = now
                for e in ents_of.get(k, []):
                    self._intended.pop(e, None)
                if logging_on:
                    self._log_note(lambda k=k: eng.actions.add(now, "wacht", "batterij weg", why=f"weg {hm(now)}: Pro wacht, de schakelaar blijft op Sturen", unit=k))
        for k in list(self._away):
            if k not in away:
                t0 = self._away.pop(k)
                self._back_until[k] = now + BACK_GRACE_S
                if logging_on:
                    self._log_note(lambda k=k, t0=t0: (eng.actions.add(now, "wacht", "batterij terug", why=f"weg {hm(t0)}, terug {hm(now)} ({int(now - t0)} s): Pro schrijft zijn waarden opnieuw", unit=k), eng.actions.forget_values()))

    @staticmethod
    def _log_note(fn: Any) -> None:
        """Write to the action log; a failing log never disturbs the control cycle (the log only writes things down)."""
        try:
            fn()
        except Exception:  # noqa: BLE001
            _LOGGER.debug("action log failed", exc_info=True)

    async def _stop_steering(self) -> None:
        eng = self.engine
        self._steering = False
        others = set(self.ander.conflict["eenheden"]) if self.ander.conflict else set()  # a unit someone else changed is left alone: Pro does not overwrite it
        if eng is not None:
            why = f"niet geschreven naar {', '.join(sorted(others))}: daar stuurt iets anders" if others else ""
            self._log_note(lambda: (eng.actions.add(time.time(), "vrijgave", "sturen gestopt" if self._commanded else "sturen gestopt, niets geschreven", why=why), eng.actions.forget_values()))
        if eng is not None:
            others -= self._zelf_eigen(eng, others)
            eng.zelf.los(others)
            self.herstel.drop(others)  # the other controller owns that unit now: what was kept is not written over its values
            units = (self._written_units | set(self.herstel.saved)) - others
            if self._mode_saved != STEER_SHADOW:  # not the user's own choice: nothing is written to a battery another party has now, also not what was kept
                self._later_terug |= units & eng.wacht
                units -= eng.wacht
            if units:
                await self._give_back(eng, units)
            else:
                eng.nom.reset()
                if others:
                    await self._hbstore.async_save(self.herstel.to_dict())
        self._commanded = False
        self.ander.klaar()
        self._written_units = set()
        self._echo = (time.time() + ECHO_S, dict(self._intended))
        self._intended = {}
        self._echoes.clear()
        self._pending.clear()

    def _zelf_eigen(self, eng: Engine, others: set[str]) -> set[str]:
        """Something else changed a battery that Pro is checking, but only a power: the order to charge or discharge is still Pro's own, so Pro stops it and hands the battery back."""
        wat = self.ander.wat or {}
        rol = {e: r for r, e in (eng.terug_map().get(wat.get("eenheid") or "") or {}).items() if e}.get(wat.get("entiteit"))
        return {k for k in others if k in eng.zelf.open and k == wat.get("eenheid") and rol in {"charge_w", "discharge_w", "ctl_charge_w", "ctl_discharge_w", "ctl_power_w"}}

    async def _give_back(self, eng: Engine, units: set[str], reset: bool = True) -> None:
        """Hand ``units`` back: what the user had before Pro's first write (``herstel``), else only the stop of Pro's own command. What could not be written stays kept."""
        control = eng.terug_map()
        units = units & set(control)
        if not units or eng.uitval_nu:  # a power cut: nothing is written, what is kept stays
            if reset:
                eng.nom.reset()
            return
        cmds = self.herstel.commands(eng.release_commands(units, reset), units, control, eng.terug_exts(), self._state, self._attrs)
        sent: list[Any] = []
        if cmds:
            ctx = Context()
            self._own(ctx.id)
            self._put_back_tot = time.time() + ECHO_S
            for c in cmds:
                self._put_back[c.entity_id] = c.data.get("value", c.data.get("option"))
            await actuator.async_send(self.hass, cmds, {e for ctl in control.values() for e in ctl.values() if e}, steering=False, release=True, context=ctx, done=sent)
            for c in sent:
                if c.unit in eng.memos:
                    eng.memos[c.unit].po.clear()  # handed back: a sequence starts at the beginning again
            for c in sent:
                taal = self._taal(eng, c.unit)
                if c.why.endswith("restore") and (taal["woord"](c.data.get("option")) if taal else str(c.data.get("option")).lower()) in ander.WORKING:
                    self.ander.eigen[c.unit] = None  # a forced action the user had is back: not Pro's
            self._own_actions(eng, [c for c in sent if not c.why.endswith("restore")])  # what was put back is the user's, not a command of Pro
        self.herstel.done(units, cmds, sent, self._state)
        for u in {u for u in units & eng.zelf.open if all(c in sent for c in cmds if c.unit == u)}:  # what Pro did for its check is gone
            eng.zelf.los([u])
            eng.memos.pop(u, None)
        self._written_units -= units
        await self._hbstore.async_save(self.herstel.to_dict())

    async def _give_back_pending(self, eng: Engine) -> None:
        """A battery that is switched to "do not steer", and, while the choice is Shadow, whatever is still kept (after a crash or a battery that was away): handed back now."""
        units = {k for k in set(self.herstel.saved) | self._written_units if (k in STEER_UNIT_KEYS and not self.settings.get(STEER_UNIT_KEYS[k], True)) or eng.geblokkeerd(k) or eng.vrij_te_geven(k) or eng.wijkt(k)}  # and one that is held back since
        if not self._steering and self._mode_saved == STEER_SHADOW:
            units |= set(self.herstel.saved)
        if self._steering:
            self._later_terug.clear()
        else:
            nu = {u for u in self._later_terug if not self._overgenomen(u)}
            units |= nu
            self._later_terug -= nu
        control = eng.terug_map()
        for u in [u for u in eng.zelf.open if eng.zelf_terug(u) and u in control and u not in eng.wacht and time.time() - self._zelf_terug_t.get(u, 0.0) >= ZELF_TERUG_S]:  # a check that is over, also after a crash
            if any(self._state(e) not in (None, "unavailable", "unknown") for e in self._unit_entities(eng).get(u, [])):
                self._zelf_terug_t[u] = time.time()
                self._written_units.add(u)
                units.add(u)
        units = {u for u in units & set(control) if u in self._written_units or any(self._state(e) not in (None, "unavailable", "unknown") for e in self.herstel.saved.get(u, {}))}
        if not units:
            return
        await self._give_back(eng, units, reset=False)
        for u in units:
            for e in self._unit_entities(eng).get(u, []):
                self._intended.pop(e, None)  # handed back: what the user does with it now is no conflict
        self._echo = (time.time() + ECHO_S, dict(self._echo[1]) if time.time() < self._echo[0] else {})

    async def _energy_net_entities(self) -> list[str]:
        """The statistics of the grid connection in the energy settings of Home Assistant (both layouts: flat, or lists of flows); [] without them."""
        try:
            from homeassistant.components.energy.data import async_get_manager  # noqa: PLC0415
            manager = await async_get_manager(self.hass)
            out: list[str] = []
            for src in (getattr(manager, "data", None) or {}).get("energy_sources", []):
                if src.get("type") != "grid":
                    continue
                for row in (src, *(src.get("flow_from") or []), *(src.get("flow_to") or []), *(src.get("power") or [])):
                    out += [str(row[k]) for k in ("stat_energy_from", "stat_energy_to", "stat_rate") if row.get(k)]
            return out
        except Exception:  # noqa: BLE001 - the energy settings are optional
            _LOGGER.debug("Batterijplan Pro: no grid meter from the energy settings", exc_info=True)
            return []

    async def _fase_sensoren(self) -> dict[int, str]:
        """The power per phase of the grid meter: {1: entity, ...}; {} when there is none. First the device of the grid meter in the energy settings of Home Assistant, else the device of the
        grid sensor chosen in Pro (GH-18)."""
        stats = await self._energy_net_entities()
        try:
            reg = er.async_get(self.hass)

            def apparaat(eid: str) -> str | None:
                e = reg.async_get(eid) if eid else None
                return e.device_id if e is not None else None

            def fasen_van(device_id: str) -> dict[int, str]:
                out: dict[int, str] = {}
                for e in sorted(er.async_entries_for_device(reg, device_id), key=lambda x: x.entity_id):
                    p = fasegrens.fase_van(e.entity_id, (getattr(e, "original_name", None), getattr(e, "translation_key", None), getattr(e, "unique_id", None)),
                                           getattr(e, "device_class", None) or getattr(e, "original_device_class", None), getattr(e, "unit_of_measurement", None))
                    if p:
                        out.setdefault(p, e.entity_id)
                return out

            uit_energie = [fasen_van(d) for d in dict.fromkeys(apparaat(s) for s in stats) if d]
            beste = max(uit_energie, key=len, default={})
            if beste:
                return beste
            net = apparaat(str(self.settings.get(CONF_SENSOR_NET) or ""))
            return fasen_van(net) if net else {}
        except Exception:  # noqa: BLE001 - without a registry there is nothing to find
            return {}

    def _vlag_ids(self) -> dict[str, str]:
        """Unit key -> the flag entity of the batteries that have one."""
        eng = self.engine
        return {} if eng is None else {k: str(e.extra["overname_vlag"]) for k, e in eng.exts().items() if (getattr(e, "extra", None) or {}).get("overname_vlag")}

    def _lees_vlaggen(self, eng: Engine, now: float) -> None:
        """Read the flags: from when another party has a battery, and when Pro takes it up again. No conflict and no question: it may happen any number of times a day."""
        ids = self._vlag_ids()
        for k in [k for k in self._vlag if k not in ids]:
            del self._vlag[k]
        for unit, eid in ids.items():
            stap = self._vlag.setdefault(unit, overgenomen.Vlag()).lees(now, self._state(eid))
            if stap is None:
                continue
            wat, duur = stap
            logging_on = self.steer_requested == STEER_ACTIVE and self._steered_unit(unit)
            for e in self._unit_entities(eng).get(unit, []):  # what stands there now is not Pro's and not a command to compare with
                self._intended.pop(e, None)
                self._pending.pop(e, None)
                self._uitgesteld.pop(e, None)
            self._sturing_fail.pop(unit, None)
            self._pogingen.pop(unit, None)
            if wat == "klaar":
                eng.memos.pop(unit, None)
                self._weer.add(unit)  # the whole command is written again, whatever the controls show
                self.request_recalculate()  # the charge level is another one now
            if logging_on:
                tekst = "leverancier stuurt" if wat == "begonnen" else "leverancier klaar"
                why = "Pro schrijft niets naar deze batterij en wacht" if wat == "begonnen" else f"na {int(duur // 60)} min: Pro schrijft zijn waarden opnieuw"
                self._log_note(lambda tekst=tekst, why=why, unit=unit: (eng.actions.add(now, "wacht", tekst, why=why, unit=unit), eng.actions.forget_values()))
        eng.wacht = frozenset(k for k, v in self._vlag.items() if v.sinds is not None and self._steered_unit(k))

    def _overgenomen(self, unit: str | None) -> bool:
        v = self._vlag.get(unit or "")
        return v is not None and v.sinds is not None

    def _sync_control_listener(self) -> None:
        """Listen to exactly the control entities Pro may write to now. The set changes while Pro runs: a battery can join or leave it, and its entities must be watched from that moment, or a write of another system would go unseen until the next reload."""
        ctl = sorted({e for e in self._allowed_control() if ":" not in e} | set(self._vlag_ids().values()))  # "device:<id>" is the device an action is called on: not an entity
        if ctl == self._ctl_watch:
            return
        if self._ctl_unsub is not None:
            self._ctl_unsub()
        self._ctl_unsub = async_track_state_change_event(self.hass, ctl, self._control_entity_changed) if ctl else None
        self._ctl_watch = ctl

    @callback
    def _take_over(self, eng: Engine, now: float, unit: str, eid: str, was: str, got: str, want: Any, context: Any) -> None:
        """Someone else drives this battery too: note it, so that this cycle's blockers make Pro step out."""
        self._pending.clear()
        _LOGGER.warning("Batterijplan Pro: something else changed %s (%s, expected %s): Pro stops steering", eid, got, want)
        self.ander.overname(now, dt_util.now().date().isoformat(), unit, eid, was, got)
        self._vraag_wijziging(eng, now, unit, eid, was, got, context)
        stays = bool(self.ander.conflict and self.ander.conflict["vast"])
        self._ander_log(eng, now, context, "Pro stopt met sturen en wacht op de schakelaar" if stays else "Pro stopt met sturen")
        self._ander_save()
        self._save_now(urgent=True)  # the choice that is kept for a restart follows

    def _rust_richting(self, eng: Engine, unit: str | None, eid: str, now: float) -> bool:
        """(GH-27) A direction without a power beside it is no command (``ander.rust_richting``). The set point Pro itself just put on 0 counts as 0 as well: the integration may report the
        direction before the number shows it. What someone else does with a power is seen on the set point itself."""
        ctl = eng.control_map().get(unit or "") or {}
        if ander.role_of(ctl, eid) != "ctl_direction" or not ctl.get("ctl_setpoint_w"):
            return False
        punt = ctl["ctl_setpoint_w"]
        eigen = self._intended.get(punt) if self._steering else self._put_back.get(punt) if now < self._put_back_tot else None
        return ander.rust_richting(ctl, eid, self._state) or (eigen is not None and ander.rust_richting(ctl, eid, lambda _e: eigen))

    def _richting_volgt(self, eng: Engine, cmds: list[Any]) -> None:
        """Pro gives a power to a battery with a direction of its own, and does not write the direction because it is right already: from here on that direction is Pro's, so someone else who turns it is seen."""
        for ctl in eng.control_map().values():
            richting, punt = ctl.get("ctl_direction"), ctl.get("ctl_setpoint_w")
            if richting and punt and any(c.entity_id == punt for c in cmds) and not any(c.entity_id == richting for c in cmds) and not ander.rust_richting(ctl, richting, self._intended.get):
                nu = self._state(richting)
                if nu not in (None, "unavailable", "unknown"):
                    self._intended[richting] = nu
        for key, ext in eng.exts().items():  # Sessy: the mode the set point needs stands right already: someone else who changes it is seen
            stand, punt = ext.ctl.get("ctl_work_mode"), ext.ctl.get("ctl_setpoint_w")
            if stand and profielen.eigenschap(ext, "stand_nodig") and any(c.entity_id == punt for c in cmds) and stand not in self._intended \
                    and self._state(stand) == aansturing.pick_option(ext, "sturen", list((self._attrs(stand) or {}).get("options") or [])):
                self._intended[stand] = self._state(stand)

    def _stand_volgt(self, eng: Engine, sent: list[Any]) -> None:
        """Indevolt: the command of Pro switches the mode by itself. Once the battery shows that mode, someone else who changes it is seen, and Pro steps out."""
        for key, ext in eng.exts().items():
            stand = ext.ctl.get("ctl_work_mode")
            if stand and profielen.stopknop(ext) and any(c.unit == key for c in sent) and self._state(stand) == aansturing.pick_option(ext, "sturen", list((self._attrs(stand) or {}).get("options") or [])):
                self._intended[stand] = self._state(stand)

    def _nul_vanzelf(self, eng: Engine, unit: str | None, eid: str, waarde: Any, context: Any) -> bool:
        """Sessy puts its set point on 0 by itself when it loses its network: without a user or an automation that is nobody else."""
        ext = eng.exts().get(unit or "")
        if ext is not None and profielen.eigenschap(ext, "overname_vlag"):
            v = self._vlag.get(unit or "")
            if (v is None or v.laatst is None) and unit not in self._away and time.time() >= self._back_until.get(unit or "", 0.0) + NUL_NA_WEG_S:
                return False  # without the flag a 0 can be the supplier too: only just after the battery was gone it is its own network
        return (ext is not None and bool(profielen.eigenschap(ext, "nul_bij_storing")) and ext.ctl.get("ctl_setpoint_w") == eid and aansturing.num(waarde) == 0
                and not getattr(context, "user_id", None) and not getattr(context, "parent_id", None))

    def _check_pending(self, eng: Engine, now: float) -> None:
        """(13-12-2026, GH-18) A reported foreign value that is still there after a while, whether or not Pro wrote its own again: a real command, also when no second change follows."""
        for eid, (since, got, was, unit, context) in list(self._pending.items()):
            state, want = self._state(eid), self._intended.get(eid)
            step = float((self._attrs(eid) or {}).get("step") or 0.0)
            if want is None or eng.uitval_nu or state in (None, "unavailable", "unknown") or ander.near(want, state, step) or not ander.near(got, state, step) or self._rust_richting(eng, unit, eid, now):
                del self._pending[eid]
            elif now - since >= ander.PERSIST_S:
                self._take_over(eng, now, unit, eid, was, state, want, context)
                return

    @callback
    def _control_nu(self) -> None:
        """A cycle at once after a change of a control. One that still waits for its turn sees the newest states, so no second one is put behind it (all controls of a battery can go at the same moment)."""
        if self._nu_wacht and self._lock.locked():
            return
        self._nu_wacht = True
        self.hass.async_create_task(self._control())

    @callback
    def _control_entity_changed(self, event: Event) -> None:
        """A control entity changed. Not by Pro (another context): while Pro steers, a value it wrote that now says something else means someone else drives the battery too, and Pro steps out;
        while Pro does not steer, a command to charge or discharge means something else steers, and Pro does not start for a while (``ander``)."""
        self._nom_ask_changed(event.data.get("entity_id"), _ts(event.data.get("new_state")))  # (25-11-2026) every new ask counts for the reaction time of the battery, whoever wrote it (also in shadow)
        new, old = event.data.get("new_state"), event.data.get("old_state")
        eid = event.data.get("entity_id")
        if new is None:
            return
        if (getattr(event.context, "user_id", None) or getattr(event.context, "parent_id", None)) and (old is None or str(old.state) != str(new.state)):
            self._uitgesteld.pop(eid, None)  # what a user or automation sets replaces an earlier change still waiting to be judged
        if eid in self._vlag_ids().values():
            if self.engine is not None:
                self._lees_vlaggen(self.engine, time.time())  # at once: from this moment nothing is written
                self._control_nu()
            return
        if new.state in ("unavailable", "unknown") or (old is not None and old.state in ("unavailable", "unknown")):
            if self._steering:
                self._control_nu()  # a battery goes away or comes back (an update, a restart): never a conflict, the cycle notes it and waits or writes again
            return
        eng = self.engine
        if eng is None or event.context.id in self._own_ctx:
            return
        if eng.uitval_nu:
            return  # (23-11-2026) a power cut: the battery runs its own emergency power and may change its own values; that is no other system and no reason to stop steering
        unit = self._unit_of(eng, eid)
        now = time.time()
        if unit is not None and now < self._back_until.get(unit, 0.0):
            return  # a battery that has just come back restores its own values for a moment
        before = "?" if old is None else old.state
        if self._overgenomen(unit):
            return  # what changes while another party has the battery is nobody's command to judge
        if old is not None and str(old.state) == str(new.state):
            return  # (13-12-2026, GH-18) only an attribute changed: nobody gave a command
        if unit in self._vlag and not (getattr(event.context, "user_id", None) or getattr(event.context, "parent_id", None)):
            # the flag and the set point come from one reading of the battery, in no fixed order: judged in the next control round, after the flag has been read
            eerder = self._uitgesteld.get(eid)
            self._uitgesteld[eid] = (now, unit, eerder[2] if eerder else before, event.context)
            return
        self._beoordeel(eng, now, unit, eid, None if old is None else before, new.state, event.context)

    def _beoordeel_uitgesteld(self, eng: Engine, now: float) -> None:
        for eid, (t, unit, was, context) in list(self._uitgesteld.items()):
            if now - t < UITGESTELD_S:
                continue
            del self._uitgesteld[eid]
            state = self._state(eid)
            if self._overgenomen(unit) or eng.uitval_nu or state in (None, "unavailable", "unknown"):
                continue
            self._beoordeel(eng, t, unit, eid, None if was == "?" else was, state, context)  # the moment of the change: a late echo stays an echo

    def _beoordeel(self, eng: Engine, now: float, unit: str | None, eid: str, was: str | None, got: str, context: Any) -> None:
        """What a change by someone else on a control means. ``was``: the value before, None for an entity that had none."""
        before = "?" if was is None else was
        if self._steering:
            if eid not in self._intended:
                return
            want = self._intended[eid]
            step = float((self._attrs(eid) or {}).get("step") or 0.0)
            if ander.near(want, got, step) or self._rust_richting(eng, unit, eid, now):
                self._pending.pop(eid, None)
                return
            if self._nul_vanzelf(eng, unit, eid, got, context):
                self._pending.pop(eid, None)
                self._control_nu()  # Pro simply writes its own value again
                return
            vorige = was if was is not None else want
            if not (getattr(context, "user_id", None) or getattr(context, "parent_id", None)) and not self._echoes.foreign(now, unit or "", eid, got, step):
                p = self._pending.get(eid)
                if p is None or not ander.near(p[1], got, step):
                    self._pending[eid] = (now, got, vorige, unit or "", context)
                self._control_nu()  # Pro puts its own value back; a real other system changes it again, or its value stays
                return
            self._take_over(eng, now, unit or "", eid, vorige, got, want, context)
            self._control_nu()
            return
        if unit is None or was is None or not self._steered_unit(unit):
            return  # (an entity that appears, e.g. after a restart, is no command: only the state it then stands on counts, see ``_forced``)
        if now < self._echo[0] and not getattr(context, "user_id", None) and not getattr(context, "parent_id", None) and (_same(self._echo[1].get(eid), got) or _same(self._put_back.get(eid), got)):
            return
        opdracht, v = self._opdracht(eng, unit, eid, got) and not self._rust_richting(eng, unit, eid, now), self.ander.vraag
        if v is not None and (opdracht or any(w["entiteit"] == eid for w in v.wijz)):
            self._vraag_wijziging(eng, now, unit, eid, before, got, context)
        if not opdracht:
            return
        if self.ander.vreemd(now, unit, eid, before, got):
            self._ander_log(eng, now, context, "Pro begint nu niet")
        self._control_nu()

    async def _on_ha_stop(self, _event: Event) -> None:
        """Home Assistant is stopping: hand the batteries back first (entries are not unloaded on a shutdown), then write everything that changed since it was last written: the slow
        data (profile, wear, learned power) is not on a timer any more, so it is handed over now and Home Assistant writes it in its final write."""
        try:
            await self.async_prepare_stop()
        finally:
            self._save_now(urgent=True)

    # ---- the devices the user added (service batterijplan_pro.apparaten)
    async def _take_away(self, dev: str, name: str, ook_sturend: bool = False) -> list[str]:
        """(the way of adding and removing per device) Pro stops using one found battery. Its place stays empty, so the other batteries keep their number and their settings.
        Not while Pro steers it (the battery has to be handed back first, by its own switch). The permission to steer goes with it; entities of a number that will not be made again are removed."""
        units = list(getattr(getattr(self.engine, "adapter", None), "units", ()))
        u = next((u for u in units if u.gevonden and u.device_id == dev), None)
        if not dev or (u is None and (any(x.device_id == dev for x in units) or dev not in {f.device_id for f in self.found_batteries()})):
            return ["apparaat"]
        if u is None:  # found, but without a place in Pro: only remember not to look at it
            self.book.weg[dev] = name or dev
            return []
        if not ook_sturend and self.settings.get(CONF_STEER_MODE) == STEER_ACTIVE and self.settings.get(STEER_UNIT_KEYS.get(u.key), True) and self.engine.confirmed(u.key):
            return ["stuurt"]
        self.book.weg[dev] = name or u.key
        if u.key in CONFIRM_UNIT_KEYS:
            await pro_settings.async_set_settings(self.hass, self.config_entry, {CONFIRM_UNIT_KEYS[u.key]: ""}, "apparaat weggehaald")
        if u.key not in units_present((x.key for x in units if x.device_id != dev), bool(self.settings.get(C_LAYOUT))):
            reg, tail = er.async_get(self.hass), f"_{u.key.lower()}"
            for e in list(er.async_entries_for_config_entry(reg, self.config_entry.entry_id)):
                if str(e.unique_id).lower().endswith(tail) or f"{tail}_" in str(e.unique_id).lower():
                    reg.async_remove(e.entity_id)
        return []

    async def _zelfde_batterij(self, api: str, tcp: str) -> list[str]:
        """The user said Yes: the battery through the API goes out of Pro (also one that was added by hand), the one over Modbus TCP stays. Pro hands back what it steers first."""
        per_dev = {f.device_id: f for f in self.found_batteries() if f.device_id not in self.book.weg}
        f, t = per_dev.get(api), per_dev.get(tcp)
        if f is None or t is None or self._marstek_weg(f) != "api" or self._marstek_weg(t) != "tcp":
            return ["apparaat"]
        await self.async_prepare_stop()  # the choice Steer is kept: Pro goes on after the reload
        if api.startswith("eigen:"):
            u = next((u for u in getattr(getattr(self.engine, "adapter", None), "units", ()) if u.device_id == api), None)
            if not self.book.laat_herkennen(api.split(":", 1)[1], ""):  # its place stays empty, so every other battery keeps its number
                return ["apparaat"]
            reg = er.async_get(self.hass)  # without this Pro would find the same device by itself right away
            for dev in {getattr(reg.async_get(str(e)), "device_id", None) for e in f.entities.values() if e} - {None}:
                self.book.weg[dev] = str(f.naam or dev)
            if u is not None and u.key in CONFIRM_UNIT_KEYS:
                await pro_settings.async_set_settings(self.hass, self.config_entry, {CONFIRM_UNIT_KEYS[u.key]: ""}, "apparaat weggehaald")
            return []
        return await self._take_away(api, str(f.naam or ""), ook_sturend=True)

    def _zelf_opnieuw(self, dev: str) -> list[str]:
        eng = self.engine
        u = next((u for u in getattr(getattr(eng, "adapter", None), "units", ()) if dev and u.device_id == dev), None)
        if u is None or eng.zelf_view(u.key) is None or eng.zelf.unit == u.key:
            return ["apparaat"]
        eng.zelf.opnieuw(u.key)
        self._save_now(urgent=True)
        self._push()
        return []

    async def _laat_herkennen(self, dev: str) -> list[str]:
        """Only after the button and the question (administrators): the device the user added goes and Pro finds that battery itself, in the same place. Its settings, its own maxima and what Pro
        learned of it stay. The permission to steer does not: the user gives it again for the battery Pro found. Nothing is written to a battery."""
        self.found_batteries(force=True)
        units = list(getattr(getattr(self.engine, "adapter", None), "units", ()))
        u = next((x for x in units if x.gevonden and x.device_id == dev), None)
        h = self._herken(u)
        if h is None:
            return ["apparaat"]
        if aansturing.can_steer(u.ext) and self.settings.get(CONF_STEER_MODE) == STEER_ACTIVE and self.settings.get(STEER_UNIT_KEYS.get(u.key), True) and self.engine.confirmed(u.key):
            return ["stuurt"]  # as with taking away: the battery has to be handed back first, by its own switch
        f, wat = h["gevonden"], self.book.eigen.get(dev.split(":", 1)[1], {})
        values: dict[str, Any] = {CONFIRM_UNIT_KEYS[u.key]: ""} if u.key in CONFIRM_UNIT_KEYS else {}
        if not h["dubbel"] and u.key in UNIT_KEYS:
            nieuw = battery.spec_from_found(u.key, f, None, self.book.overrides(f.device_id))
            for veld, opt, weet in (("max_charge_w", "max_laden_w", nieuw.type_w), ("max_discharge_w", "max_ontladen_w", nieuw.type_w), ("capacity_kwh", "capaciteit_kwh", nieuw.type_kwh or nieuw.nominal)):
                v, k = wat.get(veld), unit_opt(u.key, opt)  # what the user filled in with the device: becomes the own value of the battery, unless Pro knows it (a maximum: unless it is not lower)
                if v and not self.settings.get(k) and (not weet or (opt != "capaciteit_kwh" and float(v) < float(weet))):
                    values[k] = min(float(v), 100.0 if opt == "capaciteit_kwh" else 25000.0)  # the range of the setting
            if f.vermogen_bron == "alt" and f.entities.get("power") == u.power and wat.get("teken") in apparaten.SIGNS and not self.book.teken.get(f.device_id, {}).get("teken_batterijvermogen"):
                self.book.set_teken(f.device_id, teken_batterijvermogen=wat["teken"])  # the same sensor, whose sign Pro cannot know
        self.book.weg.pop(f.device_id, None)  # taken away before: the user asks for it now
        self.book.laat_herkennen(dev.split(":", 1)[1], "" if h["dubbel"] else f.device_id)
        await pro_settings.async_set_settings(self.hass, self.config_entry, values, "apparaat laten herkennen")
        return []  # Pro is loaded again: the entities of a number without a battery go then (``_drop_absent_units``)

    def _past_erbij(self, data: dict[str, Any]) -> list[str]:
        """Before a device of the user is kept: no second battery on a control that belongs to another one (``stuurgetal_dubbel:<name>``), and no direction that is surely wrong
        (``batteries.verkeerd``; also of the power that is read). A change of a device that was there already is only looked at for what is new in it."""
        prof, _problems = profielen.custom_profile(data)
        if prof is None:
            return []  # ``add_eigen`` says what is wrong
        zelf = str(data.get("id") or "")
        oud = self.book.eigen.get(zelf) or {}
        nieuw = aansturing.stuurgetallen(data.get("entiteiten") or {}, prof.schrijfwijze) - {str(x) for x in (oud.get("entiteiten") or {}).values()}
        if nieuw:
            bezet: list[tuple[str, str, set[str]]] = [(u.device_id, str(u.name or u.key), aansturing.stuurgetallen_van(u)) for u in getattr(getattr(self.engine, "adapter", None), "units", ())]
            for f in self.found_batteries():
                p = f.profiel_obj or profielen.by_key(f.sturing or f.profiel or "")
                if p is not None:
                    bezet.append((f.device_id, str(f.naam or f.merk_label), aansturing.stuurgetallen(f.entities, p.schrijfwijze)))
            for dev, naam, getallen in bezet:
                if dev != f"eigen:{zelf}" and dev not in self.book.weg and getallen & nieuw:
                    return [f"stuurgetal_dubbel:{naam}"]
        ent = data.get("entiteiten") or {}

        def kijk(rol: str, veld: str, nu: str | None) -> tuple[dict[str, Any], str | None] | None:
            """The entity of this role with the direction that was chosen; None when neither of them is new."""
            eid = str(ent.get(rol) or "")
            if not eid or (eid == str((oud.get("entiteiten") or {}).get(rol) or "") and oud.get(veld) == data.get(veld)):
                return None
            e = er.async_get(self.hass).async_get(eid)
            return None if e is None else ({"entity_id": eid, "platform": e.platform, "translation_key": getattr(e, "translation_key", None), "unique_id": getattr(e, "unique_id", None),
                                            "original_name": getattr(e, "original_name", None)}, nu)

        punt = kijk("ctl_setpoint_w", "teken_instelpunt", prof.teken_instelpunt) if prof.schrijfwijze == "instelpunt" and not ent.get("ctl_direction") else None
        verm = kijk("power", "teken", prof.teken_batterijvermogen) if not (ent.get("power_charge") or ent.get("power_discharge")) else None
        code, _goed = batteries.verkeerd(punt, verm)
        return [code] if code else []

    async def async_devices(self, action: str, data: dict[str, Any]) -> list[str]:
        """Change the record of devices. Returns the problems (empty = done). Changes of devices need a reload of Pro (the batteries are resolved at the start); the simulation only a refresh."""
        b = self.book
        problems: list[str] = []
        reload_needed = True
        if action == "aanzetten":  # (1.1.2) changes nothing of Pro's own record: no save, no reload now
            if data.get("wat") == "dsmr":  # the DSMR version of the grid meter instead of a battery
                return await self._aanzetten_dsmr()
            return await self._aanzetten(str(data.get("apparaat") or ""))
        if action == "weghalen":
            problems = await self._take_away(str(data.get("apparaat") or ""), str(data.get("naam") or ""))
        elif action == "terugzetten":
            problems = [] if b.weg.pop(str(data.get("apparaat") or ""), None) is not None else ["apparaat"]
        elif action == "zelfde_batterij":
            problems = await self._zelfde_batterij(str(data.get("apparaat") or ""), str(data.get("tcp") or ""))
        elif action == "andere_batterij":
            api, tcp = str(data.get("apparaat") or ""), str(data.get("tcp") or "")
            if api and tcp:
                b.andere(api, tcp)
                reload_needed = False
            else:
                problems = ["apparaat"]
        elif action == "laten_herkennen":
            problems = await self._laat_herkennen(str(data.get("apparaat") or ""))
        elif action == "eigen_toevoegen":
            problems = self._past_erbij(data)
            if not problems:
                _id, problems = b.add_eigen({**data, "richting_ok": data.get("teken_instelpunt")} if not data.get("id") else dict(data), data.get("id"))
        elif action == "eigen_verwijderen":
            problems = [] if b.remove_eigen(str(data.get("id"))) else ["id"]
        elif action == "teken":
            problems = b.set_teken(str(data.get("apparaat") or ""), data.get("teken_instelpunt"), data.get("teken_batterijvermogen"))
        elif action == "versie":
            problems = b.set_versie(str(data.get("apparaat") or ""), str(data.get("versie") or ""))
            reload_needed = False
        elif action == "controle_opnieuw":  # "Opnieuw proberen": the check of this battery starts again as soon as it can
            return self._zelf_opnieuw(str(data.get("apparaat") or ""))
        elif action in ("profiel_later", "profiel_nooit"):  # the answer to "share the profile of your battery"
            wat = str(data.get("soort") or "")[:100]
            if wat.startswith(("geen:", "weinig:")):
                b.vragen[wat] = {"nooit": True} if action == "profiel_nooit" or b.vragen.get(wat, {}).get("nooit") else {"tot": time.time() + profielvraag.LATER_S}
                reload_needed = False
            else:
                problems = ["soort"]
        elif action == "simulatie":
            problems = b.set_simulatie(data.get("aan"), data.get("lijst"), data.get("scenario"))
            reload_needed = False
        else:
            problems = ["actie"]
        if problems:
            return problems
        await self._dstore.async_save(b.to_dict())
        if reload_needed:
            self.hass.async_create_task(self.hass.config_entries.async_reload(self.config_entry.entry_id))
        else:
            self._push()
        return []

    # ---- messages to the mobile app: what is wrong is told once to the phones the user chose, with a message when it is fine again; plus a daily update
    def _note_failed(self, cmds: list[Any], sent: list[Any], now: float) -> None:
        """A command that did not arrive is a problem of its unit (told after a minute of failing); a command that arrived clears it."""
        done = {id(c) for c in sent}
        bad = {c.unit for c in cmds if id(c) not in done and getattr(c, "unit", None)}
        good = {c.unit for c in sent if getattr(c, "unit", None)} - bad
        for u in bad:
            self._sturing_fail[u] = now
        for u in good:
            self._sturing_fail.pop(u, None)

    def _note_standen(self, sent: list[Any], had: dict[str, Any], now: float) -> None:
        """A control mode, an action or a direction that arrived without an error but that the battery does not take: Pro has to write the same value again. Not for a power: that changes all the time and a battery may
        round it or cut it off."""
        for c in sent:
            if c.domain not in ("select", "switch"):
                continue
            want, st = self._intended.get(c.entity_id), self._standen.get(c.entity_id)
            if st is not None and st[0] == want:
                st[2] = now
            elif had.get(c.entity_id) == want:
                self._standen[c.entity_id] = [want, now, now]

    def _stand_faalt(self, eng: Engine, now: float) -> set[str]:
        """The units with a control that does not take what Pro wrote, for ``POGING_NA_S`` or longer."""
        out: set[str] = set()
        for eid, (want, since, last) in list(self._standen.items()):
            state = self._state(eid)
            if state in (None, "unavailable", "unknown") or ander.near(want, state) or now - last > STAND_HOUD_S:
                del self._standen[eid]
            elif now - since >= POGING_NA_S and (unit := self._unit_of(eng, eid)):
                out.add(unit)
        return out

    def _poging(self, eng: Engine, now: float) -> set[str]:
        """Before Pro says that steering a battery fails it tries three times itself: these units get their whole command again in this step. Not a battery that is away (nothing to write to)
        and not one whose value was changed by something Pro does not know yet: then Pro first looks what it is (``ander``)."""
        if not self._steering or eng.uitval_nu:
            self._pogingen.clear()
            self._standen.clear()
            return set()
        nu = {u for u, t in self._sturing_fail.items() if now - t < STURING_VERS_S} | self._stand_faalt(eng, now)
        volgt = set(eng.volgt_niet(now, POGING_NA_S))
        for u in list(self._pogingen):
            if u not in nu | volgt:
                del self._pogingen[u]
        vreemd = {p[3] for p in self._pending.values()}
        out: set[str] = set()
        for u in sorted((nu | volgt) - set(self._away) - set(eng.wacht)):
            wat = eng.volgt_wat(u)
            if u not in nu and (wat is None or not wat[2]):
                continue  # it does what is asked at this moment
            if u in vreemd:
                continue  # the tries begin when it is clear that nothing else did this
            st = self._pogingen.setdefault(u, [now, 0])
            if st[1] >= len(POGINGEN_S) or now - st[0] < POGINGEN_S[st[1]]:
                continue
            st[1] += 1
            out.add(u)
            self._log_note(lambda u=u, n=st[1]: eng.actions.add(now, "volgt_niet", "opdracht opnieuw geschreven", why=f"poging {n} van {len(POGINGEN_S)}", unit=u))
        return out

    def _weg_wat(self, eng: Engine, unit: str) -> str:
        """What of a battery that is away gives no value now: alles, soc, besturing or deel; "" when everything answers again."""
        ents = self._unit_entities(eng).get(unit) or []
        mag = aansturing.mag_weg(eng.exts().get(unit), self._state)
        weg = [e for e in ents if e not in mag and self._state(e) in (None, "unavailable", "unknown")]
        soc = next((u.soc for u in eng.adapter.units if u.key == unit), None)
        if not weg:
            return ""
        if len(weg) == len([e for e in ents if e not in mag]) and len(weg) > 1:
            return "alles"
        return "soc" if weg == [soc] else "besturing" if soc not in weg else "deel"

    def _unit_problemen(self, eng: Engine, now: float) -> dict[str, dict[str, dict[str, Any]]]:
        """Per battery what is wrong with it now: kind -> what is known. One of them is told (``_meld_present``)."""
        out: dict[str, dict[str, dict[str, Any]]] = {}

        def zet(unit: str, soort: str, **kw: Any) -> None:
            out.setdefault(unit, {}).setdefault(soort, {"naam": unit, **kw})

        for unit, t0 in self._away.items():
            zet(unit, "batterij", min=int((now - t0) // 60), wat=self._weg_wat(eng, unit))
        for unit, t0 in eng.ongeldig_sinds().items():  # its controls answer but its charge level or power does not: Pro cannot steer it either
            if self._steered_unit(unit):
                zet(unit, "batterij", min=int((now - t0) // 60), wat=eng.ongeldig_wat(unit))
        for unit, t in self._sturing_fail.items():
            if now - t < STURING_VERS_S:
                zet(unit, "sturing", wat="fout")
        for unit in self._stand_faalt(eng, now):
            zet(unit, "sturing", wat="blijft")
        for x in eng.kan_niet if self._steering else []:
            zet(x["unit"], "sturing", wat="laden" if x["actie"] == "charge" else "ontladen")
        for unit in eng.volgt_niet(now, POGING_NA_S):
            wat = eng.volgt_wat(unit)
            zet(unit, "volgt_niet", gevraagd=None if wat is None else wat[0], gemeten=None if wat is None else wat[1])
        for unit in eng.wacht:  # another party has it: nothing is wrong with it
            for soort in ("sturing", "volgt_niet"):
                out.get(unit, {}).pop(soort, None)
        return {u: v for u, v in out.items() if v and u not in eng.pauze}

    def _geen_sturing(self, eng: Engine, now: float) -> dict[str, Any] | None:
        """(always, whatever the reason) Steer is chosen and Pro steers no battery at all: the reason, or None. Not when another message says it already: the grid meter that is gone, a battery
        that is away, or something else that took over (``vraag``)."""
        v = self.ander.vraag
        if self._mode_saved != STEER_ACTIVE or eng.uitval_nu or (self.ander.conflict is not None and v is not None and v.stand in ("open", "nee")):
            return None
        if eng.alles_op_pauze():
            return None  # the user's own choice: nothing is wrong
        st = self._sturing_view(eng)
        if self._start_pending():
            return {"waarom": "start"}
        if self.blockers:
            uitleg = self._ander_uitleg(eng) or {}
            return {"waarom": "ander", "namen": [b["naam"] for b in uitleg.get("batterijen") or []], "wacht": uitleg.get("begint") is not None}
        if not self._steering:
            return None
        if st["totaal"] == 0:
            return {"waarom": "geen_batterij"}
        if st["gestuurd"] == 0:
            return None if self._away or eng.wacht or any(x["reden"] == "zelfcontrole" for x in st["niet"]) else {"niet": st["niet"]}  # nothing is wrong while Pro checks a battery
        it = eng.intent
        if it is not None and "geen_netmeting" in it.reasons and not eng.sources.has("net") and all(u.action == "stop" for u in it.units):
            return {"waarom": "geen_netmeter"}
        return None

    def _besturing_weg(self, eng: Engine) -> dict[str, str]:
        """The batteries whose control is gone while Pro steers others: unit -> code. Not one the user switched off or did not
        confirm, and not when no battery is steered at all (``_geen_sturing`` says that). What was told stays until the control is back."""
        if self._mode_saved != STEER_ACTIVE:
            return {}
        st = self._sturing_view(eng)
        deel = self._steering and st["gestuurd"] > 0 and not eng.uitval_nu
        return {x["id"]: x["reden"] for x in st["niet"] if x["reden"] in aansturing.BESTURING_WEG and eng.confirmed(x["id"]) and bool(self.settings.get(STEER_UNIT_KEYS.get(x["id"], ""), True))
                and (deel or f"geen_sturing:{x['id']}" in self._demping.told)}

    def _bron_alerts(self, eng: Engine, al: set[str]) -> list[dict[str, Any]]:
        """``Engine.source_alerts`` for the messages. During a power cut (``offgrid``: the meter is gone AND a battery says it is off the grid) the grid meter carries ``uitval``, and a sensor that dropped
        out with it is not a second message (``al``: what was told already stays)."""
        rows = eng.source_alerts()
        nu = bool(eng.uitval_nu) and not eng.uitval.view(eng._uitval_t)["nawacht"]
        if not eng.uitval_nu or not (nu or "netmeter:uitval" in self._demping.told or "net" in al or "netmeter" in self._demping.told):
            return rows
        net = next((a for a in rows if a["soort"] == "net"), {"soort": "net", "probleem": "ontbreekt", "minuten": None, "entiteit": "", "terugval": False, "veilig_standby": False})
        return [{**net, "uitval": True}, *(a for a in rows if a["soort"] != "net" and a["soort"] in al)]

    def _meld_present(self, eng: Engine, now: float) -> tuple[dict[str, str], dict[str, dict[str, Any]]]:
        """The problems that exist now: key -> kind, and what is known about each. Built from signals Pro already has; nothing new is detected here."""
        present: dict[str, str] = {}
        info: dict[str, dict[str, Any]] = {}

        def add(key: str, **kw: Any) -> None:
            present[key] = meldingen.soort_van(key)
            info[key] = kw

        told = self._demping.told
        for a in self._bron_alerts(eng, {k.split(":", 1)[1] for k in told if k.startswith("bron:")}):
            if a["soort"] == "net" and a.get("uitval") and "netmeter" not in told or a["soort"] == "net" and a.get("veilig_standby") and "netmeter:uitval" in told:
                add("netmeter:uitval")  # a power cut has its own words; a cut that was told stays until the meter is back
            elif a["soort"] == "net" and (a.get("veilig_standby") or a.get("uitval")):
                add("netmeter", alert=a)  # the grid meter is gone and nothing replaces it: the batteries wait
            else:
                add(f"bron:{a['soort']}", alert=a)
        if eng.plan_meta.get("reden") == "geen prijzen" and eng.price_problem[0] != "geen_bron":  # (1.0.9) told once, like a source that drops out
            add("bron:prijs", tekst=pricesrc.no_price_text(*eng.price_problem), code=eng.price_problem[0])
        problemen = self._unit_problemen(eng, now)
        for unit, wat in problemen.items():  # one message per battery: what was told stays, else what comes first
            soort = next((k for k in meldingen.PER_BATTERIJ if k in wat and f"{k}:{unit}" in self._demping.told), None) or next(k for k in meldingen.PER_BATTERIJ if k in wat)
            add(f"{soort}:{unit}", **wat[soort])
        for unit, reden in self._besturing_weg(eng).items():  # one of several batteries lost its control
            key, t0 = f"geen_sturing:{unit}", self._een_niet.setdefault(unit, now)
            if key in told or unit not in problemen:
                add(key, naam=unit, reden=reden, min=int((now - t0) // 60))
        self._een_niet = {u: t for u, t in self._een_niet.items() if f"geen_sturing:{u}" in present}
        niet = None if {"netmeter", "netmeter:uitval"} & set(present) else self._geen_sturing(eng, now)
        if niet is None:
            self._geen_sturing_t0 = 0.0
        else:
            self._geen_sturing_t0 = self._geen_sturing_t0 or now
            if not niet.pop("wacht", False) or now - self._geen_sturing_t0 >= GEEN_STURING_WACHT_S:  # Pro only waits until it is quiet: that is over within ten minutes
                add("geen_sturing", **niet, min=int((now - self._geen_sturing_t0) // 60))
        if self.mld.nom_onder is not None:
            add("onder_nom", eur=self.mld.nom_onder, dagen=self.mld.nom_dagen)
        return present, info

    def _meld_stil(self, eng: Engine) -> bool:
        """The quiet time after a start or a reload (``MELD_STIL_S``): what went wrong and came right in it is never told. The screen and the report show everything at once."""
        nu = time.monotonic()
        if not self._meld_open:
            if self._loopt_mono is None:
                if nu - self._started_mono >= MELD_STIL_S:
                    self._meld_open = True
                elif getattr(eng.adapter, "units", ()) and not self._away and eng.sources.power("net") is not None:
                    self._loopt_mono = nu
            elif nu - self._loopt_mono >= MELD_STIL_S:
                self._meld_open = True
        return not self._meld_open

    def _meld_save(self) -> None:
        self.mld.told, self.mld.last = sorted(self._demping.told), dict(self._demping.last)
        self._mstore.async_delay_save(self.mld.to_dict, 5)

    async def _tick_meldingen(self) -> None:
        eng = self.engine
        if eng is None:
            return
        stil = self._meld_stil(eng)
        if time.monotonic() - self._started_mono < MELD_START_S:
            return
        m, now = self.mld, time.time()
        lang = str(getattr(self.hass.config, "language", "nl") or "nl")
        out: list[dict[str, Any]] = []
        local = dt_util.now()
        dag = local.date().isoformat()
        at = int(m.dag_tijd[:2]) * 60 + int(m.dag_tijd[3:])
        late = local.hour * 60 + local.minute - at
        if late >= 0 and m.laatste_dag != dag:  # the time of the daily update has come, once a day
            m.laatste_dag = dag
            d = eng.melding_dag((local.date() - timedelta(days=1)).isoformat())
            d2 = eng.melding_dag((local.date() - timedelta(days=2)).isoformat())
            judged, onder, dagen = meldingen.onder_nom(d, d2)  # (1.0.1) yesterday and the day before together; a yesterday with too little compared says nothing: the state stays as it was
            if judged:
                m.nom_onder, m.nom_dagen = onder, dagen
            if late <= meldingen.DAG_VENSTER_UREN * 60 and m.toestellen and m.dag_aan:
                out.append(meldingen.dag_bericht(lang, d["voordeel"], d["vergeleken"], d["eenheden"], meldingen.plan_segmenten(d["punten"], dag, eng.tz)))
            self._meld_save()
        present, info = self._meld_present(eng, now)
        self._meld_info.update(info)
        self._meld_nu = set(present)
        try:
            self.delen.meldingen(now, present, info, stil, self._loopt_mono is not None)  # the open messages, whatever the phone gets
        except Exception:  # noqa: BLE001 - sharing must never keep a message from the phone
            _LOGGER.debug("sharing the messages failed", exc_info=True)
        if self._mode_saved != STEER_ACTIVE or eng.uitval_nu:  # Steer was switched off, or a power cut: "Pro steers again" would not be true
            for key in [k for k in self._demping.told if meldingen.soort_van(k) == "geen_sturing" and k not in present]:
                self._demping.vergeet(key)
        for actie, key, _soort in [] if stil else self._demping.step(now, present, m.actief()):
            out.append(meldingen.bericht(actie, key, self._meld_info.get(key, {}), lang))
        if sorted(self._demping.told) != m.told:
            self._meld_save()
        if not stil or (self.ander.vraag is not None and self.ander.vraag.t >= self._start_ts):  # something else that really took over after the start is told at once
            out += self._vraag_berichten(eng, now, lang)
        if out and (m.toestellen or any(b.get("naar") for b in out)):
            self.hass.async_create_task(self._meld_verstuur(out))

    async def _meld_verstuur(self, berichten: list[dict[str, Any]]) -> None:
        bezorgd = False
        for b in berichten:
            if await pushmelding.async_verstuur(self.hass, b.get("naar") or self.mld.toestellen, b, self.mld.pad):  # (1.2.0) handed to at least one phone without an error
                self.mld.bezorg(b.get("soort"), time.time(), not b.get("dringend"))  # not urgent = it is over (the daily update has no such thing)
                bezorgd = True
        if bezorgd:
            self._meld_save()  # joins the save the message itself planned (within its 5 seconds Home Assistant makes one write of it)

    async def async_meldingen(self, action: str, data: dict[str, Any], door: str = "") -> list[str]:
        """Change the choices for the messages ("instellen"), send a test message ("test") or answer the question on the overview ("antwoord"; only a user can, ``door``: who called). Returns the problems (empty = done). Only a refresh follows, no reload."""
        if action == "instellen":
            problems = self.mld.zet(data)
            if not problems:
                self._meld_save()
                self._push()
            return problems
        if action == "antwoord":
            if not door.startswith("gebruiker"):
                return ["geen_gebruiker"]
            return [] if await self.async_antwoord(str(data.get("id") or ""), str(data.get("keuze") or ""), "overzicht") else ["niet_open"]
        if action == "test":
            now = time.time()

            def uitslag(reden: str, naar: list[dict[str, Any]] | None = None) -> list[str]:  # (21-11-2026) the button always gets an answer: sent to whom, or why not
                n = sum(1 for r in (naar or []) if r["ok"])
                self._test_res = {"ts": int(now), "verstuurd": n, "gekozen": len(self.mld.toestellen), "naar": naar or [], "reden": "" if n else reden}
                self._meld_save()
                self._push()
                return [] if n else [reden]

            if "pad" in data:
                problems = self.mld.zet({"pad": data["pad"]})
                if problems:
                    return uitslag("pad")
            if now - self._test_at < 5.0:
                return ["te_snel"]  # a button tapped twice: the answer of the first tap stays
            if not self.mld.toestellen:
                return uitslag("geen_toestel")
            self._test_at = now
            naar = await pushmelding.async_verstuur_detail(self.hass, self.mld.toestellen, meldingen.test_bericht(getattr(self.hass.config, "language", "nl")), self.mld.pad)
            fout = next((r["reden"] for r in naar if not r["ok"]), "niet_verstuurd")
            return uitslag(fout, naar)
        return ["actie"]

    def _meld_namen(self) -> dict[str, str]:
        """The names of the phones (the device name the user knows) per notify action; the action is ``mobile_app_`` + the name as a slug."""
        out: dict[str, str] = {}
        try:
            for dev in dr.async_get(self.hass).devices:
                if any(i[0] == "mobile_app" for i in dev.identifiers):
                    name = dev.name_by_user or dev.name
                    out["mobile_app_" + re.sub(r"[^a-z0-9]+", "_", str(dev.name).lower()).strip("_")] = str(name)
        except Exception:  # noqa: BLE001 - no device registry: the action name is shown
            return {}
        return out

    def meldingen_view(self) -> dict[str, Any]:
        """What the tile Meldingen shows: the phones found (and a chosen one that is not found now), the switches, the daily update, the problems told and not over, the last test."""
        m, found = self.mld, pushmelding.find(self.hass)
        namen = self._meld_namen()
        lijst = [{"dienst": d, "naam": namen.get(d) or d[len("mobile_app_"):].replace("_", " "), "gekozen": d in m.toestellen, "gevonden": d in found} for d in dict.fromkeys(found + m.toestellen)]
        return {"toestellen": lijst, "aan": dict(m.aan), "dag_aan": m.dag_aan, "dag_tijd": m.dag_tijd, "laatste_dag": m.laatste_dag or None, "lopend": sorted([*(k for k in self._demping.told if self._meld_open or k in self._meld_nu), *(["gestopt"] if not self._steering and self.ander.vraag_fase(time.time()) else [])]),
                "test": self._test_res, "soorten": list(meldingen.SOORTEN)}

    def _allowed_control(self) -> set[str]:
        eng = self.engine
        return {e for ctl in eng.control_map().values() for e in ctl.values() if e} if eng is not None else set()

    def price_entity(self) -> str:
        """The sensor with the prices: the shared price unit as soon as it is usable, else the chosen sensor, else the first readable price source found."""
        if self.engine is not None:
            ems = self.engine.sources.ems_price_id()  # the shared price unit (the layout of the Nord Pool sensor) as soon as it is usable
            if ems:
                return ems
        return self._price_sensor()

    def price_found(self) -> list[dict[str, Any]]:
        """The price sources found in Home Assistant (see pricesrc.py), looked at once a minute; an empty result is looked at again at once."""
        now = time.monotonic()
        if self._pf and now - self._pf_at < 60:
            return self._pf
        reg = er.async_get(self.hass)
        plats = {p for s in pricesrc.SOURCES for p in s.platforms}
        items = [{"entity_id": e.entity_id, "platform": e.platform, "attrs": self._attrs(e.entity_id)} for e in reg.entities.values()
                 if e.platform in plats and e.domain == "sensor" and not getattr(e, "disabled_by", None)]
        self._pf, self._pf_at = pricesrc.detect(items), now
        return self._pf

    def found_batteries(self, force: bool = False) -> list[batteries.Found]:
        """The batteries found in Home Assistant (see batteries.py), looked at once a minute. Nothing found, or a registry that cannot be read, gives an empty list."""
        now = time.monotonic()
        if not force and now - self._bf_at < 60:
            return self._bf
        try:
            reg, devs = er.async_get(self.hass), dr.async_get(self.hass)
            ents = [{"entity_id": e.entity_id, "device_id": e.device_id, "platform": e.platform, "translation_key": getattr(e, "translation_key", None), "unique_id": getattr(e, "unique_id", None), "config_entry_id": getattr(e, "config_entry_id", None),
                     "original_name": getattr(e, "original_name", None), "options": (getattr(e, "capabilities", None) or {}).get("options")} for e in reg.entities.values()
                    if e.domain in ("sensor", "number", "select", "switch", "button") and not getattr(e, "disabled_by", None)  # entities without a device too: a package of template entities has none
                    and (self.ems_aan or e.platform not in ems_koppeling.APPS)]  # not connected to the EMS: nothing of another app is looked at
            info = {}
            for d in {e["device_id"] for e in ents if e["device_id"]}:
                dev = devs.async_get(d)
                if dev is not None:
                    info[d] = {"name": dev.name, "name_by_user": dev.name_by_user, "model": dev.model, "manufacturer": getattr(dev, "manufacturer", None),
                               "connections": getattr(dev, "connections", None), "serial": getattr(dev, "serial_number", None), "via": getattr(dev, "via_device_id", None)}
            bad = ("unknown", "unavailable", "none", "None", "", "nan")
            usable = lambda eid: self._state(eid) not in bad and self._state(eid) is not None  # noqa: E731
            passief = lambda: actuator.has_action(self.hass, profielen.PASSIVE_SERVICE)  # noqa: E731
            auto, own = batteries.find_all(ents, info, usable, passief=passief, weg=self.book.weg), self.book.found()
            vlaggen = [{"entity_id": e.entity_id, "device_id": e.device_id, "platform": e.platform, "translation_key": getattr(e, "translation_key", None), "unique_id": getattr(e, "unique_id", None),
                        "original_name": getattr(e, "original_name", None)} for e in reg.entities.values() if e.domain == "binary_sensor" and not getattr(e, "disabled_by", None)]
            offgrid.koppel(auto, [*ents, *vlaggen])  # only for the power cut rule: it changes nothing in what is found
            overgenomen.koppel(auto, vlaggen)
            self._marstek_onthouden(auto, ents)
            self._ac = batteries.ac_sensoren(ents)
            self._pv, self._verbinding = batteries.pv_sensoren(ents), batteries.verbinding_sensoren(ents)
            lees = getattr(getattr(self.hass, "config_entries", None), "async_get_entry", None)
            if lees is not None:
                batteries.model_keuze([*auto, *own], ents, lambda i: (getattr(lees(i), "data", None) or {}).get("device_version"))
            taken = {f.entities.get(r) for f in own for r in ("soc", "power")} - {None}  # what the user added wins over a newer way of finding the same battery
            vrij = [f for f in auto if not f.nieuw or not taken & {f.entities.get("soc"), f.entities.get("power")}]
            per_dev, plaats = {f.device_id: f for f in vrij}, {a for _n, a in self.book.plek if a}  # a battery Pro recognised in the place of a device the user added keeps that place
            eigen = {f.device_id: f for f in own}
            midden = [per_dev.get(x[0]) if isinstance(x, tuple) else eigen[f"eigen:{x}"] for x in self.book.rij() if isinstance(x, tuple) or f"eigen:{x}" in eigen]
            new = [f for f in vrij if f.nieuw and f.device_id not in plaats]
            self._bf_rij = [*(f for f in vrij if not f.nieuw and f.device_id not in plaats), *midden, *new]
            self._bf = [f for f in self._bf_rij if f is not None]
            self._keur([*auto, *own], ents, info)
            rejected: list[tuple[str, str]] = [(f.naam, "al toegevoegd door jou") for f in auto if f not in vrij]
            if not self._bf and not self.book.eenheden:  # nothing known and nothing set up: any battery there is, only to read
                self._bf, broad_rejected = self._broad_search(reg, ents, info, usable)
                rejected += broad_rejected
                self._bf_rij = list(self._bf)
            try:
                self._herkenbaar = self._zoek_herkenbaar(reg, ents, info, usable, passief, auto, own) if own else {}
            except Exception:  # noqa: BLE001 - only the offer to let Pro recognise it: finding the batteries never depends on it
                self._herkenbaar = {}
                _LOGGER.debug("Batterijplan Pro: could not look whether a device you added is a battery Pro knows", exc_info=True)
            self._log_found(rejected)
        except (AttributeError, TypeError, KeyError):  # not a registry we can read: nothing found in it (the devices the user added stay)
            self._bf, self._herkenbaar = list(self.book.found()), {}
            self._keur(self._bf, [], {})
            eigen = {f.device_id: f for f in self._bf}
            self._bf_rij = [None if isinstance(x, tuple) else eigen[f"eigen:{x}"] for x in self.book.rij() if isinstance(x, tuple) or f"eigen:{x}" in eigen]
        self._bf_rij = pauze.plaatsen(self._bf_rij, self.pauze_boek, UNIT_KEYS)  # a paused battery keeps its key, also when it is not there
        self._bf_at = now
        return self._bf

    def _marstek_onthouden(self, found: list[batteries.Found], ents: list[dict[str, Any]]) -> None:
        """The model code and the reported capacity of a Marstek without a model in its name; what was learned is saved, so a restart does not lose the model."""
        nieuw = batteries.marstek_gegevens(found, ents, self._state, self._attrs, self.book.marstek)
        if nieuw != self.book.marstek:
            self.book.marstek = nieuw
            opslaan = getattr(self._dstore, "async_delay_save", None)
            if opslaan is not None:
                opslaan(self.book.to_dict, 1)

    def _keur(self, found: list[batteries.Found], ents: list[dict[str, Any]], info: dict[str, Any]) -> None:
        """The integration behind each set point and whether the chosen direction can be right (``batteries.keur``)."""
        def teken(f: batteries.Found) -> str | None:
            prof = f.profiel_obj or profielen.by_key(f.sturing or f.profiel or "")
            return self.book.overrides(f.device_id).get("teken_instelpunt") or getattr(prof, "teken_instelpunt", None)

        def vermogen(f: batteries.Found) -> str | None:
            prof = f.profiel_obj or profielen.by_key(f.sturing or f.profiel or "")
            return self.book.overrides(f.device_id).get("teken_batterijvermogen") or getattr(prof, "teken_batterijvermogen", None)

        def stuurt(f: batteries.Found) -> bool:
            return f.merk != "marstek" and aansturing.kan_schrijven(battery.spec_from_found("MT1", f, None, self.book.overrides(f.device_id)).ext)

        for f in found:
            f.alleen_lezen = self._alleen_lezen(f) and not batteries.powerocean_mag(f, (info.get(f.device_id) or {}).get("serial"))
        batteries.keur(found, {e["entity_id"]: e for e in ents}, teken, lambda f: self.book.richting_ok(f.device_id), info, vermogen, stuurt)

    def _alleen_lezen(self, f: batteries.Found) -> bool:
        """Does this battery belong to a device Pro only reads? Looked up in the registry itself, by all its entities and those that are switched off too: a battery the user added counts as well."""
        try:
            reg = er.async_get(self.hass)
            mijn = [x for x in (reg.entities.get(str(i)) for i in f.entities.values() if i) if x is not None]
            devs = {x.device_id for x in mijn if getattr(x, "device_id", None)}
            alle = [*mijn, *(x for d in sorted(devs) for x in er.async_entries_for_device(reg, d, include_disabled_entities=True))]
            return any(batteries.nooit_sturen({"platform": x.platform, "translation_key": getattr(x, "translation_key", None), "unique_id": getattr(x, "unique_id", None), "original_name": getattr(x, "original_name", None)}) for x in alle)
        except (AttributeError, TypeError, KeyError):
            return False

    def _zoek_herkenbaar(self, reg: Any, ents: list[dict[str, Any]], info: dict[str, Any], usable: Callable[[str], bool], passief: Callable[[], bool], auto: list[batteries.Found], own: list[batteries.Found]) -> dict[str, dict[str, Any]]:
        """Per device the user added: is it a battery Pro finds itself (the same entity for the charge level or the power, else the same device in Home Assistant), and can that way be steered,
        now or after Aanzetten? ``dubbel``: that battery has a place in Pro of its own already. Looks only."""
        out: dict[str, dict[str, Any]] = {}
        rollen = ("soc", "power", "power_charge", "power_discharge")

        def stuurbaar(f: batteries.Found | None) -> bool:
            if f is None:
                return False
            u = battery.spec_from_found("MT1", f, None, self.book.overrides(f.device_id))
            return aansturing.can_steer(u.ext) if u.ext is not None else bool(u.ctl_mode and u.ctl_action and u.ctl_charge_w and u.ctl_discharge_w)

        for o in own:
            mijn = {o.entities.get(r) for r in rollen} - {None}
            dev = {getattr(reg.entities.get(e), "device_id", None) for e in mijn} - {None}
            f = next((a for a in auto if mijn & {a.entities.get(r) for r in rollen}), None) or next((a for a in auto if a.device_id in dev), None)
            if f is None:
                continue
            kan = stuurbaar(f)
            if not kan and (ids := self._aan_te_zetten(f, True)[0]):  # what Aanzetten would switch on: as if it were on already
                aan = [{"entity_id": x.entity_id, "device_id": x.device_id, "platform": x.platform, "translation_key": getattr(x, "translation_key", None), "unique_id": getattr(x, "unique_id", None),
                        "original_name": getattr(x, "original_name", None)} for x in (reg.entities.get(i) for i in ids) if x is not None]
                straks = next((x for x in batteries.find_all([*ents, *aan], info, usable, passief=passief, weg=self.book.weg) if x.device_id == f.device_id), None)
                if straks is not None:
                    self._keur([straks], [*ents, *aan], info)
                kan = stuurbaar(straks)
            if kan:
                out[o.device_id] = {"gevonden": f, "dubbel": any(x is f for x in self._bf)}
        return out

    def _herken(self, u: Any) -> dict[str, Any] | None:
        """The battery Pro finds itself behind this unit, when the user added the unit. Also when Pro can steer it already: then the user may have chosen the wrong numbers.
        A device that waits for an answer about its sign or belongs to the supplier stays as it is."""
        if u is None or not u.gevonden or u.ext is None or aansturing.why_not(u.ext) not in ("", "alleen_uitlezen", "instelpunt_ontbreekt", "entiteiten_ontbreken"):
            return None
        return self._herkenbaar.get(u.device_id)

    def _broad_search(self, reg: Any, ents: list[dict[str, Any]], info: dict[str, Any], usable: Callable[[str], bool]) -> tuple[list[batteries.Found], list[tuple[str, str]]]:
        rows = []
        for e in ents:
            if e["platform"] == DOMAIN or e["platform"] in ems_koppeling.APPS or not e["entity_id"].startswith("sensor."):  # never what a battery app calculated itself
                continue
            x, a = reg.entities.get(e["entity_id"]), self._attrs(e["entity_id"]) or {}
            rows.append({**e, "unit": a.get("unit_of_measurement") or getattr(x, "unit_of_measurement", None), "device_class": a.get("device_class") or getattr(x, "device_class", None) or getattr(x, "original_device_class", None),
                         "name": getattr(x, "name", None), "friendly_name": a.get("friendly_name")})
        return batteries.find_broad(rows, info, usable)

    def _log_found(self, rejected: list[tuple[str, str]]) -> None:
        """Debug log: what was found (with its entities) and which devices were not counted as a battery and why; only when it changes."""
        view = (tuple((f.naam, f.merk, tuple(sorted((r, v) for r, v in f.entities.items() if v))) for f in self._bf), tuple(sorted(rejected)))
        if view != self._bf_log:
            self._bf_log = view
            for naam, merk, ents in view[0]:
                _LOGGER.debug("Batterijplan Pro: battery found: %s (%s): %s", naam, merk, dict(ents))
            for naam, why in view[1]:
                _LOGGER.debug("Batterijplan Pro: not counted as a battery: %s: %s", naam, why)
            if not view[0]:
                _LOGGER.debug("Batterijplan Pro: no battery found")

    def _watch_battery(self) -> None:
        """Say in the log which battery blocks the plan; and when Pro runs without any battery while one is there (added or appeared after the start), load Pro again, once per start of Home Assistant."""
        eng = self.engine
        if eng is None:
            return
        units = tuple(getattr(eng.adapter, "units", ()))
        if not units:
            store = getattr(self.hass, "data", None)
            if isinstance(store, dict) and not store.get(f"{DOMAIN}_herladen") and self.found_batteries():
                store[f"{DOMAIN}_herladen"] = True
                _LOGGER.warning("Batterijplan Pro: a battery is there but Pro started without one: loading Pro again")
                self.hass.async_create_task(self.hass.config_entries.async_reload(self.config_entry.entry_id))
            return
        if all(u.gevonden for u in units) and len(units) < len(UNIT_KEYS):  # (1.0.9) a battery that appears after the start: load Pro again, once per battery
            have = {u.device_id for u in units}
            store = getattr(self.hass, "data", None)
            if isinstance(store, dict):
                seen = store.setdefault(f"{DOMAIN}_nieuw", set())
                new = {f.device_id for f in self.found_batteries() if f.device_id and f.entities.get("soc") and f.entities.get("power")} - have - set(self.book.weg) - seen
                if new:
                    seen.update(new)
                    _LOGGER.warning("Batterijplan Pro: a new battery was found: loading Pro again")
                    self.hass.async_create_task(self.hass.config_entries.async_reload(self.config_entry.entry_id))
        missing = []
        for u in units:
            if self.settings.get(PAUSE_UNIT_KEYS.get(u.key, "")):
                continue
            try:
                if 0 <= float(self._state(u.soc)) <= 100:
                    continue
            except (TypeError, ValueError):
                pass
            missing.append(f"{u.key} ({u.soc} = {self._state(u.soc)})")
        if missing != self._missing:
            self._missing = missing
            if missing:
                _LOGGER.warning("Batterijplan Pro: no plan, no usable charge level of: %s", ", ".join(missing))

    def unit_keys(self) -> tuple[str, ...]:
        """The batteries that get settings, sensors and screen lines (``const.units_present``). Fixed from the start of this entry: a battery that is added later shows after a reload."""
        return units_present((u.key for u in getattr(getattr(self.engine, "adapter", None), "units", ())), bool(self.settings.get(C_LAYOUT)))

    def setting_defs(self, platform: str) -> tuple[Any, ...]:
        """The settings of one platform that get an entity now: those of the batteries that are there; a new installation that did not finish its first start only those of that start."""
        defs = pro_settings.for_units(platform, self.unit_keys())
        return defs if self.first_done() else tuple(d for d in defs if pro_settings.in_first_start(d.key))

    def first_done(self) -> bool:
        return self.settings.get(C_FIRST_DONE) is not False

    def _bronnen_data(self, eng: Any) -> dict[str, Any]:
        """The attributes of the sources sensor: the sources, what Pro found, the messages, the EMS and (1.1.2) the check of the installation."""
        view = {**eng.bronnen_view(), "gevonden": self.found_view(), "meldingen": self.meldingen_view(), "ems": self.ems_view(), "pauze": self._pauze_view(eng)}
        try:
            view["check"] = self.check_view(eng, view)
        except Exception:  # noqa: BLE001 - the check only shows: a fault in it never stops Pro
            _LOGGER.debug("Batterijplan Pro: check of the installation failed", exc_info=True)
        view["weet"] = self.weet.view(eng)  # (1.2.0) guards itself: a fault gives {}
        return view

    def check_view(self, eng: Any, view: dict[str, Any]) -> list[dict[str, Any]]:
        """(1.1.2) "Check my installation": the facts Pro already has, per part green, orange or red (``installatiecheck``). Looks only."""
        net = next((r.get("kwaliteit") for r in view.get("bronnen", []) if r.get("soort") == "net"), None)
        m = eng.price_model()
        readings = {u.key: u for u in (eng.reading.units if eng.reading is not None else [])}
        gevonden = view.get("gevonden", {})
        rows = {r.get("unit"): r for r in gevonden.get("batterij_profielen", []) if r.get("unit")}
        fase_nodig = len(eng.fase.sensoren) == 3
        bats = []
        for u in getattr(eng.adapter, "units", ()):
            rd, row = readings.get(u.key), rows.get(u.key, {})
            if u.key in eng.pauze:
                bats.append({"naam": u.name, "apparaat": row.get("apparaat") or "", "pauze": (self.pauze_boek.get(u.key) or {}).get("sinds") or True})
                continue
            bats.append({"naam": u.name, "apparaat": row.get("apparaat") or "", "lezen": rd is not None and rd.soc is not None and rd.power_w is not None,
                         "sturen": bool(row.get("kan_sturen")) if row else bool(u.ctl_mode and u.ctl_action and u.ctl_charge_w and u.ctl_discharge_w),
                         "aanzetten": bool(row.get("aanzetten")), "bezig": bool(row.get("aanzetten_bezig")), "herken": "" if row.get("reden_niet") == "stuurgetal_dubbel" else row.get("herken") or "", "zelf": (eng.zelf_view(u.key) or {}).get("stand") or "", "fase": eng.fase.herkomst(u.key)[0] is not None if fase_nodig else None})
        return installatiecheck.controle(net=net, prijzen=eng.plan_meta.get("reden") != "geen prijzen", zon=bool(eng.pv_kw_ruw), zon_meter=any(r.get("soort") == "zon" for r in view.get("bronnen", [])),
                                         prijs_mist=bool(ems_koppeling.prijs_ontbreekt(m.contract, eng.basis_van_bron(m), m.storage_fee, m.energy_tax, m.vat, m.price_fixed, m.price_day, m.price_night)),
                                         batterijen=bats, meldingen=bool(self.mld.toestellen), ems_aan=bool(self.ems_aan))

    def found_view(self) -> dict[str, Any]:
        """What Pro found by itself, for the first start and the settings (shown only): the price sources, the batteries and the country."""
        found, now = self.price_found(), self._price_id
        used = [u.key for u in getattr(self.engine.adapter, "units", ()) if u.gevonden] if self.engine is not None else []  # the units that are batteries Pro found itself
        bats = [f for f in self.found_batteries() if f.device_id not in self.book.weg]  # taken away: not in the list
        akey = self.action_key()  # the price source that is read through an action (EnergyZero, EasyEnergy, Tibber, the official Nord Pool), if that is the one in use
        return {"prijs": [{**{k: f[k] for k in ("key", "label", "leesbaar", "sensor")}, "via_actie": bool(f["actie"])} for f in found], "prijs_sensor": now, "prijs_actie": akey,
                "prijs_rijen": len(self._fetched["rijen"]) if akey and self._fetched["sleutel"] == akey else 0, "prijs_basis_hint": pricesrc.BASIS_HINT.get(akey, ""), "prijs_bron": "ems" if shared_source.is_ems(now) else pricesrc.source_of(found, now),
                "land": self.country(), "land_ha": str(self.hass.config.country or "").lower(), "batterijen": [b.as_dict() for b in bats], "batterijen_in_gebruik": used,
                "batterijen_meer": max(len(bats) - len(UNIT_KEYS), 0), **self.profiles_view(bats)}

    def _besturing_uit(self, device_id: str) -> list[str]:
        """The control entities of this battery that the user switched off (Pro does not look at entities that are off): their keys."""
        try:
            reg = er.async_get(self.hass)
            off = [{"entity_id": e.entity_id, "platform": e.platform, "translation_key": getattr(e, "translation_key", None), "unique_id": getattr(e, "unique_id", None), "original_name": getattr(e, "original_name", None)}
                   for e in er.async_entries_for_device(reg, device_id, include_disabled_entities=True) if getattr(e, "disabled_by", None)]
            return batteries.disabled_controls(off)
        except (AttributeError, TypeError, KeyError):
            return []

    def _aan_te_zetten(self, f: batteries.Found, besturing: bool) -> tuple[list[str], bool]:
        """(1.1.2) The entities of this battery that Pro needs and its integration keeps switched off, and whether the user switched one off (``batteries.aan_te_zetten``). Looks only."""
        if not f.device_id:
            return [], False
        try:
            reg = er.async_get(self.hass)
            ents = [{"entity_id": e.entity_id, "platform": e.platform, "translation_key": getattr(e, "translation_key", None), "unique_id": getattr(e, "unique_id", None),
                     "original_name": getattr(e, "original_name", None), "disabled_by": str(getattr(getattr(e, "disabled_by", None), "value", getattr(e, "disabled_by", None)) or "")}
                    for e in er.async_entries_for_device(reg, f.device_id, include_disabled_entities=True)]
            prof, _herkend = batteries.display_profile(f, self.book.versie.get(f.device_id, ""))
            t = profiel_tabel.temp(getattr(prof, "key", None))
            aan = [(e["entity_id"], str(e["unique_id"] or "")) for e in ents if not e["disabled_by"]]
            missen = [keys for keys in ((t.max_keys, t.min_keys) if t is not None else ()) if keys and celtemp.zoek(aan, keys) is None]
            geen_vermogen = besturing and f.merk != "marstek" and not f.entities.get("power") and not (f.entities.get("power_charge") and f.entities.get("power_discharge"))
            return batteries.aan_te_zetten(ents, besturing, missen, geen_vermogen)
        except (AttributeError, TypeError, KeyError):
            return [], False

    async def _aanzetten(self, device_id: str) -> list[str]:
        """(1.1.2) Only after the button of the user (administrators): switch on what Pro needs of this one battery and the integration keeps off. Home Assistant loads that integration again by itself
        (after about 30 seconds); Pro loads itself again after that. What the user switched off stays off."""
        f = next((x for x in self.found_batteries() if x.device_id == device_id and device_id not in self.book.weg), None)
        if f is None:
            return ["apparaat"]
        row = next((r for r in self.profiles_view([f]).get("batterij_profielen", []) if r.get("apparaat") == device_id), {})
        ids = list(row.get("aanzetten") or [])
        if not ids:
            return ["niets_aan_te_zetten"]
        reg = er.async_get(self.hass)
        for eid in ids:
            reg.async_update_entity(eid, disabled_by=None)
        self._aan_bezig[device_id] = time.time() + AANZETTEN_WACHT_S
        _LOGGER.info("Batterijplan Pro: switched on at the request of the user: %s", ", ".join(ids))
        if self._aan_herlaad is not None:
            self._aan_herlaad()

        async def _herlaad(_now: Any) -> None:
            self._aan_herlaad = None
            await self.hass.config_entries.async_reload(self.config_entry.entry_id)

        self._aan_herlaad = async_call_later(self.hass, AANZETTEN_WACHT_S, _herlaad)
        self._push()
        return []

    async def _aanzetten_dsmr(self) -> list[str]:
        """Only after the button of the user (administrators): switch on the one sensor with the DSMR version of the chosen grid meter that its integration keeps off.
        Home Assistant loads that integration again by itself (after about 30 seconds); Pro itself is not loaded again. What the user switched off stays off."""
        eid = self.weet.dsmr_aan_te_zetten()
        if not eid:
            return ["niets_aan_te_zetten"]
        er.async_get(self.hass).async_update_entity(eid, disabled_by=None)
        self.weet.aangezet(AANZETTEN_WACHT_S)
        _LOGGER.info("Batterijplan Pro: switched on at the request of the user: %s", eid)
        self._push()
        return []

    def integratie_naam(self, platform: str) -> str:
        """(1.2.0) The readable name of an integration; "" when it is not loaded."""
        try:
            from homeassistant.loader import async_get_loaded_integration
            return str(async_get_loaded_integration(self.hass, platform).name)
        except Exception:  # noqa: BLE001 - not loaded or an older Home Assistant
            return ""

    def _platform(self, entity_id: str) -> str:
        try:
            return str(getattr(er.async_get(self.hass).async_get(entity_id), "platform", "") or "") if entity_id else ""
        except (AttributeError, TypeError, KeyError):
            return ""

    def _marstek_weg(self, f: batteries.Found) -> str:
        """"api": a Marstek connected through the API of Marstek; "tcp": a Marstek over Modbus TCP; "" for everything else."""
        platforms = {self._platform(str(e)) for e in f.entities.values() if e}
        if platforms & set(batteries.API_PLATFORMS):
            return "api"
        if "marstek_modbus" in platforms or ("omnibattery" in platforms and "marstek" in f"{f.merk} {f.merk_label}".lower()):
            return "tcp"
        return ""

    def _dubbel_vragen(self, per: list[dict[str, Any]], wegen: dict[str, str]) -> None:
        """Next to a Marstek over Modbus TCP there is one through the API: ask whether it is the same battery (no address or serial number says so). Only for batteries Pro has a place for."""
        tcp = [r for r in per if wegen.get(r["apparaat"]) == "tcp" and r.get("unit")]
        for r in per:
            if wegen.get(r["apparaat"]) != "api" or not r.get("unit"):
                continue
            ander = next((t for t in tcp if [r["apparaat"], t["apparaat"]] not in self.book.niet_zelfde), None)
            if ander is not None:
                r["tcp_vraag"] = {"apparaat": ander["apparaat"], "naam": ander["naam"]}

    def _integratie(self, entity_id: str) -> str:
        """(1.1.2) The readable name of the integration (with its platform) of an entity; "" when the registry does not know it."""
        try:
            platform = str(getattr(er.async_get(self.hass).async_get(entity_id), "platform", "") or "") if entity_id else ""
        except (AttributeError, TypeError, KeyError):
            return ""
        if not platform:
            return ""
        try:
            from homeassistant.loader import async_get_loaded_integration
            naam = str(async_get_loaded_integration(self.hass, platform).name)
        except Exception:  # noqa: BLE001 - not loaded or an older Home Assistant: the platform says enough
            return platform
        return f"{naam} ({platform})"

    def _tempo_van(self, u: Any) -> dict[str, Any]:
        """How often Pro adjusts this unit and how fast it reacts (measured, else estimated), for the screens."""
        eng = self.engine
        rm = eng.nr.reactie.get(u.key)
        return aansturing.pace_view(u.ext, eng.tempo_van(u.ext), rm.reactie_s(time.time()) if rm is not None else None)

    def profiles_view(self, bats: list[batteries.Found]) -> dict[str, Any]:
        """What the screens need of the battery profiles: per battery found the profile with the source of every field, how Pro steers it and whether it can, the anonymous message for a new device,
        the list of profiles to choose from, the devices the user added and the simulation. Shown only; nothing here writes."""
        bats = [f for f in bats if f.device_id not in self.book.weg]
        all_units = list(getattr(self.engine.adapter, "units", ())) if self.engine is not None else []
        units = {u.device_id: u for u in all_units if u.device_id}
        unit_of = lambda f: batteries.unit_for(f, all_units, units)  # noqa: E731
        per: list[dict[str, Any]] = []
        wegen: dict[str, str] = {}  # how each Marstek is connected
        for f in bats:
            prof, herkend = batteries.display_profile(f, self.book.versie.get(f.device_id, ""))
            u = unit_of(f)
            if prof is not None and f.sturing:  # steered over Modbus TCP: the model stays, the way of control is that of the steering profile
                weg_ = profielen.by_key(f.sturing)
                prof = profielen.with_overrides(prof, soort=weg_.soort, schrijfwijze=weg_.schrijfwijze, gecontroleerd=False)
            row: dict[str, Any] = {"apparaat": f.device_id, "naam": f.naam, "profiel_info": prof.as_dict() if prof is not None else None, "herkend": herkend, "merk_label": "" if f.merk == "onbekend" else f.merk_label}
            wegen[f.device_id] = self._marstek_weg(f)
            sensor = next((self._verbinding[x] for x in (f.entities.get("power"), f.entities.get("soc"), getattr(u, "power", None)) if x in self._verbinding), "")
            if sensor and (stand := batteries.verbinding(self._state(sensor))):
                row["verbinding"] = stand  # shown only: nothing in the control or the messages reads it
            if wegen[f.device_id] == "api":
                row["via_api"] = True  # the screens advise against it; how Pro reads and steers it does not change
            if batteries.versie_vragen(f, self.book.versie.get(f.device_id, "")):
                row["versie"] = self.book.versie.get(f.device_id, "")  # present = the user may name the version
            naam_int = self._integratie(f.entities.get("soc") or getattr(u, "soc", ""))  # (1.1.2) which integration reads this battery, for the report
            if naam_int:
                row["integratie"] = naam_int
            if u is not None:
                row["unit"] = u.key
                row["handmatig"] = not u.gevonden
                if (zc := self.engine.zelf_view(u.key)) is not None:
                    row["zelfcontrole"] = zc  # what the check of a battery of a new make says
                if gm := self.engine.gemeten_view(u.key):
                    row["gemeten"] = {k_: round(v_) for k_, v_ in gm.items()}  # the power that is set in the battery, as Pro measured it
                row["bevestigd"] = self.engine.confirmed(u.key)  # (the screens: known without a reading of the battery too)
                row["stuurschakelaar"] = f"switch.{DOMAIN}_{STEER_UNIT_KEYS[u.key]}" if u.key in STEER_UNIT_KEYS else ""  # a unit is steered only when its own switch is on too
                if u.key in UNIT_KEYS:  # "vul in": the numbers of this unit's own settings (0 = automatic), the same ones as in the settings per battery
                    row["invul"] = {f_: f"number.{DOMAIN}_{unit_opt(u.key, o)}" for f_, o in (("capacity_kwh", "capaciteit_kwh"), ("max_charge_w", "max_laden_w"), ("max_discharge_w", "max_ontladen_w"))}
            if u is not None and u.ext is not None:
                row.update({"tempo": self._tempo_van(u), "kan_sturen": aansturing.can_steer(u.ext), "reden_niet": aansturing.why_not(u.ext), "leverancier": u.ext.leverancier})
                if f.alleen_lezen:
                    row["alleen_lezen"] = True  # the screens say so in one sentence
                if u.ext.blok == "teken_twijfel":
                    row["richting"] = "twijfel"
                elif f.richting_goed and u.ext.blok:  # the screens: the button that puts the direction right, with what it sets (also of the power that is read)
                    row.update({"richting": "verkeerd", "richting_code": u.ext.blok, "richting_zet": dict(f.richting_goed)})
            elif u is not None:  # Marstek: written as before; without its four control entities only read (shown as "read only")
                kan = bool(u.ctl_mode and u.ctl_action and u.ctl_charge_w and u.ctl_discharge_w)
                row.update({"tempo": self._tempo_van(u), "kan_sturen": kan, "reden_niet": "" if kan else "entiteiten_ontbreken", "leverancier": False})
                if u.gevonden and getattr(f, "vermogen_bron", None) == "alt":  # a power entity whose sign is not certain: the user sees the present reading and can turn it round
                    row["vermogen_teken"] = "-laden" if u.power_sign < 0 else "+laden"
            if u is not None and (ander_ := self.engine.dubbel_van(u.key)) is not None and row.get("kan_sturen"):  # on the same control as another battery: Pro steers that one
                row.update({"kan_sturen": False, "reden_niet": "stuurgetal_dubbel", "dubbel_met": self._unit_namen(self.engine).get(ander_, ander_)})
            if u is not None and row.get("kan_sturen") and self.engine.niet_alleen(u.key):
                row.update({"kan_sturen": False, "reden_niet": "niet_alleen"})
            if row.get("tempo") and not row.get("kan_sturen"):
                row["tempo"]["elke_s"] = None  # Pro cannot steer it: no pace to show
            if row.get("reden_niet") == "instelpunt_ontbreekt" and f.via and f.profiel == profielen.HUB_KEY:
                row["reden_niet"] = "stapel"  # a battery in a stack: only the master can be steered
            if row.get("reden_niet") in ("entiteiten_ontbreken", "instelpunt_ontbreekt") and (off := self._besturing_uit(f.device_id)):
                row["reden_niet"], row["uit"] = "entiteiten_uit", off
            if (h := self._herken(u)) is not None:  # added by the user, but Pro knows this battery and can steer it when it finds it itself
                row["herken"] = "dubbel" if h["dubbel"] else "een"
                if not row.get("kan_sturen") and row.get("reden_niet") != "stuurgetal_dubbel":
                    row["reden_niet"] = "zelf_toegevoegd"
            ids, zelf = self._aan_te_zetten(f, not row.get("kan_sturen"))  # (1.1.2) the button Aanzetten in Instellingen > Batterijen
            if ids:
                row["aanzetten"] = ids
            if zelf:
                row["zelf_uit"] = True
            if profiel_tabel.temp(getattr(prof, "key", None)) is None:  # (1.1.2) why there is no cell temperature, for the report (only used when there is none)
                row["temp_reden"] = "profiel"
            else:
                t_ids, t_zelf = self._aan_te_zetten(f, False)
                row["temp_reden"] = "uit" if t_ids or t_zelf else "niet_gevonden"
            if self._aan_bezig.get(f.device_id, 0) > time.time():
                row["aanzetten_bezig"] = True
            if u is not None and f.sturing:
                row["vermogen_teken"] = "-laden" if u.ext is not None and u.ext.power_sign < 0 else "+laden"
            unknown = prof is None or f.merk == "onbekend"  # a battery Pro has no profile for
            if prof is not None and (getattr(f, "profiel_obj", None) is not None):  # a device the user described: the anonymous message for "Nieuw apparaat"
                ents = {r: str(e) for r, e in f.entities.items() if e}
                row["delen"] = profielen.share_payload(prof, VERSION, ents, prof.opties)
                try:
                    row["delen"].update(self._share_details(ents))
                except Exception:  # noqa: BLE001 - the extra lines of the message may never break the sensor
                    _LOGGER.debug("Batterijplan Pro: the details for a new device could not be read", exc_info=True)
            elif unknown:  # (15-12-2026) no profile: the message for "Nieuw apparaat" without the user typing anything, and a proposal for the control entities
                ents = {r: str(e) for r, e in f.entities.items() if e}
                row["delen"] = profielen.share_unknown(ents, VERSION)
            if (unknown or getattr(f, "profiel_obj", None) is not None) and re.fullmatch(r"[0-9a-f]{20,}", str(f.device_id)):
                try:
                    items, dev = self._device_items(f.device_id)
                    row.setdefault("delen", profielen.share_unknown({r: str(e) for r, e in f.entities.items() if e}, VERSION))
                    row["delen"].update(profielen.device_dump(items, dev, self._ha_version()))
                    if unknown and (voorstel := profielen.propose_controls(items)):
                        row["voorstel"] = {**voorstel, "entiteiten": {**{r: str(e) for r, e in f.entities.items() if e and r in ("soc", "power")}, **voorstel["entiteiten"]}, "merk": _short(dev.get("manufacturer")), "model": _short(dev.get("model"))}  # no name of the user: the proposal holds entity ids that stay on this screen; "soc" and "power" are what Pro found
                except Exception:  # noqa: BLE001 - what is added to the message and the proposal may never break the sensor
                    _LOGGER.debug("Batterijplan Pro: the entities of a device could not be read", exc_info=True)
            try:
                if (v_ := self._profiel_vraag(f, prof, u)) is not None:
                    row["profielvraag"] = v_
            except Exception:  # noqa: BLE001 - the question may never break the sensor
                _LOGGER.debug("Batterijplan Pro: the question about the profile could not be made", exc_info=True)
            read = next((x for x in getattr(getattr(self.engine, "reading", None), "units", ()) if u is not None and x.key == u.key), None)
            if read is not None:  # (13-12-2026) what Pro really reads from the integration (or takes from the model), for the screen
                row["waarden"] = {k_: round(v_, 3) if k_ == "capacity_kwh" else round(v_) for k_, b_, v_ in (("capacity_kwh", "capaciteit_kwh", read.nominal_kwh), ("max_charge_w", "max_laden_w", read.max_charge_w), ("max_discharge_w", "max_ontladen_w", read.max_discharge_w))
                                  if read.bron.get(b_) in ("batterij", "model", "ems", "gemeten")}
            per.append(row)
        self._dubbel_vragen(per, wegen)
        sim = self.book.sim
        return {"batterij_profielen": per, "weggehaald": [{"apparaat": k, "naam": v} for k, v in self.book.weg.items()], "profielen": [{k: v for k, v in {"key": p.key, "label": p.label(), "merk": p.merk, "soort": p.soort, "ronde": p.ronde, "kan_sturen": p.can_write, "leverancier": p.leverancier, "merk_label": p.merk_label, "model": p.model, "variant": p.variant, "capacity_kwh": p.capacity_kwh, "max_charge_w": p.max_charge_w, "max_discharge_w": p.max_discharge_w,
                                                "teken": p.teken_batterijvermogen, "teken_instelpunt": p.teken_instelpunt, "opties": dict(p.opties)}.items() if v not in (None, False, "", {})} for p in profielen.PROFILES],  # empty fields left out: the attribute is read live
                "soorten": {str(k): {kk: vv for kk, vv in v.items()} for k, v in profielen.KINDS.items()},
                "apparaten": {"eigen": self.book.eigen, "teken": self.book.teken},
                "simulatie": {"aan": bool(sim.get("aan")), "lijst": list(sim.get("lijst", [])), "scenario": sim.get("scenario", "wisselend"), "resultaat": self._sim_result(sim)}}

    async def async_meldgegevens(self, toen: float | None) -> dict[str, Any]:
        """The input for ``meldgegevens.blok``: what Pro already has, plus from Home Assistant itself which integration a source comes from, its version, how old the value is and
        the warnings of Pro in the log (only the file, the line and the kind). Nothing is asked from a device."""
        data, nu = self.data or {}, time.time()
        extra: dict[str, Any] = {}
        for r in (data.get("bronnen") or {}).get("bronnen") or []:
            eid = str(r.get("entiteit") or "").split(",")[0].strip()
            st = self.hass.states.get(eid) if re.fullmatch(r"[a-z_]+\.[a-z0-9_]+", eid) else None
            if st is not None:
                bij = getattr(st, "last_reported", None) or getattr(st, "last_updated", None)
                extra[str(r.get("soort"))] = {"platform": getattr(er.async_get(self.hass).async_get(eid), "platform", None), "leeftijd_s": max(0.0, nu - bij.timestamp()) if bij is not None else None}
        rijen = ((data.get("bronnen") or {}).get("gevonden") or {}).get("batterij_profielen") or []
        namen = {meldgegevens.integratie(x) for x in [*(e["platform"] for e in extra.values()), *(r.get("integratie") for r in rijen)]} & meldgegevens.INTEGRATIES
        return meldgegevens.blok({"data": data, "instellingen": dict(self.settings), "standaard": dict(DEFAULTS), "nu": nu, "moment": toen, "ha_versie": self._ha_version(), "versie": VERSION, "vorige_versie": self.vorige_versie or None,
                                  "gestart": time.monotonic() - self._started_mono, "kaart": dict(self.hass.data.get(CARD_VERSIONS_KEY) or {}), "bron_extra": extra, "integratie_versies": self._integratie_versies(namen), "fouten": self._eigen_fouten()})

    def _integratie_versies(self, namen: set[Any]) -> dict[str, str]:
        """The version of an integration that is loaded; one of Home Assistant itself has the version of Home Assistant and is left out."""
        out: dict[str, str] = {}
        for n in sorted(str(x) for x in namen):
            try:
                from homeassistant.loader import async_get_loaded_integration
                v = getattr(async_get_loaded_integration(self.hass, n), "version", None)
            except Exception:  # noqa: BLE001 - not loaded, or another Home Assistant: the name says enough
                continue
            if v:
                out[n] = str(v)
        return out

    def _eigen_fouten(self) -> list[dict[str, Any]]:
        """The latest warnings and faults of Pro in the log of Home Assistant (the integration system_log keeps them), newest first: where and which kind, never the text."""
        try:
            rijen = self.hass.data["system_log"].records.to_list()
        except (KeyError, AttributeError, TypeError):
            return []
        out: list[dict[str, Any]] = []
        for r in rijen if isinstance(rijen, list) else []:
            try:
                if not str(r["name"]).startswith(f"custom_components.{DOMAIN}"):
                    continue
                pad, regel = r["source"]
                soort = re.findall(r"^([A-Za-z_.]+)(?::|$)", str(r.get("exception") or ""), re.MULTILINE)
                out.append({"tijd": float(r["timestamp"]), "niveau": r["level"], "bestand": str(pad).rsplit("/", 1)[-1], "regel": regel, "soort": soort[-1].rsplit(".", 1)[-1] if soort else None, "aantal": r.get("count")})
            except (KeyError, TypeError, ValueError):
                continue
        return sorted(out, key=lambda x: -x["tijd"])[:meldgegevens.MAX_FOUTEN]

    def _ha_version(self) -> str:
        from homeassistant import const as ha_const

        return str(getattr(ha_const, "__version__", ""))

    def _device_items(self, device_id: str) -> tuple[list[dict[str, Any]], dict[str, Any]]:
        """(15-12-2026) EVERY entity of one Home Assistant device (the switched-off ones too), with what the registry and the state say of it (no names are used by the caller), and the device itself."""
        reg, devs = er.async_get(self.hass), dr.async_get(self.hass)
        items: list[dict[str, Any]] = []
        for e in er.async_entries_for_device(reg, device_id, include_disabled_entities=True):
            st = self.hass.states.get(e.entity_id)
            a = dict(st.attributes) if st is not None else {}
            items.append({"entity_id": e.entity_id, "platform": e.platform, "unique_id": getattr(e, "unique_id", None), "translation_key": getattr(e, "translation_key", None),
                          "device_class": a.get("device_class") or getattr(e, "device_class", None) or getattr(e, "original_device_class", None), "unit": a.get("unit_of_measurement") or getattr(e, "unit_of_measurement", None),
                          "min": a.get("min"), "max": a.get("max"), "step": a.get("step"), "options": a.get("options") or getattr(e, "options", None)})
        d = devs.async_get(device_id)
        return items, ({} if d is None else {"manufacturer": d.manufacturer, "model": d.model, "sw_version": d.sw_version})

    def _share_details(self, ents: dict[str, str]) -> dict[str, Any]:
        """The entities and the device behind a device of an unknown model, for the message "Nieuw apparaat" (``profielen.share_details`` keeps names and serial numbers out)."""
        roles: dict[str, dict[str, Any]] = {}
        device = None
        real = {r: e for r, e in ents.items() if re.fullmatch(r"[a-z_]+\.[a-z0-9_]+", e)}
        reg = er.async_get(self.hass) if real else None
        for role, eid in real.items():
            ent = reg.async_get(eid)
            st = self.hass.states.get(eid)
            if ent is None and st is None:
                continue
            a = dict(st.attributes) if st is not None else {}
            roles[role] = {"platform": getattr(ent, "platform", None), "unique_id": getattr(ent, "unique_id", None), "translation_key": getattr(ent, "translation_key", None),
                           "device_class": a.get("device_class"), "unit": a.get("unit_of_measurement"), "min": a.get("min"), "max": a.get("max"), "step": a.get("step"), "options": a.get("options")}
            if device is None and ent is not None and ent.device_id:
                d = dr.async_get(self.hass).async_get(ent.device_id)
                device = None if d is None else {"manufacturer": d.manufacturer, "model": d.model, "sw_version": d.sw_version}
        from homeassistant import const as ha_const

        return profielen.share_details(roles, device, str(getattr(ha_const, "__version__", "")))

    def _eigen_woorden(self, device_ids: list[str]) -> frozenset[str]:
        """The words of every name the user gave: home, areas, people and the names of the devices and their entities. None of them goes into the message."""
        names: list[Any] = [getattr(self.hass.config, "location_name", "")]
        for device_id in device_ids:
            d = dr.async_get(self.hass).async_get(device_id)
            names.append(getattr(d, "name_by_user", ""))
            for e in er.async_entries_for_device(er.async_get(self.hass), device_id, include_disabled_entities=True):
                names.append(getattr(e, "name", ""))
        try:
            from homeassistant.helpers import area_registry as ar  # noqa: PLC0415

            names.extend(a.name for a in ar.async_get(self.hass).async_list_areas())
        except ImportError:  # offline tests
            pass
        names.extend((s.attributes or {}).get("friendly_name") for s in self.hass.states.async_all("person"))
        return profielvraag.own_words(names)

    def _profiel_vraag(self, f: batteries.Found, prof: Any, u: Any) -> dict[str, Any] | None:
        """(the question "share the profile of your battery") None = this battery is tried well enough, else what the screen needs: which text, whether it may pop up and the filled-in form."""
        own = getattr(f, "profiel_obj", None) is not None
        st = profielvraag.stand(prof, f.merk, own)
        if not st:
            return None
        ids = [str(f.device_id)] if re.fullmatch(r"[0-9a-f]{20,}", str(f.device_id)) else []
        if not ids:  # a battery the user added: the devices behind the sensors of the battery
            reg = er.async_get(self.hass)
            for role in ("soc", "power", "power_charge", "ctl_setpoint_w"):
                ent = reg.async_get(str(f.entities.get(role) or ""))
                if ent is not None and ent.device_id and ent.device_id not in ids:
                    ids.append(ent.device_id)
        if not ids and not own:
            return None
        items: list[dict[str, Any]] = []
        dev: dict[str, Any] = {}
        for device_id in ids[:2]:
            more, d = self._device_items(device_id)
            items.extend(x for x in more if all(x["entity_id"] != y["entity_id"] for y in items))
            dev = dev or d
        known = st == "weinig"
        eigen = self._eigen_woorden(ids[:2])
        merk = str(prof.merk_label) if known else ""
        model = " ".join(x for x in (prof.model, prof.variant) if x and not x.startswith("via ")) if known else ""  # "via ..." names the route, not the type
        vorm = profielvraag.formulier(items, dev, merk, model, eigen)
        if own and prof is not None:  # what the user typed as make and model, only where the integration says nothing
            vorm["brand"] = vorm["brand"] or profielvraag.schoon(prof.merk_label, eigen, 40)
            vorm["model"] = vorm["model"] or profielvraag.schoon(prof.model, eigen, 40)
        if not known:
            merk, model = (x.replace("…", "").strip() for x in (vorm["brand"], vorm["model"].split(" (firmware", 1)[0]))
        naam = model if model.lower().startswith(merk.lower()) else " ".join(x for x in (merk, model) if x)
        wat = profielvraag.soort(st, prof, merk, model, f.device_id)
        paused = u is not None and u.key in self.engine.pauze
        return {"stand": st, "soort": wat, "naam": naam, "vraag": not paused and profielvraag.mag(self.book.vragen.get(wat), time.time()), "formulier": vorm}

    def _sim_result(self, sim: dict[str, Any]) -> dict[str, Any] | None:
        """The result of the simulation, calculated once per list and scenario (it is deterministic; it would otherwise run on every refresh)."""
        if not (sim.get("aan") and sim.get("lijst")):
            return None
        key = (tuple(sim["lijst"]), str(sim.get("scenario", "wisselend")))
        if self._sim_cache[0] != key:
            self._sim_cache = (key, simulatie.run(list(key[0]), key[1]))
        return self._sim_cache[1]

    def _price_sensor(self) -> str:
        """The sensor Pro reads the prices from: the one you chose (any sensor with a price list; an EMS unit is not used for it), else the first readable source found."""
        chosen = str(self.settings.get(CONF_PRICE_SENSOR) or "")
        return pricesrc.best(self.price_found(), "" if shared_source.is_ems(chosen) and chosen != CENTRAL_PRICE_SENSOR else chosen)

    def _has_now(self, eid: str) -> bool:
        """(1.0.9) Does this source give a price for the quarter that is running now? Only later prices do not count."""
        if not eid or self.hass.states.get(eid) is None:
            return False
        nu = time.time() // prices.QUARTER * prices.QUARTER
        return int(nu) in prices.list_prices(self._price_attrs(eid))

    def _price_fallback(self, niet: str) -> str:
        """Another source with prices ahead: first those of the price integrations, then any sensor with a price list per kWh. "" = none."""
        cands = [f["sensor"] for f in self.price_found() if f["leesbaar"]]
        cands += pricesrc.generic([(st.entity_id, dict(st.attributes)) for st in self.hass.states.async_all("sensor") if not ems_koppeling.eigen_waarde(st.entity_id, st.attributes)])  # never Pro's own shared price
        return next((e for e in cands if e != niet and not shared_source.is_ems(e) and self._has_now(e)), "")

    def _price_choice(self, now: float) -> str:
        """The source Pro reads now: the preferred one (``price_entity``); when that gives no prices ahead for FALLBACK_NA_S, another one. The preferred one is tried again every time."""
        pref = self.price_entity()
        if self._has_now(pref):
            self._price_bad_since = None
            return pref
        if self._price_bad_since is None:
            self._price_bad_since = now
        if now - self._price_bad_since < FALLBACK_NA_S:
            return pref
        return self._price_fallback(pref) or pref

    def _fallback_basis(self, key: str) -> str | None:
        """What the price of a source Pro falls back on contains: known for the action sources, and for Nord Pool (HACS) from its own VAT flag. None = the setting of the price basis counts."""
        if key == pricesrc.NORDPOOL:
            entries = self.hass.config_entries.async_entries("nordpool")
            vat = next((e.data["VAT"] for e in entries if isinstance(e.data.get("VAT"), bool)), None)
            return None if vat is None else "incl" if vat else "excl"
        return pricesrc.BASIS_HINT.get(key)

    def _price_problem(self) -> tuple[str, ...]:
        """Why the preferred source gives no prices: (code of ``pricesrc.no_price_text``, name)."""
        eid = self.price_entity()
        if not eid:
            return "geen_bron", ""
        key = self.action_key(eid)
        if key:
            return "actie", pricesrc.BY_KEY[key].label
        st = self.hass.states.get(eid)
        if st is None or str(st.state) == "unavailable":
            return "weg", eid
        if not prices.list_prices(self._price_attrs(eid)):
            return "geen_lijst", eid
        info = self._price_info()
        return "vandaag", eid, info["eerste"], info["laatste"]

    def _price_info(self) -> dict[str, Any]:
        """(1.0.9) Which price source Pro reads, with the first and last quarter it lists (for the report and the (i) at the price)."""
        eid = self._price_id or self.price_entity()
        got = prices.list_prices(self._price_attrs(eid)) if eid else {}
        zone = tijd.zone(str(self.hass.config.time_zone))
        hm = lambda t: datetime.fromtimestamp(t, zone).strftime("%d-%m %H:%M")  # noqa: E731
        stap = prices.list_step(self._price_attrs(eid)) if eid and got else 0
        return {"sensor": eid or "", "eerste": hm(min(got)) if got else "-", "laatste": hm(max(got)) if got else "-", "stap_s": stap}  # (1.1.2) stap_s: the resolution of the list, for "price this hour" and "quarter"

    def _price_watch(self) -> None:
        """Once a minute: which source, read it again (also when no change event came: a sensor that appeared after the start), and listen to the sources that may be used."""
        eng = self.engine
        if eng is None:
            return
        eid = self._price_choice(time.monotonic())
        changed = eid != self._price_id
        if changed:
            _LOGGER.debug("Batterijplan Pro: price source now %s (was %s)", eid or "none", self._price_id or "none")
            self._price_id = eng.sources.price_id = eid
        self._sync_price_listener()
        before = max(eng.raw, default=0)
        self._record_prices()
        eng.price_info = self._price_info()
        eng.price_problem = self._price_problem()
        if changed or max(eng.raw, default=0) > before:
            self.request_recalculate()
        if changed and self.action_key():
            self.hass.async_create_task(self.async_fetch_prices())

    def _sync_price_listener(self) -> None:
        eng = self.engine
        ids = [e for e in dict.fromkeys([self._price_id, self._price_sensor(), eng.sources.suite_id("prijs"), *(str(self.settings.get(k) or "").strip() for k in (CONF_OWN_BUY, CONF_OWN_SELL))]) if e]  # the shared price unit too (connected to the EMS): it may appear later
        if ids == self._price_watched:
            return
        self._drop_price_listener()
        if ids:
            self._price_unsub, self._price_watched = async_track_state_change_event(self.hass, ids, self._prices_changed), ids

    def _drop_price_listener(self) -> None:
        if self._price_unsub is not None:
            self._price_unsub()
        self._price_unsub, self._price_watched = None, []

    async def _tick_fetch(self, _now: Any = None) -> None:
        """Every 5 minutes: ask an action source again, at once when the last call gave nothing, else after 25 minutes."""
        key, f = self.action_key(self._fetch_target()), self._fetched
        if key and not (f["sleutel"] == key and f["om"] >= f["poging"] and time.monotonic() - f["om"] < 1500):
            await self.async_fetch_prices()

    def _fetch_target(self) -> str:
        """The sensor whose price action is asked: the one in use when it is such a source, else the preferred one (so it is tried again while another one stands in)."""
        return self._price_id if self.action_key(self._price_id) else self.price_entity()

    def action_key(self, eid: str | None = None) -> str:
        """The key of the price source that is read through an action for a price sensor (standard: the one in use), "" when the prices stand in the sensor itself."""
        eid = eid or self._price_id or self._price_sensor()
        if not eid or shared_source.is_ems(eid):
            return ""
        try:
            ent = er.async_get(self.hass).entities.get(eid)
        except (AttributeError, TypeError):
            return ""
        return pricesrc.action_source(self.price_found(), str(getattr(ent, "platform", "") or ""), self._attrs(eid)) if ent is not None else ""

    def _price_attrs(self, eid: str | None = None) -> dict[str, Any]:
        """The attributes Pro reads the price list from: those of the price sensor, or the rows of the last price action (in the layout of the Nord Pool sensor)."""
        eid = eid or self._price_id
        if ems_koppeling.eigen_waarde(eid, self._attrs(eid) if eid else None):
            return {}  # never Pro's own shared price
        key = self.action_key(eid)
        if key:
            f = self._fetched
            return {"raw_today": list(f["rijen"]), "unit_of_measurement": "EUR/MWh" if f["deler"] == 1000.0 else "EUR/kWh"} if f["sleutel"] == key else {}
        return self._attrs(eid)

    async def async_fetch_prices(self, _now: Any = None) -> None:
        """Read the prices of a source that only hands them out through an action (once after the start, every 30 minutes, and when the source changes). Nothing to do for any other source."""
        eid = self._fetch_target()
        key = self.action_key(eid)
        if not key or self.engine is None or self._fetch_busy:
            return
        self._fetch_busy = True
        f = self._fetched
        f["poging"] = time.monotonic()
        try:
            ent = er.async_get(self.hass).entities.get(eid)
            rows = await pricefetch.async_fetch_rows(self.hass, key, str(getattr(ent, "config_entry_id", "") or ""), dt_util.now(), self.hass.config.time_zone)
        finally:
            self._fetch_busy = False
        if rows:  # a failed call keeps the rows of the last one
            f.update({"sleutel": key, "rijen": rows, "deler": pricesrc.fetch_div(key), "om": time.monotonic()})
            self._record_prices()
            self.request_recalculate()

    def _registered(self, entity_id: str) -> bool:
        """Is this entity in the entity registry (it exists, also when it has no state yet right after a start)?"""
        try:
            return er.async_get(self.hass).async_get(entity_id) is not None
        except (AttributeError, TypeError, KeyError):
            return False

    def _state(self, entity_id: str) -> str | None:
        st = self.hass.states.get(entity_id)
        return None if st is None else str(st.state)

    def _age(self, entity_id: str) -> float | None:
        """Seconds since the entity was last updated (None = not known): the source layer judges the grid meter on it."""
        st = self.hass.states.get(entity_id)
        # last_reported moves every time the sensor reports (also the same value again), last_updated only when the value changes: a grid meter that reports 0 W for a quarter of an hour is alive
        lu = None if st is None else (getattr(st, "last_reported", None) or getattr(st, "last_updated", None))
        if lu is None:
            return None
        try:
            return max((datetime.now(timezone.utc) - lu).total_seconds(), 0.0)
        except (TypeError, ValueError):
            return None

    WISSEL_TXT = {"nl": "Batterijen afwisselen is uitgezet. Wil je het weer aan, dan kan dat in Instellingen, bij de tegel Experimenten.", "en": "Alternating batteries has been switched off. If you want it on again, you can do that in Settings, under the Experiments tile.",
                  "de": "Batterien abwechseln wurde ausgeschaltet. Möchtest du es wieder einschalten, geht das in den Einstellungen unter der Kachel Experimente."}

    def _wissel_melding(self) -> None:
        """Once: Batterijen afwisselen became an experiment and was switched off. Told only when it was on and there are at least two batteries; kept in the storage."""
        eng = self.engine
        if eng is None or self._wissel_gemeld or not eng.pro.get(CONF_WEAR_MELD):
            return
        r = eng.reading
        if r is None or len(getattr(r, "units", ()) or ()) < 2:
            return
        self._wissel_gemeld = True
        lang = str(getattr(self.hass.config, "language", "nl") or "nl")[:2].lower()
        persistent_notification.async_create(self.hass, self.WISSEL_TXT.get(lang, self.WISSEL_TXT["en"]), title="Batterijplan Pro", notification_id=f"{DOMAIN}_wissel_uitgezet")

    def _watch_sources(self, now: float | None = None) -> None:
        """A chosen source that fails for longer than its wait (``SourceWatch``) is told once in Home Assistant (Meldingen), in plain language; the message goes away when the source is back."""
        self._wissel_melding()
        eng = self.engine
        if eng is None:
            return
        if eng.plan_weg is not None and eng.weg_nu != eng.plan_weg:  # (1.1.2) a battery dropped out or came back: a new plan with the usable batteries
            self.request_recalculate()
        lang = str(getattr(self.hass.config, "language", "nl") or "nl")[:2].lower()
        for act, nid, alert in self.watch.step(time.time() if now is None else now, self._bron_alerts(eng, self.watch.told)):
            if act == "maak":
                t = shared_source.melding_tekst(alert, lang)
                persistent_notification.async_create(self.hass, t["tekst"], title=t["titel"], notification_id=nid)
            else:
                persistent_notification.async_dismiss(self.hass, nid)

    def _attrs(self, entity_id: str) -> dict[str, Any]:
        st = self.hass.states.get(entity_id)
        return dict(st.attributes) if st is not None else {}

    def _engine_args(self) -> tuple[Any, ...]:
        """Read in the event loop (settings, time zone); the engine itself is built in the executor."""
        return self.settings, self.hass.config.time_zone, self.country()

    # ---- start / stop
    async def async_start(self) -> None:
        self._signature = self.reload_signature()
        tijd.zet(str(self.hass.config.time_zone), dt_util.get_default_time_zone())  # (29-11-2026) the zone Home Assistant already holds: nothing is read from disk on the event loop
        args = self._engine_args()
        self.book = apparaten.DeviceBook.from_dict(await self._dstore.async_load())
        self.mld = meldingen.Meldingen.from_dict(await self._mstore.async_load())
        self._demping = meldingen.Demping(self.mld.told, self.mld.last)
        kept_pauze = (await self._pzstore.async_load()) or {}
        self.pauze_boek = {str(k): v for k, v in (kept_pauze.get("batterijen") or {}).items() if isinstance(v, dict) and self.settings.get(PAUSE_UNIT_KEYS.get(str(k), "")) and v.get("device_id") not in self.book.weg}
        found_now = self.found_batteries(force=True)
        units = battery.resolve_units(self._state, self._bf_rij if found_now is self._bf else found_now, UNIT_KEYS, self._registered, self.book.overrides, battery.units_from_book(self.book.eenheden) or None)
        units = tuple(u for u in units if not (u.gevonden and u.device_id in self.book.weg))  # taken away by the user: its place stays empty; nothing at all when there is neither
        units = pauze.vul_aan(units, self.pauze_boek)  # a paused battery that is not there keeps its place
        self.engine = await self.hass.async_add_executor_job(lambda: Engine(*args, self._state, self._attrs, units=units, age=self._age))
        eng = self.engine
        eng.gehouden = lambda: set(self.herstel.saved) | self._written_units
        self._pauze_bij()
        self._venus_e_zetten()
        eng.fase = fasegrens.Fasegrens.from_dict(await self._fstore.async_load(), await self._fase_sensoren())
        lat, lon = getattr(self.hass.config, "latitude", None), getattr(self.hass.config, "longitude", None)
        eng.location = (float(lat), float(lon)) if lat is not None and lon is not None else None  # for the daytime bonus (sunrise to sunset)
        data = await self._store.async_load()
        if data:
            eng.profile = eng.consumption.Profile.from_dict(data.get("profile"))
            eng.weg_profiel = eng.consumption.Profile.from_dict(data.get("profiel_weg"))
            eng.weg_dagen = {str(d) for d in data.get("weg_dagen") or []}
            eng.netkant = dict(data.get("netkant") or {})
            eng.reserve_dyn = dict(data.get("reserve_dyn") or {}) if isinstance(data.get("reserve_dyn"), dict) else {}
            eng.fase.test = fasetest.uit_opslag(data.get("fasetest"))
            eng.fasetest.pogingen = {str(k): int(v) for k, v in (data.get("fasetest_pogingen") or {}).items()}
            eng.zelf.uitslag = zelfcontrole.uit_opslag(data.get("zelfcontrole"))
            eng.eigengrens.rijen = eigengrens.uit_opslag(data.get("gemeten"))
            if afwezig.wis_testdag(data, eng.weg_dagen):
                eng.weg_profiel = eng.consumption.Profile()
            eng.sources.zon.herstel(data.get("zonwacht"))
            self._wissel_gemeld = bool(data.get("wissel_gemeld"))
            if "zonwacht" not in data:  # Once: the old daily "solar sensor" message ends without "it works again"
                self._demping.told.discard("bron:zon")
            eng.raw = {int(k): float(v) for k, v in (data.get("raw") or {}).items()}
            if int(data.get("raw_v") or 1) < 2:  # (1.0.9) once: an earlier version may have kept a price forecast as prices; the coming quarters are read again from the source
                eng.raw = {t: v for t, v in eng.raw.items() if t < time.time() // prices.QUARTER * prices.QUARTER}
            eng.ronde_laden(data.get("onderhoud"))  # the maintenance charge: when every battery was last empty and full, the moment Pro looks for or chose, and the step that runs
        eng.shadow = await self._load_shadow(type(eng.shadow))
        eng.peaks = eng.peak.PeakBook.from_dict(await self._pstore.async_load())
        eng.wear = type(eng.wear).from_dict(await self._wstore.async_load())
        eng.nomstat.hours = eng.wear.nom  # the measured hours are there at once after a start, not only when Pro has begun to steer
        eng.tuner = nomleer.Tuner.from_dict(eng.wear.tuner)  # the learned regulation values and the state (Lerend / Afgesteld / Opnieuw lerend)
        if eng.tuner.since < 1.0:
            first_log = eng.tuner.log[0]["t"] if eng.tuner.log else None
            eng.tuner.since = float(first_log) if first_log and first_log > 1 else time.time()
        eng.nr = nomregeling.NomRegeling.from_dict(eng.wear.fijn)  # profile, reaction times and fine tuning of the regulation on the meter only
        eng.nomhist = nomhist.NomHist.from_dict(await self._hstore.async_load())
        eng.power = type(eng.power).from_dict(await self._xstore.async_load())
        eng.actions = type(eng.actions).from_dict(await self._astore.async_load())
        self.note_settings("buiten Pro om (gezien bij de opstart)")  # a difference with the known values was made while Pro was not running, or by the start itself (noted by _migrate)
        eng.export = type(eng.export).from_dict(await self._kstore.async_load())
        eng.laad_lopend(await self._lstore.async_load(), time.time())
        eng.content = type(eng.content).from_dict(await self._ystore.async_load())
        cdata = (await self._cstore.async_load()) or {}
        eng.capacity = {str(k): v for k, v in cdata.get("dagen", {}).items() if isinstance(v, dict) and v.get("n")}
        eng.capacity_import = cdata.get("overgenomen") if isinstance(cdata.get("overgenomen"), dict) else {}
        if not eng.capacity_import:  # once: the capacity days of an earlier version (the marker is written even when there is nothing to take over)
            await self._take_over_capacity(eng)
        eng.spread = {str(k): v for k, v in ((await self._vstore.async_load()) or {}).get("dagen", {}).items() if isinstance(v, dict) and v.get("k")}
        self._backup_gelezen(await self._bstore.async_load())
        self._profile_snap, self._weg_snap = eng.profile.to_dict(), eng.weg_profiel.to_dict()
        self.started_on = str((data or {}).get("gestart") or self.started_on)
        self.vorige_versie = str((data or {}).get("versie") or "")  # (1.2.0) the version that saved last: another one than this = just updated (only for the block of Iets melden)
        if isinstance((data or {}).get("heeft_auto"), bool):
            eng.heeft_auto = data["heeft_auto"]  # (1.1.2) is there a car: remembered, so a start never makes the car button or the shared value flicker
        await self._migrate_confirmation(data, units)
        await self._ask_again(data, units)
        await self._lege_plaatsen(data, units)
        stored_mode = (data or {}).get("stuurmodus")
        self._mode_saved = stored_mode if stored_mode in (STEER_SHADOW, STEER_ACTIVE) else STEER_SHADOW
        kept = await self._hbstore.async_load()
        self.herstel = herstel.Book.from_dict(kept)
        eng.zelf.open = self.herstel.proef
        if kept is None:  # no file yet. Saved without the marker "herstel" = by an earlier version: an installation that was steering has Pro's own values on the battery now, so nothing is read until it was handed back once
            self.herstel.skip = set(UNIT_KEYS) if self._mode_saved == STEER_ACTIVE and "herstel" not in (data or {}) else set()
            if self.herstel.skip:
                await self._hbstore.async_save(self.herstel.to_dict())
        stored_ander = await self._ander_store.async_load()
        self.ander = ander.Ander.from_dict(stored_ander, time.time())
        self._ander_saved = self.ander.stored_key() if stored_ander else None
        if self.ander.vals_alarm({u.ext.ctl["ctl_direction"] for u in units if u.ext is not None and u.ext.ctl.get("ctl_direction")}):
            _LOGGER.info("Batterijplan Pro: an earlier version stopped steering because a direction without a power changed; that was no other system, so Pro goes on")
            self._mode_saved = STEER_ACTIVE  # it was steering, and the user did not switch it off since: a take-over only exists as long as the switch was not used
            self._ander_save()
            self._keuze_terug = True  # kept as soon as everything is loaded (``_started``)
        self._ander_zaai = not (stored_ander or {}).get("eigen") and self._mode_saved == STEER_ACTIVE
        self.takeover = (data or {}).get("overname") if isinstance((data or {}).get("overname"), dict) else None
        if self.takeover is None:
            await self._take_over_from_2x(eng)
        eng.takeover, eng.started_on = self.takeover, self.started_on
        eng.temp_lees = self.temp_nu  # (v1.2 section 4) the temperatures for switching on temperature: the same sensors as the shared datum, also without the connection to the EMS
        if self.ems_aan:  # koppeling v1.1: the stored values of the shared data are passed on at once (event "herstel", health "overgeslagen")
            bewaard = (await self._estore.async_load()) or {}
            stored = bewaard.get("gegevens") or {}
            nu = dt_util.now().isoformat()
            self.delen.herstel(bewaard.get("delen"), nu)
            for k, e in self._ems.items():
                e.herstel(stored.get(k) if isinstance(stored.get(k), dict) else None, nu)
                e.oude_dag(dt_util.now().date().isoformat())
            for b in self.profiel_batterijen():  # (v1.2) the profile of each battery: the stored value is passed on too
                e = self._profiel_eenheid(b)
                e.herstel(stored.get(f"profiel_{b}") if isinstance(stored.get(f"profiel_{b}"), dict) else None, nu)
            for b in self.temp_batterijen():  # (v1.2 section 2) the temperature of each battery: the stored value is passed on too
                self._temp_eenheid(b).herstel(stored.get(f"celtemperatuur_{b}") if isinstance(stored.get(f"celtemperatuur_{b}"), dict) else None, nu)
            eng.sources.ems_lees, eng.sources.ems_tekst, eng.sources.ems_voorrang = self._ems_lees, self._ems_tekst, self._ems_voorrang
            eng.sources.ems_laadplan, eng.sources.ems_eigen_gezond = self._ems_laadplan, self._ems_eigen_gezond
            if any(e.ooit for e in self._ems.values()):
                self._ems_at = time.time()  # the stored values stay visible (herstel / overgeslagen) until the first calculation after the start
        end = eng.last_settled_end()  # the stored shadow results are passed on unchanged after a start (event "herstel"); the last settled quarter is the last success
        for k in ("verschil_vandaag", "verschil_totaal"):
            self._cu[k]["succes"] = datetime.fromtimestamp(end, dt_util.DEFAULT_TIME_ZONE).isoformat() if end else None
        hass = self.hass
        s = self.settings
        self._teruglever_zoeken()  # before the listeners: the second meter sensor is followed too
        sources = eng.sources.entity_ids() + eng.adapter.entity_ids()
        self._unsub.append(async_track_state_change_event(hass, sources, self._source_changed))
        self._sync_control_listener()
        self._unsub.append(hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP, self._on_ha_stop))
        self._unsub.append(hass.bus.async_listen("mobile_app_notification_action", self._telefoon_antwoord))
        self._price_id = self.price_entity()
        eng.sources.price_id, eng.sources.forecast_ids = self._price_id, self._solcast_ids()
        eng.price_info = self._price_info()
        eng.price_problem = self._price_problem()
        self._sync_price_listener()
        self._unsub.append(self._drop_price_listener)
        self._unsub.append(async_track_time_interval(hass, self._tick, timedelta(seconds=10)))
        self._unsub.append(async_track_time_interval(hass, self._repeat_round, timedelta(seconds=1)))
        self._unsub.append(async_track_time_interval(hass, self._nom_round, timedelta(seconds=1)))  # (25-11-2026) the control round of the regulation on the meter only (only works while Pro steers)
        rep = getattr(ha_event, "async_track_state_report_event", None)
        if rep is not None and eng.sources.net_ids():
            try:  # the same value reported again counts for the pace of the meter; without it the pace comes from the changes only (a low percentile)
                self._unsub.append(rep(hass, sorted(eng.sources.net_ids()), self._nom_reported))
            except Exception:  # noqa: BLE001 - never let this stop the start of Pro
                _LOGGER.debug("state report listener failed", exc_info=True)
        try:
            self._nom_devices()
        except Exception:  # noqa: BLE001
            _LOGGER.debug("nom devices failed", exc_info=True)
        self._unsub.append(async_track_time_change(hass, self._tick_learn, minute=[0, 15, 30, 45], second=0))
        self._unsub.append(async_track_time_change(hass, self._tick_freeze, minute=[0, 15, 30, 45], second=1))
        self._unsub.append(async_track_time_change(hass, self._tick_plan, minute=[14, 29, 44, 59], second=30))
        self._unsub.append(async_track_time_change(hass, self._tick_capacity, minute=[7, 37], second=0))  # the capacity records of complete days, in the background
        self._unsub.append(async_track_time_change(hass, self._tick_spread, minute=[17, 47], second=0))  # the records for the price difference advice, in the background
        self._record_prices()
        self._unsub.append(async_track_time_interval(hass, self._tick_fetch, timedelta(minutes=5)))  # prices of a source that only answers an action (see pricefetch.py)
        self._unsub.append(async_at_started(hass, self._started))

    def _nom_slot(self, n: int) -> "Store[dict[str, Any]]":
        if n not in self._ndays:
            self._ndays[n] = Store(self.hass, STORAGE_VERSION, f"{DOMAIN}.{self.config_entry.entry_id}.nom.dag.{n:02d}")
        return self._ndays[n]

    async def _load_shadow(self, cls: Any) -> Any:
        """The shadow comparison and NOM from their day files. First start on the new layout (no marker yet): the old single file is read, moved to the day files and the marker is
        written LAST; the old file stays exactly as it is (it is never written again), so a move that was interrupted is simply done again from it, and what is already in the day files
        is kept (``nomopslag.merge_slot``)."""
        state = await self._nstore.async_load()
        if isinstance(state, dict) and state.get("opslag") == nomopslag.FORMAT:
            slots = {n: await self._nom_slot(n).async_load() for n in range(nomopslag.SLOTS)}
            self._saver.known(self._nstore.key, state)
            for n, content in slots.items():
                if content is not None:
                    self._saver.known(self._nom_slot(n).key, content)  # what is on disk: when the live content is the same, nothing is written
            return cls.from_dict(nomopslag.join(state, slots))
        old = await self._sstore.async_load()
        if not isinstance(old, dict) or not old:
            return cls.from_dict(None)  # a new installation: nothing to move
        new_state, new_slots = nomopslag.split(old)
        merged: dict[int, dict[str, Any] | None] = {}
        try:
            for n, content in sorted(new_slots.items()):
                store = self._nom_slot(n)
                merged[n] = nomopslag.merge_slot(await store.async_load(), content)
                await store.async_save(merged[n])
                self._saver.known(store.key, merged[n])
            await self._nstore.async_save(new_state)  # the marker, last
            self._saver.known(self._nstore.key, new_state)
            _LOGGER.info("Batterijplan Pro: the shadow comparison moved to one file per day (%d day files, once)", len(merged))
        except Exception:  # noqa: BLE001 - the old file is untouched: the next start tries again
            _LOGGER.exception("Batterijplan Pro: moving the shadow comparison to day files failed; the old file is untouched and the move is tried again at the next start")
            return cls.from_dict(old)
        for n in range(nomopslag.SLOTS):  # what other day files hold (written by an earlier try, or newer) counts too
            if n not in merged:
                merged[n] = await self._nom_slot(n).async_load()
        return cls.from_dict(nomopslag.join(new_state, merged))

    async def _migrate_confirmation(self, data: dict[str, Any] | None, units: "tuple[battery.UnitSpec, ...]") -> None:
        """Once, at the first start with the confirmation gate: an installation that already ran (its own storage exists) was steering its batteries before the gate came,
        so a found battery that is in use as a unit now counts as confirmed, without the user doing anything. A new installation (no storage yet) confirms nothing: a battery Pro finds there
        stays in Shadow until the user confirms it. A confirmation that is already there is never overwritten."""
        self._confirm_migrated = True  # written with the storage: from now on the migration never runs again
        if not data or data.get(MIGRATED_KEY) or not data.get("gestart"):
            return
        values = {CONFIRM_UNIT_KEYS[u.key]: u.device_id for u in units if u.gevonden and u.ext is None and u.device_id and u.key in CONFIRM_UNIT_KEYS and not self.settings.get(CONFIRM_UNIT_KEYS[u.key])}
        if not values:
            return
        await pro_settings.async_set_settings(self.hass, self.config_entry, values)  # Pro's own entry, through the one place that writes settings
        if self.engine is not None:
            self.engine.pro = self.settings
        _LOGGER.info("Batterijplan Pro: existing installation, found batteries in use counted as confirmed: %s", sorted(values))

    async def _ask_again(self, data: dict[str, Any] | None, units: tuple[Any, ...]) -> None:
        """(13-12-2026) A battery that 1.0.2 could only read may have been "confirmed" then. That was no permission to steer: it is cleared once. Also what pointed at a removed own link."""
        if not data or data.get(STEER_NEW_KEY):
            return
        new = {CONFIRM_UNIT_KEYS[u.key] for u in units if u.ext is not None and u.ext.profiel in NEW_STEERED and u.key in CONFIRM_UNIT_KEYS}
        values = {k: "" for k in CONFIRM_UNIT_KEYS.values() if self.settings.get(k) and (k in new or str(self.settings.get(k)).startswith("modbus:"))}
        if values:
            await pro_settings.async_set_settings(self.hass, self.config_entry, values)
            if self.engine is not None:
                self.engine.pro = self.settings

    async def _lege_plaatsen(self, data: dict[str, Any] | None, units: tuple[Any, ...]) -> None:
        """Once: a new installation used to get 800 W for all nine places, also for those without a battery. There it goes, so a battery that is added later works with its own power.
        A battery that is there, or was there (it was confirmed, or it gave or took energy), keeps what it has."""
        if not data or data.get(LEGE_PLAATSEN_KEY) or not self.settings.get(CONF_VOORZICHTIG):
            return
        gebruikt = {u.key for u in units} | set(self.book.eenheden) | {k for dag in self.engine.wear.days.values() for k in dag} | {k for k, c in CONFIRM_UNIT_KEYS.items() if self.settings.get(c)}
        values = {k: 0 for u in UNIT_KEYS if u not in gebruikt for k in (unit_opt(u, "max_laden_w"), unit_opt(u, "max_ontladen_w")) if self.settings.get(k) == VOORZICHTIG_W}
        if values:
            await pro_settings.async_set_settings(self.hass, self.config_entry, values, "lege plaats")
            self.engine.pro = self.settings

    async def _take_over_from_2x(self, eng: Engine) -> None:
        """Once, at the first start: take what 2.x has learned (read only from its storage files). Without 2.x Pro simply starts from zero."""
        found: dict[str, Any] = {"profile": None, "peaks": None}
        if self.source_2x is not None:
            found = await self.hass.async_add_executor_job(takeover.read_files, *self.source_2x)
        prof_x = found["profile"]
        if prof_x is None:  # the files could not be read: fall back to what the 2.x profile sensor shows (hours only)
            seed = self.hass.states.get(PROFILE_ENTITY_2X)
            prof_x = {"uur": seed.attributes.get("uur"), "n": seed.attributes.get("n")} if seed is not None else None
        merged, took = takeover.merge_profile(eng.profile.to_dict(), prof_x)
        if took["profiel"] or took["kwaliteit"]:
            eng.profile = eng.consumption.Profile.from_dict(merged)
        peaks = takeover.take_peaks(eng.peaks.to_dict(), found["peaks"])
        if peaks is not None:
            eng.peaks = eng.peak.PeakBook.from_dict(peaks)
        got = bool(took["profiel"] or took["kwaliteit"] or peaks is not None)
        self.takeover = {"bron": "2.x" if got else "geen", "datum": dt_util.now().date().isoformat(), **took, "piek": peaks is not None}
        if got:
            _LOGGER.info("Batterijplan Pro: learned data taken over once from the previous version (%s)", {k: v for k, v in self.takeover.items() if v is True})
        self._save_now(urgent=True)

    async def _take_over_capacity(self, eng: Engine) -> None:
        """Once: the capacity days that 2.x measured (read only from its storage file) go into Pro's own list, apart from Pro's own records. Without 2.x, or without days, the marker
        still says that it was tried, so it is never repeated."""
        raw = await self.hass.async_add_executor_job(takeover.read_capacity, *self.source_2x) if self.source_2x is not None else None
        days = capacity.imported_records(raw)
        eng.capacity_import = {"op": dt_util.now().date().isoformat(), "bron": "2.x" if days else "geen", "dagen": days}
        _LOGGER.info("Batterijplan Pro: %d capacity days taken over once from the previous version", len(days))
        self._saver.submit(self._cstore.key, self._cstore, {"dagen": eng.capacity, "overgenomen": eng.capacity_import}, 5)  # only this file: the start is still loading the rest

    async def async_prepare_stop(self) -> None:
        """Before an unload, a reload or a Home Assistant stop: stop steering and hand back what Pro forced."""
        if self._steering:
            self.steer_requested = STEER_SHADOW
            await self._control()

    async def _started(self, _hass: HomeAssistant) -> None:
        self.hass.async_create_task(self.async_fetch_prices())  # in the background: a price source that answers slowly must not hold up the first plan or the return to Steer
        self._sample()
        self.hass.async_create_task(self._geschiedenis_vullen())  # (1.1.0) the gap of the restart in the charts, from the history of Home Assistant
        # the quarter in which Pro started is usually not settled: fill it from the history as soon as it is over, not only at the next try
        self._unsub.append(async_call_later(self.hass, ems_delen.KWARTIER - time.time() % ems_delen.KWARTIER + NA_KWARTIER_S, self._na_kwartier))
        await self.async_recalculate()
        async_call_later(self.hass, 90, self._tick_capacity)  # the first capacity records, when the start is quiet again
        async_call_later(self.hass, 150, self._tick_spread)  # and those for the price difference advice
        if self._keuze_terug:
            self._keuze_terug = False
            self._save_now(urgent=True)
        if self._mode_saved == STEER_ACTIVE and self.steer_requested != STEER_ACTIVE:
            # Steer was chosen before the restart: take it up again now that Home Assistant has started. The control cycle still checks everything first
            # (nothing else steers the battery, readings known); until then Pro shows "steering blocked" and does nothing.
            _LOGGER.info("Batterijplan Pro: mode Steer restored after the start (checks first)")
            self.steer_requested = STEER_ACTIVE
            await self._control()

    @callback
    def async_stop(self) -> None:
        if self._aan_herlaad is not None:
            self._aan_herlaad()
            self._aan_herlaad = None
        for u in self._unsub:
            u()
        self._unsub = []
        if self._ctl_unsub is not None:
            self._ctl_unsub()
            self._ctl_unsub, self._ctl_watch = None, []
        self._save_now(urgent=True)  # everything that changed, also the slow data

    # ---- storage (own keys only)
    def _save_now(self, urgent: bool = False) -> None:
        """Hand the stores to Home Assistant, but only the ones whose content really changed since the last time (``opslag.Saver``). The slow data (the learned profile, wear, the learned real
        power) is looked at about once an hour (``SLOW_EVERY_S``), or at once when ``urgent`` (a choice of the user, a conflict, the take-over, unloading and stopping Home Assistant).
        Everything that is settled per quarter (the shadow comparison, the action log, the kWh fed in, the records per day, the peaks) is looked at every time; it is only written when it changed."""
        eng = self.engine
        if eng is None:
            return
        now = time.time()
        sv = self._saver
        if urgent or self._profile_snap is None or now - self._slow_at >= SLOW_EVERY_S:
            self._slow_at = now
            self._profile_snap, self._weg_snap = eng.profile.to_dict(), eng.weg_profiel.to_dict()
            sv.submit(self._wstore.key, self._wstore, eng.wear.to_dict(), 60)
            sv.submit(self._xstore.key, self._xstore, eng.power.to_dict(), 60)
            if getattr(eng, "_nom_hist_dirty", False):
                sv.submit(self._hstore.key, self._hstore, eng.nomhist.to_dict(), 60)
                eng._nom_hist_dirty = False
        sv.submit(self._store.key, self._store, {"wissel_gemeld": self._wissel_gemeld, "profile": self._profile_snap, "profiel_weg": self._weg_snap, "weg_dagen": sorted(eng.weg_dagen), "netkant": dict(eng.netkant), "reserve_dyn": dict(eng.reserve_dyn), "weg_gewist": True, "zelfcontrole": dict(eng.zelf.uitslag), "gemeten": copy.deepcopy(eng.eigengrens.rijen), "fasetest": dict(eng.fase.test), "fasetest_pogingen": dict(eng.fasetest.pogingen), "raw": {str(k): v for k, v in eng.raw.items()}, "raw_v": 2, "versie": VERSION,
                                                 "onderhoud": eng.ronde_bewaren(), "zonwacht": eng.sources.zon.to_dict(), "overname": self.takeover, "gestart": self.started_on, "heeft_auto": eng.heeft_auto, MIGRATED_KEY: self._confirm_migrated, STEER_NEW_KEY: True, LEGE_PLAATSEN_KEY: True,
                                                 "stuurmodus": STEER_SHADOW if self.ander.conflict and self.ander.conflict["vast"] else self._mode_saved, "herstel": 1}, 1)  # "herstel": saved by a version that keeps what the user had; a take-over that waits for the switch: a restart starts in shadow
        state, slots = nomopslag.split(eng.shadow.to_dict())  # the shadow comparison and NOM: a file per day; only the file of a day that changed is written (usually today)
        sv.submit(self._nstore.key, self._nstore, state, 5)
        for n in range(nomopslag.SLOTS):
            store = self._nom_slot(n)
            if n in slots or store.key in sv.fp:  # an empty day file that was never written is not made
                sv.submit(store.key, store, slots.get(n) or {"slot": n, "dagen": {}}, 5)
        sv.submit(self._pstore.key, self._pstore, eng.peaks.to_dict(), 30)
        sv.submit(self._cstore.key, self._cstore, {"dagen": eng.capacity, "overgenomen": eng.capacity_import}, 60)
        sv.submit(self._vstore.key, self._vstore, {"dagen": eng.spread}, 60)
        sv.submit(self._astore.key, self._astore, eng.actions.to_dict(), 30)
        sv.submit(self._ystore.key, self._ystore, eng.content.to_dict(), 60, skip_empty=not eng.content.eenheden)
        sv.submit(self._kstore.key, self._kstore, eng.export.to_dict(), 60)  # the kWh fed in per day count against the limits of the contract: settled per quarter, so written per quarter (when it changed)
        if urgent:
            self._save_lopend()

    def _save_lopend(self) -> None:
        """The running quarter: written after every settled quarter and when Pro stops, not every few seconds."""
        self._saver.submit(self._lstore.key, self._lstore, self.engine.bewaar_lopend(), 1)

    # ---- sampling
    def _sample(self) -> None:
        if self.engine is None:
            return
        t0 = time.monotonic()
        self.found_batteries()  # looked at once a minute: it also finds the AC sensor of a battery
        self.engine.ac_map, self.engine.sources.pv_map = self._ac, self._pv
        rows = self.engine.sample(time.time())
        now = time.time()
        if self.engine.netkant_nieuw:  # the stored house use was corrected, once
            self.engine.netkant_nieuw = False
            self._save_now(urgent=True)
            self.request_recalculate()
        if rows:
            for k in ("verschil_vandaag", "verschil_totaal"):
                self._cu_done(k, time.monotonic() - t0, True, "")
            self._save_now()
            self._save_lopend()
        if rows or now - self._last_push >= PUSH_EVERY_S:
            self._push()

    def _push(self) -> None:
        self._last_push = time.time()
        self.async_set_updated_data(self._build_data())

    @callback
    def _source_changed(self, event: Event) -> None:
        self._nom_reading(event)
        self._sample()
        # tight Nul op de Meter: while Pro steers, a new reading of the grid meter starts a control step at once (at most every FAST_MIN_S), so the set-point follows the meter
        # (1 s) instead of waiting for the ten second tick; the rest of the cycle (the screen, the messages) keeps its own pace
        eng = self.engine
        if self._steering and eng is not None and not self._fast_busy and event.data.get("entity_id") in eng.sources.net_ids():
            now = time.monotonic()
            if now - self._fast_last >= FAST_MIN_S:
                self._fast_busy, self._fast_last = True, now
                self.hass.async_create_task(self._fast_control())

    # ---- the regulation on the meter only: readings with their own time, the control round, the meter and the firmware
    def _teruglever_zoeken(self) -> None:
        """A meter with a sensor apart for feeding in: look in the registry for the partner of the chosen meter sensor (same device and integration, fixed key)."""
        eng = self.engine
        if eng is None:
            return
        found = ""
        try:
            reg = er.async_get(self.hass)
            e = reg.async_get(str(self.settings.get(CONF_SENSOR_NET) or ""))
            if e is not None and e.device_id:
                rij = lambda x: (x.entity_id, x.platform, str(x.unique_id or ""), str(getattr(x, "translation_key", None) or ""))  # noqa: E731
                found = shared_source.zoek_teruglever(rij(e), [rij(x) for x in er.async_entries_for_device(reg, e.device_id) if x.domain == "sensor" and not x.disabled_by])
        except Exception:  # noqa: BLE001 - without a registry there is nothing to find
            _LOGGER.debug("looking for the feed-in sensor failed", exc_info=True)
        eng.sources.net_terug_gevonden = found

    def _teruglever_later(self) -> None:
        """The partner sensor may appear after the start of Pro: look again and follow it then."""
        eng = self.engine
        if eng is None:
            return
        voor = eng.sources.net_terug_gevonden
        self._teruglever_zoeken()
        nieuw = eng.sources.net_terug_gevonden
        if nieuw and nieuw != voor:
            self._unsub.append(async_track_state_change_event(self.hass, [nieuw], self._source_changed))
            rep = getattr(ha_event, "async_track_state_report_event", None)
            if rep is not None:
                self._unsub.append(rep(self.hass, [nieuw], self._nom_reported))

    def _nom_reading(self, event: Event) -> None:
        """Hand the grid meter and the battery powers to the regulation, with the time of the reading itself (the pace of the meter, the reaction time per battery)."""
        eng = self.engine
        new = event.data.get("new_state")
        if eng is None or new is None:
            return
        eid = event.data.get("entity_id")
        try:
            w = float(new.state)
        except (TypeError, ValueError):
            old = event.data.get("old_state")
            if new.state in ("unavailable", "unknown") and old is not None and old.state not in ("unavailable", "unknown"):
                for u in getattr(eng.adapter, "units", ()):
                    if eid in (battery.power_ids(u) or [u.soc]):
                        eng.nr.weg(time.time(), u.key)
            return
        ts = _ts(new)
        if eid in eng.sources.net_ids():
            r = eng.sources.read("net")
            if r.tweede and eid in (r.entiteit, r.tweede):  # two sensors: the regulation gets the grid, never one half of it
                if r.waarde is not None:
                    eng.nr.meter(ts, r.waarde)
                return
            eng.nr.meter(ts, w)
            return
        for u in getattr(eng.adapter, "units", ()):
            if eid in battery.power_ids(u):
                v = w * u.power_sign if u.ext is None else battery.ext_power(u, self._state, self._attrs)  # (1.2.1) plus = charging, as the ask: a sensor that counts the other way round could never be measured
                if v is not None:
                    eng.nr.meting(u.key, ts, v)
                return

    @callback
    def _nom_reported(self, event: Event) -> None:
        """The grid meter gave the same value again (no change): it still counts for the pace of the meter."""
        if self.engine is not None and event.data.get("entity_id") in self.engine.sources.net_ids():
            self.engine.nr.meter(time.time(), None)

    def _nom_ask_changed(self, eid: str | None, ts: float) -> None:
        """A control entity of a battery changed (whoever wrote it): the new ask, for the reaction time."""
        eng = self.engine
        if eng is None or not eid:
            return
        ext = eng.exts()
        tcp = {k for k, e in ext.items() if e.profiel == profielen.MARSTEK_TCP}
        for key, ctl in eng.control_map().items():
            if key in eng.wacht:
                continue  # what another party asks says nothing about how fast the battery answers Pro
            if key in ext and (self._steering or key not in tcp):  # while Pro steers, its own order is noted just before it is sent (``vraag_noteren``): the entity itself can be late
                continue
            if key in tcp:  # (1.2.1) over Modbus TCP the same three entities have another role name: until 1.2.0 their asks never reached the measurement
                ctl = {r: ctl.get(f"ctl_{r}") for r in ("action", "charge_w", "discharge_w")}
            if eid not in (ctl.get("action"), ctl.get("charge_w"), ctl.get("discharge_w")):
                continue
            act = str(self._state(ctl.get("action") or "") or "").lower()
            num = lambda e: float(self._state(e) or 0) if e else 0.0  # noqa: E731
            try:
                w = num(ctl.get("charge_w")) if act == "charge" else -num(ctl.get("discharge_w")) if act == "discharge" else 0.0
            except ValueError:
                return
            eng.nr.vraag(key, ts, w)  # the time of the change itself: the same clock as the measured power
            return

    async def _nom_round(self, _now: datetime) -> None:
        """Every second: while Pro steers on the meter only, a control step when the round is due (the regulator itself takes one step per round; a reading of the meter in between changes nothing)."""
        eng = self.engine
        if eng is None or not self._steering or self._fast_busy or not eng.nom_meter():
            return
        now = time.monotonic()
        if now - self._fast_last >= eng.nom_ronde() - 0.3 or (now - self._fast_last >= FAST_MIN_S and eng.nom_klaar(time.time())):
            self._fast_busy, self._fast_last = True, now
            await self._fast_control()

    async def _repeat_round(self, _now: datetime) -> None:
        """Every second: send the last set point again to a battery that lets go without it (``engine.herhalen``: only Victron). Apart from the control round and never through it: no line in the
        action log, no new ask for the learning, no pace. Never at the same time as a control step, and never two rounds at once."""
        eng = self.engine
        if eng is None or not self._steering or self._herhaal_bezig or self._lock.locked() or not any(profielen.herhaal_s(e) for e in eng.exts().values()):
            return
        self._herhaal_bezig = True
        try:
            async with self._lock:
                now = time.time()
                if not self._steering or self.steer_requested != STEER_ACTIVE:
                    return
                cmds = [c for c in eng.herhalen(now) if c.unit not in self._away and c.unit not in eng.wacht and now >= self._herhaal_na.get(c.unit, 0.0) and self._state(c.entity_id) not in (None, "unavailable", "unknown")]
                if not cmds:
                    return
                self._own(self._herhaal_ctx.id)
                sent: list[Any] = []
                await actuator.async_send(self.hass, cmds, self._allowed_control(), steering=True, context=self._herhaal_ctx, done=sent)
                eng.herhaald(sent, now)
                self._herhaal_na.update({c.unit: now + HERHAAL_RUST_S for c in cmds if c not in sent})  # it does not arrive: the control step tells that; here not again every second
        finally:
            self._herhaal_bezig = False

    def _nom_devices(self) -> None:
        """The integration of the grid sensor (a fast meter or P1) and the firmware of each battery (another firmware: the reaction time is measured again)."""
        eng = self.engine
        if eng is None:
            return
        ent, dev = er.async_get(self.hass), dr.async_get(self.hass)
        net = sorted(eng.sources.net_ids())
        e = ent.async_get(net[0]) if net else None
        eng.nr.platform = e.platform if e is not None else None
        eng.koppelingen()
        zien: dict[str, str | None] = {}
        for u in getattr(eng.adapter, "units", ()):
            d = dev.async_get(u.device_id) if getattr(u, "device_id", None) else None
            if d is None:
                pe = ent.async_get(u.power) if u.power else None
                d = dev.async_get(pe.device_id) if pe is not None and pe.device_id else None
            if d is not None:
                zien[u.key] = d.sw_version
        eng.nr.firmware_ronde(time.time(), zien)  # (18-12-2026) only the version number counts, and units that swap versions together are no news

    async def _fast_control(self) -> None:
        try:
            await self._control(fast=True)
        except Exception:  # noqa: BLE001 - a fast step that fails must never stop the regular cycle
            _LOGGER.debug("fast control step failed", exc_info=True)
        finally:
            self._fast_busy = False

    async def _tick(self, _now: datetime) -> None:
        if getattr(self, "_model_wacht", False):  # a battery that was not there yet at the start: its lowest level follows as soon as it is
            self._venus_e_zetten()
        self._sample()
        self._watch_sources()
        await self._control()
        try:
            self.delen.tik(time.time())  # after the control step: what is shared never makes it wait
        except Exception:  # noqa: BLE001 - sharing must never disturb the control cycle
            _LOGGER.debug("sharing failed", exc_info=True)
        try:
            await self._tick_meldingen()
        except Exception:  # noqa: BLE001 - a message that fails must never disturb the control cycle
            _LOGGER.debug("messages failed", exc_info=True)

    async def _tick_learn(self, _now: datetime) -> None:
        if self.engine is not None:
            self._venus_e_zetten()
            try:
                self._nom_devices()
            except Exception:  # noqa: BLE001 - the registries are only read; a failure must never stop the learning
                _LOGGER.debug("nom devices failed", exc_info=True)
            self.engine.learn(time.time())
            self._save_now()

    async def _tick_freeze(self, _now: datetime) -> None:
        if self.engine is not None:
            self.engine.freeze(time.time())

    # ---- prices and plan
    @callback
    def _record_prices(self) -> None:
        """Keep the Nord Pool price of every quarter the sensor lists (past prices never change)."""
        if self.engine is not None:
            now = time.time()
            if self._price_id:
                attrs, terugval = self._price_attrs(), self._price_id != self.price_entity()
                bron = "all-in" if prices.all_in_layout(attrs) else None
                if bron is None and terugval:  # a source Pro fell back on: what it holds is known for some, else the setting counts
                    bron = self._fallback_basis(pricesrc.source_of(self.price_found(), self._price_id))
                if not terugval:  # (1.1.2) what the source in use contains (Tibber through its action: all-in), only to judge whether the price is complete
                    self.engine.raw_bron = bron or pricesrc.BASIS_HINT.get(self.action_key(self._price_id) or "", "")
                if bron is None and not terugval:
                    self.engine.update_raw(attrs, now)
                else:
                    self.engine.update_raw(attrs, now, bron, alleen_leeg=terugval)
            for side, key in (("inkoop", CONF_OWN_BUY), ("teruglever", CONF_OWN_SELL)):  # (1.0.1) the own price sensors
                ent = str(self.settings.get(key) or "").strip()
                ent = "" if ems_koppeling.eigen_waarde(ent, self._attrs(ent) if ent else None) else ent
                self.engine.update_own(side, ent, self._attrs(ent) if ent and self.hass.states.get(ent) is not None else None, now)

    @callback
    def _prices_changed(self, _event: Event) -> None:
        self._record_prices()
        self.request_recalculate()

    @callback
    def request_recalculate(self) -> None:
        """Recalculate soon; many triggers in a row give one run."""
        if self._recalc_pending:
            return
        self._recalc_pending = True

        async def _go(_now: datetime) -> None:
            self._recalc_pending = False
            await self.async_recalculate()

        async_call_later(self.hass, 5, _go)

    async def _tick_plan(self, _now: datetime) -> None:
        await self.async_recalculate()

    async def _tick_spread(self, _now: datetime | None = None) -> None:
        """A few complete days at a time get their record for the price difference advice (in the background thread); more to do: the next pass follows a minute later."""
        eng = self.engine
        if eng is None or self._spr_busy or not SPREAD_LEARNING:  # (29-11-2026) the learned price difference is put aside: nothing is replayed, the stored records stay
            return
        self._spr_busy = True
        try:
            eng.pro = self.settings
            job = eng.spread_job(time.time())
            if job is None:
                return
            eng.set_spread(await self.hass.async_add_executor_job(eng.run_spread, job))
            self._save_now()
            self._push()
            if eng.spread_job(time.time()) is not None:
                async_call_later(self.hass, 60, self._tick_spread)
        except Exception:  # noqa: BLE001 - a failing run must not stop the timers
            _LOGGER.exception("Batterijplan Pro price difference advice failed")
        finally:
            self._spr_busy = False

    async def _tick_capacity(self, _now: datetime | None = None) -> None:
        """A few complete days at a time get their capacity record (in the background thread); more to do: the next pass follows a minute later."""
        eng = self.engine
        if eng is None or self._cap_busy:
            return
        self._cap_busy = True
        try:
            eng.pro = self.settings
            job = eng.capacity_job(time.time())
            if job is None:
                return
            eng.set_capacity(await self.hass.async_add_executor_job(eng.run_capacity, job))
            self._save_now()
            self._push()
            if eng.capacity_job(time.time()) is not None:
                async_call_later(self.hass, 60, self._tick_capacity)
        except Exception:  # noqa: BLE001 - a failing capacity run must not stop the timers
            _LOGGER.exception("Batterijplan Pro capacity advice failed")
        finally:
            self._cap_busy = False

    def _solcast_ids(self) -> list[str]:
        s = self.settings
        if self.engine is not None:
            ems = self.engine.sources.ems_forecast_id()  # the shared solar forecast (the layout of Solcast) as soon as it is usable
            if ems:
                return [ems]
        chosen = [e for e in (s[CONF_SOLAR_TODAY], s[CONF_SOLAR_TOMORROW]) if e]
        if chosen:
            return chosen
        return self._detect_forecast() or SOLCAST_FALLBACK

    def _detect_forecast(self) -> list[str]:
        """Plug and play: the solar forecast sensors found by themselves (the Solcast integration, or any sensor with the layout of a detailed forecast), in every language."""
        reg = er.async_get(self.hass)
        platform = {e.entity_id: e.platform for e in reg.entities.values() if e.domain == "sensor"}
        states = self.hass.states.async_all("sensor")
        if not self.ems_aan:  # not connected to the EMS: a sensor of another app is never found by itself (a sensor you choose in the settings still counts)
            states = [st for st in states if not ems_koppeling.van_andere_app(st.entity_id, st.attributes, platform.get(st.entity_id, ""))]
            platform = {e: p for e, p in platform.items() if not ems_koppeling.van_andere_app(e, None, p)}
        items = [(st.entity_id, str(st.attributes.get("friendly_name") or ""), dict(st.attributes), platform.get(st.entity_id, "")) for st in states]
        seen = {i[0] for i in items}
        items += [(eid, "", None, p) for eid, p in platform.items() if eid not in seen]  # registered but without a state at this moment
        return forecast.detect(items)

    def _solcast(self) -> dict[int, float]:
        """Expected solar power in kW per half hour (Solcast detailed forecast)."""
        pv: dict[int, float] = {}
        ids = self._solcast_ids()
        if self.engine is not None:
            self.engine.sources.forecast_ids = ids  # the Sources card shows what is read now, also when the forecast appears after the start
        for eid in ids:
            st = self.hass.states.get(eid)
            for f in (st.attributes.get("detailedForecast") or []) if st else []:
                try:
                    start = f["period_start"]
                    ts = int((start if isinstance(start, datetime) else dt_util.parse_datetime(str(start))).timestamp())
                    pv[ts] = float(f.get("pv_estimate") or 0)
                except (KeyError, TypeError, ValueError, AttributeError):
                    continue
        return pv

    async def _energy_pv(self) -> dict[int, float]:
        """(1.0.1) The standard solar forecast of Home Assistant (the energy platform: Forecast.Solar and other integrations with ``async_get_solar_forecast``), as kW per half hour. The forecasts chosen in
        the energy dashboard are read; when none is chosen every integration that has the platform counts. Asked at most once per half hour; anything that goes wrong gives nothing."""
        now = time.monotonic()
        if self._epv_at and now - self._epv_at < 1800:
            return self._epv
        self._epv_at = now
        pv: dict[int, float] = {}
        names: list[str] = []
        gebruikt: list[str] = []
        try:
            from homeassistant.components.energy.data import async_get_manager  # noqa: PLC0415
            from homeassistant.components.energy.websocket_api import async_get_energy_platforms  # noqa: PLC0415
            manager = await async_get_manager(self.hass)
            platforms = await async_get_energy_platforms(self.hass)
            entries: list[str] = []
            for src in (getattr(manager, "data", None) or {}).get("energy_sources", []):
                if src.get("type") == "solar":
                    entries += [str(x) for x in (src.get("config_entry_solar_forecast") or [])]
            if not entries:
                entries = [ce.entry_id for ce in self.hass.config_entries.async_entries() if ce.domain in platforms]
            series: list[dict[int, float]] = []
            for entry_id in dict.fromkeys(entries):
                ce = self.hass.config_entries.async_get_entry(entry_id)
                if ce is None or (not self.ems_aan and ce.domain in ems_koppeling.APPS):
                    continue
                plat = platforms.get(ce.domain)
                fn = plat if callable(plat) else getattr(plat, "async_get_solar_forecast", None)
                if fn is None:
                    continue
                data = await fn(self.hass, entry_id)
                kw = forecast.wh_hours_to_kw((data or {}).get("wh_hours"))
                if kw:
                    series.append(kw)
                    names.append(str(ce.domain))
                    gebruikt.append(entry_id)
            pv = forecast.add_kw(*series)
        except Exception:  # noqa: BLE001 - the energy platform is optional: no forecast from it is no reason to stop
            _LOGGER.debug("Batterijplan Pro: no solar forecast from the energy platform", exc_info=True)
            pv, names, gebruikt = {}, [], []
        self._epv, self._epv_entries = pv, gebruikt
        if self.engine is not None:
            self.engine.sources.forecast_energie = sorted(set(names))
        return pv

    async def async_recalculate(self) -> None:
        eng = self.engine
        if eng is None:
            return
        if self._busy:
            self._rerun = True  # the run in progress may have read the old prices: one more run follows at once
            return
        self._busy = True
        t0 = time.monotonic()
        try:
            eng.pro = self.settings
            eng.lab = await self._lab_lezen()  # (1.1.0) the hidden options: a file next to the configuration, nothing else
            now = time.time()
            pv, _bron = forecast.choose(self._solcast(), await self._energy_pv())  # the chosen sensor, then Solcast, then the energy platform of Home Assistant
            job = eng.plan_job(now, pv)
            if job is None:
                eng.result = None
            else:
                eng.set_plan(await self.hass.async_add_executor_job(eng.run_job, job), time.time())
            self._cu_done("plan", time.monotonic() - t0, eng.result is not None, "" if eng.result is not None else str(eng.plan_meta.get("reden") or "geen plan"))
            self._push()
        except Exception as err:  # noqa: BLE001 - a failing run must not stop the timers
            _LOGGER.exception("Batterijplan Pro calculation failed")
            self._cu_done("plan", time.monotonic() - t0, False, f"berekening mislukt: {type(err).__name__}", failed=True)
            self._push()
        finally:
            self._busy = False
            if self._rerun:
                self._rerun = False
                self.request_recalculate()

    # ---- the contract of the three published units (EMS Compute Unit Contract v1.1, see contract.py)
    def _cu_done(self, key: str, seconds: float, ok: bool, fault: str, failed: bool = False) -> None:
        """One cycle of a published unit has run: remember the figures of its health record."""
        now = dt_util.now().isoformat()
        c = self._cu[key]
        c.update({"uitvoering": now, "duur": round(seconds, 3), "status": "gefaald" if failed else "gezond" if ok else "geblokkeerd", "fout": fault or "geen",
                  "aantal": 1 if ok else 0, "gebeurtenis": "regulier"})
        if ok:
            c["succes"] = now

    async def _na_kwartier(self, _now: Any) -> None:
        """One extra fill, without a next try of its own."""
        await self._geschiedenis_vullen(len(GESCHIEDENIS_PAUZES) - 1)

    async def _geschiedenis_vullen(self, poging: int = 0) -> None:
        """After the start: fill what Pro did not see (grid, solar, charge level and power per battery) from the history of Home Assistant, as far as it is there; what can
        be found stays empty. The points and lines are only drawn; the quarters that fell in the restart are also settled (``Engine.vul_gemist``). A fault here never touches the rest. It waits for the recorder, and it tries again (the entities of the
        batteries and the recorder are not always ready at the first moment): at once, after 1, 3, 10 and 25 minutes, and also earlier again when it did not work."""
        eng = self.engine
        if eng is None:
            return
        pauze = GESCHIEDENIS_PAUZES[poging] if poging < len(GESCHIEDENIS_PAUZES) else None
        gelukt = False
        try:
            from homeassistant.components import recorder  # noqa: PLC0415
            from homeassistant.components.recorder import history  # noqa: PLC0415
            inst = recorder.get_instance(self.hass)
            try:
                await asyncio.wait_for(asyncio.shield(inst.async_db_connected), 60)  # the recorder is ready to be read
            except asyncio.TimeoutError:
                raise RuntimeError("the recorder is not ready yet") from None
            self.found_batteries()
            eng.ac_map, eng.sources.pv_map = self._ac, self._pv
            ids = eng.gemist_ids()
            wil = {x for x in (ids["net"], ids.get("net_terug"), ids["zon"], ids["ev"], *(e.get(k) for e in ids["eenheden"] for k in ("soc", "power", "ac", "laad", "ontlaad")), *(x for e in ids["eenheden"] for x in e.get("pv", ()))) if x}
            meter = str(self.settings.get(CONF_SENSOR_NET) or "")
            if not wil:
                raise RuntimeError("the sources are not known yet")
            wil |= {meter} - {""}  # also when another measurement stands in for it now: its own history says whether it goes below 0
            now = time.time()
            van = dt_util.utc_from_timestamp(min(now - 24 * 3600, eng.gemist["van"] if eng.gemist else now) - 1800)
            eind = dt_util.utc_from_timestamp(now)
            raw = await inst.async_add_executor_job(
                lambda: history.get_significant_states(self.hass, van, eind, sorted(wil), include_start_time_state=True, significant_changes_only=False, minimal_response=False, no_attributes=False))
            reeksen = {k: geschiedenis.reeks(v) for k, v in (raw or {}).items()}
            await self._meter_bekijken(inst, meter, reeksen.get(meter, []), now)
            for e in ids["eenheden"]:  # a state of charge is a percentage: never times 1000
                if e["soc"] in raw:
                    reeksen[e["soc"]] = geschiedenis.reeks(raw[e["soc"]], factor_kw=False)
            res = eng.geschiedenis_toepassen(now, reeksen)
            gelukt = True
            if eng.gemist is not None:
                heel = {k: geschiedenis.reeks(v, gaten=True) for k, v in (raw or {}).items()}  # where a value was not known, that stays visible
                for e in ids["eenheden"]:
                    if e["soc"] in heel:
                        heel[e["soc"]] = reeksen.get(e["soc"], [])
                rows = eng.vul_gemist(now, heel)
                if rows:
                    _LOGGER.info("Batterijplan Pro: %s quarters of the gap after the start added from the history", len(rows))
                    self._save_now(urgent=True)
                    self._push()
            _LOGGER.info("Batterijplan Pro: the gap after the start filled from the history (try %s): %s points, %s quarters", poging + 1, res["live"], res["kwartieren"])
        except Exception as err:  # noqa: BLE001 - only a drawing aid
            _LOGGER.warning("Batterijplan Pro: the history could not be read yet (try %s): %s", poging + 1, err)
            _LOGGER.debug("Batterijplan Pro: the history could not be read", exc_info=True)
        if pauze is not None:
            wacht = pauze if gelukt else min(pauze, 30)

            async def _opnieuw(_now: Any) -> None:
                await self._geschiedenis_vullen(poging + 1)

            self._unsub.append(async_call_later(self.hass, wacht, _opnieuw))

    async def _meter_bekijken(self, inst: Any, meter: str, etmaal: list, now: float) -> None:
        """Does the chosen meter sensor go below 0? A day is short in winter: the lowest value per hour of the last 30 days from the long-term statistics, else the day of
        history that was read anyway. Once per start (another meter reloads Pro). A meter without any history stays unjudged."""
        eng = self.engine
        if eng is None or not meter or meter in (eng.sources.net_negatief, eng.sources.net_gekeken) or eng.sources.net_terug_gevonden:
            return
        laagste = []
        try:
            from homeassistant.components.recorder import statistics  # noqa: PLC0415
            van = dt_util.utc_from_timestamp(now - 30 * 86400)
            uren = await inst.async_add_executor_job(lambda: statistics.statistics_during_period(self.hass, van, None, {meter}, "hour", {"power": "W"}, {"min"}))
            laagste = [r["min"] for r in (uren or {}).get(meter, []) if r.get("min") is not None]
        except Exception:  # noqa: BLE001 - without statistics the day of history is what there is
            _LOGGER.debug("the statistics of the meter could not be read", exc_info=True)
        waarden = laagste + [v for _t, v in etmaal if v is not None]  # the day as well: the statistics run up to an hour behind
        if not waarden:
            return
        if min(waarden) <= -shared_source.TERUG_NUL_W:
            eng.sources.net_negatief = meter
        else:
            eng.sources.net_gekeken = meter
        self._push()

    async def _lab_lezen(self) -> dict[str, bool]:
        """The hidden options from the file next to the configuration; no file, or a file that cannot be read, gives none."""
        try:
            return await self.hass.async_add_executor_job(lab.read, self.hass.config.path(lab.LAB_FILE))
        except Exception:  # noqa: BLE001 - never the plan
            return {}

    def _terugprijs_scan(self, now: float) -> None:
        """(1.1.0) Once per five minutes: the feed-in price the supplier shows now, against Pro's own calculation of this quarter. Only compared; nothing changes. Never a fault for the rest."""
        try:
            self._terugprijs_scan_stap(now)
        except Exception:  # noqa: BLE001 - only a check
            _LOGGER.debug("Batterijplan Pro: the check of the feed-in price failed", exc_info=True)

    def _terugprijs_scan_stap(self, now: float) -> None:
        eng = self.engine
        if eng is None or now - getattr(self, "_tp_at", 0.0) < 300:
            return
        self._tp_at = now
        if eng.terugprijs.sensor is None or self.hass.states.get(eng.terugprijs.sensor) is None:
            reg = er.async_get(self.hass)
            eng.terugprijs.sensor = terugprijs.zoek([(e.entity_id, e.unique_id or "", e.translation_key or "") for e in reg.entities.values() if e.domain == "sensor" and not getattr(e, "disabled_by", None)])
        st = self.hass.states.get(eng.terugprijs.sensor) if eng.terugprijs.sensor else None
        if st is None:
            return
        lev = terugprijs.getal(st.state)
        bonus = st.attributes.get("bonus_active")
        eng.terugprijs.add(now, lev, eng.eigen_terugprijs(now, bool(bonus) if bonus is not None else True), eng.saldering_nu(now))
        res = eng.terugprijs.status()
        if res["blijvend"] and getattr(self, "_tp_gemeld", "") != dt_util.now().date().isoformat():
            self._tp_gemeld = dt_util.now().date().isoformat()
            _LOGGER.warning("Batterijplan Pro: the feed-in price of the supplier (%s ct) differs %s ct from Pro's own calculation; check the contract settings", res["leverancier_ct"], res["gem_verschil_ct"])

    def _beginstand_scan(self, now: float) -> None:
        """Once per five minutes, until done: fill "fed in this year before Pro" from the sensor of Zonneplan. Never a fault for the rest."""
        try:
            self._beginstand_scan_stap(now)
        except Exception:  # noqa: BLE001 - only a convenience: the user can always type the number
            _LOGGER.debug("Batterijplan Pro: filling the start value of the feed-in failed", exc_info=True)

    def _beginstand_scan_stap(self, now: float) -> None:
        eng = self.engine
        if eng is None or eng.export.start_done or now - getattr(self, "_beginstand_at", 0.0) < 300:
            return
        self._beginstand_at = now
        pro = self.settings
        today = datetime.fromtimestamp(time.time(), tijd.zone(eng.tz)).date()
        if _f(pro.get(CONF_FEED_START_KWH), 0.0) > 0:
            eng.export.start_done = today.isoformat()  # an own number: Pro never touches the setting again
            return
        # the sensor counts per calendar year: nothing to take over for a limit that runs per contract year
        if str(pro.get(CONF_SUPPLIER) or "").strip().casefold() != "zonneplan" or str(pro.get(CONF_BONUS_YEAR) or "kalender") != "kalender":
            return
        reg = er.async_get(self.hass)
        eid = feedin.jaarsensor([(e.entity_id, e.platform, e.unique_id or "", e.translation_key or "") for e in reg.entities.values() if e.domain == "sensor" and not e.disabled_by])
        st = self.hass.states.get(eid) if eid else None
        if st is None or st.last_updated.astimezone(tijd.zone(eng.tz)).year != today.year:  # a value from the old year is not taken along
            return
        factor = {"wh": 0.001, "kwh": 1.0, "mwh": 1000.0}.get(str(st.attributes.get("unit_of_measurement") or "").lower())
        try:
            kwh = float(st.state) * factor
        except (TypeError, ValueError):  # unknown, unavailable or a unit Pro does not know
            return
        value = feedin.beginstand(eng.export, kwh if math.isfinite(kwh) else None, today, None)
        if value is None:
            return
        eng.export.start_done = today.isoformat()
        _LOGGER.info("Batterijplan Pro: %s kWh fed in this year before Pro, filled in from %s (it counts day and night, so it can be somewhat high)", value, eid)
        self.hass.async_create_task(pro_settings.async_set_settings(self.hass, self.config_entry, {CONF_FEED_START_KWH: value}, "Pro zelf", couple=False))

    def _suite_scan(self, now: float) -> None:
        """Rule 6: is the EMS service there? Seen from the contract attributes of the ``sensor.ems_*`` outputs; looked at once a minute."""
        eng = self.engine
        if eng is None or now - self._suite_at < 60:
            return
        self._suite_at = now
        eng.sources.suite_info = suite.scan((st.entity_id, st.attributes) for st in (self.hass.states.async_all("sensor") if self.ems_aan else ()) if st.entity_id.startswith(suite.EMS_PREFIX))
        self._price_watch()  # the shared price unit takes over by itself when it appears (and hands back when it fails); a source that fails is replaced and tried again
        fc = self._solcast_ids()
        if fc != eng.sources.forecast_ids:
            eng.sources.forecast_ids = fc
            self.request_recalculate()

    # ---- shared data between SatScan apps: publish the shared data, read capacity and cycles of other apps
    @property
    def ems_aan(self) -> bool:
        return bool(self.settings.get(CONF_EMS_AANSLUITEN))

    def _get_state_attrs(self, eid: str) -> tuple[str | None, dict[str, Any]]:
        st = self.hass.states.get(eid)
        return (None, {}) if st is None else (str(st.state), dict(st.attributes))

    def _ems_lees(self, naam: str) -> tuple[float | None, str]:
        return ems_koppeling.read_shared(naam, self._ems_map, self._get_state_attrs)

    def _ems_tekst(self, naam: str) -> tuple[str | None, str, dict[str, Any]]:
        return ems_koppeling.read_text(naam, self._ems_map, self._get_state_attrs)

    def _ems_laadplan(self, nu: float) -> dict[str, Any]:
        """(1.1.0) The charge plan of EV-Control Pro, with whether it may be used (``ems_koppeling.lees_laadplan``)."""
        def bij(eid: str) -> float | None:
            st = self.hass.states.get(eid)
            return None if st is None else st.last_updated.timestamp()
        return ems_koppeling.lees_laadplan(self._ems_map, self._get_state_attrs, nu, bij)

    def _ems_zonder_auto(self, k: str) -> bool:
        """(1.1.2) The shared value free-for-the-car is not shared while it is sure that there is no car (no charger, no EV-Control Pro)."""
        return k == "vrij_voor_auto" and self.engine is not None and self.engine.zonder_auto()

    def _ems_eigen_gezond(self) -> bool:
        """(1.1.0) Pro's own shared value car-from-home-battery says \"gezond\" (it is calculated and published without a fault)."""
        e = self._ems.get("vrij_voor_auto")
        return e is not None and e.status == "gezond"

    def _ems_voorrang(self) -> dict[str, Any]:
        return ems_koppeling.lees_voorrang(self._ems_map, self._get_state_attrs, dt_util.now().isoformat())

    def _ems_scan(self, now: float) -> None:
        """Once a minute: is there something to connect to (another SatScan app or a sensor with ``ems_naam``), and, while connected, which units carry which ``ems_naam``."""
        if now - self._ems_scan_at < 60:
            return
        self._ems_scan_at = now
        sensors = [(st.entity_id, st.state if self.ems_aan else None, dict(st.attributes)) for st in self.hass.states.async_all("sensor") if "ems_naam" in st.attributes]  # not connected: no value is taken, only that it exists
        domains = [d for d in ems_koppeling.APPS if self.hass.config_entries.async_entries(d)]
        self._ems_info = ems_koppeling.scan(domains, [(eid, a) for eid, _s, a in sensors])
        eng = self.engine
        if eng is not None:
            eng.sources.eigen = frozenset(eid for eid, _s, a in sensors if ems_koppeling.eigen_waarde(eid, a))  # never read back as a source
        if self.ems_aan:
            self._ems_map = ems_koppeling.build_map(sensors)
            if eng is not None:
                eng.sources.ems_lees = self._ems_lees
                eng.sources.ems_tekst = self._ems_tekst
                eng.sources.ems_voorrang = self._ems_voorrang
                eng.sources.ems_laadplan, eng.sources.ems_eigen_gezond = self._ems_laadplan, self._ems_eigen_gezond
                eng.sources.refresh_names(self._ems_map)  # a unit with the ems_naam of a stream is that stream's shared source
                eng.sources.ems_batterij = self._monitor_ids(eng, [(eid, a) for eid, _s, a in sensors])
        else:
            self._ems_map = {}
            if eng is not None:
                eng.sources.ems_lees = eng.sources.ems_tekst = eng.sources.ems_voorrang = eng.sources.ems_laadplan = eng.sources.ems_eigen_gezond = None  # not connected: Pro reads nothing from other apps
                eng.sources.ems_batterij = {}
                eng.sources.refresh_names({})

    def _monitor_ids(self, eng: Engine, items: list[tuple[str, dict[str, Any]]]) -> dict[str, str]:
        """Which battery of Battery Capacity Pro belongs to which unit of Pro (``ems_koppeling.battery_ids``)."""
        reg = er.async_get(self.hass)
        device_of = lambda eid: getattr(reg.async_get(eid), "device_id", None) or ""  # noqa: E731
        units = [(u.key, {e for e in (u.soc, u.power, u.energy_in, u.energy_out, u.nominal) if e}, u.device_id or device_of(u.soc)) for u in getattr(eng.adapter, "units", ())]  # (v1.2) the device of the battery
        return ems_koppeling.battery_ids(units, ems_koppeling.monitor_batteries(items), device_of, ems_koppeling.monitor_apparaten(items))

    def ems_view(self) -> dict[str, Any]:
        """For the screen: is there something to connect to, is Pro connected, was the question answered. ``vraag`` = ask now (found, not connected, not answered yet)."""
        aan, gevraagd = self.ems_aan, bool(self.settings.get(CONF_EMS_GEVRAAGD))
        apps = list(self._ems_info.get("apps") or [])
        eenheden = [{"key": k, "status": e.status, "fout": e.fout, "experiment": ems_koppeling.kijkstand(k, e.extra), "laatste_fout": e.laatste_fout} for k, e in self._ems.items() if not self._ems_zonder_auto(k)] + self.delen.view() if aan else []
        eng = self.engine
        lez = ems_koppeling.gelezen(self._ems_map, self._get_state_attrs, [eng.sources.monitor_battery(u.key) for u in eng.adapter.units] if eng is not None else [], apps) if aan else []
        st = ems_status.ems_status(aan=aan, eenheden=eenheden, apps=apps, gelezen=lez)
        return {"aan": aan, "gevonden": bool(self._ems_info.get("gevonden")), "apps": apps, "ems_namen": int(self._ems_info.get("ems_namen") or 0),
                "gevraagd": gevraagd, "vraag": bool(self._ems_info.get("gevonden")) and not aan and not gevraagd, "ems_status": st, "eenheden": eenheden}

    def _ems_sources(self) -> list[dict[str, Any]]:
        """What the shared data reads: own measurements (hardware) and the shared data of other apps that are in use (canonical, not required); only entities that exist."""
        items = [(b["id"], b["soort"], b["verplicht"]) for b in self._cu_sources("plan")]
        items += [(eid, "canoniek", False) for eid in self._ems_sources_read() if self.hass.states.get(eid) is not None]
        return contract.bronnen(items)

    def _ems_sources_read(self) -> list[str]:
        eng = self.engine
        return sorted(set(eng.sources.ems_gebruikt.values())) if eng is not None else []

    def _ems_compute(self, k: str, eng: Any, today: str) -> tuple[Any, dict[str, Any]] | str:
        """(value, own extensions) of one shared datum, or the reason (text) why no valid value can be made now."""
        if k == "vrij_voor_auto":  # (1.1.0, experiment) the release for the car tonight (vrijgave.py): worked out at every plan; 0 with a reason is an answer, not a fault
            v = eng.vrijgave_view()
            if not v:
                return "nog niet berekend"
            if v.get("geblokkeerd") and "waarde" not in v:
                return str(v["geblokkeerd"])
            if v.get("geblokkeerd"):
                return str(v["geblokkeerd"])
            return float(v["waarde"]), {x: v.get(x) for x in ("stand", "stand_reden", "vermogen_w", "van", "tot", "per_kwartier", "reden", "bijgewerkt")} | {"prijs_grens": v.get("prijs_grens"), "prijsbasis": ems_koppeling.PRIJSBASIS}
        if k == "prijs_contract":  # (1.1.2) the energy contract, only shared: it needs no plan and no measurement; incomplete = blocked, the last complete contract stays
            m = eng.price_model()
            weg = ems_koppeling.prijs_ontbreekt(m.contract, eng.basis_van_bron(m), m.storage_fee, m.energy_tax, m.vat, m.price_fixed, m.price_day, m.price_night)
            if weg:
                return "contract onvolledig: " + weg
            gekozen = tuple(bool(str(self.settings.get(x) or "").strip()) for x in (CONF_OWN_BUY, CONF_OWN_SELL))  # only whether a sensor is chosen, never which one; from the setting: the state in the engine is still empty just after a start
            soort, velden = ems_koppeling.energiecontract(m, eng.pro.get(CONF_SUPPLIER), eng.night_hours(), eng.weekend_dal(), gekozen)
            e = self._ems[k]
            return soort, {**velden, "energiecontract_versie": ems_koppeling.energiecontract_versie(e.waarde, e.extra, soort, velden)}
        if k in ems_koppeling.PRIJS_KEYS:  # a shared price or amount is the all-in price; when Pro cannot know it, nothing is shared (never silently a bare price)
            m = eng.price_model()
            weg = ems_koppeling.prijs_ontbreekt(m.contract, eng.basis_van_bron(m) if k == "prijs_nu" else m.basis,  # (1.1.2) the amounts with a feed-in side keep the strict check
                                                m.storage_fee, m.energy_tax, m.vat, m.price_fixed, m.price_day, m.price_night)
            if weg:
                return "all-in prijs niet te bepalen: " + weg
        if k == "plan":
            r = eng.result
            if r is None or not r.ok or not r.points:
                return "geen plan: " + str(eng.plan_meta.get("reden") or "nog niet berekend")
            tz = dt_util.now().tzinfo
            kw = ems_koppeling.plan_kwartieren(r.points, dt_util.now().timestamp(), lambda t: datetime.fromtimestamp(t, tz).isoformat())  # the plan per quarter, to the end of the known prices
            return str(r.points[0]["action"]), ems_delen.plan_erbij(kw, r.points, eng.floor_kwh(), lambda t: datetime.fromtimestamp(t, tz).isoformat(), eng.afwijkend_t())  # with the charge and the reason per quarter, and whether Pro steers differently
        if k == "voordeel_vandaag":
            v = eng.shadow_view(today)["state"]
            dagen = ems_koppeling.voordeel_dagen(eng.shadow.ledger, eng.shadow.stock, today, v)  # the last 30 days from Pro's own ledger (own storage, not the recorder)
            if v is None:  # a new day without a figure is not a fault; later it is
                nu, zone = dt_util.now().timestamp(), tijd.zone(eng.tz)
                if not ems_koppeling.nieuwe_dag(nu, datetime.combine(datetime.fromtimestamp(nu, zone).date(), datetime.min.time(), zone).timestamp(), self._start_ts):
                    return "nog niets vergeleken vandaag"
                return ems_koppeling.NOG_GEEN, {"prijsbasis": ems_koppeling.PRIJSBASIS, "dagen": dagen, "reden": ems_koppeling.REDEN_NIEUWE_DAG, "redenen": ems_koppeling.REDENEN_VOORDEEL}
            return (ems_koppeling.voordeel(v, (eng.shadow.stock.get(today) or [0.0])[0]), {"prijsbasis": ems_koppeling.PRIJSBASIS, "dagen": dagen})  # the amount of the window Opbrengst
        if k == "voordeel_totaal":  # the one shared total: the sum of ``dagen``, all compared days of the own ledger, from ``vanaf``
            tot = ems_koppeling.voordeel_totaal(eng.shadow.ledger, eng.shadow.stock, today, eng.shadow_view(today)["state"])
            return "nog niets vergeleken" if tot is None else (tot["state"], {"prijsbasis": ems_koppeling.PRIJSBASIS, "vanaf": tot["vanaf"], "dagen_geteld": tot["dagen_geteld"]})
        r, rd = eng.result, eng.reading
        now_ts = dt_util.now().timestamp()
        series = prices.series_from_now(eng.price_model(), now_ts, eng.raw)  # the price function itself (the same one that prices the plan and the real quarters), from the quarter that runs now
        if k == "prijs_nu":  # the price of the quarter now does not depend on the plan, and never comes from a plan point (it may be stale, and a fixed contract is flattened in the plan)
            pn = ems_koppeling.prijs_nu([{"t": t, "buy": b} for t, b, _s in series], now_ts, lambda t: datetime.fromtimestamp(t, dt_util.now().tzinfo).isoformat())
            return "geen prijs voor dit kwartier" if pn is None else (pn["state"], {"prijsbasis": ems_koppeling.PRIJSBASIS, "prijs_per": {900: "kwartier", 3600: "uur"}.get((getattr(eng, "price_info", None) or {}).get("stap_s")), "prijs_volgende_kwartieren": pn["prijs_volgende_kwartieren"]})
        if r is None or not r.ok or not r.points:
            return "geen plan: " + str(eng.plan_meta.get("reden") or "nog niet berekend")
        if rd is None or not rd.ok:
            return "batterij onbekend"
        units = [{"key": u.key, "soc": u.soc, "capacity_kwh": u.capacity_kwh, "cutoff": u.cutoff, "soc_max": u.soc_max} for u in rd.units]
        ru = ems_koppeling.ruimte(units, r.points)
        if ru is None:
            return "batterij onbekend of geen plan"
        if k == "ruimte":
            return ru["state"], {"per_batterij": ru["per_batterij"], "doel_soc": ru["doel_soc"]}
        tz = dt_util.now().tzinfo
        by_t = {t: b for t, b, _s in series}
        pts = [{**p, "buy": by_t.get(p["t"], p["buy"])} for p in r.points]  # a fixed contract is flattened in the plan (a hair lower every quarter): the shared prices are the real all-in prices
        w = ems_koppeling.waarde_opslaan_nu(pts, ru["state"], eng.round_trip(now_ts) * 100, lambda t: datetime.fromtimestamp(t, tz).hour)
        pn = ems_koppeling.prijs_nu([{"t": t, "buy": b} for t, b, _s in series], now_ts, lambda t: "")  # the price now, the same figure as the shared datum prijs_nu
        return w["state"], {"prijsbasis": ems_koppeling.PRIJSBASIS, "dure_uren": w["dure_uren"], "dure_prijs": w["dure_prijs"], "rendement": w["rendement"], "prijs_nu": pn["state"] if pn else w["prijs_nu"]}

    def _ems_cycle(self, now: float) -> None:
        """Calculate the shared data: every five minutes, at a new plan, and every minute while one has no valid value yet. A missing source keeps the last value (niet-actueel, geblokkeerd);
        a fault in Pro keeps it too (bron_tot onbekend, gefaald)."""
        eng = self.engine
        if eng is None or not self.ems_aan:
            return
        berekend = eng.plan_meta.get("berekend")
        onder = eng.floor_kwh()
        self._ems_onder = getattr(self, "_ems_onder", None) if onder is None else onder  # a battery that is silent for a moment did not get another lowest charge
        seen = None if berekend is None else (berekend, tuple(eng.afwijkend_t()), self._ems_onder)  # the marked quarters and the reasons follow the chart at once
        units = [e for k, e in self._ems.items() if not self._ems_zonder_auto(k)]
        wacht = 0 <= now - self._ems_at < 60.0 if any(e.status != "gezond" or e.waarde == ems_koppeling.NOG_GEEN for e in units) else ems_poort.vak(now) == ems_poort.vak(self._ems_at)
        stand = eng.auto_stand()[0]  # (1.1.0) a change of kijken/sturen is shared at once
        if self._ems_at and wacht and seen == self._ems_plan_seen and stand == getattr(self, "_ems_stand_seen", stand):
            return
        bewaar = seen != self._ems_plan_seen or stand != getattr(self, "_ems_stand_seen", stand) or not 0 <= now - self._ems_bewaard < 900.0
        standen = [(e.status, e.fout) for e in units]
        self._ems_at, self._ems_plan_seen, self._ems_stand_seen = now, seen, stand
        today = dt_util.now().date().isoformat()
        stamp = dt_util.now().isoformat()
        bs = self._ems_sources()
        bron_tot = self._cu_bron_tot([b["id"] for b in bs])
        for k, e in self._ems.items():
            if self._ems_zonder_auto(k):
                continue  # (1.1.2) no car: this datum is not calculated
            t0 = time.monotonic()
            try:
                res = self._ems_compute(k, eng, today)
            except Exception as err:  # noqa: BLE001 - a fault in Pro keeps the last value
                _LOGGER.exception("Batterijplan Pro: shared datum %s failed", k)
                e.faal(f"berekening mislukt: {type(err).__name__}", stamp)
                continue
            if isinstance(res, str):
                e.oude_dag(today)
                e.blokkeer(res, stamp)
                continue
            if k == "voordeel_vandaag" and res[0] == ems_koppeling.NOG_GEEN:
                e.leeg(res[1], bron_tot, stamp, time.monotonic() - t0)
                self._ems_ok_ts[k] = now
                continue
            e.update(res[0], res[1], stamp if k == "prijs_contract" else bron_tot, stamp, time.monotonic() - t0)  # the contract comes from Pro's own settings: always as new as the calculation
            self._ems_ok_ts[k] = now
        if bewaar or standen != [(e.status, e.fout) for e in units]:  # only other times: kept once a quarter, as before, not every five minutes
            self._ems_bewaard = now
            self._ems_save()

    def _ems_save(self) -> None:
        self._saver.submit(self._estore.key, self._estore, {"gegevens": {**{k: e.to_dict() for k, e in self._ems.items()}, **{f"profiel_{b}": e.to_dict() for b, e in self._ems_prof.items()}, **{f"celtemperatuur_{b}": e.to_dict() for b, e in self._ems_temp.items()}}, "delen": self.delen.bewaar()}, 5)

    def _ems_sections(self, now: float) -> dict[str, Any]:
        """The sections of the ten new sensors (empty while not connected: then those sensors do not exist)."""
        if not self.ems_aan or self.engine is None:
            return {}
        self._ems_cycle(now)
        stamp = dt_util.now().isoformat()
        bs = self._ems_sources()
        out: dict[str, Any] = {}
        for k, e in self._ems.items():
            if self._ems_zonder_auto(k):
                continue  # (1.1.2) no car: this datum is not shared (its two sensors stay without value and without ems_naam)
            ts = self._ems_ok_ts.get(k)
            if e.kwaliteit == "actueel" and (ts is None or now - ts > ems_koppeling.LEEFTIJD_MAX_CADANS * ems_koppeling.CADANS[0]):
                e.blokkeer("niet vernieuwd", stamp)  # the cycle stopped: the value stays, but it is no longer current
            out[ems_koppeling.sensor_key(k)] = e.uitkomst(f"{self.config_entry.entry_id}_{ems_koppeling.sensor_key(k)}", VERSION, [] if k == "prijs_contract" else bs, stamp)  # the contract reads no sensor
            out[ems_koppeling.health_key(k)] = e.gezondheid(stamp)
        self._ems_profiel_cycle(now)
        for b, e in self._ems_prof.items():  # (v1.2) per battery the profile datum and its health
            k = f"profiel_{b}"
            ts = self._ems_ok_ts.get(k)
            if e.kwaliteit == "actueel" and (ts is None or now - ts > ems_koppeling.LEEFTIJD_MAX_CADANS * e.reken_s):
                e.blokkeer("niet vernieuwd", stamp)
            out[ems_koppeling.sensor_key(k)] = e.uitkomst(f"{self.config_entry.entry_id}_{ems_koppeling.sensor_key(k)}", VERSION, self._ems_prof_bron.get(b, []), stamp)
            out[ems_koppeling.health_key(k)] = e.gezondheid(stamp)
        self._ems_temp_cycle(now)
        for b, e in self._ems_temp.items():  # (v1.2 section 2) per battery the temperature datum and its health
            k = f"celtemperatuur_{b}"
            ts = self._ems_temp_ts.get(k)
            if e.kwaliteit == "actueel" and (ts is None or now - ts > ems_koppeling.LEEFTIJD_MAX_CADANS * e.reken_s):
                e.blokkeer("niet vernieuwd", stamp)
            out[ems_koppeling.sensor_key(k)] = e.uitkomst(f"{self.config_entry.entry_id}_{ems_koppeling.sensor_key(k)}", VERSION, self._ems_temp_bron.get(b, []), stamp)
            out[ems_koppeling.health_key(k)] = e.gezondheid(stamp)
        out.update(self.delen.secties(now))
        return self._ems_poort.door(out)

    def profiel_batterijen(self) -> tuple[str, ...]:
        """(v1.2) The short names (``mt1``) of the batteries that get a profile datum: the batteries that are there and have sensors (``unit_keys``)."""
        units = {u.key for u in getattr(getattr(self.engine, "adapter", None), "units", ())}
        return tuple(k.lower() for k in self.unit_keys() if k in units)

    def _profiel_eenheid(self, b: str) -> ems_koppeling.Eenheid:
        if b not in self._ems_prof:
            self._ems_prof[b] = ems_koppeling.Eenheid(f"profiel_{b}", profiel_delen.def_van(b))
        return self._ems_prof[b]

    def _profiel_van(self, eng: Any, u: Any) -> tuple[Any, Any]:
        """(profile of Pro, the battery that was found) of one unit: the profile that is shown for it on the screens, else the profile its way of control names; (None, None) = unknown."""
        all_units = list(getattr(eng.adapter, "units", ()))
        by_dev = {x.device_id: x for x in all_units if x.device_id}
        for f in self.found_batteries():
            if f.device_id in self.book.weg or batteries.unit_for(f, all_units, by_dev) is not u:
                continue
            prof, _herkend = batteries.display_profile(f, self.book.versie.get(f.device_id, ""))
            return prof, f
        return (profielen.by_key(u.ext.profiel) if u.ext is not None else None), None

    def _venus_e_zetten(self) -> None:
        """Tell the reading which units are a Marstek Venus E (11 % as their lowest level when they report 12 % or nothing) and which are a Marstek of an unknown model (11 % when
        they report nothing). A battery that is not there yet (right after a restart of Home Assistant its entities are unavailable for a moment) is looked at again every tick. What was recognised once stays (a registry that cannot be read for a moment changes nothing); a fault here leaves the lowest level as the battery reports it."""
        eng = self.engine
        adapter = getattr(eng, "adapter", None)
        if adapter is None or not hasattr(adapter, "venus_e"):
            return
        try:
            venus, onbekend, wacht = set(adapter.venus_e), set(adapter.marstek_onbekend), False
            for u in adapter.units:
                prof = self._profiel_van(eng, u)[0]
                if prof is None:
                    wacht = True
                    continue
                if batteries.is_marstek_onbekend(prof):
                    if u.key not in venus:  # a model that was known before stays
                        onbekend.add(u.key)
                    continue
                onbekend.discard(u.key)
                (venus.add if batteries.is_venus_e(prof) else venus.discard)(u.key)  # another model chosen later: the 11 % goes with it
            adapter.venus_e, adapter.marstek_onbekend, self._model_wacht = frozenset(venus), frozenset(onbekend), wacht
        except Exception:  # noqa: BLE001 - only read
            _LOGGER.debug("venus e failed", exc_info=True)

    def _profiel_compute(self, eng: Any, u: Any) -> tuple[str, dict[str, Any], list[dict[str, Any]]] | str:
        """(state, own extensions, bronnen) of the profile datum of one unit, or the reason (text) why it cannot be made now."""
        rd = eng.reading_alle
        ru = next((x for x in (rd.units if rd is not None and rd.ok else []) if x.key == u.key), None)
        if ru is None:
            return "batterij onbekend"
        prof, f = self._profiel_van(eng, u)
        reg = er.async_get(self.hass)
        device = u.device_id or (f.device_id if f is not None else "") or getattr(reg.async_get(u.soc), "device_id", None) or ""
        if u.ext is not None:
            kan = aansturing.can_steer(u.ext)
        else:
            kan = bool(u.ctl_mode and u.ctl_action and u.ctl_charge_w and u.ctl_discharge_w)
        ents = {"soc": u.soc, "power": u.power, "energy_in": u.energy_in, "energy_out": u.energy_out,
                "power_charge": u.ext.power_charge if u.ext is not None else None, "power_discharge": u.ext.power_discharge if u.ext is not None else None}
        tz = self.temp_sensoren(eng, u)  # (v1.2 section 2) the roles of the cell temperature, when the battery has the sensors
        if tz is not None:
            ents["cell_temperature_max"], ents["cell_temperature_min"] = tz[1], tz[2]
        ents = {r: e for r, e in ents.items() if e and self.hass.states.get(e) is not None}  # only what exists in this Home Assistant
        extra_model = " ".join(x for x in (getattr(prof, "model", ""), getattr(prof, "variant", "")) if x)
        state, extra = profiel_delen.bouw(profiel_key=prof.key if prof is not None else None, apparaat_id=device, merk=getattr(prof, "merk_label", "") or "", model=extra_model,
                                          nominaal_kwh=ru.nominal, bruikbaar_kwh=ru.usable_kwh, gestuurd=self._steered_unit(u.key), kan_sturen=kan,
                                          leverancier=bool(u.ext is not None and u.ext.leverancier), profiel_schrijfwijze=(u.ext.schrijfwijze if u.ext is not None else getattr(prof, "schrijfwijze", None)),
                                          entiteiten=ents, sturing=str(getattr(f, "sturing", "") or ""))
        extra = {**extra, "op_pauze": u.key in eng.pauze}
        bron = contract.bronnen([(x, "hardware", True) for x in (u.soc, u.power) if x and self.hass.states.get(x) is not None])
        return state, extra, bron

    def _ems_profiel_cycle(self, now: float) -> None:
        """(v1.2) Work out the profile datum of every battery: at most once a minute, written when it changed, and every five minutes. A fault in Pro keeps the last value (gefaald)."""
        eng = self.engine
        if eng is None or not self.ems_aan or (self._ems_prof_at and now - self._ems_prof_at < 60.0 and ems_poort.vak(now) == ems_poort.vak(self._ems_prof_at)):
            return
        self._ems_prof_at = now
        stamp = dt_util.now().isoformat()
        changed = False
        for u in getattr(eng.adapter, "units", ()):
            b = u.key.lower()
            if b not in self.profiel_batterijen():
                continue
            e, k = self._profiel_eenheid(b), f"profiel_{b}"
            t0 = time.monotonic()
            try:
                res = self._profiel_compute(eng, u)
            except Exception as err:  # noqa: BLE001 - a fault in Pro keeps the last value
                _LOGGER.exception("Batterijplan Pro: profile datum %s failed", k)
                e.faal(f"berekening mislukt: {type(err).__name__}", stamp)
                continue
            if isinstance(res, str):
                e.blokkeer(res, stamp)
                continue
            state, extra, bron = res
            ts = self._ems_ok_ts.get(k)
            if e.status == "gezond" and e.kwaliteit == "actueel" and e.waarde == state and e.extra == extra and ts is not None and ems_poort.vak(ts) == ems_poort.vak(now):
                continue
            changed = changed or not (e.status == "gezond" and e.waarde == state and e.extra == extra)  # only other times are kept with the rest, once a quarter
            self._ems_prof_bron[b] = bron
            e.update(state, extra, self._cu_bron_tot([x["id"] for x in bron]), stamp, time.monotonic() - t0)
            self._ems_ok_ts[k] = now
        if changed:
            self._ems_save()

    # ---- the cell temperature of each battery that has a sensor: ``ems.batterij.celtemperatuur_<b>``
    def _unit_device(self, u: Any, f: Any) -> str:
        reg = er.async_get(self.hass)
        return u.device_id or (f.device_id if f is not None else "") or getattr(reg.async_get(u.soc), "device_id", None) or ""

    def temp_sensoren(self, eng: Any, u: Any) -> tuple[str, str | None, str | None] | None:
        """(profile key, entity id of the highest, entity id of the lowest cell temperature) of one unit, or None when its profile has no temperature sensor or the battery has none. Only the sensors
        the shared database names (``profiel_tabel.TEMP``), looked for among the entities of the device of the battery; without a device the sensor of the coldest cell (what Pro reads for learning) shows the way."""
        nu = time.monotonic()
        memo = self._temp_zoek.get(u.key)
        wacht = 30.0 if memo is not None and memo[1] is None and nu - self._started_mono < 900.0 else 300.0  # shortly after a start "no sensor" may only mean: not there yet
        if memo is not None and nu - memo[0] < wacht:  # the registry is not searched at every tick
            return memo[1]
        res = self._temp_zoek_nu(eng, u)
        self._temp_zoek[u.key] = (nu, res)
        return res

    def _temp_zoek_nu(self, eng: Any, u: Any) -> tuple[str, str | None, str | None] | None:
        prof, f = self._profiel_van(eng, u)
        t = profiel_tabel.temp(getattr(prof, "key", None))
        if t is None:
            return None
        reg = er.async_get(self.hass)
        device = self._unit_device(u, f)
        hoog = laag = None
        if device:
            ents = [(e.entity_id, e.unique_id) for e in er.async_entries_for_device(reg, device)]
            hoog, laag = celtemp.zoek(ents, t.max_keys), (celtemp.zoek(ents, t.min_keys) if t.min_keys else None)
        if hoog is None and u.temp and "min_cell_temperature" in u.temp:  # no device: the same name with max instead of min, when that sensor exists
            kand = u.temp.replace("min_cell_temperature", "max_cell_temperature")
            if self.hass.states.get(kand) is not None or reg.async_get(kand) is not None:
                hoog, laag = kand, u.temp
        return (prof.key, hoog, laag) if hoog else None

    def temp_batterijen(self) -> tuple[str, ...]:
        """The short names (``mt1``) of the batteries that get a temperature datum: those with a profile that names a temperature sensor that is there (found when Pro starts, as the other sensors per battery)."""
        eng = self.engine
        if eng is None:
            return ()
        units = {u.key: u for u in getattr(getattr(eng, "adapter", None), "units", ())}
        out = []
        for k in self.unit_keys():
            u = units.get(k)
            try:
                if u is not None and self.temp_sensoren(eng, u) is not None:
                    out.append(k.lower())
            except Exception:  # noqa: BLE001 - a fault in the search is "no sensor"
                _LOGGER.debug("Batterijplan Pro: temperature sensor search for %s failed", k, exc_info=True)
        return tuple(out)

    def _temp_eenheid(self, b: str, profiel_key: str | None = None) -> ems_koppeling.Eenheid:
        if b not in self._ems_temp:
            self._ems_temp[b] = ems_koppeling.Eenheid(f"celtemperatuur_{b}", celtemp.def_van(b), celtemp.reken_s(profiel_key))
        return self._ems_temp[b]

    def temp_nu(self, key: str) -> tuple[bool, float | None]:
        """(has a temperature sensor, its highest cell temperature in degrees C now or None) of one unit: for switching on temperature (engine) and not tied to the EMS."""
        eng = self.engine
        u = next((x for x in getattr(getattr(eng, "adapter", None), "units", ()) if x.key == key), None)
        if u is None:
            return False, None
        gevonden = self.temp_sensoren(eng, u)
        if gevonden is None:
            return False, None
        st = self.hass.states.get(gevonden[1])
        return True, celtemp.waarde(gevonden[0], st.state if st is not None else None)

    def batterij_temperatuur(self, b: str) -> float | None:
        """The highest cell temperature (degrees C) of battery ``b`` as shared now, None without a current value (the rule that relieves a warm battery reads it)."""
        e = self._ems_temp.get(b.lower())
        return float(e.waarde) if e is not None and e.beschikbaar and e.kwaliteit == "actueel" and isinstance(e.waarde, (int, float)) else None

    def _ems_temp_cycle(self, now: float) -> None:
        """Work out the temperature datum of every battery that has a sensor, each at its own cadence (60 s, Hoymiles 300 s). A fault in Pro keeps the last value (gefaald)."""
        eng = self.engine
        if eng is None or not self.ems_aan:
            return
        stamp = dt_util.now().isoformat()
        for u in getattr(eng.adapter, "units", ()):
            b = u.key.lower()
            k = f"celtemperatuur_{b}"
            try:
                gevonden = self.temp_sensoren(eng, u)
            except Exception:  # noqa: BLE001
                _LOGGER.exception("Batterijplan Pro: temperature datum %s failed", k)
                self._temp_eenheid(b).faal("zoeken mislukt", stamp)
                continue
            if gevonden is None:
                continue
            pk, hoog, laag = gevonden
            e = self._temp_eenheid(b, pk)
            ts = self._ems_temp_ts.get(k)
            if ts is not None and now - ts < e.reken_s and ems_poort.vak(ts) == ems_poort.vak(now) and e.kwaliteit == "actueel":
                continue
            t0 = time.monotonic()
            sh, sl = self.hass.states.get(hoog), (self.hass.states.get(laag) if laag else None)
            res = celtemp.bouw(pk, self._unit_device(u, self._profiel_van(eng, u)[1]), sh.state if sh is not None else None, sl.state if sl is not None else None)
            if isinstance(res, str):
                e.blokkeer(res, stamp)
                continue
            bron = contract.bronnen([(hoog, "hardware", True), *([(laag, "hardware", False)] if laag and sl is not None else [])])
            self._ems_temp_bron[b] = bron
            e.update(res[0], res[1], self._cu_bron_tot([x["id"] for x in bron]), stamp, time.monotonic() - t0)
            self._ems_temp_ts[k] = now
        if now - self._ems_temp_saved >= 900.0 and any(e.ooit for e in self._ems_temp.values()):
            self._ems_temp_saved = now
            self._ems_save()

    def _cu_sources(self, key: str) -> list[dict[str, Any]]:
        """Section 6: what the unit reads. Own measurements are hardware, a shared EMS unit is canonical; the plan of 2.x is read as a derived reference."""
        eng = self.engine
        if eng is None:
            return []
        items: list[tuple[str, str, bool]] = []
        for e in [x for x in eng.sources.read_ids() if self.hass.states.get(x) is not None]:  # only what exists: every declared source has to exist (contract section 15.2)
            items.append((e, "canoniek" if shared_source.is_ems(e) else "hardware", e == str(self.settings.get(CONF_SENSOR_NET) or "")))
        for u in getattr(eng.adapter, "units", ()):
            items += [(x, "hardware", True) for x in (u.soc, u.power) if self.hass.states.get(x) is not None]
        items += [(x, "hardware", False) for x in eng.adapter.entity_ids() if self.hass.states.get(x) is not None]
        if self._price_id and self.hass.states.get(self._price_id) is not None:
            items.append((self._price_id, "canoniek" if shared_source.is_ems(self._price_id) else "hardware", key == "plan"))
        if key == "plan":
            items += [(x, "canoniek" if shared_source.is_ems(x) else "hardware", False) for x in eng.sources.forecast_ids if self.hass.states.get(x) is not None]
        return contract.bronnen(items)

    def _cu_bron_tot(self, ids: list[str]) -> str:
        """Newest ``last_changed`` of the sources that give a usable value; "onbekend" only when no source is usable (section 20.2)."""
        bad = ("unknown", "unavailable", "none", "None", "", "nan")
        best = None
        for e in ids:
            st = self.hass.states.get(e)
            if st is None or str(st.state) in bad:
                continue
            lc = getattr(st, "last_changed", None)
            if lc is not None and (best is None or lc > best):
                best = lc
        return best.isoformat() if best is not None else "onbekend"

    def _cu_quality(self, key: str, now: float) -> tuple[str, str]:
        """(kwaliteit, reason when blocked): "actueel" when the unit was recalculated from usable sources lately, else "niet-actueel"."""
        eng = self.engine
        if eng is None:
            return "niet-actueel", "start"
        if key == "plan":
            if eng.result is None:
                return "niet-actueel", str(eng.plan_meta.get("reden") or "geen plan")
            return ("actueel", "") if now - float(eng.plan_meta.get("berekend") or 0) <= 2 * CU_CADANS[0] else ("niet-actueel", "plan is niet vernieuwd")
        r, li = eng.reading, eng.last_in
        if r is None or not r.ok:
            return "niet-actueel", "batterij onbekend"
        if not li or li.get("net") is None:
            return "niet-actueel", "netsensor geeft geen waarde"
        end = eng.last_settled_end()
        if end is None or now - end > 2 * CU_CADANS[0]:
            return "niet-actueel", ""
        return "actueel", ""

    def _cu_attrs(self, key: str, section: dict[str, Any], now: float) -> tuple[dict[str, Any], dict[str, Any]]:
        """(the canonical output with the contract attributes added, the health record) of one published unit."""
        c = self._cu[key]
        kw, why = self._cu_quality(key, now)
        bs = self._cu_sources(key)
        extra = {k: v for k, v in section.items() if k != "state"}
        canon = contract.canon(berekening_id=f"{self.config_entry.entry_id}_{key}", versie=VERSION, eigenaar=CU_OWNER, cadans_s=CU_CADANS[0], cadans_tekst=CU_CADANS[1], bronnen=bs,
                               bron_tot=self._cu_bron_tot([b["id"] for b in bs]), kwaliteit=kw, gebeurtenis=c["gebeurtenis"],
                               laatst_berekend=c["uitvoering"] or dt_util.now().isoformat(), extra=extra)
        status, fout = c["status"], c["fout"]
        if kw == "niet-actueel" and why and status in ("gezond", "overgeslagen"):
            status, fout = "geblokkeerd", why  # the unit cannot reach a valid result now: the last value is kept (section 11)
        hl = contract.health(status=status, uitvoering=c["uitvoering"] or dt_util.now().isoformat(), succes=c["succes"] or "onbekend", duur=c["duur"], aantal=c["aantal"], fout=fout,
                             omschrijving=CU_TEXT[key], eigenaar=CU_OWNER, domein=CU_DOMAIN, levensloop="draft", gebeurtenis=c["gebeurtenis"], trigger=c["trigger"])
        return {**section, **canon}, hl

    # ---- data for the sensors
    def _nom_hist_attrs(self, eng: Engine) -> dict[str, Any]:
        """Hourly NOM history for the nom_leren sensor attribute (last 48 hours + today/yesterday summary)."""
        from .const import CONF_NOM_HIST
        if not self.settings.get(CONF_NOM_HIST, True):
            return {"nom_uren": {"aan": False}}
        today = dt_util.now().date()
        yesterday = (today - timedelta(days=1)).isoformat()
        today_s = today.isoformat()
        rows = eng.nomhist.rows(48)
        return {"nom_uren": {"aan": True, "uren": rows, "vandaag": eng.nomhist.summary(today_s), "gisteren": eng.nomhist.summary(yesterday)}}

    def _nom_leren(self, eng: Engine, lang: str) -> dict[str, Any]:
        """The sensor of the learning of Nul op de Meter: the state is the line of the status card in the language of Home Assistant."""
        v = eng.leer_view(time.time())
        regel = v.get("nom_regel") or {}
        return {"state": regel.get(lang) or regel.get("en") or v["tekst"], **v, **self._nom_hist_attrs(eng)}

    def _build_data(self) -> dict[str, Any]:
        eng = self.engine
        if eng is None:
            return {**{x: {} for x in ((*ems_koppeling.all_sensor_keys(), *ems_delen.sensor_keys()) if self.ems_aan else ())}, "plan": {"reden": "start"}, "battery": {}, "shadow": {}, "total": {}, "piek": {}, "kwartier": {}, "maandpiek_nu": {}, "piekgrens_nu": {}, "auto_bron": {}, "fasebewaking": {}, "uitvoering": {}, "live": {}, "dagoverzicht": {}, "bronnen": {}, **{f"{k}_health": {} for k in CU_KEYS}, "versie": VERSION}
        today = dt_util.now().date().isoformat()
        lang = (getattr(self.hass.config, "language", None) or "en")[:2].lower()
        plan = eng.plan_view()
        plan["versie"] = VERSION
        now = time.time()
        self._suite_scan(now)
        self._teruglever_later()
        self._terugprijs_scan(now)
        self._beginstand_scan(now)
        self._ems_scan(now)
        secs = {"plan": plan, "shadow": eng.shadow_view(today), "total": eng.total_view()}
        health: dict[str, Any] = {}
        for k in CU_KEYS:  # the three published units carry the contract attributes; each has a health record
            secs[CU_SECTION[k]], health[f"{k}_health"] = self._cu_attrs(k, secs[CU_SECTION[k]], now)
        return {**health, **self._ems_sections(now), "plan": secs["plan"], "battery": eng.battery_view(), "shadow": secs["shadow"], "total": secs["total"],
                "piek": eng.piek_view(), "kwartier": eng.kwartier_view(time.time()), "maandpiek_nu": eng.month_peak_view(), "piekgrens_nu": eng.peak_limit_view(), "auto_bron": eng.ev_source_view(lang), "fasebewaking": eng.fase_view(time.time(), lang), "nom_leren": self._nom_leren(eng, lang),
                "uitvoering": {**eng.control_view(self.steer_requested, self.steer_active, self.blockers + self._start_pending(), self._waiting(), self._sturing_view(eng)), "ander": self.ander.view(), "blokkade_uitleg": self._blokkade_uitleg(eng), "vraag": self._vraag_view(eng)}, "live": eng.live_view(time.time()),
                "dagoverzicht": eng.dag_view(today), "acties_log": eng.actions.view(), "bronnen": self._bronnen_data(eng), "versie": VERSION, **eng.units_view(lang)}
