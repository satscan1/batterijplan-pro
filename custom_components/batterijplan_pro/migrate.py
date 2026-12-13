"""Settings of a new or existing Pro entry (no Home Assistant imports): one-time take-over from the previous version and defaults."""
from __future__ import annotations

from typing import Any

try:  # package import (Home Assistant) or flat import (offline tests)
    from .const import (BASIS_ALL_IN, BASIS_EXCL, BASIS_INCL, CONF_CONTRACT, CONF_ENERGY_TAX, CONF_FLANDERS, CONF_MIN_SPREAD, CONF_PRICE_BASIS, CONF_VAT, DEFAULTS, ENERGY_TAX_OLD_START,
                        effective_country, energy_tax_follows, TAKEOVER_KEYS, VAT_BY_COUNTRY, CONF_RULE_FEED_IN, CONF_VOORZICHTIG, UNIT_KEYS, VOORZICHTIG_W, unit_opt)
except ImportError:  # pragma: no cover
    from const import (BASIS_ALL_IN, BASIS_EXCL, BASIS_INCL, CONF_CONTRACT, CONF_ENERGY_TAX, CONF_FLANDERS, CONF_MIN_SPREAD, CONF_PRICE_BASIS, CONF_VAT, DEFAULTS,  # type: ignore[no-redef]
                       ENERGY_TAX_OLD_START, effective_country, energy_tax_follows, TAKEOVER_KEYS, VAT_BY_COUNTRY, CONF_RULE_FEED_IN, CONF_VOORZICHTIG, UNIT_KEYS, VOORZICHTIG_W, unit_opt)


def price_basis(twox: dict[str, Any] | None, nordpool_includes_vat: bool | None) -> str:
    """What the Nord Pool price contains. the previous version has 'kaal' / 'all-in' about the another controller price, which says nothing about
    VAT of the Nord Pool sensor, so 'kaal' is NOT taken over: the VAT flag of the Nord Pool entry decides (default incl. VAT)."""
    if str((twox or {}).get("hbc_prijzen") or "") == BASIS_ALL_IN:
        return BASIS_ALL_IN
    if nordpool_includes_vat is None:
        return BASIS_INCL
    return BASIS_INCL if nordpool_includes_vat else BASIS_EXCL


def takeover_from_2x(twox: dict[str, Any], nordpool_includes_vat: bool | None = None) -> dict[str, Any]:
    """Pro settings from a the previous version entry (settings with the same meaning; nothing about another controller)."""
    out = {k: twox[k] for k in TAKEOVER_KEYS if k in twox and twox[k] is not None}
    if str(out.get(CONF_CONTRACT) or "").lower() == "dag_nacht":  # first 2.x dev build: Fixed + dual rate
        out[CONF_CONTRACT], out["tarief"] = "vast", "dubbel"
    out[CONF_PRICE_BASIS] = price_basis(twox, nordpool_includes_vat)
    return out


def form_value(key: str, values: dict[str, Any], country: str | None) -> Any:
    """Value a settings form shows for ``key`` (the stored value, else the default). The off-peak hours and the weekend rule are no settings any more (20-11-2026): Pro follows the standard of the country."""
    return values.get(key, DEFAULTS.get(key))


def for_new_install(settings: dict[str, Any], country: str | None) -> dict[str, Any]:
    """The start values of a NEW installation that depend on the country: the standard VAT rate; the energy tax is empty (it follows Pro's table per year). Only for a fresh start: an
    existing installation, and one that takes its settings over from 2.x, keeps what it has."""
    c = str(country or "").lower()
    out = dict(settings)
    out.update({unit_opt(u, f): VOORZICHTIG_W for u in UNIT_KEYS for f in ("max_laden_w", "max_ontladen_w")})  # (29-11-2026) a careful start: little power and no feeding in until the user changes it
    out.update({CONF_RULE_FEED_IN: False, CONF_VOORZICHTIG: True})
    if c in VAT_BY_COUNTRY:
        out[CONF_VAT] = VAT_BY_COUNTRY[c]
        out[CONF_ENERGY_TAX] = None  # empty: the amount of the year from Pro's table (0 for a country without one)
        out[ENERGY_TAX_MARK] = ENERGY_TAX_V
    if c in VAT_BY_COUNTRY and c != "nl":  # the start values of the feed-in blocks (add-on 0.02, bonus 10 %) are those of a Dutch supplier: another country starts neutral (klus F, docs 11)
        out.update({"teruglever_toeslag": 0.0, "teruglever_bonus": 0.0, "bonus_aan": False})
    return out


ENERGY_TAX_MARK, ENERGY_TAX_V = "energiebelasting_v", 2


def energy_tax_follow(opts: dict[str, Any], ha_country: str | None) -> dict[str, Any]:
    """Once : a stored energy tax that is Pro's own start or table amount (the user did not choose it) becomes empty, so it follows the table per year.
    Any other value is the user's own and stays. The mark keeps it a one-time change."""
    if int(opts.get(ENERGY_TAX_MARK) or 1) >= ENERGY_TAX_V:
        return {}
    out: dict[str, Any] = {ENERGY_TAX_MARK: ENERGY_TAX_V}
    c = effective_country(opts, ha_country)  # the same country the engine prices with
    v = opts.get(CONF_ENERGY_TAX)
    try:
        start = c in ENERGY_TAX_OLD_START and abs(float(v) - ENERGY_TAX_OLD_START[c]) <= 1e-9
    except (TypeError, ValueError):
        start = False
    if start or (v not in (None, "") and energy_tax_follows(v, c)):
        out[CONF_ENERGY_TAX] = None
    return out


def needs_settings(options: dict[str, Any]) -> bool:
    """True for an entry made before the settings existed: it has no contract choice yet."""
    return CONF_CONTRACT not in options


def initial_settings(country: str, twox: dict[str, Any] | None = None, nordpool_includes_vat: bool | None = None) -> dict[str, Any]:
    """Defaults, over them the 2.x values when 2.x is present; Flanders on by default when Home Assistant's country is Belgium."""
    s: dict[str, Any] = dict(DEFAULTS)
    s[CONF_FLANDERS] = str(country or "").lower() == "be"
    s[CONF_PRICE_BASIS] = price_basis(twox, nordpool_includes_vat)
    if twox:
        s.update(takeover_from_2x(twox, nordpool_includes_vat))
    return s


# Settings that no longer exist (the time schedules A-E and the threshold per discharged kWh, removed 18-11-2026; night charging, night hours and weekend rule, removed 20-11-2026): their values leave the entry and their entities leave the registry, once.
RETIRED_KEYS = ("tijdschema_aan", *(f"tijd_{p}_{w}" for p in "abcde" for w in ("aan", "van", "tot", "modus")), "drempel",  # "drempel": the threshold of 3 ct, replaced by the price difference
                # 20-11-2026 : with a fixed contract Pro steers like Nul op de Meter; the rule "night charging", the night hours and the weekend rule are no settings any more (Pro follows the standard of the country, only for the amounts and the expensive blocks)
                "regel_nachtladen", "nacht_van", "nacht_tot", "dal_weekend",
                # 20-11-2026 : the month list of the half-hour rotation is gone (the lead changes per day or per week: the setting slijtage_wissel)
                "slijtage_maanden",
                # 21-11-2026 : "Terugleveren tot (lading)" (general and per battery) and the export limit are gone: the plan decides how far feeding in pays, the lowest level is the one of the
                # battery itself, and a power limit is set in the battery itself (Batterijprofielen). The stored values leave the entry, the entities leave the registry (once).
                "verkoop_tot_soc", "exportgrens_aan", "exportgrens_w", "mt1_terugleveren_tot", "mt2_terugleveren_tot",
                # 22-11-2026 : Pro learns and adjusts these regulation values itself (nomleer.py); the three entities of the first build (15:15) leave the entry and the registry (once)
                "nom_sprong_w", "nom_terugloop_w_s", "nom_slinger_pct")


def without_retired(opts: dict[str, Any]) -> dict[str, Any]:
    """The options without the settings that no longer exist."""
    return {k: v for k, v in opts.items() if k not in RETIRED_KEYS}


def is_retired(unique_id: str | None, entry_id: str) -> bool:
    """Is this the unique id of an entity of a retired setting of this entry? (``<entry id>_<key>``: only exactly that, never another entity)"""
    return bool(unique_id) and any(unique_id == f"{entry_id}_{k}" for k in RETIRED_KEYS)


NOM_REGELAAR_V = 3  # 23-11-2026 : the dead zone went from 30 W to 15 W (v2); 25-11-2026 : the regulation on the meter only, back to 30 W (v3)


def nom_regelaar(opts: dict[str, Any]) -> dict[str, Any]:
    """Once per step: v2 turned a stored dead zone of exactly 30 W (the standard then) into 15 W; v3 (25-11-2026) turns a stored 15 W (the standard of v2) into 30 W, the standard of the
    regulation on the meter only. Another value is the user's own choice and stays. The mark keeps each step a one-time change."""
    v = int(opts.get("nom_regelaar_v") or 1)
    if v >= NOM_REGELAAR_V:
        return {}
    out: dict[str, Any] = {"nom_regelaar_v": NOM_REGELAAR_V}
    try:
        h = float(opts.get("nom_hysterese_w", 30))
        if v < 2 and h == 30.0:
            return out  # 30 W: already the standard of v3
        if h == 15.0:
            out["nom_hysterese_w"] = 30
    except (TypeError, ValueError):
        pass
    return out


def carried_over(opts: dict[str, Any]) -> dict[str, Any]:
    """The old threshold of an existing installation becomes the price difference: 8 ct where the old threshold was in use; a new
    installation starts at the default of 10 ct."""
    return {CONF_MIN_SPREAD: 8} if "drempel" in opts and CONF_MIN_SPREAD not in opts else {}
