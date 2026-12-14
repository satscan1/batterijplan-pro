"""A quiet guard per phase of the grid connection (no Home Assistant imports): on no phase do the batteries Pro steers ask more than the main fuse leaves free.

Per control step: room on a phase = fuse (A) x 230 V minus what runs on that phase without the batteries (charging), or plus it (discharging). The units on that phase share that room; their upper
limits are lowered beforehand, so the regulator and the spread work with the lower limits and nothing counts on against them. A unit whose phase is not known counts as being on the busiest phase.
The phase power has a sign (+ import, - feed-in). Without a usable measurement of a phase nothing is limited there. This is a software guard that reacts after some seconds; it replaces no fuse.
The main fuse is what the user chose in the settings (lists per number of phases, or an own value of 6-250 A). Nothing chosen: the value in Pro's own storage (read only), else 25 A.
A higher value than that counts only after the user confirmed being responsible for a safe installation; a lower one counts at once.
"""
from __future__ import annotations

import math
import re
from typing import Any, Callable

VOLT = 230.0
ZEKERING_A = 25.0
VAST_S = 10.0  # the heaviest load seen in the last seconds counts: the meter and the battery are not measured at the same moment
FASEN = ["weet_niet", "1", "3"]  # "weet_niet": Pro looks at the meter itself
NIET, EIGEN = "niet_gekozen", "eigen"
AMPS = {"1": (25, 35, 40, 50, 63), "3": (16, 20, 25, 35, 40, 63)}
AMPS_MIN, AMPS_MAX = 6, 250
KEUZES = [NIET, *(str(a) for a in sorted({*AMPS["1"], *AMPS["3"]})), EIGEN]
NU_S = 60.0  # an intervention older than this is not "now" any more
DREIGT = 0.95  # a phase above this share of the fuse threatens to overload: the batteries on that phase relieve it
UNIT_FASE = ["weet_niet", "1", "2", "3"]  # the choice per battery


# the power per phase, signed: how the entity id, the name or the unique id of a meter writes it (after lower case, spaces and hyphens as "_")
_FASE_NAAM = tuple(re.compile(p) for p in (
    r"(?:^|_)(?:power|vermogen|leistung)_(?:phase|fase)_?l?([123])(?:_w)?$",
    r"(?:^|_)(?:active_power|power|vermogen|leistung)_l([123])(?:_w)?$",
    r"(?:^|_)(?:phase|fase)_?l?([123])_(?:active_power|power|vermogen|wirkleistung|leistung)$"))
# one direction only, or another quantity than the power now: never a phase sensor to guard with
_FASE_NIET = re.compile(r"consum|produc|deliver|return|import|export|verbruik|levering|opwek|bezug|einspeis|positive|negative|apparent|reactive|schijn|blind|schein|factor|average|gemiddeld|peak|piek|max|min|total|totaal")
_FASE_ENTITY = re.compile(r"_(?:power|vermogen|leistung)_(?:phase|fase)_?([123])$|_active_power_l([123])(?:_w)?$")  # by the entity id alone (also without a device class)


def fase_van(entity_id: str, namen: tuple[str | None, ...], device_class: str | None, eenheid: str | None) -> int | None:
    """Which phase (1, 2, 3) is this sensor the power of, or None. ``namen``: original name, translation key, unique id: what the integration calls it, also when the user renamed the entity id.
    Those only count for a sensor of the device class power in W or kW; the entity id alone counts as it always did."""
    if not entity_id.startswith("sensor.") or (eenheid and eenheid not in ("W", "kW")):
        return None
    m = _FASE_ENTITY.search(entity_id)
    if m:
        return int(m.group(1) or m.group(2))
    if device_class != "power":
        return None
    for naam in (*namen, entity_id.split(".", 1)[1]):
        s = re.sub(r"[\s\-]+", "_", str(naam or "").strip().lower())
        if not s or _FASE_NIET.search(s):
            continue
        for r in _FASE_NAAM:
            m = r.search(s)
            if m:
                return int(m.group(1))
    return None


def gevonden_fasen(sensoren: dict[int, str]) -> str | None:
    """Power per phase 1, 2 and 3 on the grid meter: "3"; only phase 1: "1"; else unknown."""
    gevonden = set(sensoren)
    return "3" if gevonden == {1, 2, 3} else "1" if gevonden == {1} else None


def fasen(pro: dict[str, Any], sensoren: dict[int, str]) -> str | None:
    """The number of phases Pro goes by: the choice of the user, else what the meter shows."""
    keuze = str(pro.get("aansluiting_fasen") or "weet_niet")
    return keuze if keuze in ("1", "3") else gevonden_fasen(sensoren)


def keuzes(aantal: str | None, huidig: str | None = None) -> list[str]:
    """The options of the fuse select: the list of the number of phases (unknown: both); the current choice never disappears."""
    if aantal not in AMPS:
        return list(KEUZES)
    lijst = [NIET, *(str(a) for a in AMPS[aantal]), EIGEN]
    return [k for k in KEUZES if k in lijst or k == huidig]


def zekering(pro: dict[str, Any], opgeslagen: float) -> tuple[float, str, float | None]:
    """(amps that count, "gekozen" | "niet_gekozen", a chosen higher value that still waits for the confirmation)."""
    keuze = str(pro.get("hoofdzekering") or NIET)
    try:
        a = float(pro.get("hoofdzekering_eigen") if keuze == EIGEN else keuze)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return opgeslagen, NIET, None
    if not (math.isfinite(a) and AMPS_MIN <= a <= AMPS_MAX):
        return opgeslagen, NIET, None
    if a > opgeslagen and not pro.get("zekering_bevestigd"):
        return opgeslagen, NIET, a
    return a, "gekozen", None


class Fasegrens:
    def __init__(self, zekering_a: float = ZEKERING_A, sensoren: dict[int, str] | None = None) -> None:
        self.zekering_a = self.opgeslagen_a = zekering_a
        self.bron, self.wacht_a, self.keuze_fasen = NIET, None, "weet_niet"
        self.ingreep: tuple[float, list[int]] | None = None  # (when, on which phases) the guard lowers a limit now
        self.laatste: tuple[float, list[int]] | None = None
        self.fase: dict[str, int] = {}  # the phase per unit that counts now (``instellen``): chosen or found by the test, nothing else
        self.test: dict[str, dict[str, Any]] = {}  # what the test found (fasetest.py; kept by Pro)
        self.handmatig: dict[str, int] = {}
        self.ontlast_w: dict[str, float] = {}  # per unit that relieves its phase now: W asked (+ charge, - discharge, 0 stop)
        self.ontlast: list[dict[str, Any]] = []  # per phase that threatens to overload now
        self.sensoren = dict(sensoren or {})
        self._last: dict[tuple[str, int], list[tuple[float, float]]] = {}

    @classmethod
    def from_dict(cls, d: dict[str, Any] | None, gevonden: dict[int, str] | None = None) -> "Fasegrens":
        """``d``: the stored values (all optional): ``zekering_a``, ``sensoren`` ({"1": entity, ...}). ``gevonden``: the phase sensors found beside the grid meter."""
        d = d if isinstance(d, dict) else {}
        try:
            a = float(d.get("zekering_a") or ZEKERING_A)
        except (TypeError, ValueError):
            a = ZEKERING_A
        sens = {int(k): str(v) for k, v in (d.get("sensoren") or {}).items() if str(k) in ("1", "2", "3") and v}
        return cls(a if math.isfinite(a) and a > 0 else ZEKERING_A, sens or gevonden)

    def instellen(self, pro: dict[str, Any]) -> None:
        """The choices of the user (live: every control step and every view)."""
        self.zekering_a, self.bron, self.wacht_a = zekering(pro, self.opgeslagen_a)
        keuze = str(pro.get("aansluiting_fasen") or "weet_niet")
        self.keuze_fasen = keuze if keuze in FASEN else "weet_niet"
        self.handmatig = {k[5:].upper(): int(v) for k, v in pro.items() if k.startswith("fase_mt") and str(v) in ("1", "2", "3")}
        self.fase = {**{k: v["fase"] for k, v in self.test.items()}, **self.handmatig}  # the user's own choice always wins

    def herkomst(self, unit: str) -> tuple[int | None, str]:
        """(phase of the unit, where from: "gekozen" | "test" | "ingesteld" (one-phase connection) | "")."""
        if self.keuze_fasen == "1":
            return 1, "ingesteld"
        for bron, d in (("gekozen", self.handmatig), ("test", {k: v["fase"] for k, v in self.test.items()})):
            if unit in d:
                return d[unit], bron
        return None, ""

    def meet(self) -> bool:
        """Is there a measurement to guard with? Phase sensors, or one phase chosen (then the grid meter is that phase)."""
        return bool(self.sensoren) or self.keuze_fasen == "1"

    def overzicht(self, now: float, lang: str = "nl") -> dict[str, Any]:
        """For the read-only sensor: phases and fuse Pro uses, and whether the guard holds back now."""
        i = {"nl": 0, "en": 1, "de": 2}.get(lang, 1)
        aantal = self.keuze_fasen if self.keuze_fasen in ("1", "3") else gevonden_fasen(self.sensoren)
        naam = {"1": ("1 fase", "1 phase", "1 Phase"), "3": ("3 fasen", "3 phases", "3 Phasen"), None: ("fasen onbekend", "phases unknown", "Phasen unbekannt")}[aantal][i]
        tekst = f"{naam} · {self.zekering_a:g} A"
        if self.wacht_a is not None:
            tekst += (" ({0:g} A wacht op je bevestiging)", " ({0:g} A waits for your confirmation)", " ({0:g} A wartet auf deine Bestätigung)")[i].format(self.wacht_a)
        elif self.bron == NIET:
            tekst += (" (niet gekozen)", " (not chosen)", " (nicht gewählt)")[i]
        actief = self.ingreep if self.ingreep is not None and now - self.ingreep[0] <= NU_S else None
        if not self.meet():
            tekst += (" · geen meting per fase: bewaakt niet", " · no reading per phase: not guarding", " · keine Messung je Phase: keine Überwachung")[i]
        elif actief:
            nrs = ", ".join(str(p) for p in actief[1])
            tekst += (" · houdt nu in op fase {}", " · holding back on phase {} now", " · begrenzt jetzt auf Phase {}")[i].format(nrs)
        return {"ontlast": list(self.ontlast), "state": tekst, "zekering_a": self.zekering_a, "fasen": aantal, "gekozen": self.bron == "gekozen", "meting": self.meet(), "houdt_in": bool(actief),
                "laatste_ingreep": None if self.laatste is None else {"tijd": self.laatste[0], "fasen": self.laatste[1]}}

    def metingen(self, state: Callable[[str], str | None], attrs: Callable[[str], dict[str, Any]] | None = None) -> dict[int, float]:
        """The power per phase in W now (only the phases with a usable value)."""
        net: dict[int, float] = {}
        for p, eid in self.sensoren.items():
            try:
                v = float(state(eid))  # type: ignore[arg-type]
            except (TypeError, ValueError):
                continue
            if attrs is not None and str((attrs(eid) or {}).get("unit_of_measurement")) == "kW":
                v *= 1000.0
            if math.isfinite(v):
                net[p] = v
        return net

    def _ontlasten(self, now: float, p: int, groep: list[tuple[str, float, float, float | None]], hoog: float, laag: float, kan: dict[str, tuple[bool, bool]]) -> None:
        """Active relief of phase ``p``, whose load without its batteries lies between ``laag`` and ``hoog``: too much from the grid: stop charging and discharge as much as needed;
        too much to the grid: stop discharging and charge as much as needed. Within the powers and the charge limits (``kan``: may charge, may discharge) of the batteries on it."""
        drempel = self.zekering_a * VOLT * DREIGT
        if hoog > drempel:
            nodig, richting, idx = hoog - drempel, -1.0, 1
        elif laag < -drempel:
            nodig, richting, idx = -drempel - laag, 1.0, 0
        else:
            return
        doet = [u for u in groep if kan.get(u[0], (False, False))[idx]]
        som = sum(u[2 if idx == 1 else 1] for u in doet)
        for key, mc, md, _w in groep:
            maxi = md if idx == 1 else mc
            self.ontlast_w[key] = richting * min(maxi, nodig * maxi / som) if som > 0 and any(u[0] == key for u in doet) else 0.0
        self.ontlast.append({"fase": p, "soort": "gestopt" if not som else "ontlaadt" if richting < 0 else "laadt", "eenheden": [u[0] for u in (doet or groep)]})
        fasen = sorted({p, *(x["fase"] for x in self.ontlast)})
        self.ingreep = (now, fasen)
        if self.laatste is None or self.laatste[1] != fasen or now - self.laatste[0] > NU_S:
            self.laatste = (float(int(now // 60) * 60), fasen)  # to the minute: no new record every step

    def _rand(self, now: float, naam: str, p: int, last_w: float) -> tuple[float, float]:
        """(highest, lowest) load seen on phase ``p`` in the last ``VAST_S`` seconds."""
        rij = [x for x in self._last.get((naam, p), []) if 0 <= now - x[0] <= VAST_S] + [(now, last_w)]
        self._last[(naam, p)] = rij
        return max(w for _, w in rij), min(w for _, w in rij)

    def grenzen(self, now: float, state: Callable[[str], str | None], units: list[tuple[str, float, float, float | None]],
                attrs: Callable[[str], dict[str, Any]] | None = None, net_w: float | None = None, kan: dict[str, tuple[bool, bool]] | None = None) -> dict[str, tuple[float, float]]:
        """``units``: (key, highest charge W, highest discharge W, measured W: + charging) of the units Pro steers. Returns per limited unit its (charge, discharge) limit in W.
        ``attrs``: for a phase sensor in kW. ``net_w``: the grid power, used as phase 1 when the user chose one phase and there are no phase sensors."""
        self.ontlast_w, self.ontlast = {}, []
        net = self.metingen(state, attrs)
        if not self.sensoren and self.keuze_fasen == "1" and net_w is not None and math.isfinite(net_w):
            net[1] = float(net_w)
        geraakt: set[int] = set()
        if not net or not units:
            return {}
        grens = self.zekering_a * VOLT
        bekend: dict[int, list[tuple[str, float, float, float | None]]] = {}
        onbekend: list[tuple[str, float, float, float | None]] = []
        for u in units:
            p = 1 if self.keuze_fasen == "1" else self.fase.get(u[0])
            if p is None:
                onbekend.append(u)
            else:
                bekend.setdefault(p, []).append(u)
        out: dict[str, tuple[float, float]] = {}

        def verdeel(groep: list[tuple[str, float, float, float | None]], laden: float, ontladen: float, pl: int, po: int) -> None:
            tc, td = sum(u[1] for u in groep), sum(u[2] for u in groep)
            for key, mc, md, _w in groep:
                out[key] = (min(mc, max(laden, 0.0) * mc / tc) if tc > 0 else 0.0, min(md, max(ontladen, 0.0) * md / td) if td > 0 else 0.0)
                if out[key][0] < mc - 1.0:
                    geraakt.add(pl)
                if out[key][1] < md - 1.0:
                    geraakt.add(po)

        eigen = {p: sum(float(u[3] or 0.0) for u in groep) for p, groep in bekend.items()}
        for p, groep in bekend.items():
            if p in net:
                hoog, laag = self._rand(now, "b", p, net[p] - eigen[p])
                verdeel(groep, grens - hoog, grens + laag, p, p)
                self._ontlasten(now, p, groep, hoog, laag, kan or {})
        if onbekend:
            som = sum(float(u[3] or 0.0) for u in onbekend)
            randen = {p: self._rand(now, "o", p, w - eigen.get(p, 0.0) - som) for p, w in net.items()}
            zwaar, licht = max(randen, key=lambda p: randen[p][0]), min(randen, key=lambda p: randen[p][1])
            verdeel(onbekend, grens - randen[zwaar][0], grens + randen[licht][1], zwaar, licht)
        if geraakt:  # one intervention lasts until the guard was quiet for NU_S: the sensor does not flap around the limit
            loopt = self.ingreep is not None and 0 <= now - self.ingreep[0] <= NU_S
            self.ingreep = (now, sorted(geraakt | set(self.ingreep[1] if loopt else ())))
            if not loopt or self.laatste is None or self.laatste[1] != self.ingreep[1]:
                self.laatste = (float(int(now // 60) * 60), self.ingreep[1])
        return out
