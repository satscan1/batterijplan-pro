"""The ONLY place in Batterijplan Pro that may send anything to a battery: ``async_send``.

It sends the writes the executor computed, and only when Pro really steers (the main switch is on Steer and no other controller is active), plus one
release at the moment Pro stops steering. In shadow mode it returns before touching anything. It writes only to the control entities of the battery
adapter (a whitelist built by the caller), only with the services below, never to anything else.
"""
from __future__ import annotations

import logging
from typing import Any

try:  # package import (Home Assistant) or flat import (offline tests)
    from . import aansturing
except ImportError:  # pragma: no cover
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
        if c.entity_id not in allowed_entities or not ((c.domain, c.service) in ALLOWED_SERVICES or is_action):
            _LOGGER.error("Batterijplan Pro refused a write to %s (%s.%s): not a control entity of the battery adapter", c.entity_id, c.domain, c.service)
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


def has_action(hass: Any, service: str) -> bool:
    """Does Home Assistant know this action (``domain.name``)? Only asks, sends nothing."""
    return bool(hass.services.has_service(*service.split(".", 1)))
