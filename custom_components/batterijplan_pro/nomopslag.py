"""How the shadow comparison and the NOM administration are kept on disk: one file per day, not one big file (no Home Assistant imports).

Before, everything of ``shadow.ShadowBook`` was one file that was rewritten as a whole every quarter: the rows of 35 days, the ledger and the value of the stored energy of up to 5
years. Only today changes. Now the book in memory stays exactly as it is (``ShadowBook.to_dict`` and ``from_dict`` are not touched); only the storage is split here:

* a small state file: the levels of the two simulated batteries, ``ref_versie``, ``last_t`` and the marker ``opslag`` (the layout version, the sign that the move has been done);
* 35 day files ("slots"). A day goes into slot ``date.toordinal() % 35`` (the book keeps 35 days of rows, so the last 35 days all have their own slot; the number of files stays fixed and no file ever
  has to be removed). A slot holds, per day: the rows of the quarters (``rijen``), the line of the ledger (``grootboek``), the value of the stored energy (``voorraad``, which cannot be
  calculated again from the rows: it keeps the price it was valued at) and the gaps (``gaten``). When a day is older than the rows that are kept, its line of the ledger and of the stored energy
  stay in the same slot (without ``rijen``): the ledger of 5 years is then spread over the 35 slots, and a slot is always written as a whole, so a day never half-moves.

``split`` and ``join`` are each other's opposite: ``join(*split(d))`` is ``d`` (the layout of ``to_dict``), for any book.
"""
from __future__ import annotations

import zlib
from datetime import date
from typing import Any

SLOTS = 35
FORMAT = 2
STATE_KEYS = ("sim_level", "sim_day", "ref_level", "ref_day", "ref_versie", "last_t")


def slot_of(day: str) -> int:
    try:
        return date.fromisoformat(day).toordinal() % SLOTS
    except (TypeError, ValueError):  # a key that is no date (never written by Pro): it still gets a fixed place
        return zlib.crc32(str(day).encode("utf-8")) % SLOTS


def split(book: dict[str, Any]) -> tuple[dict[str, Any], dict[int, dict[str, Any]]]:
    """``book`` = ``ShadowBook.to_dict()``. Returns (the state, {slot number: the content of that slot}); a slot without any day is not in the result."""
    slots: dict[int, dict[str, Any]] = {}

    def put(day: str, **kw: Any) -> None:
        n = slot_of(day)
        slots.setdefault(n, {"slot": n, "dagen": {}})["dagen"].setdefault(day, {}).update(kw)

    for day, rows in (book.get("days") or {}).items():
        put(day, rijen=rows)
    for day, line in (book.get("ledger") or {}).items():
        put(day, grootboek=line)
    for day, line in (book.get("voorraad") or {}).items():
        put(day, voorraad=line)
    for day, gaps in (book.get("gaten") or {}).items():
        put(day, gaten=gaps)
    state = {k: book.get(k) for k in STATE_KEYS}
    state["opslag"] = FORMAT
    return state, slots


def join(state: dict[str, Any] | None, slots: dict[int, dict[str, Any] | None]) -> dict[str, Any]:
    """The opposite of ``split``: the layout of ``ShadowBook.to_dict`` (for ``ShadowBook.from_dict``)."""
    days: dict[str, Any] = {}
    ledger: dict[str, Any] = {}
    stock: dict[str, Any] = {}
    gaps: dict[str, Any] = {}
    for slot in slots.values():
        for day, e in ((slot or {}).get("dagen") or {}).items():
            if not isinstance(e, dict):
                continue
            if "rijen" in e:
                days[day] = e["rijen"]
            if "grootboek" in e:
                ledger[day] = e["grootboek"]
            if "voorraad" in e:
                stock[day] = e["voorraad"]
            if "gaten" in e:
                gaps[day] = e["gaten"]
    s = state or {}
    out = {k: s.get(k) for k in STATE_KEYS}
    out.update({"days": days, "ledger": ledger, "voorraad": stock, "gaten": gaps})
    return out


def merge_slot(existing: dict[str, Any] | None, new: dict[str, Any] | None) -> dict[str, Any]:
    """Used when the move is done again over slot files that already hold something (an earlier try that did not finish, or the new version that already wrote): nothing that is there
    gets lost. Per day the version with the most rows wins (with equal rows the one that is already on disk), and a field that only the other one has is added."""
    out: dict[str, Any] = {"slot": (new or existing or {}).get("slot"), "dagen": {}}
    cur = (existing or {}).get("dagen") or {}
    nw = (new or {}).get("dagen") or {}
    for day in sorted(set(cur) | set(nw)):
        c, n = cur.get(day), nw.get(day)
        if c is None:
            out["dagen"][day] = n
        elif n is None:
            out["dagen"][day] = c
        elif len(c.get("rijen") or ()) >= len(n.get("rijen") or ()):
            out["dagen"][day] = {**n, **c}
        else:
            out["dagen"][day] = {**c, **n}
    return out
