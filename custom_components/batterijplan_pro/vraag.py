"""Pro stepped out because something else steers: what is said about it, and the question whether Pro may steer again (no Home Assistant imports).

* message 1, as soon as Pro stepped out: what changed on which battery, from what to what, and who (a user or an automation, never a name) when Pro knows it;
* message 2, once nothing else steered for 10 minutes and Pro still may not: "may I steer again?", with Yes and No. It replaces message 1 (the same tag). Each at most once per time Pro steps out;
* Yes gives the same right as setting Steer off and on again (``ander.Ander.ja``), No keeps Pro away until the user does that himself. No answer: the question stays, also after a restart.

An answer only counts for the question it belongs to: the ``id`` is new for every time Pro steps out. ``ander`` keeps the one ``Vraag`` there is; the phone (``meldingen``) and the overview get the same words from here.
"""
from __future__ import annotations

import re
import secrets
from datetime import datetime
from typing import Any

try:  # package import (Home Assistant) or flat import (offline tests)
    from . import tijd
except ImportError:  # pragma: no cover
    import tijd  # type: ignore[no-redef]

LANGS = ("nl", "en", "de")
CODE = {"ja": "BATTERIJPLAN_PRO_JA_", "nee": "BATTERIJPLAN_PRO_NEE_"}  # the action codes of the two buttons on the phone; Pro listens to nothing else
_CODE = re.compile(r"^BATTERIJPLAN_PRO_(JA|NEE)_([0-9a-f]{12})$")
_ID = re.compile(r"^[0-9a-f]{12}$")
STANDEN = ("open", "nee", "dicht", "weer")  # asked or about to be; answered with No; answered with Yes or the switch was used; Pro steers again (to be told)
KNOPPEN = {"nl": ("Ja, neem over", "Nee, laat zo"), "en": ("Yes, take over", "No, leave it"), "de": ("Ja, übernehmen", "Nein, so lassen")}
SOORT = {"charge_w": "laden_w", "ctl_charge_w": "laden_w", "discharge_w": "ontladen_w", "ctl_discharge_w": "ontladen_w", "ctl_setpoint_w": "vermogen_w", "ctl_power_w": "vermogen_w",
         "action": "actie", "ctl_action": "actie", "ctl_direction": "actie"}  # the control role of what changed -> what it is called

TXT: dict[str, dict[str, Any]] = {
    "nl": {"stop_t": "Pro: sturen gestopt", "stop": "Pro stuurt nu niet, zodat er niet twee tegelijk sturen.", "vraag_t": "Pro: mag ik weer sturen?", "stil": "Sinds 10 minuten stuurt niets anders.",
           "weer_t": "Pro stuurt weer", "weer": "Om {t} is Pro weer begonnen met sturen.", "begint": "Pro begint om {t} als er tot dan niets anders stuurt.", "bat": "De batterij",
           "charge": "{x} staat nog op gedwongen laden.", "discharge": "{x} staat nog op gedwongen ontladen.", "en": " en ", "om": "Om {t}", "op": "Op {d} om {t}",
           "wie": {"gebruiker": " door een gebruiker", "automatisering": " door een automatisering", "": ""}, "naam": {"laden_w": "het laadvermogen", "ontladen_w": "het ontlaadvermogen", "vermogen_w": "het vermogen"},
           "actie": {"charge": "laden", "discharge": "ontladen", "stop": "rust"},
           "w2": "{om} is {n} van {x}{wie} veranderd van {a} naar {b} {e}.", "w1": "{om} is {n} van {x}{wie} veranderd naar {b} {e}.", "a2": "{om} {is} {x}{wie} van {a} op {b} gezet.", "a1": "{om} {is} {x}{wie} op {b} gezet.",
           "x": "{om} is de besturing van {x}{wie} veranderd.", "is": ("is", "zijn")},
    "en": {"stop_t": "Pro: steering stopped", "stop": "Pro does not steer now, so that two controllers do not steer at the same time.", "vraag_t": "Pro: may I steer again?", "stil": "Nothing else has steered for 10 minutes.",
           "weer_t": "Pro steers again", "weer": "Pro started steering again at {t}.", "begint": "Pro starts at {t} if nothing else steers until then.", "bat": "The battery",
           "charge": "{x} is still set to forced charging.", "discharge": "{x} is still set to forced discharging.", "en": " and ", "om": "At {t}", "op": "On {d} at {t}",
           "wie": {"gebruiker": " by a user", "automatisering": " by an automation", "": ""}, "naam": {"laden_w": "the charge power", "ontladen_w": "the discharge power", "vermogen_w": "the power"},
           "actie": {"charge": "charging", "discharge": "discharging", "stop": "rest"},
           "w2": "{om} {n} of {x} was changed{wie} from {a} to {b} {e}.", "w1": "{om} {n} of {x} was changed{wie} to {b} {e}.", "a2": "{om} {x} {is} set{wie} from {a} to {b}.", "a1": "{om} {x} {is} set{wie} to {b}.",
           "x": "{om} the control of {x} was changed{wie}.", "is": ("was", "were")},
    "de": {"stop_t": "Pro: Steuern gestoppt", "stop": "Pro steuert jetzt nicht, damit nicht zwei gleichzeitig steuern.", "vraag_t": "Pro: darf ich wieder steuern?", "stil": "Seit 10 Minuten steuert nichts anderes.",
           "weer_t": "Pro steuert wieder", "weer": "Um {t} Uhr hat Pro wieder mit dem Steuern begonnen.", "begint": "Pro beginnt um {t} Uhr, wenn bis dahin nichts anderes steuert.", "bat": "Die Batterie",
           "charge": "{x} steht noch auf erzwungenem Laden.", "discharge": "{x} steht noch auf erzwungenem Entladen.", "en": " und ", "om": "Um {t} Uhr", "op": "Am {d} um {t} Uhr",
           "wie": {"gebruiker": " durch einen Benutzer", "automatisering": " durch eine Automatisierung", "": ""}, "naam": {"laden_w": "die Ladeleistung", "ontladen_w": "die Entladeleistung", "vermogen_w": "die Leistung"},
           "actie": {"charge": "Laden", "discharge": "Entladen", "stop": "Ruhe"},
           "w2": "{om} wurde {n} von {x}{wie} von {a} auf {b} {e} geändert.", "w1": "{om} wurde {n} von {x}{wie} auf {b} {e} geändert.", "a2": "{om} {is} {x}{wie} von {a} auf {b} gestellt.", "a1": "{om} {is} {x}{wie} auf {b} gestellt.",
           "x": "{om} wurde die Steuerung von {x}{wie} geändert.", "is": ("wurde", "wurden")},
}


def wie_van(door: str) -> str:
    """``settings.door_from_context`` in the two words the messages use; anything else is not known well enough to say."""
    return "gebruiker" if door.startswith("gebruiker") else "automatisering" if door.startswith("automatisering") else ""


def antwoord_van(code: Any) -> tuple[str, str] | None:
    """The answer and the id of the question in an action code of the phone; None = not a button of Pro."""
    m = _CODE.match(code) if isinstance(code, str) else None
    return (m.group(1).lower(), m.group(2)) if m else None


def _getal(v: Any) -> str | None:
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return None if f != f or abs(f) > 1e7 else f"{f:.0f}" if abs(f - round(f)) < 0.005 else f"{f:.2f}".rstrip("0")


class Vraag:
    """One time Pro stepped out. ``wijz``: per battery the first thing that was changed, with its value now: {"unit", "entiteit", "soort", "oud", "nieuw", "eenheid", "wie", "t"}."""

    def __init__(self, now: float, naar: Any = ()) -> None:
        self.id = secrets.token_hex(6)
        self.t = float(now)
        self.stand = "open"
        self.gevraagd = False  # it was quiet for 10 minutes once: the question is there (it stays after a restart)
        self.verteld: list[str] = []  # what went to the phone: "stop", "vraag"
        self.naar: list[str] = [str(x) for x in naar]  # the phones that still show something about it
        self.wijz: list[dict[str, Any]] = []

    def wijzig(self, now: float, unit: str, entiteit: str, rol: str | None, oud: Any, nieuw: Any, eenheid: str = "W", wie: str = "") -> None:
        """Something else changed a control of a battery. Per battery the first one counts; a later value of the same control only moves where it ended."""
        for w in self.wijz:
            if w["unit"] == unit:
                if w["entiteit"] == entiteit:
                    w["nieuw"], w["wie"] = nieuw, wie or w["wie"]
                return
        self.wijz.append({"unit": unit, "entiteit": entiteit, "soort": SOORT.get(rol or "", "anders"), "oud": oud, "nieuw": nieuw, "eenheid": str(eenheid or "W")[:8], "wie": wie, "t": int(now)})

    # ---- storage
    def to_dict(self) -> dict[str, Any]:
        return {k: getattr(self, k) for k in ("id", "t", "stand", "gevraagd", "verteld", "naar", "wijz")}

    def sleutel(self) -> tuple[Any, ...]:
        """What makes a new write worthwhile; not every new value of something that keeps writing."""
        return (self.id, self.stand, self.gevraagd, tuple(self.verteld), tuple(self.naar), tuple(w["unit"] for w in self.wijz))

    @classmethod
    def from_dict(cls, d: Any) -> "Vraag | None":
        if not isinstance(d, dict) or not _ID.match(str(d.get("id"))) or d.get("stand") not in STANDEN or not isinstance(d.get("t"), (int, float)):
            return None
        v = cls(d["t"], [x for x in d.get("naar") or [] if isinstance(x, str)][:16])
        v.id, v.stand, v.gevraagd = d["id"], d["stand"], d.get("gevraagd") is True
        v.verteld = [x for x in ("stop", "vraag") if x in (d.get("verteld") or [])]
        for w in d.get("wijz") or []:
            if isinstance(w, dict) and isinstance(w.get("unit"), str) and isinstance(w.get("t"), (int, float)):
                v.wijz.append({"unit": w["unit"], "entiteit": str(w.get("entiteit") or ""), "soort": str(w.get("soort") or "anders"), "oud": w.get("oud"), "nieuw": w.get("nieuw"), "eenheid": str(w.get("eenheid") or "W")[:8],
                               "wie": w["wie"] if w.get("wie") in ("gebruiker", "automatisering") else "", "t": int(w["t"])})
        return v


# ---- the words
def klok(lg: str, ts: float, now: float, tz: str) -> dict[str, str]:
    z = tijd.zone(tz)
    d, n = datetime.fromtimestamp(float(ts), z), datetime.fromtimestamp(float(now), z)
    return {"t": f"{d:%H:%M}", "d": "" if d.date() == n.date() else f"{d:%d.%m.}" if lg == "de" else f"{d:%d-%m}"}


def _namen(t: dict[str, Any], units: list[str], namen: dict[str, str]) -> str:
    n = [str(namen.get(u) or u) for u in units]
    return n[0] if len(n) == 1 else ", ".join(n[:-1]) + t["en"] + n[-1]


def _wat(lg: str, wijz: list[dict[str, Any]], namen: dict[str, str], now: float, tz: str, kort: bool) -> list[str]:
    """What changed, a sentence per battery; batteries with the same change in the same minute share one. ``kort``: only where it ended (the question)."""
    t, groepen = TXT[lg], {}
    for w in wijz:
        k = klok(lg, w["t"], now, tz)
        om = (t["op"] if k["d"] else t["om"]).format(**k)
        s, wie = w["soort"], "" if kort else w["wie"]
        if s == "actie":
            a, b, e = t["actie"].get(w["oud"]), t["actie"].get(w["nieuw"]), ""
        else:
            a, b, e = _getal(w["oud"]), _getal(w["nieuw"]), w["eenheid"]
            if lg in ("nl", "de"):
                a, b = (x.replace(".", ",") if x else x for x in (a, b))
        if b is None or s not in (*t["naam"], "actie"):
            s, a, b, e = "anders", None, None, ""
        g = groepen.setdefault((om, s, b, e, wie), {"units": [], "a": set()})
        g["units"].append(w["unit"])
        g["a"].add(a)
    uit = []
    for (om, s, b, e, wie), g in groepen.items():
        a = next(iter(g["a"])) if len(g["a"]) == 1 and not kort else None
        a = None if a == b else a
        vorm = "x" if s == "anders" else ("a" if s == "actie" else "w") + ("2" if a is not None else "1")
        uit.append(t[vorm].format(om=om, n=t["naam"].get(s, ""), x=_namen(t, g["units"], namen), wie=t["wie"][wie], a=a, b=b, e=e, **{"is": t["is"][len(g["units"]) > 1]}))
    return uit


def tekst(lg: str, fase: str, v: Vraag, info: dict[str, Any]) -> tuple[str, str]:
    """Title and text of ``fase``: "stop" (Pro stepped out), "vraag" (may I steer again?) or "weer" (Pro steers again). ``info``: ``now``, ``tz``, ``namen`` (unit -> name), ``staat`` (unit -> the forced
    charge or discharge it still stands on), ``begint`` (when Pro begins by itself, or None) and ``stil`` (False: Pro does not know that it was quiet for 10 minutes, right after a restart)."""
    t, now, tz, namen = TXT[lg], info["now"], info["tz"], info.get("namen") or {}
    if fase == "weer":
        return t["weer_t"], t["weer"].format(t=klok(lg, now, now, tz)["t"])
    if fase == "stop":
        return t["stop_t"], " ".join([*_wat(lg, v.wijz, namen, now, tz, False), t["stop"]])
    staat = {u: a for u, a in (info.get("staat") or {}).items() if a in ("charge", "discharge")}
    alleen = len(v.wijz) == 1 and set(staat) <= {v.wijz[0]["unit"]}
    uit = _wat(lg, v.wijz, namen, now, tz, True) + [t[a].format(x=t["bat"] if alleen else namen.get(u) or u) for u, a in sorted(staat.items())]
    if info.get("stil", True):
        uit.append(t["stil"])
    if info.get("begint"):
        uit.append(t["begint"].format(t=klok(lg, info["begint"], now, tz)["t"]))
    return t["vraag_t"], " ".join(uit)


def acties(lg: str, v: Vraag) -> list[dict[str, str]]:
    """The two buttons of the question on the phone."""
    return [{"action": CODE[k] + v.id, "title": KNOPPEN[lg][i]} for i, k in enumerate(("ja", "nee"))]


def beeld(fase: str, v: Vraag, info: dict[str, Any]) -> dict[str, Any]:
    """The same for the overview, in every language. The words of the buttons only with the question."""
    uit = {lg: tekst(lg, fase, v, info) for lg in LANGS}
    return {"id": v.id, "fase": fase, "titel": {lg: x[0] for lg, x in uit.items()}, "tekst": {lg: x[1] for lg, x in uit.items()}, "knoppen": {lg: list(KNOPPEN[lg]) for lg in LANGS} if fase == "vraag" else None}
