"""Power cut rule : during a power cut Pro sends NOTHING to the batteries and does not put them on stand-by.

The Marstek Venus E has an emergency power output (EPS / backup port, the register "Backup Function", 41200: 0 = on). A household can run its essential loads on that output. In a power cut the battery has to run
that output by itself; a command from Pro (a stand-by, a forced charge, a release) has no business in that moment. So:

* ``uitval``: the grid meter is gone (no usable measurement) AND a battery says it is off the grid. "Says" means: its inverter state is the backup state (code 4 / "Backup Mode") or a fault, or its own
  grid-undervoltage flag is on. A grid meter that drops out alone (a dongle that is rebooted) is NOT a power cut: Pro does what it always did (the batteries wait on stand-by).
* After the cut the rule stays on for ``NAWACHT_S`` (5 minutes): the grid meter is back before the battery has left its backup state, and a write right at the end of a backup event is what the battery
  integrations avoid too. In that time Pro still sends nothing.

What is certain and what is not is in ``batterijplan_pro_docs/20-noodstroom.md``.
"""
from __future__ import annotations

from typing import Any

NAWACHT_S = 300.0  # after the last moment of a power cut Pro still sends nothing for this long
BACKUP_STATEN = ("backup mode", "backup", "fault", "off-grid", "offgrid")  # the texts of an inverter state that mean: the battery is running on its own (the Venus table has 4 = Backup Mode; some integrations call 4 "Fault")
BACKUP_CODE = 4  # the inverter state code 4 (the same in both tables)
AAN = ("on", "true", "ja", "1")


def unit_meldt(status: Any, grid_fault: Any) -> bool:
    """Does this battery say it is off the grid? ``status``: the inverter state (text or number); ``grid_fault``: the state of its grid-undervoltage flag."""
    if grid_fault is not None and str(grid_fault).strip().lower() in AAN:
        return True
    if status is None:
        return False
    s = str(status).strip().lower()
    if s in BACKUP_STATEN:
        return True
    try:
        return float(s) == BACKUP_CODE
    except ValueError:
        return False


class Uitval:
    """The power cut state: ``actief(now, net_weg, meldingen)`` is True during a cut and for ``NAWACHT_S`` after it."""

    def __init__(self) -> None:
        self.laatst: float | None = None  # the last moment the cut was seen (grid meter gone and a battery off the grid)
        self.sinds: float | None = None  # when this cut began (None = no cut now or in the wait after it)

    def actief(self, now: float, net_weg: bool, meldingen: list[bool]) -> bool:
        if net_weg and any(meldingen):
            if self.laatst is None or now - self.laatst > NAWACHT_S:
                self.sinds = now
            self.laatst = now
            return True
        if self.laatst is not None and now - self.laatst <= NAWACHT_S:
            return True  # the wait after the cut
        self.laatst = self.sinds = None
        return False

    def view(self, now: float) -> dict[str, Any]:
        on = self.laatst is not None and now - self.laatst <= NAWACHT_S
        return {"actief": on, "sinds": None if not on or self.sinds is None else int(self.sinds), "nawacht": bool(on and self.laatst is not None and now - self.laatst > 1.0)}
