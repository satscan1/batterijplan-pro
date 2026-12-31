"""A battery that says itself that another party steers it (Sessy: the binary sensor "Strategy Override", on while the energy supplier has the battery). No Home Assistant imports.

While the flag is on a set point of our own does nothing, so Pro writes nothing to that battery and simply waits. This is no conflict with another system: it ends by itself."""
from __future__ import annotations

import re
from typing import Any, Iterable

from . import profielen

RUSTIG_S = 60.0  # the flag has to stay off this long before Pro takes the battery up again, so that the two do not take turns


def _norm(text: Any) -> str:
    return re.sub(r"[^a-z0-9]+", "_", str(text or "").lower()).strip("_")


def koppel(found: Iterable[Any], entities: list[dict[str, Any]]) -> None:
    """Give every battery Pro found (``batteries.Found``) its flag, by platform and by the fixed key of the integration, never by a name the user chose. A battery without one gets "": as before."""
    for f in found:
        sleutel = getattr(f, "profiel", None) or getattr(f, "sturing", None)
        prof = getattr(f, "profiel_obj", None) or (profielen.by_key(sleutel) if sleutel else None)
        f.overname_vlag = ""
        if prof is None or not prof.overname_vlag or prof.registry is None or not f.device_id:
            continue
        for e in entities:
            if (e.get("platform") in prof.registry.platforms and e.get("device_id") == f.device_id and str(e.get("entity_id") or "").startswith("binary_sensor.")
                    and any(w == k or w.endswith("_" + k) for w in {_norm(e.get(x)) for x in ("translation_key", "unique_id", "original_name")} - {""} for k in prof.overname_vlag)):
                f.overname_vlag = str(e["entity_id"])
                break


class Vlag:
    """What the flag of one battery says, and whether Pro waits for the other party now."""

    def __init__(self) -> None:
        self.laatst: bool | None = None  # the last known state: it keeps counting while the battery or the flag is gone
        self.sinds: float | None = None  # Pro waits since then
        self.uit_sinds: float | None = None  # while waiting: the flag is off since then

    def lees(self, now: float, toestand: Any) -> tuple[str, float] | None:
        """Read the state of the flag entity. ("begonnen", 0) or ("klaar", seconds the other party had it) at the step where the waiting begins or ends, else None."""
        t = str(toestand).strip().lower()
        if t not in ("on", "off"):
            self.uit_sinds = None  # not known: the time it is off starts again, and it never begins a wait of its own
            return None
        self.laatst = t == "on"
        if self.laatst:
            self.uit_sinds = None
            if self.sinds is None:
                self.sinds = now
                return "begonnen", 0.0
            return None
        if self.sinds is None:
            return None
        if self.uit_sinds is None:
            self.uit_sinds = now
        if now - self.uit_sinds < RUSTIG_S:
            return None
        duur = self.uit_sinds - self.sinds
        self.sinds = self.uit_sinds = None
        return "klaar", duur
