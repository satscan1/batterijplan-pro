"""The new Nul-op-de-Meter regulation as a whole .

Everything automatic: Pro measures the pace of the grid meter passively (``nomprofiel.TempoMeter``) and the reaction time of each battery from ordinary jumps
(``reactietijd.ReactieMeter``), with the test step only when there were too few usable jumps (``reactietijd.Proefstap``, only while Pro really steers). From that
Pro chooses the profile and the control round itself (``nomprofiel``) and refines the values slowly per situation (``nomfijn``). The user only sees the
outcome: lines in the learning log.

The engine hands in the readings (with their own time stamps) and asks for the settings of the regulator; nothing here writes anything.
"""
from __future__ import annotations

import copy
from datetime import datetime
from typing import Any, Callable

try:
    from . import nomfijn, nomprofiel, reactietijd
except ImportError:  # the tests load the module on its own
    import nomfijn  # type: ignore[no-redef]
    import nomprofiel  # type: ignore[no-redef]
    import reactietijd  # type: ignore[no-redef]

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
        self.koppeling: dict[str, str] = {}  # per unit "modbus" or "cloud" (the default reaction time until it is measured)
        self.firmware: dict[str, str] = {}  # per unit the firmware seen last: another one means measure again
        self._net_prev: float | None = None
        self._rust_sinds: float | None = None
        self._sturen_sinds: float | None = None
        self._dt_t: float | None = None
        self.laatst: dict[str, Any] = {}  # the last state (profile, round, ...), for the view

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

    # ---- the regulation
    def reactie_s(self, now: float, keys: list[str]) -> float | None:
        """The reaction time of the slowest battery that works (measured, else the cautious default of its connection)."""
        vals = []
        for k in keys:
            v = self._rm(k).reactie_s(now)
            vals.append(v if v is not None else nomprofiel.REACTIE_STANDAARD_S.get(self.koppeling.get(k, "modbus"), 3.0))
        return max(vals) if vals else None

    def staat(self, now: float, keys: list[str], eigen_ronde: float | None = None) -> dict[str, Any]:
        tempo = self.tempo.tempo()
        nieuw = self.keuze.update(now, tempo, self.platform)
        if nieuw is not None:
            self.fijn.nieuw_profiel(now, nieuw, tempo, f"Pro koos het profiel {nomprofiel.LABEL[nieuw][0]}")
        profiel = self.keuze.profiel or nomprofiel.P1_5
        t = tempo if tempo is not None else (self.keuze.tempo_s or nomprofiel.TEMPO[profiel])
        reactie = self.reactie_s(now, keys)
        ronde = nomprofiel.ronde_s(max(t, float(eigen_ronde)) if eigen_ronde else t, reactie)  # an own wait on the tile is the round, never shorter than the meter, the battery or 4 s
        start = nomprofiel.startwaarden(profiel, ronde, reactie)
        self.laatst = {"profiel": profiel, "tempo_s": t, "ronde_s": ronde, "reactie_s": reactie, "start": start}
        return self.laatst

    def instellingen(self, now: float, keys: list[str], eigen: dict[str, float] | None = None) -> dict[str, Any]:
        """What goes over the settings for the regulator: the start values of the profile, the learned values of the set of this situation,
        the round and the threshold (``nomprofiel``), and for the view the profile and the situation. ``eigen``: the values the user chose himself on the tile
        Nul op de Meter (different from the standard): they win over the profile and the learning, and the learning leaves those knobs alone (voorstel 23, 2.1)."""
        eigen = dict(eigen or {})
        st = self.staat(now, keys, eigen.get("nom_idle_s"))
        sit = self.situatie.label
        self.fijn.vast = set(eigen) & set(nomfijn.KNOPPEN)
        eff = self.fijn.effective(sit, st["profiel"], st["start"])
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
            self.fijn.feed(now, closed, self.laatst["profiel"], self.laatst["start"], self.laatst["ronde_s"], self.laatst["reactie_s"])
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
            res = p.tick(now)
            if res is not None and unit is not None:
                self._rm(unit).add(now, res[0], "proef")
                keten = "" if res[1] is None else f", net ziet het na {res[1]:g} s"
                self.fijn.melding(now, "proefstap", f"{unit}: reageert na {res[0]:g} s{keten}")
            return
        if now - self._sturen_sinds < PASSIEF_EERST_S:
            return  # first a day of measuring from ordinary jumps
        for k in keys:
            if not self._rm(k).proef_nodig(now):
                continue
            ok, _ = reactietijd.mag_proefstap(self._ctx(now, k, ctx))
            if ok:
                p.begin(k, now, dag)
                self.fijn.melding(now, "proefstap", f"{k}: proefstap gestart (te weinig bruikbare sprongen)")
            return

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
        v = self.fijn.view(self.situatie.label, st["profiel"], st["start"], st["ronde_s"], st["reactie_s"], vandaag)
        v["tempo_s"] = st["tempo_s"]
        v["reactie_per_batterij"] = {k: self._rm(k).reactie_s(now) for k in keys}
        return v

    def reset(self, now: float) -> None:
        self.fijn.reset(now)

    def to_dict(self) -> dict[str, Any]:
        return copy.deepcopy({"fijn": self.fijn.to_dict(), "tempo": self.tempo.to_dict(), "keuze": self.keuze.to_dict(), "reactie": {k: m.to_dict() for k, m in self.reactie.items()},
                "proef": self.proef.to_dict(), "firmware": dict(self.firmware)})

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
        r.firmware = {str(k): cls.firmware_nummer(str(v)) for k, v in (d.get("firmware") or {}).items()}
        return r
