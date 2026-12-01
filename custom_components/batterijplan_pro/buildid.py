"""The build number of the cards (no Home Assistant imports): the first eight characters of the hash of the file.

The address of a card file carries it (``...card.js?v=<build number>``) and the button row shows it, so it is visible which build a browser or a phone really runs.
It is worked out at every start of Home Assistant: a changed file gets a new build number only after a restart.
"""
from __future__ import annotations

import hashlib


def card_version(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()[:8]
