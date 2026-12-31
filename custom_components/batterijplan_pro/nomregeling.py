"""The new Nul-op-de-Meter regulation as a whole (no Home Assistant imports).

Everything automatic: Pro measures the pace of the grid meter passively (``nomprofiel.TempoMeter``) and the reaction time of each battery from ordinary jumps
(``reactietijd.ReactieMeter``), with the test step only when there were too few usable jumps (``reactietijd.Proefstap``, only while Pro really steers). From that
Pro chooses the profile and the control round itself (``nomprofiel``) and refines the values slowly per situation (``nomfijn``). The user only sees the
outcome: lines in the learning log.

The engine hands in the readings (with their own time stamps) and asks for the settings of the regulator; nothing here writes anything.
"""
from __future__ import annotations

import copy
import statistics
from datetime import datetime
from typing import Any, Callable

try:
    from . import nomfijn, nomprofiel, profielen, reactietijd
except ImportError:  # the tests load the module on its own
    import nomfijn  # type: ignore[no-redef]
    import nomprofiel  # type: ignore[no-redef]
    import profielen  # type: ignore[no-redef]
    import reactietijd  # type: ignore[no-redef]

# the safe round: when a battery swings or keeps losing its connection, the round goes to ``veilig_s`` and what was measured is forgotten, until the reaction time is measured
# again. For every battery with a pace of its own (``profielen.Tempo``); Marstek over RS485 (ESPHome) and MQTT never get it.
VEILIG_S = nomprofiel.RONDE_MAX_S  # never faster than this; a battery that starts slower gets twice its start
WEG_DUBBEL_S = 30.0  # two entities of one battery that fall away together are one time
SLINGER_VENSTER_S, SLINGER_W, SLINGER_KEER = 600.0, 300.0, 4  # this many turns of the set-point, each of at least this many W, within this time ...
SLINGER_HUIS = 0.5  # ... while the house itself (grid less batteries) moved less than this part of it: else it is the house (a hob that switches), not the regulation
WEG_KEER, WEG_VENSTER_S = 3, 3600.0  # the power of the battery fell away this often within an hour
SPRONG_NET_W = 300.0  # a change of the grid this big ends a calm stretch (test step)
PASSIEF_EERST_S = 86400.0  # the test step only after a day of steering without enough usable jumps


class NomRegeling:
    def __init__(self) -> None:
        self.tempo = nomprofiel.TempoMeter()
        self.keuze = nomprofiel.Keuze()
        self.reactie: dict[str, reactietijd.ReactieMeter] = {}
        self.proef = reactietijd.Proefstap()
        self.fijn = nomfijn.Fijnafstelling()
        self.situatie = nomfijn.Situatie()
        self.platform: str | None = None  # the integration of the grid sensor (a fast meter or P1)
        self.tempos: dict[str, profielen.Tempo | None] = {}  # per unit its own pace; None = Marstek over RS485 or MQTT (the meter or its reaction, as always)
        self.firmware: dict[str, str] = {}  # per unit the firmware seen last: another one means measure again
        self._net_prev: float | None = None
        self._rust_sinds: float | None = None
        self._sturen_sinds: float | None = None
        self._dt_t: float | None = None
        self.laatst: dict[str, Any] = {}  # the last state (profile, round, ...), for the view
        self.veilig: dict[str, str] = {}  # per battery why the round is the safe one now
        self._weg: dict[str, list[float]] = {}  # per battery when its power fell away
        self._sl: list[tuple[float, float, float]] = []  # (time, set-point, power of the house) of the last minutes, for the swinging

    # ---- readings (with the time stamp of the reading itself)
    def meter(self, ts: float, w: float | None) -> None:
        self.tempo.add(ts)
        if w is None:
            return
        if self._net_prev is None or abs(float(w) - self._net_prev) > SPRONG_NET_W:
            self._rust_sinds = ts
        self._net_prev = float(w)
        self.proef.net(ts, float(w))

    def _rm(self, key: str) -> reactietijd.ReactieMeter:
        return self.reactie.setdefault(key, reactietijd.ReactieMeter())

    def vraag(self, key: str, ts: float, w: float) -> None:
        """A new ask of a battery (+ charge), whoever wrote it."""
        self._rm(key).vraag(ts, w)

    def vraag_terug(self, key: str) -> None:
        """The last ask was never sent."""
        self._rm(key).vraag_terug()

    def meting(self, key: str, ts: float, w: float) -> None:
        """A new measured power of a battery (+ charge)."""
        self._rm(key).meting(ts, w)
        self.proef.meting(key, ts, w)

    @staticmethod
    def firmware_nummer(versie: str | None) -> str:
        """Only the version number counts: the text after it (a build time, as ESPHome adds it at every compilation) is not another firmware."""
        return str(versie or "").split(" (", 1)[0].strip()

    def firmware_gezien(self, now: float, key: str, versie: str | None) -> None:
        self.firmware_ronde(now, {key: versie})

    def firmware_ronde(self, now: float, gezien: dict[str, str | None]) -> None:
        """One look at the firmware of all units. Another version number: measure the reaction time again. Two or more units that swap their versions at the same moment are the lookup of
        the device, not new firmware: nothing is measured again then."""
        nieuw = {k: self.firmware_nummer(v) for k, v in gezien.items() if self.firmware_nummer(v)}
        wissel = {k: (self.firmware[k], v) for k, v in nieuw.items() if k in self.firmware and self.firmware[k] != v}
        if len(wissel) >= 2 and sorted(o for o, _ in wissel.values()) == sorted(n for _, n in wissel.values()):
            wissel = {}
        for k, v in nieuw.items():
            oud = self.firmware.get(k)
            self.firmware[k] = v
            if k in wissel:
                self._rm(k).herzien(now)
                self.fijn.melding(now, "firmware", f"{k}: nieuwe firmware ({oud} -> {v}), reactietijd opnieuw meten")

    # ---- the safe round
    def _eigen(self, key: str) -> profielen.Tempo | None:
        """The pace of a battery that makes the round of the regulation (not one that only gets a work mode per quarter)."""
        t = self.tempos.get(key)
        return t if t is not None and t.mee else None

    def veilig_s(self, key: str) -> float:
        t = self._eigen(key)
        return VEILIG_S if t is None else min(max(VEILIG_S, 2.0 * t.start_s), nomprofiel.RONDE_TRAAG_MAX_S)

    def _naar_veilig(self, now: float, key: str, waarom: str) -> None:
        if self._eigen(key) is None or key in self.veilig:
            return
        self.veilig[key] = waarom
        self._rm(key).herzien(now)
        self.fijn.melding(now, "veilig", f"{key}: {waarom}; Pro stuurt elke {self.veilig_s(key):.0f} s bij tot de reactietijd weer gemeten is")

    def weg(self, now: float, key: str) -> None:
        """A value of a battery became unavailable."""
        if self._eigen(key) is None:
            return
        xs = [t for t in self._weg.get(key, []) if now - t < WEG_VENSTER_S]
        if xs and now - xs[-1] < WEG_DUBBEL_S:
            return
        xs.append(now)
        self._weg[key] = xs[-WEG_KEER:]
        if len(xs) >= WEG_KEER:
            self._naar_veilig(now, key, "de verbinding valt steeds weg")

    def slinger(self, now: float, grid_w: float | None, setpoint_w: float, bat_w: float | None, werkt: list[str]) -> None:
        """Once per control step of Nul op de Meter: does the regulation swing by itself? ``werkt``: the batteries that are asked for power now."""
        if not any(self._eigen(k) for k in self.tempos):
            return
        traag = [k for k in werkt if self._eigen(k) is not None and k not in self.veilig]
        if self._sl and now - self._sl[-1][0] > 60.0:
            self._sl = []  # not regulated for a while: begin again
        if grid_w is None or bat_w is None:
            return
        self._sl = [x for x in self._sl if now - x[0] <= SLINGER_VENSTER_S] + [(now, float(setpoint_w), float(grid_w) - float(bat_w))]
        if not traag:
            return
        keer, richting, top = 0, 0, self._sl[0][1]
        for _, u, _h in self._sl:  # the turns of the set-point: up and down again by at least SLINGER_W
            if richting == 0:
                if abs(u - top) >= SLINGER_W:
                    richting, top = (1 if u > top else -1), u
            elif (u - top) * richting > 0:
                top = u
            elif (top - u) * richting >= SLINGER_W:
                keer, richting, top = keer + 1, -richting, u
        if keer < SLINGER_KEER:
            return
        us, hs = sorted(x[1] for x in self._sl), sorted(x[2] for x in self._sl)
        deel = lambda xs: xs[int(0.8 * (len(xs) - 1))] - xs[int(0.2 * (len(xs) - 1))]  # noqa: E731 - the spread without the outliers (a battery reading that is still on its way)
        if deel(hs) >= SLINGER_HUIS * max(deel(us), SLINGER_W):
            return
        self._sl = []
        for k in traag:
            self._naar_veilig(now, k, "het bijsturen schommelt")

    # ---- the regulation
    def _reactie(self, now: float, k: str) -> float:
        """The reaction time of one battery: measured, else the cautious start value."""
        v, t = self._rm(k).reactie_s(now), self.tempos.get(k)
        if t is None:
            return nomprofiel.REACTIE_STANDAARD_S if v is None else v
        if not t.mee:
            return nomprofiel.RONDE_KWARTIER_S
        if k in self.veilig:
            if v is None:
                return self.veilig_s(k)
            del self.veilig[k]  # a good measurement again
            self._weg.pop(k, None)
            self.fijn.melding(now, "veilig", f"{k}: reactietijd opnieuw gemeten ({v:g} s), de rustige ronde is voorbij")
        if v is None:
            xs = self._rm(k).geldig(now)
            v = max(t.start_s, statistics.median(xs)) if len(xs) >= 2 else t.start_s  # two are not enough to count, but a battery that turns out slow makes the round longer at once (never shorter)
        return v

    def reactie_s(self, now: float, keys: list[str]) -> float | None:
        """The reaction time of the slowest battery that works."""
        return max((self._reactie(now, k) for k in keys), default=None)

    def staat(self, now: float, keys: list[str], eigen_ronde: float | None = None) -> dict[str, Any]:
        """The round = the slowest of the meter, the reaction time and the fastest pace each battery may have; with more brands together the slowest counts, so no battery is written more often than it may."""
        tempo = self.tempo.tempo()
        nieuw = self.keuze.update(now, tempo, self.platform)
        if nieuw is not None:
            self.fijn.nieuw_profiel(now, nieuw, tempo, f"Pro koos het profiel {nomprofiel.LABEL[nieuw][0]}")
        profiel = self.keuze.profiel or nomprofiel.P1_5
        t = tempo if tempo is not None else (self.keuze.tempo_s or nomprofiel.TEMPO[profiel])
        per = {k: self._reactie(now, k) for k in keys}
        reactie = max(per.values(), default=None)
        marstek = max((v for k, v in per.items() if self.tempos.get(k) is None), default=None)
        ronde = nomprofiel.ronde_s(max(t, float(eigen_ronde)) if eigen_ronde else t, marstek)  # an own wait on the tile is the round, never shorter than the meter, the battery or 4 s
        for k, v in per.items():
            if (own := self.tempos.get(k)) is not None:
                ronde = max(ronde, nomprofiel.ronde_traag_s(max(v, own.min_s) if own.mee else v))
        start = nomprofiel.startwaarden(profiel, ronde, reactie)
        band = "" if all(self.tempos.get(k) is None for k in keys) else next((n for tot, n in ((7.5, "_5"), (15.0, "_10"), (nomprofiel.RONDE_MAX_S, "")) if ronde <= tot), "_lang")  # the fine tuning of another round is another set
        self.laatst = {"profiel": profiel, "set": profiel + band, "tempo_s": t, "ronde_s": ronde, "reactie_s": reactie, "start": start}
        return self.laatst

    def ronde_begin(self) -> float:
        """The round before the first calculation: the standard of the batteries there are."""
        return max((t.start_s if t.mee else nomprofiel.RONDE_KWARTIER_S for t in self.tempos.values() if t is not None), default=nomprofiel.BASIS_RONDE_S)

    def instellingen(self, now: float, keys: list[str], eigen: dict[str, float] | None = None) -> dict[str, Any]:
        """What goes over the settings for the regulator: the start values of the profile, the learned values of the set of this situation,
        the round and the threshold (``nomprofiel``), and for the view the profile and the situation. ``eigen``: the values the user chose himself on the tile
        Nul op de Meter (different from the standard): they win over the profile and the learning, and the learning leaves those knobs alone (2.1)."""
        eigen = dict(eigen or {})
        st = self.staat(now, keys, eigen.get("nom_idle_s"))
        sit = self.situatie.label
        lang = st["ronde_s"] > nomprofiel.RONDE_MAX_S
        self.fijn.vast = (set(eigen) & set(nomfijn.KNOPPEN)) | ({"nom_kp", "nom_kd"} if lang else set())  # with a long round only the integrating part counts
        eff = self.fijn.effective(sit, st["set"], st["start"])
        if "nom_ki" in eff and any(self.tempos.get(k) is not None for k in keys):  # the round of such a battery changes with what is measured: a value learned at another round stays inside the limits of this one
            lo, hi, _ = nomfijn.grenzen("nom_ki", st["start"], st["ronde_s"], st["reactie_s"])
            eff["nom_ki"] = min(max(eff["nom_ki"], lo), hi)
        eigen.pop("nom_idle_s", None)  # the own wait is the round (staat)
        return {**st["start"], **eff, **eigen, "nom_idle_s": st["ronde_s"], "nom_ronde_s": st["ronde_s"], "nom_drempel_w": nomprofiel.DREMPEL_W, "nom_drempel_pct": 100.0 * nomprofiel.DREMPEL_PCT,
                "nom_profiel": st["profiel"], "nom_situatie": sit}

    # ---- the hour measurement and the learning
    def meet(self, now: float, hour_key: str, mogelijk: bool, grid_w: float | None, setpoint_w: float) -> bool:
        """True when an hour closed and went into the learning."""
        dt = 0.0 if self._dt_t is None else max(0.0, now - self._dt_t)
        self._dt_t = now
        closed = self.fijn.meet(now, hour_key, self.situatie.label, mogelijk and not self.proef.stil_regelaar(now), grid_w, setpoint_w, dt)
        if closed and self.laatst:
            self.fijn.feed(now, closed, self.laatst["set"], self.laatst["start"], self.laatst["ronde_s"], self.laatst["reactie_s"])
            return True
        return False

    def niet_gemeten(self) -> None:
        self._dt_t = None

    # ---- the test step (only while Pro really steers)
    def proef_beurt(self, now: float, steering: bool, dag: str, keys: list[str], ctx: Callable[[str], dict[str, Any]]) -> None:
        """Once per control step. ``ctx(unit)``: the situation for ``reactietijd.mag_proefstap`` (without the keys this module knows itself)."""
        p = self.proef
        if not steering:
            self._sturen_sinds = None
            if p.actief:
                p.afbreken(now, "schaduw")
            return
        if self._sturen_sinds is None:
            self._sturen_sinds = now
        if p.actief:
            c = self._ctx(now, p.unit or "", ctx)
            ok, why = reactietijd.mag_proefstap({**c, "rustig_s": 1e9, "net_afwijking_w": 0.0, "sinds_vorige_s": None, "rondes_vandaag": 0, "kwaliteit_ok": True})  # during the step the grid moves on purpose
            if not ok:
                p.afbreken(now, why)
                self.fijn.melding(now, "proefstap", f"{p.unit or ''}: proefstap afgebroken ({why})")
                return
            unit = p.unit
            res = p.tick(now, self._vrij(p.unit or "", c))
            if res is not None and unit is not None:
                for x in p.uit:  # three steps: three measurements
                    self._rm(unit).add(now, x, "net" if p.via_net else "proef")
                keten = "" if res[1] is None or p.via_net else f", net ziet het na {res[1]:g} s"
                self.fijn.melding(now, "proefstap", f"{unit}: reageert na {res[0]:g} s{keten}")
            elif p.mislukt is not None and unit is not None:
                self.fijn.melding(now, "proefstap", f"{unit}: proefstap mislukt ({p.mislukt})")
                own = self._eigen(unit)
                if p.geen_reactie and own is not None and own.start_s < VEILIG_S:  # one that starts with a calm round just stays there
                    self._naar_veilig(now, unit, "geen reactie op de proefstap")
                p.mislukt = None
            return
        if now - self._sturen_sinds < PASSIEF_EERST_S:
            return  # first a day of measuring from ordinary jumps
        # in turns, the one that waited longest first; one that cannot be tested now (nearly full, no value) or keeps failing does not hold up the others.
        for k in sorted((k for k in keys if (self.tempos.get(k) is None or self._eigen(k) is not None) and self._rm(k).proef_nodig(now)), key=lambda k: p.beurt.get(k, 0.0)):
            c = self._ctx(now, k, ctx)
            if reactietijd.mag_proefstap(c)[0] and self._vrij(k, c):
                own = self._eigen(k)
                if own is None:
                    p.begin(k, now, dag, c.get("vermogen_w"))
                else:
                    p.begin(k, now, dag, c.get("vermogen_w"), own.start_s, bool(c.get("via_net")), reactietijd.RUIM_S)
                self.fijn.melding(now, "proefstap", f"{k}: proefstap gestart (te weinig bruikbare sprongen)")
                return

    def _vrij(self, key: str, c: dict[str, Any]) -> bool:
        """May this battery be written again now (the test step keeps to its fastest pace too)?"""
        own, s = self._eigen(key), c.get("sinds_schrijven_s")
        return own is None or s is None or float(s) >= own.min_s

    def _ctx(self, now: float, unit: str, ctx: Callable[[str], dict[str, Any]]) -> dict[str, Any]:
        p = self.proef
        return {**ctx(unit), "rustig_s": None if self._rust_sinds is None else now - self._rust_sinds,
                "sinds_vorige_s": None if p.laatste is None else now - p.laatste,
                "rondes_vandaag": p.rondes_dag if p.dag == datetime.fromtimestamp(now).strftime("%Y-%m-%d") else 0}

    def proef_voor_executor(self, now: float) -> tuple[tuple[str, float] | None, bool]:
        p = self.proef
        if not p.actief or p.unit is None:
            return None, False
        d = p.delta(p.unit, now)
        return ((p.unit, d) if d else None), p.stil_regelaar(now)

    # ---- views and storage
    def view(self, now: float, keys: list[str], vandaag: str) -> dict[str, Any]:
        st = self.laatst or self.staat(now, keys)
        v = self.fijn.view(self.situatie.label, st["set"], st["start"], st["ronde_s"], st["reactie_s"], vandaag)
        v["profiel"], v["tempo_s"] = st["profiel"], st["tempo_s"]
        v["reactie_per_batterij"] = {k: self._rm(k).reactie_s(now) for k in keys}
        return v

    def reset(self, now: float) -> None:
        self.fijn.reset(now)

    def to_dict(self) -> dict[str, Any]:
        return copy.deepcopy({"fijn": self.fijn.to_dict(), "tempo": self.tempo.to_dict(), "keuze": self.keuze.to_dict(), "reactie": {k: m.to_dict() for k, m in self.reactie.items()},
                "proef": self.proef.to_dict(), "firmware": dict(self.firmware), "veilig": dict(self.veilig)})

    @classmethod
    def from_dict(cls, d: dict[str, Any] | None) -> "NomRegeling":
        r = cls()
        if not isinstance(d, dict):
            return r
        r.fijn = nomfijn.Fijnafstelling.from_dict(d.get("fijn"))
        r.tempo = nomprofiel.TempoMeter.from_dict(d.get("tempo"))
        r.keuze = nomprofiel.Keuze.from_dict(d.get("keuze"))
        r.reactie = {str(k): reactietijd.ReactieMeter.from_dict(v) for k, v in (d.get("reactie") or {}).items() if isinstance(v, dict)}
        r.proef = reactietijd.Proefstap.from_dict(d.get("proef"))
        r.veilig = {str(k): str(v) for k, v in (d.get("veilig") or {}).items()}
        r.firmware = {str(k): cls.firmware_nummer(str(v)) for k, v in (d.get("firmware") or {}).items()}
        return r
