"""The log of Pro's actions (no Home Assistant imports): the commands, blockades and mode changes of the last 24 hours, for the tab Actions of the Report.

It only writes down what happened; nothing in here controls anything. A command is written when it differs from the last one for the same entity (a
set-point that is sent every few seconds does not flood the log). Kept in Pro's own storage, never in the recorder database.
"""
from __future__ import annotations

from typing import Any

KEEP_S = 24 * 3600  # a whole day is kept (before: the last 200 lines, in practice about 17 hours)
MAX_ROWS = 3000  # safety only: a set-point that flaps all day must not make the file grow without end (a normal day is a few hundred lines)
KINDS = ("commando", "blokkade", "modus", "vrijgave", "wacht", "instelling", "auto_batterij", "afwezig_achteraf")  # instelling: a change of the contract or a rule, with who did it


class ActionLog:
    def __init__(self) -> None:
        self.rows: list[dict[str, Any]] = []  # newest last
        self._last: dict[str, Any] = {}  # entity -> last value written to the log
        self.stand: dict[str, Any] = {}  # the last known value of every logged setting: a difference at the start was made outside Pro
        self.teller: dict[str, Any] = {}  # (1.1.0) the counter of the car from the home battery per night window (engine.auto_nacht); kept here so it survives a restart

    def add(self, now: float, kind: str, text: str, entity: str = "", value: Any = None, why: str = "", unit: str = "") -> None:
        row = {"t": int(now), "soort": kind, "tekst": text, "entiteit": entity, "waarde": value, "waarom": why, "eenheid": unit}
        self.rows.append(row)
        self.prune(now)

    def prune(self, now: float) -> None:
        """Drop what is older than a day (the rows are in time order), and keep at most ``MAX_ROWS``."""
        n = 0
        while n < len(self.rows) and self.rows[n]["t"] < now - KEEP_S:
            n += 1
        if n:
            del self.rows[:n]
        del self.rows[:-MAX_ROWS]

    def command(self, now: float, entity: str, service: str, value: Any, why: str, unit: str) -> bool:
        """Write a command unless it repeats the last value for that entity. True when it was written."""
        if entity in self._last and self._last[entity] == value:
            return False
        self._last[entity] = value
        self.add(now, "commando", service, entity, value, why, unit)
        return True

    def forget_values(self) -> None:
        """After a release the next command counts as new again."""
        self._last = {}

    def view(self) -> list[list[Any]]:
        """Newest first: [time, kind, text, entity, value, why, unit]."""
        return [[r["t"], r["soort"], r["tekst"], r["entiteit"], r["waarde"], r["waarom"], r["eenheid"]] for r in reversed(self.rows)]

    def setting_changes(self, now: float, old: dict[str, Any], new: dict[str, Any], keys: Any, writers: list[dict[str, Any]], fallback: str, entity_of: Any = None) -> list[str]:
        """One row per logged setting that changed between ``old`` and ``new``: what, old and new, and who (the noted writer of that key, else ``fallback``).
        The rows of a contract switch come first, the rules it switched along right under it. Updates the known values; returns the keys that were written."""
        changed = [k for k in keys if k in new and old.get(k) != new.get(k)]
        changed.sort(key=lambda k: 0 if k == "contract_soort" else 1)
        for k in changed:
            w = next((x for x in reversed(writers) if k in x["keys"]), None)
            door = (w or {}).get("door") or fallback
            why = (w or {}).get("waarom", {}).get(k, "")
            self.add(now, "instelling", k, entity_of(k) if entity_of else k, f"{_txt(old.get(k))} naar {_txt(new.get(k))}", f"door {door}" + (f" ({why})" if why else ""))
        self.stand = {k: new.get(k) for k in keys if k in new}
        return changed

    def to_dict(self) -> dict[str, Any]:
        return {"rows": self.rows, "stand": self.stand, "teller": self.teller}

    @classmethod
    def from_dict(cls, d: dict[str, Any] | None) -> "ActionLog":
        log = cls()
        rows = (d or {}).get("rows")
        if isinstance(rows, list):
            log.rows = [dict(r) for r in rows if isinstance(r, dict) and r.get("soort") in KINDS and isinstance(r.get("t"), int)][-MAX_ROWS:]
        stand = (d or {}).get("stand")
        if isinstance(stand, dict):
            log.stand = dict(stand)
        teller = (d or {}).get("teller")
        if isinstance(teller, dict):
            log.teller = dict(teller)
        return log


def _txt(v: Any) -> str:
    """A value as a short text for the log (aan / uit for a switch, leeg for nothing)."""
    if v is True:
        return "aan"
    if v is False:
        return "uit"
    if v is None or v == "":
        return "leeg"
    return str(v)
