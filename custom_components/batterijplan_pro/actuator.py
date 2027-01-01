"""The ONLY place in Batterijplan Pro that may send anything to a battery: ``async_send``.

It sends the writes the executor computed, and only when Pro really steers (the main switch is on Steer and no other controller is active), plus one
release at the moment Pro stops steering. In shadow mode it returns before touching anything. It writes only to the control entities of the battery
adapter (a whitelist built by the caller), only with the services below, never to anything else.
"""
from __future__ import annotations

import logging
import re
from typing import Any

try:
    from homeassistant.helpers import entity_registry as er
except ImportError:  # pragma: no cover - the offline tests
    er = None  # type: ignore[assignment]

try:  # package import (Home Assistant) or flat import (offline tests)
    from . import aansturing, powerocean
except ImportError:  # pragma: no cover
    import powerocean  # type: ignore[no-redef]
    import aansturing  # type: ignore[no-redef]

_LOGGER = logging.getLogger(__name__)
ALLOWED_SERVICES = frozenset({("number", "set_value"), ("select", "select_option"), ("switch", "turn_on"), ("switch", "turn_off")})
ACTION_SERVICES = frozenset(tuple(s.split(".", 1)) for s in aansturing.ACTION_SERVICES)  # actions of an integration on a DEVICE (Huawei): only these, only for a device in the control map




async def async_send(hass: Any, cmds: list[Any], allowed_entities: set[str], *, steering: bool, release: bool = False, context: Any = None, done: list[Any] | None = None) -> int:
    """Send ``cmds``. ``steering``: Pro is steering now. ``release``: the one-time hand-back after steering stopped. Otherwise nothing is sent.
    ``context``: Pro's own context, so Pro can tell its own writes from those of another controller. ``done``: receives every command that was really sent. Returns the number of writes done."""
    if not (steering or release):
        return 0
    sent = 0
    for c in cmds:
        is_action = (c.domain, c.service) in ACTION_SERVICES and c.entity_id.startswith("device:")
        is_stop = f"{c.domain}.{c.service}" == aansturing.profielen.KNOP and c.entity_id.startswith("button.") and not c.data  # only the stop button of a battery in the control map
        if c.entity_id not in allowed_entities or not ((c.domain, c.service) in ALLOWED_SERVICES or is_action or is_stop):
            _LOGGER.error("Batterijplan Pro refused a write to %s (%s.%s): not a control entity of the battery adapter", c.entity_id, c.domain, c.service)
            continue
        if not _ocean_mag(hass, c):
            _LOGGER.error("Batterijplan Pro refused a write to %s (%s): not a value this battery may get", c.entity_id, c.data.get("value", c.data.get("option")))
            continue
        try:
            payload = {"device_id": c.entity_id.split(":", 1)[1], **c.data} if is_action else {"entity_id": c.entity_id, **c.data}
            await hass.services.async_call(c.domain, c.service, payload, blocking=True, context=context)
            sent += 1
            if done is not None:
                done.append(c)
        except Exception:  # noqa: BLE001 - a failed write must not stop the others, it is logged
            _LOGGER.exception("Batterijplan Pro write failed: %s.%s %s", c.domain, c.service, c.entity_id)
    return sent


def _sleutel(entry: Any) -> str:
    for v in (getattr(entry, "translation_key", None), getattr(entry, "unique_id", None), getattr(entry, "entity_id", None)):
        m = re.search(r"reg_[0-9a-f]{4}", str(v or "").lower())
        if m:
            return m.group(0)
    return ""


def _ocean_mag(hass: Any, c: Any) -> bool:
    """The last check of a write to an entity of the PowerOcean integration, at the only place where Pro writes: only the command word (0 or 48) and the set point, and that one never above what
    the battery itself says it passes now. Unknown = no. The set point of another product of the integration is not touched by this check."""
    if er is None:
        return True
    try:
        reg = er.async_get(hass)
        entry = reg.entities.get(c.entity_id)
        if entry is None or entry.platform != powerocean.PLATFORM or (sleutel := _sleutel(entry)) not in ("reg_0215", "reg_023a", "reg_0263", "reg_0217"):
            return True
    except (AttributeError, TypeError, KeyError):  # no registry to look in: then there is no entity of that integration either
        return True
    try:
        value = c.data.get("value")
        if (c.domain, c.service) != ("number", "set_value") or type(value) is not int:
            return False
        max_w = None
        if sleutel == "reg_023a":
            wil = "reg_0223" if value > 0 else "reg_0221"
            for e in er.async_entries_for_device(reg, entry.device_id):
                if e.domain == "sensor" and _sleutel(e) == wil:
                    st = hass.states.get(e.entity_id)
                    max_w = float(st.state) if st is not None else None
        return powerocean.toegestaan(sleutel, value, max_w)
    except Exception:  # noqa: BLE001 - when it cannot be checked, nothing is written
        return False


def has_action(hass: Any, service: str) -> bool:
    """Does Home Assistant know this action (``domain.name``)? Only asks, sends nothing."""
    return bool(hass.services.has_service(*service.split(".", 1)))
