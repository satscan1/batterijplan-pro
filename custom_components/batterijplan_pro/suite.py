"""Recognising the suite (no Home Assistant imports): does the shared EMS service exist, seen from the contract attributes it publishes.

Rule 6 of the suite architecture: an app sees from the EMS Compute Unit Contract whether the EMS service is there and switches over by itself; without it
every app keeps working on its own measurements. A shared unit is recognised by the contract attributes on a ``sensor.ems_*`` output (never by a file or
a setting). Only reads attributes it is given.
"""
from __future__ import annotations

from typing import Any, Iterable

CONTRACT_KEYS = ("contract_versie", "eigenaar", "kwaliteit", "cadans_seconden", "berekening_id")  # a unit that publishes these follows the contract (section 4.1)
EMS_PREFIX = "sensor.ems_"


def is_contract_unit(attrs: dict[str, Any] | None) -> bool:
    return bool(attrs) and all(k in attrs for k in CONTRACT_KEYS)


def scan(items: Iterable[tuple[str, dict[str, Any]]]) -> dict[str, Any]:
    """From (entity id, attributes) of the sensors: is the EMS service there (at least one ``sensor.ems_*`` output with the contract attributes)?"""
    n, versies = 0, set()
    for eid, attrs in items:
        if eid.startswith(EMS_PREFIX) and not eid.endswith("_health") and is_contract_unit(attrs):
            n += 1
            versies.add(str(attrs.get("contract_versie")))
    return {"aanwezig": n > 0, "eenheden": n, "contract_versies": sorted(versies)}
