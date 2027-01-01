"""Batterijplan Pro (1.0.3, shadow mode): an optimal battery plan next to the previous version.

Pro calculates the best plan over the whole price window and compares, per quarter, what it would have done with what
really happened. It controls NOTHING: no service call, no write to a battery, ESPHome or another controller entity. It runs next to
the previous version, which it only reads (contract and price settings, the learned consumption profile once) and whose
calculation parts it re-uses by file path.
"""
from __future__ import annotations

import logging
from typing import Any
from pathlib import Path

from homeassistant.components import persistent_notification
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.typing import ConfigType
from homeassistant.util import dt as dt_util

from . import buildid, ems_delen, ems_koppeling, leveranciers, meldingen, migrate
from . import settings as pro_settings
from .const import CONF_EXP_AUTO, CARD_FILE, CARD_VERSIONS_KEY, CONF_EMS_AANSLUITEN, CONF_CONTRACT, CONF_ENERGY_TAX_FIXED, CONF_PROFILE_TOLD, DEFAULTS as C_DEFAULTS, DOMAIN, REPORT_URL, VERSION, FRONTEND_URL, NORDPOOL_DOMAIN, TWOX_DOMAIN, unit_of_key
from .coordinator import ProConfigEntry, ProCoordinator
from .panel import async_remove_dashboard, async_setup_dashboard

_LOGGER = logging.getLogger(__name__)
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
FRONTEND_DIR = Path(__file__).parent / "frontend"
# the cards of Pro: the main file, the monthly-peak card (Flanders) and the cards taken over from the previous version (own copies, named batterijplan-pro2-*): the adapter first,
# it gives the copied cards what they expect from Pro's own sensors
CARD_FILES = (CARD_FILE, "batterijplan-pro-piek-card.js", "batterijplan-pro2-adapter.js", "batterijplan-pro2-cards.js", "batterijplan-pro2-plan-card.js", "batterijplan-pro2-dag-card.js", "batterijplan-pro2-vandaag-cards.js")
PLATFORMS = [Platform.SENSOR, Platform.NUMBER, Platform.SELECT, Platform.SWITCH, Platform.TEXT, Platform.BUTTON]  # Pro's own settings as entities; none controls anything outside Pro; the three buttons only make, put back or reset a back-up of Pro's own settings


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """The card on every page of the frontend (own static path and own file, no dashboard resource needed)."""
    if "frontend" not in hass.config.components or getattr(hass, "http", None) is None:
        return True  # e.g. in tests
    from homeassistant.components.frontend import add_extra_js_url
    from homeassistant.components.http import StaticPathConfig

    await hass.http.async_register_static_paths([StaticPathConfig(FRONTEND_URL, str(FRONTEND_DIR), True)])  # Pro's own cards and images; nothing of the previous version is served
    versions: dict[str, str] = {}
    for name in CARD_FILES:  # the version in the address is the hash of the file: a changed card is loaded fresh
        js = FRONTEND_DIR / name
        version = await hass.async_add_executor_job(lambda p=js: buildid.card_version(p.read_bytes()))
        versions[name] = version
        add_extra_js_url(hass, f"{FRONTEND_URL}/{name}?v={version}")
    # the versions this start serves: the cards compare them with what a page that was open before the restart still runs (a page that was open keeps the old files)
    hass.data[CARD_VERSIONS_KEY] = versions
    hass.http.register_view(_report_view())  # the report page, behind the login of Home Assistant (like the report of Battery Capacity Pro)
    hass.http.register_view(_maker_view())  # the anonymous block for a bug report, also only for an administrator
    return True


def _report_view() -> Any:
    """The report of Batterijplan Pro as one full HTML page: /api/batterijplan_pro/report/<entry_id>/full. Behind the login (the button opens it with a short-lived
    signed link), administrators only because it holds sensor names, never in a public folder. Nothing is stored: it is made when it is opened."""
    from aiohttp import web
    from homeassistant.components.http import KEY_HASS, HomeAssistantView
    from homeassistant.const import __version__ as ha_version
    from homeassistant.util import dt as dt_util

    from . import report

    class ReportView(HomeAssistantView):
        url = REPORT_URL + "/{entry_id}/full"
        name = f"api:{DOMAIN}:report"
        requires_auth = True

        async def get(self, request: web.Request, entry_id: str) -> web.Response:
            hass: HomeAssistant = request.app[KEY_HASS]
            user = request.get("hass_user")
            if user is None or not user.is_admin:
                return web.Response(status=403, text="Only an administrator can open the report.")
            entry = hass.config_entries.async_get_entry(entry_id)
            coordinator = getattr(entry, "runtime_data", None) if entry is not None and entry.domain == DOMAIN else None
            data = getattr(coordinator, "data", None)
            if not isinstance(data, dict):
                return web.Response(status=404)
            now = dt_util.now()
            meta = {"name": entry.title or "Batterijplan Pro", "created": now.isoformat(timespec="seconds"), "version": VERSION, "lang": (hass.config.language or "en")[:2].lower(),
                    "tz": str(hass.config.time_zone), "ha_version": ha_version, "filename": f"batterijplan-pro-rapport-{now:%Y%m%d-%H%M}.html"}
            coordinator.report_made = meta["created"]  # shown as "Rapport gemaakt" in the window Rapport en back-up (lost at a restart: then "not made yet")
            return web.Response(text=report.render_html(data, meta), content_type="text/html", charset="utf-8")

    return ReportView()


def _maker_view() -> Any:
    from aiohttp import web

    from homeassistant.components.http import KEY_HASS, HomeAssistantView

    class MakerView(HomeAssistantView):
        """The anonymous block for a bug report (``meldgegevens``): only made to be read in the window Iets melden; nothing is sent or kept."""

        url = REPORT_URL + "/{entry_id}/maker"
        name = f"api:{DOMAIN}:maker"
        requires_auth = True

        async def get(self, request: web.Request, entry_id: str) -> web.Response:
            hass: HomeAssistant = request.app[KEY_HASS]
            user = request.get("hass_user")
            if user is None or not user.is_admin:
                return web.Response(status=403, text="Only an administrator can make this block.")
            entry = hass.config_entries.async_get_entry(entry_id)
            coordinator = getattr(entry, "runtime_data", None) if entry is not None and entry.domain == DOMAIN else None
            if not isinstance(getattr(coordinator, "data", None), dict):
                return web.Response(status=404)
            try:
                toen = float(request.query["t"]) if request.query.get("t") else None
            except ValueError:
                return web.Response(status=400)
            return self.json(await coordinator.async_meldgegevens(toen))

    return MakerView()


AUTO_UIT_TXT = {"nl": "Auto uit thuisbatterij is uitgezet. Wil je het weer aan, dan kan dat in Instellingen, bij de tegel Experimenten.", "en": "Car from home battery has been switched off. If you want it on again, you can do that in Settings, under the Experiments tile.",
                "de": "Auto aus Heimspeicher wurde ausgeschaltet. Möchtest du es wieder einschalten, geht das in den Einstellungen unter der Kachel Experimente."}


def _migrate(hass: HomeAssistant, entry: ProConfigEntry) -> None:
    """Fill the options once (the only place that writes Pro's own entry here; done before the update listener exists, so no reload).

    1. An entry made before the settings existed has no contract yet: fill it with the settings of the previous version (when present, so the
       shadow keeps pricing at the same contract) or the defaults. After that Pro never reads 2.x settings again.
    The capacity of the battery is no setting any more: every unit has its own line (0 = from its own entities) and the total is calculated."""
    opts = {**dict(entry.data), **dict(entry.options)}
    new = opts
    twox_used: bool | None = None
    if migrate.needs_settings(opts):
        two = hass.config_entries.async_entries(TWOX_DOMAIN)
        twox = {**dict(two[0].data), **dict(two[0].options)} if two else None
        npool = hass.config_entries.async_entries(NORDPOOL_DOMAIN)
        vat = npool[0].data.get("VAT") if npool else None
        new = {**migrate.initial_settings(hass.config.country, twox, vat if isinstance(vat, bool) else None), **opts}
        twox_used = bool(twox)

    new = {**new, **migrate.carried_over(new)}  # the old threshold becomes the price difference
    new = {**new, **migrate.nom_regelaar(new)}  # the dead zone of the regulation: 30 -> 15 W (v2, 23-11), 15 -> 30 W (v3, 25-11: the regulation on the meter only), each once
    auto_stap = migrate.auto_venster(new, hass.config.country, nieuw=twox_used is not None)  # (21-12-2026, afspraak 1.2) the night window of the car starts as the hours that applied; the experiment goes off, once
    auto_uit = bool(auto_stap.get(CONF_EXP_AUTO) is False and new.get(CONF_EXP_AUTO, True) is not False)  # an installation that had the experiment on: a short message
    new = {**new, **auto_stap}
    new = {**new, **migrate.wissel_experiment(new, nieuw=twox_used is not None)}  # (22-12-2026) Batterijen afwisselen is an experiment: both switches off, once
    taal = (getattr(hass.config, "language", None) or "en")[:2].lower()
    vast = migrate.energy_tax_freeze(new, hass.config.country)  # (22-12-2026, v1.2.0) BE, DE and AT are new in the table: the amount of an existing installation is kept, once (before the step below)
    new = {**new, **vast}
    berichten: dict[str, str | None] = {"belasting": migrate.tax_proposal(new, taal, dt_util.now().year) if vast.get(CONF_ENERGY_TAX_FIXED) else None}
    new = {**new, **migrate.energy_tax_follow(new, hass.config.country)}  # (12-12-2026) Pro's own energy tax amounts become empty: they follow the table per year
    new = {**new, **leveranciers.vouw(new, pro_settings.vandaag(hass))}  # (22-12-2026, v1.2.0) from 1-1-2027: the new values of a supplier profile that was chosen since 1.2.0, once
    if new.get(CONF_PROFILE_TOLD) != leveranciers.STAND and str(new.get(CONF_CONTRACT)) == "dynamisch":  # (22-12-2026, v1.2.0) a profile of before that changes: a proposal, once per date of the profiles
        berichten["profiel"] = migrate.profile_proposal(new, taal)
        new = {**new, CONF_PROFILE_TOLD: leveranciers.STAND}
    clean = migrate.without_retired(new)  # the values of settings that no longer exist leave the entry, their entities leave the registry (once)
    _drop_retired_entities(hass, entry)
    data_schoon = migrate.without_retired(dict(entry.data))  # the same values in the data of the entry (a new installation writes its start values there)
    if clean == opts and data_schoon == dict(entry.data):  # nothing to fill and nothing retired
        return
    kw = {"options": clean, **({"data": data_schoon} if data_schoon != dict(entry.data) else {})}
    pro_settings.note_writer(hass, entry.entry_id, [k for k in set(clean) | set(opts) if clean.get(k) != opts.get(k)], "opstart")  # the log says the start changed it
    hass.config_entries.async_update_entry(entry, **kw)
    if auto_uit:
        persistent_notification.async_create(hass, AUTO_UIT_TXT.get(taal, AUTO_UIT_TXT["en"]), title="Batterijplan Pro", notification_id=f"{DOMAIN}_auto_uitgezet")
    for naam, tekst in berichten.items():  # (22-12-2026, v1.2.0) a proposal, once: the user takes it over or not
        if tekst:
            persistent_notification.async_create(hass, tekst, title="Batterijplan Pro", notification_id=f"{DOMAIN}_voorstel_{naam}")
    if twox_used is not None:
        _LOGGER.info("Batterijplan Pro: settings filled once (%s)", "taken over from the previous version" if twox_used else "defaults")


EMS_PER_BATTERIJ = ("profiel", "celtemperatuur", *ems_delen.PER_BATTERIJ)  # the shared data every battery has its own sensors for


def _drop_retired_entities(hass: HomeAssistant, entry: ProConfigEntry) -> None:
    """The entities of the settings that were removed (the time schedules) leave the registry once, so no orphan stays behind. Only entities of this entry, only exactly those keys."""
    from homeassistant.helpers import entity_registry as er

    reg = er.async_get(hass)
    ems_weg = not bool({**C_DEFAULTS, **dict(entry.options)}.get(CONF_EMS_AANSLUITEN))  # koppeling v1.1: not connected = the ten shared-data sensors do not exist (no orphan stays in the registry)
    ems_ids = {f"{entry.entry_id}_{k}" for k in (*ems_koppeling.all_sensor_keys(), *ems_delen.sensor_keys())}
    for e in list(er.async_entries_for_config_entry(reg, entry.entry_id)):
        if migrate.is_retired(e.unique_id, entry.entry_id) or (ems_weg and e.entity_id.startswith("sensor.") and (e.unique_id in ems_ids or str(e.unique_id).startswith(tuple(f"{entry.entry_id}_ems_{x}_" for x in EMS_PER_BATTERIJ)))):
            reg.async_remove(e.entity_id)


def _drop_absent_units(hass: HomeAssistant, entry: ProConfigEntry, coordinator: ProCoordinator) -> None:
    """(13-12-2026, GH-12) The entities of a battery number that is not there (the empty second battery of earlier versions) leave the registry. Only when at least one battery was really found."""
    from homeassistant.helpers import entity_registry as er

    units = getattr(getattr(coordinator.engine, "adapter", None), "units", ())
    if not any(u.gevonden for u in units):
        return
    there = coordinator.unit_keys()
    reg = er.async_get(hass)
    for e in list(er.async_entries_for_config_entry(reg, entry.entry_id)):
        unit = unit_of_key(str(e.unique_id)[len(entry.entry_id) + 1:].removesuffix("_health") if str(e.unique_id).startswith(tuple(f"{entry.entry_id}_ems_{x}_" for x in EMS_PER_BATTERIJ)) else str(e.unique_id)[len(entry.entry_id) + 1:])  # (v1.2) the profile datum of a battery that is gone leaves too
        if unit and unit not in there:
            reg.async_remove(e.entity_id)


async def async_setup_entry(hass: HomeAssistant, entry: ProConfigEntry) -> bool:
    _migrate(hass, entry)
    coordinator = ProCoordinator(hass, entry)
    _register_services(hass)
    two = hass.config_entries.async_entries(TWOX_DOMAIN)  # the learned data of 2.x is read once at the first start (takeover.py, read only)
    coordinator.source_2x = (hass.config.path(".storage"), str(two[0].entry_id)) if two else None
    await coordinator.async_start()
    entry.runtime_data = coordinator
    _drop_absent_units(hass, entry, coordinator)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_settings_changed))
    await async_setup_dashboard(hass)  # the tab in the sidebar
    return True


def _register_services(hass: HomeAssistant) -> None:
    """Services of Pro, all only for Pro's own records: ``batterijplan_pro.afwezig`` / ``afwezig_stop`` (away from-to), ``batterijplan_pro.apparaten`` (the devices the user adds, apparaten.py) and ``batterijplan_pro.meldingen`` (the choices for the messages
    to the mobile app and a test message, meldingen.py). Neither writes anything to a battery; they only reach the coordinator. Both change Pro's records, so only administrators may call them."""
    import voluptuous as vol
    from homeassistant.helpers.service import async_register_admin_service

    def _runtime() -> Any:
        entry = next((e for e in hass.config_entries.async_entries(DOMAIN) if getattr(e, "runtime_data", None) is not None), None)
        return None if entry is None else entry.runtime_data

    def _weigering(problems: list[str]) -> Exception:
        """Pro itself refuses this: with its own text, marked with the domain of Pro, so that the screen does not say that Home Assistant refused it."""
        from homeassistant.exceptions import ServiceValidationError

        uitleg = meldingen.geweigerd(hass.config.language, problems)
        return ServiceValidationError(uitleg, translation_domain=DOMAIN) if uitleg else ServiceValidationError(", ".join(problems))

    if not hass.services.has_service(DOMAIN, "afwezig"):

        async def _handle_afwezig(call: Any) -> None:
            coord = _runtime()
            if coord is None:
                return
            van, tot = str(call.data["van"]), str(call.data.get("tot") or "")
            try:
                await coord.async_afwezig(van, tot)
            except ValueError as err:
                raise _weigering([str(err)]) from err

        async def _handle_afwezig_stop(call: Any) -> None:
            coord = _runtime()
            if coord is not None:
                await coord.async_afwezig("", "")

        async def _handle_afwezig_achteraf(call: Any) -> None:
            coord = _runtime()
            if coord is None:
                return
            try:
                await coord.async_afwezig_achteraf(str(call.data["van"]), str(call.data.get("tot") or ""))
            except ValueError as err:
                raise _weigering([str(err)]) from err

        async_register_admin_service(hass, DOMAIN, "afwezig_achteraf", _handle_afwezig_achteraf, schema=vol.Schema({vol.Required("van"): str, vol.Optional("tot"): str}))
        async_register_admin_service(hass, DOMAIN, "afwezig", _handle_afwezig, schema=vol.Schema({vol.Required("van"): str, vol.Optional("tot"): str}))
        async_register_admin_service(hass, DOMAIN, "afwezig_stop", _handle_afwezig_stop, schema=vol.Schema({}))
    if not hass.services.has_service(DOMAIN, "apparaten"):
        acts = ["weghalen", "terugzetten", "eigen_toevoegen", "eigen_verwijderen", "teken", "versie", "simulatie", "aanzetten", "laten_herkennen", "zelfde_batterij", "andere_batterij", "controle_opnieuw", "profiel_later", "profiel_nooit"]

        async def _handle(call: Any) -> None:
            coord = _runtime()
            if coord is None:
                return
            problems = await coord.async_devices(call.data["actie"], dict(call.data.get("gegevens") or {}))
            if problems:
                _LOGGER.warning("Batterijplan Pro: devices %s not done: %s", call.data["actie"], ", ".join(p.split(":", 1)[0] for p in problems))
                if meldingen.geweigerd(hass.config.language, problems):  # the screen shows why, in plain words
                    raise _weigering(problems)

        async_register_admin_service(hass, DOMAIN, "apparaten", _handle, schema=vol.Schema({vol.Required("actie"): vol.In(acts), vol.Optional("gegevens"): dict}))
    if not hass.services.has_service(DOMAIN, "automatisch"):  # back to the standard of the country: a number entity cannot be made empty
        async def _handle_automatisch(call: Any) -> None:
            coord = _runtime()
            if coord is None:
                return
            from .settings import door_from_context

            try:
                await coord.async_automatisch(list(call.data["velden"]), door_from_context(hass, getattr(call, "context", None)))
            except ValueError as err:
                raise _weigering([str(err)]) from err

        async_register_admin_service(hass, DOMAIN, "automatisch", _handle_automatisch, schema=vol.Schema({vol.Required("velden"): [str]}))
    if not hass.services.has_service(DOMAIN, "meldingen"):
        async def _handle_meldingen(call: Any) -> None:
            coord = _runtime()
            if coord is None:
                return
            from .settings import door_from_context

            problems = await coord.async_meldingen(call.data["actie"], dict(call.data.get("gegevens") or {}), door_from_context(hass, getattr(call, "context", None)))
            if problems:
                _LOGGER.warning("Batterijplan Pro: messages %s not done: %s", call.data["actie"], ", ".join(problems))

        async_register_admin_service(hass, DOMAIN, "meldingen", _handle_meldingen, schema=vol.Schema({vol.Required("actie"): vol.In(["instellen", "test", "antwoord"]), vol.Optional("gegevens"): dict}))


async def _settings_changed(hass: HomeAssistant, entry: ProConfigEntry) -> None:
    """Options saved (form or dashboard). A changed source or battery adapter needs a reload; every other change is applied live."""
    coordinator = entry.runtime_data
    if coordinator.reload_signature() != coordinator._signature:
        coordinator.note_settings()  # logged before the reload, with who did it
        await hass.config_entries.async_reload(entry.entry_id)
        return
    coordinator.apply_settings()


async def async_unload_entry(hass: HomeAssistant, entry: ProConfigEntry) -> bool:
    await entry.runtime_data.async_prepare_stop()  # leaving Steer hands the batteries back before anything is unloaded
    if not await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        return False
    entry.runtime_data.async_stop()
    return True


async def async_remove_entry(hass: HomeAssistant, entry: ProConfigEntry) -> None:
    """Integration removed: its tab goes too (a reload keeps it)."""
    async_remove_dashboard(hass)
