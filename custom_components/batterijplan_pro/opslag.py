"""Alleen wegschrijven wat veranderd is (no Home Assistant imports).

Home Assistant schrijft een bestand in ``.storage`` elke keer opnieuw volledig als er een uitgestelde opslag is aangemeld, ook als de inhoud gelijk is aan wat al op schijf
staat. ``Saver`` bewaart per bestand een vingerafdruk van de laatste inhoud die aan de Store is gegeven en meldt alleen opnieuw aan als de inhoud echt anders is. De vingerafdruk
is die van de inhoud zelf (``json.dumps`` met gesorteerde sleutels), geen vlag die iemand moet zetten: een wijziging die niemand zag wordt toch gevonden.

De inhoud die wordt aangemeld is een momentopname van het moment van aanmelden (tekst die pas bij het schrijven weer wordt ingelezen), zodat wat er staat precies is waar de
vingerafdruk over gaat, ook als het boek in de tussentijd weer verandert (dan volgt een nieuwe aanmelding).
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Callable


def dump(data: Any) -> str:
    """The same content always gives the same text, whatever the order of the keys."""
    return json.dumps(data, sort_keys=True, separators=(",", ":"), default=str)


def fingerprint(data: Any) -> str:
    return hashlib.sha1(dump(data).encode("utf-8")).hexdigest()


class Saver:
    """Remembers, per storage key, what was handed to the Store the last time."""

    def __init__(self) -> None:
        self.fp: dict[str, str] = {}
        self.written = 0  # how many times something was handed to a Store (for the tests and the measurement)
        self.skipped = 0  # how many times it was found unchanged

    def known(self, key: str, data: Any) -> None:
        """What is on the disk for this key (just read, or just written): when the live content turns out the same, nothing is written."""
        self.fp[key] = fingerprint(data)

    def submit(self, key: str, store: Any, data: Any, delay: float, *, skip_empty: bool = False) -> bool:
        """Hand ``data`` to the Store (delayed) unless it is the same as last time. ``skip_empty``: an empty content that was never written is not written either
        (no file is made for nothing). True when it was handed over."""
        text = dump(data)
        fp = hashlib.sha1(text.encode("utf-8")).hexdigest()
        if self.fp.get(key) == fp:
            self.skipped += 1
            return False
        if skip_empty and not data and key not in self.fp:
            return False
        self.fp[key] = fp
        self.written += 1
        loads: Callable[[], Any] = lambda: json.loads(text)  # noqa: E731
        store.async_delay_save(loads, delay)
        return True
