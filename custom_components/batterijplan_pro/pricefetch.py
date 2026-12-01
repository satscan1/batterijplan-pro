"""Reading the prices of the sources that hand them out through an action only (EnergyZero, EasyEnergy, Tibber, the official Nord Pool).

This is the ONE place where Pro asks Home Assistant for an answer from a service, and it asks for nothing else than these price answers:

* the action must be one of the actions of ``pricesrc.SOURCES`` (``ALLOWED_ACTIONS``, checked before the call); a new source is one line there, nothing else can be called;
* the call only asks for prices (``return_response=True``): it writes nothing, it has no target, and it never touches a battery;
* it does not depend on Shadow or Steer: prices are read the same way in both;
* a call that fails is logged quietly and gives nothing: the caller keeps the rows it already had.

The wording of the two calls (today and tomorrow), the data they get and the way the two answers become one list of rows are in ``pricesrc.fetch_plan`` and ``pricesrc.fetch_rows``.
"""
from __future__ import annotations

import asyncio
import logging
from datetime import datetime
from typing import Any

from homeassistant.core import HomeAssistant

from . import pricesrc

_LOGGER = logging.getLogger(__name__)

CALL_TIMEOUT_S = 60
ALLOWED_ACTIONS: frozenset[str] = frozenset(s.action for s in pricesrc.SOURCES if s.action)


async def async_fetch_rows(hass: HomeAssistant, key: str, entry_id: str, now: datetime, tz: str) -> list[Any] | None:
    """The price rows of source ``key`` (today and tomorrow), or None when the source has no action or both calls failed."""
    plan = pricesrc.fetch_plan(key, entry_id, now, tz)
    if plan is None:
        return None
    action, data_today, data_tomorrow = plan
    if action not in ALLOWED_ACTIONS:
        return None
    domain, service = action.split(".", 1)
    answers: list[Any] = []
    for data in (data_today, data_tomorrow):
        try:
            async with asyncio.timeout(CALL_TIMEOUT_S):  # a service that never answers must not hold anything up
                answers.append(await hass.services.async_call(domain, service, data, blocking=True, return_response=True))
        except Exception as err:  # noqa: BLE001 - a source that is away for a moment must not stop Pro
            _LOGGER.debug("Batterijplan Pro: price action %s failed: %s", action, err)
            answers.append(None)
    if all(a is None for a in answers):
        return None
    return pricesrc.fetch_rows(answers[0], answers[1])
