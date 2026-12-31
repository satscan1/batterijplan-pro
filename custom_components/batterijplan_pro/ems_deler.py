"""The part that reads Pro and keeps the shared values of the screens up to date. What they are and how they are worked out: ``ems_delen.py``; the words of the open messages:
``ems_meldtekst.py``. Everything is calculated in the ten second tick (``tik``), never in the control step that runs with every reading of the grid meter; ``secties`` only hands out what is ready.

Pro reads nothing from here: these values are only shared (``ems_koppeling.eigen_waarde`` keeps them out of its sources), and nothing can be asked of Pro through them."""
from __future__ import annotations

import logging
import time
from datetime import datetime
from typing import Any, Callable

from homeassistant.util import dt as dt_util

from . import contract, ems_delen, ems_koppeling, ems_meldtekst, ems_poort, ems_rapport, profiel_tabel, tijd, zonwacht
from .const import VERSION

_LOGGER = logging.getLogger(__name__)
REST_S = 59.0  # the time remaining: at most once a minute, unless charging / discharging / resting changes
SNEL_S = 29.0  # every 30 seconds, looked at every ten
OPNIEUW_S = 60.0  # a value that could not be made is tried again after a minute
BEWAAR_S = 900.0
NA_START_S = 300.0  # so long after a start the kept report, capacity and advice stay while the new one still misses something they had
VERZAMELT = ("geschiedenis", "huis_dagen")  # empty in the first half hour of a new installation because nothing was measured yet: that is no fault, so the line EMS-koppeling does not turn orange for it

Uitslag = "tuple[Any, dict[str, Any], list[tuple[str, str, bool]]] | str | None"  # (value, own extensions, sources) | the reason there is no value | None = leave it as it is


class Deler:
    def __init__(self, coord: Any) -> None:
        self.c = coord
        self.e = {k: ems_koppeling.Eenheid(k, d, d.get("reken")) for k, d in ems_delen.DEFS.items()}
        self.bat: dict[str, ems_koppeling.Eenheid] = {}  # ``soc_mt1``, ``vermogen_mt1`` ...
        self.teller, self.open = ems_delen.Volgteller(), ems_delen.Openstaand()
        self.info: dict[str, dict[str, Any]] = {}  # per open message what is known about it (kept while it is open)
        self._ts: dict[str, float] = {}  # per value when it was made the last time
        self._poging: dict[str, float] = {}
        self._bron: dict[str, list[dict[str, Any]]] = {}
        self._klaar: dict[str, dict[str, Any]] = {}  # the sections as they are handed out, made again only when the value changed
        self._snel_at = self._bewaard = 0.0
        self._lv: tuple[float, dict[str, Any]] = (-1.0, {})  # the window Live of the last look
        self._gezien: tuple[Any, ...] = ()
        self._had: dict[str, set[str]] = {}  # per value what was there when it was made last
        self._begin: float | None = None  # the first look after a start
        self._ideaal: tuple[Any, ...] = ()  # what the advised capacity was made from
        self._vak = -1  # the five minutes in which everything was made the last time: what is shared again is made again first
        self._kleur: dict[str, str] = {}  # per part of the check the colour Pro saw last
        self._sinds: dict[str, str] = {}  # per part the time Pro itself saw it turn orange or red (not known right after a start)
        self._controle: Any = None  # the rows the shared check was made from
        self._over: set[str] = set()  # the values this house does not have (no solar sensor, no forecast): not shared, and no fault

    # ---- storage
    def bewaar(self) -> dict[str, Any]:
        return {"waarden": {k: e.to_dict() for k, e in (*self.e.items(), *self.bat.items())}, "volgteller": self.teller.to_dict(), "open": self.open.to_dict()}

    def herstel(self, d: Any, nu: str) -> None:
        """After a start: what was kept is passed on at once (event "herstel", health "overgeslagen")."""
        d = d if isinstance(d, dict) else {}
        w = d.get("waarden") if isinstance(d.get("waarden"), dict) else {}
        for b in self.c.profiel_batterijen():
            for wat in ems_delen.PER_BATTERIJ:
                self._bat(wat, b)
        for k, e in (*self.e.items(), *self.bat.items()):
            e.herstel(w.get(k) if isinstance(w.get(k), dict) else None, nu)
        self.teller.herstel(d.get("volgteller"))
        self.open.herstel(d.get("open"))

    # ---- the values
    def _bat(self, wat: str, b: str) -> ems_koppeling.Eenheid:
        k = f"{wat}_{b}"
        if k not in self.bat:
            d = ems_delen.bat_def(wat, b)
            self.bat[k] = ems_koppeling.Eenheid(k, d, d["reken"])
        return self.bat[k]

    def tik(self, now: float) -> None:
        """Every ten seconds, after the measurement and before the control step."""
        eng = self.c.engine
        if eng is None or not self.c.ems_aan:
            return
        zone = tijd.zone(eng.tz)
        lokaal = datetime.fromtimestamp(now, zone)
        dag = lokaal.date().isoformat()
        begin = lokaal.replace(hour=0, minute=0, second=0, microsecond=0).timestamp()
        it = eng.intent
        stuurt = bool(self.c._steering and not self.c._away and it is not None and any(u.controlled for u in it.units))
        self.teller.stap(now, dag, begin, stuurt, eng.volgt_episodes(now) if stuurt else ())
        vak = ems_poort.vak(now)
        vers, self._vak = vak != self._vak, vak
        if vers or not 0 <= now - self._snel_at < SNEL_S:
            self._snel_at = now
            for k, f in (("zon_vermogen", self._zon), ("huis_vermogen", self._huis), ("net_vermogen", self._net), ("stroomverdeling", self._stroom)):
                self._maak(k, self.e[k], now, lambda f=f: f(eng, now))
            for u in getattr(eng.adapter, "units", ()):
                b = u.key.lower()
                if b in self.c.profiel_batterijen():
                    for wat in ems_delen.PER_BATTERIJ:
                        self._maak(f"{wat}_{b}", self._bat(wat, b), now, lambda wat=wat, u=u: self._batterij(eng, u, wat))
        self._resttijd_tik(eng, now)
        gezien = (vak, eng.plan_meta.get("berekend"), eng.last_settled_end(), eng.herstel_nr)  # filled from the history: shared at once
        nieuw, self._gezien = gezien != self._gezien, gezien
        traag: tuple[tuple[str, Callable[[], Any]], ...] = (
            ("geschiedenis", lambda: self._geschiedenis(eng, now, zone)), ("nog_te_besparen", lambda: self._nog(eng, zone)), ("sturing", lambda: self._sturing(eng, dag)),
            ("huis_dagen", lambda: self._dagen(eng, dag)), ("zon_voorspelling", lambda: self._voorspelling(eng, now, zone)))
        for k, f in traag:
            if nieuw or (self.e[k].status != "gezond" and k not in self._over and now - self._poging.get(k, 0.0) >= OPNIEUW_S):
                self._maak(k, self.e[k], now, f)
        self._controle_tik(eng, now)
        self._begin = now if self._begin is None else self._begin
        cap = self._scherm("total").get("capaciteit") or {}
        ideaal = (cap.get("status"), cap.get("optimaal"), cap.get("dagen"))
        anders, self._ideaal = ideaal != self._ideaal, ideaal  # another advice, or over another number of days: shared at once
        for k, f in (("rapport", lambda: self._rapport(eng, zone)), ("capaciteit_behoefte", self._capaciteit), ("advies", self._advies)):
            er = self._er_is(k)
            if vers:
                self._had[k] = set()
            if vers or er - self._had[k] or (anders and k == "capaciteit_behoefte") or (self.e[k].status != "gezond" and now - self._poging.get(k, 0.0) >= OPNIEUW_S):  # made again as soon as something is there that was missing
                self._had[k] = er
                self._maak(k, self.e[k], now, lambda k=k, f=f: self._na_start(k, now, f()))
        if not 0 <= now - self._bewaard < BEWAAR_S:
            self._bewaard = now
            self.c._ems_save()

    def _maak(self, k: str, e: ems_koppeling.Eenheid, now: float, f: Callable[[], Any]) -> None:
        stamp, t0 = dt_util.now().isoformat(), time.monotonic()
        self._poging[k] = now
        try:
            res = f()
        except Exception as err:  # noqa: BLE001 - a fault in Pro keeps the last value
            if e.status != "gefaald":
                _LOGGER.exception("Batterijplan Pro: shared datum %s failed", k)
            e.faal(f"berekening mislukt: {type(err).__name__}", stamp)
            self._klaar.pop(k, None)
            return
        if res is None:
            return
        self._klaar.pop(k, None)
        if res == "":  # this house does not have it
            self._over.add(k)
            return
        self._over.discard(k)
        if isinstance(res, str):
            e.blokkeer(res, stamp)
            return
        waarde, extra, bron = res
        self._bron[k] = contract.bronnen([x for x in bron if x[0] and self.c.hass.states.get(x[0]) is not None])
        e.update(waarde, extra, self.c._cu_bron_tot([x["id"] for x in self._bron[k]]) if self._bron[k] else stamp, stamp, time.monotonic() - t0)
        self._ts[k] = now

    @staticmethod
    def _meting(eng: Any, *soorten: str) -> list[tuple[str, str, bool]]:
        uit = []
        for s in soorten:
            if eng.sources.has(s):
                r = eng.sources.read(s)
                uit.append((r.entiteit, "canoniek" if r.herkomst == "ems" else "hardware", s == "net"))
        return uit

    def _vers(self, eng: Any, now: float) -> dict[str, Any] | None:
        li = eng.last_in or {}
        return li if li and 0 <= now - float(li.get("ts") or 0) <= 60 else None

    def _zon(self, eng: Any, now: float) -> Any:
        if not eng.sources.has("zon"):
            return ""
        li, stand = self._vers(eng, now), eng.sources.zon.stand
        if stand is not None and stand[1] == zonwacht.VAST:
            return None  # the last value is held for a moment (at most five minutes): it is not measured, so it is not shared as new
        if li is None or li.get("sol") is None or stand is None or stand[1] not in (zonwacht.ECHT, zonwacht.NACHT):
            return "zonmeting geeft geen waarde"
        return round(max(float(li["sol"]), 0.0)), {}, self._meting(eng, "zon")

    def _net(self, eng: Any, now: float) -> Any:
        li = self._vers(eng, now)
        if li is None or li.get("net") is None:
            return "netmeting geeft geen waarde"
        return round(float(li["net"])), {}, self._meting(eng, "net")

    def _huis(self, eng: Any, now: float) -> Any:
        li = self._vers(eng, now)
        if li is None or li.get("net") is None:
            return "netmeting geeft geen waarde"
        if eng.sources.has("zon"):
            stand = eng.sources.zon.stand
            if stand is not None and stand[1] == zonwacht.VAST:
                return None
            if stand is None or stand[1] not in (zonwacht.ECHT, zonwacht.NACHT):
                return "zonmeting geeft geen waarde"
        if li.get("ev_onbekend"):
            return "vermogen van de auto onbekend"  # the house without the car cannot be told
        if li.get("use_stroom") is None:
            return "batterij onbekend"
        return round(float(li["use_stroom"])), {}, [*self._meting(eng, "net", "zon", "laadpaal"), *((u.power, "hardware", True) for u in getattr(eng.adapter, "units", ()) if u.power)]

    def _live(self, eng: Any, now: float) -> dict[str, Any] | None:
        """The window Live of this moment, worked out once per look; None without a fresh measurement."""
        if self._vers(eng, now) is None:
            return None
        if self._lv[0] != now:
            self._lv = (now, eng.live_view(now))
        return self._lv[1]

    def _stroom(self, eng: Any, now: float) -> Any:
        li = self._vers(eng, now)
        if li is None or li.get("net") is None:
            return "netmeting geeft geen waarde"
        if eng.sources.has("zon"):
            stand = eng.sources.zon.stand
            if stand is not None and stand[1] == zonwacht.VAST:
                return None
            if li.get("sol") is None or stand is None or stand[1] not in (zonwacht.ECHT, zonwacht.NACHT):
                return "zonmeting geeft geen waarde"
        lv = self._live(eng, now) or {}
        stroom = lv.get("stroom")  # exactly what the window Live draws: nothing is worked out again here
        if not stroom or lv.get("batterij_w") is None or lv.get("huis_w") is None:
            return "batterij onbekend"
        watt = {k: None if lv.get(k) is None else round(float(lv[k])) for k in ("zon_w", "huis_w", "net_w", "batterij_w")}
        auto = lv.get("ev_w")  # None = not known (or no car): empty, never 0
        return watt["huis_w"], {**stroom, **watt, "auto_w": None if auto is None else round(float(auto))}, [*self._meting(eng, "net", "zon", "laadpaal"), *((u.power, "hardware", True) for u in getattr(eng.adapter, "units", ()) if u.power)]

    def _resttijd_tik(self, eng: Any, now: float) -> None:
        e = self.e["resttijd"]
        try:
            soort = (((self._live(eng, now) or {}).get("rest")) or {}).get("soort")
        except Exception:  # noqa: BLE001 - ``_maak`` below meets the same fault and writes it down
            soort = "fout"
        anders = e.status == "gezond" if soort is None else soort != e.waarde or e.status != "gezond"
        if anders or not 0 <= now - self._poging.get("resttijd", -REST_S) < REST_S:
            self._maak("resttijd", e, now, lambda: self._resttijd(eng, now))

    def _resttijd(self, eng: Any, now: float) -> Any:
        rest = (self._live(eng, now) or {}).get("rest")
        if not rest:
            return "batterij geeft geen waarde"
        return rest["soort"], {"min": rest.get("min"), "kwh": rest.get("kwh")}, [(x, "hardware", True) for u in getattr(eng.adapter, "units", ()) for x in (u.power, u.soc) if x]

    def _batterij(self, eng: Any, u: Any, wat: str) -> Any:
        ru = next((x for x in (eng.reading.units if eng.reading is not None else []) if x.key == u.key), None)
        v = None if ru is None else ru.soc if wat == "soc" else ru.power_w
        if v is None:
            return "batterij geeft geen waarde"
        b = u.key.lower()
        prof = self.c._ems_prof.get(b)
        if prof is not None and prof.extra.get("apparaat_id"):  # the same as in the profile of this battery
            wie = {x: prof.extra.get(x) for x in ("apparaat_id", "profiel")}
        else:
            p, f = self.c._profiel_van(eng, u)
            rij = profiel_tabel.rij(getattr(p, "key", None))
            wie = {"apparaat_id": self.c._unit_device(u, f) or ems_delen.GEEN, "profiel": rij.id if rij else "onbekend"}
        nu_kwh = ru.usable_now_kwh
        st = self.c.hass.states.get(u.soc if wat == "soc" else u.power)
        gemeten = getattr(st, "last_reported", None) or getattr(st, "last_updated", None)  # when the battery itself last reported this figure
        return (round(float(v), 1) if wat == "soc" else round(float(v)), {**wie, "lading_kwh": None if nu_kwh is None else round(float(nu_kwh), 2), "gemeten_op": None if gemeten is None else gemeten.astimezone(dt_util.now().tzinfo).isoformat()},
                [(u.soc if wat == "soc" else u.power, "hardware", True), (u.power if wat == "soc" else u.soc, "hardware", False)])

    def _bronnen(self) -> list[tuple[str, str, bool]]:
        return [(b["id"], b["soort"], b["verplicht"]) for b in self.c._ems_sources()]

    def _geschiedenis(self, eng: Any, now: float, zone: Any) -> Any:
        sp, prijs = eng.spec, self._prijs_weg(eng)
        rijen = [r for d in sorted(eng.shadow.days)[-3:] for r in eng.shadow.days[d]]
        lijst = ems_delen.geschiedenis(now, eng.past_view(now), rijen, dict(eng._lvl), [] if prijs else eng.past_prices(now), eng.past_solar(now), eng.sources.has("zon"),
                                       sp.low if sp is not None else None, sp.usable if sp is not None else None, eng.floor_kwh(), ems_delen.tekst_tijd(zone))
        stand = lijst[-1]["stand"]
        if stand is None:  # one quarter that is not known leaves only that quarter empty: the value stays the last known action
            q0, e = int(now // ems_delen.KWARTIER) * ems_delen.KWARTIER, self.e["geschiedenis"]
            # two quarters in a row that Pro ran in completely (so not those of a restart) and that are both empty: nothing is measured any more
            niets = self._begin is not None and q0 - 2 * ems_delen.KWARTIER >= self._begin and lijst[-2]["stand"] is None
            stand = next((k["stand"] for k in reversed(lijst) if k["stand"] is not None), e.waarde if e.ooit else None)
            if niets or stand is None:
                return "het laatste hele kwartier is niet gemeten"
        return stand, {"prijsbasis": ems_koppeling.PRIJSBASIS, "kwartieren": lijst}, self._bronnen()

    @staticmethod
    def _prijs_weg(eng: Any) -> str | None:
        """What is missing for an all-in price (never a bare price without saying so)."""
        m = eng.price_model()
        return ems_koppeling.prijs_ontbreekt(m.contract, eng.basis_van_bron(m), m.storage_fee, m.energy_tax, m.vat, m.price_fixed, m.price_day, m.price_night)

    def _nog(self, eng: Any, zone: Any) -> Any:
        """The figure "Nog te besparen tot" of the overview: Pro's plan against Zero on the Meter over the same quarters; 0 while Pro follows it."""
        r, weg = eng.result, self._prijs_weg(eng)
        if weg:
            return "all-in prijs niet te bepalen: " + weg
        if r is None or not r.ok or not r.points or r.vergelijking.get("voordeel") is None:
            return "geen plan: " + str(eng.plan_meta.get("reden") or "nog niet berekend")
        return round(float(r.vergelijking["voordeel"]), 2), {"prijsbasis": ems_koppeling.PRIJSBASIS, "tot": ems_delen.tekst_tijd(zone)(float(r.points[-1]["t"]) + ems_delen.KWARTIER)}, self._bronnen()

    def _sturing(self, eng: Any, dag: str) -> Any:
        from . import report  # noqa: PLC0415 - the words of the causes are those of the report

        dagen, pct = ems_delen.sturing_dagen(self.teller, eng.nomstat.days(ems_delen.DAGEN), dag), self.teller.pct(dag)
        return ems_delen.GEEN if pct is None else pct, {"gelukt_pct": pct, "dagen": dagen, "oorzaken": {c: dict(zip(("nl", "en", "de"), t)) for c, t in report.CAUSE_TXT.items()}}, self._bronnen()

    def _dagen(self, eng: Any, dag: str) -> Any:
        lijst = ems_delen.huis_dagen(eng.shadow.days, dag, eng.sources.has("zon"))
        return "nog geen dag gemeten" if not lijst else (len(lijst), {"dagen": lijst}, self._bronnen())

    def _voorspelling(self, eng: Any, now: float, zone: Any) -> Any:
        if not eng.pv_kw_ruw:
            return "geen voorspelling" if eng.sources.forecast_ids or eng.sources.forecast_energie else ""
        vandaag, extra = ems_delen.zon_voorspelling(eng.pv_kw_ruw, now, zone)
        if not extra["halve_uren"]:
            return "geen voorspelling voor vandaag"
        return ems_delen.GEEN if vandaag is None else vandaag, extra, [(x, "hardware", False) for x in eng.sources.forecast_ids]

    # ---- the check, the report, the capacity and the advice; all from what the screens of Pro show
    def _scherm(self, deel: str) -> dict[str, Any]:
        v = (self.c.data or {}).get(deel)
        return v if isinstance(v, dict) else {}

    @staticmethod
    def _nog_vers(ts: float, now: float) -> bool:
        """Made less than a minute ago, and in these five minutes."""
        return 0 <= now - ts < ems_delen.MELD - 1 and ems_poort.vak(ts) == ems_poort.vak(now)

    def _controle_tik(self, eng: Any, now: float) -> None:
        """Only when the check changed (looked at every ten seconds), and again when the value was not looked at for a minute."""
        rijen = self._scherm("bronnen").get("check")
        if not rijen:
            return
        bats = [u.key.lower() for u in getattr(eng.adapter, "units", ())]
        e, ts = self.e["controle"], self._ts.get("controle")
        if rijen == self._controle and ts is not None and self._nog_vers(ts, now):
            return
        self._controle = rijen
        stamp = dt_util.now().isoformat()
        for x in ems_rapport.controle(rijen, bats, {})[1]:
            oid, kleur = x["id"], x["kleur"]
            if kleur not in ("oranje", "rood"):
                self._sinds.pop(oid, None)
            elif oid in self._kleur and self._kleur[oid] != kleur:  # only a change Pro saw itself
                self._sinds[oid] = stamp
            self._kleur[oid] = kleur

        def maak() -> Any:
            n, onderdelen = ems_rapport.controle(rijen, bats, self._sinds)
            return n, {"onderdelen": onderdelen}, []

        self._maak("controle", e, now, maak)

    def _er_is(self, k: str) -> set[str]:
        """Which parts the value ``k`` is made of are there now. After a start they come one by one (the first control step, the batteries, their temperature), so what was made in the
        first minutes had empty columns until the next quarter. What a house does not have never comes and is not waited for."""
        d = self.c.data or {}
        uitv, tot, plan = self._scherm("uitvoering"), self._scherm("total"), self._scherm("plan")
        cap = tot.get("capaciteit") or {}
        delen: dict[str, Any] = {"total": tot, "capaciteit": cap, "beschikbaar": cap.get("beschikbaar") is not None}
        if k == "rapport":
            nom = self._scherm("nom_leren") or uitv.get("nom_leren") or {}
            delen.update(plan=plan, plan_staat=plan.get("state"), sturing=uitv.get("state"), nom_dagen=uitv.get("nom_dagen"), nom_uren=nom.get("nom_uren"), shadow=(d.get("shadow") or {}).get("state") is not None)
            for u in self._scherm("live").get("eenheden") or []:
                delen.update({f"{x}:{u.get('id')}": u.get(x) is not None and u.get(x) is not False for x in ("soc", "nu_kwh", "actie", "temp_sensor", "temp_c")})
        elif k == "advies":
            adv = plan.get("advies") or {}
            delen = {"leren": plan.get("leren"), "advies": adv, "prijsverschil": (adv.get("prijsverschil") or {}).get("nu") is not None, "betrouwbaarheid": adv.get("betrouwbaarheid") is not None}
        return {x for x, v in delen.items() if v}

    def _na_start(self, k: str, now: float, res: Any) -> Any:
        """After a start the kept value is there at once. A new one with columns that are still empty does not go over it; after ``NA_START_S`` it does, so no old value stays."""
        e = self.e[k]
        if isinstance(res, tuple) and e.gebeurtenis == "herstel" and 0 <= now - (self._begin or 0.0) < NA_START_S and ems_rapport.armer([e.waarde, e.extra], [res[0], res[1]]):
            return None
        return res

    def _rapport(self, eng: Any, zone: Any) -> Any:
        data = self.c.data or {}
        if not data.get("plan") or not data.get("total"):
            return None
        from homeassistant import const  # noqa: PLC0415

        nu = dt_util.now().isoformat()
        meta = {"name": "", "created": nu, "version": VERSION, "tz": str(self.c.hass.config.time_zone), "ha_version": getattr(const, "__version__", ""), "filename": ""}
        return nu, {"versie": VERSION, "delen": ems_rapport.rapport(data, meta)}, self._bronnen()

    def _capaciteit(self) -> Any:
        a = self._scherm("total").get("capaciteit")
        if not a:
            return None
        waarde, extra = ems_rapport.capaciteit(a)
        return ems_delen.GEEN if waarde is None else waarde, extra, self._bronnen()

    def _advies(self) -> Any:
        plan = self._scherm("plan")
        if not plan.get("leren"):
            return None
        n, extra = ems_rapport.advies(plan)
        return n, extra, self._bronnen()

    # ---- the open messages
    def meldingen(self, now: float, aanwezig: dict[str, str], info: dict[str, dict[str, Any]], stil: bool, loopt: bool) -> None:
        """``aanwezig`` and ``info``: ``_meld_present``, the same look the phone gets. ``stil``: the quiet time after a start: nothing new is opened; ``loopt``: the batteries and the meter are there again, so
        Pro can tell that something is over. Before that a message that was open stays."""
        eng = self.c.engine
        if eng is None or not self.c.ems_aan:
            return
        keys = dict(aanwezig)
        if self.c.ander.vraag_fase(now) is not None and not self.c._steering:
            keys["gestopt"] = "gestopt"
        self.info.update({k: v for k, v in info.items() if k in keys})
        anders = self.open.stap(now, keys, not stil, loopt or not stil)
        self.info = {k: v for k, v in self.info.items() if k in keys or k in self.open.open}
        e, ts = self.e["meldingen"], self._ts.get("meldingen")
        lijst = self._lijst(eng)
        if anders or ts is None or not self._nog_vers(ts, now) or e.extra.get("meldingen") != lijst or e.waarde != len(lijst):
            self._maak("meldingen", e, now, lambda: (len(lijst), {"meldingen": lijst}, []))
        if anders:
            self.c._ems_save()

    def _lijst(self, eng: Any) -> list[dict[str, Any]]:
        tt = ems_delen.tekst_tijd(tijd.zone(eng.tz))
        oud = {m["id"]: m for m in self.e["meldingen"].extra.get("meldingen") or [] if isinstance(m, dict)}
        uit = []
        for k, sinds in sorted(self.open.open.items(), key=lambda x: (x[1], x[0])):
            if k not in self.info and k in oud:  # right after a start: as it was
                m = oud[k]
                uit.append(m if "oorzaak" in m else {y: w for x, v in m.items() for y, w in ((x, v), *((("oorzaak", None),) if x == "gevolg" else ()))})  # kept by an older version that had no cause yet
            else:
                uit.append(ems_meldtekst.melding(k, self.info.get(k, {}), tt(sinds), ems_delen.meld_soort(k), self.c.mld.pad))
        return uit

    # ---- what the sensors show
    def _rijen(self) -> list[tuple[str, ems_koppeling.Eenheid]]:
        return [(k, e) for k, e in (*self.e.items(), *self.bat.items()) if k not in self._over]

    def secties(self, now: float) -> dict[str, Any]:
        """The sections of the sensors. Only what changed is made again: this runs with every refresh of the screen."""
        stamp = dt_util.now().isoformat()
        uit: dict[str, Any] = {}
        for k, e in self._rijen():
            ts = self._ts.get(k)
            if e.kwaliteit == "actueel" and (ts is None or now - ts > ems_koppeling.LEEFTIJD_MAX_CADANS * e.reken_s):
                e.blokkeer("niet vernieuwd", stamp)
                self._klaar.pop(k, None)
            s = self._klaar.get(k)
            if s is None:
                sk, hk = ems_koppeling.sensor_key(k), ems_koppeling.health_key(k)
                s = self._klaar[k] = {sk: e.uitkomst(f"{self.c.config_entry.entry_id}_{sk}", VERSION, self._bron.get(k, []), stamp), hk: e.gezondheid(stamp)}
            uit.update(s)
        return uit

    def view(self) -> list[dict[str, Any]]:
        """For the (i) of the line EMS-koppeling: the values of this house with their state (what was not looked at yet, in the first seconds, is left out); the ones per battery together, with the first that is not fine."""
        uit = [{"key": k, "status": e.status, "fout": e.fout, "experiment": False, "laatste_fout": e.laatste_fout} for k, e in self._rijen()
               if k in self.e and (e.ooit or (k in self._poging and k not in VERZAMELT))]
        for wat in ems_delen.PER_BATTERIJ:
            es = [e for k, e in self.bat.items() if k.startswith(wat + "_") and (k in self._poging or e.ooit)]
            mis = next((e for e in es if e.status not in ("gezond", "overgeslagen")), es[0] if es else None)
            if mis is not None:
                uit.append({"key": wat, "status": mis.status, "fout": mis.fout, "experiment": False, "laatste_fout": mis.laatste_fout})
        return uit
