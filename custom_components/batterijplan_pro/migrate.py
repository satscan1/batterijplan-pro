"""Settings of a new or existing Pro entry (no Home Assistant imports): one-time take-over from the previous version and defaults."""
from __future__ import annotations

from typing import Any

try:  # package import (Home Assistant) or flat import (offline tests)
    from . import leveranciers, tegels_tekst
    from .const import (BASIS_ALL_IN, BASIS_EXCL, BASIS_INCL, CONF_CONTRACT, CONF_ENERGY_TAX, CONF_FLANDERS, CONF_MIN_SPREAD, CONF_PRICE_BASIS, CONF_VAT, DEFAULTS, ENERGY_TAX_OLD_START,
                        CONF_AUTO_V, CONF_WEAR_V, CONF_WEAR_MELD, CONF_WEAR_ON, CONF_EXP_WEAR, CONF_AUTO_VAN, CONF_AUTO_TOT, CONF_DAL_FROM, CONF_DAL_TO, CONF_EXP_AUTO, CONF_ENERGY_TAX_FIXED, CONF_PROFILE_DAY, CONF_SUPPLIER, TAX_NEW_1_2_0, effective_country, energy_tax_follows, energy_tax_table, TAKEOVER_KEYS, VAT_BY_COUNTRY, CONF_RULE_FEED_IN, CONF_VOORZICHTIG)
except ImportError:  # pragma: no cover
    import leveranciers  # type: ignore[no-redef]
    import tegels_tekst  # type: ignore[no-redef]
    from const import (BASIS_ALL_IN, BASIS_EXCL, BASIS_INCL, CONF_CONTRACT, CONF_ENERGY_TAX, CONF_FLANDERS, CONF_MIN_SPREAD, CONF_PRICE_BASIS, CONF_VAT, DEFAULTS,  # type: ignore[no-redef]
                       ENERGY_TAX_OLD_START, CONF_AUTO_V, CONF_WEAR_V, CONF_WEAR_MELD, CONF_WEAR_ON, CONF_EXP_WEAR, CONF_AUTO_VAN, CONF_AUTO_TOT, CONF_DAL_FROM, CONF_DAL_TO, CONF_EXP_AUTO, CONF_ENERGY_TAX_FIXED, CONF_PROFILE_DAY, CONF_SUPPLIER, TAX_NEW_1_2_0, effective_country, energy_tax_follows, energy_tax_table, TAKEOVER_KEYS, VAT_BY_COUNTRY, CONF_RULE_FEED_IN, CONF_VOORZICHTIG)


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
    """The start values of a NEW installation that depend on the country: the VAT rate of a household; the energy tax is empty (it follows Pro's table per year). Only for a fresh start: an
    existing installation, and one that takes its settings over from 2.x, keeps what it has."""
    c = str(country or "").lower()
    out = dict(settings)
    out.update({CONF_RULE_FEED_IN: False, CONF_VOORZICHTIG: True})  # (29-11-2026) no feeding in until the user switches it on. The power is that of the battery itself (no 800 W any more)
    if c in VAT_BY_COUNTRY:
        out[CONF_VAT] = VAT_BY_COUNTRY[c]
        out[CONF_ENERGY_TAX] = None  # empty: the amount of the year from Pro's table (0 for a country without one)
        out[ENERGY_TAX_MARK] = ENERGY_TAX_V
        out[CONF_ENERGY_TAX_FIXED] = ""  # (22-12-2026) nothing to keep: a new installation follows the table
    if c in VAT_BY_COUNTRY and c != "nl":  # the start values of the feed-in blocks (add-on 0.02, bonus 10 %) are those of a Dutch supplier: another country starts neutral
        out.update({"teruglever_toeslag": 0.0, "teruglever_bonus": 0.0, "bonus_aan": False})
    return out


ENERGY_TAX_MARK, ENERGY_TAX_V = "energiebelasting_v", 2


def energy_tax_follow(opts: dict[str, Any], ha_country: str | None) -> dict[str, Any]:
    """Once: a stored energy tax that is Pro's own start or table amount (the user did not choose it) becomes empty, so it follows the table per year.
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
    if start or (v not in (None, "") and energy_tax_follows(v, c, opts.get(CONF_ENERGY_TAX_FIXED))):
        out[CONF_ENERGY_TAX] = None
    return out


def energy_tax_freeze(opts: dict[str, Any], ha_country: str | None) -> dict[str, Any]:
    """Once, BEFORE ``energy_tax_follow``: Belgium, Germany and Austria are new in the table of the energy tax. An empty field follows the table, so for an installation that
    was there before, the amount Pro calculated with until now (empty = 0) is written down and kept (``CONF_ENERGY_TAX_FIXED`` = the country). Otherwise the tax would be counted all of a sudden, and twice
    for who has it in the mark-up. Every other country only gets the mark (""), so a country that is chosen later follows the table."""
    if CONF_ENERGY_TAX_FIXED in opts:
        return {}
    c = effective_country(opts, ha_country)
    if c not in TAX_NEW_1_2_0:
        return {CONF_ENERGY_TAX_FIXED: ""}
    try:
        v = float(opts.get(CONF_ENERGY_TAX) or 0.0)
    except (TypeError, ValueError):
        v = 0.0  # what the engine makes of it too
    return {CONF_ENERGY_TAX: v, CONF_ENERGY_TAX_FIXED: c}


TAX_TXT = {
    "nl": "Pro kent nu de belasting op stroom voor {land}: {jaren} (per kWh, zonder btw). Bij jou rekent Pro met {nu}. Dat blijft zo: Pro verandert niets. Zit de belasting al in je prijs of in je opslag, dan hoef je "
          "niets te doen. Wil je het bedrag van Pro gebruiken, haal de belasting dan uit je opslag. Open daarna Instellingen, kies de tegel Contract en prijzen, open daar Doet Pro zelf en vul bij Energiebelasting {bedrag} in. "
          "Daarna volgt Pro elk jaar vanzelf het nieuwe bedrag.",
    "en": "Pro now knows the tax on electricity for {land}: {jaren} (per kWh, excluding VAT). For you Pro calculates with {nu}. That stays: Pro changes nothing. Is the tax already in your price or in your mark-up, then "
          "there is nothing to do. Do you want to use the amount of Pro, take the tax out of your mark-up. Then open Settings, choose the Contract and prices tile, open Pro does this itself there and enter {bedrag} at Energy tax. "
          "After that Pro follows the new amount every year by itself.",
    "de": "Pro kennt jetzt die Steuer auf Strom für {land}: {jaren} (je kWh, ohne MwSt.). Bei dir rechnet Pro mit {nu}. Das bleibt so: Pro ändert nichts. Ist die Steuer schon in deinem Preis oder in deinem Aufschlag "
          "enthalten, musst du nichts tun. Möchtest du den Betrag von Pro verwenden, nimm die Steuer aus deinem Aufschlag. Öffne danach die Einstellungen, wähle die Kachel Vertrag und Preise, öffne dort Macht Pro selbst "
          "und trage bei Energiesteuer {bedrag} ein. Danach folgt Pro jedes Jahr von selbst dem neuen Betrag.",
}
TAX_LAND = {"be": {"nl": "België", "en": "Belgium", "de": "Belgien"}, "de": {"nl": "Duitsland (stroombelasting plus de drie heffingen)", "en": "Germany (electricity tax plus the three levies)",
                                                                                  "de": "Deutschland (Stromsteuer plus die drei Umlagen)"}, "at": {"nl": "Oostenrijk", "en": "Austria", "de": "Österreich"}}


def tax_proposal(opts: dict[str, Any], lang: str, year: int) -> str | None:
    """The message after ``energy_tax_freeze``: what Pro would fill in and where the user takes it over. None when nothing was kept, or with a fixed contract (the energy tax does not count there)."""
    c = str(opts.get(CONF_ENERGY_TAX_FIXED) or "")
    tab = energy_tax_table(c)
    if not tab or str(opts.get(CONF_CONTRACT) or DEFAULTS[CONF_CONTRACT]) != "dynamisch":
        return None
    lang = lang if lang in TAX_TXT else "en"
    nu = tab[max((j for j in tab if j <= year), default=min(tab))]
    return TAX_TXT[lang].format(land=TAX_LAND[c][lang], jaren=", ".join(f"{leveranciers.bedrag(v, lang)} ({j})" for j, v in sorted(tab.items())), nu=leveranciers.bedrag(float(opts.get(CONF_ENERGY_TAX) or 0.0), lang), bedrag=leveranciers.bedrag(nu, lang))


PROFIEL_TXT = {
    "nl": "In het profiel van je leverancier {naam} verandert iets. {wat} {onzeker}Bij jou blijft alles zoals het nu staat: Pro verandert niets. Wil je de nieuwe waarden overnemen, open dan Instellingen, kies de tegel Contract en prijzen en tik "
          "bij je leverancier op Opnieuw toepassen. Tot en met 31-12-2026 blijven dan de oude waarden gelden, daarna rekent Pro vanzelf met de nieuwe. Let op: Opnieuw toepassen zet alle waarden van het profiel terug, "
          "ook een waarde die je zelf hebt aangepast.",
    "en": "Something changes in the profile of your supplier {naam}. {wat} {onzeker}For you everything stays as it is now: Pro changes nothing. Do you want to take over the new values, open Settings, choose the Contract and prices tile and tap "
          "Apply again at your supplier. Up to and including 31-12-2026 the old values then still apply, after that Pro calculates with the new ones by itself. Note: Apply again puts back every value of the profile, "
          "also a value you changed yourself.",
    "de": "Im Profil deines Lieferanten {naam} ändert sich etwas. {wat} {onzeker}Bei dir bleibt alles, wie es jetzt ist: Pro ändert nichts. Möchtest du die neuen Werte übernehmen, öffne die Einstellungen, wähle die Kachel Vertrag und Preise und "
          "tippe bei deinem Lieferanten auf Erneut anwenden. Bis einschließlich 31.12.2026 gelten dann noch die alten Werte, danach rechnet Pro von selbst mit den neuen. Achtung: Erneut anwenden setzt alle Werte des "
          "Profils zurück, auch einen Wert, den du selbst geändert hast.",
}


def profile_proposal(opts: dict[str, Any], lang: str) -> str | None:
    """For an installation that already used a supplier profile: what changes in it on 1-1-2027 and how the user takes it over. None when nothing changes for these settings (no
    such profile, or an own value in the place of every value that changes), when the profile was chosen since 1.2.0, or with a fixed contract."""
    if opts.get(CONF_PROFILE_DAY) or str(opts.get(CONF_CONTRACT) or DEFAULTS[CONF_CONTRACT]) != "dynamisch":
        return None
    velden = leveranciers.nieuw(opts)
    if not velden:
        return None
    lang = lang if lang in PROFIEL_TXT else "en"
    naam = str(opts.get(CONF_SUPPLIER)).strip()
    onzeker = tegels_tekst.vertaler(lang)(leveranciers.ONZEKER) + " " if leveranciers.ONZEKER in leveranciers.NOTES.get(naam, "") else ""
    return PROFIEL_TXT[lang].format(naam=tegels_tekst.vertaler(lang)(naam), wat=leveranciers.wijziging(naam, lang, velden), onzeker=onzeker)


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
                # 20-11-2026: with a fixed contract Pro steers like Nul op de Meter; the rule "night charging", the night hours and the weekend rule are no settings any more (Pro follows the standard of the country, only for the amounts and the expensive blocks)
                "regel_nachtladen", "nacht_van", "nacht_tot", "dal_weekend",
                # 20-11-2026: the month list of the half-hour rotation is gone (the lead changes per day or per week: the setting slijtage_wissel)
                "slijtage_maanden",
                # 21-11-2026: "Terugleveren tot (lading)" (general and per battery) and the export limit are gone: the plan decides how far feeding in pays, the lowest level is the one of the
                # battery itself, and a power limit is set in the battery itself (Batterijprofielen). The stored values leave the entry, the entities leave the registry (once).
                "verkoop_tot_soc", "exportgrens_aan", "exportgrens_w", "mt1_terugleveren_tot", "mt2_terugleveren_tot",
                # 22-11-2026: Pro learns and adjusts these regulation values itself (nomleer.py); the three entities of the first build (15:15) leave the entry and the registry (once)
                "nom_sprong_w", "nom_terugloop_w_s", "nom_slinger_pct")


def without_retired(opts: dict[str, Any]) -> dict[str, Any]:
    """The options without the settings that no longer exist."""
    return {k: v for k, v in opts.items() if k not in RETIRED_KEYS}


def is_retired(unique_id: str | None, entry_id: str) -> bool:
    """Is this the unique id of an entity of a retired setting of this entry? (``<entry id>_<key>``: only exactly that, never another entity)"""
    return bool(unique_id) and any(unique_id == f"{entry_id}_{k}" for k in RETIRED_KEYS)


NOM_REGELAAR_V = 3  # 23-11-2026: the dead zone went from 30 W to 15 W (v2); 25-11-2026: the regulation on the meter only, back to 30 W (v3)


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


WEAR_V = 1  # the one-time step: Batterijen afwisselen is an experiment, off like every experiment


def wissel_experiment(opts: dict[str, Any], nieuw: bool = False) -> dict[str, Any]:
    """Once: both switches of Batterijen afwisselen (the experiment that shows the tile, and the alternating itself) go off for an existing installation; a new installation only gets the mark.
    ``CONF_WEAR_MELD`` is set when the alternating was on (it was the standard): the coordinator then tells it once, when there are at least two batteries."""
    if int(opts.get(CONF_WEAR_V) or 0) >= WEAR_V:
        return {}
    out: dict[str, Any] = {CONF_WEAR_V: WEAR_V}
    if nieuw:
        return out
    was_aan = opts.get(CONF_WEAR_ON, True) is not False
    out[CONF_WEAR_ON] = False
    out[CONF_EXP_WEAR] = False
    if was_aan:
        out[CONF_WEAR_MELD] = True
    return out


AUTO_V = 1  # (afspraak gedeelde waarden 1.2) the one-time step: the night window of the car and the experiment off


def auto_venster(opts: dict[str, Any], ha_country: str | None, nieuw: bool = False) -> dict[str, Any]:
    """Once (afspraak 1.2): (1) the night window of the car from the home battery starts as the off-peak hours that applied until now (the hours the user chose, else the standard of the country);
    (2) the experiment "Auto uit thuisbatterij" is switched off for an existing installation (the standard is off now). A new installation only gets the mark: its start values are the standard.
    The mark ``auto_venster_v`` keeps this a one-time change; ``uit_gezet`` in the answer tells the caller that a message is due (not stored)."""
    if int(opts.get(CONF_AUTO_V) or 0) >= AUTO_V:
        return {}
    out: dict[str, Any] = {CONF_AUTO_V: AUTO_V}
    if nieuw:
        return out
    try:
        from .daluren import default_night
    except ImportError:  # pragma: no cover
        from daluren import default_night  # type: ignore[no-redef]
    std = default_night(effective_country(opts, ha_country))
    for key, dal, std_uur in ((CONF_AUTO_VAN, CONF_DAL_FROM, std[0]), (CONF_AUTO_TOT, CONF_DAL_TO, std[1])):
        if key in opts:
            continue  # already set by the user
        v = str(opts.get(dal) or "")
        out[key] = f"{int(v):02d}" if v.isdigit() and int(v) < 24 else f"{std_uur:02d}"
    if opts.get(CONF_EXP_AUTO) is not False:
        out[CONF_EXP_AUTO] = False
    return out
