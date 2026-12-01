"""Sending a message to the mobile app: the ONE place in Pro where a message leaves .

* the action is always in the domain ``notify`` and must be ``mobile_app_<phone>``: the Companion app of a phone, nothing else (checked before the call, against the actions Home Assistant really has);
* a message goes only to a phone the user chose; a phone that is not found now gets nothing;
* the call has no entity and no target, it only carries title, text and the tap address (``meldingen.payload``);
* a call that fails or does not answer is logged quietly and counts as not delivered: it must never hold up or stop Pro. Nothing here depends on Shadow or Steer, and nothing here touches a battery.
"""
from __future__ import annotations

import asyncio
import logging
import re
from typing import Any

from homeassistant.core import HomeAssistant

try:  # package import (Home Assistant) or flat import (offline tests)
    from . import meldingen
except ImportError:  # pragma: no cover
    import meldingen  # type: ignore[no-redef]

_LOGGER = logging.getLogger(__name__)
CALL_TIMEOUT_S = 30
_DIENST = re.compile(r"^mobile_app_[a-z0-9_]{1,80}$")


def find(hass: HomeAssistant) -> list[str]:
    """The notify actions of the mobile apps Home Assistant has now (``mobile_app_<phone>``), sorted."""
    try:
        reg = hass.services
        try:
            found = reg.async_services_for_domain("notify")
        except AttributeError:
            found = (reg.async_services() or {}).get("notify", {})
        return sorted(str(s) for s in (found or {}) if _DIENST.match(str(s)))
    except Exception:  # noqa: BLE001 - no service registry (yet): nothing found
        return []


async def async_verstuur_detail(hass: HomeAssistant, gekozen: list[str], b: dict[str, Any], pad: str) -> list[dict[str, Any]]:
    """Send message ``b`` (see ``meldingen.bericht``) to the chosen phones and say per phone what happened: ``{"dienst", "ok", "reden"}`` (21-11-2026: so the test button can say why it failed).
    A reason is a short code (``ongeldig``, ``niet_gevonden``, ``time_out``) or the first words of the error Home Assistant gave."""
    bestaat = set(find(hass))
    uit: list[dict[str, Any]] = []
    for dienst in gekozen:
        if not _DIENST.match(str(dienst)):
            uit.append({"dienst": str(dienst)[:60], "ok": False, "reden": "ongeldig"})
            continue
        if dienst not in bestaat:
            uit.append({"dienst": dienst, "ok": False, "reden": "niet_gevonden"})
            continue
        try:
            async with asyncio.timeout(CALL_TIMEOUT_S):
                await hass.services.async_call("notify", dienst, meldingen.payload(b, pad), blocking=True)
            uit.append({"dienst": dienst, "ok": True, "reden": ""})
        except TimeoutError:
            _LOGGER.warning("Batterijplan Pro: message to %s not delivered: no answer within %s s", dienst, CALL_TIMEOUT_S)
            uit.append({"dienst": dienst, "ok": False, "reden": "time_out"})
        except Exception as err:  # noqa: BLE001 - a phone that is off or an action that fails must not stop Pro
            _LOGGER.warning("Batterijplan Pro: message to %s not delivered: %s", dienst, err)
            uit.append({"dienst": dienst, "ok": False, "reden": (str(err) or type(err).__name__)[:120]})
    return uit


async def async_verstuur(hass: HomeAssistant, gekozen: list[str], b: dict[str, Any], pad: str) -> int:
    """Send message ``b`` to the chosen phones that exist now. Returns how many phones it was handed to."""
    return sum(1 for r in await async_verstuur_detail(hass, gekozen, b, pad) if r["ok"])
