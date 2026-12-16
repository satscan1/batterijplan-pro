"""Price per quarter for Batterijplan Pro (no Home Assistant imports).

One function gives, for every quarter, the price paid for imported energy (``buy``) and the price received for
exported energy (``sell``), in EUR/kWh including VAT. It covers every contract kind:

* dynamic : the Nord Pool price of the quarter (the only live price source), converted to what you pay and receive: VAT,
            supplier mark-up, feed-in fee and a daytime bonus on a positive feed-in price. The Nord Pool price can be
            excluding VAT, including VAT (as many price sensors are) or already all-in (``basis``);
* vast    : one fixed price, fixed feed-in price (a variable contract prices the same way: the price the user fills in);
* dag_nacht (fixed, dual rate): day price or night/weekend price (off-peak hours), fixed feed-in price.

The SAME function prices the plan and the real quarters, so plan and reality are always compared at equal prices.
Fixed contracts have a price for every quarter, so their horizon is always the end of tomorrow; a dynamic contract
reaches as far as the Nord Pool sensor lists (tomorrow appears after about 13:00; while it is not valid, today only).
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any, Callable

try:  # package import (Home Assistant) or flat import (offline tests)
    from . import sunlight
except ImportError:  # pragma: no cover
    import sunlight  # type: ignore[no-redef]

try:  # package import (Home Assistant) or flat import (offline tests)
    from . import tijd
except ImportError:  # pragma: no cover
    import tijd  # type: ignore[no-redef]

try:  # package import (Home Assistant) or flat import (offline tests)
    from .const import SALDEREN_TOT
except ImportError:  # pragma: no cover
    from const import SALDEREN_TOT  # type: ignore[no-redef]

QUARTER = 900
CONTRACT_DYNAMIC = "dynamisch"
CONTRACT_FIXED = "vast"
CONTRACT_DAYNIGHT = "dag_nacht"


@dataclass
class PriceModel:
    contract: str = CONTRACT_DYNAMIC
    time_zone: str = "Europe/Amsterdam"
    # fixed / dual rate (EUR/kWh incl. VAT)
    price_fixed: float = 0.30
    price_day: float = 0.35
    price_night: float = 0.25
    feed_in_price: float = 0.0  # fixed contract: EUR/kWh paid for feed-in
    is_dal: Callable[[datetime], bool] | None = None  # off-peak test for dual rate (daluren.is_dal with the settings)
    # dynamic
    basis: str = "incl"  # what the Nord Pool price contains: "excl" (excl. VAT), "incl" (incl. VAT), "all-in" (everything)
    vat: float = 0.21  # fraction
    storage_fee: float = 0.0  # EUR/kWh excl. VAT (supplier mark-up, "inkoopopslag")
    energy_tax: float = 0.0  # EUR/kWh excl. VAT on imported energy (energiebelasting); only for a Nord Pool price that does not hold it yet
    feed_in_markup: float = 0.0  # % on the market part of the feed-in price: feed-in = market price x (1 + x %), only when the market price is positive
    feed_in_fee: float = 0.02  # EUR/kWh added to the exchange price when feeding in
    feed_in_bonus: float = 10.0  # % extra on a positive feed-in price in daytime
    bonus_from: int = 8
    bonus_to: int = 17
    bonus_auto: bool = False  # True: the daytime is sunrise to sunset of that day (needs ``location``), the fixed hours above are then not used
    location: tuple[float, float] | None = None  # (latitude, longitude) of the home, for ``bonus_auto``
    fixed_feed_in: float | None = None  # EUR/kWh fixed feed-in tariff (Germany): replaces the market-based feed-in price
    # Contract model : every block is off or neutral at its default, so a model that does not set them prices exactly as before (see docs 11)
    feed_basis: str = "automatisch"  # "automatisch" (fixed when ``fixed_feed_in`` is set, else market + add-on: as before), "markt" (bare market price), "markt_opslag" (market + add-on), "vast" (fixed_feed_in), "maandindex" (feed_monthly, the same all month), "afname_zonder_eb" (market price incl. VAT + add-on, saldering: see below)
    feed_monthly: float = 0.0  # EUR/kWh the monthly index pays (basis "maandindex")
    fee_tier_kwh: float = 0.0  # 0 = one add-on; else the add-on above applies up to this many kWh of feed-in in the year, ``fee_above`` after that
    fee_above: float = 0.0  # EUR/kWh add-on after the tier (may be negative: feed-in costs)
    bonus_on: bool = True  # the block "bonus in percent" (feed_in_bonus with its window and conditions)
    bonus_positive_only: bool = True  # the bonus only counts when the basis is positive; off: the percentage counts over the size of the basis
    bonus_cap_kwh: float = 0.0  # 0 = none; else the bonus (and the add-on tier) stop after this many kWh of feed-in in the year (``ytd_kwh``)
    bonus_cap_price: float = 0.0  # 0 = none; else the bonus is worked out over the basis up to this amount only
    bonus_battery: bool = True  # False: the bonus only counts over the part of the feed-in that is solar surplus of the quarter (see ``prices_split``)
    floor_on: bool = False  # the block "floor": the feed-in price never goes below ``floor``
    floor: float = 0.0  # EUR/kWh, 0 = never negative
    eeg_no_negative: bool = False  # basis "vast" with a negative market price: no compensation (Germany, new installations)
    ytd_kwh: float = 0.0  # kWh fed in so far in the calendar or contract year (the engine sets it from its own counter)
    fixed_follows: bool = False  # (1.0.1) fixed contract: the feed-in price follows the market: market price (excl. VAT) x ``fixed_factor`` + ``fixed_add``; the purchase price stays fixed
    fixed_factor: float = 1.0
    fixed_add: float = 0.0  # EUR/kWh, may be negative
    own_buy: dict[int, float] | None = None  # (1.0.1) own price sensor: purchase price per quarter, all-in, EUR/kWh: replaces the calculation for that quarter (a quarter the sensor does not list is calculated as before)
    own_sell: dict[int, float] | None = None  # (1.0.1) the same for the feed-in price; goes before "feed-in follows the market"
    net_on: bool = False  # the block "time-dependent network tariff" (Wallonia, Germany Modul 3)
    net_hi: float = 0.0  # EUR/kWh excl. VAT added to the purchase price inside the window
    net_lo: float = 0.0  # EUR/kWh excl. VAT added outside the window
    net_from: int = 7
    net_to: int = 23
    # Saldering : with basis "afname_zonder_eb" the energy tax comes on top of the feed-in price on quarters up to and including ``salder_tot`` (ISO day,
    # NL: 2026-12-31), but only while the own consumption of the period is not yet used up (``salder_ruimte_kwh`` = kWh taken from the grid minus kWh fed in, so far); after that never
    factor_buy: float = 1.0  # (punt 21) dynamic contract: factor on the market price when taking from the grid (not on an all-in price)
    factor_sell: float = 1.0  # the same when feeding in
    fee_in_bonus: bool = False  # supplier Zonneplan: from the day after SALDEREN_TOT the add-on on feed-in only comes with the sun bonus
    salder_tot: str = ""
    salder_ruimte_kwh: float = 0.0
    # the energy tax per year from Pro's own table (const.TAXES), only when the setting is the table value (not an own value and not another profile value):
    # a quarter in a year with a known amount uses that amount, any other year the setting. Empty = always the setting (as before).
    energy_tax_year: dict[int, float] | None = None


def energy_tax(m: PriceModel, local: datetime) -> float:
    """The energy tax (EUR/kWh excl. VAT) of this quarter: the amount of its year from the table when the model has one, else the setting."""
    if m.energy_tax_year:
        return m.energy_tax_year.get(local.year, m.energy_tax)
    return m.energy_tax


def horizon_end(now_ts: float, tz: str) -> int:
    """Timestamp of the start of the day after tomorrow (local): the end of the fixed-contract horizon."""
    z = tijd.zone(tz)
    d = datetime.fromtimestamp(now_ts, z).date() + timedelta(days=2)
    return int(datetime(d.year, d.month, d.day, tzinfo=z).timestamp())


PLAN_VOORUIT_S = 90  # a plan made in the last 1.5 minutes of a quarter starts at the next one


def quarter_start(now_ts: float) -> int:
    """First quarter that still counts for a PLAN made now: the quarter now, or in its last ``PLAN_VOORUIT_S`` seconds the next one. For "the price now" use ``series_from_now``."""
    return int((now_ts + PLAN_VOORUIT_S) // QUARTER * QUARTER)


def _daytime(m: PriceModel, t: int, local: datetime) -> bool:
    """Is quarter start ``t`` in the daytime of the bonus: sunrise to sunset (automatic, when the place is known), else the fixed hours."""
    if m.bonus_auto and m.location is not None:
        day = sunlight.is_day(t, m.location[0], m.location[1], m.time_zone)
        if day is not None:
            return day
    return m.bonus_from <= local.hour < m.bonus_to


def _net_tariff(m: PriceModel, local: datetime) -> float:
    """EUR/kWh excl. VAT the time-dependent network tariff adds to the purchase price in this quarter (0 when the block is off)."""
    if not m.net_on:
        return 0.0
    h = local.hour
    inside = (m.net_from <= h < m.net_to) if m.net_from <= m.net_to else (h >= m.net_from or h < m.net_to)
    return m.net_hi if inside else m.net_lo


def _fee(m: PriceModel) -> float:
    return m.fee_above if (m.fee_tier_kwh > 0 and m.ytd_kwh >= m.fee_tier_kwh) else m.feed_in_fee


def _basis(m: PriceModel, ex: float) -> float:
    """The feed-in basis of a quarter (EUR/kWh): the bare market price, the market price plus the add-on (in two tiers when asked), or the monthly index.
    "afname_zonder_eb" (Zonneplan, 24-11-2026): the purchase price without the energy tax, so the market price WITH VAT plus the add-on (the add-on as the supplier names it, incl. VAT)."""
    if m.feed_basis == "markt":
        return ex
    if m.feed_basis == "maandindex":
        return m.feed_monthly
    if m.feed_basis == "afname_zonder_eb":
        return ex * (1 + m.vat) + _fee(m)
    return ex + _fee(m)


def all_in_ex(m: PriceModel, p: float, local: datetime) -> float:
    """The bare market price (EUR/kWh excl. VAT) inside an all-in price: VAT, the mark-up of the supplier and the energy tax taken off, the factor on the purchase undone. The time-dependent network
    tariff is not taken off: ``_split_calc`` adds it on top of an all-in price, so it is not in it."""
    return (p / (1 + m.vat) - m.storage_fee - energy_tax(m, local)) / (m.factor_buy or 1.0)


def market_ex(m: PriceModel, p: float, local: datetime) -> float:
    """The market price excluding VAT (EUR/kWh) from the price as the sensor lists it (``basis``: excl is taken as listed, incl has the VAT stripped, all-in is worked back), the same reading as for a dynamic contract."""
    if m.basis == "all-in":
        return all_in_ex(m, p, local)
    return p / (1 + m.vat) if m.basis == "incl" else p


def fixed_feed(m: PriceModel, raw: float | None, local: datetime) -> float:
    """Feed-in price of a fixed contract in EUR/kWh: the fixed price, or, when the contract follows the market and the market price of the quarter is known, market (excl. VAT) x factor + add-on (may be negative)."""
    if m.fixed_follows and raw is not None:
        return market_ex(m, float(raw), local) * m.fixed_factor + m.fixed_add
    return m.feed_in_price


def salderen(m: PriceModel, local: datetime) -> bool:
    """Does the energy tax come on top of the feed-in price in this quarter (saldering: basis "afname_zonder_eb", up to and including ``salder_tot``, own consumption not used up)?"""
    return m.feed_basis == "afname_zonder_eb" and bool(m.salder_tot) and local.date().isoformat() <= m.salder_tot and m.salder_ruimte_kwh > 0


def feed_in_price(m: PriceModel, t: int, ex: float, solar: bool, local: datetime) -> tuple[float, float]:
    """(price for feed-in without the bonus, price with the bonus) in EUR/kWh, ``ex`` = the market price without VAT. Per quarter at most ONE percentage counts: inside the bonus window the
    bonus, outside it the percentage "market price plus" (``feed_in_markup``); never both (until 20-11-2026 they were stacked: 10 % and 10 % gave 21 % on the market part)."""
    if m.feed_basis in ("vast", "automatisch") and m.fixed_feed_in is not None:
        v = 0.0 if (m.eeg_no_negative and ex < 0) else m.fixed_feed_in  # no bonus on a fixed tariff
        return v, v
    base = _basis(m, ex)
    # the add-on (the purchase fee) is part of the sun bonus: the basis is the bare market price with VAT, the add-on comes only with the bonus
    fee_in_bonus = m.fee_in_bonus and m.feed_basis == "afname_zonder_eb" and local.date().isoformat() > SALDEREN_TOT
    if fee_in_bonus:
        base = ex * (1 + m.vat)
    bbase = ex + _fee(m) if m.feed_basis == "afname_zonder_eb" else base  # the bonus is over the market price WITHOUT VAT plus the add-on (Zonneplan: 10 % of EPEX + 0,02), never over VAT or tax
    eb = energy_tax(m, local) * (1 + m.vat) if salderen(m, local) else 0.0  # saldering: the energy tax back, incl. VAT (no bonus over it)
    base += eb
    plain = base + (ex * m.feed_in_markup / 100 if (ex > 0 and m.feed_in_markup) else 0.0)  # "market price plus a percentage": on the market part, only while that is positive
    full = plain
    window = solar or _daytime(m, t, local)
    if m.bonus_on and m.feed_in_bonus and window and not (m.bonus_cap_kwh > 0 and m.ytd_kwh >= m.bonus_cap_kwh) and (bbase > 0 or not m.bonus_positive_only):
        over = abs(bbase) if m.bonus_cap_price <= 0 else min(abs(bbase), m.bonus_cap_price)
        full = base + over * m.feed_in_bonus / 100 + (_fee(m) if fee_in_bonus else 0.0)  # the bonus replaces the percentage inside its window
    if m.floor_on:
        plain, full = max(plain, m.floor), max(full, m.floor)
    return plain, full


def prices_split(m: PriceModel, t: int, raw: float | None = None, solar: bool = False) -> tuple[float, float, float]:
    """(1.0.1) ``_split_calc`` with the own price sensors on top: a price the sensor lists for this quarter counts as given (all-in: no tax, mark-up, bonus or VAT is added)."""
    buy, sell, sell_sol = _split_calc(m, t, raw, solar)
    if m.own_buy is not None and t in m.own_buy:
        buy = m.own_buy[t]
    if m.own_sell is not None and t in m.own_sell:
        sell = sell_sol = m.own_sell[t]
    return buy, sell, sell_sol


def own_forward(attrs: dict[str, Any], now_ts: float) -> dict[int, float]:
    """(1.0.1) The prices of an own price sensor (same reading and units as the price sensor: lists per hour or quarter, EUR/kWh, ct/kWh or EUR/MWh); empty when the sensor lists no price from this quarter on."""
    got = list_prices(attrs)
    return got if any(t >= now_ts // QUARTER * QUARTER for t in got) else {}


def _split_calc(m: PriceModel, t: int, raw: float | None = None, solar: bool = False) -> tuple[float, float, float]:
    """(buy, sell, sell for the solar surplus) in EUR/kWh at quarter start ``t``. The last two are equal unless the switch "bonus also for battery power" is off: then ``sell`` is the price
    without the bonus (what the battery gets when it feeds in) and the third is the price with the bonus (what the solar surplus gets)."""
    local = datetime.fromtimestamp(t, tijd.zone(m.time_zone))
    if m.contract == CONTRACT_FIXED:
        f = fixed_feed(m, raw, local)
        return m.price_fixed, f, f
    if m.contract == CONTRACT_DAYNIGHT:
        dal = bool(m.is_dal(local)) if m.is_dal else False
        f = fixed_feed(m, raw, local)
        return (m.price_night if dal else m.price_day), f, f
    p = float(raw or 0.0)
    net = _net_tariff(m, local)
    if m.basis == "all-in":  # (issue 18) what you pay is the listed price; feed-in starts from the market price inside it, not from the all-in price
        buy, ex = p + net * (1 + m.vat), all_in_ex(m, p, local) * m.factor_sell
    elif m.basis == "excl":
        ex = p * m.factor_sell
        buy = (p * m.factor_buy + m.storage_fee + energy_tax(m, local) + net) * (1 + m.vat)
    else:  # "incl": the price already holds VAT; strip it for the feed-in side, add VAT only on the mark-up
        ex = p / (1 + m.vat) * m.factor_sell
        buy = p * m.factor_buy + (m.storage_fee + energy_tax(m, local) + net) * (1 + m.vat)
    plain, full = feed_in_price(m, t, ex, solar, local)
    return buy, (full if m.bonus_battery else plain), full


def prices_at(m: PriceModel, t: int, raw: float | None = None, solar: bool = False) -> tuple[float, float]:
    """(buy, sell) in EUR/kWh at quarter start ``t``. ``raw`` = the Nord Pool price in EUR/kWh as the sensor lists it
    (dynamic only); ``solar`` = there is solar production in the quarter (counts as daytime for the bonus)."""
    b, s, _ = prices_split(m, t, raw, solar)
    return b, s


def _ts(v: Any) -> float | None:
    """Timestamp of a Nord Pool start / end (ISO text or datetime)."""
    if isinstance(v, datetime):
        return v.timestamp()
    if isinstance(v, str):
        try:
            return datetime.fromisoformat(v).timestamp()
        except ValueError:
            return None
    return None


# attribute names of the price list in a sensor, per layout (today first, tomorrow second): the Nord Pool layout and the other layouts that are read the same way
LIST_ATTRS = (("raw_today", "raw_tomorrow"), ("prices_today", "prices_tomorrow"), ("prices", "tomorrow_prices"), ("data",), ("forecast",), ("rates",), ("forecasts",))
START_KEYS = ("start", "start_time", "from", "startsAt", "datetime", "time", "hour", "timestamp", "start_date")
END_KEYS = ("end", "end_time", "till", "to", "end_date")
ZONNEPLAN_DEEL = 1e7  # the Zonneplan integration lists its amounts as whole numbers of EUR x 10 million
VALUE_KEYS = ("value", "price", "price_per_kwh", "value_inc_vat", "total", "electricity_price", "per_kwh")


def _zonneplan_value(e: dict[str, Any]) -> float | None:
    """EUR/kWh, all-in, of an entry in one of the two Zonneplan layouts (``price_tax_included.amount``; in the hourly list ``electricity_price`` next to ``electricity_price_excl_tax``); None = not such an entry."""
    x = e.get("price_tax_included")
    v = x.get("amount") if isinstance(x, dict) else (e.get("electricity_price") if "electricity_price_excl_tax" in e else None)
    try:
        return None if v is None else float(v) / ZONNEPLAN_DEEL
    except (TypeError, ValueError):
        return None


def zonneplan_layout(attrs: dict[str, Any]) -> bool:
    """Is this a price list of Zonneplan? Then its prices are all-in, whatever the setting of the price basis says."""
    return any(isinstance(e, dict) and _zonneplan_value(e) is not None for e in (attrs.get("forecast") or [])[:1])


BE_WAARDEN = ("all_in", "injection")  # the domain be_electricity_prices: attributes today / tomorrow, rows {start, energy, network, taxes, all_in} (injection sensor: {start, injection}), EUR/kWh


def be_layout(attrs: dict[str, Any], waarden: tuple[str, ...] = BE_WAARDEN) -> bool:
    """Is this a price list of be_electricity_prices? Only its rows carry ``all_in`` (purchase, all-in incl. VAT) or ``injection``."""
    lst = attrs.get("today")
    return isinstance(lst, (list, tuple)) and bool(lst) and isinstance(lst[0], dict) and any(w in lst[0] for w in waarden)


def all_in_layout(attrs: dict[str, Any]) -> bool:
    """Purchase prices that are all-in by themselves, whatever the setting of the price basis says."""
    return zonneplan_layout(attrs) or be_layout(attrs, ("all_in",))


def to_basis(rows: dict[int, float], bron: str, m: "PriceModel") -> dict[int, float]:
    """Prices of a source whose content is known (``bron``: "all-in", "incl" or "excl") as the price model reads them (``m.basis``): first back to the market price without VAT, then forward. The other way
    round of the purchase price in ``_split_calc``, so what you pay comes out exactly as the source says."""
    if bron == m.basis:
        return dict(rows)
    z = tijd.zone(m.time_zone)
    out: dict[int, float] = {}
    for t, p in rows.items():
        local = datetime.fromtimestamp(t, z)
        opslag = m.storage_fee + energy_tax(m, local) + _net_tariff(m, local)
        fb = m.factor_buy or 1.0
        ex = (p / (1 + m.vat) - opslag) / fb if bron == "all-in" else p / (1 + m.vat) if bron == "incl" else p
        out[t] = (ex * fb + opslag) * (1 + m.vat) if m.basis == "all-in" else ex * (1 + m.vat) if m.basis == "incl" else ex
    return out


def _entry_value(e: dict[str, Any]) -> float | None:
    for k in VALUE_KEYS:
        if e.get(k) is not None:
            v = e[k]
            if isinstance(v, dict):
                v = v.get("amount")
            try:
                return float(v)
            except (TypeError, ValueError):
                return None
    return None


def _entry_ts(e: dict[str, Any], keys: tuple[str, ...]) -> float | None:
    for k in keys:
        if e.get(k):
            return _ts(e[k])
    return None


def price_divisor(attrs: dict[str, Any]) -> float:
    """What the listed values are divided by to get EUR/kWh: 1000 for a unit per MWh, 100 for cents (``price_in_cents`` or a ``unit`` attribute like ct/kWh), else 1."""
    unit = str(attrs.get("unit_of_measurement") or "").lower()
    if "mwh" in unit:
        return 1000.0
    au = str(attrs.get("unit") or "").lower().replace(" ", "")
    cent = unit.replace(" ", "") or au
    if attrs.get("price_in_cents") or (cent.startswith(("ct/", "cent/", "c/", "\u20acct/")) and cent.endswith("kwh")):
        return 100.0
    return 1.0


FORECAST_ATTRS = ("forecast", "forecasts")  # (1.0.9) a forecast is never a price; only the price list of Zonneplan carries this name


def price_list(attrs: dict[str, Any], a: str) -> list[Any]:
    """The rows of one list attribute that may count as prices: of a forecast attribute only the rows in the Zonneplan layout."""
    lst = attrs.get(a)
    if not isinstance(lst, (list, tuple)):
        return []
    return [e for e in lst if a not in FORECAST_ATTRS or (isinstance(e, dict) and _zonneplan_value(e) is not None)]


def list_prices(attrs: dict[str, Any]) -> dict[int, float]:
    """Price (EUR/kWh) per quarter start from the price list of any sensor that carries one in an attribute (the Nord Pool layout ``raw_today`` / ``raw_tomorrow`` and the
    other layouts of ``LIST_ATTRS``): entries {start, end, value}. The tomorrow list only counts when ``tomorrow_valid`` is not false. 15-minute and 60-minute data both work:
    an entry fills every quarter from its start to its end (without an end: up to the next entry, an hour for the last). The unit is converted (see ``price_divisor``)."""
    div = price_divisor(attrs)
    pair: tuple[str, ...] = ()
    for cand in LIST_ATTRS:
        if any(price_list(attrs, a) for a in cand):
            pair = cand
            break
    be = not pair and be_layout(attrs)
    if be:
        pair = ("today", "tomorrow")
    lists = [price_list(attrs, pair[0])] if pair else []
    if len(pair) > 1 and attrs.get("tomorrow_valid") is not False:
        lists.append(price_list(attrs, pair[1]))
    rows: list[tuple[float, float | None, float]] = []
    for lst in lists:
        for e in lst if isinstance(lst, (list, tuple)) else []:
            if not isinstance(e, dict):
                continue
            zp = _zonneplan_value(e)  # its unit is its own (the unit of the sensor is that of the state)
            st, en, v = _entry_ts(e, START_KEYS), _entry_ts(e, END_KEYS), zp if zp is not None else next((float(e[w]) for w in BE_WAARDEN if e.get(w) is not None), None) if be else _entry_value(e)
            if st is not None and v is not None:
                rows.append((st, en, v if zp is not None else v / div))
    rows.sort(key=lambda r: r[0])
    out: dict[int, float] = {}
    for i, (st, en, v) in enumerate(rows):
        t0 = int(st // QUARTER * QUARTER)
        nxt = rows[i + 1][0] if i + 1 < len(rows) and rows[i + 1][0] > st else None
        stap = st - rows[i - 1][0] if be and i and 0 < st - rows[i - 1][0] < 3600 else 3600  # a Belgian list has no end: the last quarter-hour row covers one quarter
        t1 = int(en) if en is not None and en > st else (int(nxt) if nxt is not None else t0 + int(stap))
        t = t0
        while t < t1 and (t - t0) < 24 * 3600:
            out[t] = v
            t += QUARTER
    return out


def nordpool_prices(attrs: dict[str, Any]) -> dict[int, float]:
    """Price (EUR/kWh as listed) per quarter start from the attributes of a Nord Pool sensor (``raw_today`` / ``raw_tomorrow``); the same reading as ``list_prices``."""
    return list_prices(attrs)


def own_fill(m: PriceModel, raw: dict[int, float] | None) -> dict[int, float]:
    """(1.0.9) The listed prices plus, for a quarter the price source does not have, the price of the own purchase price sensor (all-in: worked back to the basis of the price model)."""
    raw = dict(raw or {})
    if m.contract == CONTRACT_DYNAMIC and m.own_buy:
        raw.update(to_basis({t: v for t, v in m.own_buy.items() if t not in raw}, "all-in", m))
    return raw


def price_series(m: PriceModel, now_ts: float, raw: dict[int, float] | None = None,
                 solar_at: Callable[[int], bool] | None = None) -> list[tuple[int, float, float]]:
    """[(t, buy, sell)] for every quarter from now to the end of the known price window.

    Fixed / dual-rate: up to the end of tomorrow. Dynamic: the quarters ``raw`` lists (from now on, at most 36 h)."""
    t0 = quarter_start(now_ts)
    sol = solar_at or (lambda _t: False)
    out: list[tuple[int, float, float]] = []
    if m.contract in (CONTRACT_FIXED, CONTRACT_DAYNIGHT):
        t = t0
        end = horizon_end(now_ts, m.time_zone)
        while t < end:
            b, s = prices_at(m, t, (raw or {}).get(t) if m.fixed_follows else None)  # a fixed contract that follows the market uses the market price of the quarter when it is known (else the fixed feed-in price)
            out.append((t, b, s))
            t += QUARTER
        return out
    raw = own_fill(m, raw)  # (1.0.9) the own purchase price sensor alone is enough for a quarter
    ts = set(raw) | (set(m.own_buy) & set(m.own_sell) if m.own_buy and m.own_sell else set())  # (1.0.1) with both own sensors a quarter needs no market price
    for t in sorted(ts):
        if t0 <= t < t0 + 36 * 3600:
            b, s = prices_at(m, t, (raw or {}).get(t), sol(t))
            out.append((t, b, s))
    return out


def series_from_now(m: PriceModel, now_ts: float, raw: dict[int, float] | None = None) -> list[tuple[int, float, float]]:
    """``price_series`` that starts at the quarter that is running now, also in its last seconds: for everything that says what a kWh costs NOW."""
    return price_series(m, now_ts - PLAN_VOORUIT_S, raw)


def sell_solar_map(m: PriceModel, now_ts: float, raw: dict[int, float] | None, solar_at: Callable[[int], bool] | None = None) -> dict[int, float]:
    """{quarter: price for the solar surplus} for the quarters where it differs from ``sell`` (only when the switch "bonus also for battery power" is off)."""
    if m.contract != CONTRACT_DYNAMIC or m.bonus_battery:
        return {}
    t0 = quarter_start(now_ts)
    sol = solar_at or (lambda _t: False)
    out: dict[int, float] = {}
    raw = own_fill(m, raw)
    for t in sorted(raw):
        if t0 <= t < t0 + 36 * 3600:
            _, s, f = prices_split(m, t, raw[t], sol(t))
            if f != s:
                out[t] = f
    return out
