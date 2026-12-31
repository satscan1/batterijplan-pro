"""When a shared value is written again. Something in it changed: at once. Only the times moved (worked out again, the same outcome): at most once per five minutes, so the other
apps and the database do not get a message without news every few seconds. The screens, the calculation and the steering do not pass here.

Pure (no Home Assistant). The coordinator hands in the sections as they are now and passes on what comes back; a section that is exactly the same gives no message in Home Assistant."""
from __future__ import annotations

import re
from datetime import datetime
from typing import Any

DELEN = (300, "elke 5 minuten, en meteen bij een verandering")  # the cadence every shared value of Pro publishes
TIJDEN = frozenset({"laatst_berekend", "bron_tot", "laatste_uitvoering", "laatste_succes", "duur", "gemeten_op", "bijgewerkt"})  # when it was worked out or measured: no news
GEEN_TIJD = (None, "onbekend")  # a time that is gone, or comes back, is news
RAPPORT = "ems_rapport"  # its value is the moment it was made, and its part "runtime" holds the moments of the calculation units
_ISO = re.compile(r"\d{4}-\d\d-\d\dT\d\d:\d\d[0-9:.]*(?:[+-]\d\d:?\d\d|Z)?")


def vak(ts: float) -> int:
    """The five minutes this moment belongs to."""
    return int(ts // DELEN[0])


def _tijdloos(x: Any) -> Any:
    if isinstance(x, str):
        return _ISO.sub("", x)
    if isinstance(x, dict):
        return {k: _tijdloos(v) for k, v in x.items()}
    return [_tijdloos(v) for v in x] if isinstance(x, (list, tuple)) else x


def inhoud(key: str, s: dict[str, Any]) -> dict[str, Any]:
    """The section without the times: when this is the same there is no news."""
    uit = {k: v for k, v in s.items() if k not in TIJDEN or (k != "duur" and v in GEEN_TIJD)}
    if key == RAPPORT:
        uit["state"] = s.get("state") is not None
        uit["delen"] = [_tijdloos(d) if isinstance(d, dict) and d.get("id") == "runtime" else d for d in s.get("delen") or []]
    return uit


def _moment(s: dict[str, Any]) -> int | None:
    """The five minutes in which this section was worked out (its health: in which it ran)."""
    try:
        return vak(datetime.fromisoformat(str(s.get("laatste_uitvoering") or s.get("laatst_berekend"))).timestamp())
    except ValueError:
        return None


class Poort:
    def __init__(self) -> None:
        self.gedeeld: dict[str, dict[str, Any]] = {}  # per sensor the section as it was shared last
        self._bekeken: dict[str, dict[str, Any]] = {}  # per sensor the section that was looked at last (the same object needs no second look)

    def door(self, secties: dict[str, dict[str, Any]]) -> dict[str, dict[str, Any]]:
        """What the sensors show now. A section that was only worked out again goes through in the first round of the next five minutes: only then it carries a time of those five minutes, so what is repeated is
        never older than the calculation it stands for."""
        uit: dict[str, dict[str, Any]] = {}
        for k, s in secties.items():
            oud = self.gedeeld.get(k)
            if oud is not None and (s is oud or s is self._bekeken.get(k) or s == oud or (_moment(s) == _moment(oud) and inhoud(k, s) == inhoud(k, oud))):
                s = oud
            uit[k] = s
        self.gedeeld, self._bekeken = uit, dict(secties)
        return dict(uit)
