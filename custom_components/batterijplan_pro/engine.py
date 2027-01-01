"""Calculation engine of Batterijplan Pro (no Home Assistant imports): everything between 'numbers in' and 'numbers out'.

The Home Assistant coordinator only reads states, calls the engine at the right moments and stores what it returns.
The engine learns the house use, measures quarters, makes the optimal plan, freezes Pro's decision per quarter and
settles the shadow comparison. It has no way to control a battery: it only receives numbers and returns numbers.
"""
from __future__ import annotations

import math
import copy
import dataclasses
import logging
import time
from datetime import date, datetime, timedelta
from typing import Any, Callable

try:  # package import (Home Assistant) or flat import (offline tests)
    from . import aansturing, actions, afwezig, battery, blocks, capacity, consumption, daluren, eigengrens, ems_koppeling, ev, executor, fasegrens, fasetest, feedin, hangt, inputs, kostprijs, leveranciers, live, powerocean, nom, nomhist, nomleer, nomprofiel, nomregeling, nomstat, offgrid, onderhoud, peak, planner, powerlearn, prices, pricesrc, prijsverschil, profielen, shadow, sources, spread, sunlight, geschiedenis, reservedyn, terugprijs, vrijgave, warranty, warmte, wear, zonbijstelling, zonterug, zonwacht, zelfcontrole
    from . import const as C
    from .const import (
        BASIS_ALL_IN, CONF_BONUS_AUTO, CONF_BONUS_FROM, CONF_BONUS_TO, CONF_CAP_TARIFF, CONF_CONTRACT, CONF_CONTRACT_START, CONF_DEFAULT_POWER, CONF_ENERGY_TAX, CONF_FEED_IN_MARKUP, CONF_FEED_IN_BONUS, CONF_FEED_IN_FEE,
        CONF_FEED_IN_FIXED, CONF_FEED_IN_PRICE, CONF_FLANDERS, CONF_MARGIN, 
        CONF_OWN_LIMIT, CONF_PRICE_BASIS, CONF_PRICE_DAY, CONF_PRICE_FIXED, CONF_PRICE_NIGHT, CONF_ROUND_TRIP, CONF_SENSOR_EV, CONF_SENSOR_HP,
        SPREAD_FLOOR_CT, CONF_WEAR_COUNT, CONF_WEAR_CT, CONF_SENSOR_NET, CONF_SENSOR_PEAK, CONF_SENSOR_SOLAR, CONF_STORAGE_FEE, CONF_TARIFF, CONF_MIN_SPREAD, CONF_SPREAD_AUTO, CONF_VAT,
        CONFIRM_UNIT_KEYS, DEFAULTS, STEER_UNIT_KEYS, PAUSE_UNIT_KEYS, TARIFF_DUAL, unit_opt, CONF_WEAR_ROTATION, CONF_WEAR_ON, CONF_EV_OFF_MIN, CONF_EV_OFF_W, CONF_EV_ON_S, CONF_EV_ON_W, CONF_RULE_EV, CONF_RULE_CHARGE, CONF_RULE_DISCHARGE, CONF_RULE_FEED_IN, CONF_RULE_HOLD, CONF_RULE_PEAK,
        CONF_NOM_HIST, CONF_WARM_GRENS,
    )
except ImportError:  # pragma: no cover
    import aansturing, actions, afwezig, battery, blocks, capacity, consumption, daluren, eigengrens, ems_koppeling, ev, executor, fasegrens, fasetest, feedin, hangt, inputs, kostprijs, leveranciers, live, powerocean, nom, nomhist, nomleer, nomprofiel, nomregeling, nomstat, offgrid, onderhoud, peak, planner, powerlearn, prices, pricesrc, prijsverschil, profielen, shadow, sources, spread, sunlight, geschiedenis, reservedyn, terugprijs, vrijgave, warranty, warmte, wear, zonbijstelling, zonterug, zonwacht, zelfcontrole  # type: ignore[no-redef]  # noqa: E401
    import const as C  # type: ignore[no-redef]
    from const import (  # type: ignore[no-redef]
        BASIS_ALL_IN, CONF_BONUS_AUTO, CONF_BONUS_FROM, CONF_BONUS_TO, CONF_CAP_TARIFF, CONF_CONTRACT, CONF_CONTRACT_START, CONF_DEFAULT_POWER, CONF_ENERGY_TAX, CONF_FEED_IN_MARKUP, CONF_FEED_IN_BONUS, CONF_FEED_IN_FEE,
        CONF_FEED_IN_FIXED, CONF_FEED_IN_PRICE, CONF_FLANDERS, CONF_MARGIN,
        CONF_OWN_LIMIT, CONF_PRICE_BASIS, CONF_PRICE_DAY, CONF_PRICE_FIXED, CONF_PRICE_NIGHT, CONF_ROUND_TRIP, CONF_SENSOR_EV, CONF_SENSOR_HP,
        SPREAD_FLOOR_CT, CONF_WEAR_COUNT, CONF_WEAR_CT, CONF_SENSOR_NET, CONF_SENSOR_PEAK, CONF_SENSOR_SOLAR, CONF_STORAGE_FEE, CONF_TARIFF, CONF_MIN_SPREAD, CONF_SPREAD_AUTO, CONF_VAT,
        CONFIRM_UNIT_KEYS, DEFAULTS, STEER_UNIT_KEYS, PAUSE_UNIT_KEYS, TARIFF_DUAL, unit_opt, CONF_WEAR_ROTATION, CONF_WEAR_ON, CONF_EV_OFF_MIN, CONF_EV_OFF_W, CONF_EV_ON_S, CONF_EV_ON_W, CONF_RULE_EV, CONF_RULE_CHARGE, CONF_RULE_DISCHARGE, CONF_RULE_FEED_IN, CONF_RULE_HOLD, CONF_RULE_PEAK,
        CONF_NOM_HIST, CONF_WARM_GRENS,
    )

_LOGGER = logging.getLogger(__name__)

try:  # package import (Home Assistant) or flat import (offline tests)
    from . import tijd
except ImportError:  # pragma: no cover
    import tijd  # type: ignore[no-redef]

QUARTER = 900
ALLES_OP_PAUZE = {"nl": "Alle batterijen staan op pauze. Pro maakt geen plan.", "en": "All batteries are paused. Pro makes no plan.",
                  "de": "Alle Batterien sind pausiert. Pro macht keinen Plan."}
UNIT_TXT = {  # words of the per-unit lines on the sensor screen, per language of Home Assistant
    "nl": {"charge": "laden", "discharge": "ontladen", "stop": "rust", "niet_gestuurd": "niet gestuurd", "offline": "offline", "leeg": "leeg", "vol": "vol",
           "rust": "", "te_warm": "ontlast: te warm", "geen_sensor": "geen sensor", "geen_waarde": "geen waarde", "eerst_leeg": "eerst leeg", "ruimte": "naar ruimte", "bewaard": "bewaart lading", "geen": "geen gegevens", "laden": "laden",
           "ontladen": "ontladen", "nominaal": "nominaal", "bruikbaar": "bruikbaar",
           "slijtage": "minder slijtage", "fase_ontlasten": "ontlast de fase", "proefstap": "meetstap", "zelfcontrole": "controle", "bewaarniveau": "bewaarniveau", "cycli": "cycli", "uur_hoog": "u hoog", "uur_laag": "u laag", "dagen30": "30 dagen"},
    "en": {"charge": "charging", "discharge": "discharging", "stop": "idle", "niet_gestuurd": "not steered", "offline": "offline", "leeg": "empty", "vol": "full",
           "rust": "", "te_warm": "relieved: too warm", "geen_sensor": "no sensor", "geen_waarde": "no value", "eerst_leeg": "emptied first", "ruimte": "by room left", "bewaard": "keeps its charge", "geen": "no data", "laden": "charge",
           "ontladen": "discharge", "nominaal": "nominal", "bruikbaar": "usable",
           "slijtage": "wear balance", "fase_ontlasten": "relieves the phase", "proefstap": "test step", "zelfcontrole": "check", "bewaarniveau": "hold level", "cycli": "cycles", "uur_hoog": "h high", "uur_laag": "h low", "dagen30": "30 days"},
    "de": {"charge": "Laden", "discharge": "Entladen", "stop": "Ruhe", "niet_gestuurd": "nicht gesteuert", "offline": "offline", "leeg": "leer", "vol": "voll",
           "rust": "", "te_warm": "entlastet: zu warm", "geen_sensor": "kein Sensor", "geen_waarde": "kein Wert", "eerst_leeg": "zuerst leer", "ruimte": "nach Platz", "bewaard": "behält Ladung", "geen": "keine Daten", "laden": "Laden",
           "ontladen": "Entladen", "nominaal": "nominal", "bruikbaar": "nutzbar",
           "slijtage": "Verschleiß-Ausgleich", "fase_ontlasten": "entlastet die Phase", "proefstap": "Testschritt", "zelfcontrole": "Prüfung", "bewaarniveau": "Schonniveau", "cycli": "Zyklen", "uur_hoog": "h hoch", "uur_laag": "h niedrig", "dagen30": "30 Tage"},
}
KEEP_RAW_S = 3 * 86400
ZONDER_MELD_S = 120.0  # (1.1.2) a battery that is gone for this long is told as "planned without" (overview, report); a shorter blink is not
GEMIST_WACHT_S = 20  # so long after a start, or after the end of a quarter, the history is not yet taken as complete
GEMIST_UITERLIJK_S = 1800  # after this long without the history the measured quarters go into the book anyway
RESERVE_START = 0.98  # Flanders with peak shaving: the other batteries have to hold this part of the reserve before one of them is emptied for the maintenance charge (rounding of the levels)
RESERVE_HOUDT = 0.95  # ... and this part all the time: below it that battery is filled at once
OVERNAME_VERS_S, METER_LAAT_S = 30.0, 2.0  # what the plan asked counts as the step before this one within this time; how much later than its own pace the grid meter can show it
ONGELDIG_NA_S = 10.0  # a unit whose values cannot be used for this long counts as 0 W and is asked to stop; until then its last command stays


def _f(v: Any, default: float) -> float:
    try:
        return float(v) if v not in (None, "") else default
    except (TypeError, ValueError):
        return default


HERHAAL_STIL_S = 30.0  # no control step for this long (it runs at least every 10 s): the last set points are not repeated any more, the battery lets go by itself
OVER_FACTOR = 1.25  # a unit that gives more than this x what was asked (in the terms of the ask) ...
OVER_S = 30.0  # ... for this long gets a line in the action log
OVER_MIN_W = 100.0  # below this ask nothing is judged (too small to say anything)
VOLGT_W = 150.0  # a steered unit that charges or discharges this much differently from what Pro asks (also at rest) ...
VOLGT_S = 300.0  # ... for this long does not follow Pro (a CT, the app of the maker or another regulation is on); the message and the line in the log
VERLIES_MAX = 1.25  # how much more the battery side may show than what was asked by the loss of the inverter alone, while the ratio of this battery is not learned yet: an inverter gives back 80 % or more (the batteries known: 86 to 93 %)
VERLIES_SPEL = 0.05  # ... and with a learned ratio: the band above 800 W is wide, at full power the loss is a few percent more than where it was learned
STIL_W = 50.0  # a battery that is asked to work and gives no more than this (or a tenth of what is asked) stands still ...
STIL_SOC_PCT = 5.0  # ... that says something only when it is this far from its lowest and highest level (else it is just empty or full)
STIL_KOUD_C = 5.0  # ... and when its coldest cell is not below this (a cold battery protects itself)
VOLGT_HOUD_S = 60.0  # a blip back inside the limit shorter than this does not end the episode (a battery on its own CT crosses zero now and then)


class Engine:
    def __init__(self, pro: dict[str, Any], tz: str, country: str,
                 state: Callable[[str], "str | None"], attrs: Callable[[str], dict[str, Any]],
                 adapter: Any = None, units: Any = None, age: Callable[[str], "float | None"] | None = None) -> None:
        self.pro = {**DEFAULTS, **pro}  # ALL settings are Pro's own; nothing is read from another integration
        self.tz = tz
        self.location: tuple[float, float] | None = None  # (latitude, longitude) of the home, set by the coordinator: for the daytime bonus on sunrise and sunset
        self.country = str(country or "nl").lower()
        self.state = state
        self.attrs = attrs
        self.clock: Callable[[], float] = time.time
        self._delers: tuple[Any, dict[str, list[str]]] | None = None  # per unit the units on the same control (``dubbel_van``)
        self.gehouden: Callable[[], Any] = tuple  # the units Pro holds now; the coordinator sets it
        self.wacht: frozenset[str] = frozenset()  # units another party steers now (set by the coordinator): nothing is written, asked or learned
        self.memos: dict[str, Any] = {}  # per unit of another brand than Marstek: what Pro wrote last (the pace of the writes, aansturing.Memo); only while Pro steers
        self.consumption, self.daluren, self.peak = consumption, daluren, peak  # Pro's own modules: learning the house use, off-peak hours, the capacity tariff
        units = battery.MARSTEK_UNITS if units is None else units  # units: the batteries found or set up by hand (battery.resolve_units); () = none, never a fall-back
        if not self.pro.get(C.CONF_EMS_AANSLUITEN):  # a change of the switch reloads Pro (settings.RELOAD_KEYS), so the units are chosen once
            units = battery.zonder_monitor(units)
        self.adapter = adapter or battery.MarstekAdapter(units, default_power_w=_f(self.pro[CONF_DEFAULT_POWER], 2500))
        self.profile = self.consumption.Profile()
        self.ac_map: dict[str, str] = {}  # power entity of a battery -> the sensor with its power at the grid side (batteries.ac_sensoren)
        self.netkant: dict[str, Any] = {}  # once: the stored house use of before this moment ("tot") is corrected for the inverter loss; "klaar" when that is done
        self.netkant_nieuw = False  # the stored house use was just corrected: the coordinator saves and recalculates
        self.weg_dagen: set[str] = set()  # the days away that were seen: they stay out of everything that learns from the past, also after the period is cleared
        self.weg_profiel = self.consumption.Profile()  # the house use while away: a profile of its own, the normal one stands still then
        self.avg = self.consumption.StepAverage(900)
        self.pv_kw: dict[int, float] = {}  # the solar forecast of the last plan (kW per half hour)
        self.raw_bron = ""  # (1.1.2) what the price source in use contains ("" = as the price basis says)
        self.pv_kw_ruw: dict[int, float] = {}  # (1.1.0) the solar forecast as it came in, before the adjustment with today's measurement
        self.zonbijst = zonbijstelling.ZonBijstelling()  # (1.1.0) what the panels gave today against the forecast
        self.zonbijst_st: dict[str, Any] = {}  # the last look of ``zonbijst.status`` (factor, ratio ...), for the plan, the executor and the report
        self.herstel_nr = 0  # counts the fills from the history
        self.herstel: dict[int, dict[str, Any]] = {}  # (1.1.0) quarters of the last 24 hours that Pro itself did not see (restart, update), filled in from the history of Home Assistant: only for the lines of the chart
        self.reserve_dyn: dict[str, Any] = {}  # (18-12-2026) the dynamic reserve of the night that began last: periode, factor, zon_morgen_kwh, definitief; kept in the store
        self.heeft_auto: bool | None = None  # (1.1.2) is there a car (a charger or EV-Control Pro)? None = not known yet (as before: everything shows); False only after a successful measurement without a car for AUTO_WEG_S; True at once
        self._geen_auto_sinds: float | None = None
        self.vrijgave: dict[str, Any] = {}  # (1.1.0, experiment) how much the car may take from the home battery tonight (vrijgave.py): only calculated and shown
        self.terugprijs = terugprijs.Controle()  # (1.1.0) the feed-in price of the supplier against Pro's own calculation (only looked at, never used)
        self.lab: dict[str, bool] = {}  # (1.1.0) the hidden options (lab.py); set by the coordinator
        self.qs = self.peak.QuarterSet(("net", "sol", "use", "bat", "ev"))  # ev: the charger of the car (not house use: Nul op de Meter does not discharge for it)
        self.gemist: dict[str, Any] | None = None  # quarters that fell in a restart and still have to come from the history
        self.gemist_rij: dict[int, tuple] = {}  # measured quarters that wait until the gap before them is filled
        self.peaks = self.peak.PeakBook()
        self.shadow = shadow.ShadowBook()
        self.export = feedin.ExportBook()  # what went to the grid per day (for the limits in kWh of the contract model)
        self.own_prices: dict[str, dict[int, float]] = {"inkoop": {}, "teruglever": {}}  # (1.0.1) prices of the own price sensors (all-in, EUR/kWh), also past quarters
        self.own_state: dict[str, str] = {"inkoop": "", "teruglever": ""}  # "" = no own sensor chosen, "ok" = in use, "geen_vooruit" = the sensor lists no prices ahead (not used), "wacht" = not readable yet
        self.raw: dict[int, float] = {}  # quarter start -> Nord Pool price EUR/kWh as listed (dynamic contract), also past quarters
        self.last_use_w: float | None = None
        self.spec: planner.BatterySpec | None = None
        self.reading: battery.BatteryReading | None = None
        self._alle: battery.BatteryReading | None = None  # see reading_alle
        self._pauze_was: frozenset[str] = frozenset()
        self.result: planner.PlanResult | None = None
        self.plan_meta: dict[str, Any] = {}
        self.plan_reading: Any = None  # (1.1.2) the reading the plan counts with: the usable units (all of them unless a battery is gone)
        self.weg_nu: frozenset[str] = frozenset()  # the units that are gone now (left out of the plan)
        self.plan_weg: frozenset[str] | None = None  # the units that were gone when the last plan was made; None = no plan run yet
        self.content = kostprijs.Boek()  # what the content of each battery cost
        self._ulvl: dict[int, dict[str, float]] = {}  # quarter start -> stored kWh per unit
        self.price_info: dict[str, Any] = {}  # (1.0.9) the price source in use with its first and last quarter, set by the coordinator
        self.price_problem: tuple[str, ...] = ("geen_bron", "")  # why there are no prices (code of ``pricesrc.no_price_text``, name), set by the coordinator
        self._lvl: dict[int, float] = {}  # quarter start -> real stored kWh when we first saw that quarter
        self.nom = nom.NomRegulator()
        self.nom_beurt = nom.NomRegulator()  # of the battery that does the maintenance round while the others go on with ``nom``
        self.tuner = nomleer.Tuner()  # Pro learns and adjusts the values of its own regulation (nomleer.py); the state lives in the wear store (``wear.tuner``)
        self.nr = nomregeling.NomRegeling()  # the regulation on the meter only: profile per meter pace, reaction time per battery, fine tuning per situation (``wear.fijn``)
        self.nomstat = nomstat.NomStats()  # how tight Nul op de Meter holds the grid, per hour (the hours live in the wear store: ``wear.nom``)
        self.nomhist = nomhist.NomHist()  # hour history of NOM quality (own storage, 7 days)
        self._nom_acc = nomhist.Accumulator()  # running-hour accumulator for nomhist (not persisted; lost on restart)
        self._unit_idle: dict[str, float] = {}  # per unit that waits with its relay on: since when (executor.IDLE_RELAIS_S)
        self._ev_since: float | None = None  # since when the car charges
        self._ev_huis: list[tuple[float, float]] = []  # house use without the car in the last seconds
        self._auto_huis: list[tuple[float, float]] = []  # (1.1.0) the house use without the car of the last seconds (the car from the home battery)
        self._auto_prev: tuple[float, bool] = (0.0, False)  # (time of the last step, did the car take from the home battery then)
        self._auto_info: dict[str, Any] = {}  # (1.1.0) what the last step decided about the car from the home battery (for the window and the report)
        self._unit_since: dict[str, tuple[str, float]] = {}  # per unit that works now: (charge | discharge, since when): the start and stop limits and the minimum run time of executor.spread
        self._sp_seen: tuple[float, float] | None = None  # (set-point, time it last changed by more than 25 W)
        self.edges = wear.Edges()  # (23-11-2026) per unit: near full / near empty, and what it takes now when it measured below what was asked; in memory only
        self.hangt = hangt.Hangt()  # the Venus E that stopped just above its lowest level: empty until it has been charged again; in memory only
        self.warmte = warmte.Warmte()  # (v1.2 section 4) which units are relieved because of their temperature; in memory only
        self.temp_lees: Any = None  # (v1.2 section 4) set by the coordinator: unit key -> (has a temperature sensor, highest cell temperature in degrees C or None); None = no temperatures at all
        self.stager = wear.Stager()  # which units work (one at low demand, the second above a limit; 10 minutes between switches); in memory only, after a restart it starts from the demand
        self.intent: executor.Intent | None = None
        self.commands: list[executor.Command] = []
        self.piek_alt: dict[str, Any] | None = None
        self.actions = actions.ActionLog()  # the commands, blockades and mode changes of the last 24 hours (own storage); only written down, nothing is controlled by it
        self._expected_levels: dict[int, float] = {}  # quarter start -> stored kWh the plan of the quarter before expected at that moment (only written down)
        self._fixed_marked = False  # the rows of before the mark were looked at in this run
        self.capacity_skip: set[str] = set()  # days that could not be calculated in this run (tried again after a restart)
        self.capacity: dict[str, dict[str, Any]] = {}  # capacity advice: one record per complete day, 5 years (own storage)
        self.capacity_import: dict[str, Any] = {}  # the capacity days measured by an earlier version, taken over once: {"op": date, "bron": ..., "dagen": {...}}; apart from the records above
        self._held: tuple[int, dict[str, Any]] | None = None  # (start of the quarter, the plan point Pro follows in that quarter): the decision of the running quarter stays until it is over
        self.budget: dict[str, Any] | None = None  # the cycle budget of the last plan job (switch "Slijtage meerekenen")
        self.spread_skip: set[str] = set()  # days that could not be calculated for the price difference advice in this run
        self.spread: dict[str, dict[str, Any]] = {}  # price difference advice: one record per complete day, 120 days (own storage)
        self.wear = wear.WearBook()  # per unit use over the last 30 days (own storage); feeds the wear balance
        self.power = powerlearn.PowerBook()  # the real charge and discharge power per unit, per state-of-charge band and temperature band (own storage); read-only learning, nothing is steered by it
        self._lead_groep: tuple[Any, dict[tuple[str, ...], str]] = (None, {})  # ((rotation, block number), {the units of a power group: its leader}): who leads when discharging, only with units of different power
        self._lead_memo: tuple[Any, ...] | None = None  # (rotation, block number, leader key): the leader is chosen once per day or week and stays (also against a change of the cycle totals during the block)
        self._soc_beurt: tuple[int, dict[str, float | None], dict[bool, set[str]]] | None = None  # (half hour, the charge levels at its start, {charge: the units that worked then}): with the choice "per half hour" the order stays for the whole half hour
        self._soc_voor: dict[bool, str | None] = {True: None, False: None}  # who really goes first now with that choice (also after the edges and the temperature), for the screen
        self._wear_q: tuple[int, dict[str, dict[str, Any]]] | None = None  # (quarter, per unit weight / hold level / figures): changes once a quarter at most
        self.takeover: dict[str, Any] | None = None  # what was taken over once from 2.x (set by the coordinator; shown in the panel)
        self.started_on: str = ""  # the day Pro first started
        self.sources = sources.SourceLayer(lambda e: self.state(e), lambda e: self.attrs(e), lambda: self.pro, age=age)  # every source is read through this layer
        self.voorrang: dict[str, Any] | None = None  # the rule of the coordination's priority at the last control cycle (None = not connected)
        self.ev = ev.EvDetector()  # recognises that the car charges (from the charger sensor)
        self._backfilled = False  # the stored shadow days get their references once, as soon as the battery spec is known
        self.backfilled = 0  # how many stored quarters got them
        self.ev_bron = "eigen"  # where "the car charges" comes from: schakelaar (the on/off sensor), ems (the charging session of EV-Control Pro) or eigen (Pro's recognition from the charger power)
        self.ev_switch_lost = False  # an on/off sensor is chosen but has no usable state now (the next source is in use)
        self.uitval = offgrid.Uitval()  # the power cut rule (offgrid.py): during a cut Pro sends nothing to the batteries
        self.uitval_nu = False
        self._plan_w: tuple[float, dict[str, float]] | None = None  # the last step the plan itself had the batteries: when, and W asked per battery
        self._overname: executor.Overname | None = None  # ... and the regulator that took over from it
        self.maint_full: float | None = None  # (1.0.1) the moment the battery (all units) was last at its highest level, seen by Pro itself; kept in Pro's own storage
        self.maint_since: float | None = None  # the first moment Pro counted: the reference of the maintenance charge as long as no full battery was seen
        self.maint_win: dict[str, Any] | None = None  # the planned maintenance charge: {"waar", "t_van", "t_tot"}; None = none planned
        self.maint_zoekt: float | None = None  # since when it is due and Pro looks for the cheapest moment
        self.maint_keus: float | None = None  # the moment the last plan chose (the end of the quarter in which the battery gets full)
        self.maint_units: dict[str, dict[str, Any]] = {}  # per battery: "leeg", "rond", "sinds", "over" (onderhoud.tel, onderhoud.ref)
        self.maint_fase: str | None = None  # the step of the round that runs: "leeg" or "vol"
        self.maint_fase_t: float | None = None  # since when
        self.maint_leeg_t: float | None = None  # when the step "empty" of this round was over (None = this round only fills)
        self.maint_key: str | None = None  # the battery whose turn it is: one at a time does the round
        self._maint_weg: float | None = None  # since when that battery gives no values in its round
        self.maint_dagen: list[str] = []  # the last days on which a maintenance charge ran (or, in Shadow, was planned to run): they do not count for the message "dearer than Zero on the Meter"
        self.maint_vies = False  # something changed that has to be kept at once (a restart in the middle)
        self._maint_vol_t: float | None = None  # since when all batteries are at 99 % or more in the step "full"
        self._maint_los: float | None = None  # since when Pro does not steer
        self._piek_nodig: tuple[float, float] | None = None  # (when, the highest use of the house in W), see ``_piek_nodig_w``
        self.maint_termijn: float | None = None  # until when Pro may wait for a better moment; None = nothing due
        self._stuurt = False  # did the last control step write to the batteries
        self.fasetest = fasetest.Fasetest()  # which phase a battery is on, when the user does not know
        self._huis_rustig = False  # is the house quiet in this control step
        self.zelf = zelfcontrole.Zelfcontrole()  # the check of a battery of a make that is new to Pro
        self.eigengrens = eigengrens.Eigengrens()  # the power that is set in a battery that does not say it itself, as Pro measured it
        self.zelf_weg: set[str] = set()  # units that do not answer now (set by the coordinator)
        self._net_over = 0  # the grid meter is over its limit now: -1 = too much from the grid, 1 = too much to it
        self._soc_hoog: dict[str, float] = {}  # per battery the highest level of this step (a maintenance round goes higher than the user set)
        self._fase_max: dict[str, tuple[float | None, float | None]] = {}  # per battery the charge and discharge power its phase leaves now (None: the phase does not limit it)
        self.fase = fasegrens.Fasegrens()  # the guard per phase; without phase sensors it does nothing (set by the coordinator from Pro's own storage)
        self._geldig: dict[str, tuple[Any, Any, Any]] = {}  # (29-11-2026) per unit the last usable (state of charge, power, power as measured)
        self.kan_niet: list[dict[str, Any]] = []  # (1.1.2) units whose wanted value does not fit the number (nothing written): for the overview and the report
        self._kan_niet_gemeld: set[tuple[str, str]] = set()
        self._ongeldig_wat: dict[str, str] = {}  # per unit what of it cannot be used
        self._ongeldig_sinds: dict[str, float] = {}  # per unit since when its values cannot be used
        self._stap_t = 0.0  # when the last control step was
        self._stil: set[str] = set()  # units Pro writes nothing to for a moment
        self._uit: set[str] = set()  # units left out of the control now
        self._uit_gemeld: set[str] = set()  # units that have a line "ongeldig" in the action log
        self.hist = live.History()  # the last minutes for the Live window (memory only)
        self.bar_peak = live.DayPeak()  # (24-11-2026) the range of the bars of "Vermogen nu": the highest power of today, from 1.500 W (memory only)
        self._over: dict[str, list[Any]] = {}  # (23-11-2026) unit -> [since, logged]: it gives clearly more than asked (see _note_follow)
        self.opnieuw: set[str] = set()  # units whose whole command (control mode, action and power) is written again in the next control step, whatever their controls show
        self._volgt: dict[str, list[Any]] = {}  # (20-12-2026) unit -> [since, last time it was off, logged]: it does not do what Pro asks (see _note_volgt)
        self.last_in: dict[str, Any] = {}  # the powers of the last sample (grid, solar, house, EV, battery) for the Live window

    # ---- contract (Pro's own settings)
    def contract(self) -> str:
        if str(self.pro.get(CONF_CONTRACT) or "").lower() == "vast":
            return prices.CONTRACT_DAYNIGHT if str(self.pro.get(CONF_TARIFF) or "").lower() == TARIFF_DUAL else prices.CONTRACT_FIXED
        return prices.CONTRACT_DYNAMIC

    @property
    def flanders(self) -> bool:
        return bool(self.pro.get(CONF_FLANDERS))

    def fixed_contract(self) -> bool:
        """A fixed contract (single or dual rate): Pro does exactly what Nul op de Meter does, plus the car rule and peak shaving (Flanders). ."""
        return self.contract() != prices.CONTRACT_DYNAMIC

    def peak_on(self) -> bool:
        return bool(self.flanders and self.pro.get(CONF_RULE_PEAK, True))

    def night_hours(self) -> tuple[int, int]:
        """The off-peak (night) hours: the standard of the country, unless the user chose other hours. Pro only uses them for the amounts and the expensive blocks."""
        d = self.daluren.default_night(self.country)
        chosen = (str(self.pro.get(key) or "") for key in (C.CONF_DAL_FROM, C.CONF_DAL_TO))
        return tuple(int(v) if v.isdigit() and int(v) < 24 else int(std) for v, std in zip(chosen, d))

    def auto_nacht(self) -> tuple[int, int]:
        """(21-12-2026, 1.2) The night window of the car from the home battery: the own setting of Pro (from, to; standard 23:00 to 07:00), apart from the off-peak hours of the contract."""
        def uur(key: str, std: str) -> int:
            v = str(self.pro.get(key) or "")
            return int(v) if v.isdigit() and int(v) < 24 else int(std)
        return uur(C.CONF_AUTO_VAN, "23"), uur(C.CONF_AUTO_TOT, "07")

    def nacht_uren(self, now: float) -> tuple[int, int]:
        """The night of the car from the home battery: the own night window of Pro (``auto_nacht``), for every contract, without the weekend rule. A night that is running
        keeps the hours it began with: changing the setting in the middle of the night does not move it."""
        vast = getattr(self, "_nacht_vast", None)
        if vast is not None and now < vast[1]:
            return vast[0]
        uren = self.auto_nacht()
        if uren[0] != uren[1]:
            w0, w1 = vrijgave.venster(now, self.tz, uren)
            self._nacht_vast = (uren, w1) if w0 <= now < w1 else None
        return uren

    def weekend_dal(self) -> bool:
        """Weekend and public holidays off-peak all day: the standard of the country (not a setting)."""
        return bool(self.daluren.default_weekend(self.country))

    def bonus_year_start(self, today: date | None = None) -> str:
        """First day (ISO) of the year the limits in kWh count in: the calendar year, or the contract year (setting ``bonus_jaar``)."""
        today = today or datetime.now(tijd.zone(self.tz)).date()
        return (self.contract_year(today) or date(today.year, 1, 1).isoformat()) if str(self.pro.get(C.CONF_BONUS_YEAR) or "kalender") == "contract" else date(today.year, 1, 1).isoformat()

    def feed_in_kwh_year(self, today: date | None = None) -> float:
        """kWh fed in so far in the year of the limits: what Pro counted plus the start value."""
        return self.export.since(self.bonus_year_start(today), _f(self.pro.get(C.CONF_FEED_START_KWH), 0.0))

    def feed_in_kwh_years(self, today: date) -> dict[str, float] | None:
        """Around the start of a year of the limits (yesterday to the day after tomorrow, what a plan and the settling reach): the kWh per year, {first day: kWh}. A year
        that still has to begin is 0, so a plan of 31 December counts the quarters of 1 January from 0. None = one year, ``feed_in_kwh_year`` counts for all."""
        starts = sorted({self.bonus_year_start(today + timedelta(days=d)) for d in (-1, 0, 1, 2)})
        if len(starts) < 2:
            return None
        begin = _f(self.pro.get(C.CONF_FEED_START_KWH), 0.0)
        tot = [0.0 if s > today.isoformat() else self.export.since(s, begin) for s in starts]
        return {s: round(max(tot[i] - (tot[i + 1] if i + 1 < len(tot) else 0.0), 0.0), 4) for i, s in enumerate(starts)}

    def salder_start(self, today: date | None = None) -> str:
        """Saldering (24-11-2026, Zonneplan): the first day (ISO) of the period in which "own consumption" counts: the start of the contract when that lies in this calendar year, else 1 January
        ."""
        today = today or datetime.now(tijd.zone(self.tz)).date()
        jan1 = date(today.year, 1, 1).isoformat()
        start = str(self.pro.get(C.CONF_CONTRACT_START) or "").strip()
        return start if (len(start) == 10 and jan1 <= start <= today.isoformat()) else jan1

    def salder_ruimte_kwh(self, today: date | None = None) -> float:
        """kWh taken from the grid minus kWh fed in since ``salder_start``: above 0 the energy tax still comes on top of the feed-in price (until ``SALDEREN_TOT``)."""
        return self.export.salder_ruimte(self.salder_start(today))

    def feed_basis(self) -> str:
        """The basis of the feed-in price: the choice of the user; "automatisch" = the fixed compensation in Germany, else market price plus add-on."""
        b = str(self.pro.get(C.CONF_FEED_BASIS) or "automatisch")
        return ("vast" if self.country == "de" else "markt_opslag") if b == "automatisch" else b

    def feed_limit_w(self) -> float | None:
        """The feed-in limit in W from "percentage of the peak power of the panels" (Germany: 60 % for new installations); None without a percentage below 100 or without the kWp."""
        pct, kwp = _f(self.pro.get(C.CONF_FEED_LIMIT_PCT), 100.0), _f(self.pro.get(C.CONF_SOLAR_KWP), 0.0)
        return round(pct / 100 * kwp * 1000) if (0 < pct < 100 and kwp > 0) else None

    def eeg_fixed(self) -> bool:
        """Feed-in under a fixed compensation (Germany, EEG): the battery then may not feed in grid power at that compensation."""
        return self.contract() == prices.CONTRACT_DYNAMIC and self.feed_basis() == "vast"

    def pro_nu(self) -> dict[str, Any]:
        """The settings that count today: what is stored, and from 1-1-2027 the new values of the supplier profile over it, for who chose it since 1.2.0 (``leveranciers.nog``)."""
        nog = leveranciers.nog(self.pro, datetime.fromtimestamp(time.time(), tijd.zone(self.tz)).date().isoformat())
        return {**self.pro, **nog} if nog else self.pro

    def price_model(self) -> prices.PriceModel:
        """The price model of today; when the supplier profile changes on 1-1-2027, every quarter is priced with the values of its own day (also in a plan over New Year)."""
        straks = leveranciers.nog(self.pro, leveranciers.INGANG)
        if not straks:
            return self._price_model(self.pro)
        m = self._price_model(self.pro_nu())
        m.wissel = (leveranciers.INGANG, self._price_model(self.pro), self._price_model({**self.pro, **straks}))
        return m

    def _price_model(self, x: dict[str, Any]) -> prices.PriceModel:
        nf, nt = self.night_hours()
        weekend, country, dal = self.weekend_dal(), self.country, self.daluren.is_dal
        basis = self.feed_basis()
        vandaag = datetime.fromtimestamp(time.time(), tijd.zone(self.tz)).date()
        telt = _f(x.get(C.CONF_BONUS_CAP_KWH), 0.0) > 0 or _f(x.get(C.CONF_FEE_TIER_KWH), 0.0) > 0  # a limit in kWh per year is in use
        return prices.PriceModel(
            contract=self.contract(), time_zone=self.tz, price_fixed=_f(x.get(CONF_PRICE_FIXED), 0.30), price_day=_f(x.get(CONF_PRICE_DAY), 0.35),
            price_night=_f(x.get(CONF_PRICE_NIGHT), 0.25), feed_in_price=_f(x.get(CONF_FEED_IN_PRICE), 0.0),
            is_dal=lambda dt: dal(dt, country, nf, nt, weekend), basis=str(x.get(CONF_PRICE_BASIS) or "incl"),
            vat=_f(x.get(CONF_VAT), 21.0) / 100, storage_fee=_f(x.get(CONF_STORAGE_FEE), 0.0), energy_tax=self.energy_tax_now(), feed_in_markup=_f(x.get(CONF_FEED_IN_MARKUP), 0.0), factor_buy=_f(x.get(C.CONF_PRICE_FACTOR), 1.0), factor_sell=_f(x.get(C.CONF_PRICE_FACTOR_FEED), 1.0), feed_in_fee=_f(x.get(CONF_FEED_IN_FEE), 0.02),
            feed_in_bonus=_f(x.get(CONF_FEED_IN_BONUS), 10.0), bonus_from=int(_f(x.get(CONF_BONUS_FROM), 8)), bonus_to=int(_f(x.get(CONF_BONUS_TO), 17)), bonus_auto=bool(x.get(CONF_BONUS_AUTO, False)), location=self.location,
            fixed_feed_in=_f(x.get(CONF_FEED_IN_FIXED), 0.077) if basis == "vast" else None,  # the fixed compensation (Germany: EEG)
            feed_basis=basis, feed_monthly=_f(x.get(C.CONF_FEED_MONTHLY), 0.0), fee_tier_kwh=_f(x.get(C.CONF_FEE_TIER_KWH), 0.0), fee_above=_f(x.get(C.CONF_FEE_ABOVE), 0.0),
            bonus_on=bool(x.get(C.CONF_BONUS_ON, True)), bonus_positive_only=bool(x.get(C.CONF_BONUS_POSITIVE, True)), bonus_cap_kwh=_f(x.get(C.CONF_BONUS_CAP_KWH), 0.0),
            fee_in_bonus=str(x.get(C.CONF_SUPPLIER) or "").strip().casefold() == "zonneplan",  # (12-12-2026) only the supplier profile Zonneplan
            wettelijk_min=leveranciers.wettelijk_min(x.get(C.CONF_SUPPLIER)),
            bonus_cap_price=_f(x.get(C.CONF_BONUS_CAP_PRICE), 0.0), bonus_battery=bool(x.get(C.CONF_BONUS_BATTERY, True)), floor_on=bool(x.get(C.CONF_FLOOR_ON, False)), floor=_f(x.get(C.CONF_FLOOR), 0.0),
            eeg_no_negative=bool(x.get(C.CONF_EEG_NO_NEGATIVE, True)), ytd_kwh=self.feed_in_kwh_year(vandaag) if telt else 0.0, ytd_year=self.feed_in_kwh_years(vandaag) if telt else None,
            salder_tot=C.SALDEREN_TOT if basis == "afname_zonder_eb" else "", salder_ruimte_kwh=self.salder_ruimte_kwh(min(vandaag, date.fromisoformat(C.SALDEREN_TOT))) if basis == "afname_zonder_eb" else 0.0,
            fixed_follows=bool(x.get(C.CONF_FEED_FOLLOWS, False)), fixed_factor=_f(x.get(C.CONF_FEED_FACTOR), 1.0), fixed_add=_f(x.get(C.CONF_FEED_ADD_CT), 0.0) / 100,
            own_buy=self.own_prices["inkoop"] if self.own_state["inkoop"] == "ok" else None, own_sell=self.own_prices["teruglever"] if self.own_state["teruglever"] == "ok" else None,
            net_on=bool(x.get(C.CONF_NET_ON, False)), net_hi=_f(x.get(C.CONF_NET_HIGH), 0.0), net_lo=_f(x.get(C.CONF_NET_LOW), 0.0), net_from=int(_f(x.get(C.CONF_NET_FROM), 7)), net_to=int(_f(x.get(C.CONF_NET_TO), 23)),
            energy_tax_year=self.energy_tax_years())

    def energy_tax_now(self) -> float:
        """The energy tax (EUR/kWh excl. VAT) in use now: the setting, or, when it follows Pro's table (empty or a table amount), the amount of this year (else the latest known one before it)."""
        mine = self.pro.get(CONF_ENERGY_TAX)
        if not C.energy_tax_follows(mine, self.country, self.pro.get(C.CONF_ENERGY_TAX_FIXED)):
            return _f(mine, 0.0)
        tab, year = C.energy_tax_table(self.country), datetime.fromtimestamp(time.time(), tijd.zone(self.tz)).year
        return tab[max((y for y in tab if y <= year), default=min(tab))]

    def energy_tax_years(self) -> dict[int, float] | None:
        """The energy tax per year from Pro's table (const.TAXES), only when the setting follows it (empty, or the amount of a known year): then every
        quarter uses the amount of its own year. An own value stays the setting in every year."""
        return C.energy_tax_table(self.country) if C.energy_tax_follows(self.pro.get(CONF_ENERGY_TAX), self.country, self.pro.get(C.CONF_ENERGY_TAX_FIXED)) else None

    def own_limit_w(self) -> float:
        return max(_f(self.pro.get(CONF_OWN_LIMIT), 0.0), 0.0)

    def month_peak(self, rol: bool = True) -> tuple[float, str]:
        """(the highest quarter peak of the running month in W, where it comes from). The chosen sensor of the meter or the grid operator counts when it gives a number; otherwise Pro's own record
        (the highest quarter average import of this month from its own grid measurement, kept over restarts, reset on the 1st). A peak counts for the whole month, so the limit never drops back
        to the own limit while it is lower than the peak of this month."""
        if rol:  # (not for who only looks: a new month is then left to the next one that uses the limit)
            self.peaks.roll(self.peak.month_key(time.time(), tijd.zone(self.tz)))
        ent = str(self.pro.get(CONF_SENSOR_PEAK) or "").strip()
        if ent:
            v = self.power_w(ent)
            if v is not None and v >= 0:
                return v, "sensor"
        return self.peaks.peak_now(), "eigen"

    def target_w(self) -> float:
        """The limit for peak shaving: the highest of the peak of this month, the minimum of 2500 W and the own limit."""
        return self.peak.target_limit(self.month_peak()[0], self.own_limit_w() or None)

    def month_peak_view(self) -> dict[str, Any]:
        """The monthly peak and the limit Pro uses now, in kW, for the settings (only while the Flemish capacity tariff is on)."""
        if not self.flanders:
            return {"state": None}
        peak, src = self.month_peak()
        return {"state": round(peak / 1000, 2), "bron": src, "sensor": str(self.pro.get(CONF_SENSOR_PEAK) or "") or None}

    def peak_limit_view(self) -> dict[str, Any]:
        if not self.flanders:
            return {"state": None}
        return {"state": round(self.target_w() / 1000, 2), "eigen_grens_kw": round(self.own_limit_w() / 1000, 2), "minimum_kw": round(self.peak.FLOOR_W / 1000, 2)}

    def limit_kwh(self) -> float | None:
        """Flanders: import limit per quarter in kWh (monthly peak so far, 2.5 kW floor, own limit), else None."""
        return self.target_w() / 1000 * planner.HOURS if (self.flanders and self.pro.get(CONF_RULE_PEAK, True)) else None

    # ---- measuring
    def power_w(self, entity_id: str) -> float | None:
        """Power of a sensor in W (kW is converted); None when it has no number."""
        v = battery.number(self.state, entity_id)
        if v is None:
            return None
        return v * 1000 if str(self.attrs(entity_id).get("unit_of_measurement") or "").lower() == "kw" else v

    # ---- the dynamic reserve
    def reserve_basis_kwh(self) -> float:
        return max(_f(self.pro.get(C.CONF_RESERVE_KWH), 0.0), 0.0)

    def reserve_dynamisch(self) -> bool:
        return str(self.pro.get(C.CONF_RESERVE_MODE) or "vast") == "dynamisch" and self.reserve_basis_kwh() > 0

    def reserve_nu(self, now: float) -> float:
        """The reserve in kWh that counts now: the number of the setting (fixed, as before), or - dynamic - the number times the factor that was set at the start of the off-peak hours."""
        basis = self.reserve_basis_kwh()
        if not self.reserve_dynamisch():
            return basis
        try:
            d = self._reserve_periode(now)
        except Exception:  # noqa: BLE001 - never the reading of the battery
            _LOGGER.exception("Batterijplan Pro: the dynamic reserve could not be worked out")
            return basis
        r = self.reading
        kwh = basis * float(d.get("factor") or 1.0)
        if r is not None and r.ok:
            kwh = min(kwh, max(r.usable_kwh, 0.0))  # never above what the battery can hold
        return round(max(kwh, 0.0), 3)

    def _reserve_periode(self, now: float) -> dict[str, Any]:
        """Once per night (from the start of the off-peak hours on): the factor from the sun expected after the night. Until a forecast and the battery are known it stays 1 and it looks again every 15 minutes."""
        nacht = self.night_hours()
        per = reservedyn.periode(now, self.tz, nacht)
        d = self.reserve_dyn
        if d.get("periode") == per and (d.get("definitief") or now - float(d.get("probeer") or 0.0) < reservedyn.RETRY_S):
            return d
        r, sp = self.reading, self.spec
        basis = self.reserve_basis_kwh()
        nieuw: dict[str, Any] = {"periode": per, "factor": 1.0, "definitief": False, "probeer": now, "nacht": list(nacht)}
        if self.pv_kw_ruw and r is not None and r.ok and sp is not None and r.usable_kwh > 0:
            uur = self.profile.uur
            fb = self.last_use_w if self.last_use_w is not None else 400.0
            huis = lambda h: float(uur[h]) if len(uur) == 24 and isinstance(uur[h], (int, float)) else fb  # noqa: E731
            dag = reservedyn.zondag(per, nacht)
            opname, totaal = reservedyn.zon_opname(self.pv_kw_ruw, dag, self.tz, huis, sp.eta_charge, sp.max_charge_kw)
            ruimte = max(r.usable_kwh - max(_f(self.pro.get(CONF_MARGIN), 0.0), 0.0), 0.0)
            res = reservedyn.bereken(basis, opname, ruimte, r.usable_kwh)
            nieuw.update({"factor": res["factor"], "vulling": res["vulling"], "zon_morgen_kwh": round(totaal, 1), "opname_kwh": round(opname, 2), "definitief": True, "berekend": now, "dag": dag.isoformat()})
            self.actions.add(now, "instelling", "reserve vannacht", value=round(basis * res["factor"], 2), unit="kWh",
                             why=f"dynamisch: morgen {totaal:.1f} kWh zon verwacht, factor {res['factor']:.2f}".replace(".", ","))
        self.reserve_dyn = nieuw
        return nieuw

    def _opts_reserve(self, now: float) -> dict[str, Any]:
        """The settings as the battery reading sees them: with the reserve that counts now (a copy, only when it differs from the number of the setting)."""
        nu = self.reserve_nu(now)
        if abs(nu - self.reserve_basis_kwh()) < 1e-9:
            return self.pro
        return {**self.pro, C.CONF_RESERVE_KWH: nu}

    def reserve_view(self, now: float | None = None) -> dict[str, Any]:
        """For the window Batteries and the report: only when the reserve is dynamic."""
        if not self.reserve_dynamisch():
            return {}
        d, r = self.reserve_dyn, self.reading
        nu = self.reserve_nu(time.time() if now is None else now)
        cap = float(r.capacity_kwh) if r is not None and r.ok and r.capacity_kwh else 0.0
        return {"modus": "dynamisch", "kwh": round(nu, 2), "basis_kwh": round(self.reserve_basis_kwh(), 2), "pct": round(nu / cap * 100) if cap > 0 else None, "factor": d.get("factor"),
                "zon_morgen_kwh": d.get("zon_morgen_kwh"), "definitief": bool(d.get("definitief")), "periode": d.get("periode"), "piek": bool(self.peak_on())}

    def _grenzen(self, r: Any) -> tuple[float, float]:
        """(lowest, highest) level in % of the whole battery as Pro uses it: the units' own levels, the margin on top of the lowest."""
        soc_min = min(max(r.soc_min, 0.0), 80.0) + max(_f(self.pro.get(CONF_MARGIN), 0.0), 0.0) / r.capacity_kwh * 100  # margin = extra kWh in reserve
        return soc_min, min(max(r.soc_max, soc_min + 5.0), 100.0)

    def read_battery(self, now: float | None = None) -> battery.BatteryReading:
        self.sources.units = tuple(getattr(self.adapter, "units", ()))  # the layer serves the unit entities (a shared unit can stand in for them)
        ems = {}
        for u in getattr(self.adapter, "units", ()):  # the usable capacity of Battery Capacity Pro via the EMS: connected and current; else the own value
            f = self.sources.ems_capacity_factor(u.key)
            if f is not None:
                ems[u.key] = f
        self.adapter.gemeten = {u.key: g for u in getattr(self.adapter, "units", ()) if (g := self.eigengrens.van(u.key, self._apparaat(u)))}
        r = self.adapter.read(self.sources.get_state, self._opts_reserve(time.time() if now is None else now), self.attrs, ems)  # the per-unit lines of the settings; the totals below are calculated from the units
        if self.hangt.vast and any(u.key in self.hangt.vast for u in r.units):
            r = battery.combine([dataclasses.replace(u, hangt=True) if u.key in self.hangt.vast else u for u in r.units])
        alle = None
        pauze = self.pauze & {u.key for u in r.units}
        self._pauze_wissel(pauze)
        if pauze:
            alle, r = self._zonder_pauze(r, pauze, time.time() if now is None else now)
        r = self._ronde_reserve(r, time.time() if now is None else now)
        self.reading = r
        self._alle = alle
        if pauze and not r.units:  # every battery is on pause: no plan
            self.spec, self.plan_reading, self.weg_nu = None, r, frozenset()
            return r
        rp, weg = r, frozenset()
        if len(r.units) > 1:
            t_nu = time.time() if now is None else now
            rows, uit, _stil = self._geldigheid(r, t_nu)  # also while all is well: it keeps the last usable values of every unit
            wacht = self.wacht & {u.key for u in rows}
            goed = [u for u in rows if u.key not in uit and u.key not in wacht]
            if goed and (wacht or not r.ok and (uit or len(goed) == len(r.units))):  # (1.1.2) one of several batteries gone: the plan goes on with the usable ones, by the same rules and waiting time as the executor
                rp = self._ronde_reserve(self.adapter.read_without(goed, self.reserve_nu(t_nu)), t_nu) if hasattr(self.adapter, "read_without") else r
                weg = frozenset(uit) | wacht
        self.plan_reading, self.weg_nu = rp, weg
        if rp.ok and rp.capacity_kwh > 0:
            soc_min, soc_max = self._grenzen(rp)
            self.spec = planner.BatterySpec(
                capacity_kwh=rp.capacity_kwh, soc_min=min(soc_min, 95.0), soc_max=soc_max,
                max_charge_kw=rp.max_charge_w / 1000, max_discharge_kw=rp.max_discharge_w / 1000,
                round_trip=self.round_trip(time.time()))
            self._note_full(r, time.time() if now is None else now)
        if rp is r and r.ok and self.spec is not None:  # all that take part are there: the levels of the money comparison go with a pause or a return
            self.shadow.volg_bereik(self.spec, sorted(pauze), time.time() if now is None else now, self.tz)
        return r

    @property
    def pauze(self) -> frozenset[str]:
        """The batteries the user put on pause."""
        return frozenset(k for k, opt in PAUSE_UNIT_KEYS.items() if self.pro.get(opt))

    def alles_op_pauze(self) -> bool:
        keys = {u.key for u in getattr(self.adapter, "units", ())}
        return bool(keys) and keys <= self.pauze

    @property
    def reading_alle(self) -> Any:
        """The reading with the paused batteries in it: what is measured and shown per battery. Without a pause it is ``reading`` itself."""
        return self._alle if self._alle is not None and self.pauze else self.reading

    def _zonder_pauze(self, r: Any, pauze: frozenset[str], now: float) -> tuple[Any, Any]:
        """(all batteries, those that take part). A paused battery counts for nothing in capacity, limits, reserve and spread. What it measurably takes or gives stays in
        the power of the battery (so it is not seen as house use); one that cannot be read counts as 0 W. The power for the control is that of the others only."""
        stil = [dataclasses.replace(u, power_w=u.power_w or 0.0, power_raw_w=None if u.power_raw_w is None else u.power_raw_w) for u in r.units if u.key in pauze]
        mee = [u for u in r.units if u.key not in pauze]
        erbij = float(sum(u.power_w for u in stil))
        if not mee:
            r2 = battery.BatteryReading(ok=False, capacity_kwh=0.0, soc_min=0.0, stored_kwh=None, power_w=erbij, max_charge_w=0.0, max_discharge_w=0.0, units=[], power_raw_w=0.0)
        else:
            r2 = self.adapter.read_without(mee, self.reserve_nu(now)) if hasattr(self.adapter, "read_without") else battery.combine(mee)
            if r2.power_w is not None:
                r2 = dataclasses.replace(r2, power_w=r2.power_w + erbij, power_raw_w=r2.power_raw_w if r2.power_raw_w is not None else r2.power_w)
        alle = [dataclasses.replace(u, reserve_kwh=0.0, cutoff=u.cutoff_own) if u.key in pauze else next((x for x in r2.units if x.key == u.key), u) for u in r.units]
        alle = [next(s for s in stil if s.key == u.key) if u.key in pauze else u for u in alle]
        return dataclasses.replace(battery.combine(alle), power_w=r2.power_w), r2

    def _pauze_wissel(self, pauze: frozenset[str]) -> None:
        """A battery is paused or back: what was noted per quarter belongs to other batteries, and a running maintenance round of a paused battery ends."""
        if pauze == self._pauze_was:
            return
        self._pauze_was = pauze
        self._lvl.clear()
        self._ulvl.clear()
        self.shadow.frozen = None
        if self.maint_key in pauze:
            self.ronde_stop()
            self.maint_key = None

    def _note_full(self, r: Any, now: float) -> None:
        """Per battery: when was it empty, and when was it full after that (``onderhoud.tel``)."""
        if self.maint_since is None:
            self.maint_since = now
        n = onderhoud.weeks(self.pro.get(C.CONF_MAINT)) or 4
        marge = self._marge_pct(r)
        for u in r.units:
            st = self.maint_units.get(u.key)
            if st is None:  # the first time: what Pro knew before counts, so nobody gets a round because of an update
                st = self.maint_units[u.key] = {"sinds": max(self.maint_full or 0.0, self.maint_since), "over": now}
            if u.soc is None or not 0 <= u.soc <= 100:
                continue
            vol = self._ronde_hoog(u) - (100.0 - onderhoud.VOL_PCT)
            onderhoud.tel(st, float(u.soc), max(onderhoud.leeg_pct(u.cutoff_own, marge), float(u.soc) if u.hangt else 0.0), vol, n * onderhoud.WEEK_S, u.soc >= vol and not self._ronde_leeg(u.key, now), now)
        units = [u for u in r.units if u.soc is not None]
        if units and len(units) == len(r.units) and all(u.soc >= onderhoud.VOL_PCT for u in units):
            self.maint_full = now

    def _marge_pct(self, r: Any) -> float:
        return max(_f(self.pro.get(CONF_MARGIN), 0.0), 0.0) / r.capacity_kwh * 100 if r.capacity_kwh > 0 else 0.0

    @staticmethod
    def _ronde_hoog(u: Any) -> float:
        """The highest level of the round for one battery: 100 %, or less when the battery itself is set to stop earlier (Pro does not change that)."""
        return min(100.0, float(u.hoog_batt)) if getattr(u, "hoog_batt", None) else 100.0

    def _ronde_leeg(self, key: str | None, now: float) -> bool:
        """Does the round of this battery begin with emptying? Not when the user forbids discharging, and in Flanders with peak shaving only when the other batteries can hold the whole reserve."""
        if not (self.fixed_contract() or bool(self.pro.get(CONF_RULE_DISCHARGE, True))):
            return False
        return not self.peak_on() or self._reserve_kan(key, now)

    def _ronde_meer(self) -> bool:
        """Are there two or more batteries? Then one at a time does the round and the others go on as usual."""
        return self.reading is not None and len(self.reading.units) > 1

    def _ronde_rest(self, key: str | None) -> list[Any]:
        """The batteries that hold the reserve while ``key`` does the round: steered, readable and giving power."""
        return [u for u in self.reading.units if u.key != key and u.soc is not None and not u.hangt and self._gestuurd(u.key)] if self._ronde_meer() and key is not None else []

    def _gestuurd(self, key: str) -> bool:
        return self.zelf_mag(key) and not self.zelf_nodig(key)

    def _piek_nodig_w(self, now: float) -> float:
        """The power peak shaving needs at most: the highest use of the house (with the car, less the sun) in a quarter that Pro has seen, or expects at an hour of the day, above the limit. Worked out once an hour."""
        if self._piek_nodig is None or not 0 <= now - self._piek_nodig[0] < 3600:
            top = max((float(x) for x in self.profile.uur if isinstance(x, (int, float))), default=0.0)
            for rows in self.shadow.days.values():
                for x in rows:
                    top = max(top, (float(x.get("use") or 0.0) + float(x.get("ev") or 0.0) - float(x.get("sol") or 0.0)) * 4000)
            self._piek_nodig = (now, top)
        return max(self._piek_nodig[1] - self.peak.target_limit(self.month_peak(False)[0], self.own_limit_w() or None), 0.0)

    def _reserve_kan(self, key: str | None, now: float) -> bool:
        """Flanders with peak shaving: can the other batteries hold the whole reserve together, in kWh and in power?"""
        rest = self._ronde_rest(key)
        ruimte = sum(u.capacity_kwh * max(min(u.soc_max, battery.RESERVE_MAX_PCT) - u.cutoff_own, 0.0) for u in rest) / 100
        return bool(rest) and ruimte >= self.reserve_nu(now) - 1e-6 and sum(u.max_discharge_w for u in rest) >= self._piek_nodig_w(now)

    def _reserve_heeft(self, key: str | None, now: float, deel: float = RESERVE_START) -> bool:
        """... and do they have it now (``deel`` of it)?"""
        return sum(u.capacity_kwh * max(float(u.soc) - u.cutoff_own, 0.0) for u in self._ronde_rest(key)) / 100 >= self.reserve_nu(now) * deel

    def _ronde_reserve(self, r: Any, now: float) -> Any:
        """While one battery does the round the others hold the whole reserve (as far as they can); the battery of the round has none."""
        if self._ronde_nu() is None or len(r.units) < 2 or not any(u.key == self.maint_key for u in r.units):
            return r
        kaal = [dataclasses.replace(u, cutoff=round(u.cutoff - u.reserve_kwh * 100 / u.capacity_kwh, 6), reserve_kwh=0.0) if u.reserve_kwh > 0 and u.capacity_kwh > 0 else u for u in r.units]
        rest = {u.key: u for u in battery.apply_reserve([u for u in kaal if u.key != self.maint_key], self.reserve_nu(now))}
        return battery.combine([rest.get(u.key, u) for u in kaal])

    def _ronde_verkoop(self) -> bool:
        """May the step "empty" feed in? The house first, the rest to the grid, for every contract. Not when the switch "Terugleveren" is off (it is only on the screen with a dynamic contract)
        and not under a fixed compensation in Germany (EEG), where the battery may not feed in: then only the house, for at most a day."""
        if self.eeg_fixed() or (self.country == "de" and self.feed_basis() == "vast"):
            return False
        return self.fixed_contract() or bool(self.pro.get(CONF_RULE_FEED_IN, True))

    def _ronde_mee(self) -> list[Any]:
        """The batteries that take part: the ones Pro steers and can read (all of them while none is steered: the plan in Shadow)."""
        us = [u for u in (self.reading.units if self.reading is not None else ()) if u.soc is not None]
        return [u for u in us if self._gestuurd(u.key)] or us

    def ronde_wie(self, now: float) -> str | None:
        """Whose turn is it (``onderhoud.beurt``)? None = no round is due."""
        rij = [(u.key, onderhoud.ref(self.maint_units.get(u.key, {}), onderhoud.parse_time(self.monitor_info(u.key).get("laatste_vol"))), bool(self.maint_units.get(u.key, {}).get("mis"))) for u in self._ronde_mee()]
        return onderhoud.beurt(onderhoud.weeks(self.pro.get(C.CONF_MAINT)), rij, now)

    def ronde_nodig(self, now: float) -> bool:
        """Is a round due: at least one battery did not go through one within the period."""
        return self.ronde_wie(now) is not None

    def _ronde_tijden(self) -> tuple[float, float]:
        us = list(self.reading.units) if self.reading is not None else []
        return onderhoud.tijden(onderhoud.weeks(self.pro.get(C.CONF_MAINT)), len([u for u in us if self._gestuurd(u.key)] or us))

    def _ronde_kies(self, now: float) -> str | None:
        """The battery whose turn it is. It stays that one while its round runs, and while it gives no values for less than ``LOS_S``; another one begins with looking for its own moment."""
        us = {u.key: u for u in (self.reading.units if self.reading is not None else ())}
        if self.maint_fase is not None and self.maint_key is None:  # kept by a version in which they still did it together
            mee = self._ronde_mee()
            self.maint_key = self.ronde_wie(now) or (mee[0].key if mee else None)
        weg = self.maint_key in us and us[self.maint_key].soc is None and (self._gestuurd(self.maint_key) or not any(self._gestuurd(k) for k in us))
        self._maint_weg = (now if self._maint_weg is None else self._maint_weg) if weg else None
        if self.maint_fase is not None or weg and now - self._maint_weg <= onderhoud.LOS_S:
            return self.maint_key
        wie = self.ronde_wie(now)
        if wie != self.maint_key:
            self.maint_key, self.maint_vies = wie, True
            self.maint_win = self.maint_zoekt = self.maint_keus = self.maint_termijn = None
        return wie

    def _ronde_uitval(self, now: float) -> None:
        """The battery drops out of its round: it goes to the end of the queue and the next one gets its turn."""
        self.maint_units.setdefault(str(self.maint_key), {})["mis"] = now
        self.ronde_stop()
        self.maint_win = self.maint_zoekt = self.maint_keus = self.maint_termijn = self.maint_key = self._maint_weg = None
        self.maint_vies = True

    def _ronde_nu(self) -> str | None:
        """The step that counts for the limits now: only while Pro really steers."""
        return self.maint_fase if self._stuurt else None

    def _ronde_grens(self, u: Any) -> tuple[float, float]:
        """(lowest, highest level in %) of one battery that hold now."""
        f = self._ronde_nu() if not self._ronde_meer() or u.key == self.maint_key else None
        return (u.cutoff_own if f == "leeg" else u.cutoff), (self._ronde_hoog(u) if f == "vol" else u.soc_max)

    def _ronde_spec(self, rows: list[Any], leeg: bool, sp: Any) -> Any:
        """The battery as the plan of a round sees it: from its own lowest level to 100 %. ``sp``: its ordinary limits."""
        rows = [dataclasses.replace(u, cutoff=u.cutoff_own if leeg else u.cutoff, soc_max=self._ronde_hoog(u), reserve_kwh=0.0) for u in rows]
        rr = battery.combine(rows)
        lo = min(rr.soc_min, sp.soc_min) if leeg else sp.soc_min
        return self._met_leerkrommen(dataclasses.replace(sp, soc_min=lo, soc_max=max(rr.soc_max, lo + 5.0)), rows)

    def _deel_spec(self, rows: list[Any], marge_pct: float) -> Any:
        """A part of the batteries as the plan sees it. ``marge_pct``: the safety margin in % of this part."""
        rr = battery.combine(rows)
        lo = min(min(max(rr.soc_min, 0.0), 80.0) + marge_pct, 95.0)
        return self._met_leerkrommen(dataclasses.replace(self.spec, capacity_kwh=rr.capacity_kwh, soc_min=lo, soc_max=min(max(rr.soc_max, lo + 5.0), 100.0), max_charge_kw=rr.max_charge_w / 1000, max_discharge_kw=rr.max_discharge_w / 1000,
                                                         charge_curve=None, discharge_curve=None), rows)

    @staticmethod
    def _bruikbaar_kwh(rows: list[Any]) -> float:
        """What is stored, without what is stuck in a battery that stopped."""
        return sum(u.capacity_kwh * float(u.soc) / 100 - (u.capacity_kwh * max(float(u.soc) - u.cutoff, 0.0) / 100 if u.hangt else 0.0) for u in rows if u.soc is not None)

    def _ronde_delen(self, now: float, leeg: bool) -> tuple[Any, Any] | None:
        """(the battery of the round as ``planner.Beurt``, its limits in the round) for the plan; None when it gives no values now."""
        r = self.plan_reading
        mijn, rest = [u for u in r.units if u.key == self.maint_key], [u for u in r.units if u.key != self.maint_key]
        if not mijn or not rest or mijn[0].soc is None:
            return None
        vol = {u.key: u for u in battery.apply_reserve([dataclasses.replace(u, cutoff=round(u.cutoff - u.reserve_kwh * 100 / u.capacity_kwh, 6), reserve_kwh=0.0) if u.capacity_kwh > 0 else u for u in rest], self.reserve_nu(now))}
        rest = [vol[u.key] for u in rest]
        eigen = self._deel_spec(mijn, self._marge_pct(r))
        ander = self._deel_spec(rest, self._marge_pct(battery.combine(rest)))
        start = sum(u.capacity_kwh * u.cutoff_own / 100 for u in rest) + self.reserve_nu(now) * RESERVE_START if self.peak_on() else None
        return planner.Beurt(eigen=eigen, level=self._bruikbaar_kwh(mijn), rest=ander, start_kwh=start), self._ronde_spec(mijn, leeg, eigen)

    def _ronde_zet(self, fase: str | None, now: float) -> None:
        naam = {"unit": self.maint_key} if self._ronde_meer() and self.maint_key else {}
        if naam and (fase is None or self.maint_fase is None):
            self._nom_samen(fase is None)
        if fase != self.maint_fase:
            if fase == "leeg":
                self.actions.add(now, "onderhoud", "onderhoudslading: batterij loopt leeg", **naam)
            elif fase == "vol":
                self.actions.add(now, "onderhoud", "onderhoudslading: batterij gaat vol", **naam)
            else:
                self.actions.add(now, "onderhoud", "onderhoudslading: klaar", **naam)
        self.maint_fase, self.maint_fase_t, self.maint_vies = fase, None if fase is None else now, True

    def ronde_stop(self) -> None:
        """Let go of a running round at once (the switch to Shadow, the setting off): everything counts as usual."""
        if self.maint_fase is not None:
            self.maint_vies = True
            if self._ronde_meer() and self.maint_key:
                self._nom_samen(True)
        self.maint_fase = self.maint_fase_t = self.maint_leeg_t = None

    def _ronde_dag(self, now: float) -> None:
        """A maintenance charge runs now: note this day once."""
        dag = datetime.fromtimestamp(now, tijd.zone(self.tz)).date().isoformat()
        if dag not in self.maint_dagen:
            self.maint_dagen, self.maint_vies = [*self.maint_dagen, dag][-14:], True

    def _nom_samen(self, samen: bool) -> None:
        """The regulator of the others goes on without the battery of the round, or with it again."""
        w = next((float(u.asked_power_w or 0.0) for u in self.reading.units if u.key == self.maint_key), 0.0) if self.reading is not None else 0.0
        self.nom.apply(self.nom.u + (w if samen else -w))
        self.nom_beurt.reset(0.0 if samen else w)

    def _ronde_stap(self, now: float, steering: bool) -> None:
        """Every step of the control: does the round begin, is a step over? By what the batteries really show, not by the plan."""
        if steering:
            self._maint_los = None
        elif self._maint_los is None:
            self._maint_los = now
        if onderhoud.weeks(self.pro.get(C.CONF_MAINT)) <= 0:
            self.ronde_stop()
            return
        if not steering:
            if self.maint_fase is not None and now - self._maint_los > onderhoud.LOS_S:
                self.ronde_stop()
            w = self.maint_win
            if w and (w["t_leeg"] if w["t_leeg"] is not None else w["t_van"]) <= now < w["t_tot"]:
                self._ronde_dag(now)  # in Shadow the plan (and so its result of today) does have the round in it
            return
        if self.maint_fase is not None:
            self._ronde_dag(now)
        if self.maint_key in self.wacht:  # the round waits with its battery and goes on afterwards
            self._maint_weg = None
            return
        key, meer = self._ronde_kies(now), self._ronde_meer()
        mee, w = [u for u in self._ronde_mee() if u.key == key], self.maint_win
        leeg = self._ronde_leeg(key, now)
        if meer and self.maint_fase is not None and not mee:  # it gives no values, or Pro may not steer it any more
            if self._maint_weg is None or now - self._maint_weg > onderhoud.LOS_S:
                self._ronde_uitval(now)
            return
        if self.maint_fase is None:
            if not w or not mee or key is None:
                return
            t0 = w["t_leeg"] if w["t_leeg"] is not None else w["t_van"]
            if not t0 <= now < w["t_tot"]:
                return
            if w["t_leeg"] is not None and (not leeg or meer and self.peak_on() and not self._reserve_heeft(key, now)):
                return  # the others do not hold the reserve (yet)
            self.maint_leeg_t = None
            self._ronde_zet("leeg" if w["t_leeg"] is not None else "vol", now)
        duur, hoogstens = now - float(self.maint_fase_t or now), self._ronde_tijden()[1]
        leeg = leeg and not (meer and self.peak_on() and not self._reserve_heeft(key, now, RESERVE_HOUDT))  # the reserve went to a peak: this battery is filled at once
        if self.maint_fase == "leeg":
            op = lambda u: u.hangt or u.soc <= u.cutoff_own + executor.STOP_PCT + 0.05 or (u.soc <= u.cutoff_own + 5.0 and (self.edges.cap(u.key, False) or 1e9) < hangt.GEEFT_W)  # noqa: E731 - empty, or nothing comes out any more
            cap = sum(u.capacity_kwh for u in mee)
            samen = cap > 0 and sum(u.capacity_kwh * (float(u.soc) - u.cutoff_own) for u in mee) / cap <= executor.STOP_PCT + (onderhoud.LEEG_REST_PCT if self._ronde_verkoop() else 0.15)  # (rounding: the control stops exactly at the limit)
            if mee and (samen or all(op(u) for u in mee)) or duur >= min(hoogstens, onderhoud.LEEG_S) or not leeg or w and w.get("half") and now >= (w["t_leeg_tot"] or 0):
                self.maint_leeg_t = now if leeg else None
                self._ronde_zet("vol", now)
        elif self.maint_fase == "vol":
            vol = lambda u: u.soc >= self._ronde_hoog(u) - (100.0 - onderhoud.VOL_PCT) or (u.soc >= 95.0 and (self.edges.cap(u.key, True) or 1e9) < hangt.GEEFT_W)  # noqa: E731
            bijna = bool(mee) and all(vol(u) for u in mee)  # 99 %: the last bit still goes in, for at most a quarter
            self._maint_vol_t = (self._maint_vol_t or now) if bijna else None
            if bijna and (all(u.soc >= self._ronde_hoog(u) - 0.5 for u in mee) or now - self._maint_vol_t >= QUARTER) or duur >= min(hoogstens, onderhoud.VOL_S):
                for u in mee:
                    st = self.maint_units.setdefault(u.key, {})
                    st["rond"] = now
                    st.pop("mis", None)
                self._ronde_zet(None, now)
                self.maint_key = None
                self.maint_win = self.maint_zoekt = self.maint_keus = self.maint_termijn = self.maint_leeg_t = None

    def ronde_bewaren(self) -> dict[str, Any]:
        """What Pro keeps of the maintenance charge in its own storage."""
        return {"vol": self.maint_full, "sinds": self.maint_since, "zoekt": self.maint_zoekt, "keus": self.maint_keus, "eenheden": {k: dict(v) for k, v in self.maint_units.items()},
                "wie": self.maint_key, "fase": self.maint_fase, "fase_t": self.maint_fase_t, "leeg_t": self.maint_leeg_t, "dagen": list(self.maint_dagen)}

    def ronde_laden(self, d: Any) -> None:
        """Read it back; without "eenheden" it was kept by a version that only counted full batteries (see ``_note_full``)."""
        d = d if isinstance(d, dict) else {}
        g = lambda x: float(x) if isinstance(x, (int, float)) and not isinstance(x, bool) else None  # noqa: E731
        self.maint_full, self.maint_since, self.maint_zoekt, self.maint_keus = (g(d.get(k)) for k in ("vol", "sinds", "zoekt", "keus"))
        self.maint_units = {str(k): {x: g(y) for x, y in v.items() if g(y) is not None} for k, v in (d.get("eenheden") or {}).items() if isinstance(v, dict)}
        self.maint_fase = d.get("fase") if d.get("fase") in ("leeg", "vol") and g(d.get("fase_t")) is not None else None
        self.maint_fase_t = g(d.get("fase_t")) if self.maint_fase else None
        self.maint_leeg_t = g(d.get("leeg_t")) if self.maint_fase else None
        self.maint_key = str(d["wie"]) if d.get("wie") else None
        self.maint_dagen = [str(x)[:10] for x in d.get("dagen") or [] if isinstance(x, str)][-14:] if isinstance(d.get("dagen"), list) else []

    def unit_efficiency(self, key: str, now: float) -> dict[str, Any]:
        """The round-trip efficiency in use for one unit (%), where it comes from and how far the automatic value is: ``bron`` is ``eigen`` (a value filled in for this unit, or the general
        value filled in as long as there is no valid day of the counters), or ``automatisch`` (from the unit's own counters over the last 90 days (from the first valid day on), limited to 60..95 %)."""
        general = min(max(_f(self.pro.get(CONF_ROUND_TRIP), 85.0), 50.0), 100.0)
        own = _f(self.pro.get(unit_opt(key, "rendement")), 0.0)
        u = next((x for x in (self.reading.units if self.reading is not None else ()) if x.key == key), None)
        cap = u.capacity_kwh if u is not None else 5.12
        today = datetime.fromtimestamp(now, tijd.zone(self.tz)).date().isoformat()
        info = self.wear.efficiency(key, today, cap, general / 100)
        if own > 0:
            return {**info, "waarde": min(max(own, 50.0), 100.0), "automatisch_waarde": info["waarde"], "bron": "eigen", "terugval": False}
        if info["waarde"] is not None:
            return {**info, "automatisch_waarde": info["waarde"], "bron": "automatisch", "terugval": False}
        return {**info, "automatisch_waarde": None, "waarde": general, "bron": "eigen", "terugval": True}

    def round_trip(self, now: float) -> float:
        """What the planner counts with (a fraction): the average of the units' efficiencies weighted by their capacity (one number for the whole battery); the general value without units."""
        r = self.reading
        general = min(max(_f(self.pro.get(CONF_ROUND_TRIP), 85.0), 50.0), 100.0) / 100
        if r is None or not r.units:
            return general
        tot = sum(u.capacity_kwh for u in r.units)
        if tot <= 0:
            return general
        return min(max(sum(u.capacity_kwh * self.unit_efficiency(u.key, now)["waarde"] for u in r.units) / tot / 100, 0.5), 1.0)

    def wanted_w(self, u: Any) -> float | None:
        """What is asked of this unit now: the forcible set-point the BATTERY itself holds (RS485 control on, forcible action charge or discharge, and that forcible power), + charging, - discharging;
        None when nothing is asked (another mode, or the unit has no control entities). Read-only; the same whoever steers (Pro, the previous version or another controller)."""
        if not (u.ctl_mode and u.ctl_action and u.ctl_charge_w and u.ctl_discharge_w) or self.state(u.ctl_mode) != "enable":
            return None
        act = self.state(u.ctl_action)
        if act == "charge":
            return battery.number(self.state, u.ctl_charge_w)
        if act == "discharge":
            w = battery.number(self.state, u.ctl_discharge_w)
            return None if w is None else -w
        return None

    def power_rows(self, r: battery.BatteryReading) -> list[dict[str, Any]]:
        """Per unit what the learning of the real power needs (see powerlearn.PowerBook.sample)."""
        specs = {u.key: u for u in getattr(self.adapter, "units", ())}
        return [{"key": u.key, "soc": u.soc, "power_w": u.power_w, "temp_c": u.temp_c, "wanted_w": self.wanted_w(specs[u.key]) if u.key in specs else None,
                 "max_charge_w": u.max_charge_w, "max_discharge_w": u.max_discharge_w, "cutoff": u.cutoff, "soc_max": u.soc_max,
                 "gemeten": tuple(r_ for r_, v in ((powerlearn.CHARGE, "max_laden_w"), (powerlearn.DISCHARGE, "max_ontladen_w")) if u.bron.get(v) == "gemeten")} for u in r.units if u.key not in self.wacht]

    def sample(self, now: float) -> list[dict[str, Any]]:
        """Read the sources, feed the learning average and the quarter accumulators. Returns the settled quarters (rows)."""
        r = self.read_battery()
        if not self._backfilled and self.spec is not None:  # once: the references for the stored days (the quarters from before this version)
            self._backfilled = True
            self.backfilled = self.shadow.backfill(self.spec)
        self.wear.sample(now, datetime.fromtimestamp(now, tijd.zone(self.tz)).date().isoformat(), [(u.key, u.soc, u.power_w, u.energy_in_kwh, u.energy_out_kwh) for u in self.reading_alle.units])
        self.power.sample(now, self.power_rows(r))
        net = self.sources.power("net")
        has_sol, has_ev = self.sources.has("zon"), self.sources.has("laadpaal")
        sol_stand = self._zon_stap(now) if has_sol else zonwacht.ECHT
        sol = self.sources.power("zon") if has_sol else 0.0
        pv_bat = self.sources.zon_batterij()
        tel = [w for w, telt in pv_bat.values() if telt]
        sol_dak, has_dak = sol, has_sol
        if tel:  # solar panels on a battery count as solar; one that is not known is not 0
            has_sol = True
            sol = None if sol is None or any(w is None for w in tel) else max(sol, 0.0) + sum(tel)
        ev_raw = self.sources.power("laadpaal")
        sess = self.sources.ems_session()  # EV-Control Pro's word on the car (ems.ev.laadt): True / False / None = not shared
        has_ev = has_ev or sess is not None  # a car that only EV-Control Pro knows is a car too: the block Auto is there
        ev, ev_bron, ev_onbekend, ev_afwijkt = self._ev_power(ev_raw, sess)
        self._auto_bekend(now, has_ev, net is not None)
        self._ev_update(now, ev_raw, has_ev)
        bat = r.power_w  # + charging
        if bat is None and not getattr(self.adapter, "units", ()):  # no battery found: it counts as 0 W, so the house use = grid + solar and Pro already learns before the battery is there
            bat = 0.0
        use = None
        use_stroom = None
        self.netkant.setdefault("tot", now)  # from here on the house use is calculated at the grid side
        bat_net = self._bat_netkant(self.reading_alle, bat, pv_bat)  # the inverter loss is not house use
        self._terug_stap(now, net, sol, bat, ev)
        if net is not None and bat is not None and sol is not None:
            loads = net + max(sol, 0.0) - bat  # what the house and the car together take: grid + solar - charge (discharge counts negative)
            ev = min(ev, max(loads, 0.0))  # the car cannot take more than what is there (a late or wrong charger meter): the flows always close
            use = use_stroom = self._huis_w(net, sol, bat_net, ev)
        use_bron = "berekend"
        ems_h = self.sources.ems_value("huis")  # the shared unit "house without charger" replaces the calculation as soon as it is usable
        if ems_h is not None:
            use, use_bron = max(ems_h, 0.0), "ems"
        self.last_use_w = use
        self.last_in = {"ts": now, "net": net, "sol": sol if has_sol else None, "use": use, "use_bron": use_bron, "ev": ev, "has_ev": has_ev, "bat": bat, "bat_net": bat_net,
                        "use_stroom": use_stroom, "zon_batterij": {k: w for k, (w, _t) in pv_bat.items()}, "ev_bron": ev_bron, "ev_onbekend": ev_onbekend, "ev_afwijkt": ev_afwijkt}
        self.hist.add(now, net, sol if has_sol else None, use, bat, [u.power_w for u in self.reading_alle.units], self._opdrachtmaat(r, bat), bat_net)  # (23-11-2026) also in the terms of the ask; and at the grid side
        if has_dak and sol_stand == zonwacht.ECHT:
            self.zonbijst.meet(now, sol_dak, self.tz)  # (1.1.0) the measured sun of today, per half hour
        mist = False  # More feed-in than solar and discharging can give
        if has_sol and net is not None and bat is not None and sol is not None and sol_stand in (zonwacht.ECHT, zonwacht.NACHT):
            mist = self.sources.zon.mist(now, max(-net, 0.0), max(sol, 0.0), max(-bat, 0.0))
        if use is not None:  # calculated from a solar value that is not right: that time does not count for learning
            scheef = use_bron == "berekend" and (mist or sol_stand == zonwacht.DAG_NUL)
            self.avg.add(now, None if scheef else float(round(use)))
        if r.ok and r.stored_kwh is not None:
            self._lvl.setdefault(int(now // QUARTER * QUARTER), float(r.stored_kwh))
            for k in [k for k in self._lvl if k < now - 6 * 3600]:
                del self._lvl[k]
            self._ulvl.setdefault(int(now // QUARTER * QUARTER), {u.key: float(u.soc) * u.capacity_kwh / 100 for u in r.units if u.soc is not None})  # content per unit at the start of the quarter
            for k in [k for k in self._ulvl if k < now - 6 * 3600]:
                del self._ulvl[k]
        done = self.qs.observe(now, {"net": net, "sol": None if sol is None or sol_stand == zonwacht.DAG_NUL else max(sol, 0.0), "use": use, "bat": bat, "ev": max(ev, 0.0) if has_ev else 0.0})
        rows = []
        for q in done:
            if self.gemist is not None:  # an older gap is not filled yet: the quarters go into the book in the order of time
                self.gemist_rij[int(q["start"])] = (q, self.shadow.frozen)
                continue
            row = self._settle(q)
            if row is not None:
                rows.append(row)
        if self.gemist is not None and now >= self.gemist["tot_uiterlijk"]:  # the history did not come: what was measured is not kept waiting
            rows += self._gemist_sluiten()
        if rows and self._herstel_netkant():
            self.netkant_nieuw = True
        return rows

    @staticmethod
    def _huis_w(net: float, sol: float, bat_net: float, ev: float) -> float:
        """The house use WITHOUT the car, with the battery at the grid side (W)."""
        return max(net + max(sol, 0.0) - bat_net - ev, 0.0)

    # ---- quarters that fell in a restart
    def bewaar_lopend(self) -> dict[str, Any]:
        """What is kept over a restart: the running quarter, from which quarter on nothing is in the book yet, and the decisions that belong to those quarters (without them they are not compared)."""
        start = self.qs.acc["net"].start
        open_ = [t for t in (self.gemist["van"] if self.gemist else None, start) if t is not None]
        vanaf = min(open_) if open_ else None
        besluiten = dict(self.gemist.get("besluiten") or {}) if self.gemist else {}  # a gap that is still open keeps its decisions over a second restart
        for fz in [fz for _, fz in self.gemist_rij.values()] + [self.shadow.frozen]:
            if fz is not None:
                besluiten[int(fz["t"])] = fz
        return {"vanaf": vanaf, "qs": {n: dict(vars(a)) for n, a in self.qs.acc.items()},
                "besluiten": [dict(fz) for t, fz in sorted(besluiten.items()) if vanaf is not None and t >= vanaf]}

    def laad_lopend(self, data: dict[str, Any] | None, now: float) -> None:
        """After a start: go on with the running quarter when it is still the same one, and note the quarters that are missing. The quarter of the start is part of the gap: it is only partly measured."""
        if not isinstance(data, dict) or not isinstance(data.get("vanaf"), int):
            return
        nu = int(now // QUARTER) * QUARTER
        stand = data.get("qs")
        zelfde = isinstance(stand, dict) and all(isinstance(stand.get(n), dict) and stand[n].get("start") == nu for n in self.qs.names)
        if zelfde:
            for n, acc in self.qs.acc.items():
                for k in vars(acc):
                    setattr(acc, k, stand[n].get(k))
        vanaf = max(int(data["vanaf"]), nu - 96 * QUARTER)  # the history that is read goes back one day
        tot = nu if zelfde else nu + QUARTER
        # a decision only ever goes back to its own quarter: one that began while Pro did not run has none, and none is made up for it (an older version kept none)
        besluiten = {int(fz["t"]): dict(fz) for fz in data.get("besluiten") or () if isinstance(fz, dict) and isinstance(fz.get("t"), (int, float)) and isinstance(fz.get("dk"), (int, float))}
        if nu in besluiten:
            self.shadow.frozen = besluiten.pop(nu)
        if vanaf < tot and (vanaf < nu or not zelfde):
            self.gemist = {"van": vanaf, "tot": tot, "sinds": now, "tot_uiterlijk": now + GEMIST_UITERLIJK_S, "besluiten": {t: fz for t, fz in besluiten.items() if t >= vanaf}}

    def gemist_ids(self) -> dict[str, Any]:
        """``geschiedenis_ids`` with what a whole quarter needs on top: the charger of the car, and the two power sensors of a battery that has one for each direction."""
        ids = self.geschiedenis_ids()
        for e, u in zip(ids["eenheden"], getattr(self.adapter, "units", ())):
            ext = getattr(u, "ext", None)
            if ext is not None and ext.power_charge and ext.power_discharge:
                e["laad"], e["ontlaad"] = ext.power_charge, ext.power_discharge
        ids["ev"] = (self.sources.read("laadpaal").entiteit or None) if self.sources.has("laadpaal") else None
        return ids

    def _gemist_meter(self, ids: dict[str, Any], reeksen: dict[str, list]) -> "Callable[[float], dict[str, float | None]]":
        """The values of one moment from the history, calculated as ``sample`` does it."""
        def w(eid: str | None, t: float, stil: float | None = None) -> float | None:
            return geschiedenis.waarde(reeksen.get(eid or "", []), t, stil)

        def meet(t: float) -> dict[str, float | None]:
            net = w(ids["net"], t, geschiedenis.METER_STIL_S)
            if ids.get("net_terug"):
                terug = w(ids["net_terug"], t)
                net = None if net is None or terug is None else net - terug
            sol: float | None = 0.0
            if ids["zon"]:
                sol = w(ids["zon"], t)
                if sol is None and self.location and sunlight.is_day(t, *self.location, self.tz) is False:
                    sol = 0.0  # an inverter that sleeps at night reports nothing
            bat: float | None = 0.0
            bat_net = 0.0
            for e in ids["eenheden"]:
                stil = e["key"] in self.pauze  # a paused battery that cannot be read counts as 0 W
                eigen = 0.0
                if e.get("pv"):
                    z = [w(x, t) for x in e["pv"]]
                    if any(x is None for x in z) and self.location and sunlight.is_day(t, *self.location, self.tz) is False:
                        z = [0.0]
                    if any(x is None for x in z) and not stil:
                        sol = None
                    else:
                        eigen = max(sum(x or 0.0 for x in z), 0.0)
                        sol = None if sol is None else max(sol, 0.0) + eigen
                if e.get("laad"):
                    c, d = w(e["laad"], t), w(e["ontlaad"], t)
                    p = None if c is None or d is None else c - d
                else:
                    p = w(e["power"], t)
                    p = None if p is None else p * e["teken"]
                if p is None:
                    if stil:
                        continue
                    bat = None
                    break
                bat += p
                bat_net += self._netkant_w(e["key"], p, w(e.get("ac"), t), eigen)
            ev = max(w(ids.get("ev"), t) or 0.0, 0.0)
            use = None
            if net is not None and bat is not None and sol is not None:
                ev = min(ev, max(net + max(sol, 0.0) - bat, 0.0))
                use = self._huis_w(net, sol, bat_net, ev)
            return {"net": net, "sol": None if sol is None else max(sol, 0.0), "use": use, "bat": bat, "ev": ev}

        return meet

    def vul_gemist(self, now: float, reeksen: dict[str, list]) -> list[dict[str, Any]]:
        """Put the quarters of the gap in the book, from the history of Home Assistant (series with None where a value was not known). Only quarters after the last one in the book: nothing measured is
        replaced and nothing counts twice. A quarter with too much time unknown stays empty. Returns the rows that were added."""
        gap = self.gemist
        if gap is None or self.spec is None:
            return []
        ids = self.gemist_ids()
        if not ids["net"] or not reeksen.get(ids["net"]) or any(not (e["power"] or e.get("laad")) for e in ids["eenheden"] if e["key"] not in self.pauze):
            return []
        meet = self._gemist_meter(ids, reeksen)
        soc = {e["key"]: reeksen.get(e["soc"] or "", []) for e in ids["eenheden"] if e["key"] not in self.pauze}
        rows: list[dict[str, Any]] = []
        while gap["van"] < gap["tot"] and gap["van"] + QUARTER <= now:
            t = gap["van"]
            wacht = self.gemist_rij.get(t)
            if wacht is not None and all(peak.quarter_average(wacht[0][n]) is not None for n in ("net", "sol", "use", "bat")):
                q, fz = wacht  # measured well enough after all
            else:
                q, fz = geschiedenis.kwartier_uit_reeksen(t, meet), ((wacht[1] if wacht else None) or gap["besluiten"].get(t))
                q["aan"] = True
                if any(peak.quarter_average(q[n]) is None for n in ("net", "sol", "use", "bat")):
                    if now < max(t + QUARTER, gap["sinds"]) + GEMIST_WACHT_S:  # the recorder may not have written it yet: look again later; after that it does not come
                        break
                    q = None
                else:
                    for moment in (t, t + QUARTER):
                        niveau = geschiedenis._niveau(soc, ids["cap"], moment)
                        if niveau is not None:
                            self._lvl.setdefault(moment, niveau)
                            self._ulvl.setdefault(moment, {k: float(geschiedenis.waarde(x, moment, None)) * ids["cap"][k] / 100 for k, x in soc.items()})
            self.gemist_rij.pop(t, None)
            gap["van"] = t + QUARTER
            if q is not None:
                row = self._boek(q, fz)
                if row is not None:
                    rows.append(row)
        if gap["van"] >= gap["tot"]:
            rows += self._gemist_sluiten()
        return rows

    def _boek(self, q: dict[str, Any], frozen: dict[str, Any] | None) -> dict[str, Any] | None:
        """Settle a quarter later than its own moment, with the decision that belonged to it; the decision of the running quarter stays."""
        t = int(q["start"])
        if self.shadow.last_t is not None and t <= self.shadow.last_t:
            return None  # already in the book
        nu = self.shadow.frozen
        self.shadow.frozen = frozen
        try:
            return self._settle(q)
        finally:
            self.shadow.frozen = nu if nu is not None and int(nu["t"]) > t else None

    def _gemist_sluiten(self) -> list[dict[str, Any]]:
        """The gap is done with: what was measured and waited goes into the book."""
        self.gemist = None
        rij, self.gemist_rij = self.gemist_rij, {}
        rows = [self._boek(q, fz) for _, (q, fz) in sorted(rij.items())]
        return [r for r in rows if r is not None]

    def _netkant_w(self, key: str, power_w: float | None, ac_w: float | None, zon_w: float = 0.0) -> float | None:
        """One battery at the grid side of its inverter (``live.netkant``), with the ratio Pro learned (``_verlies``). ``zon_w``: what its own solar panels give; that goes into the cells
        without passing the inverter, so only the rest comes from (or goes to) the house. The sum stays "battery power at the grid side" = what the house gives plus that solar power."""
        if power_w is None:
            return None
        rest = power_w - zon_w
        return live.netkant(rest, ac_w, lambda: self._verlies(key, rest, 0.0)) + zon_w

    def _bat_netkant(self, r: Any, bat: float | None, pv: dict[str, tuple[float | None, bool]] | None = None) -> float | None:
        """All batteries together at the grid side; only for the house use and the flows, never for the control or the money."""
        if bat is None:
            return None
        ids = {u.key: self.ac_map.get(u.power) for u in getattr(self.adapter, "units", ())}
        zon = {k: w or 0.0 for k, (w, telt) in (pv or {}).items() if telt}
        return bat + sum(self._netkant_w(u.key, u.power_w, battery._watts(self.state, ids.get(u.key), self.attrs), zon.get(u.key, 0.0)) - u.power_w for u in r.units if u.power_w is not None)

    def _herstel_netkant(self) -> bool:
        """Once: take the inverter loss out of the house use of the stored quarters (35 days) with the learned ratio, and build the house profile again from them.
        The quarters only hold the battery side of all batteries together: the ratios of the batteries are averaged. While no ratio within the limits is known, nothing happens and it is tried again
        after the next quarter. The money comparison is not changed. True when there is something new to save."""
        st = self.netkant
        units = getattr(self.adapter, "units", ())
        if st.get("klaar") or "tot" not in st:
            return False
        oud = [row for rows in self.shadow.days.values() for row in rows if row["t"] + QUARTER <= st["tot"] and row.get("use") is not None]
        if not oud or self.sources.ems_value("huis") is not None:  # nothing from before left, or the house use comes from the shared unit: there is nothing of Pro's own to correct
            st["klaar"] = True
            return True
        if not units:
            return False
        anders = []
        for row in oud:
            bat = float(row.get("bat") or 0.0)
            w = bat * 3600 / QUARTER * 1000  # the mean power of the quarter, all batteries together
            if abs(w) < live.IDLE_W:
                continue
            goed = [x for x in (self._verlies(u.key, w / len(units), 0.0) for u in units) if live.net_bruikbaar(w > 0, x)]
            if goed:
                anders.append((row, round(max(float(row["use"]) + bat - bat / (sum(goed) / len(goed)), 0.0), 4)))
        if not anders:
            return False
        for row, use in anders:
            row["use"] = use
        st["klaar"] = True
        self._piek_nodig = None
        res = self.herbouw_profiel(set())
        _LOGGER.info("Batterijplan Pro: inverter loss taken out of the house use of %s stored quarters; house profile built again: %s", len(anders), res["gelukt"])
        return True

    def _zon_stap(self, now: float) -> str:
        """Step the solar measurement: day or night at this place (without a place: by the forecast) and the forecast for now."""
        kw = inputs.solar_kw_at(self.pv_kw, int(now))
        dag = sunlight.is_day(now, *self.location, self.tz) if self.location else None
        if dag is None:
            dag = not (self.pv_kw and kw < zonwacht.NACHT_KW)
        # the peak power is now asked in every country, to show it: only in Germany (where the setting always was) it also bounds the measurement, so filling it in changes nothing in the control elsewhere
        return self.sources.zon_stap(now, dag, kw, _f(self.pro.get(C.CONF_SOLAR_KWP), 0.0) if self.country == "de" else 0.0)

    def _ev_house_limit(self, now: float, net: float | None, bat: float | None) -> float | None:
        """While the car charges and the user chose "house from the battery": how much may be discharged so that nothing goes into the car. None (discharge nothing) unless the car's
        power of this moment is known and really that of a charging car: an unknown, silent or lagging charger meter would let the battery feed the car."""
        if not self.ev.active:
            self._ev_since = None
        elif self._ev_since is None:
            self._ev_since = now
        ev_raw = self.sources.power("laadpaal")
        ev, _bron, onbekend, afwijkt = self._ev_power(ev_raw, self.sources.ems_session())
        if (not self.ev.active or self.pro.get(C.CONF_EV_HOUSE) != "huis" or net is None or bat is None or ev_raw is None or onbekend or afwijkt
                or ev < _f(self.pro.get(CONF_EV_OFF_W), 500.0)):
            self._ev_huis = []
            return None
        if now - self._ev_since < C.EV_HOUSE_START_S:
            return None
        huis = net - bat - ev  # house use less solar, without the car
        self._ev_huis = [x for x in self._ev_huis if 0 <= now - x[0] <= C.EV_HOUSE_VAST_S] + [(now, huis)]
        return max(0.0, min(w for _, w in self._ev_huis) - C.EV_HOUSE_MARGE_W)

    # ---- the experiment "Auto uit thuisbatterij" really steers: experiment on and Pro on Steer = ``sturen``, else ``kijken``
    def _auto_bekend(self, now: float, has_ev: bool, gemeten: bool) -> None:
        """(1.1.2) Is there a car? A charger or EV-Control Pro makes it True at once. It becomes False only after AUTO_WEG_S of successful measurements (the grid meter answers) without any car: a start or a short gap
        of a source never makes the car button and the shared value flicker. Later a charger or EV-Control Pro appears: True again, everything shows by itself."""
        if has_ev:
            self.heeft_auto, self._geen_auto_sinds = True, None
        elif gemeten:
            if self._geen_auto_sinds is None:
                self._geen_auto_sinds = now
            elif now - self._geen_auto_sinds >= C.AUTO_WEG_S:
                self.heeft_auto = False
        else:
            self._geen_auto_sinds = None  # a failed measurement does not count

    def zonder_auto(self) -> bool:
        """(1.1.2) Sure that there is no car: nothing for the car is calculated, shown or shared."""
        return self.heeft_auto is False

    def auto_stand(self) -> tuple[str, str]:
        """(``sturen`` | ``kijken``, why not): the experiment switch is on and Pro steers (not Shadow) means ``sturen``."""
        if not self.pro.get(C.CONF_EXP_AUTO, False):  # (21-12-2026, 1.2) an experiment is off until the user switches it on
            return "kijken", "experiment_uit"
        if not self._stuurt:
            return "kijken", "schaduw"
        return "sturen", ""

    def vrijgave_view(self) -> dict[str, Any]:
        """The release with the live ``stand`` (the plan calculates it, the mode of Pro decides it), and while it steers what the car took and what is left."""
        if not self.vrijgave:
            return {}
        stand, waarom = self.auto_stand()
        out = {**self.vrijgave, "stand": stand}
        if waarom:
            out["stand_reden"] = waarom
        t = self.actions.teller or {}
        if stand == "sturen" and t:
            out["teller"] = {"gebruikt_kwh": round(float(t.get("gebruikt_kwh") or 0.0), 3), "budget_kwh": round(float(t.get("budget_kwh") or 0.0), 3)}
        if stand == "sturen" and self._auto_info:
            out["auto"] = dict(self._auto_info)
        return out

    def _auto_bat_w(self, now: float, net: float | None, bat: float | None) -> float | None:
        """The most the batteries may discharge now (W) when the car takes part of it from the home battery, else None (the rule as before). Only while the experiment is on and Pro steers, at night
        (the off-peak hours of Pro), in a quarter that EV-Control Pro plans with source thuisbatterij and Pro releases itself, with both values usable (current, healthy, not older than 30 minutes). The limit is the
        house use now plus the released power of the quarter: the house always goes first, never more than the car takes, and it stops when the kWh of the quarter or of the night are used."""
        info: dict[str, Any] = {"bezig": False}
        self._auto_info = info
        if self.zonder_auto():  # (1.1.2) no car: nothing to decide
            self._auto_prev = (now, False)
            return None
        try:
            cap = self._auto_bat_w2(now, net, bat, info)
        except Exception:  # noqa: BLE001 - never the steering
            _LOGGER.exception("Batterijplan Pro: the car from the home battery could not be decided")
            cap = None
            info["reden_niet"] = "fout"
        info["bezig"] = cap is not None
        self._auto_prev = (now, cap is not None)
        return cap

    def _auto_bat_w2(self, now: float, net: float | None, bat: float | None, info: dict[str, Any]) -> float | None:
        zone = tijd.zone(self.tz)
        w0, w1 = vrijgave.venster(now, self.tz, self.nacht_uren(now))
        t = self.actions.teller
        k = t.get("kw") if isinstance(t, dict) else None
        if isinstance(k, dict) and now >= float(k.get("t0", 0)) + QUARTER:  # the quarter is over: one line in the log of actions with the kWh
            if float(k.get("aktief_s") or 0.0) > 0.0:
                hm = lambda x: datetime.fromtimestamp(x, zone).strftime("%H:%M")  # noqa: E731
                self.actions.add(now, "auto_batterij", "auto uit thuisbatterij", value=round(float(k.get("used") or 0.0), 2),
                                 why=f"{hm(k['t0'])}-{hm(k['t0'] + QUARTER)}: vrijgegeven {float(k.get('kwh') or 0.0):.2f} kWh, hoogstens {float(k.get('w') or 0.0):.0f} W", unit="kWh")
            t.pop("kw", None)
            k = None
        if t.get("venster") != w0:
            self.actions.teller = t = {"venster": int(w0), "gebruikt_kwh": 0.0, "budget_kwh": 0.0}
            k = None
        stand, waarom = self.auto_stand()
        ev_raw = self.sources.power("laadpaal")
        ev, _bron, onbekend, afwijkt = self._ev_power(ev_raw, self.sources.ems_session())
        meet = not (net is None or bat is None or ev_raw is None or onbekend or afwijkt or ev < _f(self.pro.get(CONF_EV_OFF_W), 500.0))
        huis = max(net - bat - ev, 0.0) if meet else None
        if huis is not None:
            self._auto_huis = [x for x in self._auto_huis if 0 <= now - x[0] <= C.EV_HOUSE_VAST_S] + [(now, huis)]
        else:
            self._auto_huis = []
        prev_t, prev_on = self._auto_prev
        if prev_on and huis is not None and bat is not None and isinstance(k, dict):  # what the car took from the battery in the step before (never more than the car draws)
            dt = min(max(now - prev_t, 0.0), 15.0)
            kwh = min(ev, max(-bat - huis, 0.0)) * dt / 3.6e6
            k["used"] = float(k.get("used") or 0.0) + kwh
            k["aktief_s"] = float(k.get("aktief_s") or 0.0) + dt
            t["gebruikt_kwh"] = float(t.get("gebruikt_kwh") or 0.0) + kwh
        if waarom:
            info["reden_niet"] = waarom
            return None
        if not (w0 <= now < w1):
            info["reden_niet"] = "buiten_venster"
            return None
        if not self.ev.active:
            info["reden_niet"] = "auto_laadt_niet"
            return None
        if huis is None:
            info["reden_niet"] = "geen_meting"
            return None
        vg = self.vrijgave or {}
        bij = ems_koppeling._iso_ts(vg.get("bijgewerkt"))
        if vg.get("reden") != "vrij" or not vg.get("per_kwartier"):
            info["reden_niet"] = "geen_vrijgave"
            return None
        if bij is None or now - bij > ems_koppeling.LAADPLAN_MAX_LEEFTIJD_S:
            info["reden_niet"] = "vrijgave_oud"
            return None
        if self.sources.ems_eigen_gezond is None or not self.sources.ems_eigen_gezond():
            info["reden_niet"] = "vrijgave_niet_gezond"
            return None
        lp = self.sources.ems_laadplan(now) if self.sources.ems_laadplan is not None else None
        if not lp or not lp.get("bruikbaar"):
            info["reden_niet"] = "laadplan_" + str((lp or {}).get("reden_niet") or "geen_laadplan")
            return None
        q0 = int(now // QUARTER * QUARTER)
        if not isinstance(k, dict) or k.get("t0") != q0:  # the first look at this quarter: the quarter is fixed now (what is released and what the car plans)
            row = next((r for r in vg["per_kwartier"] if isinstance(r, dict) and ems_koppeling._iso_ts(r.get("from")) == q0), None)
            plan = next((r for r in lp.get("kwartieren") or [] if int(r["t0"]) == q0), None)
            if row is None or plan is None:
                info["reden_niet"] = "geen_kwartier"
                return None
            t["kw"] = k = {"t0": q0, "kwh": round(min(float(row.get("kwh") or 0.0), plan["kw"] * QUARTER / 3600.0), 4), "w": round(min(float(row.get("w") or 0.0), plan["kw"] * 1000.0)), "used": 0.0, "aktief_s": 0.0}
            t["budget_kwh"] = max(float(t.get("budget_kwh") or 0.0), float(t.get("gebruikt_kwh") or 0.0) + float(vg.get("waarde") or 0.0))
        rest_q = float(k["kwh"]) - float(k.get("used") or 0.0)
        rest_n = float(t.get("budget_kwh") or 0.0) - float(t.get("gebruikt_kwh") or 0.0)
        info.update({"kwartier_kwh": k["kwh"], "kwartier_w": k["w"], "kwartier_gebruikt_kwh": round(float(k.get("used") or 0.0), 3), "nacht_rest_kwh": round(max(rest_n, 0.0), 3)})
        if rest_q <= 0.005 or rest_n <= 0.005 or float(k["w"]) <= 0.0:
            info["reden_niet"] = "op"
            return None
        mean = sum(w for _, w in self._auto_huis) / len(self._auto_huis)
        return mean + min(float(k["w"]), ev)  # never more than the car draws: nothing is fed in for it

    def _ev_update(self, now: float, power: float | None, has_sensor: bool) -> None:
        """Feed the "car charges" recogniser. Order of the sources: 1) the on/off sensor of the car (binary_sensor, input_boolean or switch, on = charges, no delay),
        2) EV-Control Pro's charging session (when the suite publishes it), 3) Pro's own recognition from the charger power (limits and delays are Pro's own settings, applied at once).
        A source without a usable state (none chosen, unknown, unavailable) hands over to the next one."""
        x = self.pro
        rule_on = bool(x.get(CONF_RULE_EV, True))
        self.ev_switch_lost = False
        if rule_on:
            sw = self.sources.ev_switch()
            if sw is not None:
                self.ev.reset()
                self.ev.active, self.ev.toestand, self.ev_bron = sw, "aan" if sw else "uit", "schakelaar"
                return
            self.ev_switch_lost = bool(self.sources.ev_switch_id())  # chosen, but no usable state now: shown in the sensor settings
            sess = self.sources.ems_session()  # EV-Control Pro's charging session (when the suite publishes it): used before Pro's own recognition
            if sess is not None:
                self.ev.reset()
                self.ev.active, self.ev.toestand, self.ev_bron = sess, "aan" if sess else "uit", "ems"
                return
        self.ev_bron = "eigen"
        self.ev.update(now, power, has_sensor, rule_on, _f(x.get(CONF_EV_ON_W), 1000.0), _f(x.get(CONF_EV_ON_S), 60.0),
                       _f(x.get(CONF_EV_OFF_W), 500.0), _f(x.get(CONF_EV_OFF_MIN), 3.0) * 60.0)

    def _ev_power(self, ev_raw: float | None, sess: bool | None) -> tuple[float, str | None, bool, bool]:
        """The power of the car (W) of THIS moment, where it comes from, whether it is unknown, and whether the charger meter disagreed.
        EV-Control Pro (``ems.ev.laadt``, via the EMS) goes before the charger meter: ``nee`` is 0 W whatever a slow meter still shows (such a meter can keep its last power for minutes after the car had
        stopped); ``ja`` takes the power of the charger meter; without EV-Control Pro's word the meter counts alone (a unit ``ems.ev.vermogen`` of the EMS is that meter already, see ``sources.read``).
        Returns (watts, ``ems`` | ``eigen`` | None, unknown, meter disagreed). Unknown (a car that charges but no power known) counts as 0 W and is shown as unknown, never as an old value."""
        if sess is False:
            return 0.0, "ems", False, ev_raw is not None and ev_raw >= 100.0
        if ev_raw is None:
            return 0.0, ("ems" if sess else None), bool(sess), False
        return max(ev_raw, 0.0), "eigen", False, False

    def ev_view(self) -> dict[str, Any]:
        """The state of the car rule for the panel: aan | uit | onbekend | geen_sensor | schakelaar_uit, with the charger power and the source in use (schakelaar | ems | eigen)."""
        li = self.last_in
        w = li.get("ev") if li.get("has_ev") and not li.get("ev_onbekend") else None
        return {"toestand": self.ev.toestand, "actief": self.ev.active, "w": w, "bron": self.ev_bron, "bron_w": li.get("ev_bron"), "afwijkt": bool(li.get("ev_afwijkt"))}

    def fase_view(self, now: float, lang: str = "nl") -> dict[str, Any]:
        """Phases, main fuse and whether the guard holds back now (read-only sensor)."""
        self.fase.instellen(self.pro)
        res = self.fase.overzicht(now, lang)
        if not self._stuurt:
            res["ontlast"] = []
        res["ontlast"] = [{**x, "namen": [self.unit_naam(k, lang) for k in x["eenheden"]]} for x in res["ontlast"]]
        for x in res["ontlast"]:
            tekst = {"nl": ("Fase {f} ontlast door {n}", "Fase {f} dreigt te vol: {n} stopt"), "en": ("Phase {f} relieved by {n}", "Phase {f} close to its limit: {n} stops"),
                     "de": ("Phase {f} entlastet durch {n}", "Phase {f} fast am Limit: {n} stoppt")}.get(lang) or ("Phase {f} relieved by {n}", "Phase {f} close to its limit: {n} stops")
            x["tekst"] = tekst[1 if x["soort"] == "gestopt" else 0].format(f=x["fase"], n=", ".join(x["namen"]))
            res["state"] += " · " + x["tekst"]
        return res

    def unit_naam(self, key: str, lang: str = "nl") -> str:
        u = next((u for u in getattr(self.adapter, "units", ()) if u.key == key), None)
        return (u.name if u is not None else "") or f"{ {'nl': 'Batterij', 'de': 'Batterie'}.get(lang, 'Battery')} {key[2:]}"

    def fase_tekst(self, key: str, lang: str = "nl") -> str:
        """The phase of one battery and where it comes from, for its row in the battery pop-up."""
        i = {"nl": 0, "de": 2}.get(lang, 1)
        if self.fasetest.unit == key:
            return ("test loopt", "test running", "Test läuft")[i]
        self.fase.instellen(self.pro)
        p, bron = self.fase.herkomst(key)
        if p is None:
            n = self.fasetest.pogingen.get(key, 0)
            zoekt = self._stuurt and len(self.fase.sensoren) == 3 and bool(self.pro.get(STEER_UNIT_KEYS.get(key, ""), False))
            tekst = (("Weet niet, Pro zoekt de fase", "Not known, Pro is looking for the phase", "Unbekannt, Pro sucht die Phase") if zoekt else ("Weet niet", "Not known", "Unbekannt"))[i]
            if n:
                return f"{tekst} ({n} {('poging' if n == 1 else 'pogingen', 'try' if n == 1 else 'tries', 'Versuch' if n == 1 else 'Versuche')[i]}, {('nog geen uitslag', 'no result yet', 'noch kein Ergebnis')[i]})"
            return f"{tekst} ({('nog niet bepaald', 'not determined yet', 'noch nicht bestimmt')[i]})"
        waar = {"gekozen": ("zelf gekozen", "your choice", "selbst gewählt"), "test": ("gevonden door test", "found by test", "durch Test gefunden"), "ingesteld": ("al ingesteld", "already set", "bereits eingestellt")}[bron][i]
        return f"{('Fase', 'Phase', 'Phase')[i]} {p} ({waar})"

    def _fasetest_beurt(self, now: float, steering: bool) -> None:
        """The test step that finds the phase of a battery (fasetest.py): only while Pro steers, one battery at a time, in a quiet house. Every doubt leaves the phase unknown."""
        ft, r = self.fasetest, self.reading
        self.fase.instellen(self.pro)
        units = {u.key: u for u in (r.units if r is not None else [])}
        for k in [k for k, v in self.fase.test.items() if k in units and v["apparaat"] != getattr(self._adapter_unit(k), "device_id", "")]:
            del self.fase.test[k]  # another battery in this place: find out again
        net = self.sources.power("net")
        rustig = self._huis_rustig = ft.rustig(now, None if net is None or r is None or r.power_w is None else net - r.power_w)
        fasen = self.fase.metingen(self.state, self.attrs)
        grens = self.fase.zekering_a * fasegrens.VOLT * fasegrens.DREIGT
        dag = datetime.fromtimestamp(now, tijd.zone(self.tz)).strftime("%Y-%m-%d")
        stop = (not steering or self._ronde_nu() is not None and self._ronde_meer() or bool(self.uitval_nu) or bool(self.ev.active) or self.ev.toestand == "onbekend" or bool(self.fase.ontlast) or len(fasen) != 3
                or any(abs(w) > grens for w in fasen.values()))
        key = ft.unit
        if key is not None:
            u = units.get(key)
            plan = self._fasetest_plan(key)
            if ft.plan is None:  # the first step after the start
                ft.plan = plan
            elif plan[0] != ft.plan[0] or plan[1].keys() != ft.plan[1].keys() or any(a != ft.plan[1][k][0] or abs(w - ft.plan[1][k][1]) > fasetest.ONRUSTIG_W for k, (a, w) in plan[1].items()):
                ft.afbreken(now, telt=False)
                self.actions.add(now, "fasetest", "fasetest afgebroken", why="het plan schakelde om; telt niet als poging", unit=key)
                return
            if stop or u is None or u.power_w is None or key in self._uit or key in self._stil:
                ft.afbreken(now)
                self.actions.add(now, "fasetest", "fasetest afgebroken", why="het moment was niet rustig of veilig meer", unit=key)
                return
            ft.meet(now, fasen, u.power_w)
            res = ft.klaar(now)
            if res is not None:
                _k, fase, waarom = res
                if fase:
                    self.fase.test[key] = {"fase": fase, "tijd": now, "apparaat": getattr(self._adapter_unit(key), "device_id", ""), "meting": ft.meting}
                    self.actions.add(now, "fasetest", f"fase {fase} gevonden", why=ft.meting, unit=key)
                else:
                    self.actions.add(now, "fasetest", "geen uitslag", why=f"{waarom}. {ft.meting}".strip(), unit=key)
            return
        i = self.intent
        pt = self.quarter_point(now) or {}
        if (stop or not rustig or self.zelf.unit is not None or not fasetest.past_in_kwartier(now) or not self.nom_meter() or self.fase.keuze_fasen == "1" or i is None or i.mode not in ("zelfverbruik", "stand_by")
                or {"afnamegrens", "exportgrens", "proefstap"} & set(i.reasons) or any(self.nr.proef_voor_executor(now))
                or any(pt.get(x) is not None and float(pt[x]) < 0 for x in ("buy", "sell"))
                or not (self.pro.get(CONF_RULE_CHARGE, True) and self.pro.get(CONF_RULE_DISCHARGE, True))
                or max(fasen.values()) + fasetest.STAP_W > grens or min(fasen.values()) - fasetest.STAP_W < -grens):
            return
        for k in sorted(units):
            u = units[k]
            if (self._gestuurd(k) and k not in self._uit and k not in self._stil and self.fase.herkomst(k)[1] == "" and not (self.exts().get(k) and self.exts()[k].ctl.get("ctl_setpoint_l2_w"))  # (a battery spread over the phases has no one phase)
                    
                    and u.power_w is not None and u.soc is not None and max(u.cutoff, fasetest.SOC_LO) <= u.soc <= min(u.soc_max or 100.0, fasetest.SOC_HI)
                    and min(u.max_charge_w, u.max_discharge_w) >= fasetest.STAP_W and ft.mag(k, now, dag) and getattr(getattr(self._adapter_unit(k), "ext", None), "schrijfwijze", "") != "ocean"):
                ft.begin(k, now, dag)
                self.actions.add(now, "fasetest", "fasetest gestart", why=f"{fasetest.STAP_W:g} W meer laden en daarna ontladen, {fasetest.DUUR_S:g} s", unit=k)
                return

    def _fasetest_plan(self, key: str) -> tuple[str, dict[str, tuple[str, float]]]:
        """What Pro does besides the tested battery: the mode and the ask of the others."""
        i = self.intent
        return ("", {}) if i is None else (i.mode, {c.key: (c.action, float(c.power_w)) for c in i.units if c.key != key})

    # ---- a battery of a make that is new to Pro: one check before Pro steers it (zelfcontrole.py)
    def zelf_mag(self, key: str) -> bool:
        """The user lets Pro steer this battery (its switch is on and it is confirmed) and Pro can."""
        return bool(self.pro.get(STEER_UNIT_KEYS.get(key, ""), False)) and self.can_steer(key)

    def zelf_nodig(self, key: str) -> bool:
        """The profile asks for the check and this very device did not pass it yet: until then nothing but the check writes to it."""
        u = self._adapter_unit(key)
        return u is not None and profielen.zelfcontrole(u.ext) and (self.zelf.van(key, u.device_id) or {}).get("stand") != "goed"

    def zelf_terug(self, key: str) -> bool:
        """Pro wrote to this unit for a check that is over (also before a restart): it has to be handed back."""
        return key in self.zelf.open and key != self.zelf.unit

    def _dag(self, now: float) -> str:
        return datetime.fromtimestamp(now, tijd.zone(self.tz)).strftime("%Y-%m-%d")

    def _zelf_fasen(self, fasen: dict[int, float]) -> dict[int, float]:
        """The power per phase as far as it is known: of the grid meter, or its total on a connection with one phase."""
        net = self.sources.power("net")
        return fasen or ({1: net} if self.fase.keuze_fasen == "1" and net is not None else {})

    def _zelf_stop(self, key: str | None, now: float, steering: bool, fasen: dict[int, float]) -> str:
        """Why no check may run now ("" = it may). ``key``: the unit of the running check."""
        grens = self.fase.zekering_a * fasegrens.VOLT * fasegrens.DREIGT
        if not steering:
            return "Pro stopte met sturen"
        if self._ronde_nu() is not None and self._ronde_meer() and self._gestuurd(self.maint_key):
            return "een andere batterij heeft een onderhoudsbeurt"
        if self.uitval_nu:
            return "stroomuitval"
        if self.ev.active or self.ev.toestand == "onbekend":
            return "de auto laadt"
        if self.fase.ontlast or any(abs(w) > grens for w in fasen.values()):
            return "te weinig ruimte op de fase"
        if key is None:
            return ""
        if key in self.wacht:
            return "je leverancier stuurt deze batterij"
        u = next((x for x in (self.reading.units if self.reading is not None else []) if x.key == key), None)
        if not self.zelf_mag(key):
            return "Pro mag deze batterij niet meer sturen"
        if u is None or u.power_w is None or key in self._uit or key in self._stil or key in self.zelf_weg:
            return "de batterij antwoordt niet"
        return ""

    def _zelf_beurt(self, now: float, steering: bool) -> None:
        """One control step of the check. Without a battery that asks for it nothing happens here at all."""
        z, r = self.zelf, self.reading
        nodig = [u.key for u in (r.units if r is not None else []) if self.zelf_nodig(u.key)]
        if z.unit is None and not nodig:
            return
        units = {u.key: u for u in (r.units if r is not None else [])}
        fasen = self.fase.metingen(self.state, self.attrs)
        stop = self._zelf_stop(z.unit, now, steering, self._zelf_fasen(fasen))
        if z.unit is not None:
            self._zelf_stap(now, stop, fasen, units.get(z.unit))
            return
        i, pt = self.intent, self.quarter_point(now) or {}
        if (stop or not self._huis_rustig or self.fasetest.unit is not None or i is None or {"afnamegrens", "exportgrens", "proefstap"} & set(i.reasons) or any(self.nr.proef_voor_executor(now))
                or any(pt.get(x) is not None and float(pt[x]) < 0 for x in ("buy", "sell"))):
            return
        grens = self.fase.zekering_a * fasegrens.VOLT * fasegrens.DREIGT
        dag, per_fase = self._dag(now), self._zelf_fasen(fasen).values()
        for k in sorted(nodig):
            u, au = units[k], self._adapter_unit(k)
            if z.van(k, au.device_id) is not None or not self.zelf_mag(k) or not z.mag(k, now, dag) or k in self._uit or k in self._stil or k in self.zelf_weg or k in self.wacht or u.power_w is None or u.soc is None:
                continue
            stap = min(zelfcontrole.STAP_W, u.max_charge_w, u.max_discharge_w)
            traag = profielen.uitlezen_s(au.ext)
            duur = zelfcontrole.tijden(traag)[0] * (len(zelfcontrole.STAPPEN) + 2)  # with the measurement right after it
            if (stap < zelfcontrole.STAP_MIN_W or not max(u.cutoff, zelfcontrole.SOC_LO) <= u.soc <= min(u.soc_max or 100.0, zelfcontrole.SOC_HI)
                    or now % fasetest.KWARTIER_S + duur + fasetest.MARGE_S > fasetest.KWARTIER_S
                    or per_fase and (max(per_fase) + stap > grens or min(per_fase) - stap < -grens)):
                continue
            z.begin(k, now, dag, stap, traag, len(fasen) == 3 and not self.wacht and self.fase.keuze_fasen != "1" and self.fase.herkomst(k)[1] == "")
            self.actions.add(now, "zelfcontrole", "zelfcontrole gestart", why=f"{stap:g} W laden en daarna ontladen, {z.duur_s():g} s", unit=k)
            return

    def _zelf_stap(self, now: float, stop: str, fasen: dict[int, float], u: Any) -> None:
        z, key = self.zelf, self.zelf.unit
        if stop:
            z.afbreken(now, telt=False)
            self.actions.add(now, "zelfcontrole", "zelfcontrole afgebroken", why=f"{stop}; telt niet als poging", unit=key)
            return
        if z.fase_mee and self.wacht:
            z.fase_mee = False
        if z.fase_mee:  # the others changed what they do: the phase cannot be told any more, the check itself can
            plan = self._fasetest_plan(key)
            if z.plan is None:
                z.plan = plan
            elif len(fasen) != 3 or plan[0] != z.plan[0] or plan[1].keys() != z.plan[1].keys() or any(a != z.plan[1][k][0] or abs(w - z.plan[1][k][1]) > fasetest.ONRUSTIG_W for k, (a, w) in plan[1].items()):
                z.fase_mee = False
        res = z.stap(now, fasen, u.power_w)
        if res is None:
            return
        stand, code = res
        if z.soort == zelfcontrole.METEN:
            paar = z.einde[2][0] if stand == "gemeten" and z.einde[2] else None
            w = self.eigengrens.actief(key, self._apparaat(self._adapter_unit(key)), -float(paar[0]), eigengrens.zonder_verlies(-float(paar[1]), self._verlies(key, float(paar[1]), 0.0)), now) if paar else None
            self.actions.add(now, "zelfcontrole", "ingesteld vermogen gemeten" if paar else "ingesteld vermogen niet gemeten", why=f"{z.einde[1]}; {f'grens {w:g} W' if w else 'geen lagere grens'}" if paar else code or "geen meting", unit=key)
            self._eigengrens_gewijzigd(now, noteer=False)
            if stand == "gemeten":
                z.los([key])
            return
        apparaat, meting = getattr(self._adapter_unit(key), "device_id", ""), z.einde[1]
        if stand == "onduidelijk":
            self.actions.add(now, "zelfcontrole", "zelfcontrole zonder uitslag", why=f"{code}. {meting}", unit=key)
            return
        z.bewaar(key, apparaat, stand, code, now)
        if stand == "fout":
            self.actions.add(now, "zelfcontrole", "zelfcontrole niet goed", why=f"{code}. {meting}", unit=key)
            return
        self.actions.add(now, "zelfcontrole", "zelfcontrole goed", why=meting, unit=key)
        fase, _waarom = z.fase()
        if fase:
            self.fase.test[key] = {"fase": fase, "tijd": now, "apparaat": apparaat, "meting": meting}
            self.actions.add(now, "fasetest", f"fase {fase} gevonden", why=meting, unit=key)
        if self._meet_mag(now, u, fasen):  # (deel B) right after it: the power that is set in it
            z.meten(key, now, -float(u.max_discharge_w))
            return
        z.los([key])  # Pro steers it from this step on

    # ---- the power that is set in the battery itself (eigengrens.py)
    @staticmethod
    def _apparaat(u: Any) -> str:
        return "" if u is None else str(getattr(u, "device_id", "") or u.key)

    def _meet_mag(self, now: float, u: Any, fasen: dict[int, float]) -> bool:
        """May Pro ask this new battery its highest power for a moment? Only when nothing says that power, feeding in is on and allowed now, and it does no harm. Never above what the user set (``max_discharge_w``)."""
        per_fase = self._zelf_fasen(fasen).values()
        grens = self.fase.zekering_a * fasegrens.VOLT * fasegrens.DREIGT
        return ("max_ontladen_w" in u.zonder_meting and bool(self.pro.get(CONF_RULE_FEED_IN, True)) and self._ronde_verkoop() and self.feed_limit_w() is None and u.soc is not None
                and max(u.cutoff, eigengrens.SOC_LO) <= u.soc <= eigengrens.SOC_HI and powerlearn.temp_band(u.temp_c) != "koud" and u.max_discharge_w > self.zelf.stap_w
                and not (per_fase and min(per_fase) - u.max_discharge_w < -grens))

    def _eigengrens_gewijzigd(self, now: float, noteer: bool = True) -> None:
        """A limit became known or changed: what was learned while the battery stood against it goes, and the log says it."""
        for key, ri, was, w in self.eigengrens.veranderd:
            self.power.grens_anders(key, powerlearn.CHARGE if ri == eigengrens.LADEN else powerlearn.DISCHARGE, was, w)
            if noteer:
                self.actions.add(now, "vermogen", "ingesteld vermogen gemeten", why=f"{'laden' if ri == eigengrens.LADEN else 'ontladen'}: {f'{w:g} W' if w else 'geen lagere grens meer'}; gemeten in gewoon gebruik; was {f'{was:g} W' if was else 'niet gemeten'}", unit=key)
        self.eigengrens.veranderd = []

    def _eigengrens_leer(self, now: float, rows: list[dict[str, Any]], regulating: bool, grid: float | None, target: float, steering: bool) -> None:
        """Learn it in ordinary use, from the same rows as ``wear.Edges``."""
        meer = 0.0 if not regulating or grid is None else float(grid) - target
        units, uit = {u.key: u for u in self.reading.units}, []
        for x in rows if steering else []:
            u, a = units[x["key"]], float(x["asked_w"])
            au = self._adapter_unit(u.key)
            if not a or au is None or u.key in self._uit or u.key in self._stil or self.zelf_nodig(u.key) or u.key in self.zelf.open:
                continue
            ri = "max_laden_w" if a > 0 else "max_ontladen_w"
            uit.append({"key": u.key, "apparaat": self._apparaat(au), "asked_w": a, "measured_w": u.asked_power_w, "verhouding": x["ratio"], "cap_w": self.edges.cap(u.key, a > 0), "top_w": u.zonder_meting.get(ri, 0.0), "soc": u.soc,
                        "koud": powerlearn.temp_band(u.temp_c) == "koud", "uitlezen_s": profielen.uitlezen_s(au.ext), "meer_w": -meer if a > 0 else meer, "mag": {k[4:]: True for k in u.zonder_meting}})
        self.eigengrens.leer(now, self._dag(now), uit)
        self.eigengrens.opruimen(self._dag(now - eigengrens.VERGEET_DAGEN * 86400.0))
        if self.eigengrens.veranderd:
            self._eigengrens_gewijzigd(now)

    def gemeten_view(self, key: str) -> dict[str, float]:
        """The measured power that is really the limit of this battery now, for the card and the report."""
        u = next((x for x in (self.reading.units if self.reading is not None else []) if x.key == key), None)
        g = self.eigengrens.van(key, self._apparaat(self._adapter_unit(key)))
        return {k: w for k, w in g.items() if u is not None and w < u.zonder_meting.get(f"max_{k}", 0.0)}

    def zelf_view(self, key: str) -> dict[str, Any] | None:
        """What the card shows of the check: {"stand", "code"}; None = this battery has no check, or Pro does not steer it."""
        u = self._adapter_unit(key)
        if u is None or not profielen.zelfcontrole(u.ext):
            return None
        uit = self.zelf.van(key, u.device_id)
        if uit is not None:
            return {"stand": uit["stand"], "code": uit["code"], **({"blokken": uit["blokken"]} if uit["stand"] == "fout" else {})}
        if self.zelf.unit == key:
            return {"stand": "bezig", "code": ""}
        if not self.confirmed(key):
            return {"stand": "straks", "code": ""}
        if not self._stuurt or not self.zelf_mag(key):
            return None
        n = self.zelf.beurten(key, self._dag(time.time()))
        return {"stand": "morgen" if n >= zelfcontrole.MAX_PER_DAG else "opnieuw" if n or key in self.zelf.wacht else "wacht", "code": ""}

    def _adapter_unit(self, key: str) -> Any:
        return next((u for u in getattr(self.adapter, "units", ()) if u.key == key), None)

    def ev_source_view(self, lang: str = "nl") -> dict[str, Any]:
        """Which source Pro uses for "the car charges" now, as one short line for the sensor settings (NL / EN / DE). Shows only."""
        i = {"nl": 0, "en": 1, "de": 2}.get(lang, 1)
        sw = self.sources.ev_switch_id()
        if not self.ev_rule_on():
            txt = ("De regel Auto laadt staat uit", "The rule Car charges is off", "Die Regel Auto lädt ist aus")[i]
        elif self.ev_bron == "schakelaar":
            txt = (f"Aan/uit-sensor {sw}", f"On/off sensor {sw}", f"Ein/Aus-Sensor {sw}")[i]
        elif self.ev_bron == "ems":
            txt = ("Laadsessie van EV-Control Pro", "Charging session of EV-Control Pro", "Ladesitzung von EV-Control Pro")[i]
            if self.ev_switch_lost:
                txt += (f" (aan/uit-sensor {sw} niet beschikbaar)", f" (on/off sensor {sw} not available)", f" (Ein/Aus-Sensor {sw} nicht verfügbar)")[i]
        elif self.ev.toestand == "geen_sensor" and self.ev_switch_lost:
            txt = (f"Aan/uit-sensor {sw} niet beschikbaar en geen andere bron", f"On/off sensor {sw} not available and no other source", f"Ein/Aus-Sensor {sw} nicht verfügbar und keine andere Quelle")[i]
        elif self.ev.toestand == "geen_sensor":
            txt = ("Geen bron gekozen: kies een aan/uit-sensor of de laadpaalsensor", "No source chosen: choose an on/off sensor or the charger sensor", "Keine Quelle gewählt: wähle einen Ein/Aus-Sensor oder den Ladestationssensor")[i]
        else:
            txt = ("Vermogen van de laadpaal", "Power of the charger", "Leistung der Ladestation")[i]
            if self.ev_switch_lost:
                txt += (f" (aan/uit-sensor {sw} niet beschikbaar)", f" (on/off sensor {sw} not available)", f" (Ein/Aus-Sensor {sw} nicht verfügbar)")[i]
        return {"state": txt, "bron": self.ev_bron, "sensor": sw or None, "actief": self.ev.active, "toestand": self.ev.toestand}

    def ev_rule_on(self) -> bool:
        return bool(self.pro.get(CONF_RULE_EV, True))

    def _settle(self, q: dict[str, Any]) -> dict[str, Any] | None:
        """Value a finished quarter, then count what went to the grid in it (after the pricing: the limits in kWh count what was fed in BEFORE this quarter)."""
        try:
            return self._settle_quarter(q)
        finally:
            net = self.peak.channel_kwh(q, "net")
            if net is not None:
                day = datetime.fromtimestamp(int(q["start"]), tijd.zone(self.tz)).date().isoformat()
                self.export.add(day, max(-net, 0.0))
                self.export.add_import(day, max(net, 0.0))  # saldering: what was taken from the grid (24-11-2026)

    def _settle_quarter(self, q: dict[str, Any]) -> dict[str, Any] | None:
        t = int(q["start"])
        if self.flanders and not q.get("aan"):  # a quarter from the history is not a measured peak
            avg = self.peak.channel_avg(q, "net")
            if avg is not None:
                self.peaks.record(t, max(avg, 0.0), tijd.zone(self.tz))
        kwh = {n: self.peak.channel_kwh(q, n) for n in ("net", "sol", "use", "bat")}
        ev_kwh = self.peak.channel_kwh(q, "ev") or 0.0  # no charger, or not measured in this quarter: 0
        if self.spec is None or any(v is None for v in kwh.values()):
            self._drop_frozen(t)
            return None
        model = self.price_model()
        raw = prices.own_fill(model, {k: v for k, v in self.raw.items() if k == t}).get(t)
        if model.contract == prices.CONTRACT_DYNAMIC and raw is None and not (model.own_buy and model.own_sell and t in model.own_buy and t in model.own_sell):
            self._drop_frozen(t)  # a dynamic quarter without a known price cannot be valued
            return None
        buy, sell, sell_sol = prices.prices_split(model, t, raw, solar=kwh["sol"] > 0)
        try:  # only for the explanation: it may never touch the settling or the steering
            self._book_content(t, kwh, ev_kwh, buy, sell_sol)
        except Exception:  # noqa: BLE001
            _LOGGER.debug("Batterijplan Pro: the price of the content could not be booked", exc_info=True)
        self.shadow.stock_price = round(self.result.end_value, 4) if self.result is not None and self.result.ok and self.result.end_value > 0 else None  # value of the stored energy that Pro holds extra (only shown)
        row = self.shadow.settle({"t": t, "buy": buy, "sell": sell, "sell_sol": sell_sol, "use": kwh["use"], "solar": kwh["sol"], "net": kwh["net"],
                                  "bat": kwh["bat"], "ev": ev_kwh}, self.spec, self.tz, self._lvl.pop(t, None))
        if row is not None:
            try:  # (1.1.0) the solar forecast as it was when this quarter was over (kW), for the chart of today
                row["zv"] = round(float(self.pv_kw_ruw.get(t // 1800 * 1800, 0.0) or 0.0), 3) if self.pv_kw_ruw else None
            except (TypeError, ValueError):
                row["zv"] = None
        if row is not None and model.contract != prices.CONTRACT_DYNAMIC:
            row["ct"] = "vast"  # (25-11-2026) priced on a fixed contract: the capacity advice does not count this day
        if row is not None and q.get("aan"):
            row["aan"] = 1  # filled in from the history of Home Assistant, not measured by Pro
        return row

    def _book_content(self, t: int, kwh: dict[str, float], ev_kwh: float, buy: float, sell_sol: float) -> None:
        """What went into each battery in this quarter and at which price: the sun that was left over after the house (and the car) first, at the missed feed-in price; the rest from the grid."""
        self.content.keep({u.key for u in getattr(self.adapter, "units", ())})
        if self.content.sinds is None:
            self.content.sinds = float(t)
        start, end = self._ulvl.get(t), self._ulvl.get(t + QUARTER)
        if not start or not end:
            return
        charge = max(kwh["bat"], 0.0)
        sun = min(charge, max(kwh["sol"] - kwh["use"] - ev_kwh, 0.0))
        keys = [k for k in start if k in end]
        rise = {k: max(end[k] - start[k], 0.0) for k in keys}
        total = sum(rise.values())
        for k in keys:
            part = rise[k] / total if total > 0 else 1.0 / len(keys)
            self.content.book(k, start[k], end[k], (charge - sun) * part, buy, sun * part, sell_sol)

    def content_view(self) -> dict[str, Any] | None:
        """For the briefing: what the content cost on average and when the plan makes it earn most. While too little of the content has a known price: ct None and since when Pro counts."""
        try:
            v = self.content.view()
            r = self.result
            if v is None:
                if self.content.sinds is None:
                    self.content.sinds = time.time()
                return {"ct": None, "sinds": int(self.content.sinds)}
            v["moment"] = kostprijs.moment(r.points, time.time()) if r is not None and r.ok else None
            return v
        except Exception:  # noqa: BLE001
            _LOGGER.debug("Batterijplan Pro: the price of the content could not be read", exc_info=True)
            return None

    def mark_fixed_rows(self) -> int:
        """(25-11-2026) Once per start, while the contract is fixed: the settled rows from before the mark "ct" existed that carry exactly the prices of the fixed
        contract of now get the mark too (a dynamic quarter never has exactly these prices for both buying and selling). Returns the number of rows marked."""
        if self._fixed_marked:
            return 0
        self._fixed_marked = True
        model = self.price_model()
        if model.contract == prices.CONTRACT_DYNAMIC:
            return 0
        n = 0
        for rows in self.shadow.days.values():
            for r in rows:
                if "ct" in r:
                    continue
                buy, sell, _ss = prices.prices_split(model, int(r["t"]), self.raw.get(int(r["t"])), solar=float(r.get("sol") or 0.0) > 0)
                if round(buy, 5) == r.get("buy") and round(sell, 5) == r.get("sell"):
                    r["ct"] = "vast"
                    n += 1
        return n

    def _drop_frozen(self, t: int) -> None:
        """A quarter that cannot be compared also loses its frozen decision (never the decision of a different quarter)."""
        if self.shadow.frozen is not None and int(self.shadow.frozen["t"]) == t:
            self.shadow.frozen = None

    def learn(self, now: float) -> None:
        """Learn the house use of the quarter that just ended (local time minus 2 minutes, as the previous version does)."""
        v = self.avg.average(now)
        when = datetime.fromtimestamp(now, tijd.zone(self.tz)) - timedelta(minutes=2)
        if afwezig.weg(self.pro, when):
            afwezig.onthoud(self.weg_dagen, when)
            self.weg_profiel = self.consumption.update(self.weg_profiel, when, v if v is not None else -1)
        else:
            self.profile = self.consumption.update(self.profile, when, v if v is not None else -1)
        self.tune(now)
        self.actions.prune(now)  # a quiet day does not keep the lines of yesterday

    def herbouw_profiel(self, extra_weg: set[str] | None = None) -> dict[str, Any]:
        """Build the house profile again from the quarters Pro kept (``shadow.days``, the last 35 days), without the days away: the days given now (``extra_weg``) and the days
        that were already marked. The learning is played again in time order, so the result is the profile Pro would have had if those days had been marked in time. Only when enough remains
        (at least 20 hours with 8 quarters or more); else nothing changes. Returns what was done."""
        dagen = sorted(self.shadow.days)
        extra = set(extra_weg or ())
        oud = list(self.profile.uur)
        tz = tijd.zone(self.tz)
        nieuw = self.consumption.Profile()
        gebruikt = overgeslagen = 0
        for dag in dagen:
            if dag in extra or dag in self.weg_dagen or afwezig.dag_weg(self.pro, self.weg_dagen, dag):
                overgeslagen += 1
                continue
            gebruikt += 1
            for r in sorted(self.shadow.days[dag], key=lambda x: int(x["t"])):
                if r.get("use") is None:
                    continue
                nieuw = self.consumption.update(nieuw, datetime.fromtimestamp(int(r["t"]) + 60, tz), max(float(r["use"]) * 4000.0, 0.0))  # kWh of a quarter -> W
        genoeg = sum(1 for n in nieuw.n if n >= 8) >= 20
        if genoeg:
            self.weg_dagen |= extra
            self.profile = nieuw
        return {"gelukt": genoeg, "dagen_gebruikt": gebruikt, "dagen_overgeslagen": overgeslagen,
                "verschil_w": round(sum(abs((a or 0.0) - (b or 0.0)) for a, b in zip(oud, self.profile.uur)) / 24) if genoeg else 0}

    def seed_profile(self, attrs: dict[str, Any] | None) -> bool:
        """Once: take the learned hour profile of the previous version so the shadow does not start with a week of fallback use."""
        if not attrs or any(n > 0 for n in self.profile.n):
            return False
        p = self.consumption.Profile.from_dict({"uur": attrs.get("uur"), "n": attrs.get("n")})
        if not any(n > 0 for n in p.n):
            return False
        self.profile = p
        return True

    def quarter_point(self, now: float) -> dict[str, Any] | None:
        """The plan point Pro follows in the running quarter. The first plan point that exists for this quarter is kept until the quarter is over: a replan
        in the middle of a quarter (also the one 30 seconds before its end, which counts the dying quarter as a new one) only counts for the next quarters. Without a kept decision (the
        quarter has just begun, or Home Assistant restarted in the middle of it) Pro follows the plan for this quarter at once."""
        qs = int(now // QUARTER * QUARTER)
        if self._held is not None and self._held[0] == qs:
            return self._held[1]
        point = next((p for p in (self.result.points if self.result and self.result.ok else []) if p["t"] == qs), None)  # never a stale quarter
        self._held = None if point is None else (qs, point)
        return None if point is None else self._held[1]

    def freeze(self, now: float) -> bool:
        """At the start of a quarter: keep Pro's decision for it."""
        qs = int(now // QUARTER * QUARTER)
        first = self.quarter_point(now)
        if first is not None:  # what the plan expected the battery to hold at the end of this quarter: the next quarter compares it with the real level
            self._expected_levels[qs + QUARTER] = float(first["level"])
            for t in [t for t in self._expected_levels if t < qs - 4 * QUARTER]:
                del self._expected_levels[t]
        return self.shadow.freeze(first, qs)

    # ---- planning
    def update_own(self, side: str, entity: str, attrs: dict[str, Any] | None, now: float) -> None:
        """(1.0.1) Keep the prices of an own price sensor (``side``: "inkoop" or "teruglever"). No sensor chosen: nothing is used. A sensor that lists no prices ahead is not used (state "geen_vooruit"): Pro calculates as usual."""
        book = self.own_prices[side]
        if not entity:
            book.clear()
            self.own_state[side] = ""
            return
        if attrs is None:
            self.own_state[side] = "wacht" if not book else self.own_state[side]
            return
        got = prices.own_forward(attrs, now)
        if not got:
            book.clear()
            self.own_state[side] = "geen_vooruit"
            return
        book.update(got)
        for t in [t for t in book if t < now - KEEP_RAW_S]:
            del book[t]
        self.own_state[side] = "ok"

    def own_view(self) -> dict[str, Any]:
        """(1.0.1) Where the prices come from, for the briefing: per side "eigen" (the own sensor) or "pro" (Pro's own calculation), plus the sensors that are chosen but cannot be used."""
        st = self.own_state
        x = self.pro  # (GH-18) an all-in price source without mark-up and energy tax: the market price inside it cannot be worked out, so the feed-in price comes out too high
        leeg = (self.contract() == prices.CONTRACT_DYNAMIC and str(x.get(CONF_PRICE_BASIS) or "incl") == BASIS_ALL_IN and st["teruglever"] != "ok" and str(x.get(C.CONF_FEED_BASIS) or "") not in ("vast", "maandindex")  # those two do not use the market price
                and _f(x.get(CONF_STORAGE_FEE), 0.0) == 0 and self.energy_tax_now() == 0)
        return {"inkoop": "eigen" if st["inkoop"] == "ok" else "pro", "teruglever": "eigen" if st["teruglever"] == "ok" else "pro",
                "geen_vooruit": [k for k, v in st.items() if v == "geen_vooruit"], "all_in_leeg": leeg}

    def basis_van_bron(self, m: prices.PriceModel) -> str:
        """(1.1.2) Is the price Pro works with complete: an all-in source stays all-in, also when it is kept as "incl" (the zeros of tax and mark-up are then complete)."""
        return "all-in" if self.raw_bron == "all-in" else m.basis

    def update_raw(self, price_attrs: dict[str, Any], now: float, bron: str | None = None, alleen_leeg: bool = False) -> None:
        """Keep the price of every quarter the sensor lists (past prices never change). ``bron``: what the listed price contains when that is known ("all-in" for Zonneplan), converted to the basis of the
        price model. ``alleen_leeg``: a source Pro falls back on only fills the quarters Pro has no price for yet."""
        got = prices.nordpool_prices(price_attrs)
        if bron and got:
            got = prices.to_basis(got, bron, self.price_model())
        if alleen_leeg:
            got = {t: v for t, v in got.items() if t not in self.raw}
        self.raw.update(got)
        for t in [t for t in self.raw if t < now - KEEP_RAW_S]:
            del self.raw[t]

    def planning_spec(self) -> planner.BatterySpec | None:
        """The battery as the PLAN sees it: ``self.spec`` (the maximum powers the units are allowed) with, when the learning knows better, the power the units really deliver now (per level, at the
        temperature of now). Only the plan run gets this: the executor, the settling of the quarters, the capacity advice and the price difference advice keep working with ``self.spec``, and the units' own
        limits (``UnitReading``) are never lowered, so what is asked of a battery does not change."""
        sp, r = self.spec, self.plan_reading
        if sp is None or r is None or not r.ok:
            return sp
        return self._met_leerkrommen(sp, r.units)

    def _met_leerkrommen(self, sp: Any, units: list[Any]) -> Any:
        rows = [{"key": u.key, "soc": u.soc, "temp_c": u.temp_c, "cutoff": u.cutoff, "soc_max": u.soc_max} for u in units]
        cc = powerlearn.curve(self.power, [{**x, "top_w": u.max_charge_w} for x, u in zip(rows, units)], powerlearn.CHARGE)
        dc = powerlearn.curve(self.power, [{**x, "top_w": u.max_discharge_w} for x, u in zip(rows, units)], powerlearn.DISCHARGE)
        return sp if cc is None and dc is None else dataclasses.replace(sp, charge_curve=cc, discharge_curve=dc)

    def plan_job(self, now: float, pv_kw: dict[int, float]) -> tuple[Any, ...] | None:
        """Everything the (CPU-heavy) plan run needs, as plain values; None when no plan can be made (with the reason in plan_meta)."""
        self.pv_kw_ruw = pv_kw
        self.zonbijst_st = self.zonbijst.status(now, pv_kw, self.tz)  # (1.1.0) the rest of today follows the measurement when it stays clearly behind or ahead of the forecast
        pv_kw = self.zonbijst.pas_toe(pv_kw, now, self.tz, float(self.zonbijst_st.get("factor") or 1.0))
        self.pv_kw = pv_kw
        self.read_battery()
        r = self.plan_reading  # the usable batteries (all of them, unless one is gone)
        self.plan_weg = self.weg_nu
        model = self.price_model()
        if self.alles_op_pauze():
            self.plan_meta = {"reden": "alles op pauze"}
            return None
        if not r.ok or self.spec is None or r.stored_kwh is None:
            self.plan_meta = {"reden": "batterij onbekend"}
            return None
        series = prices.price_series(model, now, self.raw, lambda t: inputs.solar_kw_at(pv_kw, t) > 0)
        if not series or series[0][0] > prices.quarter_start(now):  # (1.0.9) no price for this quarter: no plan, never a later day shown as now
            self.plan_meta = {"reden": "geen prijzen"}
            return None
        fallback = self.avg.average(now)
        fb = fallback if fallback is not None else (self.last_use_w if self.last_use_w is not None else 400.0)
        offpeak = None
        if self.contract() == prices.CONTRACT_DAYNIGHT and model.is_dal is not None:
            tz = tijd.zone(self.tz)
            offpeak = lambda t: model.is_dal(datetime.fromtimestamp(t, tz))  # noqa: E731
        weg_w = afwezig.verbruik(self.pro, [t for t, _b, _s in series], afwezig.gemeten(self.weg_profiel.uur, self.weg_profiel.n), self.profile.uur, self.tz)
        qs = inputs.build_quarters(series, list(self.profile.uur), fb, pv_kw, self.tz, self.limit_kwh(), offpeak=offpeak, use_w=weg_w)
        sol_map = prices.sell_solar_map(model, now, self.raw, lambda t: inputs.solar_kw_at(pv_kw, t) > 0)
        for q in qs:
            q.sell_sol = sol_map.get(q.t)  # the price of the solar surplus when it differs from the price of battery power (the switch "bonus also for battery power" is off)
        koop = tuple(q.buy for q in qs) if self.fixed_contract() else None
        if self.fixed_contract():
            # a fixed contract: the plan does what Nul op de Meter does. One price for every quarter (no choice of time on the rate difference between day and night); a hair lower
            # every quarter, so that using stored energy earlier is always better than later and the plan covers the house at once, like Nul op de Meter. Only the limit of the peak (Flanders) bends it.
            buy0 = sum(q.buy for q in qs) / len(qs)
            for i, q in enumerate(qs):
                q.buy, q.offpeak = buy0 * (1 - 1e-5 * i), False
        prm = planner.PlanParams(
            allow_charge=bool(self.pro.get(CONF_RULE_CHARGE, True)) and self.contract() == prices.CONTRACT_DYNAMIC, allow_discharge=bool(self.pro.get(CONF_RULE_DISCHARGE, True)),  # a fixed contract: no charging from the grid, Pro steers like Nul op de Meter
            allow_hold=bool(self.pro.get(CONF_RULE_HOLD, True)), allow_feed_in=bool(self.pro.get(CONF_RULE_FEED_IN, True)) and not self.eeg_fixed(), threshold=self.spread_ct() / 100, cap_rate=_f(self.pro.get(CONF_CAP_TARIFF), 55.0) / 12 if self.flanders else planner.CAP_RATE_DEFAULT)
        if self.fixed_contract():  # the rules of the plan do not exist for a fixed contract: no feeding in, no threshold, no hold for a better price, no value of what is left at the end
            prm = dataclasses.replace(prm, allow_charge=False, allow_discharge=True, allow_hold=True, allow_feed_in=False, threshold=0.0, end_value=0.0)
        nom0 = self.shadow.ref_level  # Nul op de Meter has its own level (None until the first quarter has been settled: then it starts level with the real battery)
        self.budget = None
        if bool(self.pro.get(CONF_WEAR_COUNT, False)) and not self.fixed_contract():
            self.budget = self.cycle_budget(len(qs[:planner.MAX_QUARTERS]) * QUARTER / 86400)
            if self.budget is not None:
                prm = dataclasses.replace(prm, cycle_room_kwh=self.budget["ruimte_kwh"])
        level0 = self._bruikbaar_kwh(r.units)  # nothing comes out of a battery that stopped: the plan does not count on it
        prm = self._maintenance(qs, prm, now, level0, koop)
        rest = self._ronde_zonder(prm, now)  # what the battery in the round holds is not for the car tonight
        self.vrijgave_stap(now, qs, prm, *((level0, None) if rest is None else (level0 - rest.level, rest.rest)))
        self.terug_aantal = 0
        if self.lab.get("zon_terug_ochtend") and not self.fixed_contract() and prm.allow_feed_in:  # hidden option: the morning surplus may be sold (zonterug.py)
            dag_tot = int(datetime.combine(datetime.fromtimestamp(now, tijd.zone(self.tz)).date() + timedelta(days=1), datetime.min.time(), tijd.zone(self.tz)).timestamp())
            self.terug_aantal = zonterug.markeer(qs, self.planning_spec(), level0, prm.threshold, self.zonbijst_st, dag_tot)
        return qs, self.planning_spec(), level0, prm, int(now), None if nom0 is None else float(nom0)

    def _maintenance(self, qs: list[Any], prm: Any, now: float, level0: float, koop: tuple[float, ...] | None = None) -> Any:
        """The maintenance charge (24-12-2026): when it is due the plan holds one round, first empty and then full, at the cheapest moment (see onderhoud.py and planner.py); a round that runs goes on.
        ``koop``: the real purchase prices of a fixed contract (its plan counts with one price). What the plan chose comes back in ``set_plan``."""
        sp, fase = self.spec, self.maint_fase
        key = self._ronde_kies(now) if onderhoud.weeks(self.pro.get(C.CONF_MAINT)) > 0 else None
        if sp is None or not qs or key is None:
            self.maint_win = self.maint_zoekt = self.maint_keus = self.maint_termijn = None
            return prm
        if self.maint_zoekt is None:
            self.maint_zoekt = now
        geduld, stap_s = self._ronde_tijden()
        meer, leeg = self._ronde_meer(), self._ronde_leeg(key, now)
        if meer and leeg and fase is None and self.peak_on() and now >= self.maint_zoekt + geduld and not self._reserve_heeft(key, now):
            leeg = False  # Flanders: the others did not have the whole reserve in all that time, so this battery only gets full
        if meer:
            delen = self._ronde_delen(now, leeg)
            if delen is None:  # it gives no values for a moment: no round in this plan, its turn stays
                self.maint_win = None
                return prm
            beurt, spec_r = delen
        else:
            beurt, spec_r = None, self._ronde_spec(self.plan_reading.units, leeg, sp)
        eis = onderhoud.eis([q.t for q in qs[:planner.MAX_QUARTERS]], [q.need < 0 for q in qs[:planner.MAX_QUARTERS]], tijd.zone(self.tz), self.fixed_contract(), self.maint_zoekt, self.maint_keus, now, geduld, stap_s)
        self.maint_termijn = eis["termijn"]
        rest = None if koop is None else max(min(koop[:planner.MAX_QUARTERS]), 0.0) * sp.eta_discharge
        prm = dataclasses.replace(prm, vol_een=True, vol_uiterlijk=eis["uiterlijk"], vol_hoogstens=eis["hoogstens"], vol_extra=eis["extra"], vol_koop=koop, vol_rest=rest,
                                  ronde=spec_r, ronde_leeg=leeg, beurt=beurt, ronde_zon=beurt is None, ronde_leeg_max=int(min(stap_s, onderhoud.LEEG_S) // QUARTER), ronde_dwing=eis["dwing"], ronde_hard=eis["hard"],
                                  ronde_verkoop=self._ronde_verkoop(), ronde_leeg_doel=onderhoud.LEEG_DOEL_S // QUARTER, ronde_uit_kw=None if self.feed_limit_w() is None else self.feed_limit_w() / 1000)
        if fase is None:
            return prm
        kw = lambda s: max(int(-(-s // QUARTER)), 0)  # noqa: E731 - seconds as quarters, rounded up
        tot = kw(float(self.maint_fase_t or now) + min(stap_s, onderhoud.LEEG_S) - qs[0].t) if fase == "leeg" else None
        wacht = onderhoud.WACHT_KW if fase == "leeg" or self.maint_leeg_t is None else max(onderhoud.WACHT_KW - kw(now - self.maint_leeg_t), 0)
        keus = self.maint_keus if self.maint_keus is not None and self.maint_keus > now else None  # a running round does not move on to a later moment; past that moment: as soon as it can
        einde = None if keus is None else min(int((keus - qs[0].t) // QUARTER) - 1, len(qs) - 1)
        if fase == "vol":  # the step ends after ``VOL_S``, full or not: the charge is planned to be ready before that (an hour of room)
            laatst = int((float(self.maint_fase_t or now) + min(stap_s, onderhoud.VOL_S) - 3600 - qs[0].t) // QUARTER) - 1
            prm = dataclasses.replace(prm, vol_laatst=laatst)
            if einde is None or einde < 0:
                einde = laatst if 0 <= laatst < len(qs) - 1 else einde
            elif einde > laatst:  # chosen before the step began, for a moment after its end: ready before that end, and in the last hour as soon as it can
                einde = max(laatst, 0)
        if fase == "leeg":
            prm = dataclasses.replace(prm, ronde_leeg_doel=max(kw(float(self.maint_fase_t or now) + onderhoud.LEEG_DOEL_S - qs[0].t), 1))
        los = fase == "leeg" and prm.ronde_verkoop  # its own end is fixed already; the chosen full moment to the quarter would only make it hurry and wait again
        return dataclasses.replace(prm, vol_uiterlijk=einde if einde is not None and einde >= 0 and not los else None, vol_extra=eis["extra"] if keus is not None else onderhoud.eerst(len(qs)), vol_hoogstens=None, ronde_fase=fase, ronde_leeg_tot=tot, ronde_wacht=wacht)

    def _ronde_zonder(self, prm: Any, now: float) -> Any:
        """The others (``planner.Beurt``) while one battery is in its round, or begins it within a day; else None."""
        w = self.maint_win
        t0 = None if not w else w["t_leeg"] if w["t_leeg"] is not None else w["t_van"]
        return prm.beurt if prm.vol_een and (self.maint_fase is not None or t0 is not None and t0 <= now + 86400) else None

    def _maintenance_gekozen(self, r: Any) -> None:
        """What the new plan chose for the maintenance charge: for the screens, the control and the next plan."""
        v = r.vol if r is not None and r.ok else None
        if v is None or self.maint_termijn is None:
            self.maint_win = self.maint_keus = None
            return
        n, t = len(r.points) - 1, lambda i: int(r.points[0]["t"]) + i * QUARTER
        tot = n if v["tot"] is None else v["tot"]
        van = v["van"] if v["van"] is not None else n
        self.maint_win = {"waar": onderhoud.bron([p.get("ronde", p) for p in r.points], tot), "t_leeg": None if v["leeg_van"] is None else t(v["leeg_van"]), "t_leeg_tot": None if v["leeg_van"] is None else t(v["leeg_tot"] + 1),
                          "t_van": t(van), "t_tot": t(tot + 1), "half": bool(v.get("half"))}
        self.maint_keus = float(self.maint_win["t_tot"])

    @staticmethod
    def compare_with_references(qs: list[Any], spec: Any, level0: float, base: Any, nom0: float | None = None) -> tuple[dict[str, Any], list[dict[str, Any]]]:
        """Pro's plan against two references that Pro calculates itself over the same quarters, prices and battery limits: the ordinary zero on the
        meter (a battery that stores the solar surplus and covers a shortage) and no battery at all. A kWh left in the battery at the end is valued the same
        way for Pro and for the ordinary battery (the end value of the plan), so a plan is not rewarded for simply emptying the battery.
        Nul op de Meter has an imaginary battery of its own, at its own level ``nom0`` (it does not start with what Pro has charged from the grid); the
        difference in stored energy that exists now is in the value of the stored energy of the past (shadow book), so here only what comes next is compared."""
        if not qs or not base.points:
            return {}, []
        nom0 = level0 if nom0 is None else min(max(nom0, spec.low), spec.high)
        pts, cost_g, end_g = planner.self_trajectory(qs, spec, nom0)
        for p, q in zip(pts, qs):
            p["zonder"] = planner.grid_cost(q.need, q.buy, q.sell, q.sol)  # the cost of the same quarter without a battery (for the day card: what is still to be expected today)
        ev = base.end_value
        vg = cost_g - ev * (end_g - nom0)
        vp = sum(p["cost"] for p in base.points) - ev * (base.points[-1]["level"] - level0)
        vz = planner.baseline_none(qs)
        cmp_ = {"kosten_gewoon": round(vg, 4), "kosten_zonder": round(vz, 4), "kosten_pro": round(vp, 4), "voordeel": round(vg - vp, 4), "voordeel_zonder": round(vz - vp, 4),
                "kwartieren": len(qs), "tot": qs[-1].t, "nom_start_kwh": round(nom0, 3), "start_verschil_kwh": round(level0 - nom0, 3)}  # the last two: the stored kWh of NOM now, and what Pro holds more than NOM now
        return cmp_, pts

    RULE_FLAGS = {CONF_RULE_CHARGE: "allow_charge", CONF_RULE_DISCHARGE: "allow_discharge", CONF_RULE_HOLD: "allow_hold",
                  CONF_RULE_FEED_IN: "allow_feed_in"}

    @staticmethod
    def run_job(job: tuple[Any, ...]) -> planner.PlanResult:
        """The plan, plus for every rule the plan with that rule flipped (what the rule costs or gains; shown next to the rule)."""
        qs, spec, level, prm, _now, nom0 = job
        base, prm, bereikt = planner.plan_within(qs, spec, level, prm)  # without a cycle budget this is simply planner.plan
        if not base.ok:
            return base
        if prm.cycle_room_kwh is not None:
            base.budget = {"bereikt": bereikt}
        base.vergelijking, base.referentie = Engine.compare_with_references(qs, spec, level, base, nom0)
        for rule, flag in Engine.RULE_FLAGS.items():
            alt = planner.plan(qs, spec, level, dataclasses.replace(prm, **{flag: not getattr(prm, flag)}))
            if alt.ok:
                base.variants[rule] = {"aan": bool(getattr(prm, flag)), "actie": alt.points[0]["action"] if alt.points else None,
                                       "verschil_eur": round(alt.cost_plan - base.cost_plan, 4), "kosten": alt.cost_plan}
        return Engine.guard_nom(qs, spec, level, prm, base)

    @staticmethod
    def guard_nom(qs: list[Any], spec: Any, level: float, prm: Any, base: planner.PlanResult) -> planner.PlanResult:
        """The saving shown is never negative. When the plan costs more than Nul op de Meter over the window, Pro follows Nul op de Meter:
        the points are those of the ordinary zero on the meter from Pro's own level, the saving is 0 and the flag ``volgt_nom`` is set. This only changes what is
        planned ahead; what was really saved in the past (the shadow book) is never touched. A hold that pays back later is not a loss, so it is judged over the whole window."""
        c = base.vergelijking
        if base.vol is not None:  # a maintenance charge is planned on purpose: it costs a little and is not replaced by Nul op de Meter
            if c:
                c["volgt_nom"] = False
            return base
        if not c or c.get("voordeel", 0.0) >= 0.0 or not prm.allow_discharge:  # the rule "no discharging" is the user's: then the plan can not be Nul op de Meter, and a minus is true
            if c:
                c["volgt_nom"] = False
            return base
        follow = planner.follow_nom(qs, spec, level, prm, base.end_value)
        follow.variants, follow.referentie, follow.budget = base.variants, base.referentie, base.budget
        follow.vergelijking = {**c, "kosten_pro": c["kosten_gewoon"], "voordeel": 0.0, "voordeel_zonder": round(c["kosten_zonder"] - c["kosten_gewoon"], 4), "volgt_nom": True}
        return follow

    def set_plan(self, result: planner.PlanResult, now: float) -> None:
        self.result = result if result.ok else None
        self._maintenance_gekozen(result)
        self.plan_meta = {"reden": result.reason if not result.ok else "", "berekend": int(now),
                          "kwartieren": len(result.points), "weg": sorted(self.plan_weg or ())}

    # ---- control: what the batteries should do now (computed always; sent only by actuator.py when Pro steers)
    def wear_state(self, now: float) -> dict[str, dict[str, Any]]:
        """Per unit the figures, the share weight and the hold level of the wear balance. Recalculated once a quarter (units do not switch back and
        forth); empty while the balance is off or there are no readings."""
        r = self.reading
        qs = int(now // QUARTER * QUARTER)
        if self._wear_q is not None and self._wear_q[0] == qs:
            return self._wear_q[1]
        out: dict[str, dict[str, Any]] = {}
        if r is not None and r.units:
            today = datetime.fromtimestamp(now, tijd.zone(self.tz)).date().isoformat()
            ws = []
            for u in r.units:
                t = self.wear.totals(u.key, today)
                ws.append(wear.UnitWear(u.key, t["out"] / u.usable_kwh if u.usable_kwh > 0 else 0.0, t["hoog"], t["laag"], u.soc, u.max_discharge_w, u.soc_max))
            pts = (self.result.points if self.result is not None and self.result.ok else [])[:24]  # the next 6 hours of the plan
            need_full = (max(float(p["soc"]) for p in pts) >= wear.HIGH_PCT) if pts else None
            on = bool(self.pro.get(CONF_WEAR_ON, False))
            blok = wear.lead(now, self.tz, self.pro.get(CONF_WEAR_ROTATION), len(ws)).blok if on else None  # which unit leads: by the calendar (a day or a week)
            weights = wear.share_weights(ws) if on else {}
            holds = wear.hold_levels(ws, need_full) if on else {}
            tot = self.lead_totals([u.key for u in ws])
            rot = wear.parse_rotation(self.pro.get(CONF_WEAR_ROTATION))
            volg = self.soc_beurt(now) if on else None
            if volg is not None:
                voor = {volg[True][0]}
            elif blok is not None and self._lead_memo is not None and self._lead_memo[:2] == (rot, blok) and self._lead_memo[2] in {u.key for u in ws}:
                voor = {self._lead_memo[2]}  # chosen once per block: the unit that leads does not change within the day or week
            else:
                voor = set(wear.leaders(ws, blok, tot))
                self._lead_memo = (rot, blok, next(iter(voor))) if blok is not None and voor else None
            groepen = wear.power_groups(ws)
            if volg is not None:  # by charge level: in each power group the fullest
                voor_ont = {min((u.key for u in g), key=volg[False].index) for g in groepen}
            elif blok is None or len(groepen) < 2:
                voor_ont = voor
            else:  # discharging goes by power group, the lowest discharge power first: inside each group its own unit leads, by the same calendar, chosen once per block
                if self._lead_groep[0] != (rot, blok):
                    self._lead_groep = ((rot, blok), {})
                memo = self._lead_groep[1]
                voor_ont = set()
                for g in groepen:
                    sleutel = tuple(sorted(u.key for u in g))
                    if sleutel not in memo:
                        memo[sleutel] = wear.leaders(g, blok, None if tot is None else {u.key: tot[u.key] for u in g})[0]
                    voor_ont.add(memo[sleutel])
            for u in ws:
                out[u.key] = {"cycli": round(u.cycles, 3), "uren_hoog": round(u.hoog_min / 60, 1), "uren_laag": round(u.laag_min / 60, 1),
                              "weging": weights.get(u.key, 1.0), "bewaarniveau": holds.get(u.key), "voorgaan": u.key in voor, "voorgaan_ontladen": u.key in voor_ont}
        if out:  # an empty result (no reading yet) is not kept, so the first real reading is used at once
            self._wear_q = (qs, out)
        return out

    def soc_beurt(self, now: float) -> dict[bool, list[str]] | None:
        """With the choice "per half hour": the units in the order of their charge level, for charging and for discharging. The charge levels at the start of the half hour count for the
        whole half hour; a unit that had none then (right after a restart, or it was away) gets its place with its first one, the others keep theirs. None: another choice, or off."""
        r = self.reading
        if r is None or not r.units or not self.pro.get(CONF_WEAR_ON, False) or wear.parse_rotation(self.pro.get(CONF_WEAR_ROTATION)) != wear.HALFUUR:
            self._soc_beurt = None
            return None
        blok = int(now // wear.HALFUUR_S)
        if self._soc_beurt is None or self._soc_beurt[0] != blok:
            self._soc_beurt = (blok, {}, {c: {k for k, (a, _t) in self._unit_since.items() if a == ("charge" if c else "discharge")} for c in (True, False)})
        _blok, vast, werkt = self._soc_beurt
        for u in r.units:
            if vast.get(u.key) is None:
                vast[u.key] = u.soc
        return {c: wear.soc_order({u.key: vast[u.key] for u in r.units}, c, werkt[c]) for c in (True, False)}

    def _soc_eerst(self, units: list[executor.UnitState], soc_max: float) -> None:
        """For the screen: who goes first now, as ``executor.spread`` chooses it among the units that can work."""
        for c in (True, False):
            kan = [u for u in units if u.steer and not u.ongeldig and executor._soc_flags(u, soc_max)[1 if c else 0]]
            kracht, werkt = executor._kracht(kan), {k for k, (a, _t) in self._unit_since.items() if a == ("charge" if c else "discharge")}
            self._soc_voor[c] = min(kan, key=lambda u: executor._order(u, c, werkt, kracht)).key if kan else None

    def lead_totals(self, keys: list[str]) -> dict[str, float] | None:
        """The total cycles since purchase per unit (via the EMS, else the own Battery Capacity Pro) for the order of the leaders; None unless every unit has one (then the plain rotation by the calendar)."""
        out = {k: self.sources.cycles_total(k)[0] for k in keys}
        return out if out and all(v is not None for v in out.values()) else None

    def warm_view(self) -> dict[str, Any]:
        """(v1.2 section 4) What the window shows: the limit, the return limit, whether the setting is shown (two steered batteries, one with a temperature), and per unit the temperature and whether it is relieved."""
        temps, g = self.temperaturen(), self.warm_grens()
        r = self.reading
        gestuurd = [u.key for u in (r.units if r is not None else []) if self._gestuurd(u.key)]
        return {"grens": g, "terug": warmte.terug(g), "min_wissel_min": round(warmte.MIN_WISSEL_S / 60), "zichtbaar": warmte.zichtbaar(len(gestuurd), sum(1 for k in gestuurd if k in temps)),
                "eenheden": {k: {"temp": temps.get(k), "sensor": k in temps, "gestuurd": k in gestuurd, "ontlast": k in self.warmte.ontlast} for k in sorted(u.key for u in (r.units if r is not None else []))}}

    def lead_view(self, now: float) -> dict[str, Any]:
        """The wear balance as the card shows it: on or off, the rotation (day, week or half hour), which unit leads now, when it changes, the units, and the limits at which the second unit joins
        (derived from the losses of the units; the lowest rated power decides). Shows only."""
        r = self.reading
        keys = sorted(u.key for u in r.units) if r is not None and r.units else []
        on = bool(self.pro.get(CONF_WEAR_ON, False))
        rot = wear.parse_rotation(self.pro.get(CONF_WEAR_ROTATION))
        ld = wear.lead(now, self.tz, rot, len(keys))
        wst = self.wear_state(now) if on else {}
        voor = [k for k, v in wst.items() if v.get("voorgaan")]
        macht = {u.key: float(u.max_discharge_w) for u in (r.units if r is not None else [])}
        voor_ont = min((k for k, v in wst.items() if v.get("voorgaan_ontladen")), key=lambda k: (macht.get(k, 0.0), k), default=None)  # discharging: the leader of the group with the lowest power
        volg = self.soc_beurt(now) if on else None
        if volg is not None:
            voor = [self._soc_voor[True] or volg[True][0]]
            voor_ont = self._soc_voor[False] or voor_ont
        units = list(r.units) if r is not None and r.units else []
        grenzen = {"ontladen_w": round(wear.carry_w(units[0].max_discharge_w, False)) if units else None, "laden_w": round(wear.carry_w(units[0].max_charge_w, True)) if units else None,
                   "terug_pct": round(wear.leave_fraction(units[0].max_discharge_w if units else wear.REF_W) * 100), "min_wissel_min": round(wear.MIN_SWITCH_S / 60), "eruit_min": round(wear.LEAVE_WAIT_S / 60),
                   "per_eenheid": {u.key: {"ontladen_w": round(wear.carry_w(u.max_discharge_w, False)), "laden_w": round(wear.carry_w(u.max_charge_w, True))} for u in units}}
        ws = [wear.UnitWear(u.key, 0.0, 0.0, 0.0, u.soc, u.max_discharge_w, u.soc_max) for u in units]
        tot = self.lead_totals(keys) if on else None
        vaker = wear.lead_shares(ws, tot) if on and rot != wear.HALFUUR else None  # None = the plain rotation: no cycle totals, units of different power, or less than 20 cycles apart
        nxt = wear.next_change(now, self.tz, rot, ws, tot) if on and vaker is not None else ld.volgende  # with the weighted order the end of a block can be no change: then the next real change (or none)
        cyc = {k: {"totaal": None if self.sources.cycles_total(k)[0] is None else round(self.sources.cycles_total(k)[0], 1), "bron": self.sources.cycles_total(k)[1],
                   "garantie": self._warranty_found(u)["cycli"]} for k, u in ((x.key, x) for x in units)}
        return {"aan": on, "wissel": rot, "modus": ld.modus, "voorgaand": voor[0] if voor else None, "voorgaand_ontladen": voor_ont, "eenheden": keys, "grenzen": grenzen,
                "cycli": cyc, "minste_cycli_vaker": None if vaker is None else min(vaker, key=lambda k: -vaker[k]),
                "werkend": {"ontladen": list(self.stager.mem[False][0]), "laden": list(self.stager.mem[True][0])}, "warm": self.warm_view(),
                "volgende": None if nxt is None else datetime.fromtimestamp(nxt, tijd.zone(self.tz)).strftime("%Y-%m-%d"), "volgende_ts": nxt}

    # ---- (29-11-2026) a unit with a value that cannot be used: the others go on
    @property
    def uit(self) -> set[str]:
        """The units left out of the control now (their values cannot be used)."""
        return self._uit

    def ongeldig_sinds(self) -> dict[str, float]:
        """The units left out of the control now, with since when."""
        return {k: self._ongeldig_sinds[k] for k in self._uit if k in self._ongeldig_sinds}

    def ongeldig_wat(self, key: str) -> str:
        """What was wrong with this unit when it was looked at last: soc, soc_raar, vermogen, vermogen_raar, besturing, or "" when Pro does not know."""
        return self._ongeldig_wat.get(key, "")

    def _unit_ongeldig(self, u: Any) -> bool:
        """Is the state of charge or the power of this unit missing or impossible, or are the controls of a unit Pro may steer gone?"""
        wat = self._wat_ongeldig(u)
        self._ongeldig_wat[u.key] = wat
        return bool(wat)

    def _wat_ongeldig(self, u: Any) -> str:
        if u.soc is None:
            return "soc"
        if not 0.0 <= float(u.soc) <= 100.0:
            return "soc_raar"
        p = u.asked_power_w
        if p is None:
            return "vermogen"
        if not math.isfinite(float(p)):
            return "vermogen_raar"
        if abs(float(p)) > 2.0 * max(float(u.limit_charge_w or 0.0), float(u.limit_discharge_w or 0.0), float(u.max_charge_w), float(u.max_discharge_w), 2500.0):
            return "vermogen_raar"
        if not (bool(self.pro.get(STEER_UNIT_KEYS.get(u.key, ""), False)) and self.can_steer(u.key)):
            return ""
        ctl = self.control_map().get(u.key) or {}
        mag = aansturing.mag_weg(self.exts().get(u.key), self.state)
        return "besturing" if any(e and ":" not in e and e not in mag and self.state(e) == "unavailable" for e in ctl.values()) else ""  # gone = the battery is not there; an entity that does not exist at all gives no state of charge either

    def _geldigheid(self, r: Any, now: float) -> tuple[list[Any], set[str], set[str]]:
        """(the units with, during the first seconds, their last usable values; the units left out; the units Pro writes nothing to yet). A unit is left out when it has been unusable for
        ``ONGELDIG_NA_S``, or at once when no usable value of it was ever seen; Pro writes nothing to an unusable unit before that time is over, so its last command stays."""
        rows: list[Any] = []
        uit: set[str] = set()
        stil: set[str] = set()
        for u in r.units:
            if not self._unit_ongeldig(u):
                self._ongeldig_sinds.pop(u.key, None)
                self._geldig[u.key] = (u.soc, u.power_w, u.power_raw_w)
                rows.append(u)
                continue
            since = self._ongeldig_sinds.setdefault(u.key, now)
            if now - since < ONGELDIG_NA_S:
                stil.add(u.key)
                vorige = self._geldig.get(u.key)
                if vorige is not None:
                    rows.append(dataclasses.replace(u, soc=vorige[0], power_w=vorige[1], power_raw_w=vorige[2]))
                    continue
            uit.add(u.key)
            rows.append(dataclasses.replace(u, soc=None, power_w=None, power_raw_w=None))
        return rows, uit, stil

    def exec_input(self, now: float) -> executor.ExecInput | None:
        r, sp = self.reading, self.spec
        self._stil, self._uit = set(), set()
        if r is None or not r.units:
            return None
        rows, uit, stil = self._geldigheid(r, now)
        self._stil, self._uit = stil, uit
        wacht = self.wacht & {u.key for u in rows}
        if not uit and not stil and not wacht and r.ok and sp is not None and r.stored_kwh is not None:
            soc_total: float | None = 100 * r.stored_kwh / r.capacity_kwh
            soc_min, soc_max, bat = sp.soc_min, sp.soc_max, r.power_raw_w if r.power_raw_w is not None else r.power_w
        else:  # the totals of the usable units only
            goed = [u for u in rows if u.key not in uit and u.key not in wacht]
            r2 = battery.combine(goed) if goed else None
            if r2 is not None and r2.ok and r2.capacity_kwh > 0:
                soc_total, bat = 100 * r2.stored_kwh / r2.capacity_kwh, r2.power_raw_w if r2.power_raw_w is not None else r2.power_w
                soc_min, soc_max = self._grenzen(r2)
            else:  # nothing usable: every unit is asked to stop
                soc_total, bat = None, None
                soc_min, soc_max = (sp.soc_min, sp.soc_max) if sp is not None else (10.0, 100.0)
        qs = int(now // QUARTER * QUARTER)
        point = self.quarter_point(now)  # the decision of the running quarter stays until it is over
        if point is not None and point.get("terug") and not zonterug.geldig(point, self.zonbijst_st_nu(now), self.sources.power("zon"), inputs.solar_kw_at(self.pv_kw_ruw, int(now))):
            point = {**point, "action": "Z", "terug": False, "terug_gestopt": True}  # the sun disappoints: store the surplus again at once
        if point is not None and ("vraag_in" in point or "vraag_uit" in point):  # the plan counted with the real (learned) power: the executor keeps asking what the plan asked of a battery that gives its full power
            point = {**point, "ac_in": point.get("vraag_in", point["ac_in"]), "ac_out": point.get("vraag_uit", point["ac_out"])}
        settings, nom_vast = {**self.pro, **self.tuner.effective()}, False  # the learned regulation values go over the standard ones (nomleer.py)
        proef, nom_stil = None, False
        if self.nom_meter():  # the profile and the learned set of this situation go over the settings (the regulator values are not on any screen)
            eigen = {k: float(self.pro[k]) for k in ("nom_kp", "nom_ki", "nom_kd", "nom_hysterese_w", "nom_demping_fout", "nom_demping_uit", "nom_idle_s")
                     if k in self.pro and k in DEFAULTS and self.pro[k] is not None and float(self.pro[k]) != float(DEFAULTS[k])}  # the user's own values on the tile win
            settings = {**settings, **self.nr.instellingen(now, self._nom_keys(), eigen)}
            settings["nom_niet_voor"] = self._niet_voor(float(settings["nom_ronde_s"]))
            proef, nom_stil = self.nr.proef_voor_executor(now)
        plan_punt = point
        fase = self._ronde_nu()
        apart = fase is not None and self._ronde_meer()  # one battery does the round, the point and the levels here are those of the others
        if apart:
            plan_punt, point = (None, None) if point is None else (point.get("ronde"), point.get("rest"))
            ander = [u for u in rows if u.key not in uit and u.key not in wacht and u.key != self.maint_key]
            r3 = battery.combine(ander) if ander else None
            if r3 is not None and r3.ok and r3.capacity_kwh > 0:
                soc_total = 100 * r3.stored_kwh / r3.capacity_kwh
                soc_min, soc_max = self._grenzen(r3)
        if self.fixed_contract():  # Nul op de Meter: the plan rules do not apply; without peak shaving there is no plan to follow at all
            settings = {**settings, CONF_RULE_CHARGE: True, CONF_RULE_DISCHARGE: True, CONF_RULE_HOLD: True, CONF_RULE_FEED_IN: True}
            nom_vast = not self.peak_on()
            w = self.maint_win
            if nom_vast and w and self._ronde_nu() is None and not self._stuurt and point is not None and point.get("action") in ("L", "H") and w["t_van"] <= int(point.get("t") or 0) < w["t_tot"]:
                nom_vast = False  # (1.0.1) the planned maintenance charge: from its start until it is full Pro follows the plan where that charges from the grid or keeps the charge, otherwise Nul op de Meter
            if nom_vast:
                point = None
        rest_punt, rest_vast, rest_s, rest_soc = point, nom_vast, settings, (soc_min, soc_max)
        if fase == "leeg":  # the round: down to the lowest level of the batteries with Nul op de Meter
            point, nom_vast = None, True
            if self._ronde_verkoop() and plan_punt is not None and plan_punt.get("action") == "V":  # the plan sells in this quarter: at least what the house takes now, so nothing is bought meanwhile
                net = self.sources.power("net")
                huis = 0.0 if net is None or bat is None else max(float(net) - float(bat), 0.0) / 4000
                nom_vast, point = False, {**plan_punt, "ac_out": max(float(plan_punt["ac_out"]), huis)}
        elif fase == "vol":  # on to 100 %: only charging or resting, as the plan says
            nom_vast, point = False, plan_punt
            settings = {**settings, CONF_RULE_CHARGE: True}  # a rule that is off opens for this charge itself, as in the plan
            if point is None or point.get("action") not in ("L", "H", "Z"):
                point = {**(point or {}), "action": "H", "ac_in": 0.0, "ac_out": 0.0}
        if fase is not None:
            goed = [dataclasses.replace(u, cutoff=lo, soc_max=hi) for u in rows if u.key not in uit and u.key not in wacht and (not apart or u.key == self.maint_key) for lo, hi in (self._ronde_grens(u),)]
            if goed:
                rg = battery.combine(goed)
                soc_min, soc_max = (rg.soc_min, 0.0 if self._ronde_verkoop() or apart else soc_max) if fase == "leeg" else (rg.soc_min if apart else soc_min, rg.soc_max)
        ronde = None
        if apart:
            ronde = executor.Ronde(self.maint_key, fase, settings, point, nom_vast, soc_min, soc_max, self.nom_beurt)
            point, nom_vast, settings, (soc_min, soc_max) = rest_punt, rest_vast, rest_s, rest_soc
        lim = self.feed_limit_w()
        if lim is not None:  # Germany: the feed-in limit as a percentage of the peak power of the panels; the stricter of the two limits counts
            settings = {**settings, "exportgrens_aan": True, "exportgrens_w": lim}
            if ronde is not None:
                ronde.s = {**ronde.s, "exportgrens_aan": True, "exportgrens_w": lim}  # (21-11-2026) the export limit is no setting any more: only this limit of Germany remains (an internal value for the executor)
        allowed = None
        if self.flanders and self.pro.get(CONF_RULE_PEAK, True):
            cur = self.qs.current("net", now)
            target = self.target_w()
            allowed = self.peak.allowed_w(target, self.peak.used_estimate(cur, target), cur["elapsed"])
        wr = self.wear_state(now)
        ed = self.edges
        units = [executor.UnitState(u.key, u.soc, u.cutoff, u.max_charge_w, u.max_discharge_w, u.asked_power_w, self._gestuurd(u.key) and u.key not in wacht,
                                u.soc_max, u.capacity_kwh, wr.get(u.key, {}).get("weging", 1.0), wr.get(u.key, {}).get("bewaarniveau"), None, bool(wr.get(u.key, {}).get("voorgaan")),
                                ed.near(u.key, True), ed.near(u.key, False), ed.cap(u.key, True), ed.cap(u.key, False), u.key in uit, lead_discharge=bool(wr.get(u.key, {}).get("voorgaan_ontladen")), kracht_w=float(u.max_discharge_w),
                                was_charge_w=ed.was(u.key, True), was_discharge_w=ed.was(u.key, False)) for u in rows]
        if fase is not None:
            for x, u in zip(units, rows):
                if apart and u.key != self.maint_key:
                    continue
                x.cutoff, x.soc_max = self._ronde_grens(u)
                if fase == "leeg" and (apart or self._ronde_verkoop()):
                    x.soc_max = 0.0  # really emptying: the sun does not fill it again
                if fase == "vol":
                    x.hold_pct = None
        self._soc_hoog = {x.key: x.soc_max for x in units}
        exts = self.exts()
        for x in units:
            x.ocean = getattr(exts.get(x.key), "schrijfwijze", "") == "ocean"
        if self.peak_on():  # (18-12-2026) with the peak rule the reserve is for the peak: only peak shaving may go below it (executor: ``cutoff_piek``); everything else keeps to the floor with the reserve
            for x, u in zip(units, rows):
                if getattr(u, "reserve_kwh", 0.0) > 0 and getattr(u, "capacity_kwh", 0.0) > 0:
                    x.cutoff_piek = max(x.cutoff - u.reserve_kwh / u.capacity_kwh * 100.0, 0.0)
        for x in units if self.eigengrens.bezig is not None else []:  # the look of once a week: for a minute it may do more than its measured limit
            x.max_charge_w = max(x.max_charge_w, self.eigengrens.proef_w(x.key, eigengrens.LADEN, now) or 0.0)
            x.max_discharge_w = max(x.max_discharge_w, self.eigengrens.proef_w(x.key, eigengrens.ONTLADEN, now) or 0.0)
        self._warmte_toepassen(now, units)
        volg = self.soc_beurt(now)
        if volg is not None:
            for x in units:
                x.beurt = (volg[True].index(x.key), volg[False].index(x.key))
        for x in units:  # a battery that stopped just above its lowest level is empty: it is not asked any more, the others take over
            if x.key in self.hangt.vast and x.soc is not None:
                x.cutoff = max(x.cutoff, float(x.soc))
                x.cutoff_piek = None if x.cutoff_piek is None else max(x.cutoff_piek, float(x.soc))
        self.fase.instellen(self.pro)
        self._fase_max = {}
        kan = {u.key: (u.soc is not None and u.soc < (u.soc_max or soc_max), u.soc is not None and u.soc > u.cutoff) for u in units}
        for key, (mc, md) in self.fase.grenzen(now, self.state, [(u.key, u.max_charge_w, u.max_discharge_w, u.power_w) for u in units if u.steer and not u.ongeldig], self.attrs, self.sources.power("net"), kan).items():
            u = next(x for x in units if x.key == key)  # the regulator and the spread work with these limits
            self._fase_max[key] = (mc if mc < u.max_charge_w - 1.0 else None, md if md < u.max_discharge_w - 1.0 else None)
            u.max_charge_w, u.max_discharge_w = min(u.max_charge_w, mc), min(u.max_discharge_w, md)
        if volg is not None:
            self._soc_eerst(units, soc_max)
        if self.fasetest.unit is not None:  # the test step of the phase: the regulator waits, one battery gets more or less
            proef, nom_stil = (self.fasetest.unit, self.fasetest.delta(now)), True
        zelf = self.zelf.opdracht() if self._stuurt else None
        if zelf:  # nothing goes to a battery another party steers, also not the stop after a check
            zelf = {k: w for k, w in zelf.items() if k not in self.wacht} or None
        if zelf and self.zelf.unit is not None and self.zelf.fase_mee:  # the phase is looked for in the same step: the regulator waits, as in the test of the phase
            nom_stil = True
        # what Pro ASKS of the battery uses the measurement as it was (``power_raw_w``), not the standby-filtered one
        vr = self.sources.voorrang_info()  # the priority of the coordination (None = not connected: the rule as before, the car charges means stand-by)
        bes = ems_koppeling.voorrang_besluit(vr, self.ev.active)
        self.voorrang = None if vr is None else {**bes, "waarde": vr.get("waarde"), "reden": vr.get("reden") or "", "coordinatie": ems_koppeling.is_coordinatie(vr)}
        return executor.ExecInput(now, settings, units, soc_total,
                                  soc_min, soc_max, self.sources.power("net"), bat, point, allowed, bes["ev_charging"], self.ev.toestand == "onbekend", self.stager, nom_vast, bes["geen_net"], self.volg_ratio(), dict(self._unit_since), dict(self._unit_idle),
                                  ronde=ronde, zelf=zelf, proef=proef, nom_stil=nom_stil, ev_huis_w=self._ev_house_limit(now, self.sources.power("net"), bat), ontlast=dict(self.fase.ontlast_w) or None,
                                  ev_bat_w=self._auto_bat_w(now, self.sources.power("net"), bat),
                                  buiten_w=float(sum(u.asked_power_w or 0.0 for u in rows if u.key in wacht)))

    def temperaturen(self) -> dict[str, float | None]:
        """(v1.2 section 4) Per unit that HAS a temperature sensor its highest cell temperature now (None = no value); a unit without a sensor is not in it."""
        if self.temp_lees is None or self.reading is None:
            return {}
        out: dict[str, float | None] = {}
        for u in self.reading.units:
            try:
                heeft, waarde = self.temp_lees(u.key)
            except Exception:  # noqa: BLE001 - a fault in the search is "no temperature"
                continue
            if heeft:
                out[u.key] = waarde
        return out

    def warm_grens(self) -> float:
        return warmte.grens(self.pro.get(CONF_WARM_GRENS))

    def _warmte_toepassen(self, now: float, units: list[Any]) -> None:
        """Mark the units that are relieved because of their temperature; the executor puts them last (they work only when the others cannot give the demand)."""
        temps, g = self.temperaturen(), self.warm_grens()
        self.warmte.update(now, temps, {u.key for u in units if u.steer and not u.ongeldig}, g)
        for x in units:
            x.warm, x.warm_rang, x.warm_mag_niet = self.warmte.vlaggen(x.key, temps, g)

    def _hangt_update(self, now: float, steering: bool) -> None:
        """Feed ``hangt.Hangt``: what every unit was asked the step before against what it gives now."""
        r = self.reading
        if r is None:
            return
        asked = {uc.key: (uc.power_w if uc.action == "charge" else -uc.power_w if uc.action == "discharge" else 0) for uc in (self.intent.units if self.intent is not None else []) if uc.controlled and not uc.idle}
        marge = max(_f(self.pro.get(CONF_MARGIN), 0.0), 0.0) / r.capacity_kwh * 100 if r.capacity_kwh > 0 else 0.0
        self.hangt.update(now, [{"key": u.key, "grens": u.cutoff + marge, "soc": u.soc, "asked_w": asked.get(u.key, 0), "measured_w": u.asked_power_w, "cap_w": self.edges.cap(u.key, False)} for u in r.units if u.key not in self.wacht], steering)

    def _edges_update(self, now: float, steering: bool) -> None:
        """(23-11-2026) Feed ``wear.Edges``: per unit its charge level against its own limits, and what it was asked the step before against what it gives now (only while Pro steers)."""
        r, sp = self.reading, self.spec
        if r is None or sp is None:
            return
        wr = self._wear_q[1] if self._wear_q is not None else {}
        asked = {uc.key: (uc.power_w if uc.action == "charge" else -uc.power_w if uc.action == "discharge" else 0) for uc in (self.intent.units if self.intent is not None else []) if not uc.idle and uc.why != "zelfcontrole"}
        rows = []
        for u in r.units:
            if u.key in self.wacht:
                continue
            lo, hi = self._ronde_grens(u)
            hold = wr.get(u.key, {}).get("bewaarniveau")
            if hold is not None and (self._ronde_nu() != "vol" or self._ronde_meer() and u.key != self.maint_key):
                hi = min(hi, float(hold))
            a = float(asked.get(u.key, 0))
            run = self._unit_since.get(u.key)
            want = "charge" if a > 0 else "discharge"
            rows.append({"key": u.key, "soc": u.soc, "lo": float(lo), "hi": float(hi), "asked_w": a, "measured_w": u.asked_power_w,
                         "run_s": (now - run[1]) if run is not None and run[0] == want else None, "ratio": self.power.ratio(u.key, powerlearn.CHARGE if a > 0 else powerlearn.DISCHARGE, abs(a)) if a else None,
                         "steering": steering, "react_s": self.nr.reactie_s(now, [u.key])})
        grid = self.sources.power("net")
        regulating = steering and grid is not None and self.intent is not None and self.intent.nom is not None  # the regulator of zero on the meter ran the step before
        target = float({**self.pro, **self.tuner.effective()}.get("nom_doel_w", 0) or 0) - executor.NOM_MARGE_W
        self.edges.update(now, rows, (float(grid), target, nomstat.BAND_NARROW_W) if regulating else None)
        self._eigengrens_leer(now, rows, regulating, grid, target, steering)

    def _note_follow(self, now: float, inp: Any, asked: dict[str, float], steering: bool) -> None:
        """A unit that gives more than ``OVER_FACTOR`` x what was asked (in the terms of the ask: the measured power divided by the learned ratio, so the normal
        inverter loss does not count) for ``OVER_S`` seconds or longer gets one line in the action log per episode. Only written down: nothing is steered by it."""
        if not steering:
            self._over.clear()
            return
        for u in inp.units:
            a, m = asked.get(u.key), u.power_w
            if a is None or m is None or abs(a) < OVER_MIN_W or (a > 0) != (m > 0):
                self._over.pop(u.key, None)
                continue
            r = self._verlies(u.key, m, a)
            mo = m / (r or 1.0)
            if abs(m) <= (OVER_FACTOR * max(r, 1.0) if r else max(OVER_FACTOR, VERLIES_MAX)) * abs(a):  # (a ratio below 1 is a battery that was limited: what it gives now is not more than asked)
                self._over.pop(u.key, None)
                continue
            st = self._over.setdefault(u.key, [now, False])
            if not st[1] and now - st[0] >= OVER_S:
                st[1] = True
                self.actions.add(now, "volgt_niet", "levert meer dan gevraagd", why=f"gevraagd {a:+.0f} W, geleverd {mo:+.0f} W in opdrachtmaat (gemeten {m:+.0f} W aan de batterijkant), al {int(now - st[0])} s", unit=u.key)

    def _opdrachtmaat(self, r: Any, bat: float | None) -> float | None:
        """The measured battery power in the terms of the ask, for the chart: per unit with its own ratio (``_verlies``). Shows only."""
        ps = [(u.key, u.power_w) for u in r.units]
        if bat is None or not ps or any(p is None for _k, p in ps):
            return None if bat is None else bat / self.nom.ratio(bat)
        return sum(p / (self._verlies(k, p, 0.0) or 1.0) for k, p in ps)

    def _verlies(self, key: str, m: float, a: float) -> float | None:
        """Measured / asked of this battery in this direction at this power, as Pro learned and KEPT it (``powerlearn``, also after a restart); else the ratio the regulation learned
        since the start; None while neither is known. Only for judging and showing, the regulation does not use it."""
        r = self.power.ratio(key, powerlearn.CHARGE if m > 0 else powerlearn.DISCHARGE, abs(a) if a and (a > 0) == (m > 0) else abs(m)) if m else None
        if r is None and (n := self.nom.ratio(m)) != 1.0:
            r = n
        return r

    def _note_volgt(self, now: float, inp: Any, asked: dict[str, float], steering: bool) -> None:
        """A unit Pro steers that does something other than Pro asks: more than ``VOLGT_W`` apart (the measured power in the terms of the ask, also when the ask is rest), except a unit
        that gives less in the direction asked (a full or empty battery, a limit). An episode that lasts ``VOLGT_S`` gets one line in the action log and is what the message "volgt_niet" is made of. Nothing is steered by it."""
        ctl = {uc.key for uc in (self.intent.units if self.intent is not None else []) if uc.controlled and not uc.idle}
        if not steering:
            self._volgt.clear()
            return
        for u in inp.units:
            a, m = asked.get(u.key), u.power_w
            if a is None or m is None or u.key not in ctl:
                self._volgt.pop(u.key, None)
                continue
            r = self._verlies(u.key, m, a)
            mo = m / (r or 1.0)
            if a != 0 and abs(m) <= max(STIL_W, 0.1 * abs(a)):  # it stands still
                off = abs(a) > VOLGT_W and self._hoort_te_werken(u, a > 0)
            elif a != 0 and (a > 0) == (m > 0):  # the direction asked: less is a full or empty battery or a limit, more is the loss of the inverter up to what is normal for this battery
                off = abs(m) - abs(a) * (max(r, 1.0) + VERLIES_SPEL if r else VERLIES_MAX) > VOLGT_W
            else:
                off = abs(mo - a) > VOLGT_W
            st = self._volgt.get(u.key)
            if off:
                if st is None or now - st[1] > VOLGT_HOUD_S:
                    st = self._volgt[u.key] = [now, now, False, a, m]
                st[1], st[3], st[4] = now, a, m
                if not st[2] and now - st[0] >= VOLGT_S:
                    st[2] = True
                    self.actions.add(now, "volgt_niet", "volgt Pro niet", why=f"gevraagd {a:+.0f} W, geleverd {mo:+.0f} W in opdrachtmaat (gemeten {m:+.0f} W aan de batterijkant), al {int(now - st[0])} s", unit=u.key)
            elif st is not None and now - st[1] > VOLGT_HOUD_S:
                del self._volgt[u.key]

    @staticmethod
    def _hoort_te_werken(u: Any, laden: bool) -> bool:
        """Could this battery work in this direction: not (nearly) full or empty and not cold? Without a known level: no."""
        soc, temp = getattr(u, "soc", None), getattr(u, "temp_c", None)
        if soc is None or (temp is not None and temp < STIL_KOUD_C):
            return False
        hoog = min(float(getattr(u, "soc_max", 100.0)), float(getattr(u, "hoog_batt", None) or 100.0))  # also the highest level set in the battery itself: there it stops charging by itself
        return float(soc) <= hoog - STIL_SOC_PCT if laden else float(soc) >= float(getattr(u, "cutoff", 0.0)) + STIL_SOC_PCT

    def volgt_niet(self, now: float, na: float = 0.0) -> list[str]:
        """The units that do not follow Pro now (see ``_note_volgt``): off now or a moment ago, and for ``na`` seconds or longer."""
        return sorted(k for k, st in self._volgt.items() if now - st[1] <= VOLGT_HOUD_S and now - st[0] >= na)

    def volgt_episodes(self, now: float) -> list[tuple[float, float]]:
        """(since, last seen) of every battery that does not follow Pro for ``VOLGT_S`` or longer now: the limit of the message, for the share of the time that the steering worked."""
        return [(st[0], st[1]) for st in self._volgt.values() if now - st[1] <= VOLGT_HOUD_S and st[1] - st[0] >= VOLGT_S]

    def volgt_wat(self, key: str) -> tuple[float, float, bool] | None:
        """(asked W, measured W, whether it was still off at the last control step) of a unit that does not follow Pro; None when it does."""
        st = self._volgt.get(key)
        return None if st is None else (st[3], st[4], st[1] >= self._stap_t)

    def volg_ratio(self) -> tuple[float | None, float | None]:
        """What the batteries really give of what is asked, per direction (powerlearn.PowerBook.ratio), averaged over the units that have a value; None while none has."""
        r = self.reading
        out = []
        for d in (powerlearn.CHARGE, powerlearn.DISCHARGE):
            vals = [v for v in (self.power.ratio(u.key, d) for u in (r.units if r is not None else [])) if v is not None]
            out.append(round(sum(vals) / len(vals), 3) if vals else None)
        return out[0], out[1]

    def can_steer(self, key: str) -> bool:
        """A unit can be steered when the adapter names all four of its control entities. A battery Pro found by itself must also be confirmed by the user for this very device
        (``const.CONFIRM_UNIT_KEYS``); until then it stays in Shadow. The two units set up by hand are always confirmed."""
        return key not in self.pauze and self._mag_sturen(key) and self.dubbel_van(key) is None and not self.niet_alleen(key)

    def niet_alleen(self, key: str) -> bool:
        """A PowerOcean is steered only as the only battery of Pro (a paused one does not count): every change goes past its own mode, which regulates on the meter
        itself, and takes up to a minute, longer than the regulation of several batteries allows."""
        units = tuple(getattr(self.adapter, "units", ()))
        u = next((x for x in units if x.key == key), None)
        return getattr(getattr(u, "ext", None), "schrijfwijze", "") == "ocean" and any(x.key != key and x.key not in self.pauze for x in units)

    def dubbel_van(self, key: str) -> str | None:
        """The battery Pro steers instead of this one, because both hang on the same control; None = no other one. Two batteries on one control would each undo the command of the other, so
        Pro steers one: the one it holds now, else the first whose steer switch is on. Nothing is taken away: with the switch of that one off the other one gets its turn."""
        units = tuple(getattr(self.adapter, "units", ()))
        if len(units) < 2:
            return None
        if self._delers is None or self._delers[0] is not units and self._delers[0] != units:
            per = {u.key: aansturing.stuurgetallen_van(u) for u in units}
            self._delers = (units, {k: [x for x in per if per[x] & v] for k, v in per.items()})
        groep = self._delers[1].get(key) or []
        if len(groep) < 2:
            return None
        vast = set(self.gehouden())
        kan = [k for k in groep if k not in self.pauze and self._mag_sturen(k)]
        wie = next((k for k in kan if k in vast), None) or next((k for k in kan if bool(self.pro.get(STEER_UNIT_KEYS.get(k, ""), False))), None)
        return None if wie is None or wie == key else wie

    def terug_map(self) -> dict[str, dict[str, str | None]]:
        """The control entities Pro may write to when it hands back: the units it may steer, and a confirmed one that is held back since (``UnitExt.blok``): what Pro left on it goes."""
        return self.control_map(True)

    def terug_exts(self) -> dict[str, Any]:
        return {u.key: u.ext for u in getattr(self.adapter, "units", ()) if u.ext is not None and (self.can_steer(u.key) or self.geblokkeerd(u.key) or self.vrij_te_geven(u.key) or self.wijkt(u.key))}

    def vrij_te_geven(self, key: str) -> bool:
        """A paused battery Pro may still hand back (what Pro left on it goes): confirmed, steerable on its own, and no other battery that is steered hangs on the same control."""
        if key not in self.pauze or not self._mag_sturen(key):
            return False
        per = {u.key: aansturing.stuurgetallen_van(u) for u in getattr(self.adapter, "units", ())}
        return not any(per[key] & v and self.can_steer(k) and self.pro.get(STEER_UNIT_KEYS.get(k, ""), False) for k, v in per.items() if k != key)

    def wijkt(self, key: str) -> bool:
        """A confirmed PowerOcean that is not the only battery any more: what Pro left on it goes."""
        return self.niet_alleen(key) and self._mag_sturen(key)

    def geblokkeerd(self, key: str) -> bool:
        u = next((x for x in getattr(self.adapter, "units", ()) if x.key == key), None)
        return bool(u is not None and u.ext is not None and getattr(u.ext, "blok", "") and aansturing.kan_schrijven(u.ext) and self.confirmed(key))

    def _mag_sturen(self, key: str) -> bool:
        """This battery on its own, without looking at the others (see ``can_steer``)."""
        u = next((x for x in getattr(self.adapter, "units", ()) if x.key == key), None)
        if u is None:
            return True
        if u.ext is not None:  # a battery of another brand than Marstek: its own check of what its kind of control needs, and always the confirmation of the user
            return aansturing.can_steer(u.ext) and self.confirmed(key)
        if not (u.ctl_mode and u.ctl_action and u.ctl_charge_w and u.ctl_discharge_w):
            return False
        return not u.gevonden or self.confirmed(key)

    def exts(self) -> dict[str, Any]:
        """Per unit key the control description of the units of another brand than Marstek that Pro may write to (steerable and confirmed): empty for the two units set up by hand."""
        return {u.key: u.ext for u in getattr(self.adapter, "units", ()) if u.ext is not None and self.can_steer(u.key)}

    def commit_sent(self, sent: list[Any], now: float) -> None:
        """Note, per unit of another brand than Marstek, what was really written (the pace of the next writes follows from it). Called after the actuator sent the commands: a write that failed or was dropped is
        never noted, so it is tried again."""
        units = {uc.key: uc for uc in (self.intent.units if self.intent is not None else [])}
        for key in {c.unit for c in sent if c.unit}:
            if key in self.exts() and key in units:
                m = self.memos.setdefault(key, aansturing.Memo())
                m.commit(units[key].action, units[key].power_w, now)
                m.soc_doel = next((c.data["target_soc"] for c in sent if c.unit == key and "target_soc" in c.data), m.soc_doel)
                if profielen.rust_via_maxima(self.exts()[key]):
                    m.noteer([c for c in sent if c.unit == key], now)
        self.herhaald(sent, now)

    def herhaald(self, sent: list[Any], now: float) -> None:
        """Note the set points that were really sent, for a battery that wants them again (``Profile.herhaal_s``)."""
        for c in sent:
            ext = self.exts().get(c.unit)
            if profielen.herhaal_s(ext) is not None and c.entity_id in aansturing.instelpunten(ext):
                self.memos.setdefault(c.unit, aansturing.Memo()).gezonden[c.entity_id] = (float(c.data["value"]), now)

    def herhalen(self, now: float) -> list[executor.Command]:
        """The set points that have to be sent again now, with the same last value: only while Pro steers, for a unit it steers, and never for a battery that wants no repeat. Nothing is computed
        or regulated here: the pace of the regulation, its memory and the learning do not see it. Without a value of the grid meter or the charge level, in a power cut and when the control step itself stands still nothing
        is repeated: the battery then lets go by itself."""
        i, exts = self.intent, self.exts()
        if i is None or not self._stuurt or self.uitval_nu or not 0 <= now - self._stap_t <= HERHAAL_STIL_S or {"geen_netmeting", "soc_onbekend"} & set(i.reasons):
            return []
        out: list[executor.Command] = []
        for uc in i.units:
            ext = exts.get(uc.key)
            na = profielen.herhaal_s(ext)
            if na is None:
                continue
            m = self.memos.setdefault(uc.key, aansturing.Memo())
            if not uc.controlled:
                m.gezonden.clear()  # let go: an old value never comes back later
                continue
            if not self.can_steer(uc.key) or uc.key in self._stil or uc.key in self._uit:
                continue
            punten = aansturing.instelpunten(ext)
            if all(now - m.gezonden[e][1] < na - 0.5 if e in m.gezonden else False for e in punten):
                continue
            ws, nope = aansturing.writes_en_nope(uc.key, ext, uc.action, uc.power_w, self.state, self.attrs, now)
            wacht = {w.entity_id for w in ws}  # what differs from the wish now: its write is still to come
            if nope is not None or (ext.ctl.get("ctl_work_mode") in wacht):
                continue
            wil = (1.0 if uc.action == "charge" else -1.0 if uc.action == "discharge" else 0.0) * (1.0 if ext.teken_instelpunt == profielen.SIGN_CHARGE_PLUS else -1.0)
            for e in punten:
                v = m.gezonden[e][0] if e in m.gezonden else None if e in wacht else aansturing.num(self.state(e))  # not written by Pro yet, because it already was right: what it shows
                if v is not None and (v == 0 if not wil else v * wil >= 0):  # never keep a value alive that goes against the wish (a stop that did not arrive)
                    out.append(executor.Command(e, "number", "set_value", {"value": v}, f"{uc.key}: herhaald", uc.key))
        return out

    def control_map(self, terug: bool = False) -> dict[str, dict[str, str | None]]:
        """The control entities of the units Pro may write to. A battery Pro found by itself that is not confirmed (or has no control entities) is left out: no command, no release and no entry
        on the list of entities the actuator accepts can reach it, so it stays in Shadow whatever else happens (a stop, a switch back to Shadow, a restart)."""
        return {k: v for k, v in self.adapter.control_entities().items() if self.can_steer(k) or terug and (self.geblokkeerd(k) or self.vrij_te_geven(k) or self.wijkt(k))}

    def confirmed(self, key: str) -> bool:
        """Has the user confirmed that Pro may steer the battery Pro found behind this unit (the confirmation holds the id of that very device)?"""
        u = next((x for x in getattr(self.adapter, "units", ()) if x.key == key), None)
        if u is None or not u.gevonden:
            return True
        want = str(self.pro.get(CONFIRM_UNIT_KEYS.get(key, ""), "") or "")
        return bool(want) and want == " ".join(u.device_id.split())[:60]  # as the text setting keeps it (settings.validate): one line, 60 characters

    def _found_info(self, key: str) -> dict[str, Any]:
        """What the screens need to know about a unit: is it a battery Pro found by itself (``gevonden``), which device (``apparaat``), and has the user confirmed that Pro may steer it (``bevestigd``)."""
        u = next((x for x in getattr(self.adapter, "units", ()) if x.key == key), None)
        return {"gevonden": bool(u is not None and u.gevonden), "apparaat": "" if u is None else u.device_id, "naam": "" if u is None else u.name, "bevestigd": self.confirmed(key)}

    def control_step(self, now: float, steering: bool) -> tuple[executor.Intent | None, list[executor.Command]]:
        """The intent and the writes that would take the batteries there. Pure computation: nothing is sent from here."""
        self._stap_t = now
        net_weg = self.sources.power("net") is None
        melds = [offgrid.unit_meldt(self.state(u.status) if u.status else None, self.state(u.grid_fault) if u.grid_fault else None) or offgrid.meldt_los(self.state, u.noodstroom) for u in getattr(self.adapter, "units", ())]
        self.uitval_nu = self.uitval.actief(now, net_weg, melds)
        self._uitval_t = now
        self._stuurt = steering
        was = (self._ronde_nu(), self.maint_key)
        self._ronde_stap(now, steering)
        if (self._ronde_nu(), self.maint_key) != was and self._ronde_meer():
            self.read_battery(now)  # the reserve goes to the others, or back
        if self.uitval_nu:  # a power cut: the grid meter is gone and a battery says it is off the grid. Pro sends NOTHING, not even a stand-by: the battery runs its own emergency power.
            self.intent = executor.Intent(mode="stroomuitval", source="uitval", setpoint_w=0.0, reasons=["stroomuitval"],
                                          units=[executor.UnitCmd(u.key, "stop", 0, controlled=False, why="stroomuitval") for u in getattr(self.adapter, "units", ())])
            self.commands = []
            self.hist.set_doel(None, False)
            self.hist.set_regel(None, None)
            self.hist.set_gevraagd(None)
            self.hist.set_modus("rust")
            self._unit_since.clear()
            self._unit_idle.clear()
            self.nom.reset()
            self.nom_beurt.reset()
            self.memos.clear()
            if self.zelf.afbreken(now, telt=False) is not None:
                self.actions.add(now, "zelfcontrole", "zelfcontrole afgebroken", why="stroomuitval; telt niet als poging")
            return self.intent, []
        self._edges_update(now, steering)
        self._hangt_update(now, steering)
        if self.nom_meter():
            self._nom_voor(now, steering)
        self._stuurt = steering
        self._fasetest_beurt(now, steering)
        self._zelf_beurt(now, steering)
        inp = self.exec_input(now)
        if inp is None:
            self.intent, self.commands = None, []
            self.hist.set_doel(None, False)
            self.hist.set_regel(None, None)
            self.hist.set_gevraagd(None)
            self.hist.set_modus("rust")
            return None, []
        self._net_over = 0
        if steering:
            self._grens_meter(inp)
        self._overname_begin(now, inp, steering)
        self.intent = executor.decide(inp, self.nom, steering)
        self._overname_na(now, steering)
        if steering:
            for uc in self.intent.units:
                cur = self._unit_since.get(uc.key)
                if uc.action == "stop":
                    self._unit_since.pop(uc.key, None)
                elif cur is None or cur[0] != uc.action:
                    self._unit_since[uc.key] = (uc.action, now)
                if uc.idle:
                    self._unit_idle.setdefault(uc.key, now)  # the wait of 5 minutes starts at the first idle step
                else:
                    self._unit_idle.pop(uc.key, None)
        else:
            self._unit_since.clear()
            self._unit_idle.clear()
        self._note_tightness(now, inp, steering)
        by = {uc.key: uc for uc in self.intent.units}
        self.hist.set_regel(self.nom.parts() if self.intent.nom is not None else None, [live.stand(by.get(u.key)) for u in inp.units], self.intent.setpoint_w)  # (23-11-2026) the Live chart: the parts of the regulator and the stand per unit
        self.hist.set_doel(sum((c.power_w if c.action == "charge" else -c.power_w if c.action == "discharge" else 0) for c in self.intent.units), bool(self.ev.active) or self._on_purpose(self.intent))
        asked = {k: (c.power_w if c.action == "charge" else -c.power_w if c.action == "discharge" else 0) for k, c in by.items()}
        self.hist.set_gevraagd([asked.get(u.key) for u in inp.units])  # per unit what was asked, next to what was measured
        self.hist.set_modus(live.modus(self.intent))  # the strip under the Live chart: what Pro does as a whole
        asked = {k: w for k, w in asked.items() if by[k].why != "zelfcontrole"}  # the check judges by itself
        self._note_follow(now, inp, asked, steering)  # (23-11-2026) the grid is not the aim: import on purpose, the Live chart greys it out
        self._note_volgt(now, inp, asked, steering)  # (20-12-2026) a unit that does not do what Pro asks: the message "volgt Pro niet" and a line in the log
        if not steering:
            self.memos.clear()  # the pace of the writes counts only while Pro steers; a new start begins fresh
        else:
            self._tempo_schrijven()
        nope: list[dict[str, Any]] = []
        self.commands = [c for c in executor.commands(self.intent, self.control_map(), self.state, self.exts(), self.attrs, now, self.memos if steering else None, nope) if c.unit not in self._stil]
        if steering and self.opnieuw:
            self._schrijf_opnieuw(now)
        self.opnieuw = set()
        if steering:
            self._ocean_uitslag(now)
        if self.zelf.unit is not None and any(x["unit"] == self.zelf.unit for x in nope):  # the battery cannot take this order: as if it was refused
            self.zelf.verzonden(self.zelf.unit, False, now)
        self._meld_kan_niet(now, steering, nope)
        self._meld_ongeldig(now, steering)
        if self.wacht and "geen_eenheid" in self.intent.reasons:  # nothing left to steer because another party has it: say that
            self.intent.reasons = ["leverancier_nu" if r == "geen_eenheid" else r for r in self.intent.reasons]
        self.piek_alt = None
        if self.flanders and self.pro.get(CONF_RULE_PEAK, True) and inp.allowed_import_w is not None:  # what the peak rule changes right now
            alt = executor.decide(dataclasses.replace(inp, allowed_import_w=None, overname=copy.copy(inp.overname), stage=copy.deepcopy(inp.stage), ronde=None if inp.ronde is None else dataclasses.replace(inp.ronde, reg=copy.deepcopy(inp.ronde.reg))), copy.deepcopy(self.nom), steering)
            self.piek_alt = {"aan": True, "modus": alt.mode, "setpoint_w": alt.setpoint_w, "verschil_w": round(self.intent.setpoint_w - alt.setpoint_w)}
        return self.intent, self.commands

    def _ocean_uitslag(self, now: float) -> None:
        """A step of a PowerOcean that failed (``powerocean.stap`` wrote 0 already): stop steering it and say so, like a check that was not good. Where nothing of the sequence arrives
        (paused, away, not steered) it is forgotten, so it starts at the beginning next time."""
        by = {uc.key: uc for uc in (self.intent.units if self.intent is not None else ())}
        for key, ext in self.exts().items():
            m = self.memos.get(key)
            if ext.schrijfwijze != "ocean" or m is None:
                continue
            code = m.po.get("fout")
            if code:
                m.po.clear()
                if self.zelf.unit == key:
                    self.zelf.afbreken(now)
                self.zelf.einde = (key, "", [])
                self.zelf.bewaar(key, getattr(self._adapter_unit(key), "device_id", ""), "fout", powerocean.meldcode(code), now)
                self.actions.add(now, "zelfcontrole", "batterij deed niet wat gevraagd was", why=code, unit=key)
            elif key in self._stil or key not in by or not by[key].controlled:
                m.po.clear()

    def _overname_begin(self, now: float, inp: executor.ExecInput, steering: bool) -> None:
        """Did the batteries work on an order of the plan in the step before this one? Then the regulator, when it takes over now, knows what they did (``executor.Overname``)."""
        if not steering or not self.nom_meter() or inp.ronde is not None or inp.ontlast or inp.nom_stil or inp.proef is not None:
            self._overname = None
            return
        if self._plan_w is not None and now - self._plan_w[0] <= OVERNAME_VERS_S:
            som, keys = 0.0, [u.key for u in inp.units if u.steer and not u.ongeldig]
            for u in inp.units:
                if u.key in keys:
                    a, m = self._plan_w[1].get(u.key, 0.0), u.power_w
                    som += a if m is None or (a * m > 0 and abs(m - a) <= executor.KLAAR_DEEL * abs(a)) else m  # it follows: what was asked is what the grid sees (its own measurement has its losses in it)
            meter = float((self.nr.laatst or {}).get("tempo_s") or nomprofiel.BASIS_RONDE_S) + METER_LAAT_S
            self._overname = executor.Overname(som, now + (self.nr.reactie_s(now, keys) or nomprofiel.REACTIE_STANDAARD_S) + self.nom_ronde() + meter, meter)
        if self._overname is not None and now >= self._overname.tot:
            self._overname = None
        inp.overname = self._overname

    def _overname_na(self, now: float, steering: bool) -> None:
        """Keep what the plan asks of the batteries now; as long as the plan has them, no taking over is going on."""
        self._plan_w = None
        if not steering or self.intent is None:
            self._overname = None
        elif self.intent.nom is None:
            self._overname = None
            asked = {uc.key: uc.power_w if uc.action == "charge" else -uc.power_w if uc.action == "discharge" else 0.0 for uc in self.intent.units}
            if max((abs(w) for w in asked.values()), default=0.0) >= executor.MIN_W:
                self._plan_w = (now, asked)

    def _schrijf_opnieuw(self, now: float) -> None:
        """The whole command of the units in ``opnieuw`` as if nothing of it stands there yet: the control mode, the action and the power, in their normal order. The same wish as in this
        step, so the regulation does not notice; a control that already stands right only gets its own value again."""
        weer = self.opnieuw - self._stil - self._uit - {k for k, x in self.exts().items() if x.schrijfwijze == "ocean"}  # (its own sequence checks itself)
        ctl = self.control_map()
        ents = {e for k in weer for e in (ctl.get(k) or {}).values() if e}
        it = dataclasses.replace(self.intent, units=[uc for uc in self.intent.units if uc.key in weer])
        vers = {k: aansturing.Memo(soc_laag=m.soc_laag, soc_hoog=m.soc_hoog) for k, m in self.memos.items() if k in weer}  # nothing sent yet; the levels of the user stay
        vol = executor.commands(it, ctl, lambda e: None if e in ents else self.state(e), self.exts(), self.attrs, now, vers)
        heeft = {c.unit for c in vol}
        self.commands = [c for c in self.commands if c.unit not in heeft] + vol

    def _meld_kan_niet(self, now: float, steering: bool, nope: list[dict[str, Any]]) -> None:
        """A charge or discharge order that does not fit the number it must be written to (below its minimum, far above its maximum): nothing is written and it is told,
        once per unit and kind in the action log; the list stays in ``kan_niet`` for the overview and the report."""
        namen = {u.key: str(getattr(u, "name", "") or u.key) for u in getattr(self.adapter, "units", ())}
        self.kan_niet = [{**x, "naam": namen.get(x["unit"], x["unit"])} for x in nope]
        if not steering:
            self._kan_niet_gemeld = set()
            return
        nu = {(x["unit"], x["actie"]) for x in nope}
        for unit, actie in sorted(nu - self._kan_niet_gemeld):
            x = next(q for q in nope if q["unit"] == unit and q["actie"] == actie)
            self.actions.add(now, "wacht", "laden kan niet" if actie == "charge" else "ontladen kan niet", why=f"{x['entiteit']}: {x['gewenst']} valt buiten min {x['min']} en max {x['max']} van het instelpunt: niets geschreven", unit=unit)
        self._kan_niet_gemeld = nu

    def _meld_ongeldig(self, now: float, steering: bool) -> None:
        """One line in the action log when a unit is left out because of its values, and one when it counts again (only while Pro steers)."""
        if not steering:
            self._uit_gemeld = set()
            return
        for key in sorted(self._uit - self._uit_gemeld):
            self.actions.add(now, "wacht", "batterij ongeldig", why=f"waarde ontbreekt of kan niet kloppen, langer dan {ONGELDIG_NA_S:.0f} s: telt als 0 W en gaat op stop; de rest regelt door", unit=key)
        for key in sorted(self._uit_gemeld - self._uit - set(self._ongeldig_sinds)):
            self.actions.add(now, "wacht", "batterij weer geldig", unit=key)
        self._uit_gemeld = set(self._uit) | (self._uit_gemeld & set(self._ongeldig_sinds))

    def _note_tightness(self, now: float, inp: executor.ExecInput, steering: bool) -> None:
        """The measurement of how tight Nul op de Meter holds the grid (nomstat.py): only while Pro steers and the regulator works (a set-point of the regulator, a grid measurement)."""
        i = self.intent
        if not steering or i is None or i.nom is None or inp.grid_w is None or self.wacht:  # with another party on a battery the grid says nothing about how Pro regulates
            self.nomstat.last_t = None
            self.nr.niet_gemeten()
            return
        if self.nom_meter():  # (25-11-2026) the hour measurement of the fine tuning: only the seconds in which Nul op de Meter was really possible
            max_d = sum(u.max_discharge_w for u in inp.units if u.steer and not u.ongeldig)
            mogelijk = (i.mode == "zelfverbruik" and not self._on_purpose(i) and not self.ev.active and "proefstap" not in i.reasons
                        and not ({"soc_onder", "soc_boven", "afnamegrens", "exportgrens", "regel_ontladen", "auto_laadt", "auto_huis", "auto_uit_batterij"} & set(i.reasons)) and abs(i.setpoint_w) < max_d - 100.0)
            z = datetime.fromtimestamp(now, tijd.zone(self.tz))
            if not inp.nom_stil:
                self.nr.slinger(now, inp.grid_w, i.setpoint_w, self._bat_schatting(inp.battery_w), [uc.key for uc in i.units if uc.controlled and uc.action != "stop" and not uc.idle])
            if self.nr.meet(now, z.strftime("%Y-%m-%dT%H"), mogelijk, inp.grid_w, i.setpoint_w):
                self.wear.fijn = self.nr.to_dict()  # (29-11-2026) the counted hour is in the next write
        if self._sp_seen is None or abs(i.setpoint_w - self._sp_seen[0]) > 25.0:
            self._sp_seen = (i.setpoint_w, now)
        self.nomstat.hours = self.wear.nom
        li = self.last_in or {}
        bewust = self._on_purpose(i)  # import on purpose: the battery may not discharge now
        self.nomstat.sample(now, self.tz, inp.grid_w, li.get("sol"), li.get("ev"), i.setpoint_w, inp.battery_w, now - self._sp_seen[1], bewust, bool(self.ev.active))
        key = datetime.fromtimestamp(now, tijd.zone(self.tz)).strftime("%Y-%m-%dT%H")
        prev_acc = getattr(self, "_nom_acc_t", None)
        self._nom_acc_t = now
        dt_s = max(0.0, min(now - prev_acc, 120.0)) if prev_acc is not None and now > prev_acc else 0.0
        self._nom_acc.sample(key, dt_s, inp.grid_w, bewust, bool(self.ev.active))

    # ---- the regulation on the meter only
    def nom_meter(self) -> bool:
        return self.pro.get("nom_regelaar", executor.REGELAAR_METER) != executor.REGELAAR_SPRONG

    def _nom_keys(self) -> list[str]:
        r = self.reading
        keys = [u.key for u in (r.units if r is not None else []) if bool(self.pro.get(STEER_UNIT_KEYS.get(u.key, ""), False)) and not self.zelf_nodig(u.key)]
        return keys or [u.key for u in (r.units if r is not None else [])]

    def koppelingen(self) -> None:
        """The pace of each battery (``profielen.Tempo``); None = Marstek over RS485 or MQTT: the meter or its reaction."""
        self.nr.tempos = {u.key: profielen.tempo(u.ext) for u in getattr(self.adapter, "units", ()) if u.ext is None or profielen.tempo(u.ext) is not None}

    def _tempo_schrijven(self) -> None:
        """(1.2.1) Every battery is written in the round of the regulation. A test step goes as fast as the battery may, never faster; relief at a limit (``_grens``) never waits longer than in 1.2.0."""
        by = {uc.key: uc for uc in (self.intent.units if self.intent is not None else ())}
        rij = {u.key: u for u in (self.reading.units if self.reading is not None else ())}
        for key, ext in self.exts().items():
            m = self.memos.setdefault(key, aansturing.Memo())
            m.tempo_s = 0.0 if key in (self.nr.proef.unit, self.fasetest.unit, self.zelf.unit) or key in self.zelf.open else self.tempo_van(ext)
            self._grens(m, by.get(key))
            u = rij.get(key)
            if u is not None and profielen.stopknop(ext):  # where the battery stops by itself: the lowest and the highest level of the user (in a maintenance round its own highest one)
                m.soc_laag, m.soc_hoog = u.cutoff_own, max(u.soc_max, self._soc_hoog.get(key, 0.0))
            if u is not None and getattr(ext, "schrijfwijze", "") == "ocean":
                m.grens_w = (u.max_charge_w, u.max_discharge_w)  # the limits of the user: never asked more

    def _grens_meter(self, inp: executor.ExecInput) -> None:
        """The meter itself is over the limit (peak or feed-in): the regulator waits no longer than in 1.2.0 either (a step per 30 s, once the batteries could be written then). It counts where the
        executor cannot work the limit out by itself: a battery that reports no power, or feed-in while it charges.
        While relief waits for its write the regulator goes on from what was really written: from the limited value it would answer the same excess twice, and the batteries would give far too much."""
        s, grid = inp.s, inp.grid_w
        if grid is None or not self.nom_meter():
            return
        werkt = [self.memos.get(u.key) if (t := self.nr.tempos.get(u.key)) is not None and t.mee else None for u in inp.units if u.steer and not u.ongeldig and (inp.ronde is None or u.key != inp.ronde.key)]
        if werkt and all(m is not None and m.ts for m in werkt) and any(m.grens for m in werkt):
            self.nom.apply(sum(m.signed_w for m in werkt))
        if inp.allowed_import_w is not None and grid > inp.allowed_import_w:
            self._net_over = -1
        elif s.get("exportgrens_aan") and -grid > float(s.get("exportgrens_w", 500)):
            self._net_over = 1
        if not self._net_over or not s.get("nom_niet_voor"):  # 0: no battery with a pace of its own was written yet, or there is none (Marstek over RS485 or MQTT stays as it is)
            return
        rond, exts, eigen = nomprofiel.RONDE_MAX_S, self.exts(), self.nr.tempos
        # the first battery that may be written again counts (what the others cannot take yet is counted again from what was written); one that stopped starts at once, so there only its reaction is waited for
        s["nom_niet_voor"] = min(s["nom_niet_voor"], min((m.ts + (min(rond, self.nr._reactie(inp.now_ts, k)) if m.action == "stop" else max(rond, float(aansturing.kind_of(exts[k])["grens_s"]))) for k, m in self.memos.items()
                                                          if m.ts and k in exts and eigen.get(k) is not None and eigen[k].mee), default=0.0))
        if self.nom.next_round is not None and self.nom.last_t is not None:
            self.nom.next_round = min(self.nom.next_round, self.nom.last_t + rond)

    def _grens(self, m: aansturing.Memo, uc: executor.UnitCmd | None) -> None:
        """Is a limit hit (peak, feed-in, phase), and does this order give relief there: less power in the wrong direction than was written last? The regulator goes on from the limited
        value, so the limit is only seen for one step: it is kept (``Memo.grens``) until the relief is written or is not needed any more."""
        if uc is None:
            m.grens, m.haast = frozenset(), False
            return
        redenen, was = set(self.intent.reasons), m.signed_w
        richting = set(m.grens) | ({-1} if "afnamegrens" in redenen else set()) | ({1} if "exportgrens" in redenen else set()) | ({self._net_over} if self._net_over else set())
        laden, ontladen = self._fase_max.get(uc.key, (None, None))
        if laden is not None and was > laden + 1.0:
            richting.add(-1)
        if ontladen is not None and -was > ontladen + 1.0:
            richting.add(1)
        if w := self.fase.ontlast_w.get(uc.key):
            richting.add(-1 if w < 0 else 1)
        verschil = (uc.power_w if uc.action == "charge" else -uc.power_w if uc.action == "discharge" else 0.0) - was
        helpt = {r for r in richting if verschil * r > aansturing.WRITE_DIFF_W}
        m.haast = bool(helpt)
        m.grens = frozenset(richting if uc.key == self.nr.proef.unit else helpt)  # a test step hides the relief until it is broken off, one step later

    def _niet_voor(self, ronde: float) -> float:
        """The time from which every battery that makes the round may be written again (0 = there is none): the regulator takes its step together with the writes."""
        return max((m.ts + ronde for k, m in self.memos.items() if m.ts and self.nr.tempos.get(k) is not None and self.nr.tempos[k].mee), default=0.0)

    def nom_klaar(self, now: float) -> bool:
        """Is the next step of the regulator due (only asked when a battery with a pace of its own works)?"""
        nv = self._niet_voor(self.nom_ronde())
        return bool(nv) and self.nom.next_round is not None and now >= max(nv, self.nom.next_round)

    def vraag_noteren(self, keys: set[str], now: float) -> None:
        """Just before the orders are sent: the new ask, for the reaction time."""
        for uc in self.intent.units if self.intent is not None else ():
            if uc.key in keys and self.nr.tempos.get(uc.key) is not None:
                self.nr.vraag(uc.key, now, uc.power_w if uc.action == "charge" else -uc.power_w if uc.action == "discharge" else 0.0)

    def _bat_schatting(self, bat_w: float | None) -> float | None:
        """The power of all batteries; for one that reports none: what was asked of it."""
        if bat_w is not None or self.reading is None:
            return bat_w
        som = 0.0
        for u in self.reading.units:
            m = self.memos.get(u.key)
            if u.power_w is None and m is None:
                return None
            som += u.power_w if u.power_w is not None else m.power_w * {"charge": 1.0, "discharge": -1.0}.get(m.action, 0.0)
        return som

    def tempo_van(self, ext: Any) -> float:
        """The round in which this unit is adjusted (s); without the regulation on the meter alone a battery keeps the pace it starts with."""
        t = profielen.tempo(ext)
        return self.nom_ronde() if t is None or self.nom_meter() else t.start_s

    def nom_ronde(self) -> float:
        """The control round of Nul op de Meter (s); before the first calculation the standard of the batteries there are."""
        return float((self.nr.laatst or {}).get("ronde_s") or self.nr.ronde_begin())

    def leer_view(self, now: float) -> dict[str, Any]:
        """The view of the learning (the same shape as before: toestand, tekst, waarden, log, ...)."""
        if not self.nom_meter():
            return self.tuner.view()
        return self.nr.view(now, self._nom_keys(), datetime.fromtimestamp(now, tijd.zone(self.tz)).date().isoformat())

    def _nom_voor(self, now: float, steering: bool) -> None:
        """Before each control step: the situation of this moment, and the test step for the reaction time (only while Pro steers, every condition of reactietijd.mag_proefstap)."""
        self.koppelingen()
        r = self.reading
        grid = self.sources.power("net")
        li = self.last_in or {}
        self.nr.situatie.update(now, grid, li.get("sol"), r.power_w if r is not None else None)
        pt = self.quarter_point(now) or {}
        prev = self.intent
        socs = {u.key: u.soc for u in (r.units if r is not None else [])}
        pw = {u.key: u.power_w for u in (r.units if r is not None else [])}
        via_net = {u.key for u in getattr(self.adapter, "units", ()) if u.ext is not None and not battery.power_ids(u)}
        geschreven = {k: now - m.ts for k, m in self.memos.items() if m.ts}

        def ctx(unit: str) -> dict[str, Any]:
            return {"sturen": steering and self.fasetest.unit is None and not self.zelf.fase_mee_nu() and not self.zelf_nodig(unit) and not (self._ronde_nu() is not None and self._ronde_meer()), "blokkade": False, "stroomstoring": bool(self.uitval_nu), "auto_laadt": bool(self.ev.active),
                    "negatieve_prijs": any(pt.get(k) is not None and float(pt[k]) < 0 for k in ("buy", "sell")),
                    "piek_actief": bool(prev is not None and {"afnamegrens", "exportgrens"} & set(prev.reasons)), "netgrens_ruimte_w": None,
                    "modus": prev.mode if prev is not None else None, "soc": socs.get(unit), "vermogen_w": pw.get(unit), "bronnen_vers": grid is not None and (unit in via_net or pw.get(unit) is not None),
                    "via_net": unit in via_net, "sinds_schrijven_s": geschreven.get(unit),
                    "net_afwijking_w": grid, "kwaliteit_ok": prev is not None and prev.nom is not None, "sinds_handmatig_s": None}

        self.nr.proef_beurt(now, steering, datetime.fromtimestamp(now, tijd.zone(self.tz)).strftime("%Y-%m-%d"), self._nom_keys(), ctx)

    @staticmethod
    def _on_purpose(i: executor.Intent) -> bool:
        return i.mode in ("laden_zon", "stand_by", "stop", "laden_net") or any(r in i.reasons for r in ("soc_onder", "regel_ontladen", "auto_laadt", "auto_huis", "auto_uit_batterij", "soc_onbekend", "geen_eenheid", "leverancier_nu", "fase_ontlasten"))

    def tune(self, now: float) -> None:
        """Every quarter: let Pro learn and adjust its own regulation (nomleer.Tuner). A step is never started while the car charges or the quarter is on purpose; the hours of the measurement that
        count are the calm ones (see nomleer.score)."""
        z = datetime.fromtimestamp(now, tijd.zone(self.tz))
        r = self.reading
        alle = self.reading_alle  # a pause is no other set of batteries: what was learned stays
        sig = ",".join(sorted(f"{u.key}:{round(u.nominal, 1)}" for u in (alle.units if alle is not None else [])))
        i = self.intent
        cur_key = z.strftime("%Y-%m-%dT%H")
        action = self.result.points[0]["action"] if self.result is not None and self.result.points else "?"
        self._nom_acc.add_plan(action, cur_key)  # (23-11-2026) with the hour: the first control steps of the new hour have already started a new accumulator
        trial_snap = copy.deepcopy(self.tuner.trial) if self.tuner.trial else None
        tuner_state = self.tuner.state
        if not self.nom_meter() and not self.wacht:  # (25-11-2026) on the meter only the four values of the old regulation do nothing: their learning is stilgezet (the values stay stored)
            self.tuner.feed(now, self.wear.nom, cur_key, z.month, sig, bool(self.ev.active), bool(i is not None and self._on_purpose(i)))
        self.wear.tuner = self.tuner.to_dict()
        self.wear.fijn = self.nr.to_dict()
        prev_key = getattr(self, "_nom_hist_key", None)
        self._nom_hist_key = cur_key
        if prev_key is not None and prev_key != cur_key and prev_key in self.wear.nom and self.pro.get(CONF_NOM_HIST, True):
            self.nomhist.close_hour(prev_key, self.wear.nom[prev_key], self._nom_acc, tuner_state, trial_snap)
            self.nomhist.prune(now)
            self._nom_hist_dirty = True

    def geleerd(self) -> bool:
        """Is there anything ``reset_tuner`` would throw away: values of the learning that differ from the standard, or a fine tuning per situation."""
        leeg = type(self.tuner)()
        return self.tuner.values != leeg.values or self.tuner.state != leeg.state or bool(self.nr.fijn.sets)

    def reset_tuner(self, now: float) -> None:
        """Terug naar standaard: the standard values, learning from the beginning (a line in the log)."""
        self.tuner.reset(now)
        self.wear.tuner = self.tuner.to_dict()
        self.nr.reset(now)  # (25-11-2026) the fine tuning per situation too
        self.wear.fijn = self.nr.to_dict()

    def rules_view(self) -> list[dict[str, Any]]:
        """Per rule: on or off, and what Pro would do (and what it would cost or gain) with the rule the other way round."""
        out = []
        v = self.result.variants if self.result is not None else {}
        now_action = self.result.points[0]["action"] if self.result is not None and self.result.points else None
        for rule in (CONF_RULE_CHARGE, CONF_RULE_HOLD, CONF_RULE_DISCHARGE, CONF_RULE_FEED_IN):
            on = bool(self.pro.get(rule, True))
            e = v.get(rule)
            if self.fixed_contract():
                continue  # a fixed contract: Pro does what Nul op de Meter does, so these rules of the plan do not exist (only the car rule and peak shaving, below)
            out.append({"regel": rule, "aan": on, "nu": now_action, "anders_actie": e["actie"] if e else None, "verschil_eur": e["verschil_eur"] if e else None})
        if self.flanders:
            out.append({"regel": CONF_RULE_PEAK, "aan": bool(self.pro.get(CONF_RULE_PEAK, True)), "nu": self.intent.mode if self.intent else None,
                        "anders_actie": self.piek_alt["modus"] if self.piek_alt else None, "verschil_w": self.piek_alt["verschil_w"] if self.piek_alt else None})
        return out

    def release_commands(self, only: set[str] | None = None, reset: bool = True) -> list[executor.Command]:
        if reset:
            self.nom.reset()
            self.nom_beurt.reset()
        if self.uitval_nu:
            return []  # a power cut: nothing is written, not even the release (the battery runs its own emergency power)
        if only is not None:
            return executor.release_commands(self.terug_map(), self.state, only, self.terug_exts(), self.attrs)
        return executor.release_commands(self.control_map(), self.state, only, self.exts(), self.attrs)

    def control_view(self, requested: str, active: str, blockers: list[str], waiting: list[dict[str, Any]] | None = None, sturing: dict[str, Any] | None = None) -> dict[str, Any]:
        i = self.intent
        base = {"kan_niet": list(self.kan_niet), "stuurmodus": requested, "actief": active, "blokkades": blockers, "wacht": list(waiting or []), "sturing": sturing or {"totaal": 0, "gestuurd": 0, "niet": []}, "geen_batterij": not getattr(self.adapter, "units", ())}  # geen_batterij: Pro has no battery (none found, none set up by hand): the screen says so  # wacht: batteries that are away for a moment while Pro keeps steering
        if i is None:
            return {"state": None, **base, "reden": self.plan_meta.get("reden") or "geen gegevens"}
        base["uitval"] = self.uitval.view(getattr(self, "_uitval_t", time.time())) if self.uitval_nu else None  # (23-11-2026) a power cut now (or the wait after it): Pro sends nothing
        return {"state": i.mode, **base, "bron": i.source, "setpoint_w": i.setpoint_w, "redenen": list(i.reasons), "scenario": live.modus(i),  # (26-11-2026) the scenario in plain words (Meters, Komend kwartier)
                "eenheden": [{"id": u.key, "actie": u.action, "vermogen_w": u.power_w, "gestuurd": u.controlled, "reden": u.why} for u in i.units], "nom": i.nom, "auto": self.ev_view(), **({"voorrang": self.voorrang_view()} if self.sources.ems_voorrang is not None and (getattr(self, "voorrang", None) or {}).get("coordinatie") else {}),
                "commandos": [{"entiteit": c.entity_id, "dienst": f"{c.domain}.{c.service}", "waarde": c.data.get("value", c.data.get("option")), "waarom": c.why}
                              for c in self.commands],
                "regels": self.rules_view(), "nom_strak": self.nomstat.rows(), "nom_dagen": self.nomstat.days(), "nom_leren": self.leer_view(time.time())}

    def voorrang_view(self) -> dict[str, Any]:
        """For the board: who has priority now (auto / thuisbatterij / geen), where it comes from (ems | eigen) and the reason of the coordination; own rule = no usable answer of the coordination."""
        v = getattr(self, "voorrang", None) or {}
        regel = {"ev": "auto", "thuisbatterij": "thuisbatterij", "beide": "beide", "geen": "geen"}.get(v.get("regel"), "eigen")
        return {"regel": regel, "bron": v.get("bron") or "eigen", "reden": v.get("reden") or "", "auto_laadt": bool(self.ev.active)}

    # ---- views for the sensors
    @staticmethod
    def _plan_row(p: dict[str, Any]) -> list[Any]:
        return [p["t"], p["buy"], p["sell"], p["use"], p["solar"], p["dk"], p["action"], p["level"], p["soc"], p["net"], p["cost"]]

    def _terug_stap(self, now: float, net: float | None, sol: float | None, bat: float | None, ev: float | None) -> None:
        """Keep what is known about the direction of the meter, and watch a one-way meter that stays at 0. The base load is the lowest learned hour: the learned midday use is not to be
        trusted with such a meter, it holds what really went to the grid."""
        src = self.sources
        if self.export.net_negatief and not src.net_negatief:
            src.net_negatief = self.export.net_negatief
        self.export.net_negatief = src.net_negatief or None
        main = str(self.pro.get(CONF_SENSOR_NET) or "")
        basis = min((x for x in self.profile.uur if isinstance(x, (int, float)) and x > 0), default=300.0)
        over = (sol or 0.0) - (bat or 0.0) - max(ev or 0.0, 0.0) - basis
        src.terug.stap(now, net, over, bool(main) and src.net_negatief != main and not src.net_terug() and src.read("net").entiteit == main)

    def geschiedenis_ids(self) -> dict[str, Any]:
        """(1.1.0) The entities whose history fills the gap after a start: grid, solar, and per battery the state of charge and (when one entity gives it) the power with its sign; the capacity per battery."""
        r = self.reading
        cap = {u.key: float(u.capacity_kwh) for u in r.units} if r is not None and r.units else {}
        net = self.sources.read("net").entiteit or None
        zon = (self.sources.read("zon").entiteit or None) if self.sources.has("zon") else None
        eenh = []
        for u in getattr(self.adapter, "units", ()):
            ext = getattr(u, "ext", None)
            ok = ext is None or (not getattr(ext, "power_charge", None) and not getattr(ext, "power_discharge", None) and bool(getattr(ext, "power_sign", 0)))
            tel = (self.sources.pv_map.get(u.power) or ((), ()))[0]
            if tel and self.sources.zon_batterij().get(u.key, (None, False))[1]:
                eenh.append({"key": u.key, "pv": tel})
            else:
                eenh.append({"key": u.key})
            eenh[-1].update({"ac": self.ac_map.get(u.power), "soc": u.soc, "power": u.power if ok and u.power else None, "teken": float(getattr(u, "power_sign", 1.0) if ext is None else getattr(ext, "power_sign", 1.0))})
        ids = {"net": net, "zon": zon, "eenheden": eenh, "cap": cap}
        if self.sources.read("net").tweede:
            ids["net_terug"] = self.sources.read("net").tweede
        return ids

    def geschiedenis_toepassen(self, now: float, reeksen: dict[str, list[tuple[float, float]]]) -> dict[str, int]:
        """(1.1.0) Fill the gap with the series from the history (key = entity id, W / %): the points of the last 30 minutes and the quarters of the last 24 hours that Pro has no row for. What cannot be found stays empty."""
        ids = self.geschiedenis_ids()
        net, zon = reeksen.get(ids["net"] or "", []), (reeksen.get(ids["zon"]) if ids["zon"] else None)
        if ids.get("net_terug"):
            net = geschiedenis.verschil(net, reeksen.get(ids["net_terug"], []))
        eenh = [[(t, v * e["teken"]) for t, v in reeksen.get(e["power"] or "", [])] for e in ids["eenheden"]]
        eigen = [reeksen.get(x, []) for e in ids["eenheden"] for x in e.get("pv", ())]
        if eigen:  # solar panels on a battery count as solar
            zon = geschiedenis.som(([zon or []] if ids["zon"] else []) + eigen)
        n_live = 0
        if net and (not ids["eenheden"] or all(e["power"] for e in ids["eenheden"])):
            def netkant(i: int, p: float, t0: float, t1: float) -> float:  # the same as in ``sample``, with the history of the AC sensor
                e = ids["eenheden"][i]
                eigen = [geschiedenis.gemiddeld(reeksen.get(x, []), t0, t1) for x in e.get("pv", ())]
                return self._netkant_w(e["key"], p, geschiedenis.gemiddeld(reeksen.get(e.get("ac") or "", []), t0, t1), 0.0 if any(x is None for x in eigen) else sum(eigen))

            n_live = self.hist.voorvullen(geschiedenis.live_punten(net, zon, eenh, now - live.HIST_S, now, netkant), now)
        have = {int(r["t"]) for d in sorted(self.shadow.days)[-3:] for r in self.shadow.days[d]}
        nu = int(now // QUARTER) * QUARTER
        soc = {e["key"]: reeksen.get(e["soc"] or "", []) for e in ids["eenheden"] if e["key"] not in self.pauze}
        gat = geschiedenis.kwartieren(zon, soc, ids["cap"], nu - 96 * QUARTER, nu, have)
        self.herstel = {t: v for t, v in gat.items()}
        self.herstel_nr += 1
        return {"live": n_live, "kwartieren": len(gat)}

    def past_view(self, now: float) -> list[list[Any]]:
        """The settled quarters of the last 24 hours for the chart: [start, stored kWh at the start (measured), expected stored kWh at the END, what Pro really did]. A missing quarter is left out."""
        nu = int(now // QUARTER) * QUARTER  # only quarters that are over
        rows = [[r["t"], r.get("rl"), r.get("vw"), r.get("ra")] for d in sorted(self.shadow.days)[-3:] for r in self.shadow.days[d] if nu - 96 * QUARTER <= r["t"] < nu]
        have = {x[0] for x in rows}
        rows += [[t, v["rl"], None, v.get("ra")] for t, v in self.herstel.items() if t not in have and v.get("rl") is not None and nu - 96 * QUARTER <= t < nu]  # (1.1.0) from the history of Home Assistant
        return sorted(rows)

    def past_prices(self, now: float) -> list[list[Any]]:
        """(1.0.5) What a kWh cost in the last 24 hours, for the price line of the chart: [quarter start, EUR/kWh], up to and including the quarter now. A settled quarter keeps the price it was
        valued with; any other quarter is worked out from the prices Pro itself keeps (``raw``). No price known: left out."""
        nu = int(now // QUARTER) * QUARTER
        uit = {r["t"]: r["buy"] for d in sorted(self.shadow.days)[-3:] for r in self.shadow.days[d] if nu - 96 * QUARTER <= r["t"] <= nu and r.get("buy") is not None}
        model = self.price_model()
        for t in range(nu - 96 * QUARTER, nu + QUARTER, QUARTER):
            if t in uit:
                continue
            raw = self.raw.get(t)
            if model.contract == prices.CONTRACT_DYNAMIC and raw is None and not (model.own_buy and t in model.own_buy):  # past line: the own purchase price alone is enough
                continue
            uit[t] = round(prices.prices_at(model, t, raw)[0], 5)
        return [[t, uit[t]] for t in sorted(uit)]

    def past_solar(self, now: float) -> list[list[Any]]:
        """(1.0.7) What the solar panels delivered in the last 24 hours, for the chart, like the prices: [quarter start, kW]. Only settled quarters with a measured solar value (``sol``, kWh of the quarter, x 4 = kW)."""
        nu = int(now // QUARTER) * QUARTER
        rows = [[r["t"], round(float(r["sol"]) * 4, 3)] for d in sorted(self.shadow.days)[-3:] for r in self.shadow.days[d] if nu - 96 * QUARTER <= r["t"] < nu and r.get("sol") is not None]
        have = {x[0] for x in rows} | {int(r["t"]) for d in sorted(self.shadow.days)[-3:] for r in self.shadow.days[d]}
        rows += [[t, v["kw"]] for t, v in self.herstel.items() if t not in have and v.get("kw") is not None and nu - 96 * QUARTER <= t < nu]
        return sorted(rows)

    def settings_view(self) -> dict[str, Any]:
        """The settings in use, for the read-only overview in the card (the form lives in the integration's Configure screen)."""
        x, sp = self.pro_nu(), self.spec
        out: dict[str, Any] = {"contract": str(x.get(CONF_CONTRACT)), "land": self.country, "vlaanderen": self.flanders,
                               "rendement": round(self.round_trip(time.time()) * 100, 1), "prijsverschil": self.spread_ct(),
                               "marge": _f(x.get(CONF_MARGIN), 0.0), "contract_start": str(x.get(CONF_CONTRACT_START) or "") or None}
        if out["contract"] == "vast":
            out["tarief"] = str(x.get(CONF_TARIFF))
            out["prijzen"] = ({"dag": _f(x.get(CONF_PRICE_DAY), 0), "nacht": _f(x.get(CONF_PRICE_NIGHT), 0), "nacht_van": self.night_hours()[0],
                               "nacht_tot": self.night_hours()[1], "weekend_dal": self.weekend_dal()}
                              if self.contract() == prices.CONTRACT_DAYNIGHT else {"vast": _f(x.get(CONF_PRICE_FIXED), 0)})
            out["terugleverprijs"] = _f(x.get(CONF_FEED_IN_PRICE), 0)
        else:
            out["prijzen"] = {"basis": str(x.get(CONF_PRICE_BASIS)), "btw": _f(x.get(CONF_VAT), 21), "opslag": _f(x.get(CONF_STORAGE_FEE), 0),
                              "toeslag": round(prices.toeslag(self.price_model(), datetime.fromtimestamp(time.time(), tijd.zone(self.tz))), 5), "bonus": _f(x.get(CONF_FEED_IN_BONUS), 0),
                              "belasting": self.energy_tax_now(), "opslag_pct": _f(x.get(CONF_FEED_IN_MARKUP), 0)}
        if sp is not None:
            out["batterij"] = {"soc_min": round(sp.soc_min, 1), "soc_max": round(sp.soc_max, 1), "laden_kw": round(sp.max_charge_kw, 2),
                               "ontladen_kw": round(sp.max_discharge_kw, 2), "capaciteit_kwh": round(sp.capacity_kwh, 2),
                               "bruikbaar_kwh": round(self.reading.usable_kwh, 2) if self.reading is not None else round(sp.usable, 2)}
            if self.reading is not None and self.reading.units:  # (23-12-2026) ``soc_min`` is where the plan stops, with the reserve and the margin in it; the report says the own lowest level and the reserve apart
                us = self.reading.units
                out["batterij"].update(soc_min_eigen=round(sum(u.capacity_kwh * u.cutoff_own for u in us) / max(sum(u.capacity_kwh for u in us), 1e-9), 1), reserve_kwh=round(sum(u.reserve_kwh for u in us), 2))
        if self.flanders:
            out["limiet_kw"] = round(self.target_w() / 1000, 2)
            out["piek_kw"] = round(self.month_peak()[0] / 1000, 2)
            out["tarief_kw_jaar"] = _f(x.get(CONF_CAP_TARIFF), 0)
        return out

    def _hp_view(self, house_w: float | None) -> dict[str, Any]:
        """The heat pump, part of the house use: shown apart, never more than the house itself. It changes nothing of what is learned, planned or steered."""
        eid = str(self.pro.get(CONF_SENSOR_HP) or "")
        if not eid:
            return {}
        v = battery._watts(self.state, eid, self.attrs)
        if v is not None:
            v = max(v, 0.0) if house_w is None else min(max(v, 0.0), max(house_w, 0.0))
        return {"wp_w": None if v is None else round(v)}

    def afwijkend_t(self) -> list[Any]:
        """The start of every quarter in which Pro steers differently from Nul op de Meter: the chart colours these and the shared plan marks them (``prijsverschil.bijgestuurd``).
        From the same figures as the chart draws: the levels as ``plan_view`` gives them and the usable charge now."""
        r = self.result
        if r is None or not r.ok:
            return []
        ref = [{"t": p["t"], "action": p["action"], "level": round(p["level"], 3)} for p in r.referentie]
        return [q["t"] for q in prijsverschil.bijgestuurd(r.points, ref, self.usable_kwh(), float((r.vergelijking or {}).get("start_verschil_kwh") or 0.0), self.floor_kwh() or 0.0)]

    def plan_view(self) -> dict[str, Any]:
        r = self.result
        if r is None or not r.ok:
            return {"state": None, "reden": self.plan_meta.get("reden") or "geen plan", "instellingen": self.settings_view(), "leren": self.learning_view(),
                    "onder_kwh": self.floor_kwh(), "advies": self.advice_view(), **self.extra_view(),
                    "prijsbron_info": getattr(self, "price_info", {}), **({"geen_prijzen": pricesrc.no_price_text(*self.price_problem)} if self.plan_meta.get("reden") == "geen prijzen" else {}),
                    # the screens say why there is no plan from this same field
                    **({"geen_prijzen": ALLES_OP_PAUZE} if self.plan_meta.get("reden") == "alles op pauze" else {})}
        return {"instellingen": self.settings_view(), "leren": self.learning_view(),
            "state": r.points[0]["action"] if r.points else None,
            "punten": [self._plan_row(p) for p in r.points], "afwijkend": self.afwijkend_t(),
            "kosten_plan": r.cost_plan, "kosten_geen": r.cost_none, "kosten_zelf": r.cost_self,
            "besparing_geen": round(r.cost_none - r.cost_plan, 4), "besparing_zelf": round(r.cost_self - r.cost_plan, 4),
            "drempelkosten": r.wear, "eindwaarde": round(r.end_value, 4), "eindlading": round(r.end_level, 3), "stap": round(r.step, 4),
            "vergelijking": self.result.vergelijking, "verwacht_nu_kwh": self._expected_levels.get(int(time.time() // QUARTER * QUARTER)), "advies": self.advice_view(), "referentie": [[p["t"], p["action"], round(p["level"], 3), round(p["cost"], 5), round(p.get("zonder", 0.0), 5)] for p in self.result.referentie], "onder_kwh": self.floor_kwh(),
            "contract": self.contract(), "berekend": self.plan_meta.get("berekend"), "kwartieren": self.plan_meta.get("kwartieren"),
            "prijsverschil_nu": self.price_gap_view(), **self.extra_view(), "onderhoud": self.maint_view(), "prijsbron": self.own_view(), "prijsbron_info": getattr(self, "price_info", {}), "inhoud": self.content_view(), "terug": self.past_view(time.time()), "terug_prijs": self.past_prices(time.time()), "terug_zon": self.past_solar(time.time()),
        }

    def vrijgave_stap(self, now: float, qs: list[Any], prm: Any, level0: float | None, spec: Any = None) -> None:
        """(1.1.0, experiment) The release for the car tonight, in its own try: a fault here never touches the plan or the steering. The last answer stays when there is none now."""
        if self.zonder_auto():  # (1.1.2) no charger and no EV-Control Pro: no release is calculated
            self.vrijgave = {}
            return
        try:
            m = self.price_model()
            weg = ems_koppeling.prijs_ontbreekt(m.contract, self.basis_van_bron(m), m.storage_fee, m.energy_tax, m.vat, m.price_fixed, m.price_day, m.price_night)
            res = vrijgave.bereken(qs, spec or self.planning_spec(), level0, now, self.tz, float(prm.threshold), weg or "", self.nacht_uren(now))
            res["bijgewerkt"] = datetime.fromtimestamp(now, tijd.zone(self.tz)).isoformat()
            if res.get("geblokkeerd"):
                self.vrijgave = {**self.vrijgave, "geblokkeerd": res["geblokkeerd"]}
            else:
                self.vrijgave = res
        except Exception:  # noqa: BLE001 - never the plan
            _LOGGER.exception("Batterijplan Pro: the release for the car could not be calculated")

    def eigen_terugprijs(self, now: float, bonus: bool) -> float | None:
        """Pro's own feed-in price (EUR/kWh) of the quarter that runs now, for the solar surplus; ``bonus``: the supplier says the bonus counts now. None = no dynamic price known."""
        model = self.price_model()
        qs0 = prices.quarter_start(now)
        raw = self.raw.get(qs0)
        if model.contract != prices.CONTRACT_DYNAMIC or raw is None:
            return None
        return float(prices.prices_split(model, qs0, raw, bonus)[2])

    def saldering_nu(self, now: float) -> float:
        """What saldering adds to Pro's own feed-in price of the quarter now (EUR/kWh): the energy tax back and, since 22-12-2026, the VAT over market price and add-on: the supplier shows its price without both.
        0 outside saldering or when the own consumption is used up. With an own price sensor for feed-in only the energy tax, as before: what that sensor holds is not known."""
        model, qs0 = self.price_model(), prices.quarter_start(now)
        raw = self.raw.get(qs0)
        if raw is None or (model.own_sell is not None and qs0 in model.own_sell):
            return float(prices.eb_terug(model, datetime.fromtimestamp(qs0, tijd.zone(self.tz))))
        return float(prices.saldering_deel(model, qs0, raw))

    def zonbijst_st_nu(self, now: float) -> dict[str, Any]:
        """The look at the sun of today against the forecast, fresh (the half hours that are over change every half hour; cheap)."""
        return self.zonbijst.status(now, self.pv_kw_ruw, self.tz)

    @staticmethod
    def balk_view(u: Any, marge_pct: float) -> dict[str, Any]:
        """(1.1.2) The compartments of the bar of one battery in the window Batteries, in % of its capacity, from what Pro counts with (the card only draws them): ``ondergrens`` (the lowest level of the battery
        itself, 10 % when it does not give one: ``geen_ondergrens``), ``reserve`` (its share of the minimum reserve), ``marge`` (the safety margin, drawn up to the tick), then free up to ``hoog``; ``stop`` is where the control really
        stops: the lowest level of Pro. A compartment of 0 is not drawn."""
        cap = float(u.capacity_kwh)
        res = round(u.reserve_kwh * 100 / cap, 2) if cap > 0 else 0.0
        ond = round(max(float(u.cutoff) - res, 0.0), 2)
        hoog = round(min(float(u.soc_max), 100.0), 2)
        stop = round(min(ond + res + max(min(marge_pct, hoog - ond - res), 0.0), 100.0), 2)
        marge = round(max(min(stop - ond - res, hoog - ond - res), 0.0), 2) if marge_pct > 1e-9 else 0.0  # the compartment of the margin runs up to the tick; no margin set: no compartment
        return {"ondergrens": ond, "reserve": res, "marge": marge, "hoog": hoog, "stop": stop, "geen_ondergrens": u.bron.get("soc_min") == "onbekend"}

    def zonder_view(self, now: float) -> list[dict[str, Any]]:
        """(1.1.2) The batteries Pro plans without: gone for longer than ``ZONDER_MELD_S`` (a short blink is not told). Shown in the overview and the report."""
        namen = {u.key: str(getattr(u, "name", "") or u.key) for u in getattr(self.adapter, "units", ())}
        return [{"id": k, "naam": namen.get(k, k), "sinds": int(self._ongeldig_sinds.get(k, now))} for k in sorted(self.weg_nu) if now - self._ongeldig_sinds.get(k, now) >= ZONDER_MELD_S]

    def extra_view(self) -> dict[str, Any]:
        """(1.1.0) What the report shows besides the plan: the adjustment of the solar forecast, the hidden options that are on."""
        try:
            st = self.zonbijst_st_nu(time.time()) if self.pv_kw_ruw else (self.zonbijst_st or {})  # fresh: the half hours that are over change every half hour, the last plan can be older
        except Exception:  # noqa: BLE001
            st = self.zonbijst_st or {}
        out: dict[str, Any] = {"zon_bijstelling": {k: st.get(k) for k in ("factor", "actief", "gemeten_kwh", "voorspeld_kwh", "verhouding", "dag_kwh")}}
        out["zonder"] = self.zonder_view(time.time())
        try:  # (1.1.0) for the chart: the solar of today so far and the forecast for the whole day (kWh), and, when the forecast is adjusted, the original forecast per quarter (the adjusted one is the plan's)
            now = time.time()
            zone = tijd.zone(self.tz)
            dag = datetime.fromtimestamp(now, zone).date()
            tot_nu = sum(r[1] for r in self.past_solar(now) if datetime.fromtimestamp(r[0], zone).date() == dag) * 0.25
            dagk = st.get("dag_bijgesteld_kwh") if st.get("actief") else st.get("dag_kwh")
            out["zon_dag"] = {"tot_nu_kwh": round(tot_nu, 2), "verwacht_kwh": dagk, "bijgesteld": bool(st.get("actief"))}
            q_nu = int(now // QUARTER) * QUARTER
            q_dag0 = int(datetime(dag.year, dag.month, dag.day, tzinfo=zone).timestamp())
            voor_nu = sum(inputs.solar_kw_at(self.pv_kw_ruw, t) * 0.25 for t in range(q_dag0, q_nu, QUARTER))  # the same quarters as "so far": what was forecast for them
            out["zon_bijstelling"].update({"tot_nu_kwh": round(tot_nu, 2), "voorspeld_tot_nu_kwh": round(voor_nu, 2)})  # (18-12-2026) the same numbers as the main card shows
            nu = int(now // QUARTER) * QUARTER
            dag0 = int(datetime(dag.year, dag.month, dag.day, tzinfo=zone).timestamp())
            toen = {int(r["t"]): float(r["zv"]) for d in sorted(self.shadow.days)[-2:] for r in self.shadow.days[d] if r.get("zv") is not None}
            zv = []
            for t in range(dag0, nu, QUARTER):  # today from midnight: the forecast as it was when the quarter was over, else the latest one
                v = toen.get(t)
                if v is None and self.pv_kw_ruw:
                    v = float(self.pv_kw_ruw.get(t // 1800 * 1800, 0.0) or 0.0)
                if v is not None:
                    zv.append([t, round(v, 3)])
            out["zon_ruw"] = zv
        except Exception:  # noqa: BLE001 - only for the picture
            _LOGGER.debug("Batterijplan Pro: the solar of today could not be summed", exc_info=True)
        if self.terugprijs.sensor:
            out["terugprijs"] = self.terugprijs.status()
        if self.vrijgave and not self.zonder_auto():
            out["vrij_voor_auto"] = self.vrijgave_view()
        namen = sorted(k for k, v in self.lab.items() if v)
        if namen:
            out["lab"] = {"aan": namen, "terug_kwartieren": int(getattr(self, "terug_aantal", 0) or 0)}
        return out

    def maint_view(self) -> dict[str, Any] | None:
        """The planned maintenance charge for the briefing: the day, the quarters in which Pro charges from the grid for it (none: the sun does it) and where the charge comes from, which is why this moment
        is the cheapest ("zon", "net", "beide"). While Pro waits for the prices of tomorrow only ``wacht``: until when at the latest. None = nothing due."""
        w, r = self.maint_win, self.result
        if r is None or not r.ok:
            return None
        if not w:
            return {"wacht": int(self.maint_termijn), **self._ronde_naam()} if self.maint_termijn is not None and self.maint_termijn > time.time() and not self.fixed_contract() else None
        ch = [p["t"] for p in r.points if w["t_van"] <= p["t"] < w["t_tot"] and p.get("ronde", p)["action"] == "L"]
        stap = self._ronde_nu()
        return {"waar": w["waar"], "dag": w["t_tot"] - QUARTER, "van": min(ch) if ch else None, "tot": max(ch) + QUARTER if ch else None, "vol_om": w["t_tot"],
                "stap": stap, "leeg_van": w["t_leeg"] if stap != "vol" else None, "leeg_tot": w["t_leeg_tot"] if stap != "vol" else None, "ronde": w["t_leeg"] is not None or self.maint_leeg_t is not None, "half": bool(w.get("half")), "net": self._ronde_verkoop(), **self._ronde_naam()}

    def _ronde_naam(self) -> dict[str, str]:
        """The name of the battery whose turn it is, when there are two or more."""
        return {"naam": next((str(getattr(u, "name", "") or u.key) for u in getattr(self.adapter, "units", ()) if u.key == self.maint_key), self.maint_key)} if self.maint_key and self._ronde_meer() else {}

    def price_gap_view(self) -> dict[str, Any] | None:
        """The fixed line "Prijsverschil": from the quarters of the plan, with the round trip and the threshold the planner counts with. None with a fixed contract."""
        r = self.result
        if r is None or not r.ok or self.spec is None or self.fixed_contract():
            return None
        nu = int(time.time() // QUARTER * QUARTER)
        pts = [p for p in r.points if p["t"] >= nu]
        rd = self.reading
        vg = r.vergelijking or {}
        anders: list[dict[str, Any]] = []
        if not vg.get("volgt_nom") and rd is not None and rd.stored_kwh is not None:  # the same comparison as "Waar Pro bijstuurt" on the card
            anders = prijsverschil.afwijkend(r.points, r.referentie, float(rd.stored_kwh), float(vg.get("start_verschil_kwh") or 0.0), self.floor_kwh() or 0.0)
        view = prijsverschil.bereken(pts, self.spec.round_trip, self.spread_ct() / 100, [p for p in anders if p["t"] >= nu], self.plan_params().allow_feed_in, self.wear_ct() / 100)
        if view is not None and r.budget and self.budget is not None:  # only with the switch "Slijtage meerekenen" on and the cycles known
            view["budget"] = {"gebruikt": self.budget["gebruikt"], "mag": self.budget["mag"], "bereikt": bool(r.budget.get("bereikt"))}
        return view

    def learning_view(self) -> dict[str, Any]:
        """How far Pro is with learning the house use per hour of the day, and how well the forecast hits (same words as the previous version)."""
        pr = self.profile
        pct = self.consumption.reliability(pr)
        ov = self.takeover if isinstance(self.takeover, dict) else {}
        start = str((ov.get("datum") if ov.get("bron") == "2.x" else None) or self.started_on or "")[:10]
        try:  # the note "at the first start Pro took over once what 2.x had learned" shows only on the day of the first start and the day after
            melding = bool(ov.get("bron") == "2.x") and datetime.fromtimestamp(time.time(), tijd.zone(self.tz)).date() <= date.fromisoformat(start) + timedelta(days=1)
        except ValueError:
            melding = False
        return {"overname_melding": melding, "staat": pr.state, "dagen": pr.dagen, "uren_gezien": sum(1 for x in pr.uur if isinstance(x, (int, float))),
                "betrouwbaarheid": pct, "oordeel": self.consumption.verdict(pct), "overname": self.takeover, "gestart": self.started_on or None,
                "profiel": [None if not isinstance(x, (int, float)) else round(x) for x in pr.uur]}  # the learned house use per hour of the day in W (for the window Insight)

    def home_days(self, houd: str | None = None) -> dict[str, list[dict[str, Any]]]:
        """The settled days without the days away: what the advice learns from."""
        return afwezig.thuis(self.pro, self.weg_dagen, self.shadow.days, houd)

    def advice_view(self, today: str | None = None) -> dict[str, Any]:
        """The figures behind the Advice window, from what Pro really did over the last 7 complete days (shadow rows; read only):
        the highest price at which it charged from the grid, the lowest price at which it discharged, the solar that went straight to the house per day,
        and a safety margin that fits how reliable the forecast of the house use is (the more reliable, the smaller the margin). ``marge_advies`` is on no screen any more: a bigger margin does not absorb a wrong forecast; it stays in the attribute for who uses it in an automation."""
        today = today or datetime.now(tijd.zone(self.tz)).date().isoformat()
        thuis = self.home_days()
        days = [d for d in sorted(thuis) if d < today][-7:]
        hi, lo, zon = [], [], []
        for d in days:
            rows = [r for r in self.shadow.days[d] if r.get("cp") is not None and r.get("pa")]
            ch = [float(r["buy"]) for r in rows if r["pa"] == "L"]
            ds = [float(r["buy"]) for r in rows if r["pa"] in ("O", "V")]
            if ch:
                hi.append(max(ch))
            if ds:
                lo.append(min(ds))
            if rows:
                zon.append(sum(min(float(r.get("sol") or 0.0), float(r.get("use") or 0.0)) for r in self.shadow.days[d]))
        mean = lambda v: round(sum(v) / len(v), 4) if v else None  # noqa: E731
        pct = self.consumption.reliability(self.profile)
        margin = None if pct is None else (0.2 if pct >= 85 else 0.3 if pct >= 75 else 0.5 if pct >= 65 else 0.8 if pct >= 55 else 1.2)
        return {"dagen_data": len(days), "goedkoop": mean(hi), "duur": mean(lo), "zon_huis_kwh": round(sum(zon) / len(zon), 2) if zon else None, "marge_advies": margin, "marge_nu": _f(self.pro.get(CONF_MARGIN), 0.0), "betrouwbaarheid": pct,
                "prijsverschil": {"nu": self.spread_ct(), "slijtage": self.wear_post(today)},
                "bonus": self.bonus_view(time.time()), "wissel": self.lead_view(time.time())}  # learned like the other settings: now / advice

    def floor_kwh(self) -> float | None:
        """Energy in the battery at the lowest allowed charge of the battery itself (the cut-off of the units), in kWh: what stays in the
        cells and cannot be used. the previous version counts the charge above this."""
        r = self.reading
        if r is None or not r.ok:
            return None
        return round(sum(u.capacity_kwh * u.cutoff / 100 for u in r.units), 3)

    def usable_kwh(self) -> float | None:
        r = self.reading
        if r is None or not r.ok or r.stored_kwh is None:
            return None
        return None if r.usable_now_kwh is None else round(r.usable_now_kwh, 3)  # between the units' own lowest and highest level

    def battery_view(self) -> dict[str, Any]:
        r = self.reading
        if r is None or not r.ok or r.stored_kwh is None:
            return {"state": None}
        # the batteries on pause are not in "eenheden": they count for nothing, and the screens show them apart (the view "pauze")
        return {"state": round(r.stored_kwh, 3), "soc": round(100 * r.stored_kwh / r.capacity_kwh, 1) if r.capacity_kwh else None,
                "bruikbaar": self.usable_kwh(), "onder_kwh": self.floor_kwh(), "vermogen_w": r.power_w, "capaciteit_kwh": round(r.nominal_kwh, 3), "soc_min": r.soc_min,
                "max_laden_w": r.max_charge_w, "max_ontladen_w": r.max_discharge_w,
                "soc_max": r.soc_max,
                "bruikbaar_totaal": round(r.usable_kwh, 3), "bruikbaar_pct": round(100 * float(r.usable_now_kwh) / r.usable_kwh, 1) if r.usable_kwh > 0 and r.usable_now_kwh is not None else None,
                "gemeten_totaal_kwh": self._measured_total(), "gemeten_bron": self._measured_src(), "bron": self._capacity_src(r),  # where the capacity in use comes from, for all batteries
                "eenheden": [{"id": u.key, "soc": u.soc, "vermogen_w": u.power_w, "capaciteit_kwh": u.nominal, "bruikbaar_kwh": round(u.usable_kwh, 3), "gemeten_kwh": self._measured(u.key), "gemeten_bron": self._measured_src(u.key), "gemeten_gebruikt": u.gemeten_kwh is not None,
                              "capaciteit_bron": "monitor_gemeten" if u.bron.get("capaciteit_kwh") == "ems" else "eigen_berekening", "soc_min": u.cutoff, "soc_max": u.soc_max,
                              "max_laden_w": u.max_charge_w, "max_ontladen_w": u.max_discharge_w, "grens_laden_w": u.limit_charge_w, "grens_ontladen_w": u.limit_discharge_w,
                              **self._found_info(u.key)} for u in r.units]}

    def monitor_info(self, key: str) -> dict[str, Any]:
        """What Battery Capacity Pro (marstek_capacity_monitor) says about one unit, to SHOW: cycles, the real capacity, the health. Nothing is made up: a sensor that is missing or has no number
        is left out; ``bron`` is "Battery Capacity Pro" as soon as at least one of them is there, else None. No plan, limit or percentage is calculated with it."""
        pre = self.sources.monitor_prefix(key)
        get = self.sources.get_state

        def num(tail: str) -> float | None:
            v = battery.number(get, pre + tail) if pre else None
            return None if v is None else round(v, 3)

        def txt(tail: str) -> str | None:
            v = get(pre + tail) if pre else None
            return None if v is None or str(v) in battery.BAD else str(v)

        cyc, cbron = self.sources.cycles_total(key)  # koppeling v1.1: via the EMS when connected and usable, else the own value
        unit = next((x for x in (self.reading.units if self.reading is not None else []) if x.key == key), None)
        out = {"cycli": round(cyc, 3) if cyc is not None else num("cycles"), "cycli_bron": cbron, "gemeten_bron": self._measured_src(key), "garantie_cycli": self._warranty_found(unit)["cycli"] if unit is not None else None, "capaciteit_gemeten_kwh": num("measured_capacity") if num("measured_capacity") is not None and self.sources.ems_capacity(key) is None else self._measured(key), "capaciteit_pct": num("capacity_pct"),
               "laatste_vol": txt("last_full_charge")}
        h = {"status": txt("warranty_status"), "cel": txt("cell_health"), "celverschil_mv": num("cell_spread"), "soc": txt("soc_health")}
        out["gezondheid"] = h if any(v is not None for v in h.values()) else None
        out["bron"] = "Battery Capacity Pro" if any(out[k] is not None for k in ("cycli", "capaciteit_gemeten_kwh", "capaciteit_pct", "gezondheid")) else None
        return out

    def _measured(self, key: str) -> float | None:
        """The real (measured) capacity of a unit from Battery Capacity Pro, in kWh. Shown only: Pro calculates with the monitor's USABLE capacity (``bruikbare_capaciteit``,
        ``battery.read_unit``), not with the measured one; without the monitor with the own value."""
        u = next((x for x in (self.reading.units if self.reading is not None else ()) if x.key == key), None)
        if u is not None and u.gemeten_kwh is not None:  # the MEASURED capacity of the monitor (``gemeten_capaciteit``), the one Pro calculates with; not the monitor's state (its setting 4.56)
            return round(u.gemeten_kwh, 2)
        v = self.sources.measured_capacity(key)
        return None if v is None else round(v, 2)

    def _measured_src(self, key: str | None = None) -> str | None:
        """Where the measured capacity comes from: ``ems`` (the shared unit of Battery Capacity Pro), ``eigen`` (the own sensor of the monitor), None (nothing). Without ``key``: all units together
        (``ems`` only when every unit has it from the EMS)."""
        r = self.reading
        keys = [key] if key else [u.key for u in (r.units if r is not None else [])]
        src = ["ems" if self.sources.ems_capacity(k) is not None else ("eigen" if self._measured(k) is not None else None) for k in keys]
        if not src or any(x is None for x in src):
            return None
        return "ems" if all(x == "ems" for x in src) else "eigen"

    @staticmethod
    def _capacity_src(r: Any) -> str:
        """The capacity in use of all batteries: ``monitor_gemeten`` (every unit from the measurement of the monitor), ``eigen_berekening`` (none) or ``gemengd``."""
        n_ems = sum(1 for u in r.units if u.bron.get("capaciteit_kwh") == "ems")
        return "monitor_gemeten" if r.units and n_ems == len(r.units) else "eigen_berekening" if n_ems == 0 else "gemengd"

    def _measured_total(self) -> float | None:
        r = self.reading
        vals = [self._measured(u.key) for u in (r.units if r is not None else [])]
        return round(sum(vals), 2) if vals and all(v is not None for v in vals) else None

    def units_view(self, lang: str = "nl") -> dict[str, dict[str, Any]]:
        """Sections for the unit sensors: per unit what Pro would have it do now (``eenheid_<key>``) and the values in use (``grenzen_<key>``), plus
        the calculated totals (``tot_capaciteit`` / ``tot_laden`` / ``tot_ontladen``). Computed from the intent and the reading; shows only."""
        w = UNIT_TXT.get(lang, UNIT_TXT["en"])
        r = self.reading
        out: dict[str, dict[str, Any]] = {}
        cmds = {c.key: c for c in (self.intent.units if self.intent else [])}
        for u in (self.reading_alle.units if r is not None else []):
            k = u.key.lower()
            c = cmds.get(u.key)
            if u.key in self.pauze:
                c, state = None, {"nl": "op pauze", "de": "pausiert"}.get(lang, "paused")
            elif c is None:
                state = w["geen"]
            elif not c.controlled:
                state = w["niet_gestuurd"]
            else:
                why = "te_warm" if (c.action == "stop" and u.key in self.warmte.ontlast) else c.why  # (v1.2 section 4) a relieved unit that rests says why
                reason = w.get(why, "") if why not in ("niet_gestuurd",) else ""
                state = (f"{w[c.action]} {c.power_w} W" if c.action != "stop" else w["stop"]) + (f" ({reason})" if reason else "")
            out[f"eenheid_{k}"] = {"state": state, "id": u.key, "actie": c.action if c else None, "doel_w": c.power_w if c else None, "reden_eenheid": c.why if c else None,
                                   "gestuurd": bool(c.controlled) if c else None}
            nu = u.usable_now_kwh
            wst = (self._wear_q[1] if self._wear_q is not None else {}).get(u.key)
            if wst is not None:
                out[f"slijtage_{k}"] = {"state": f"{wst['cycli']:.2f} {w['cycli']} · {wst['uren_hoog']:g} {w['uur_hoog']} · {wst['uren_laag']:g} {w['uur_laag']} ({w['dagen30']})",
                                        "cycli_30d": wst["cycli"], "uren_hoog_30d": wst["uren_hoog"], "uren_laag_30d": wst["uren_laag"], "weging": wst["weging"],
                                        "bewaarniveau": wst["bewaarniveau"]}
            tm = self.temperaturen()
            out[f"temperatuur_{k}"] = {"state": (w["geen_sensor"] if u.key not in tm else w["geen_waarde"] if tm[u.key] is None else f"{tm[u.key]:.1f} °C".replace(".", ",") if lang == "nl" else f"{tm[u.key]:.1f} °C")
                                       + (f" ({w['te_warm']})" if u.key in self.warmte.ontlast and c is not None and c.action == "stop" else ""),
                                       "id": u.key, "temp_c": tm.get(u.key), "sensor": u.key in tm, "ontlast": u.key in self.warmte.ontlast}
            out[f"fase_{k}"] = {"state": self.fase_tekst(u.key, lang)}
            out[f"bruikbaar_{k}"] = {"state": round(u.usable_kwh, 2), "nominaal_kwh": round(u.nominal, 2), "nu_kwh": None if nu is None else round(nu, 2),
                                     "gemeten_kwh": self._measured(u.key), "reserve_kwh": round(u.reserve_kwh, 2), "bron": u.bron.get("capaciteit_kwh"),  # the reserve of the user apart, on top
                                     "capaciteit_bron": "monitor_gemeten" if u.bron.get("capaciteit_kwh") == "ems" else "eigen_berekening"}  # visible when Pro falls back on its own calculation
            rt_u = self.unit_efficiency(u.key, time.time())
            out[f"grenzen_{k}"] = {"state": f"{u.usable_kwh:.2f} kWh {w['bruikbaar']} ({u.nominal:g} kWh {w['nominaal']}) · {u.cutoff_own:.0f}–{u.soc_max:.0f} % · {w['laden']} {u.max_charge_w:g} W · {w['ontladen']} {u.max_discharge_w:g} W",
                                   "id": u.key, "capaciteit_kwh": u.nominal, "bruikbaar_kwh": round(u.usable_kwh, 2), "reserve_kwh": round(u.reserve_kwh, 2), "soc_min": u.cutoff, "soc_min_eigen": u.cutoff_own, "soc_max": u.soc_max, "max_laden_w": u.max_charge_w,
                                   "max_ontladen_w": u.max_discharge_w, "grens_laden_w": u.limit_charge_w, "grens_ontladen_w": u.limit_discharge_w, "soc_min_batterij": u.cutoff_batt,
                                   "garantie": self._warranty_found(u), "bron": {**u.bron, "rendement": rt_u["bron"]}, "rendement": rt_u, "monitor": self.monitor_info(u.key), "temp_c": u.temp_c, "werkelijk_laden": self.power.summary(u.key, powerlearn.CHARGE, u.max_charge_w), "werkelijk_ontladen": self.power.summary(u.key, powerlearn.DISCHARGE, u.max_discharge_w)}  # what the unit really delivers (learned: powerlearn.py); the lowest level the battery keeps itself, and the level down to which it feeds in (what really counts)
        if r is not None and r.units:
            out["tot_bruikbaar"] = {"state": round(r.usable_kwh, 2), "nominaal_kwh": round(r.nominal_kwh, 2), "reserve_kwh": round(sum(u.reserve_kwh for u in r.units), 2),
                                    "bron": self._capacity_src(r),  # visible: the measured capacity of the monitor, or Pro's own calculation (the monitor is gone)
                                    "nu_kwh": None if r.usable_now_kwh is None else round(r.usable_now_kwh, 2)}
            out["tot_capaciteit"] = {"state": round(r.nominal_kwh, 2)}
            out["tot_laden"] = {"state": round(r.max_charge_w)}
            out["tot_ontladen"] = {"state": round(r.max_discharge_w)}
        return out

    def live_view(self, now: float) -> dict[str, Any]:
        """The Live window: the present powers, who feeds whom, per unit the meter figures and the time remaining, the last minutes and the price now.
        All calculated here; the card only draws. Shows only: nothing here writes or controls."""
        r, li = self.reading, self.last_in
        if r is None or not li:
            return {"state": None}
        h = self.hist
        ev = li["ev"] if li["has_ev"] else 0.0
        use_f = li.get("use_stroom") if li.get("use_stroom") is not None else li["use"]  # the house WITHOUT the car, as the flows close it (the shared house unit, when there is one, only feeds the learning)
        bat_net = li.get("bat_net", li["bat"])  # the flows close at the grid side of the inverter
        ev_fl = ev if li["net"] is None or bat_net is None else min(ev, max(li["net"] + max(li["sol"] or 0.0, 0.0) - bat_net, 0.0))
        fl = live.flows(li["net"], li["sol"], bat_net, use_f, ev_fl, grid_charge=bool(self.intent and self.intent.mode == "laden_net"))
        names = {u.key: u.name for u in getattr(self.adapter, "units", ())}
        cmds = {c.key: c for c in (self.intent.units if self.intent else [])}
        units = []
        tm = self.temperaturen()  # (v1.2 section 4) the temperature of each battery for the window Batterijen
        marge_pct = max(_f(self.pro.get(CONF_MARGIN), 0.0), 0.0) / r.capacity_kwh * 100 if r.capacity_kwh > 0 else 0.0  # the same share of every battery, as ``_grenzen`` adds it to the lowest level
        for i, u in enumerate(r.units):
            c = cmds.get(u.key)
            mean = h.mean(now, lambda p, i=i: p[6][i] if i < len(p[6]) else None)
            info = self._found_info(u.key)  # the cards read from here whether this is a battery Pro found (Ja/Nee) and whether it is confirmed
            units.append({**{k: info[k] for k in ("gevonden", "apparaat", "bevestigd")}, "id": u.key, "naam": names.get(u.key, u.key), "soc": u.soc, "vermogen_w": u.power_w, "max_laden_w": u.max_charge_w, "max_ontladen_w": u.max_discharge_w,
                          "capaciteit_kwh": round(u.nominal, 2), "bruikbaar_kwh": round(u.usable_kwh, 2),
                          "nu_kwh": None if u.usable_now_kwh is None else round(u.usable_now_kwh, 2), "soc_min": u.cutoff, "soc_min_eigen": u.cutoff_own, "soc_max": u.soc_max, "balk": self.balk_view(u, marge_pct),
                          "rest": live.remaining(mean if mean is not None else u.power_w, u.usable_now_kwh, u.usable_kwh),
                          "actie": c.action if c else None, "doel_w": c.power_w if c else None, "reden": c.why if c else None, "gestuurd": bool(c.controlled) if c else None,
                          "standby_w": live.standby(u.power_w), "rust": u.power_w is not None and abs(u.power_w) < live.IDLE_W,
                          "temp_c": tm.get(u.key), "temp_sensor": u.key in tm, **({"zon_eigen_w": round(z)} if (z := (li.get("zon_batterij") or {}).get(u.key)) is not None else {}), "ontlast": u.key in self.warmte.ontlast and (c is None or c.action == "stop")})
        mean_bat = h.mean(now, lambda p: p[4])
        rest = live.remaining(mean_bat if mean_bat is not None else r.power_w, r.usable_now_kwh, r.usable_kwh)
        qs0 = int(now // QUARTER * QUARTER)
        model, raw = self.price_model(), self.raw.get(qs0)
        buy = sell = None
        if not (model.contract == prices.CONTRACT_DYNAMIC and raw is None):
            buy, sell = prices.prices_at(model, qs0, raw, solar=(li["sol"] or 0) > 0)
        i0 = self.intent
        samen = live.combine(units)
        pn, pb = li["net"], (samen or {}).get("vermogen_w")
        day = datetime.fromtimestamp(now, tijd.zone(self.tz)).date().isoformat()
        bars = self.bar_peak.update(day, {"net_in": max(pn, 0.0) if pn is not None else None, "net_uit": max(-pn, 0.0) if pn is not None else None,
                                          "laden": max(pb, 0.0) if pb is not None else None, "ontladen": max(-pb, 0.0) if pb is not None else None})
        if samen is not None:
            samen["balk_laden_w"], samen["balk_ontladen_w"] = bars["laden"], bars["ontladen"]  # (24-11-2026) the bar range: from -1.500 / +1.500 W each night, growing with today's highest power
        return {**self._hp_view(use_f), "reserve": self.reserve_view(), "state": None if use_f is None else round(use_f + ev), "tijd": round(now), "net_w": li["net"], "zon_w": li["sol"], "huis_w": use_f,
                "ev_w": ev if li["has_ev"] and not li.get("ev_onbekend") else None, "ev_bron": li.get("ev_bron"), "ev_afwijkt": bool(li.get("ev_afwijkt")), "batterij_w": bat_net, "stroom": fl, "heeft_zon": li["sol"] is not None, "heeft_ev": li["has_ev"], "heeft_auto": not self.zonder_auto(),
                "net_in_max": bars["net_in"], "net_uit_max": bars["net_uit"],  # (24-11-2026) the range of the bar Net: from -1.500 / +1.500 W each night, growing with today's highest import / export
                "eenheden": units, "balk_piek": bool(self.peak_on()), "samen": samen, "rest": rest, "historie": h.rows(), "prijs": None if buy is None else {"inkoop": round(buy, 5), "terug": round(sell, 5)},
                "modus": i0.mode if i0 else None, "auto": self.ev_view()}

    def last_settled_end(self) -> int | None:
        """End of the last quarter the shadow comparison settled (None = nothing settled yet): the freshness of the shadow results."""
        for day in sorted(self.shadow.days, reverse=True):
            rows = self.shadow.days[day]
            if rows:
                return int(max(r["t"] for r in rows)) + QUARTER
        return None

    def bronnen_view(self) -> dict[str, Any]:
        """Per source where it comes from (own measurement, via EMS, calculated), its quality and its value. Shows only."""
        r = self.reading
        rows = self.sources.report(list(r.units) if r is not None else [], tuple(getattr(self.adapter, "units", ())), self.last_use_w, self.last_in.get("use_bron", "berekend"),
                                   self.sources.ems_session())
        return {"state": sum(1 for x in rows if x["kwaliteit"] == sources.ACTUEEL), "bronnen": rows, "totaal": len(rows), "suite": dict(self.sources.suite_info),
                "via_ems": sum(1 for x in rows if x["herkomst"] == sources.EMS), "terugval": sum(1 for x in rows if x["terugval"]), "waarschuwingen": self.source_alerts(),
                "net_terug": self._net_terug_view()}

    def _net_terug_view(self) -> dict[str, Any]:
        """For the screen: the sensor for feed-in Pro uses, and whether the user can pick one (the history of the chosen meter holds nothing below 0, or feed-in seems to be missing, and Pro found none)."""
        src = self.sources
        main = str(self.pro.get(CONF_SENSOR_NET) or "")
        return {"sensor": src.read("net").tweede, "kiezen": bool(main) and src.net_negatief != main and not src.net_terug_gevonden and (src.net_gekeken == main or src.terug.gemeld)}

    def source_alerts(self) -> list[dict[str, Any]]:
        """The chosen sources that have failed (see ``SourceLayer.alerts``): for the tile Bronnen, the message in Home Assistant and the safe stand-by."""
        return self.sources.alerts()

    def dag_view(self, today: str) -> dict[str, Any]:
        """The day overview from the quarters settled today (kWh) and the energy per unit of today (from the wear measurement). Shows only."""
        d = live.day(self.shadow.days.get(today, []), self.wear.days.get(today, {}))
        return {"state": d["zelfvoorziening_pct"], "dag": today, **d, "huis_periodes": live.house_periods(self.home_days(today), today, time.time(), self.tz),
                "huis_blokken": self.house_blocks(today)}

    def melding_dag(self, yesterday: str) -> dict[str, Any]:
        """What the daily message tells: yesterday's benefit against Zero on the Meter (the quarters Pro compared), per battery the kWh charged and discharged and
        the cycles (the same count as ``UnitWear.cycles``: energy discharged / usable capacity), and the quarters of the plan as (start, action letter). Shows only."""
        s = self.shadow.day_summary(yesterday)
        r = self.reading
        cap = {u.key: u.usable_kwh for u in (r.units if r is not None and r.ok else [])}
        eh = []
        for key, row in sorted((self.wear.days.get(yesterday) or {}).items()):
            if cap and key not in cap:
                continue
            out = float(row.get("out", 0.0))
            eh.append({"id": key, "naam": key, "in": round(float(row.get("in", 0.0)), 2), "uit": round(out, 2), "cycli": round(out / cap[key], 3) if cap.get(key) else 0.0})
        pts = self.result.points if self.result is not None and self.result.ok else []
        stock = float((self.shadow.stock.get(yesterday) or [0.0])[0] or 0.0)  # (20-12-2026) the value of the change in what Pro holds more than NOM: kept charge is not a loss
        voordeel = round(float(s["voordeel"]) + stock, 4) if s["vergeleken"] else None
        return {"voordeel": voordeel, "vergeleken": s["vergeleken"], "onderhoud": yesterday in self.maint_dagen, "eenheden": eh, "punten": [(p["t"], p["action"]) for p in pts]}

    def house_blocks(self, today: str) -> dict[str, Any]:
        """The house use per block of the day with the expensive morning and evening block of every day (``blocks.house_blocks``). Shows only; the demo board reads it (20-11-2026)."""
        model, country = self.price_model(), self.country
        extra = {int(t): prices.prices_at(model, int(t), raw)[0] for t, raw in self.raw.items()} if model.contract == prices.CONTRACT_DYNAMIC else {}
        weekend_of = lambda d: d.weekday() >= 5 or d in self.daluren.holidays(country, d.year)  # noqa: E731  a working day or a weekend / public holiday
        return blocks.house_blocks(self.home_days(today), today, time.time(), self.tz, model.contract, extra, model.is_dal, weekend_of)

    def shadow_view(self, today: str) -> dict[str, Any]:
        rows = self.shadow.days.get(today, [])
        s = self.shadow.day_summary(today)
        return {"state": s["voordeel"] if s["vergeleken"] else None, "dag": today, "vergeleken": s["vergeleken"], "zonder": s["zonder"], "gewoon": s["gewoon"], "pro": s["pro"], "echt": s["echt"],
                "voordeel_zonder": s["voordeel_zonder"],
                "kwartieren": [[r["t"], r["pa"], r["ra"], r["dk"], r["bat"], r["pn"], r["net"], r["cp"], r["cr"], r["pl"], r.get("rl"), r.get("cg"), r.get("gl")] for r in rows],  # the last two columns: cost and level at the end of the ordinary zero on the meter (the copied 2.x cards draw the saving of today from them)
                "voorraad": {"waarde": self.shadow.stock.get(today, [None])[0], "kwh": self.shadow.stock.get(today, [None, None])[1], "prijs": self.shadow.stock.get(today, [None, None, None])[2],
                             "start_kwh": self.shadow.stock.get(today, [None] * 5)[4]},  # the value of today's change in what Pro holds more than NOM, and the difference at the start of the day
                "niet_vergeleken": self.shadow.niet_vergeleken(today, self.tz), "aantekeningen": self.shadow.notes(today), "nom_kwh": self.shadow.ref_level}

    def piek_view(self) -> dict[str, Any]:
        """Flemish capacity tariff: highest quarter per day this month, the last 12 monthly peaks and the Fluvius averages. Same
        attributes as the monthly-peak sensor of the previous version, so the same card can show it."""
        mk = self.peak.month_key(time.time(), tijd.zone(self.tz))
        tariff = _f(self.pro.get(CONF_CAP_TARIFF), 0.0)
        rows = self.peaks.table(mk, tariff)
        av = self.peaks.averages(mk)
        nb = self.peaks.peak_now_nb()
        save = None if av["zonder"] is None else round((av["zonder"] - av["met_zelfde"]) / 1000 * tariff, 2)
        return {
            "state": round(self.peaks.peak_now()) if self.flanders else None, "maandpiek": round(self.month_peak()[0]) if self.flanders else None, "maandpiek_bron": self.month_peak()[1] if self.flanders else None,
            "vlaanderen": self.flanders, "maand": mk, "doelgrens": round(self.target_w()), "eigen_grens": round(self.own_limit_w()),
            "minimum": int(self.peak.FLOOR_W), "piek_zonder": None if nb is None else round(nb),
            "dagen": [[d, round(w)] for d, w in sorted(self.peaks.days.items())],
            "dagen_zonder": [[d, round(w)] for d, w in sorted(self.peaks.days_nb.items())],
            "maanden": [{**r, "piek": round(r["piek"]), "zonder": None if r["zonder"] is None else round(r["zonder"])} for r in rows],
            "gemiddelde": None if av["met"] is None else round(av["met"]), "aantal_maanden": av["n"],
            "gemiddelde_zonder": None if av["zonder"] is None else round(av["zonder"]), "aantal_maanden_zonder": av["n_zonder"],
            "besparing_jaar": save, "tarief": tariff, "kosten_jaar": None if av["met"] is None else round(av["met"] / 1000 * tariff, 2)}

    def kwartier_view(self, now: float) -> dict[str, Any]:
        """The running quarter: average import so far and what is still allowed to stay under the target limit."""
        cur = self.qs.current("net", now)
        target = self.target_w()
        el = cur["elapsed"]
        return {
            "state": round(cur["avg_w"]) if (self.flanders and cur["covered"] >= 5) else None,
            "vlaanderen": self.flanders, "start": cur["start"], "verstreken_s": round(el), "verbruikt_kwh": round(cur["used_kwh"], 3),
            "budget_kwh": round(target * 0.25 / 1000, 3), "doelgrens": round(target),
            "toegestaan_w": round(self.peak.allowed_w(target, self.peak.used_estimate(cur, target), el))}

    def bonus_view(self, now: float) -> dict[str, Any]:
        """The daytime bonus as the card shows it: automatic on or off, the fixed hours, and today's sunrise and sunset (None where unknown). Shows only."""
        loc = self.location
        times = sunlight.day_times(datetime.fromtimestamp(now, tijd.zone(self.tz)).date(), loc[0] if loc else None, loc[1] if loc else None, self.tz)
        hm = lambda ts: datetime.fromtimestamp(ts, tijd.zone(self.tz)).strftime("%H:%M")  # noqa: E731
        return {"auto": bool(self.pro.get(CONF_BONUS_AUTO, False)), "van": int(_f(self.pro.get(CONF_BONUS_FROM), 8)), "tot": int(_f(self.pro.get(CONF_BONUS_TO), 17)),
                "zonop": None if times is None else hm(times[0]), "zononder": None if times is None else hm(times[1])}

    def spread_auto(self) -> bool:
        return bool(self.pro.get(CONF_SPREAD_AUTO, True))

    def wear_ct(self) -> float:
        """The wear (ct per delivered kWh) the user filled in, when it counts: "Slijtage meerekenen" on and no measured values of Battery Capacity Pro to keep the cycle budget with. Pro never calculates this amount itself."""
        if not self.pro.get(CONF_WEAR_COUNT, False) or self.cycle_budget(1.0) is not None:
            return 0.0
        return max(_f(self.pro.get(CONF_WEAR_CT), 0.0), 0.0)

    def spread_ct(self) -> float:
        """The floor (ct per delivered kWh) the plan counts with, on top of the efficiency loss it already counts through the round trip: the fixed 2 ct, plus the wear of
        the user (``wear_ct``). The setting of the user and the learned advice (``spread_auto``, ``spread``) are put aside and not used."""
        return round(SPREAD_FLOOR_CT + self.wear_ct(), 3)

    def plan_params(self) -> planner.PlanParams:
        """The rules and the threshold of the live plan as plan parameters (the capacity replay plans with the same rules)."""
        x = self.pro
        prm = planner.PlanParams(
            allow_charge=bool(x.get(CONF_RULE_CHARGE, True)), allow_discharge=bool(x.get(CONF_RULE_DISCHARGE, True)), allow_hold=bool(x.get(CONF_RULE_HOLD, True)),
            allow_feed_in=bool(x.get(CONF_RULE_FEED_IN, True)) and not self.eeg_fixed(), threshold=self.spread_ct() / 100,
            cap_rate=_f(x.get(CONF_CAP_TARIFF), 55.0) / 12 if self.flanders else planner.CAP_RATE_DEFAULT)
        return prm

    def capacity_job(self, now: float) -> tuple[Any, ...] | None:
        """The next days that still need a capacity record, as plain values for the background thread; None when nothing is to do or the battery is unknown."""
        if self.spec is None or self.spec.usable <= 0.1:
            return None
        days = [d for d in capacity.todo(self.home_days(), self.capacity, self.tz, now) if d not in self.capacity_skip][:capacity.PER_PASS]
        if not days:
            return None
        prm = self.plan_params()
        self.mark_fixed_rows()
        return [(d, capacity.quarters_of(self.shadow.days[d]), capacity.day_length(d, self.tz), sum(1 for r in self.shadow.days[d] if r.get("ct") == "vast")) for d in days], self.spec, prm

    @staticmethod
    def run_capacity(job: tuple[Any, ...]) -> dict[str, dict[str, Any]]:
        days, spec, prm = job
        out = {}
        for d, qs, qd, vast in days:
            rec = capacity.day_record(d, qs, spec, prm, qd, vast)
            out[d] = rec if rec is not None else {"d": d, "avail": round(spec.usable, 2), "nodig": 0.0, "z": 0.0, "n": {}, "nu": 0.0, "nu_uit": 0.0, "v": -1}
        return out

    def set_capacity(self, recs: dict[str, dict[str, Any]], today: date | None = None) -> None:
        for d, r in recs.items():
            if r.get("v") == capacity.REC_VERSION and r.get("n"):
                self.capacity[d] = r
            else:
                self.capacity_skip.add(d)
        capacity.prune(self.capacity, today or datetime.now(tijd.zone(self.tz)).date())

    def _warranty_found(self, u: Any) -> dict[str, Any]:
        """What the battery details show for the warranty: cycles and years in use, the model they come from and per field where they come from (own / model / unknown). Shows only."""
        sc, sy = self.pro.get(unit_opt(u.key, "garantie_cycli")), self.pro.get(unit_opt(u.key, "garantie_jaren"))
        m = warranty.model_of(u.nominal)
        own_c, own_y = bool(sc and float(sc) > 0), bool(sy and float(sy) > 0)
        cyc = float(sc) if own_c else (m[1] if m else None)
        yrs = float(sy) if own_y else (m[2] if m else None)
        src = lambda own, val: "eigen" if own else ("model" if val is not None else "onbekend")  # noqa: E731
        tot, tbron = self.sources.cycles_total(u.key)  # "cycles: 378.7 of 6000 (via EMS)": the total since purchase against the warranty
        return {"cycli": cyc, "jaren": yrs, "model": m[0] if m else None, "bron": {"garantie_cycli": src(own_c, cyc), "garantie_jaren": src(own_y, yrs)},
                "gebruikt": {"cycli": None if tot is None else round(tot, 1), "bron": tbron, "pct": None if tot is None or not cyc else round(100 * tot / cyc, 1)}}

    def cycle_budget(self, horizon_days: float) -> dict[str, Any] | None:
        """The cycle budget of the warranty for the switch "Slijtage meerekenen" (warranty.cycle_budget), with the cycles and the age from Battery Capacity Pro; None when something is unknown."""
        r = self.reading
        units = [{"id": u.key, "nominal_kwh": u.nominal, "usable_kwh": u.usable_kwh, "set_cycles": self.pro.get(unit_opt(u.key, "garantie_cycli")), "set_years": self.pro.get(unit_opt(u.key, "garantie_jaren")),
                  "cycles_total": self.sources.cycles_total(u.key)[0], "age_years": self.sources.monitor_age_years(u.key)} for u in (list(r.units) if r is not None and r.ok else [])]
        return warranty.cycle_budget(units, horizon_days)

    def wear_post(self, today: str | None = None) -> dict[str, Any]:
        """The wear post in ct per discharged kWh, weighed by cycles against the warranty per unit (warranty.py); the fixed 2 ct while something is unknown."""
        today = today or datetime.now(tijd.zone(self.tz)).date().isoformat()
        r = self.reading
        units = []
        for u in (list(r.units) if r is not None and r.ok else []):
            p, n = warranty.pace(self.wear.days, u.key, today, u.usable_kwh)
            cyc, cbron = self.sources.cycles_total(u.key)  # the total cycles since purchase (EMS, else the own monitor) over the age: no waiting for 30 days of own data
            units.append({"id": u.key, "naam": u.key, "nominal_kwh": u.nominal, "usable_kwh": u.usable_kwh, "set_cycles": self.pro.get(unit_opt(u.key, "garantie_cycli")),
                          "set_years": self.pro.get(unit_opt(u.key, "garantie_jaren")), "out_kwh": self.wear.totals(u.key, today)["out"], "pace": p, "dagen": n,
                          "cycles_total": cyc, "cycles_bron": cbron, "age_years": self.sources.monitor_age_years(u.key)})
        return warranty.weighted(units)

    def spread_job(self, now: float) -> tuple[Any, ...] | None:
        """The next days that still need a record for the price difference advice, as plain values for the background thread; None when nothing is to do."""
        if self.spec is None or self.spec.usable <= 0.1:
            return None
        days = [d for d in spread.todo(self.home_days(), self.spread, self.tz, now) if d not in self.spread_skip][:spread.PER_PASS]
        if not days:
            return None
        prof = [x if isinstance(x, (int, float)) else None for x in (self.profile.uur if len(self.profile.uur) == 24 else [None] * 24)]
        return [(d, spread.quarters_of(self.shadow.days[d])) for d in days], prof, self.tz, self.spec, self.plan_params(), float(self.wear_post()["ct"])

    @staticmethod
    def run_spread(job: tuple[Any, ...]) -> dict[str, dict[str, Any]]:
        days, prof, tz, spec, prm, wear_ct = job
        out = {}
        for d, qs in days:
            rec = spread.day_record(d, qs, prof, tz, spec, prm, wear_ct)
            out[d] = rec if rec is not None else {"d": d, "k": {}, "o": {}, "v": -1}
        return out

    def set_spread(self, recs: dict[str, dict[str, Any]], today: date | None = None) -> None:
        for d, r in recs.items():
            if r.get("v") == spread.REC_VERSION and r.get("k"):
                self.spread[d] = r
            else:
                self.spread_skip.add(d)
        spread.prune(self.spread, today or datetime.now(tijd.zone(self.tz)).date())

    def capacity_view(self) -> dict[str, Any]:
        res = capacity.advise(afwezig.thuis(self.pro, self.weg_dagen, self.capacity), _f(self.pro.get(CONF_FEED_IN_MARKUP), 0.0), self.capacity_import)  # Pro's own days and the days taken over from 2.x count together
        res["overgenomen"] = capacity.import_info(self.capacity_import, res["eigen_vanaf"])  # when they were taken over (None: nothing taken over)
        return res

    def contract_year(self, today: date | None = None) -> str | None:
        """First day (ISO) of the contract year that holds today, or None when the contract start date is in the future (no contract year yet)."""
        today = today or datetime.now(tijd.zone(self.tz)).date()
        try:
            cs = date.fromisoformat(str(self.pro.get(CONF_CONTRACT_START) or ""))
        except ValueError:
            cs = None
        if cs is not None and cs > today:
            return None  # the contract has not started yet
        m, d = (cs.month, cs.day) if cs else (1, 1)
        y = today.year if (today.month, today.day) >= (m, d) else today.year - 1
        try:
            return date(y, m, d).isoformat()
        except ValueError:  # 29 February
            return date(y, m, 28).isoformat()

    def total_view(self) -> dict[str, Any]:
        t = self.shadow.total()
        van = self.contract_year()
        if van is not None:
            cj = {"vanaf": van, "bekend": True, **self.shadow.total_since(van)}
        else:
            cs = str(self.pro.get(CONF_CONTRACT_START) or "")
            cj = {"vanaf": None, "bekend": True, "nog_niet_ingegaan": cs, "voordeel": None, "dagen": 0, "vergeleken": False}
        today = datetime.now(tijd.zone(self.tz)).date().isoformat()
        book = [[d, round(self.shadow.ledger[d][0], 2), round(self.shadow.ledger[d][1], 2), int(self.shadow.ledger[d][2])] for d in sorted(self.shadow.ledger)[-400:]]
        stock = [[d, round(self.shadow.stock[d][0], 2), round(self.shadow.stock[d][1], 2), round(self.shadow.stock[d][2], 4)] for d in sorted(self.shadow.stock)[-400:]]  # the stored energy more or less than the ordinary battery, valued per day
        return {"capaciteit": self.capacity_view(), "contractjaar": cj, "perioden": self.shadow.periods(today), "beste_dag": self.shadow.best_day(), "acties": self.shadow.action_counts(), "dagboek": book, "dagboek_voorraad": stock, "state": t["voordeel"] if t["vergeleken"] else None, "dagen_aantal": t["dagen"], "vergeleken": t["vergeleken"], "zonder": t["zonder"], "gewoon": t["gewoon"],
                "pro": t["pro"], "echt": t["echt"], "voordeel_zonder": t["voordeel_zonder"], "dagen": self.shadow.summaries()}
