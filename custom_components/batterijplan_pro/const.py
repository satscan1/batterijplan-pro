"""Constants of the Batterijplan Pro integration (no Home Assistant imports)."""
from __future__ import annotations

import re
from typing import Iterable

try:  # package import (Home Assistant) or flat import (offline tests)
    from . import fasegrens
except ImportError:  # pragma: no cover
    import fasegrens  # type: ignore[no-redef]

DOMAIN = "batterijplan_pro"
NAME = "Batterijplan Pro"
VERSION = "1.2.3"
TWOX_DOMAIN = "batterijplan"  # the previous version: read once to take over settings and learned data (read only); Pro needs nothing of 2.x to run
FRONTEND_URL = "/batterijplan_pro_frontend"
CARD_FILE = "batterijplanpro-card.js"
STORAGE_VERSION = 1
BACKUP_BUTTONS = ("backup_maken", "backup_terugzetten", "afstelling_standaard", "nom_leren_reset")  # back-up of Pro's own settings: make, put back, tuning back to standard values

# ---- Pro settings (config entry options). Key names equal those of the previous version where the meaning is the same.
CONF_SENSOR_NET = "sensor_net"
CONF_SENSOR_NET_EXPORT = "sensor_net_terug"  # the second sensor of a meter that gives taking and feeding in apart ("" = Pro looks for it itself)
CONF_SENSOR_SOLAR = "sensor_zon"
CONF_SENSOR_HP = "sensor_warmtepomp"  # the power of the heat pump, optional: it is part of the house use (the batteries cover it), only shown apart
CONF_SENSOR_EV = "sensor_ev"
CONF_SENSOR_NET_OWN = "sensor_net_eigen"  # own measurement to fall back on when the grid source is an EMS unit that fails
CONF_SENSOR_SOLAR_OWN = "sensor_zon_eigen"
CONF_SENSOR_EV_OWN = "sensor_ev_eigen"
EV_ON_DOMAINS = ("binary_sensor", "input_boolean", "switch")  # what may be chosen as the on/off sensor of the car; Pro only READS it, a switch is never operated
CONF_SENSOR_EV_ON = "sensor_ev_aan"  # optional on/off sensor (one of EV_ON_DOMAINS): on = the car really charges; the main source of "the car charges", without delay; empty = EV-Control Pro session, then the power of the charger
CONF_PHASES = "aansluiting_fasen"  # weet_niet (Pro looks at the meter) | 1 | 3
CONF_FUSE = "hoofdzekering"  # niet_gekozen | a value from the list | eigen
CONF_FUSE_OWN = "hoofdzekering_eigen"  # A, 6-250
CONF_FUSE_OK = "zekering_bevestigd"  # the user is responsible for a safe installation
CONF_SENSOR_PEAK = "sensor_maandpiek"  # Flanders, optional: a sensor with the monthly peak (of the meter or the grid operator, e.g. sensor.maximum_month_demand); empty = Pro keeps the peak itself
EMS_PREFIX = "sensor.ems_"  # a shared EMS Compute Unit: shown as "via EMS"
# The central price source: despite the prefix it may be chosen as price sensor. Pro reads its raw_today / raw_tomorrow (market price incl. VAT).
CENTRAL_PRICE_SENSOR = "sensor.ems_stroomprijs"
# The fixed names of the shared streams (rule 3 of the suite architecture; ; the table with units, signs and cadence is in
# ARCHITECTUUR.md). Pro reads a unit with such a name as soon as it exists, follows the contract and is fresh and fast enough, and falls back on its own
# measurement when not. Only while Pro is connected to the EMS (the switch "Aansluiten op EMS", 30-11-2026); off = these names are not read at all. The solar unit that exists today (sum of the three inverters from the "_stable" sensors, every 60 s) is too slow for Pro (limit 15 s).
SUITE_MAP: dict[str, str] = {
    "net": "sensor.ems_net_vermogen_w",  # grid power in W, + import
    "zon": "sensor.ems_pv_vermogen_totaal_w",  # solar power in W (momentary value of all inverters)
    "huis": "sensor.ems_huis_vermogen_w",  # house use in W without the EV charger
    "laadpaal": "sensor.ems_laadpaal_vermogen_w",  # EV charger power in W
    "laadsessie": "sensor.ems_laadpaal_sessie",  # published by EV-Control Pro: state "laadt" or "niet"
    "prijs": "sensor.ems_prijs_nordpool_kwh",  # price in EUR/kWh with the layout of the Nord Pool sensor (raw_today, raw_tomorrow)
    "zonvoorspelling": "sensor.ems_voorspelling_zon_kw",  # forecast with the layout of Solcast (detailedForecast)
}
SUITE_UNIT_MAP: dict[str, str] = {  # per battery unit ({unit} = the unit key in lower case: mt1, mt2, ...)
    "soc": "sensor.ems_batterij_{unit}_soc_pct", "vermogen": "sensor.ems_batterij_{unit}_vermogen_w",  # + charging
    "capaciteit_gemeten": "sensor.ems_batterij_{unit}_capaciteit_gemeten_kwh",  # real capacity from Battery Capacity Pro (shown only)
}
# when a unit with an ``ems_naam`` exists for a stream, Pro reads that one (found by ``ems_naam`` only); else the fixed name above, else its own measurement.
# The names below are the ones Pro looks for; nothing changes until a unit publishes one.
SUITE_EMS_NAMEN: dict[str, str] = {"net": "ems.net.vermogen", "zon": "ems.zon.vermogen", "huis": "ems.huis.vermogen", "laadpaal": "ems.ev.vermogen", "prijs": "ems.prijs.nordpool", "zonvoorspelling": "ems.zon.voorspelling"}
SUITE_EMS_NAMEN_EENHEID: dict[str, str] = {"soc": "ems.batterij.soc_{unit}", "vermogen": "ems.batterij.vermogen_{unit}"}
SUITE_MAX_CADANS: dict[str, int] = {  # the slowest cadence (seconds) Pro accepts per stream; a slower unit is shown but not used
    "net": 10, "zon": 15, "huis": 30, "laadpaal": 30, "laadsessie": 30, "batterij_soc": 10, "batterij_vermogen": 10, "capaciteit_gemeten": 86400, "prijs": 900, "zonvoorspelling": 3600}
CONF_SOLAR_TODAY = "sensor_zon_vandaag"
CONF_SOLAR_TOMORROW = "sensor_zon_morgen"
CONF_PRICE_SENSOR = "prijs_sensor"  # Nord Pool sensor with raw_today / raw_tomorrow (empty = first Nord Pool sensor found)
CONF_PRICE_BASIS = "prijs_basis"  # what the Nord Pool price contains: excl. VAT, incl. VAT, all-in
# battery
# Per battery unit its OWN line: capacity, charge power, discharge power, lowest and highest charge level. 0 = from the
# unit's own entities (the default). The total is calculated and only shown; the planner uses that total.
STANDBY_W_MARSTEK = 25  # default standby use (W) per battery unit (Marstek)
MAX_BATTERIES = 9  # up to nine batteries (was two: the two units set up by hand, 17-11-2026)
UNIT_KEYS = tuple(f"MT{n}" for n in range(1, MAX_BATTERIES + 1))  # one line of settings per key; the first two are the keys of battery.MARSTEK_UNITS (a test checks it)
BASE_UNIT_KEYS = UNIT_KEYS[:2]  # these two always have their settings and sensors; the others only when that many batteries are there (no empty entities)


def units_present(keys: Iterable[str], as_needed: bool = False) -> tuple[str, ...]:
    """The unit keys that get settings, sensors and screen lines: only the batteries that are there (13-12-2026, GH-12: no empty second battery, whenever Pro was installed). When none is known
    (nothing found yet): ``as_needed`` (a new installation) the first one, else the two base units as before."""
    keys = set(keys)
    there = tuple(u for u in UNIT_KEYS if u in keys)
    return there or (UNIT_KEYS[:1] if as_needed else BASE_UNIT_KEYS)


def unit_of_key(key: str) -> str:
    """The unit a setting or sensor key belongs to (``mt3_soc_min``, ``stuur_mt3``, ``eenheid_mt3`` -> ``MT3``), "" for a general key."""
    m = re.match(r"mt([1-9])_|.*_mt([1-9])$", key)
    return f"MT{m.group(1) or m.group(2)}" if m else ""
UNIT_FIELDS = ("capaciteit_kwh", "max_laden_w", "max_ontladen_w", "soc_min", "soc_max", "garantie_cycli", "garantie_jaren", "standby_w", "rendement")  # rendement: round trip of this unit in % (0 = automatic from its own counters, else the general value); garantie_*: the warranty (0 = automatic from the model), see warranty.py; terugleveren_tot: the level down to which THIS battery may feed in (0 = the general value, CONF_SELL_TO_SOC)


def unit_opt(unit: str, what: str) -> str:
    """Option key (and entity key) of one field of one unit, e.g. ``mt1_capaciteit_kwh``."""
    return f"{unit.lower()}_{what}"


CONF_DEFAULT_POWER = "standaard_vermogen_w"  # per unit without a power-limit entity
CONF_ROUND_TRIP = "rendement"  # % round trip
CONF_MIN_SPREAD = "prijsverschil"  # ct per kWh: Pro only discharges or feeds in when that earns at least this much after the losses of the battery (it replaced the old threshold of 3 ct)
CONF_SPREAD_AUTO = "prijsverschil_auto"  # on (default): Pro itself sets the learned advice as the price difference (only with enough days; before that the value of the user stays); off: the value of the user counts and the advice is only shown
# the learned price difference is put aside: the plan counts with a fixed floor after the efficiency loss; the setting, the switch and the stored records stay
SPREAD_FLOOR_CT = 2.0  # ct per delivered kWh that must be left after the loss of charging and discharging
SPREAD_LEARNING = False  # the nightly replay that learned the price difference does not run
CONF_MARGIN = "marge"  # kWh kept in reserve on top of the lowest level
CONF_RESERVE_MODE = "reserve_modus"  # "vast" (the number is the reserve, as before) or "dynamisch" (every evening at the start of the off-peak hours Pro sets the reserve for the night and the next day from the sun expected tomorrow)
RESERVE_MODES = ["vast", "dynamisch"]
CONF_RESERVE_KWH = "minimale_reserve_kwh"  # kWh that the batteries together always keep available (0 = off); Pro spreads it over the batteries (battery.apply_reserve)
# contract
CONF_CONTRACT = "contract_soort"
CONF_TARIFF = "tarief"
CONF_PRICE_FIXED = "prijs_vast"
CONF_PRICE_DAY = "prijs_dag"
CONF_PRICE_NIGHT = "prijs_nacht"
CONF_FEED_IN_PRICE = "terugleverprijs_vast"  # EUR/kWh paid for feed-in under a fixed contract
# dynamic
CONF_VAT = "btw"  # %
CONF_PRICE_FACTOR, CONF_PRICE_FACTOR_FEED = "marktprijs_factor", "marktprijs_factor_terug"  # dynamic contract: factor on the market price, 1 = none
CONF_STORAGE_FEE = "opslag"  # EUR/kWh excl. VAT supplier mark-up
CONF_FEED_IN_FEE = "teruglever_toeslag"  # EUR/kWh added to the exchange price when feeding in
CONF_FEED_IN_BONUS = "teruglever_bonus"  # % extra on a positive feed-in price in daytime
CONF_BONUS_FROM = "bonus_van"
CONF_BONUS_TO = "bonus_tot"
CONF_BONUS_AUTO = "bonus_auto"  # off (default): the daytime bonus counts between the fixed hours above; on: between sunrise and sunset of that day (sunlight.py, from the place of Home Assistant); 
CONF_ENERGY_TAX = "energiebelasting"  # EUR/kWh excl. VAT on imported energy (added to the purchase price, dynamic contract)
# hidden, no screen: the country for which an installation from before 1.2.0 keeps its own energy tax ("be", "de", "at"); "" = nothing is kept (the step was done, or a new
# installation); missing = the one-time step still has to run. Cleared as soon as the energy tax is written again: an amount of the table then follows the table per year.
CONF_ENERGY_TAX_FIXED = "energiebelasting_vast_land"
CONF_FEED_IN_MARKUP = "teruglever_opslag_pct"  # % on the market part of the feed-in price: feed-in = market price x (1 + x %), only when the market price is positive
CONF_CONTRACT_START = "contract_start"  # start date of the energy contract (YYYY-MM-DD, empty = unknown): the contract year of the totals
CONF_FEED_IN_FIXED = "teruglever_vast"  # EUR/kWh fixed feed-in tariff, only used when Home Assistant's country is Germany
# the off-peak (night) hours of a fixed contract with a dual rate: "auto" = the standard of the country, else the hour ("00".."23") they start and end
CONF_DAL_FROM, CONF_DAL_TO = "daluren_van", "daluren_tot"
DAL_AUTO = "auto"
DAL_OPTIONS = [DAL_AUTO, *(f"{h:02d}" for h in range(24))]
# (afspraak gedeelde waarden 1.2) the night window of the car from the home battery: a setting of its own (from, to; standard 23:00 to 07:00), apart from the off-peak hours of the contract
CONF_AUTO_VAN, CONF_AUTO_TOT = "auto_nacht_van", "auto_nacht_tot"
AUTO_NACHT_OPTIONS = [f"{h:02d}" for h in range(24)]
CONF_WEAR_V = "wissel_experiment_v"  # mark: the one-time step of 1.1.2 (Batterijen afwisselen is an experiment: both switches off) is done
CONF_WEAR_MELD = "wissel_melden"  # set by that step when the alternating was on: the coordinator tells it once when there are two batteries
CONF_AUTO_V = "auto_venster_v"  # mark: the one-time step of 1.2 (the night window taken over, the experiment switched off) is done
AANZETTEN_WACHT_S = 45  # (1.1.2) after the button Aanzetten: Home Assistant loads the integration after 30 s, then Pro loads itself again
AUTO_WEG_S = 300.0  # (1.1.2) no car (no charger, no EV-Control Pro) for this long while the grid meter answers = sure there is no car
CONF_COUNTRY = "prijs_land"  # the country the prices and the off-peak hours follow: "auto" = the country of Home Assistant
# hidden, no screen. The day (ISO, local) on which the supplier profile was chosen or applied again since 1.2.0; missing or "" = from before: those values stay as they are, also
# after 1-1-2027 (leveranciers.VANAF_2027).
CONF_PROFILE_DAY = "profiel_dag"
CONF_PROFILE_TOLD = "profiel_gemeld"  # hidden: the date of the supplier profiles (leveranciers.STAND) for which the proposal was looked at and, when something changes, told; once per date
CONF_SUPPLIER = "leverancier"  # the name of the energy supplier, free text, Pro calculates with the amounts, not with the name; one exception: "Zonneplan" (the profile) puts the purchase fee on feed-in under the sun bonus from 2027
COUNTRY_AUTO = "auto"
COUNTRIES = ("nl", "be", "de", "at", "fr", "es", "fi")  # the countries with the euro, the only currency Pro prices in
# The VAT (%) of electricity for a household per country: the ONE place this comes from. The start value of a NEW installation, and the VAT in the table TAXES below, are both read
# from here, so they cannot differ any more. Belgium: 6 % for a household (it was the general rate of 21 % here, and 6 % in TAXES).
VAT_BY_COUNTRY: dict[str, float] = {"nl": 21.0, "be": 6.0, "de": 19.0, "at": 20.0, "fr": 20.0, "es": 21.0, "fi": 25.5}
# The energy tax of a new installation is empty (None): it follows the table TAXES per year. The old start value below is turned into empty once (migrate.energy_tax_follow).
ENERGY_TAX_OLD_START: dict[str, float] = {"nl": 0.0916}


def effective_country(settings: "dict[str, object]", ha_country: "str | None") -> str:
    """The country the prices and the off-peak hours follow: the one chosen in the settings, else the country of Home Assistant (default nl)."""
    c = str(settings.get(CONF_COUNTRY) or COUNTRY_AUTO).lower()
    return c if c in COUNTRIES else str(ha_country or "nl").lower()


# Contract model: every block is a switch or a value that is neutral at 0; the demo board shows a block only when it is relevant for the country and the contract
CONF_FIXED_KIND = "vast_soort"  # fixed contract: "vast" (one price for the term) or "variabel" (the supplier changes the price per period; Pro prices both the same, the user keeps the price up to date)
CONF_FEED_BASIS = "teruglever_basis"  # automatisch (Germany: fixed, else market + add-on), markt, markt_opslag, vast, maandindex, afname_zonder_eb (purchase price without energy tax: market incl. VAT + add-on; Zonneplan, from 1-1-2027 the bare market price: prices.zonder_btw)
CONF_FEED_MONTHLY = "teruglever_maandindex"  # EUR/kWh the monthly index pays (Belgium: injection on the monthly index; Pro has no source for the index, the user fills it in)
CONF_FEED_FOLLOWS = "teruglever_volgt_beurs"  # (1.0.1) fixed contract: the feed-in price follows the market (switch, standard off)
CONF_FEED_FACTOR = "teruglever_factor"  # (1.0.1) feed-in = market price (excl. VAT) x this factor + the add-on below
CONF_OWN_BUY = "eigen_prijs_inkoop"  # (1.0.1) optional own sensor with the purchase prices ahead (all-in): replaces Pro's own calculation for buying
CONF_OWN_SELL = "eigen_prijs_teruglever"  # (1.0.1) the same for feed-in
CONF_FEED_ADD_CT = "teruglever_opslag_ct"  # (1.0.1) ct/kWh added to that (may be negative)
CONF_MAINT = "onderhoudslading"  # (1.0.1) maintenance charge: "uit" or every 1, 2, 3 or 4 weeks one full charge when the battery was not at 100 % in that time
MAINT_OPTIONS = ["uit", "1", "2", "3", "4"]
CONF_FEE_TIER_KWH = "toeslag_trap_kwh"  # kWh of feed-in per year up to which the add-on counts (0 = one add-on)
CONF_FEE_ABOVE = "toeslag_boven"  # EUR/kWh add-on above that (may be negative)
CONF_BONUS_ON = "bonus_aan"  # the block "bonus in percent"
CONF_BONUS_POSITIVE = "bonus_alleen_positief"  # the bonus only counts when the basis is positive
CONF_BONUS_CAP_KWH = "bonus_max_kwh"  # 0 = none: the bonus stops after this many kWh of feed-in per year
CONF_BONUS_YEAR = "bonus_jaar"  # "kalender" or "contract": which year the kWh above count in
CONF_BONUS_CAP_PRICE = "bonus_max_basis"  # 0 = none: the bonus is worked out over the basis up to this amount only (EUR/kWh)
CONF_BONUS_BATTERY = "bonus_ook_batterij"  # the bonus also counts for power from the battery (on by default: the meter does not see the difference)
CONF_FLOOR_ON = "teruglever_bodem_aan"  # the block "floor on the feed-in price"
CONF_FLOOR = "teruglever_bodem"  # EUR/kWh, 0 = never negative
CONF_EEG_NO_NEGATIVE = "eeg_geen_bij_negatief"  # Germany, fixed compensation: nothing for feed-in in quarters with a negative market price
CONF_FEED_START_KWH = "teruglever_beginstand_kwh"  # kWh already fed in this year before Pro counted (for the caps above)
CONF_NET_ON = "nettarief_aan"  # the block "time-dependent network tariff"
CONF_NET_HIGH = "nettarief_hoog"  # EUR/kWh excl. VAT inside the window
CONF_NET_LOW = "nettarief_laag"  # EUR/kWh excl. VAT outside the window
CONF_NET_FROM = "nettarief_van"
CONF_NET_TO = "nettarief_tot"
CONF_FIXED_FEE = "vaste_kosten_maand"  # EUR per month, shown only (it changes no choice of the plan)
CONF_FEED_LIMIT_PCT = "invoedgrens_pct"  # Germany: the feed-in limit as a percentage of the peak power of the panels (60 for new installations)
CONF_SOLAR_KWP = "zon_kwp"  # kWp of the panels, for the feed-in limit above
CONF_EMS_AANSLUITEN = "ems_aansluiten"  # shared data between SatScan apps: connect to the EMS (publish the shared data, read capacity and cycles of other apps); off by default
CONF_EMS_GEVRAAGD = "ems_gevraagd"  # the question "Zal ik aansluiten op het EMS?" was answered (yes or no): it is not asked again
CONF_VOLG_HA = "volg_ha_kleuren"  # follow the colours of Home Assistant in a dark theme; off = Pro has its own dark blue (only the cards read it)
CONF_SHOW_ALL = "alles_tonen"  # show every block of the contract model, also those for another country
FIXED_KINDS = ["vast", "variabel"]
FEED_BASES = ["automatisch", "markt", "markt_opslag", "vast", "maandindex", "afname_zonder_eb"]
SALDEREN_TOT = "2026-12-31"  # NL: the last day of saldering (the energy tax back on feed-in up to the own consumption); from 1-1-2027 never
BONUS_YEARS = ["kalender", "contract"]


# Flanders
CONF_FLANDERS = "vlaanderen"
CONF_CAP_TARIFF = "capaciteitstarief"  # EUR/kW/year
CONF_OWN_LIMIT = "eigen_grens_w"  # W (shown in kW)

# rules (switches on the dashboard, like the REGELS block of the previous version; all on by default)
CONF_RULE_CHARGE = "regel_laden"
CONF_RULE_DISCHARGE = "regel_ontladen"
CONF_RULE_HOLD = "regel_vasthouden"
CONF_RULE_FEED_IN = "regel_terugleveren"
CONF_RULE_PEAK = "regel_piekafvlakking"  # Flanders: keep the quarter average import under the target limit
CONF_RULE_EV = "regel_auto"  # while the car charges the battery does not discharge (it may charge with solar surplus)
CONF_EV_ON_W, CONF_EV_ON_S, CONF_EV_OFF_W, CONF_EV_OFF_MIN = "auto_aan_w", "auto_aan_s", "auto_uit_w", "auto_uit_min"  # when "the car charges" starts and stops
CONF_EV_HOUSE = "bij_auto_laden"  # while the car charges: the batteries do not discharge (standard), or they still feed the house, never the car
EV_HOUSE_OPTIONS = ["niet_ontladen", "huis"]
EV_HOUSE_MARGE_W = 50.0  # the discharge stays this much under the house use without the car
EV_HOUSE_START_S = 60.0  # nothing is discharged in the first minute of a charge: the charger meter runs behind while the car ramps up
EV_HOUSE_VAST_S = 10.0  # the lowest house use of the last seconds counts: the meters are not read at the same moment
CONF_AWAY_FROM, CONF_AWAY_TO = "afwezig_van", "afwezig_tot"  # away from home, both days included (YYYY-MM-DD, empty = not away)
RULE_KEYS = (CONF_RULE_CHARGE, CONF_RULE_DISCHARGE, CONF_RULE_HOLD, CONF_RULE_FEED_IN, CONF_RULE_PEAK, CONF_RULE_EV)

# ---- control settings (the settings tab "Regelinstellingen"): targets, zero-on-the-meter regulation
# "Terugleveren tot (lading)" and the export limit are gone: the plan decides how far feeding in pays, the lowest level is that of the battery itself, and a power limit is set in the battery
# itself (Batterijprofielen: the maximum discharge power, read from the battery where there is an entity for it). See migrate.RETIRED_KEYS.
CONF_NOM_ON = "nom_aan"  # zero-on-the-meter regulation (PID) for self-consumption
CONF_NOM_TARGET = "nom_doel_w"  # W wanted grid power (+ = import)
CONF_NOM_HYST = "nom_hysterese_w"
CONF_NOM_IDLE = "nom_idle_s"  # seconds between two changes of the set-point
CONF_NOM_REGELAAR = "nom_regelaar"  # "meter": the regulation on the meter only with a profile per meter pace (standard); "sprong": the regulation of 22/23-11 (stilgezet). No screen: an option only.
CONF_NOM_KP = "nom_kp"
CONF_NOM_KI = "nom_ki"
CONF_NOM_KD = "nom_kd"
CONF_NOM_ERR_DAMP = "nom_demping_fout"  # % damping of the error signal
CONF_NOM_OUT_DAMP = "nom_demping_uit"  # % damping of the output
CONF_FIRST_DONE = "eerste_klaar"  # False = a new installation whose first start was never finished: only the entities of the first start exist. Set once, never back. Missing = an installation from before: everything
CONF_LAYOUT = "opzet_naar_behoefte"  # True = a new installation: settings and sensors only for the batteries that are there (no empty second battery). Missing = as before
CONF_SETUP_DONE = "setup_done"  # the first start in the panel is finished (a missing value counts as finished: entries made before the first start existed)
CONF_WEAR_ROTATION = "slijtage_wissel"  # how often the unit that leads changes: "dag" (default), "week" or "halfuur" (v1.2.2: by charge level; replaces the month list of the half-hour rotation)
CONF_WARM_GRENS = "te_warm_vanaf"  # degrees C from which a battery with a temperature sensor is relieved (30 to 45, default 35); the return limit is 5 degrees lower
CONF_EXP_AUTO = "experiment_auto_thuisbatterij"  # the experiment Auto uit thuisbatterij: the button in the menu, and on + Pro on Steer = the home battery really discharges for the car (it replaces the experiment Capaciteit, which is a plain button now)
CONF_EXP_WEAR = "experiment_slijtage"  # show the experiment Slijtage verdelen (tile in Instellingen)
CONF_NOM_HIST = "nom_uurgeschiedenis"  # hour history of Nul op de Meter quality (Expert toggle, default on)
CONF_WEAR_CT = "slijtage_ct"  # wear in ct per kWh as the user fills it in (0 = none): added to the floor with "Slijtage meerekenen" on and no measured values of Battery Capacity Pro
CONF_EV_ON_USE = "ev_aan_gebruiken"  # use the chosen on/off sensor of the car (default); off = Pro looks at the power and the chosen sensor stays as it is
CONF_WEAR_COUNT = "slijtage_meerekenen"  # (29-11-2026) off (default): only the efficiency and the floor count; on: the plan stays within the cycle budget of the warranty
CONF_WEAR_ON = "slijtage_aan"  # balance the wear between battery units (shares for units of equal power, hold level for a unit that was full long)
CONF_STEER_MODE = "stuurmodus"  # "schaduw" (default) | "sturen": the main switch. Not an option: the coordinator keeps the choice in Pro's own storage and applies it again after a restart (checks first).
CONF_STEER_MT1 = "stuur_mt1"  # steer unit MT1 when Pro steers
CONF_STEER_MT2 = "stuur_mt2"  # steer unit MT2: on by default like MT1
PHASE_UNIT_KEYS = {u: f"fase_{u.lower()}" for u in UNIT_KEYS}  # per battery the phase it is on: weet_niet (Pro finds out with a test) | 1 | 2 | 3
STEER_UNIT_KEYS = {u: f"stuur_{u.lower()}" for u in UNIT_KEYS}  # one switch per battery, on by default (a battery Pro found itself also needs its confirmation)
# A battery on pause is not steered and not counted in the plan; only the user switches it on again (pauze.py)
PAUSE_UNIT_KEYS = {u: f"pauze_{u.lower()}" for u in UNIT_KEYS}
# A battery Pro found by itself is only steered after the user confirmed it: the setting holds the device id of the battery that was confirmed for this unit
# (empty = not confirmed = the battery stays in Shadow). A different battery behind the unit (another device) is not confirmed. The two units set up by hand are already confirmed.
CONF_CONFIRMED_MT1 = "bevestigd_mt1"
CONF_CONFIRMED_MT2 = "bevestigd_mt2"
CONFIRM_UNIT_KEYS = {u: f"bevestigd_{u.lower()}" for u in UNIT_KEYS}
MODES = ["zelfverbruik", "laden_net", "laden_zon", "verkopen", "stand_by", "stop"]  # what the battery does (Pro's own words)
STEER_SHADOW = "schaduw"
STEER_ACTIVE = "sturen"

STEER_OPTIONS = [STEER_SHADOW, STEER_ACTIVE]


CONTRACT_DYNAMIC = "dynamisch"
CONTRACT_FIXED = "vast"
TARIFF_SINGLE = "enkel"
TARIFF_DUAL = "dubbel"
BASIS_EXCL = "excl"
BASIS_INCL = "incl"
BASIS_ALL_IN = "all-in"
CONTRACTS = [CONTRACT_FIXED, CONTRACT_DYNAMIC]
TARIFFS = [TARIFF_SINGLE, TARIFF_DUAL]
BASES = [BASIS_EXCL, BASIS_INCL, BASIS_ALL_IN]

# the rules switch along when the kind of contract really changes: to dynamic the four rules go to Pro's standard (on),
# to fixed the rules that only exist for dynamic go off and discharging stays on (Nul op de Meter discharges). Peak shaving and the car rule hold for both contracts and stay as they are.
RULES_PER_CONTRACT: dict[str, dict[str, bool]] = {
    CONTRACT_DYNAMIC: {"regel_laden": True, "regel_vasthouden": True, "regel_ontladen": True, "regel_terugleveren": True},
    CONTRACT_FIXED: {"regel_laden": False, "regel_vasthouden": False, "regel_ontladen": True, "regel_terugleveren": False},
}
# VAT (%) and energy tax (EUR/kWh excl. VAT) per country and year: what Pro fills in itself. Only values that are known; a missing year or amount is
# never invented (then the user's value or the profile counts). Add the energy tax of a new year here once it is published (one number).
_ENERGY_TAX: dict[str, dict[int, float]] = {
    "nl": {2026: 0.09161,  # 0.11085 incl. VAT (hoofdstuk 11)
           2027: 0.08802},  # 0.1065 incl. VAT (government amounts)
    # new in the table. An installation from before 1.2.0 keeps the amount it calculated with (CONF_ENERGY_TAX_FIXED, migrate.energy_tax_freeze).
    "be": {2026: 0.0422, 2027: 0.0392},
    "de": {2026: 0.04996, 2027: 0.03721},  # the electricity tax plus the three levies
    "at": {2026: 0.001, 2027: 0.015},
}
TAX_NEW_1_2_0 = ("be", "de", "at")  # the countries whose energy tax came into the table with 1.2.0
TAXES: dict[str, dict[int, dict[str, float]]] = {
    land: {jaar: {"btw": VAT_BY_COUNTRY[land], "energiebelasting": eb} for jaar, eb in jaren.items()} for land, jaren in _ENERGY_TAX.items()}


def taxes(country: str | None, year: int) -> dict[str, float]:
    """The VAT and energy tax Pro knows for a country and year ({} when unknown)."""
    return dict(TAXES.get(str(country or "").lower(), {}).get(int(year), {}))


def energy_tax_table(country: str | None) -> dict[int, float]:
    """year -> energy tax (EUR/kWh excl. VAT) Pro knows for this country."""
    return {y: v[CONF_ENERGY_TAX] for y, v in TAXES.get(str(country or "").lower(), {}).items() if CONF_ENERGY_TAX in v}


def energy_tax_follows(value: object, country: str | None, fixed: object = "") -> bool:
    """Does the stored setting follow the table: empty, or the amount of a known year (what a profile or Pro's own screen fills in). Without a table for the country: no.
    ``fixed`` (the option CONF_ENERGY_TAX_FIXED, 22-12-2026): the country for which the amount was kept as it was; in that country it never follows, also when it is 0 or equal to an amount of the table.
    In another country (the user changed it) that kept amount says nothing any more: a 0 or an amount of the old table then follows the table; an own amount stays an own amount."""
    tab = energy_tax_table(country)
    if not tab:
        return False
    if value in (None, ""):
        return True
    try:
        v = float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return False
    land = str(fixed or "").lower()
    if land and land == str(country or "").lower():
        return False
    if land and (abs(v) <= 1e-9 or any(abs(v - x) <= 1e-9 for x in energy_tax_table(land).values())):
        return True
    return any(abs(v - x) <= 1e-9 for x in tab.values())


DEFAULTS: dict[str, object] = {
    CONF_SENSOR_NET: "", CONF_SENSOR_NET_EXPORT: "", CONF_SENSOR_SOLAR: "", CONF_SENSOR_EV: "", CONF_SENSOR_NET_OWN: "", CONF_SENSOR_SOLAR_OWN: "", CONF_SENSOR_EV_OWN: "", CONF_SENSOR_EV_ON: "", CONF_SENSOR_HP: "", CONF_SENSOR_PEAK: "", CONF_SOLAR_TODAY: "", CONF_SOLAR_TOMORROW: "",
    CONF_PRICE_SENSOR: "", CONF_PRICE_BASIS: BASIS_INCL, CONF_COUNTRY: COUNTRY_AUTO, CONF_DAL_FROM: DAL_AUTO, CONF_DAL_TO: DAL_AUTO, CONF_SUPPLIER: "",
    **{unit_opt(u, f): 0 for u in UNIT_KEYS for f in UNIT_FIELDS if f != "standby_w"},  # (rendement: 0 = automatic)
    **{k: "weet_niet" for k in PHASE_UNIT_KEYS.values()},
    **{unit_opt(u, "standby_w"): STANDBY_W_MARSTEK for u in UNIT_KEYS},  # standby use of a unit (W): what a resting battery draws is filtered out of the measured power (0 = no filter); 25 W for the Marstek units
    CONF_DEFAULT_POWER: 2500, CONF_ROUND_TRIP: 85, CONF_MIN_SPREAD: 10, CONF_SPREAD_AUTO: True, CONF_MARGIN: 0.3, CONF_RESERVE_KWH: 0.0, CONF_RESERVE_MODE: "vast",
    CONF_CONTRACT: CONTRACT_DYNAMIC, CONF_TARIFF: TARIFF_SINGLE, CONF_PRICE_FIXED: 0.30, CONF_PRICE_DAY: 0.35, CONF_PRICE_NIGHT: 0.25,
    CONF_FEED_IN_PRICE: 0.0,
    CONF_VAT: 21.0, CONF_PRICE_FACTOR: 1.0, CONF_PRICE_FACTOR_FEED: 1.0, CONF_STORAGE_FEE: 0.0, CONF_FEED_IN_FEE: 0.02, CONF_FEED_IN_BONUS: 10.0, CONF_BONUS_FROM: 8, CONF_BONUS_TO: 17, CONF_BONUS_AUTO: False,
    CONF_FEED_IN_FIXED: 0.077, CONF_ENERGY_TAX: 0.0, CONF_FEED_IN_MARKUP: 0.0, CONF_CONTRACT_START: "",
    CONF_FIXED_KIND: "vast", CONF_FEED_FOLLOWS: False, CONF_OWN_BUY: "", CONF_OWN_SELL: "", CONF_FEED_FACTOR: 1.0, CONF_FEED_ADD_CT: 0.0, CONF_MAINT: "uit", CONF_PHASES: "weet_niet", CONF_FUSE: "niet_gekozen", CONF_FUSE_OWN: 25.0, CONF_FUSE_OK: False, CONF_FEED_BASIS: "automatisch", CONF_FEED_MONTHLY: 0.0, CONF_FEE_TIER_KWH: 0, CONF_FEE_ABOVE: 0.0, CONF_BONUS_ON: True, CONF_BONUS_POSITIVE: True, CONF_BONUS_CAP_KWH: 0, CONF_BONUS_YEAR: "kalender",
    CONF_BONUS_CAP_PRICE: 0.0, CONF_BONUS_BATTERY: True, CONF_FLOOR_ON: False, CONF_FLOOR: 0.0, CONF_EEG_NO_NEGATIVE: True, CONF_FEED_START_KWH: 0, CONF_NET_ON: False, CONF_NET_HIGH: 0.0, CONF_NET_LOW: 0.0, CONF_NET_FROM: 7, CONF_NET_TO: 23,
    CONF_FIXED_FEE: 0.0, CONF_FEED_LIMIT_PCT: 100, CONF_SOLAR_KWP: 0.0, CONF_SHOW_ALL: False, CONF_VOLG_HA: False, CONF_EMS_AANSLUITEN: False, CONF_EMS_GEVRAAGD: False,
    CONF_FLANDERS: False, CONF_CAP_TARIFF: 55, CONF_OWN_LIMIT: 0,
    CONF_RULE_CHARGE: True, CONF_RULE_DISCHARGE: True, CONF_RULE_HOLD: True, CONF_RULE_FEED_IN: True,
    CONF_RULE_PEAK: True, CONF_RULE_EV: True, CONF_EV_ON_USE: True, CONF_EV_HOUSE: "niet_ontladen", CONF_AWAY_FROM: "", CONF_AWAY_TO: "", CONF_EV_ON_W: 1000, CONF_EV_ON_S: 60, CONF_EV_OFF_W: 500, CONF_EV_OFF_MIN: 3,
    CONF_NOM_REGELAAR: "meter", CONF_NOM_ON: True, CONF_NOM_TARGET: 0, CONF_NOM_HYST: 30, CONF_NOM_IDLE: 5, CONF_NOM_KP: 0.3, CONF_NOM_KI: 0.3, CONF_NOM_KD: 0.1,
    CONF_NOM_ERR_DAMP: 20, CONF_NOM_OUT_DAMP: 0, CONF_NOM_HIST: True, CONF_WEAR_ON: False, CONF_WEAR_COUNT: False, CONF_WEAR_CT: 0.0, CONF_WEAR_ROTATION: "dag", CONF_WARM_GRENS: 35, CONF_EXP_AUTO: False, CONF_AUTO_VAN: "23", CONF_AUTO_TOT: "07", CONF_EXP_WEAR: False, CONF_SETUP_DONE: True, CONF_STEER_MODE: STEER_SHADOW, **{k: True for k in STEER_UNIT_KEYS.values()},
    **{k: "" for k in CONFIRM_UNIT_KEYS.values()},
    **{k: False for k in PAUSE_UNIT_KEYS.values()},
}

# Fields of every step of the settings flow (the flow builds its forms from this; a test checks every field has a label in NL, EN and DE)
STEP_FIELDS: dict[str, list[str]] = {
    "bronnen": [CONF_SENSOR_NET, CONF_SENSOR_NET_EXPORT, CONF_SENSOR_SOLAR, CONF_SENSOR_EV, CONF_SENSOR_EV_ON, CONF_SOLAR_TODAY, CONF_SOLAR_TOMORROW, CONF_SENSOR_NET_OWN, CONF_SENSOR_SOLAR_OWN, CONF_SENSOR_EV_OWN],
    "batterij": [CONF_ROUND_TRIP, CONF_MIN_SPREAD, CONF_MARGIN, CONF_RESERVE_KWH, CONF_DEFAULT_POWER, *(unit_opt(u, f) for u in UNIT_KEYS for f in UNIT_FIELDS)],
    "contract": [CONF_CONTRACT, CONF_FLANDERS, CONF_CONTRACT_START],
    "vast": [CONF_TARIFF, CONF_FEED_IN_PRICE],
    "vast_enkel": [CONF_PRICE_FIXED],
    "vast_dubbel": [CONF_PRICE_DAY, CONF_PRICE_NIGHT],
    "dynamisch": [CONF_PRICE_SENSOR, CONF_PRICE_BASIS, CONF_VAT, CONF_PRICE_FACTOR, CONF_PRICE_FACTOR_FEED, CONF_STORAGE_FEE, CONF_ENERGY_TAX, CONF_FEED_IN_FEE, CONF_FEED_IN_MARKUP, CONF_FEED_IN_BONUS, CONF_BONUS_FROM,
                  CONF_BONUS_TO, CONF_FEED_IN_FIXED],
    "vlaanderen": [CONF_CAP_TARIFF, CONF_OWN_LIMIT, CONF_SENSOR_PEAK],
}
SELECT_OPTIONS: dict[str, list[str]] = {**{k: fasegrens.UNIT_FASE for k in PHASE_UNIT_KEYS.values()}, CONF_EV_HOUSE: EV_HOUSE_OPTIONS, CONF_PHASES: fasegrens.FASEN, CONF_FUSE: fasegrens.KEUZES, CONF_MAINT: MAINT_OPTIONS, CONF_RESERVE_MODE: RESERVE_MODES, CONF_FIXED_KIND: FIXED_KINDS, CONF_FEED_BASIS: FEED_BASES, CONF_BONUS_YEAR: BONUS_YEARS, CONF_STEER_MODE: [STEER_SHADOW, STEER_ACTIVE], CONF_CONTRACT: CONTRACTS, CONF_TARIFF: TARIFFS, CONF_PRICE_BASIS: BASES, CONF_COUNTRY: [COUNTRY_AUTO, *COUNTRIES], CONF_DAL_FROM: DAL_OPTIONS, CONF_DAL_TO: DAL_OPTIONS, CONF_AUTO_VAN: AUTO_NACHT_OPTIONS, CONF_AUTO_TOT: AUTO_NACHT_OPTIONS, CONF_WEAR_ROTATION: ["halfuur", "dag", "week"]}

# the start of a NEW installation: no feeding in until the user switches it on. The power of a battery is what the user set with the software of
# its maker, Pro adds no limit of its own: until then a new installation got this power for all nine places, and who has it keeps it (see ``coordinator._lege_plaatsen`` for the places without a battery)
VOORZICHTIG_W = 800
CONF_VOORZICHTIG = "voorzichtig_begin"  # set only at a new installation: a change of the kind of contract does not switch feeding in on by itself

# keys taken over once from the previous version (same meaning, same name)
TAKEOVER_KEYS = (CONF_SENSOR_NET, CONF_SENSOR_SOLAR, CONF_SENSOR_EV, CONF_SOLAR_TODAY, CONF_SOLAR_TOMORROW, CONF_MARGIN, CONF_CONTRACT,
                 CONF_TARIFF, CONF_PRICE_FIXED, CONF_PRICE_DAY, CONF_PRICE_NIGHT, CONF_FEED_IN_PRICE,
                 CONF_VAT, CONF_STORAGE_FEE, CONF_FEED_IN_FEE, CONF_FEED_IN_BONUS, CONF_BONUS_FROM, CONF_BONUS_TO,
                 CONF_FEED_IN_FIXED, CONF_FLANDERS, CONF_CAP_TARIFF, CONF_OWN_LIMIT)

# read-only sources
NORDPOOL_DOMAIN = "nordpool"  # the only live price source: its sensors carry raw_today / raw_tomorrow
PROFILE_ENTITY_2X = "sensor.batterijplan_verbruiksprofiel"  # one-time seed of the learned consumption profile
SOLCAST_FALLBACK = ["sensor.solcast_pv_forecast_forecast_today", "sensor.solcast_pv_forecast_forecast_tomorrow"]
CARD_VERSIONS_KEY = "batterijplan_pro_card_versions"  # hass.data: file name -> the version (hash) in the address of the file served since this start
ISSUE_TRACKER = "https://github.com/satscan1/batterijplan-pro/issues"  # where "Report" sends a message: the issue_tracker of manifest.json
REPORT_URL = f"/api/{DOMAIN}/report"  # the report page: REPORT_URL/<entry id>/full
