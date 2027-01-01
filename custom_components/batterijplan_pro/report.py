"""The report of Batterijplan Pro: one full HTML page that the integration serves itself (no Home Assistant imports).

Built like the report of Battery Capacity Pro (and the report of EV-Control Pro): a title with a sub line (name, made on, version), top right "Back to Home
Assistant" and "Download report", a row of pills under it that jump to the sections, then one long page in a narrow column with per section a heading and a
table (label left, value right, or columns). Tables run newest first, with the trend column straight after the label. Plus is green, minus is orange.

Every figure is the difference with Nul op de Meter (NOM). Nothing here controls anything: it only formats what the engine already has.
The page is made on the server from the views of the coordinator, behind the login of Home Assistant (a short-lived signed link, administrators only),
never in a public folder. Capacity advice has its own button and is not part of this report.
"""
from __future__ import annotations

import json
import re
from datetime import date, datetime
from html import escape
from typing import Any

try:  # package import (Home Assistant) or flat import (offline tests)
    from . import meldingen, tijd
except ImportError:  # pragma: no cover
    import meldingen  # type: ignore[no-redef]
    import tijd  # type: ignore[no-redef]

TREND_MIN = 0.01  # EUR: smaller changes between two periods count as "about the same"
TREND_PCT = 0.05
DAYS_SHOWN = 400  # the ledger keeps this many days in the view
LOG_SHOWN = 3000  # the whole log of the last 24 hours (actions.MAX_ROWS is the limit)
PLAN_SHOWN = 32
SHORT = 10  # a long table shows its newest rows first; the button 'show all' opens the rest (in the download too)

CSS = (
    ":root{--bg:#f6f7f9;--card:#fff;--tx:#1d2330;--mut:#667085;--ln:#e3e6ea;--ac:#1f7ae0;--inf:#047f94;--ok:#2e9e5b;--wr:#d9822b;--bad:#d64545}"
    "@media (prefers-color-scheme: dark){:root{--bg:#111827;--card:#1f2937;--tx:#e5e7eb;--mut:#9ca3af;--ln:#374151;--ac:#42a5f5;--inf:#8ab4f8;--ok:#66bb6a;--wr:#ff9800;--bad:#ef5350}}"
    "*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--tx);font:14px/1.45 system-ui,-apple-system,Segoe UI,Roboto,sans-serif}"
    ".wrap{max-width:1100px;margin:0 auto;padding:16px}h1{font-size:22px;margin:0 0 4px}h2{font-size:16px;margin:24px 0 8px}.sub{color:var(--mut);font-size:13px}"
    ".box{background:var(--card);border:1px solid var(--ln);border-radius:12px;padding:14px;margin-top:10px;overflow-x:auto}"
    "table{border-collapse:collapse;width:100%}td,th{padding:7px 10px;border-top:1px solid var(--ln);text-align:right;white-space:nowrap}"
    "th{color:var(--mut);font-weight:400;font-size:12px;border-top:0}td:first-child,th:first-child{text-align:left}"
    ".kv td{white-space:normal}.kv td:first-child{color:var(--mut)}.kv td:last-child{font-weight:600}"
    ".ok{color:var(--ok)}.wr{color:var(--wr)}.bad{color:var(--bad)}.mut{color:var(--mut)}"
    ".chips{display:flex;flex-wrap:wrap;gap:6px;margin-top:14px}.chips a{border:1px solid var(--ln);border-radius:14px;padding:4px 10px;color:var(--tx);text-decoration:none;font-size:12px;background:var(--card)}"
    ".chips a.wr{border-color:var(--wr);color:var(--wr)}.chips a.bad{border-color:var(--bad);color:var(--bad)}.st{margin:0 0 10px;font-size:14px}.st.ok{color:var(--ok)}.st.wr{color:var(--wr)}.st.bad{color:var(--bad)}"
    ".stl{list-style:none;margin:0;padding:0}.stl li{margin:6px 0}.stl a.go{margin-left:8px;color:var(--ac)}"
    ".supp{margin-top:18px}.supp>summary{cursor:pointer;font-weight:600;font-size:16px;padding:8px 0}.supp>summary.wr{color:var(--wr)}.supp>summary.bad{color:var(--bad)}"
    ".top{display:flex;justify-content:space-between;align-items:flex-start;gap:12px;flex-wrap:wrap}"
    "button{background:#0e7490;color:#fff;border:0;border-radius:8px;padding:9px 14px;font-weight:600;cursor:pointer}.btns{display:flex;gap:8px;flex-wrap:wrap}"
    "button.sec{background:transparent;color:var(--tx);border:1px solid var(--ln)}.note{border-left:3px solid var(--ac);padding:10px 12px}"
    ".tw{white-space:normal;text-align:left}.collapsed .x{display:none}button.more{margin-top:10px;padding:6px 12px}"
    ".hl{margin:0 0 10px;font-size:13px}.hl summary{cursor:pointer;color:var(--ac);list-style:none}.hl summary::-webkit-details-marker{display:none}.hl .i{color:var(--inf);font-weight:400;margin-right:6px}"
    ".hl p{margin:8px 0 0;padding:10px 12px;border-left:3px solid var(--ac);color:var(--tx)}@media print{button,.chips{display:none}.collapsed .x{display:table-row}}"
)

ACTIONS = {
    "nl": {"L": "Laden", "O": "Eigen gebruik", "H": "Vasthouden", "V": "Terugleveren", "Z": "Zon"},
    "en": {"L": "Charge", "O": "Own use", "H": "Hold", "V": "Feed in", "Z": "Solar"},
    "de": {"L": "Laden", "O": "Eigenverbrauch", "H": "Halten", "V": "Einspeisen", "Z": "Sonne"},
}


def _lang(lang: str) -> str:
    return lang if lang in ("nl", "en", "de") else "en"


def _f(v: Any) -> float | None:
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    return x if x == x and x not in (float("inf"), float("-inf")) else None


def _lst(v: Any) -> list[Any]:
    return v if isinstance(v, list) else []


def _dct(v: Any) -> dict[str, Any]:
    return v if isinstance(v, dict) else {}


class Page:
    """Numbers and dates in the language of the page, the texts in three languages."""

    def __init__(self, lang: str, tz: str) -> None:
        self.lang = _lang(lang)
        try:
            self.tz = tijd.zone(tz)
        except Exception:  # noqa: BLE001 - an unknown zone falls back to UTC
            self.tz = tijd.zone("UTC")

    def t(self, nl: str, en: str, de: str) -> str:
        return {"nl": nl, "en": en, "de": de}[self.lang]

    def n(self, v: Any, d: int = 1) -> str:
        x = _f(v)
        if x is None:
            return "–"
        s = f"{x:,.{d}f}"
        if self.lang == "en":
            return s
        return s.replace(",", "\u0000").replace(".", ",").replace("\u0000", ".")

    def eur(self, v: Any, sign: bool = True) -> str:
        """+ € 0,50 in green, – € 0,50 in orange, € 0,00 plain: always the difference with Nul op de Meter."""
        x = _f(v)
        if x is None:
            return "–"
        r = round(x, 2)
        body = "€ " + self.n(abs(r), 2)
        if not sign:
            return ("– " if r < 0 else "") + body
        cls, pre = ("ok", "+ ") if r > 0 else ("wr", "– ") if r < 0 else ("", "")
        return f'<span class="{cls}">{pre}{body}</span>' if cls else body

    def eur_dag(self, v: Any) -> str:
        """A day difference (21-12-2026): -0,01 .. -0,04 euro shows as "€ 0,00 geen verschil", the same rule as the cards (display only, the sums stay exact)."""
        x = _f(v)
        if x is not None and -0.04 <= round(x, 2) < 0:
            return f'{self.eur(0.0)} <span class="mut">{self.t("geen verschil", "no difference", "kein Unterschied")}</span>'
        return self.eur(v)

    def d(self, iso: str) -> str:
        try:
            x = date.fromisoformat(str(iso)[:10])
        except ValueError:
            return escape(str(iso))
        return f"{x.day:02d}-{x.month:02d}-{x.year}" if self.lang != "en" else x.isoformat()

    def hm(self, ts: Any) -> str:
        x = _f(ts)
        return "–" if x is None else datetime.fromtimestamp(x, self.tz).strftime("%H:%M")

    def dm(self, ts: Any) -> str:
        x = _f(ts)
        return "–" if x is None else datetime.fromtimestamp(x, self.tz).strftime("%d-%m %H:%M")


def trend_code(v: float, older: float | None) -> str | None:
    """The trend of a period against the one before it: "meer", "minder", "gelijk" (about the same), None without a period before it."""
    if older is None:
        return None
    d = v - older
    if abs(d) < max(TREND_MIN, abs(older) * TREND_PCT):
        return "gelijk"
    return "meer" if d > 0 else "minder"


def trend(v: float, older: float | None) -> str:
    """The trend as the page shows it: ▲ more, ▼ less, = about the same, • no period before it."""
    return {None: '<span class="mut">•</span>', "gelijk": '<span class="mut">=</span>', "meer": '<span class="ok">▲</span>', "minder": '<span class="wr">▼</span>'}[trend_code(v, older)]


def _table(head: list[str], rows: list[list[str]], p: "Page | None" = None, limit: int = SHORT) -> str:
    """A table; from ``limit`` + 1 rows on only the first ``limit`` (the newest, the tables run newest first) show and a button opens the rest."""
    if not rows:
        return ""
    h = "".join(f"<th>{x}</th>" for x in head)
    more = p is not None and len(rows) > limit
    b = "".join(("<tr class=\"x\">" if more and i >= limit else "<tr>") + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for i, r in enumerate(rows))
    tbl = f"<table><tr>{h}</tr>{b}</table>"
    if not more:
        return tbl
    show, less = p.t(f"Toon alles ({len(rows)})", f"Show all ({len(rows)})", f"Alles zeigen ({len(rows)})"), p.t("Toon minder", "Show less", "Weniger zeigen")
    return f'<div class="lst collapsed">{tbl}</div><button class="sec more" data-all="{escape(show)}" data-less="{escape(less)}">{escape(show)}</button>'


def _kv(rows: list[tuple[str, str]]) -> str:
    return '<table class="kv">' + "".join(f"<tr><td>{a}</td><td>{b}</td></tr>" for a, b in rows if b not in (None, "")) + "</table>"


def _niet_ingesteld(p: "Page", bron: dict[str, Any], srcs: list[dict[str, Any]]) -> list[list[str]]:
    """(1.1.2) A source the user does not have (solar panels and their forecast, a car) is a choice, not a fault: a grey row, never red."""
    soorten = {str(x.get("soort")) for x in srcs}
    weg = []
    if "zon" not in soorten:
        weg.append(p.t("zonnepanelen", "solar panels", "Solaranlage"))
        if any(isinstance(r, dict) and r.get("onderdeel") == "zon" and r.get("kleur") == "grijs" for r in _lst(bron.get("check"))):
            weg.append(p.t("zonvoorspelling", "solar forecast", "Solarprognose"))
    if not soorten & {"laadpaal", "laadsessie"}:
        weg.append(p.t("auto", "car", "Auto"))
    return [[escape(n), "–", f'<span class="mut">{p.t("niet ingesteld (keuze)", "not set up (your choice)", "nicht eingerichtet (deine Wahl)")}</span>', "–"] for n in weg]


def merged_days(total: dict[str, Any]) -> list[dict[str, Any]]:
    """The days of the ledger, newest first: the grid cost difference with NOM, the value of the stored energy Pro holds more (or less) than NOM, and the two added up."""
    stock = {str(r[0]): float(r[1]) for r in _lst(total.get("dagboek_voorraad")) if isinstance(r, list) and len(r) >= 2 and _f(r[1]) is not None}
    out = []
    for r in _lst(total.get("dagboek")):
        if not isinstance(r, list) or len(r) < 4 or _f(r[1]) is None:
            continue
        cash, st = float(r[1]), stock.get(str(r[0]), 0.0)
        out.append({"d": str(r[0]), "cash": cash, "stock": st, "total": cash + st, "q": int(_f(r[3]) or 0)})
    out.sort(key=lambda x: x["d"], reverse=True)
    return out[:DAYS_SHOWN]


def _group(days: list[dict[str, Any]], key: Any) -> list[dict[str, Any]]:
    groups: dict[str, dict[str, Any]] = {}
    for x in days:
        g = groups.setdefault(key(x["d"]), {"k": key(x["d"]), "n": 0, "cash": 0.0, "stock": 0.0, "total": 0.0})
        g["n"] += 1
        g["cash"] += x["cash"]
        g["stock"] += x["stock"]
        g["total"] += x["total"]
    return sorted(groups.values(), key=lambda g: g["k"], reverse=True)


def _periods_table(p: Page, rows: list[dict[str, Any]], label: str, fmt: Any, count: str, dag: bool = False) -> str:
    """Label, trend, days, grid difference, stored energy, total: newest first, the trend straight after the label. ``dag``: the rows are days (small minus shows as no difference)."""
    eur = p.eur_dag if dag else p.eur
    out = []
    for i, g in enumerate(rows):
        older = rows[i + 1]["total"] if i + 1 < len(rows) else None
        out.append([fmt(g["k"]), trend(g["total"], older), str(g["n"]), eur(g["cash"]), eur(g["stock"]), f"<b>{eur(g['total'])}</b>"])
    return _table([label, p.t("trend", "trend", "Trend"), count, p.t("netverschil", "grid", "Netz"), p.t("opslag", "storage", "Speicher"), p.t("totaal", "total", "Gesamt")], out, p)


CAUSE_TXT = {"zonsprong": ("zonsprong", "solar jump", "Sonnensprung"), "auto": ("auto", "car", "Auto"), "wacht_batterij": ("wacht op batterij", "waiting for the battery", "wartet auf die Batterie"),
             "haalt_setpoint_niet": ("batterij haalt setpoint niet", "battery misses the set-point", "Batterie erreicht Sollwert nicht"), "overig": ("overig", "other", "sonstiges")}


LEER_TXT = {"lerend": ("Lerend", "Learning", "Lernend"), "afgesteld": ("Afgesteld", "Tuned", "Abgestimmt"), "opnieuw_lerend": ("Opnieuw lerend", "Learning again", "Lernt erneut")}
PARAM_TXT = {"nom_sprong_w": ("sprong vanaf (W)", "jump from (W)", "Sprung ab (W)"), "nom_terugloop_w_s": ("terugloop per seconde (W/s)", "fall-back per second (W/s)", "Rücklauf pro Sekunde (W/s)"),
             "nom_slinger_pct": ("slingerdemping (%)", "overshoot damping (%)", "Überschwingdämpfung (%)"), "nom_fijn_pct": ("versterking bij kleine fout (%)", "gain for small errors (%)", "Verstärkung bei kleinem Fehler (%)")}


OORDEEL_TXT = {"goed": ("goed", "good", "gut"), "matig": ("matig", "fair", "mäßig"), "slecht": ("slecht", "poor", "schlecht")}
TOESTAND_TXT = {"lerend": ("lerend", "learning", "lernend"), "afgesteld": ("afgesteld", "tuned", "eingestellt"), "opnieuw_lerend": ("opnieuw lerend", "re-learning", "neu lernend")}


def _ts_date(p: Page, ts: Any) -> str:
    try:
        return p.d(datetime.fromtimestamp(float(ts), p.tz).date().isoformat())
    except (TypeError, ValueError, OverflowError, OSError):
        return "–"


def _leer_line(p: Page, leer: dict[str, Any]) -> str:
    """The line 'Regeling lerend / afgesteld op <date> / opnieuw lerend' above the core card, with the learned values (shown only)."""
    if not leer:
        return ""
    i = {"nl": 0, "en": 1, "de": 2}[p.lang]
    st = str(leer.get("toestand") or "lerend")
    txt = str(_dct(leer.get("nom_regel")).get(p.lang) or "")  # (29-11-2026) the regulation on the meter: the same line as the status card
    if not txt:
        txt = LEER_TXT.get(st, LEER_TXT["lerend"])[i]
        if st == "afgesteld":
            txt += " " + p.t("op", "on", "am") + " " + _ts_date(p, leer.get("afgesteld_op"))
        else:
            txt += " " + p.t("sinds", "since", "seit") + " " + _ts_date(p, leer.get("sinds"))
    waarden = _dct(leer.get("waarden"))
    vals = " · ".join(f"{PARAM_TXT[k][i]} {p.n(v, 0)}" for k, v in waarden.items() if k in PARAM_TXT)
    stap = _dct(leer.get("stap"))
    now = f" · {p.t('nu aan het meten', 'measuring now', 'misst gerade')}: {PARAM_TXT[stap['param']][i]} {p.n(stap.get('van'), 0)} → {p.n(stap.get('naar'), 0)}" if stap.get("param") in PARAM_TXT else ""
    extra = (vals + now).removeprefix(" · ")
    return f'<p><b>{p.t("Regeling", "Regulation", "Regelung")}: {escape(txt)}</b>' + (f' <span class="mut">({escape(extra)})</span>' if extra else "") + "</p>"


def _leer_log(p: Page, leer: dict[str, Any]) -> str:
    """The log of every change of the regulation: what, why, effect (newest first)."""
    i = {"nl": 0, "en": 1, "de": 2}[p.lang]
    rows = []
    for x in _lst(leer.get("log")):
        if not isinstance(x, dict):
            continue
        k = str(x.get("param") or "")
        what = PARAM_TXT[k][i] + ((f": {p.n(x.get('van'), 0)} → {p.n(x.get('naar'), 0)}") if x.get("van") is not None else "") if k in PARAM_TXT else escape(str(x.get("wat") or ""))
        try:
            when = datetime.fromtimestamp(float(x.get("t")), p.tz).strftime("%d-%m %H:%M")
        except (TypeError, ValueError, OverflowError, OSError):
            when = "–"
        rows.append([when, what, escape(str(x.get("waarom") or "")), escape(str(x.get("effect") or "–")), escape(str(x.get("besluit") or ""))])
    if not rows:
        return f'<p class="mut">{p.t("Nog geen aanpassingen.", "No changes yet.", "Noch keine Änderungen.")}</p>'
    return _table([p.t("tijd", "time", "Zeit"), p.t("wat", "what", "was"), p.t("waarom", "why", "warum"), p.t("effect", "effect", "Wirkung"), p.t("besluit", "decision", "Entscheidung")], rows, p)


def core_rows(nom_days: list[Any], days: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The figures of "Does Pro do its core work?", newest first, the newest 14 days Pro knows. ``ouder``: the last measured day before it (for the trend), ``meer``: euro above Zero Grid, never below 0."""
    gain = {x["d"]: max(float(x["total"]), 0.0) for x in days}
    nom = {str(x["dag"]): x for x in nom_days if isinstance(x, dict) and x.get("dag")}
    rows_in = [nom.get(d, {"dag": d}) for d in sorted(set(nom) | {str(d) for d in gain}, reverse=True)[:14]]
    return [{"dag": str(d["dag"]), "p50": _f(d.get("p50")), "p100": _f(d.get("p100")), "pieken": d.get("pieken"), "oorzaak": d.get("hoofdoorzaak"), "bewust": _f(d.get("bewust")),
             "ouder": next((v for v in (_f(r.get("p50")) for r in rows_in[i + 1:]) if v is not None), None),  # the trend compares measured days only
             "meer": gain.get(str(d["dag"]))} for i, d in enumerate(rows_in)]


def _core_table(p: Page, nom_days: list[Any], days: list[dict[str, Any]]) -> str:
    """The two core tasks of Pro per day, newest first, the trend straight after the label: (1) how tight Nul op de Meter held the grid (% of the time inside +-50 W, peaks above 300 W with the main
    cause) and (2) what the plan earned above Nul op de Meter in euro (never shown below 0: when the plan would cost more, Pro follows Nul op de Meter). Every day Pro knows is shown (30-11-2026,
    ), the newest 14; "–" where Nul op de Meter was not measured that day."""
    t = p.t
    rows = core_rows(nom_days, days)
    if not rows:
        return f'<p class="mut">{t("Nog geen gegevens: de eerste dag verschijnt zodra Pro stuurt met Nul op de Meter.", "No data yet: the first day appears as soon as Pro steers with Zero Grid.", "Noch keine Daten: der erste Tag erscheint, sobald Pro mit Null am Zähler steuert.")}</p>'
    out = []
    for r in rows:
        main = CAUSE_TXT.get(str(r["oorzaak"]), None)
        cause = f' <span class="mut">({main[{"nl": 0, "en": 1, "de": 2}.get(p.lang, 1)]})</span>' if main and r["pieken"] else ""
        pct = lambda v: "–" if v is None else f"{p.n(v, 0)} %"  # noqa: E731
        out.append([p.d(r["dag"]), "–" if r["p50"] is None else trend(r["p50"], r["ouder"]), pct(r["p50"]), pct(r["p100"]), "–" if r["pieken"] is None else f"{int(r['pieken'])}{cause}", pct(r["bewust"]), p.eur(r["meer"]) if r["meer"] is not None else "–"])
    return _table([t("dag", "day", "Tag"), p.t("trend", "trend", "Trend"), t("binnen ±50 W", "within ±50 W", "innerhalb ±50 W"), t("binnen ±100 W", "within ±100 W", "innerhalb ±100 W"),
                   t("pieken > 300 W", "peaks > 300 W", "Spitzen > 300 W"), t("bewust afnemen", "import on purpose", "Bezug mit Absicht"), t("meer dan Nul op de Meter", "more than Zero Grid", "mehr als Null am Zähler")], out, p)


def _hour_table(p: Page, nom_leren: dict[str, Any]) -> str:
    """The hourly NOM quality table: newest first, colored good/fair/poor, plus today/yesterday summary."""
    t = p.t
    uren = nom_leren.get("nom_uren") or {}
    if not uren.get("aan"):
        return f'<p class="mut">{t("Uurgeschiedenis is uitgeschakeld.", "Hourly history is disabled.", "Stundenhistorie ist deaktiviert.")}</p>'
    rows_in = uren.get("uren") or []
    if not rows_in:
        return f'<p class="mut">{t("Nog geen uren gemeten.", "No hours measured yet.", "Noch keine Stunden gemessen.")}</p>'
    color_map = {"goed": "var(--ok)", "matig": "var(--wr)", "slecht": "var(--bad)"}
    oordeel_txt = {k: t(*v) for k, v in OORDEEL_TXT.items()}
    toestand_txt = {k: t(*v) for k, v in TOESTAND_TXT.items()}
    summary_parts = []
    for key, label in [("vandaag", t("vandaag", "today", "heute")), ("gisteren", t("gisteren", "yesterday", "gestern"))]:
        s = uren.get(key)
        if s and isinstance(s, dict):
            o = str(s.get("oordeel") or "")
            c = color_map.get(o, "")
            summary_parts.append(f'<b>{escape(label)}</b>: {p.n(s.get("p50"), 1)} % '
                                 f'<span style="color:{c}">{escape(oordeel_txt.get(o, o))}</span>, '
                                 f'{int(s.get("uren") or 0)} {t("uren", "hours", "Stunden")}, '
                                 f'{int(s.get("pieken") or 0)} {t("pieken", "peaks", "Spitzen")}')
    summary = " · ".join(summary_parts) if summary_parts else ""
    rows = []
    for h in rows_in:
        o = str(h.get("oordeel") or "")
        c = color_map.get(o, "")
        uur = escape(str(h.get("uur") or ""))
        rows.append([
            f'{uur[11:]}' if len(uur) >= 13 else uur,
            f'<span style="color:{c}">{escape(oordeel_txt.get(o, o))}</span>',
            f"{p.n(h.get('p50'), 1)} %",
            f"{p.n(h.get('gem_w'), 1)} W" if h.get("gem_w") is not None else "–",
            str(int(h.get("pieken") or 0)),
            str(int(h.get("sw") or 0)),
            escape(str(h.get("plan") or "")),
            t("ja", "yes", "ja") if h.get("ev") else "",
            escape(toestand_txt.get(str(h.get("toestand") or ""), str(h.get("toestand") or ""))),
            escape(str(h.get("leerstap") or "")),
        ])
    tbl = _table([t("uur", "hour", "Stunde"), t("oordeel", "rating", "Bewertung"), "±50 W", t("gem. net", "avg grid", "Ø Netz"),
                  t("pieken", "peaks", "Spitzen"), t("schomm.", "swings", "Schwank."), t("plan", "plan", "Plan"),
                  t("auto", "car", "Auto"), t("toestand", "state", "Zustand"), t("leerstap", "step", "Schritt")], rows, p)
    return (f'<p>{summary}</p>' if summary else "") + tbl


def learning(p: Page, plan: dict[str, Any]) -> str:
    """Learning is never done: 'learning' for the first three days, 'roughly learned' from three to seven days (Pro knows the use roughly and may steer), then 'learning continuously'."""
    le = _dct(plan.get("leren"))
    dagen = _f(le.get("dagen")) or 0
    if le.get("staat") == "prima":
        return p.t("continu leren", "learning continuously", "lernt laufend")
    if le.get("staat") == "grof":
        d = min(int(dagen) + 1, 7)
        return p.t(f"grof geleerd: dag {d} van 7", f"roughly learned: day {d} of 7", f"grob gelernt: Tag {d} von 7")
    d = min(int(dagen) + 1, 3)
    return p.t(f"aan het leren: dag {d} van 3", f"learning: day {d} of 3", f"lernt: Tag {d} von 3")


def explain(p: Page, key: str) -> str:
    """The explanation "How to read this?" behind (i) at every table, in plain language."""
    t = p.t
    periods = t(
        "Elke regel is een maand (of dag) en laat zien wat Pro meer of minder opbrengt dan Nul op de Meter: een batterij die alleen zonoverschot opslaat en alleen het huis voedt. "
        "<b>Netverschil</b>: wat Pro aan het net <b>meer</b> betaalde (oranje, min) of <b>minder</b> betaalde (groen, plus) dan Nul op de Meter, bijvoorbeeld doordat Pro goedkoop van het net bijlaadt. "
        "<b>Opslag</b>: de waarde van de extra energie die Pro dan meer in de batterij heeft dan Nul op de Meter en die later in dure uren wordt gebruikt. "
        "<b>Totaal</b>: netverschil plus opslag; dat is wat Pro echt beter doet. Groen met een plus is beter dan Nul op de Meter, oranje met een min is minder goed. "
        "De trendkolom vergelijkt met de periode ervoor: ▲ meer, ▼ minder, = ongeveer gelijk, • de eerste periode.",
        "Each row is a month (or day) and shows what Pro earns more or less than Zero Grid: a battery that only stores the solar surplus and only feeds the house. "
        "<b>Grid</b>: what Pro paid the grid <b>more</b> (orange, minus) or <b>less</b> (green, plus) than Zero Grid, for example because Pro charges cheaply from the grid. "
        "<b>Storage</b>: the value of the extra energy that Pro then holds in the battery beyond what Zero Grid holds, which is used later in expensive hours. "
        "<b>Total</b>: grid plus storage; that is what Pro really does better. Green with a plus is better than Zero Grid, orange with a minus is worse. "
        "The trend column compares with the period before: ▲ more, ▼ less, = about the same, • the first period.",
        "Jede Zeile ist ein Monat (oder Tag) und zeigt, was Pro mehr oder weniger einbringt als Null am Zähler: eine Batterie, die nur Solarüberschuss speichert und nur das Haus versorgt. "
        "<b>Netz</b>: was Pro dem Netz <b>mehr</b> (orange, Minus) oder <b>weniger</b> (grün, Plus) zahlte als Null am Zähler, zum Beispiel weil Pro günstig aus dem Netz nachlädt. "
        "<b>Speicher</b>: der Wert der zusätzlichen Energie, die Pro dann mehr in der Batterie hat als Null am Zähler und die später in teuren Stunden genutzt wird. "
        "<b>Gesamt</b>: Netz plus Speicher; das ist, was Pro wirklich besser macht. Grün mit Plus ist besser als Null am Zähler, orange mit Minus ist schlechter. "
        "Die Trendspalte vergleicht mit dem Zeitraum davor: ▲ mehr, ▼ weniger, = ungefähr gleich, • der erste Zeitraum.")
    core = t(
        "Pro heeft twee kerntaken: (1) Nul op de Meter waar het kan, en (2) slim laden en ontladen dat meer oplevert dan Nul op de Meter. Elke regel is een dag, nieuwste eerst. "
        "<b>Binnen ±50 W</b> en <b>binnen ±100 W</b>: hoeveel procent van de tijd dat Pro stuurde het net binnen die grens bleef (hoe hoger, hoe strakker). "
        "<b>Pieken &gt; 300 W</b>: hoe vaak het net even meer dan 300 W afweek, met tussen haakjes de meest voorkomende oorzaak: zonsprong, auto, wachten op de batterij, de batterij haalt het setpoint niet, of overig. "
        "<b>Bewust afnemen</b>: het deel van de tijd dat Pro het net bewust liet afnemen (kwartieren met vasthouden of alleen zon, de batterij op zijn laagste niveau, de auto aan het laden). Die tijd telt niet mee als fout in de percentages en pieken. "
        "<b>Meer dan Nul op de Meter</b>: wat het plan die dag extra opleverde in euro; hier nooit onder 0, want als het plan meer zou kosten volgt Pro Nul op de Meter. "
        "De trendkolom vergelijkt de strakheid met de dag ervoor: ▲ strakker, ▼ minder strak, = ongeveer gelijk, • de eerste dag.",
        "Pro has two core tasks: (1) Zero Grid where it can, and (2) smart charging and discharging that earns more than Zero Grid. Each row is a day, newest first. "
        "<b>Within ±50 W</b> and <b>within ±100 W</b>: what percent of the time Pro steered the grid stayed inside that limit (higher is tighter). "
        "<b>Peaks &gt; 300 W</b>: how often the grid strayed more than 300 W for a moment, with the most common cause in brackets: solar jump, car, waiting for the battery, the battery misses the set-point, or other. "
        "<b>Import on purpose</b>: the part of the time that Pro let the grid supply on purpose (quarters with hold or solar only, the battery at its lowest level, the car charging). That time does not count as a fault in the percentages and peaks. "
        "<b>More than Zero Grid</b>: what the plan earned extra that day in euro; never below 0 here, because when the plan would cost more Pro follows Zero Grid. "
        "The trend column compares the tightness with the day before: ▲ tighter, ▼ less tight, = about the same, • the first day.",
        "Pro hat zwei Kernaufgaben: (1) Null am Zähler, wo es geht, und (2) intelligentes Laden und Entladen, das mehr bringt als Null am Zähler. Jede Zeile ist ein Tag, neueste zuerst. "
        "<b>Innerhalb ±50 W</b> und <b>innerhalb ±100 W</b>: wie viel Prozent der Zeit, in der Pro steuerte, das Netz innerhalb dieser Grenze blieb (höher ist straffer). "
        "<b>Spitzen &gt; 300 W</b>: wie oft das Netz kurz mehr als 300 W abwich, mit der häufigsten Ursache in Klammern: Sonnensprung, Auto, Warten auf die Batterie, die Batterie erreicht den Sollwert nicht oder sonstiges. "
        "<b>Bezug mit Absicht</b>: der Teil der Zeit, in dem Pro das Netz absichtlich liefern ließ (Viertelstunden mit Halten oder nur Sonne, die Batterie auf ihrem niedrigsten Stand, das Auto lädt). Diese Zeit zählt in den Prozenten und Spitzen nicht als Fehler. "
        "<b>Mehr als Null am Zähler</b>: was der Plan an dem Tag zusätzlich einbrachte, in Euro; hier nie unter 0, denn wenn der Plan mehr kosten würde, folgt Pro Null am Zähler. "
        "Die Trendspalte vergleicht die Straffheit mit dem Vortag: ▲ straffer, ▼ weniger straff, = ungefähr gleich, • der erste Tag.")
    tuner = t(
        "Pro leert zijn eigen Nul op de Meter-regeling en stelt hem bij, zonder dat jij iets hoeft in te stellen. Per situatie (rustig, wisselende zon, grote lasten) verandert hij één regelwaarde met één kleine stap (binnen veilige grenzen). De stap blijft alleen als 6 uur met de nieuwe waarde minstens 2 punten beter zijn dan 6 uur met de oude, twee keer achter elkaar; anders gaat hij terug. Geven 4 proeven op rij niets beters en heeft Pro minstens 14 dagen geleerd, dan is de regeling afgesteld; hij blijft rustig proeven (24 uur rust na elke proef). Pro leert doorlopend en gaat zo met de seizoenen mee. Houdt hij het net merkbaar minder strak, dan zoekt hij opnieuw. Nooit tijdens auto laden of bewust afnemen. Elke aanpassing staat hier met wat, waarom en effect.",
        "Pro learns its own Zero Grid regulation and adjusts it, without you having to set anything. Per situation (calm, changing sun, big loads) it changes one regulation value by one small step (inside safe limits). The step stays only when 6 hours with the new value are at least 2 points better than 6 hours with the old one, twice in a row; otherwise it goes back. When 4 trials in a row give nothing better and Pro has learned for at least 14 days, the regulation is tuned; it keeps trying quietly (24 hours of rest after every trial). Pro keeps learning and so moves along with the seasons. When it keeps the grid noticeably less tight, it searches anew. Never while the car charges or while import is on purpose. Every change is listed here with what, why and effect.",
        "Pro lernt seine eigene Null-am-Zähler-Regelung und stellt sie nach, ohne dass du etwas einstellen musst. Je Situation (ruhig, wechselnde Sonne, große Lasten) ändert es einen Regelwert um einen kleinen Schritt (innerhalb sicherer Grenzen). Der Schritt bleibt nur, wenn 6 Stunden mit dem neuen Wert mindestens 2 Punkte besser sind als 6 Stunden mit dem alten, zweimal nacheinander; sonst geht er zurück. Bringen 4 Versuche in Folge nichts Besseres und hat Pro mindestens 14 Tage gelernt, ist die Regelung abgestimmt; es probiert ruhig weiter (24 Stunden Pause nach jedem Versuch). Pro lernt laufend und geht so mit den Jahreszeiten mit. Hält es das Netz merklich weniger straff, sucht es neu. Nie während das Auto lädt oder bei Bezug mit Absicht. Jede Änderung steht hier mit was, warum und Wirkung.")
    nomhist = t(
        "Per afgelopen uur, nieuwste eerst: hoe strak het net bij 0 W bleef (gemeten t.o.v. 0 W, alleen de tijd dat Pro regelde, niet de tijd dat Pro bewust liet afnemen). "
        "<b>Oordeel</b>: groen ≥ 75 % binnen ±50 W, oranje ≥ 50 %, rood < 50 %. "
        "<b>Gem. net</b>: gemiddeld netvermogen (negatief = teruglevering). <b>Pieken</b>: keer dat het net meer dan 300 W afweek. <b>Schomm.</b>: hoe vaak het setpoint heen en weer schoot. "
        "<b>Plan</b>: de plan-acties dat uur (O = eigen gebruik, Z = laden met zon, H = hold). <b>Auto</b>: of de auto dat uur laadde. "
        "<b>Toestand</b>: of Pro aan het leren was (lerend, afgesteld, opnieuw lerend). <b>Leerstap</b>: welke regelwaarde Pro aan het bijstellen was. "
        "De samenvatting bovenaan weegt elk uur naar de duur. Uitschakelen via Instellingen › Sturen en regels › Meer: Uurgeschiedenis bewaren. Bij herstart is het lopende uur kwijt.",
        "Per finished hour, newest first: how tight the grid stayed at 0 W (measured against 0 W, only while Pro regulated, not while Pro let the grid supply on purpose). "
        "<b>Rating</b>: green ≥ 75 % within ±50 W, orange ≥ 50 %, red < 50 %. "
        "<b>Avg grid</b>: average grid power (negative = feed-in). <b>Peaks</b>: times the grid strayed more than 300 W. <b>Swings</b>: how often the set-point swung back and forth. "
        "<b>Plan</b>: plan actions that hour (O = own use, Z = charging with solar, H = hold). <b>Car</b>: whether the car charged that hour. "
        "<b>State</b>: whether Pro was learning (learning, tuned, re-learning). <b>Step</b>: which regulation value Pro was adjusting. "
        "The summary at the top weighs each hour by its duration. Disable via Settings › Control and rules › More: Keep the hourly history. The running hour is lost on a restart.",
        "Pro abgeschlossener Stunde, neueste zuerst: wie straff das Netz bei 0 W blieb (gemessen gegen 0 W, nur während Pro regelte, nicht während Pro das Netz absichtlich liefern ließ). "
        "<b>Bewertung</b>: grün ≥ 75 % innerhalb ±50 W, orange ≥ 50 %, rot < 50 %. "
        "<b>Ø Netz</b>: durchschnittliche Netzleistung (negativ = Einspeisung). <b>Spitzen</b>: Male, die das Netz mehr als 300 W abwich. <b>Schwank.</b>: wie oft der Sollwert hin und her schwang. "
        "<b>Plan</b>: Planaktionen in der Stunde (O = Eigenverbrauch, Z = Laden mit Sonne, H = Halten). <b>Auto</b>: ob das Auto in dieser Stunde geladen hat. "
        "<b>Zustand</b>: ob Pro lernte (lernend, eingestellt, neu lernend). <b>Schritt</b>: welchen Regelwert Pro anpasste. "
        "Die Zusammenfassung oben gewichtet jede Stunde nach ihrer Dauer. Deaktivieren über Einstellungen › Steuern und Regeln › Mehr: Stundenhistorie aufbewahren. Die laufende Stunde geht bei einem Neustart verloren.")
    texts = {
        "tuner": tuner, "core": core, "nomhist": nomhist, "months": periods, "days": periods,
        "summary": t("Links wat het is, rechts de stand van nu. Bedragen zijn altijd het verschil met Nul op de Meter: groen met een plus is beter, oranje met een min is minder goed. Leren is nooit klaar: de eerste 3 dagen 'aan het leren', daarna tot 7 dagen 'grof geleerd', dan 'continu leren'. Een aantekening zegt waar de werkelijkheid afwijkt van wat Nul op de Meter aanneemt (auto aan de lader, batterij of meting onbekend).",
                     "On the left what it is, on the right the state now. Amounts are always the difference with Zero Grid: green with a plus is better, orange with a minus is worse. Learning is never done: the first 3 days 'learning', then until 7 days 'roughly learned', then 'learning continuously'. A note says where reality departs from what Zero Grid assumes (car on the charger, battery or measurement unknown).",
                     "Links was es ist, rechts der Stand jetzt. Beträge sind immer der Unterschied zu Null am Zähler: grün mit Plus ist besser, orange mit Minus ist schlechter. Lernen ist nie fertig: die ersten 3 Tage 'lernt', dann bis 7 Tage 'grob gelernt', dann 'lernt laufend'. Ein Hinweis sagt, wo die Wirklichkeit von dem abweicht, was Null am Zähler annimmt (Auto an der Ladestation, Batterie oder Messung unbekannt)."),
        "plan": t("Eerst hoeveel kwartieren Pro welke actie kiest, daarna de komende kwartieren: prijs, verwachte zon, wat Pro doet, wat Nul op de Meter zou doen en hoeveel lading Pro dan heeft.",
                  "First how many quarters Pro chooses which action, then the coming quarters: price, expected solar, what Pro does, what Zero Grid would do and how much charge Pro then has.",
                  "Erst wie viele Viertelstunden Pro welche Aktion wählt, dann die kommenden Viertelstunden: Preis, erwartete Sonne, was Pro tut, was Null am Zähler täte und wie viel Ladung Pro dann hat."),
        "batteries": t("Per batterij: de lading nu, het vermogen (plus = laden, min = ontladen), de grenzen, de bruikbare kWh, wat Pro nu doet en of Pro hem stuurt.",
                       "Per battery: the charge now, the power (plus = charging, minus = discharging), the limits, the usable kWh, what Pro does now and whether Pro steers it.",
                       "Pro Batterie: die Ladung jetzt, die Leistung (Plus = laden, Minus = entladen), die Grenzen, die nutzbaren kWh, was Pro jetzt tut und ob Pro sie steuert."),
        "sources": t("Welke sensoren Pro leest, waar de waarde vandaan komt (eigen meting of via een ander systeem) en of ze actueel zijn. Oranje = niet actueel of ontbreekt.",
                     "Which sensors Pro reads, where the value comes from (own measurement or via another system) and whether they are current. Orange = not current or missing.",
                     "Welche Sensoren Pro liest, woher der Wert kommt (eigene Messung oder über ein anderes System) und ob sie aktuell sind. Orange = nicht aktuell oder fehlt."),
        "actions": t("Bovenaan of Pro stuurt en wat het blokkeert. Daaronder de laatste opdrachten die Pro aan de batterijen gaf, nieuwste eerst, met de reden. Standaard staan de nieuwste 10 er; 'Toon alles' klapt de rest uit.",
                     "At the top whether Pro steers and what blocks it. Below the last commands Pro gave the batteries, newest first, with the reason. The newest 10 show by default; 'Show all' opens the rest.",
                     "Oben, ob Pro steuert und was es blockiert. Darunter die letzten Befehle, die Pro den Batterien gab, neueste zuerst, mit dem Grund. Standardmäßig die neuesten 10; 'Alles zeigen' klappt den Rest aus."),
        "settings": t("De instellingen waarmee Pro nu rekent. Alleen lezen; aanpassen doe je onder Instellingen in de app.",
                      "The settings Pro now calculates with. Read only; you change them under Settings in the app.",
                      "Die Einstellungen, mit denen Pro jetzt rechnet. Nur lesen; ändern kannst du sie unter Einstellungen in der App."),
        "runtime": t("De versies, wanneer het plan voor het laatst is berekend en hoe Pro denkt: de reserve, wat er aan het eind van het plan in de batterij zit en vanaf welke latere prijs laden van het net loont. Onderaan of elke rekeneenheid gezond is.",
                     "The versions, when the plan was last calculated and how Pro thinks: the reserve, what is in the battery at the end of the plan and from which later price charging from the grid pays. At the bottom whether every calculation unit is healthy.",
                     "Die Versionen, wann der Plan zuletzt berechnet wurde und wie Pro denkt: die Reserve, was am Ende des Plans in der Batterie ist und ab welchem späteren Preis Laden aus dem Netz sich lohnt. Unten, ob jede Recheneinheit gesund ist."),
    }
    body = texts.get(key)
    if not body:
        return ""
    return f'<details class="hl"><summary><span class="i">(i)</span>{t("Hoe lees je dit?", "How to read this?", "Wie liest du das?")}</summary><p>{body}</p></details>'


_NAAM = re.compile(r"gebruiker: .*?(?=(?: \(contract naar [a-z_]+\))?(?:$|; ))", re.S)  # "door gebruiker: <naam>", with "; why" or "(contract naar ...)" behind it


def _zonder_namen(v: Any) -> Any:
    """The report is downloaded and shared: who did something stays ("gebruiker"), the name of that user does not. Home Assistant itself (log, sensor) keeps the name."""
    if isinstance(v, str):
        return _NAAM.sub("gebruiker", v)
    if isinstance(v, dict):
        return {k: _zonder_namen(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [_zonder_namen(x) for x in v]
    return v


SAMEN_DELEN = {"geen_plan": ("Geen plan", "No plan", "Kein Plan"), "batterij_weg": ("Batterij weg", "Battery gone", "Batterie weg"), "sturen": ("Sturen", "Steer", "Steuern"), "modus": ("Modus", "Mode", "Modus"),
               "dit_contractjaar": ("Dit contractjaar", "This contract year", "Dieses Vertragsjahr"), "dit_kalenderjaar": ("Dit kalenderjaar", "This calendar year", "Dieses Kalenderjahr"),
               "verbruik_leren": ("Verbruik leren", "Learning use", "Verbrauch lernen"), "vergeleken": ("Vergeleken kwartieren vandaag", "Compared quarters today", "Verglichene Viertelstunden heute"),
               "aantekening": ("Aantekening", "Note", "Hinweis")}


def render_html(data: dict[str, Any], meta: dict[str, Any], vang: dict[str, Any] | None = None) -> str:
    """The report page. ``data``: the views of the coordinator (plan, shadow, total, battery, live, uitvoering, bronnen, *_health). ``meta``: name, created (ISO),
    version, lang, tz, ha_version, filename. ``vang``: when given, the rows of the summary and of "How it runs" are also put in it, for the shared report (ems_rapport.py)."""
    data = _zonder_namen(data)
    p = Page(str(meta.get("lang") or "en"), str(meta.get("tz") or "UTC"))
    t = p.t
    plan, shadow, total = _dct(data.get("plan")), _dct(data.get("shadow")), _dct(data.get("total"))
    live, uitv, bron = _dct(data.get("live")), _dct(data.get("uitvoering")), _dct(data.get("bronnen"))
    inst = _dct(plan.get("instellingen"))
    soort_contract = {"dynamisch": t("dynamisch", "dynamic", "dynamisch"), "vast": t("vast", "fixed", "fest")}.get(str(inst.get("contract")), str(inst.get("contract") or "–"))  # the stored value is Dutch
    days = merged_days(total)
    today = str(shadow.get("dag") or "")
    cj = _dct(total.get("contractjaar"))
    steer = uitv.get("actief") == "sturen"
    pts = [x for x in _lst(plan.get("punten")) if isinstance(x, list) and len(x) >= 8]
    ref = {int(x[0]): x for x in _lst(plan.get("referentie")) if isinstance(x, list) and len(x) >= 3}
    vg = _dct(plan.get("vergelijking"))
    acts = ACTIONS[p.lang]
    sections: list[tuple[str, str, str]] = []  # id, heading, html

    # ---- summary
    today_row = next((x for x in days if x["d"] == today), None)
    since = [x for x in days if not cj.get("vanaf") or x["d"] >= str(cj.get("vanaf"))]
    notes = _dct(shadow.get("aantekeningen"))
    note_txt = []
    if (notes.get("auto") or 0) > 0:
        note_txt.append(t(f"{notes['auto']} kwartieren met de auto aan de lader", f"{notes['auto']} quarters with the car on the charger", f"{notes['auto']} Viertelstunden mit dem Auto an der Ladestation"))
    n_niet = int(shadow.get("niet_vergeleken") or 0)  # quarters of today that are not in the comparison, each counted once
    een = n_niet == 1
    regel_niet = n_niet > 0 and n_niet / (n_niet + int(shadow.get("vergeleken") or 0)) > 0.10 and not _dct(plan.get("geen_prijzen"))  # then the calm line under the summary says it
    if n_niet > 0 and not regel_niet:  # said once: here or in that line
        note_txt.append(t(f"{n_niet} {'kwartier telt' if een else 'kwartieren tellen'} vandaag niet mee", f"{n_niet} {'quarter-hour' if een else 'quarter-hours'} not included today",
                          f"{n_niet} {'Viertelstunde zählt' if een else 'Viertelstunden zählen'} heute nicht mit"))
    first = pts[0] if pts else None
    rows = [
        (t("Modus", "Mode", "Modus"), f'<span class="{"ok" if steer else "mut"}">{t("Sturen", "Steer", "Steuern") if steer else t("Schaduw", "Shadow", "Schatten")}</span>'),
        (t("Komend kwartier", "Coming quarter", "Kommende Viertelstunde"), acts.get(str(first[6]), "–") if first else t("Nog geen plan", "No plan yet", "Noch kein Plan")),
        (t("Voordeel vandaag (t.o.v. Nul op de Meter)", "Benefit today (versus Zero Grid)", "Vorteil heute (gegenüber Null am Zähler)"), p.eur_dag(today_row["total"]) if today_row else "–"),
        (t("Voordeel totaal", "Benefit total", "Vorteil gesamt"), f"{p.eur(sum(x['total'] for x in days))} · {len(days)} {t('dagen', 'days', 'Tage')}" if days else t("nog geen data", "no data yet", "noch keine Daten")),
        (t("Dit contractjaar", "This contract year", "Dieses Vertragsjahr") if cj.get("bekend") else t("Dit kalenderjaar", "This calendar year", "Dieses Kalenderjahr"),
         f"{p.eur(sum(x['total'] for x in since))} · {t('sinds', 'since', 'seit')} {p.d(str(cj.get('vanaf')))}" if since else "–"),
        (t("Plan tot einde prijzen", "Plan until the end of the prices", "Plan bis Preisende"), p.eur(vg.get("voordeel")) if vg else "–"),
        (t("Verbruik leren", "Learning use", "Verbrauch lernen"), learning(p, plan)),
        (t("Contract", "Contract", "Vertrag"), f"{escape(soort_contract)} · {escape(str(inst.get('land') or '').upper())}"),
        (t("Vergeleken kwartieren vandaag", "Compared quarters today", "Verglichene Viertelstunden heute"), f"{int(shadow.get('vergeleken') or 0)}/96" if shadow.get("vergeleken") is not None else "–"),
        (t("Aantekening", "Note", "Hinweis"), escape("; ".join(note_txt))),
        (t("Gemaakt op", "Made on", "Erstellt am"), escape(str(meta.get("created") or "–"))[:16].replace("T", " ")),
    ]
    pi = _dct(plan.get("prijsbron_info"))
    if pi.get("sensor"):  # (1.0.9) which price source is read, with its first and last quarter
        rows.append((t("Prijsbron", "Price source", "Preisquelle"), escape(f"{pi['sensor']} · " + t(f"eerste kwartier {pi.get('eerste')}, laatste {pi.get('laatste')}", f"first quarter {pi.get('eerste')}, last {pi.get('laatste')}", f"erste Viertelstunde {pi.get('eerste')}, letzte {pi.get('laatste')}"))))
    st_ = _dct(uitv.get("sturing"))  # (21-12-2026) Steer is on but Pro steers no battery (or only part): the line at the top, with the reason per battery
    tot_, ges_ = int(_f(st_.get("totaal")) or 0), int(_f(st_.get("gestuurd")) or 0)
    sturing_fout = steer and tot_ > 0 and ges_ < tot_
    sturing_zin = ""
    if sturing_fout:
        kop_ = t("Pro stuurt geen batterij", "Pro steers no battery", "Pro steuert keine Batterie") if ges_ == 0 else t(f"Pro stuurt {ges_} van {tot_} batterijen", f"Pro steers {ges_} of {tot_} batteries", f"Pro steuert {ges_} von {tot_} Batterien")
        sturing_zin = kop_ + ": " + meldingen.niet_gestuurd(p.lang, st_.get("niet"))
        rows.insert(0, (t("Sturen", "Steer", "Steuern"), f'<span class="bad">{escape(sturing_zin)}</span>'))
    zonder = [str(z.get("naam") or z.get("id")) for z in _lst(plan.get("zonder")) if isinstance(z, dict)]
    if zonder:  # (1.1.2) one of several batteries is gone: the plan goes on with the other ones
        rows.insert(0, (t("Batterij weg", "Battery gone", "Batterie weg"), escape(", ".join(zonder) + t(": Pro plant met de overige batterijen en rekent een nieuw plan zodra hij terug is", ": Pro plans with the other batteries and calculates a new plan as soon as it is back", ": Pro plant mit den anderen Batterien und berechnet sofort einen neuen Plan, sobald sie zurück ist"))))
    gp = _dct(plan.get("geen_prijzen"))
    if gp:  # why there is no plan and what to do
        rows.insert(0, (t("Geen plan", "No plan", "Kein Plan"), escape(str(gp.get(p.lang) or gp.get("en") or ""))))
    for z in _lst(bron.get("pauze")):  # the batteries the user put on pause: named here, they count in nothing else
        if not isinstance(z, dict):
            continue
        ts = _f(z.get("sinds"))
        sinds = "" if ts is None else " " + t("sinds", "since", "seit") + " " + p.d(datetime.fromtimestamp(ts, p.tz).date().isoformat())
        rows.insert(0, (escape(str(z.get("naam") or z.get("id"))), escape(t("op pauze", "paused", "pausiert") + sinds)))
    if vang is not None:  # which rows are shared: what Pro already shares as a value of its own, and what names a sensor, is left out
        ids = {t(*woorden): i for i, woorden in SAMEN_DELEN.items()}
        vang["samenvatting"] = [(ids[lbl], lbl, html) for lbl, html in rows if lbl in ids]
        vang["contractjaar_eur"] = sum(x["total"] for x in since) if since else None
    sections.append(("summary", t("Samenvatting", "Summary", "Zusammenfassung"), _kv(rows)))

    # ---- (1.1.0) the solar forecast adjusted with the measurement, the check of the feed-in price, the hidden options that are on, the experiment "car from the home battery"
    zb = _dct(plan.get("zon_bijstelling"))
    if zb and zb.get("voorspeld_kwh") is not None:
        gem_d, voor_d = _f(zb.get("tot_nu_kwh")), _f(zb.get("voorspeld_tot_nu_kwh"))
        if gem_d is None or voor_d is None:  # an older plan without the numbers of the main card
            gem_d, voor_d = _f(zb.get("gemeten_kwh")), _f(zb.get("voorspeld_kwh"))
        tot_nu = t(f"Vandaag tot nu toe {p.n(gem_d, 1)} kWh gemeten, {p.n(voor_d, 1)} kWh voorspeld. ", f"Today so far {p.n(gem_d, 1)} kWh measured, {p.n(voor_d, 1)} kWh forecast. ",
                   f"Heute bisher {p.n(gem_d, 1)} kWh gemessen, {p.n(voor_d, 1)} kWh prognostiziert. ")
        if zb.get("actief"):
            zb_txt = tot_nu + t(f"Bijgesteld: de rest van vandaag telt met ×{p.n(zb.get('factor'), 2)}.", f"Adjusted: the rest of today counts ×{p.n(zb.get('factor'), 2)}.", f"Angepasst: der Rest des Tages zählt ×{p.n(zb.get('factor'), 2)}.")
        elif zb.get("verhouding") is None:
            zb_txt = tot_nu + t("Nog te weinig zon om te vergelijken; Pro past pas aan als er genoeg gemeten is.", "Too little sun yet to compare; Pro only adjusts when enough has been measured.",
                                "Noch zu wenig Sonne zum Vergleichen; Pro passt erst an, wenn genug gemessen wurde.")
        else:
            zb_txt = tot_nu + t("Niet bijgesteld: Pro past pas aan bij meer dan 25 % verschil.", "Not adjusted: Pro only adjusts from 25 % difference.", "Nicht angepasst: Pro passt erst ab 25 % Abweichung an.")
        sections.append(("zonbijstelling", t("Zonvoorspelling bijgesteld met de meting", "Solar forecast adjusted with the measurement", "Solarprognose mit der Messung angepasst"), f"<p>{escape(zb_txt)}</p>"))
    tp = _dct(plan.get("terugprijs"))
    if tp.get("sensor"):
        tp_zonder = (_f(tp.get("eigen_ct")) or 0.0) - (_f(tp.get("saldering_ct")) or 0.0)  # Pro's own price without the saldering (energy tax and VAT): what the supplier shows
        if tp.get("blijvend"):
            tp_txt = t(f"De terugleverprijs van je leverancier ({p.n(tp.get('leverancier_ct'), 1)} ct) wijkt blijvend af van wat Pro uitrekent ({p.n(tp_zonder, 1)} ct): gemiddeld {p.n(tp.get('gem_verschil_ct'), 1)} ct per kWh. Controleer de contractinstellingen. Pro blijft met zijn eigen prijs rekenen.",
                       f"The feed-in price of your supplier ({p.n(tp.get('leverancier_ct'), 1)} ct) keeps differing from what Pro calculates ({p.n(tp_zonder, 1)} ct): {p.n(tp.get('gem_verschil_ct'), 1)} ct per kWh on average. Check the contract settings. Pro keeps using its own price.",
                       f"Der Einspeisepreis deines Anbieters ({p.n(tp.get('leverancier_ct'), 1)} ct) weicht dauerhaft von Pros Berechnung ({p.n(tp_zonder, 1)} ct) ab: durchschnittlich {p.n(tp.get('gem_verschil_ct'), 1)} ct pro kWh. Prüfe die Vertragseinstellungen. Pro rechnet weiter mit dem eigenen Preis.")
        elif tp.get("door_saldering"):
            tp_txt = t(f"Verschil door salderen, geen fout: je leverancier toont {p.n(tp.get('leverancier_ct'), 1)} ct zonder btw en zonder de teruggave van energiebelasting; Pro rekent die allebei wel mee ({p.n(tp.get('eigen_ct'), 1)} ct, tot en met 31-12-2026). Salderen stopt op 1-1-2027; daarna vergoedt je leverancier tot 2030 minstens 50 % van het kale leveringstarief.",
                       f"Difference because of net metering (salderen), not a fault: your supplier shows {p.n(tp.get('leverancier_ct'), 1)} ct without VAT and without the energy tax given back; Pro does count both ({p.n(tp.get('eigen_ct'), 1)} ct, up to and including 31-12-2026). Net metering stops on 1-1-2027; after that your supplier pays at least 50 % of the bare supply tariff until 2030.",
                       f"Unterschied durch Saldierung, kein Fehler: dein Anbieter zeigt {p.n(tp.get('leverancier_ct'), 1)} ct ohne MwSt. und ohne die Rückerstattung der Energiesteuer; Pro rechnet beides mit ({p.n(tp.get('eigen_ct'), 1)} ct, bis einschließlich 31.12.2026). Die Saldierung endet am 1.1.2027; danach vergütet dein Anbieter bis 2030 mindestens 50 % des reinen Liefertarifs.")
        else:
            tp_txt = t(f"Leverancier {p.n(tp.get('leverancier_ct'), 1)} ct, Pro {p.n(tp_zonder, 1)} ct (nu). Geen blijvend verschil.", f"Supplier {p.n(tp.get('leverancier_ct'), 1)} ct, Pro {p.n(tp_zonder, 1)} ct (now). No lasting difference.",
                       f"Anbieter {p.n(tp.get('leverancier_ct'), 1)} ct, Pro {p.n(tp_zonder, 1)} ct (jetzt). Kein dauerhafter Unterschied.")
        sections.append(("terugprijs", t("Controle terugleverprijs", "Check of the feed-in price", "Kontrolle des Einspeisepreises"), f"<p>{escape(tp_txt)}</p>"))
    lb = _dct(plan.get("lab"))
    if lb.get("aan"):
        sections.append(("lab", t("Verborgen opties die aan staan", "Hidden options that are on", "Aktive versteckte Optionen"), "<p>" + escape(", ".join(str(x) for x in _lst(lb.get("aan")))) + (f" · {int(lb.get('terug_kwartieren') or 0)} " + t("kwartieren mogen terugleveren", "quarters may sell", "Viertelstunden dürfen einspeisen") if lb.get("terug_kwartieren") is not None else "") + "</p>"))
    vv = _dct(plan.get("vrij_voor_auto"))
    if vv:
        redenen = {"vrij": t("er is iets vrij", "there is something free", "es ist etwas frei"), "te_weinig": t("te weinig over voor het huis", "too little left for the house", "zu wenig übrig für das Haus"),
                   "niet_voordelig": t("bewaren is voordeliger", "keeping it is cheaper", "Behalten ist günstiger"), "geen_zonverwachting": t("geen zonverwachting", "no solar forecast", "keine Solarprognose"),
                   "zon_morgen_te_laag": t(f"zon morgen te laag ({p.n(vv.get('zon_morgen_kwh'), 1)} kWh verwacht)", f"sun tomorrow too low ({p.n(vv.get('zon_morgen_kwh'), 1)} kWh expected)", f"Sonne morgen zu niedrig ({p.n(vv.get('zon_morgen_kwh'), 1)} kWh erwartet)"),
                   "verkopen_gaat_voor": t("later verkopen levert meer op", "selling later earns more", "späteres Verkaufen bringt mehr"), "wacht_op_prijzen": t("wacht op de prijzen van morgen", "waiting for tomorrow's prices", "wartet auf die Preise von morgen"),
                   "prijs_onvolledig": t("de prijs is niet volledig ingevuld", "the price is not filled in completely", "der Preis ist nicht vollständig angegeben"),
                   "geen_venster": t("geen nachtvenster ingesteld", "no night window set", "kein Nachtfenster eingestellt")}
        if vv.get("waarde") is None:
            vrows = [(t("Stand", "State", "Stand"), escape(str(vv.get("geblokkeerd") or "–")))]
        else:
            vrows = [(t("Vrij voor de auto", "Free for the car", "Frei für das Auto"), f"{p.n(vv.get('waarde'), 2)} kWh"),
                     (t("Tijd", "Time", "Zeit"), f"{escape(str(vv.get('van') or '')[11:16])} – {escape(str(vv.get('tot') or '')[11:16])}"),
                     (t("Hoogste vermogen", "Highest power", "Höchste Leistung"), f"{p.n(vv.get('vermogen_w'), 0)} W"),
                     (t("Loont vanaf", "Pays off from", "Lohnt sich ab"), f"{p.n(vv.get('prijs_grens'), 1)} ct" if vv.get("prijs_grens") is not None else "–"),
                     (t("Inhoud boven de ondergrens", "Energy above the minimum", "Energie über dem Minimum"), f"{p.n(vv.get('boven_kwh'), 2)} kWh" if vv.get("boven_kwh") is not None else "–"),
                     (t("Huis tot de zon", "House until the sun", "Haus bis zur Sonne"), f"{p.n(vv.get('huis_tot_zon_kwh'), 2)} kWh" if vv.get("huis_tot_zon_kwh") is not None else "–"),
                     (t("Zon vult morgen aan", "Sun refills tomorrow", "Sonne füllt morgen nach"), f"{p.n(vv.get('zon_vult_kwh'), 2)} kWh" if vv.get("zon_vult_kwh") is not None else "–"),
                     (t("Waarom", "Why", "Warum"), escape(str(redenen.get(str(vv.get("reden")), vv.get("reden") or "–"))))]
        pk = [x for x in _lst(vv.get("per_kwartier")) if isinstance(x, dict)]
        tab = ""
        if pk:
            tab = _table([t("tijd", "time", "Zeit"), "kWh", "W"], [[escape(str(x.get("from") or "")[11:16]), p.n(x.get("kwh"), 2), p.n(x.get("w"), 0)] for x in pk], p)
        stuurt = vv.get("stand") == "sturen"
        wr = vv.get("stand_reden")
        nietr = {"experiment_uit": t("het experiment staat uit", "the experiment is off", "das Experiment ist aus"), "schaduw": t("Pro staat niet op Sturen (Schaduw)", "Pro is not on Steer (Shadow)", "Pro steht nicht auf Steuern (Schatten)"),
                 "buiten_venster": t("buiten het nachtvenster", "outside the night window", "außerhalb des Nachtfensters"), "auto_laadt_niet": t("de auto laadt nu niet", "the car is not charging now", "das Auto lädt gerade nicht"),
                 "geen_meting": t("geen bruikbare meting van het huis of de auto", "no usable measurement of the house or the car", "keine brauchbare Messung von Haus oder Auto"), "geen_vrijgave": t("er is niets vrijgegeven", "nothing is released", "es ist nichts freigegeben"),
                 "vrijgave_oud": t("de vrijgave is ouder dan 30 minuten", "the release is older than 30 minutes", "die Freigabe ist älter als 30 Minuten"), "vrijgave_niet_gezond": t("de gedeelde waarde is niet gezond", "the shared value is not healthy", "der geteilte Wert ist nicht gesund"),
                 "geen_kwartier": t("dit kwartier staat niet in het laadplan van de auto", "this quarter is not in the charge plan of the car", "dieses Viertel steht nicht im Ladeplan des Autos"), "op": t("de vrijgegeven kWh zijn op", "the released kWh are used up", "die freigegebenen kWh sind aufgebraucht"),
                 "fout": t("een fout bij het beslissen", "a fault while deciding", "ein Fehler beim Entscheiden")}
        au = _dct(vv.get("auto"))
        vrows.insert(0, (t("Werking", "Mode", "Betrieb"), escape(t("sturen: Pro laat de batterij echt ontladen voor huis en auto", "steering: Pro really lets the battery discharge for the house and the car", "steuern: Pro lässt die Batterie wirklich für Haus und Auto entladen") if stuurt
                                                              else t("kijken: Pro rekent en deelt alleen", "watching: Pro only calculates and shares", "beobachten: Pro rechnet und teilt nur") + (f" ({nietr.get(str(wr), wr)})" if wr else ""))))
        tl = _dct(vv.get("teller"))
        if stuurt and tl:
            vrows.insert(1, (t("Uit de batterij voor de auto vannacht", "From the battery for the car tonight", "Aus der Batterie für das Auto heute Nacht"), f"{p.n(tl.get('gebruikt_kwh'), 2)} / {p.n(tl.get('budget_kwh'), 2)} kWh"))
        if stuurt and au:
            vrows.insert(2, (t("Nu", "Now", "Jetzt"), escape(t("de batterij ontlaadt mede voor de auto", "the battery discharges for the car too", "die Batterie entlädt auch für das Auto") if au.get("bezig") else nietr.get(str(au.get("reden_niet")), str(au.get("reden_niet") or "–")))))
        kop = t("Auto uit de thuisbatterij (experiment, stuurt)", "Car from the home battery (experiment, steering)", "Auto aus dem Heimspeicher (Experiment, steuert)") if stuurt else t("Auto uit de thuisbatterij (experiment, meekijken)", "Car from the home battery (experiment, watching only)", "Auto aus dem Heimspeicher (Experiment, nur Beobachtung)")
        nota = t("Het huis gaat voor. In de vrijgegeven kwartieren, als EV-Control Pro de auto uit de thuisbatterij plant, ontlaadt de batterij ook voor de auto, tot het vrijgegeven vermogen en de vrijgegeven kWh.", "The house goes first. In the released quarters, when EV-Control Pro plans the car from the home battery, the battery also discharges for the car, up to the released power and the released kWh.", "Das Haus geht vor. In den freigegebenen Vierteln, wenn EV-Control Pro das Auto aus dem Heimspeicher plant, entlädt die Batterie auch für das Auto, bis zur freigegebenen Leistung und den freigegebenen kWh.") if stuurt else t("Pro rekent alleen. De auto krijgt nu niets uit de batterij.", "Pro only calculates. The car gets nothing from the battery now.", "Pro rechnet nur. Das Auto bekommt jetzt nichts aus dem Speicher.")
        sections.append(("auto_batterij", kop, f'<p class="mut">{nota}</p>' + _kv(vrows) + tab))

    # ---- per month and per day (newest first, trend straight after the label)
    if days:
        mrows = _group(days, lambda d: d[:7])
        sections.append(("months", t("Per maand", "Per month", "Pro Monat"), _periods_table(p, mrows, t("maand", "month", "Monat"), lambda k: escape(k), t("dagen", "days", "Tage"))))
        wk = sorted(days, key=lambda x: x["d"])[-7:]
        wk_html = (f'<p><b>{t("Laatste 7 dagen", "Last 7 days", "Letzte 7 Tage")}: {p.eur(sum(float(x["total"]) for x in wk))}</b> '
                   f'<span class="mut">({t("netverschil", "grid", "Netz")} {p.eur(sum(float(x["cash"]) for x in wk))}, {t("opslag", "storage", "Speicher")} {p.eur(sum(float(x["stock"]) for x in wk))})</span></p>'
                   f'<p class="mut">{t("Laden en gebruiken kunnen over twee dagen lopen: Pro laadt vaak in de nacht of op een zonnige dag en gebruikt de energie pas de dag erna. Een enkele dag kan daardoor laag of negatief zijn; het totaal over meerdere dagen zegt meer.", "Charging and using can run over two days: Pro often charges at night or on a sunny day and only uses the energy the day after. A single day can therefore be low or negative; the total over several days says more.", "Laden und Verbrauchen können über zwei Tage laufen: Pro lädt oft nachts oder an einem sonnigen Tag und nutzt die Energie erst am Tag danach. Ein einzelner Tag kann deshalb niedrig oder negativ sein; die Summe über mehrere Tage sagt mehr.")}</p>')
        sections.append(("days", t("Per dag (nieuwste eerst)", "Per day (newest first)", "Pro Tag (neueste zuerst)"),
                         wk_html + _periods_table(p, [{"k": x["d"], "n": x["q"], "cash": x["cash"], "stock": x["stock"], "total": x["total"]} for x in days], t("dag", "day", "Tag"), p.d, t("kwartieren", "quarters", "Viertelst."), dag=True)))
    else:
        sections.append(("months", t("Per maand", "Per month", "Pro Monat"), f'<p class="mut">{t("Nog geen data: de eerste dag verschijnt na de eerste vergelijking.", "No data yet: the first day appears after the first comparison.", "Noch keine Daten: der erste Tag erscheint nach dem ersten Vergleich.")}</p>'))

    # ---- the core work: does Pro do its two tasks, per day, newest first, the trend straight after the label
    leer = _dct(uitv.get("nom_leren"))
    sections.append(("core", t("Doet Pro zijn kernwerk?", "Does Pro do its core work?", "Macht Pro seine Kernarbeit?"), _leer_line(p, leer) + _core_table(p, _lst(uitv.get("nom_dagen")), days)))
    if leer:
        sections.append(("tuner", t("Logboek van de regeling", "Log of the regulation", "Protokoll der Regelung"), _leer_log(p, leer)))

    # ---- hourly NOM quality
    nom_sens = _dct(data.get("nom_leren"))
    sections.append(("nomhist", t("Nul op de Meter per uur", "Zero Grid per hour", "Null am Zähler pro Stunde"), _hour_table(p, nom_sens)))

    # ---- plan: the pattern (how many quarters of each action) before the coming quarters
    if pts:
        counts: dict[str, int] = {}
        for x in pts:
            counts[str(x[6])] = counts.get(str(x[6]), 0) + 1
        pat = _kv([(acts.get(k, k), f"{v} {t('kwartieren', 'quarters', 'Viertelstunden')}") for k, v in sorted(counts.items(), key=lambda kv: -kv[1])])
        nxt = _table([t("tijd", "time", "Zeit"), t("prijs (ct)", "price (ct)", "Preis (ct)"), t("zon (kW)", "solar (kW)", "Solar (kW)"), "Pro", "Nul op de Meter", t("lading Pro (kWh)", "charge Pro (kWh)", "Ladung Pro (kWh)")],
                     [[p.hm(x[0]), p.n(float(x[1]) * 100, 1), p.n(float(x[4]) * 4, 2), acts.get(str(x[6]), "–"), acts.get(str(ref[int(x[0])][1]), "–") if int(x[0]) in ref else "–", p.n(x[7], 2)] for x in pts[:PLAN_SHOWN]], p)
        sections.append(("plan", t("Plan", "Plan", "Plan"), pat + f'<h3 style="font-size:13px;margin:14px 0 4px">{t("Komende kwartieren", "Coming quarters", "Kommende Viertelstunden")}</h3>' + nxt))

    # ---- batteries per unit
    units = [u for u in _lst(live.get("eenheden")) if isinstance(u, dict)]
    prof_unit = {str(r.get("unit")): r for r in _lst(_dct(bron.get("gevonden")).get("batterij_profielen")) if isinstance(r, dict) and r.get("unit")}

    def _model(u: dict[str, Any]) -> str:  # (1.1.2) the profile Pro recognised for this battery
        x = str(_dct(prof_unit.get(str(u.get("id")), {}).get("profiel_info")).get("label") or t("onbekend", "unknown", "unbekannt"))
        x = x.replace("(versie onbekend)", t("(versie onbekend)", "(version unknown)", "(Version unbekannt)")).replace("via de officiële integratie", t("via de officiële integratie", "through the official integration", "über die offizielle Integration"))
        return escape(x)

    def _integratie(u: dict[str, Any]) -> str:  # (1.1.2) the integration that reads this battery
        return escape(str(prof_unit.get(str(u.get("id")), {}).get("integratie") or "–"))

    def _temp(u: dict[str, Any]) -> str:  # (1.1.2) the cell temperature, or "no sensor" with the reason
        if u.get("temp_sensor"):
            return f"{p.n(u.get('temp_c'), 1)} °C" if _f(u.get("temp_c")) is not None else t("geen waarde", "no value", "kein Wert")
        reden = {"profiel": t("Pro kent bij dit profiel geen temperatuursensor", "Pro knows no temperature sensor for this profile", "Pro kennt für dieses Profil keinen Temperatursensor"),
                 "uit": t("de sensor staat uit in de integratie", "the sensor is switched off in the integration", "der Sensor ist in der Integration deaktiviert"),
                 "niet_gevonden": t("niet gevonden bij dit apparaat", "not found on this device", "bei diesem Gerät nicht gefunden")}.get(str(prof_unit.get(str(u.get("id")), {}).get("temp_reden")))
        return t("geen sensor", "no sensor", "kein Sensor") + (f": {reden}" if reden else "")

    if units:
        sections.append(("batteries", t("Batterijen per eenheid", "Batteries per unit", "Batterien pro Einheit"), _table(
            [t("batterij", "battery", "Batterie"), t("lading", "charge", "Ladung"), t("vermogen", "power", "Leistung"), t("max laden / ontladen", "max charge / discharge", "max Laden / Entladen"),
             t("bruikbaar", "usable", "Nutzbar"), t("laagste–hoogste", "lowest–highest", "Niedrigste–höchste"), t("Pro doet", "Pro does", "Pro tut"), t("gestuurd", "steered", "gesteuert"), t("model", "model", "Modell"), t("celtemperatuur", "cell temperature", "Zelltemperatur"), t("integratie", "integration", "Integration")],
            [[escape(str(u.get("naam") or u.get("id") or "–")), f"{p.n(u.get('soc'), 0)} % · {p.n(u.get('nu_kwh'), 2)} kWh", f"{p.n(u.get('vermogen_w'), 0)} W",
              f"{p.n(u.get('max_laden_w'), 0)} / {p.n(u.get('max_ontladen_w'), 0)} W", f"{p.n(u.get('bruikbaar_kwh'), 2)} kWh", f"{p.n(u.get('soc_min_eigen', u.get('soc_min')), 0)}–{p.n(u.get('soc_max'), 0)} %",
              escape(str(u.get("actie") or "–")), f'<span class="{"ok" if u.get("gestuurd") else "mut"}">{t("ja", "yes", "ja") if u.get("gestuurd") else t("nee", "no", "nein")}</span>', _model(u), _temp(u), _integratie(u)] for u in units], p)))

    # ---- (15-12-2026) a battery Pro does not know: all entities of its device, anonymously (no names, no ids), so the control entities can be seen without the user typing anything
    gev = _dct(bron.get("gevonden"))
    unknown = [r for r in _lst(gev.get("batterij_profielen")) if isinstance(r, dict) and _lst(_dct(r.get("delen")).get("apparaat_entiteiten"))]
    if unknown:
        parts = []
        for i, r in enumerate(unknown, 1):
            dl = _dct(r.get("delen"))
            dev = _dct(dl.get("apparaat"))
            vs = _dct(r.get("voorstel"))
            head = " · ".join(f"{k}: {escape(str(v))}" for k, v in (("fabrikant", dev.get("fabrikant")), ("model", dev.get("model")), ("firmware", dev.get("firmware"))) if v)
            prop = ", ".join(f"{k} = {escape(str(v).split('.', 1)[0])}" for k, v in sorted(_dct(vs.get("entiteiten")).items()))
            rows_ = [[escape(str(e.get("domein") or "")), escape(str(e.get("integratie") or "")), escape(str(e.get("unique_id") or "")), escape(str(e.get("translation_key") or "")), escape(str(e.get("eenheid") or "")),
                      escape(str(e.get("min", ""))), escape(str(e.get("max", ""))), escape(str(e.get("stap", ""))), escape(", ".join(str(o) for o in _lst(e.get("opties"))))] for e in _lst(dl.get("apparaat_entiteiten")) if isinstance(e, dict)]
            parts.append(f'<h3 style="font-size:13px;margin:14px 0 4px">{t("Batterij", "Battery", "Batterie")} {i}</h3>' + (f'<div class="mut">{head}</div>' if head else "")
                         + (f'<div>{t("Voorstel van Pro", "Proposal of Pro", "Vorschlag von Pro")}: {prop}</div>' if prop else "")
                         + _table([t("soort", "kind", "Art"), t("integratie", "integration", "Integration"), "unique_id", "translation_key", t("eenheid", "unit", "Einheit"), "min", "max", t("stap", "step", "Schritt"), t("opties", "options", "Optionen")], rows_, p, limit=200))
        sections.append(("onbekend", t("Onbekende batterij: alle entiteiten van het apparaat", "Unknown battery: all entities of the device", "Unbekannte Batterie: alle Entitäten des Geräts"),
                         f'<div class="mut">{t("Anoniem: geen namen of ids. Zo kan een profiel worden gemaakt zonder dat je iets hoeft te typen.", "Anonymous: no names or ids. This lets a profile be made without you typing anything.", "Anonym: keine Namen oder IDs. So kann ein Profil erstellt werden, ohne dass du etwas tippen musst.")}</div>' + "".join(parts)))

    # ---- sources
    srcs = [x for x in _lst(bron.get("bronnen")) if isinstance(x, dict)]
    if srcs:
        kw = {"actueel": t("actueel", "current", "aktuell"), "niet_actueel": t("niet actueel", "not current", "nicht aktuell"), "ontbreekt": t("ontbreekt", "missing", "fehlt")}
        sections.append(("sources", t("Wat Pro leest", "What Pro reads", "Was Pro liest"), _table(
            [t("bron", "source", "Quelle"), t("herkomst", "origin", "Herkunft"), t("kwaliteit", "quality", "Qualität"), "sensor"],
            [[escape(str(x.get("soort") or "–")), escape(str(x.get("herkomst") or "–")) + (f" ({t('terugval', 'fallback', 'Rückfall')})" if x.get("terugval") else ""),
              f'<span class="{"ok" if x.get("kwaliteit") == "actueel" else "wr"}">{escape(kw.get(str(x.get("kwaliteit")), str(x.get("kwaliteit") or "–")))}</span>', escape(str(x.get("entiteit") or "–"))] for x in srcs] + _niet_ingesteld(p, bron, srcs), p)))

    # ---- actions (what Pro commanded, newest first)
    log = [x for x in _lst(data.get("acties_log")) if isinstance(x, list) and len(x) >= 6][:LOG_SHOWN]
    # the reasons in plain words, never a code or the name of another app
    anders = t("Pro stuurt nu niet: er stuurt op dit moment iets anders de batterij", "Pro does not steer now: something else is steering the battery at the moment", "Pro steuert jetzt nicht: gerade steuert etwas anderes die Batterie")
    reden = {"ander_stuurt": anders,
             "ander_stuurt_vast": anders + t(". Zet de schakelaar opnieuw op Sturen om weer te beginnen", ". Set the switch to Steer again to start", ". Stelle den Schalter erneut auf Steuern, um wieder zu beginnen"),
             "start": t("Pro start nog op", "Pro is still starting", "Pro startet noch"), "geen": t("geen", "none", "keine")}

    def woorden(s: str) -> str:
        """A blockade row of the action log ("ander_stuurt", "was: geen") in plain words."""
        head = "was: " if s.startswith("was: ") else ""
        delen = [d for d in s[len(head):].split(",") if d]
        if not delen or not all(d in reden for d in delen):
            return s
        return (t("was: ", "was: ", "war: ") if head else "") + "; ".join(reden[d] for d in delen)

    log = [[x[0], x[1], woorden(str(x[2])), x[3], x[4], woorden(str(x[5] or "")), *x[6:]] if x[1] == "blokkade" else x for x in log]
    log = [[*x[:4], t("gewijzigd", "changed", "geändert"), *x[5:]] if x[1] == "instelling" and x[2] in ("leverancier", "eigen_prijs_inkoop", "eigen_prijs_teruglever") else x for x in log]  # (1.1.2 and 1.2.0) people share the report: never the name of the supplier or of an own price sensor
    # per battery what it still stands on, and what helps: the switch off and on, or only waiting until a time (the same sentences as the status card)
    uitleg = _dct(uitv.get("blokkade_uitleg"))
    staat = {"charge": t("{x} staat nog op gedwongen laden.", "{x} is still set to forced charging.", "{x} steht noch auf erzwungenem Laden."), "discharge": t("{x} staat nog op gedwongen ontladen.", "{x} is still set to forced discharging.", "{x} steht noch auf erzwungenem Entladen.")}
    extra = [staat[b["staat"]].replace("{x}", str(b.get("naam") or b.get("id"))) for b in _lst(uitleg.get("batterijen")) if isinstance(b, dict) and b.get("staat") in staat]
    vr = uitleg.get("vraag")  # the question whether Pro may steer again: it takes the place of what the user has to do
    niet = t("Pro stuurt nu niet", "Pro does not steer now", "Pro steuert jetzt nicht")
    if vr == "straks":
        extra.append(t("Stuurt er 10 minuten niets anders, dan vraagt Pro of hij weer mag sturen.", "Once nothing else has steered for 10 minutes, Pro asks whether it may steer again.", "Steuert 10 Minuten lang nichts anderes, fragt Pro, ob es wieder steuern darf."))
    elif vr == "open":
        extra.append(t("Pro vraagt op het overzicht of hij weer mag sturen.", "Pro asks on the overview whether it may steer again.", "Pro fragt in der Übersicht, ob es wieder steuern darf."))
    elif vr == "nee":
        extra = [t("Je antwoordde Nee op de vraag of Pro weer mag sturen. Zet Sturen uit en weer aan als Pro weer mag.", "You answered No to the question whether Pro may steer again. Switch Steer off and on again when Pro may.", "Du hast die Frage, ob Pro wieder steuern darf, mit Nein beantwortet. Schalte Steuern aus und wieder ein, wenn Pro wieder darf.")]
    elif uitleg.get("schakel"):
        extra.append(t("Zet Sturen uit en weer aan, dan neemt Pro het over zodra er 10 minuten niets anders stuurt.", "Switch Steer off and on again, then Pro takes over once nothing else has steered for 10 minutes.", "Schalte Steuern aus und wieder ein, dann übernimmt Pro, sobald 10 Minuten lang nichts anderes steuert."))
    if uitleg.get("begint") and vr != "nee" and not uitleg.get("schakel"):
        extra.append(t("Pro begint om {t} als er tot dan niets anders stuurt.", "Pro starts at {t} if nothing else steers until then.", "Pro beginnt um {t} Uhr, wenn bis dahin nichts anderes steuert.").replace("{t}", p.hm(uitleg["begint"])))
    blk = [escape(niet if vr in ("open", "nee") and str(b).startswith("ander_stuurt") else reden.get("ander_stuurt" if (uitleg.get("schakel") or vr) and b == "ander_stuurt_vast" else str(b), str(b))) for b in _lst(uitv.get("blokkades"))]
    rows = [(t("Stuurmodus gevraagd", "Mode requested", "Modus angefordert"), escape(str(uitv.get("stuurmodus") or "–"))), (t("Stuurmodus actief", "Mode active", "Modus aktiv"), escape(str(uitv.get("actief") or "–"))),
            (t("Blokkades voor sturen", "Blockades for steering", "Sperren für das Steuern"), ", ".join(blk) + (escape(". " + " ".join(extra)) if extra else "") if blk else t("geen", "none", "keine")), (t("Bron van de actie", "Source of the action", "Quelle der Aktion"), escape(str(uitv.get("bron") or "–")))]
    if sturing_fout:
        rows.append((t("Niet gestuurd", "Not steered", "Nicht gesteuert"), escape(meldingen.niet_gestuurd(p.lang, st_.get("niet")))))
    for x in _lst(uitv.get("kan_niet")):  # (1.1.2) what Pro wants does not fit the number it must write to: nothing is written
        if isinstance(x, dict):
            zin = t("Laden kan niet via dit instelpunt", "Charging is not possible through this set point", "Laden ist über diesen Sollwert nicht möglich") if x.get("actie") == "charge" else t("Ontladen kan niet via dit instelpunt", "Discharging is not possible through this set point", "Entladen ist über diesen Sollwert nicht möglich")
            rows.append((escape(str(x.get("naam") or x.get("unit"))), f'<span class="bad">{escape(zin)}</span> ' + escape(f"({x.get('entiteit')}: {t('Pro wil', 'Pro wants', 'Pro will')} {x.get('gewenst')}, {t('het instelpunt neemt', 'the set point takes', 'der Sollwert nimmt')} {x.get('min')} … {x.get('max')} {x.get('eenheid') or ''})".replace(" )", ")"))))
    wacht = [escape(str(x.get("id"))) for x in _lst(uitv.get("wacht")) if isinstance(x, dict)]
    if wacht:  # a battery that is away for a moment (an update): Pro keeps steering and waits for it
        rows.append((t("Wacht op batterijen", "Waiting for batteries", "Wartet auf Batterien"), ", ".join(wacht)))
    w = _dct(uitv.get("ander"))
    if w:  # what someone else changed last: the value, from what to what, who, and from when Pro may begin again by itself
        rows.append((t("Door iets anders veranderd", "Changed by something else", "Von etwas anderem geändert"),
                     escape(f"{p.dm(w.get('t'))}: {w.get('entiteit')} {t('van', 'from', 'von')} {w.get('oud')} {t('naar', 'to', 'auf')} {w.get('nieuw')}" + (f" ({t('door', 'by', 'durch')} {w.get('door')})" if w.get("door") else ""))))
        if w.get("weer_vanaf") and not uitleg:  # with an explanation the time is in there, or there is none: the switch is needed
            rows.append((t("Pro begint vanzelf weer vanaf", "Pro starts again by itself from", "Pro beginnt von selbst wieder ab"), p.dm(w.get("weer_vanaf"))))
    body = _kv(rows)
    if log:
        body += f'<h3 style="font-size:13px;margin:14px 0 4px">{t(f"De laatste 24 uur: {len(log)} regels", f"The last 24 hours: {len(log)} lines", f"Die letzten 24 Stunden: {len(log)} Zeilen")}</h3>' + _table(
            [t("tijd", "time", "Zeit"), t("soort", "kind", "Art"), t("wat", "what", "Was"), t("waarde", "value", "Wert"), t("waarom", "why", "Warum"), t("eenheid", "unit", "Einheit")],
            [[p.dm(r[0]), escape(str(r[1])), escape(str(r[2])), escape("" if r[4] is None else str(r[4])), escape(str(r[5] or "")), escape(str(r[6] if len(r) > 6 else ""))] for r in log], p)
    sections.append(("actions", t("Acties", "Actions", "Aktionen"), body))

    # ---- settings (read only)
    pr, bt = _dct(inst.get("prijzen")), _dct(inst.get("batterij"))
    rows = [(t("Contract", "Contract", "Vertrag"), escape(soort_contract)), (t("Land", "Country", "Land"), escape(str(inst.get("land") or "").upper())),
            (t("Ingangsdatum contract", "Contract start date", "Vertragsbeginn"), p.d(str(inst.get("contract_start"))) if inst.get("contract_start") else "–"),
            (t("Rendement", "Efficiency", "Wirkungsgrad"), f"{p.n(inst.get('rendement'), 1)} %"), (t("Minimaal voordeel na omzettingsverlies", "Minimum gain after conversion loss", "Mindestvorteil nach Umwandlungsverlust"), f"{p.n(inst.get('prijsverschil'), 0)} ct"),
            (t("Veiligheidsmarge", "Safety margin", "Sicherheitsmarge"), f"{p.n(inst.get('marge'), 1)} kWh")]
    if inst.get("contract") == "vast":
        rows += [(t("Prijzen", "Prices", "Preise"), escape(json.dumps(pr, ensure_ascii=False).replace("{", "").replace("}", "").replace('"', ""))), (t("Terugleverprijs", "Feed-in price", "Einspeisepreis"), "€ " + p.n(inst.get("terugleverprijs"), 4))]
    else:
        rows += [(t("Prijsbasis", "Price basis", "Preisbasis"), escape(str(pr.get("basis") or "–"))), (t("Btw", "VAT", "MwSt."), f"{p.n(pr.get('btw'), 0)} %"), (t("Inkoopopslag", "Purchase mark-up", "Einkaufsaufschlag"), "€ " + p.n(pr.get("opslag"), 4)),
                 (t("Energiebelasting", "Energy tax", "Energiesteuer"), "€ " + p.n(pr.get("belasting"), 4)), (t("Teruglevertoeslag", "Feed-in add-on", "Einspeisezuschlag"), "€ " + p.n(pr.get("toeslag"), 3)),
                 (t("Teruglevering marktprijs +", "Feed-in market price +", "Einspeisung Marktpreis +"), f"{p.n(pr.get('opslag_pct'), 1)} %"), (t("Bonus overdag", "Daytime bonus", "Tagesbonus"), f"{p.n(pr.get('bonus'), 0)} %")]
    if bt:
        rows += [(t("Batterij: lading tussen", "Battery: charge between", "Batterie: Ladung zwischen"), f"{p.n(bt.get('soc_min_eigen', bt.get('soc_min')), 0)}–{p.n(bt.get('soc_max'), 0)} %"),
                 (t("Batterij: laden / ontladen", "Battery: charge / discharge", "Batterie: Laden / Entladen"), f"{p.n(bt.get('laden_kw'), 1)} / {p.n(bt.get('ontladen_kw'), 1)} kW"),
                 (t("Batterij: capaciteit / bruikbaar", "Battery: capacity / usable", "Batterie: Kapazität / nutzbar"), f"{p.n(bt.get('capaciteit_kwh'), 2)} / {p.n(bt.get('bruikbaar_kwh'), 2)} kWh")]
    if inst.get("vlaanderen"):
        rows.append((t("Vlaanderen: limiet / tarief", "Flanders: limit / tariff", "Flandern: Grenze / Tarif"), f"{p.n(inst.get('limiet_kw'), 1)} kW · € {p.n(inst.get('tarief_kw_jaar'), 2)}/kW"))
    sections.append(("settings", t("Instellingen", "Settings", "Einstellungen"), _kv(rows)))

    # ---- how it runs
    health = [(k, _dct(data.get(k))) for k in ("plan_health", "verschil_vandaag_health", "verschil_totaal_health")]
    ver = escape(str(meta.get("version") or "–"))
    rows = [("Batterijplan Pro", ver), ("Home Assistant", escape(str(meta.get("ha_version") or "–"))), (t("Taal / tijdzone", "Language / time zone", "Sprache / Zeitzone"), f"{p.lang} · {escape(str(meta.get('tz') or '–'))}"),
            (t("Plan berekend", "Plan calculated", "Plan berechnet"), escape(str(plan.get("berekend") and datetime.fromtimestamp(float(plan["berekend"]), p.tz).strftime("%d-%m-%Y %H:%M") or "–"))),
            (t("Kwartieren in het plan", "Quarters in the plan", "Viertelstunden im Plan"), str(len(pts))), (t("Dagboek", "Ledger", "Tagebuch"), f"{len(days)} {t('dagen', 'days', 'Tage')}")]
    # how Pro thinks (moved here from the Advice window): the reserve, what is left at the end of the plan, and from which later price charging pays
    mut = lambda x: f'<br><span class="mut">{x}</span>'  # noqa: E731
    think: list[tuple[str, str]] = []
    if bt.get("soc_min") is not None:
        lo, rk = p.n(bt.get("soc_min_eigen", bt.get("soc_min")), 0), _f(bt.get("reserve_kwh")) or 0.0  # (23-12-2026) the own lowest level: ``soc_min`` of the plan already holds the reserve and the margin
        rt = f" + {t('reserve', 'reserve', 'Reserve')} {p.n(rk, 1)} kWh" if rk > 0 else ""
        think.append((t("Reserve", "Reserve", "Reserve"), t(f"ondergrens {lo} %{rt} + marge {p.n(inst.get('marge'), 1)} kWh", f"lowest level {lo} %{rt} + margin {p.n(inst.get('marge'), 1)} kWh", f"Untergrenze {lo} %{rt} + Marge {p.n(inst.get('marge'), 1)} kWh")
                      + mut(t("De batterij blijft boven zijn ondergrens en Pro houdt de marge extra vrij, zodat hij nooit helemaal leeg gaat op een verkeerde voorspelling.",
                              "The battery stays above its lowest level and Pro keeps the margin free on top, so it never runs completely empty on a wrong forecast.",
                              "Die Batterie bleibt über ihrer Untergrenze und Pro hält die Marge zusätzlich frei, damit sie bei einer falschen Prognose nie ganz leer wird."))))
    if _f(plan.get("eindlading")) is not None:
        think.append((t("Einde van het plan", "End of the plan", "Ende des Plans"), t(f"{p.n(plan.get('eindlading'), 1)} kWh over, gewaardeerd op {p.n((_f(plan.get('eindwaarde')) or 0) * 100, 1)} ct per kWh", f"{p.n(plan.get('eindlading'), 1)} kWh left, valued at {p.n((_f(plan.get('eindwaarde')) or 0) * 100, 1)} ct per kWh", f"{p.n(plan.get('eindlading'), 1)} kWh übrig, bewertet mit {p.n((_f(plan.get('eindwaarde')) or 0) * 100, 1)} ct je kWh")
                      + mut(t("Wat er aan het eind van de planperiode nog in zit, telt mee tegen de laagste inkoopprijs, zodat leegmaken niet als winst telt.",
                              "What is still in the battery at the end of the plan period counts at the lowest purchase price, so emptying it does not count as profit.",
                              "Was am Ende des Planzeitraums noch in der Batterie ist, zählt zum niedrigsten Einkaufspreis, damit Leeren nicht als Gewinn zählt."))))
    rs = _dct(live.get("reserve"))
    if rs.get("modus") == "dynamisch":  # (18-12-2026) the dynamic reserve of tonight
        think.insert(1 if think else 0, (t("Reserve vannacht", "Reserve tonight", "Reserve heute Nacht"), t(f"{p.n(rs.get('pct'), 0)} % ({p.n(rs.get('kwh'), 1)} kWh) (morgen {p.n(rs.get('zon_morgen_kwh'), 1)} kWh zon verwacht)", f"{p.n(rs.get('pct'), 0)} % ({p.n(rs.get('kwh'), 1)} kWh) (tomorrow {p.n(rs.get('zon_morgen_kwh'), 1)} kWh of sun expected)", f"{p.n(rs.get('pct'), 0)} % ({p.n(rs.get('kwh'), 1)} kWh) (morgen {p.n(rs.get('zon_morgen_kwh'), 1)} kWh Sonne erwartet)")
                      + mut(t(f"Dynamisch: je instelling van {p.n(rs.get('basis_kwh'), 1)} kWh maal {p.n(rs.get('factor'), 2)}, vastgezet aan het begin van de daltijd. " + ("Pro gaat er niet onder, behalve met de piekafvlakking, die de reserve mag gebruiken." if rs.get("piek") else "Pro gaat er niet onder."),
                              f"Dynamic: your setting of {p.n(rs.get('basis_kwh'), 1)} kWh times {p.n(rs.get('factor'), 2)}, fixed at the start of the off-peak hours. " + ("Pro does not go under it, except peak shaving, which may use the reserve." if rs.get("piek") else "Pro does not go under it."),
                              f"Dynamisch: deine Einstellung von {p.n(rs.get('basis_kwh'), 1)} kWh mal {p.n(rs.get('factor'), 2)}, festgelegt zu Beginn der Talzeit. " + ("Pro geht nicht darunter, außer mit der Spitzenkappung, die die Reserve nutzen darf." if rs.get("piek") else "Pro geht nicht darunter.")))))
    prices = [float(x[1]) * 100 for x in pts if _f(x[1]) is not None]
    if prices:
        rt = (_f(inst.get("rendement")) or 85.0) / 100 or 0.85  # round trip; charging and discharging each lose the square root of it
        dr = _f(inst.get("prijsverschil")) or 0.0  # ct per delivered kWh that must be left after the losses
        c0 = min(prices)
        later = c0 / rt + dr  # as the planner counts: the buying price divided by the round trip, plus the floor
        think.append((t("Wanneer laden loont", "When charging pays", "Wann Laden sich lohnt"), t(f"later minstens {p.n(later, 1)} ct", f"later at least {p.n(later, 1)} ct", f"später mindestens {p.n(later, 1)} ct")
                      + mut(t(f"Laden van het net loont als de prijs later minstens zoveel is (rendement {p.n(inst.get('rendement'), 1)} %, minimaal voordeel {p.n(dr, 0)} ct na omzettingsverlies) tegenover de goedkoopste prijs van nu ({p.n(c0, 1)} ct).",
                              f"Charging from the grid pays when the price later is at least that high (efficiency {p.n(inst.get('rendement'), 1)} %, minimum gain {p.n(dr, 0)} ct after conversion loss) compared with the cheapest price now ({p.n(c0, 1)} ct).",
                              f"Laden aus dem Netz lohnt sich, wenn der Preis später mindestens so hoch ist (Wirkungsgrad {p.n(inst.get('rendement'), 1)} %, Mindestvorteil {p.n(dr, 0)} ct nach Umwandlungsverlust) gegenüber dem günstigsten Preis jetzt ({p.n(c0, 1)} ct)."))))
    # the price difference to discharge, learned like the other settings: now / advice (an orange dot from 2 ct), the same wording as the Advice window
    ps = _dct(_dct(plan.get("advies")).get("prijsverschil"))
    ctf = lambda x: p.n(x, 0 if float(_f(x) or 0).is_integer() else 1)  # noqa: E731  2 ct, 2.4 ct
    if ps.get("status"):
        nu = _f(ps.get("nu")) or 0.0
        adv = _f(ps.get("advies"))
        if adv is None:
            val = t(f"nu {p.n(nu, 0)} ct · advies – –", f"now {p.n(nu, 0)} ct · advice – –", f"jetzt {p.n(nu, 0)} ct · Empfehlung – –")
            why = t("Nog te weinig dagen om te vergelijken.", "Too few days yet to compare.", "Noch zu wenige Tage zum Vergleichen.")
        else:
            val = t(f"nu {p.n(nu, 0)} ct · advies {p.n(adv, 0)} ct", f"now {p.n(nu, 0)} ct · advice {p.n(adv, 0)} ct", f"jetzt {p.n(nu, 0)} ct · Empfehlung {p.n(adv, 0)} ct")
            if ps.get("afwijking"):
                val = f'<span class="wr">{val}</span>'
                why = t(f"De laatste {ps.get('dagen')} dagen opnieuw doorgerekend (met een slijtagepost van {ctf(ps.get('slijtage_ct'))} ct per ontladen kWh): {p.n(adv, 0)} ct had {p.eur(ps.get('scheelt_eur'), False)} beter uitgepakt dan nu.",
                        f"The last {ps.get('dagen')} days calculated again (with a wear post of {ctf(ps.get('slijtage_ct'))} ct per discharged kWh): {p.n(adv, 0)} ct would have done {p.eur(ps.get('scheelt_eur'), False)} better than now.",
                        f"Die letzten {ps.get('dagen')} Tage neu gerechnet (mit einem Verschleißposten von {ctf(ps.get('slijtage_ct'))} ct je entladener kWh): {p.n(adv, 0)} ct hätte {p.eur(ps.get('scheelt_eur'), False)} besser abgeschnitten als jetzt.")
            else:
                why = t(f"Past bij de laatste {ps.get('dagen')} dagen (slijtage {ctf(ps.get('slijtage_ct'))} ct per ontladen kWh).", f"Fits the last {ps.get('dagen')} days (wear {ctf(ps.get('slijtage_ct'))} ct per discharged kWh).",
                        f"Passt zu den letzten {ps.get('dagen')} Tagen (Verschleiß {ctf(ps.get('slijtage_ct'))} ct je entladener kWh).")
        think.insert(0, (t("Prijsverschil om te ontladen (geleerd)", "Price difference to discharge (learned)", "Preisunterschied zum Entladen (gelernt)"), val + mut(why)))
        # the wear post, weighed by cycles against the warranty: per unit the pace against the allowed pace
        sl = _dct(ps.get("slijtage"))
        if sl:
            head = t(f"{ctf(sl.get('ct'))} ct per ontladen kWh", f"{ctf(sl.get('ct'))} ct per discharged kWh", f"{ctf(sl.get('ct'))} ct je entladener kWh")
            lines = []
            for u in _lst(sl.get("eenheden")):
                u = _dct(u)
                g = _dct(u.get("garantie"))
                name = escape(str(u.get("naam") or u.get("id") or "–"))
                if u.get("reden") == "garantie":
                    model = f", {escape(str(g.get('model')))}" if g.get("model") else (", " + t("eigen garantie", "own warranty", "eigene Garantie") if g.get("bron") == "eigen" else "")
                    lines.append(t(f"{name}: {p.n(u.get('cycli_dag'), 1)} volle cycli per dag tegenover {p.n(g.get('toegestaan_dag'), 1)} toegestaan ({p.n(g.get('cycli'), 0)} cycli in {p.n(g.get('jaren'), 0)} jaar{model}): {ctf(u.get('post_ct'))} ct",
                                   f"{name}: {p.n(u.get('cycli_dag'), 1)} full cycles a day against {p.n(g.get('toegestaan_dag'), 1)} allowed ({p.n(g.get('cycli'), 0)} cycles in {p.n(g.get('jaren'), 0)} years{model}): {ctf(u.get('post_ct'))} ct",
                                   f"{name}: {p.n(u.get('cycli_dag'), 1)} volle Zyklen pro Tag gegenüber {p.n(g.get('toegestaan_dag'), 1)} erlaubt ({p.n(g.get('cycli'), 0)} Zyklen in {p.n(g.get('jaren'), 0)} Jahren{model}): {ctf(u.get('post_ct'))} ct"))
                elif u.get("reden") == "onbekend":
                    lines.append(t(f"{name}: garantiegegevens onbekend (vul garantiecycli en garantiejaren in bij Instellingen › Batterijen › Meer): vaste post van 2 ct",
                                   f"{name}: warranty data unknown (fill in the warranty cycles and years under Settings › Batteries › More): fixed post of 2 ct",
                                   f"{name}: Garantiedaten unbekannt (Garantiezyklen und -jahre unter Einstellungen › Batterien › Mehr eintragen): fester Posten von 2 ct"))
                else:
                    lines.append(t(f"{name}: nog te weinig gegevens, {u.get('dagen', 0)} van 30 volledige dagen cyclusgegevens: vaste post van 2 ct", f"{name}: too little data yet, {u.get('dagen', 0)} of 30 complete days of cycle data: fixed post of 2 ct",
                                   f"{name}: noch zu wenige Daten, {u.get('dagen', 0)} von 30 vollständigen Tagen Zyklusdaten: fester Posten von 2 ct"))
            think.insert(1, (t("Slijtage (cycli tegenover garantie)", "Wear (cycles against the warranty)", "Verschleiß (Zyklen gegenüber Garantie)"), head + mut("<br>".join(lines))))
    body = _kv(rows + think)
    if vang is not None:
        vang["werking"] = rows + think
        vang["rekeneenheden"] = [(k, h.get("state"), h.get("laatste_succes")) for k, h in health if h]
    units_h = [[escape(k.replace("_", " ")), escape(str(h.get("state") or "–")), escape(str(h.get("laatste_succes") or "–")), escape("" if h.get("foutmelding") in (None, "geen") else str(h.get("foutmelding")))] for k, h in health if h]
    if units_h:
        body += f'<h3 style="font-size:13px;margin:14px 0 4px">{t("Rekeneenheden", "Calculation units", "Recheneinheiten")}</h3>' + _table(["", "status", t("laatste succes", "last success", "letzter Erfolg"), t("melding", "message", "Meldung")], units_h, p)
    sections.append(("runtime", t("Werking", "How it runs", "Betrieb"), body))

    # ---- about
    about = t("Dit rapport laat zien wat Batterijplan Pro nu weet en besluit. Elk bedrag is het verschil met Nul op de Meter: plus (groen) als Pro meer opbrengt, min (oranje) als niet. "
              "Het bevat sensornamen (onder Wat Pro leest): lees het na voordat je het deelt. Het wordt op het moment van openen gemaakt; er wordt niets bewaard. Het capaciteitsadvies staat bij de knop Capaciteit.",
              "This report shows what Batterijplan Pro knows and decides now. Every amount is the difference with Zero Grid: plus (green) when Pro earns more, minus (orange) when not. "
              "It contains sensor names (under What Pro reads): read it through before you share it. It is made when you open it; nothing is stored. The capacity advice is under the Capacity button.",
              "Dieser Bericht zeigt, was Batterijplan Pro jetzt weiß und entscheidet. Jeder Betrag ist der Unterschied zu Null am Zähler: Plus (grün), wenn Pro mehr einbringt, Minus (orange), wenn nicht. "
              "Er enthält Sensornamen (unter Was Pro liest): lies ihn durch, bevor du ihn teilst. Er wird beim Öffnen erstellt; es wird nichts gespeichert. Die Kapazitätsempfehlung steht unter dem Knopf Kapazität.")
    sections.append(("about", t("Over dit rapport", "About this report", "Über diesen Bericht"), f'<div class="note">{escape(about)}</div>'))

    if vang is not None:
        vang["titels"] = {sid: kop for sid, kop, _h in sections}
    # ---- status per section: none = in order, "wr" = look (orange), "bad" = a fault (red); one plain sentence per section, the technical parts folded away
    status: dict[str, tuple[str, str]] = {}
    rustig: dict[str, str] = {}  # a plain line in a section: to know, not a warning

    def _st(k: str, niveau: str, zin: str) -> None:
        status[k] = (niveau, zin)

    try:
        if gp:
            _st("summary", "bad", t("Er is geen plan: " + str(gp.get("nl") or ""), "There is no plan: " + str(gp.get("en") or ""), "Es gibt keinen Plan: " + str(gp.get("de") or gp.get("en") or "")))
        else:
            if regel_niet:
                rustig["summary"] = t(f"Vandaag {'telt' if een else 'tellen'} {n_niet} {'kwartier' if een else 'kwartieren'} niet mee in de vergelijking, bijvoorbeeld door een herstart van Home Assistant. Je hoeft niets te doen.",
                                      f"Today, {n_niet} {'quarter-hour is' if een else 'quarter-hours are'} not included in the comparison, for example because Home Assistant restarted. You don't need to do anything.",
                                      f"Heute {'zählt' if een else 'zählen'} {n_niet} {'Viertelstunde' if een else 'Viertelstunden'} nicht zum Vergleich, zum Beispiel wegen eines Neustarts von Home Assistant. Du musst nichts tun.")
        if zb and zb.get("actief") and not 0.7 <= float(zb.get("factor") or 1.0) <= 1.3:
            _st("zonbijstelling", "wr", t(f"De zon valt veel anders uit dan voorspeld (×{p.n(zb.get('factor'), 2)})", f"The sun is very different from the forecast (×{p.n(zb.get('factor'), 2)})", f"Die Sonne weicht stark von der Prognose ab (×{p.n(zb.get('factor'), 2)})"))
        if tp.get("sensor") and tp.get("blijvend"):
            _st("terugprijs", "wr", t("De terugleverprijs van je leverancier wijkt blijvend af van Pro", "The feed-in price of your supplier keeps differing from Pro", "Der Einspeisepreis deines Anbieters weicht dauerhaft von Pro ab"))
        if vv and vv.get("waarde") is None:
            _st("auto_batterij", "wr", t("De vrijgave voor de auto kan nu niet worden gelezen of berekend", "The release for the car cannot be read or calculated now", "Die Freigabe für das Auto kann jetzt nicht gelesen oder berechnet werden"))
        zeven = sorted(days, key=lambda x: x["d"])[-7:]
        if len(zeven) >= 3 and sum(float(x["total"]) for x in zeven) < 0:
            _st("days", "wr", t(f"De laatste {len(zeven)} dagen leverde Pro {p.eur(-sum(float(x['total']) for x in zeven), False)} minder op dan Nul op de Meter", f"In the last {len(zeven)} days Pro earned {p.eur(-sum(float(x['total']) for x in zeven), False)} less than Zero Grid", f"In den letzten {len(zeven)} Tagen brachte Pro {p.eur(-sum(float(x['total']) for x in zeven), False)} weniger als Null am Zähler"))
        gemeten = sorted((d for d in _lst(uitv.get("nom_dagen")) if isinstance(d, dict) and _f(d.get("p50")) is not None), key=lambda d: str(d.get("dag")))
        meet = [float(x["p50"]) for x in gemeten]
        if len(meet) >= 4 and meet[-1] < sum(meet[-8:-1]) / len(meet[-8:-1]) - 10.0:
            dag = str(gemeten[-1].get("dag"))  # the newest measured day: usually the running one
            try:
                geleden = (date.fromisoformat(today) - date.fromisoformat(dag)).days
            except ValueError:
                geleden = None
            wanneer = {0: ("vandaag", "today", "heute"), 1: ("gisteren", "yesterday", "gestern")}.get(geleden, (f"op {p.d(dag)}", f"on {p.d(dag)}", f"am {p.d(dag)}"))
            _st("core", "wr", t(f"Nul op de Meter hield {wanneer[0]} minder strak ({p.n(meet[-1], 0)} % binnen ±50 W)", f"Zero Grid held less tightly {wanneer[1]} ({p.n(meet[-1], 0)} % within ±50 W)", f"Null am Zähler hielt {wanneer[2]} weniger genau ({p.n(meet[-1], 0)} % innerhalb ±50 W)"))
        if units:
            kapot = [str(u.get("naam") or u.get("id") or "–") for u in units if u.get("soc") is None or u.get("vermogen_w") is None]
            if kapot:
                _st("batteries", "bad", t("Geen meting van: " + ", ".join(kapot), "No measurement of: " + ", ".join(kapot), "Keine Messung von: " + ", ".join(kapot)))
        if srcs:
            weg = [x for x in srcs if x.get("kwaliteit") == "ontbreekt"]
            oud = [x for x in srcs if x.get("kwaliteit") in ("niet-actueel", "niet_actueel")]
            if weg:
                _st("sources", "bad", t(f"{len(weg)} bron(nen) ontbreken (net, zon of batterij)", f"{len(weg)} source(s) missing (grid, solar or battery)", f"{len(weg)} Quelle(n) fehlen (Netz, Solar oder Batterie)"))
            elif oud:
                _st("sources", "wr", t(f"{len(oud)} bron(nen) niet actueel", f"{len(oud)} source(s) not current", f"{len(oud)} Quelle(n) nicht aktuell"))
        if sturing_fout:
            _st("actions", "bad", sturing_zin)
        elif blk and str(uitv.get("stuurmodus") or "") == "sturen":
            _st("actions", "wr", t("Pro mag nu niet sturen (zie de blokkades)", "Pro may not steer now (see the blockades)", "Pro darf jetzt nicht steuern (siehe Sperren)"))
        if not inst:
            _st("settings", "wr", t("De instellingen zijn niet beschikbaar", "The settings are not available", "Die Einstellungen sind nicht verfügbar"))
        fouten = [k.replace("_", " ") for k, h in health if str(h.get("state") or "") in ("gefaald", "fout", "error")]
        fouten += [k for k, st_, *_ in ([r[0], r[1]] for r in units_h) if str(st_) in ("gefaald", "fout", "error")]
        trager = [k.replace("_", " ") for k, h in health if str(h.get("state") or "") in ("geblokkeerd", "niet-actueel", "niet_actueel")]
        if fouten:
            _st("runtime", "bad", t("Een rekeneenheid geeft een fout: " + ", ".join(fouten), "A calculation unit gives a fault: " + ", ".join(fouten), "Eine Recheneinheit meldet einen Fehler: " + ", ".join(fouten)))
        elif trager:
            _st("runtime", "wr", t("Een rekeneenheid is niet actueel: " + ", ".join(trager), "A calculation unit is not current: " + ", ".join(trager), "Eine Recheneinheit ist nicht aktuell: " + ", ".join(trager)))
        if "plan" in {k for k, _, _ in sections} and str(_dct(data.get("plan_health")).get("state") or "") in ("gefaald", "fout", "error"):
            _st("plan", "bad", t("De planning geeft een fout", "The planning gives a fault", "Die Planung meldet einen Fehler"))
    except Exception:  # noqa: BLE001 - a status that cannot be worked out is no colour, never a broken report
        status = {}
    OK_ZIN = {
        "summary": ("Pro werkt en vergelijkt zichzelf elk kwartier met Nul op de Meter.", "Pro works and compares itself with Zero Grid every quarter.", "Pro arbeitet und vergleicht sich jede Viertelstunde mit Null am Zähler."),
        "zonbijstelling": ("De zonvoorspelling klopt met wat de panelen leveren.", "The solar forecast matches what the panels deliver.", "Die Solarprognose passt zu dem, was die Module liefern."),
        "terugprijs": ("De terugleverprijs van je leverancier past bij wat Pro uitrekent.", "The feed-in price of your supplier fits what Pro calculates.", "Der Einspeisepreis deines Anbieters passt zu Pros Berechnung."),
        "auto_batterij": ("Pro rekent uit hoeveel de auto uit de thuisbatterij mag nemen.", "Pro works out how much the car may take from the home battery.", "Pro berechnet, wie viel das Auto aus dem Heimspeicher nehmen darf."),
        "months": ("Wat Pro per maand meer of minder opbrengt dan Nul op de Meter.", "What Pro earns more or less than Zero Grid per month.", "Was Pro pro Monat mehr oder weniger bringt als Null am Zähler."),
        "days": ("Wat Pro per dag meer of minder opbrengt dan Nul op de Meter.", "What Pro earns more or less than Zero Grid per day.", "Was Pro pro Tag mehr oder weniger bringt als Null am Zähler."),
        "core": ("Nul op de Meter houdt het net strak en het plan levert extra op.", "Zero Grid keeps the grid tight and the plan earns extra.", "Null am Zähler hält das Netz eng und der Plan bringt Extra."),
        "nomhist": ("Hoe strak Nul op de Meter per uur hield.", "How tightly Zero Grid held per hour.", "Wie genau Null am Zähler pro Stunde hielt."),
        "plan": ("Wat Pro de komende kwartieren met de batterij gaat doen.", "What Pro is going to do with the battery in the coming quarters.", "Was Pro in den kommenden Viertelstunden mit der Batterie tut."),
        "batteries": ("Alle batterijen worden gemeten.", "All batteries are measured.", "Alle Batterien werden gemessen."),
        "sources": ("Alle bronnen zijn actueel.", "All sources are current.", "Alle Quellen sind aktuell."),
        "actions": ("Pro kan sturen; hieronder staat wat hij deed.", "Pro can steer; below is what it did.", "Pro kann steuern; unten steht, was er tat."),
        "settings": ("De instellingen waar Pro mee rekent.", "The settings Pro calculates with.", "Die Einstellungen, mit denen Pro rechnet."),
        "runtime": ("Alle onderdelen draaien.", "All parts are running.", "Alle Teile laufen."),
    }
    NIVEAU_TEKEN = {"wr": "⚠ ", "bad": "✖ "}
    SUPPORT = ("tuner", "lab", "actions", "sources", "onbekend", "runtime")  # the technical parts: folded away under "For support"
    # a section that holds only a technical log has no sentence of its own in the overview
    def _kop(k: str, h: str) -> str:
        n, _z = status.get(k, ("", ""))
        return f'<a href="#{k}" class="{n}" title="{escape(_z)}">{NIVEAU_TEKEN.get(n, "")}{h}</a>' if n else f'<a href="#{k}">{h}</a>'

    hoofd = [x for x in sections if x[0] not in SUPPORT and x[0] != "about"]
    steun = [x for x in sections if x[0] in SUPPORT]
    chips = "".join(_kop(k, h) for k, h, _ in [("status", t("Status", "Status", "Status"), ""), *hoofd, *steun, *[x for x in sections if x[0] == "about"]])  # in the order of the page
    problemen = [(k, h) for k, h, _ in sections if k in status]
    if problemen:
        regels = "".join(f'<li><span class="{status[k][0]}">{NIVEAU_TEKEN[status[k][0]]}</span>{escape(status[k][1])} <a class="go" href="#{k}">{t("Naar", "To", "Zu")}: {h} →</a></li>' for k, h in problemen)
        overzicht = f'<ul class="stl">{regels}</ul>'
    else:
        overzicht = f'<p class="ok"><b>{t("Alles werkt.", "Everything works.", "Alles funktioniert.")}</b></p>'
    overzicht_html = f'<h2 id="status">{t("Status", "Status", "Status")}</h2><div class="box">{overzicht}</div>'

    def _blok(k: str, h: str, html: str) -> str:
        n, zin = status.get(k, ("", ""))
        ok = OK_ZIN.get(k)
        if n:
            regel = f'<p class="st {n}">{NIVEAU_TEKEN[n]}{escape(zin)}</p>'
        elif ok:
            regel = f'<p class="st ok">{escape(t(*ok))}</p>'
        else:
            regel = ""
        if k in rustig:
            regel += f'<p class="st">{escape(rustig[k])}</p>'
        return f'<h2 id="{k}">{h}</h2><div class="box">{regel}{explain(p, k)}{html}</div>'

    body_html = overzicht_html + "".join(_blok(*x) for x in hoofd)
    if steun:
        slechtst = "bad" if any(status.get(k, ("",))[0] == "bad" for k, _, _ in steun) else "wr" if any(k in status for k, _, _ in steun) else ""
        body_html += (f'<details class="supp" id="ondersteuning"><summary class="{slechtst}">{NIVEAU_TEKEN.get(slechtst, "")}{t("Voor ondersteuning", "For support", "Für den Support")}</summary>'
                      f'<p class="mut">{t("Technische onderdelen: het logboek van de regeling, de acties, de bronnen met sensornamen en de interne namen. Handig als je hulp vraagt.", "Technical parts: the log of the regulation, the actions, the sources with sensor names and the internal names. Useful when you ask for help.", "Technische Teile: das Protokoll der Regelung, die Aktionen, die Quellen mit Sensornamen und die internen Namen. Nützlich, wenn du Hilfe suchst.")}</p>'
                      + "".join(_blok(*x) for x in steun) + "</details>")
    body_html += "".join(_blok(*x) for x in sections if x[0] == "about")
    title = t("Batterijplan Pro-rapport", "Batterijplan Pro report", "Batterijplan Pro-Bericht")
    created = escape(str(meta.get("created") or ""))[:16].replace("T", " ")
    name = escape(str(meta.get("name") or "Batterijplan Pro"))
    fname = escape(str(meta.get("filename") or "batterijplanpro-rapport.html"))
    script = (
        "(function(){var k=document.getElementById('back');"
        "if(location.pathname.indexOf('/api/batterijplan_pro/')!==0){k.remove();return;}"
        "k.addEventListener('click',function(){if(window.opener&&!window.opener.closed){window.close();}"
        "var r=document.referrer;location.href=(r&&r.indexOf(location.origin)===0)?r:'/';});})();"
        "Array.prototype.forEach.call(document.querySelectorAll('button.more'),function(b){b.addEventListener('click',function(){var l=b.previousElementSibling,c=l.classList.toggle('collapsed');b.textContent=c?b.getAttribute('data-all'):b.getAttribute('data-less');});});"
        "document.addEventListener('click',function(e){var a=e.target.closest?e.target.closest('a[href^=\\'#\\']'):null;if(!a)return;var el=document.getElementById(a.getAttribute('href').slice(1));var d=el&&el.closest?el.closest('details.supp'):null;if(d){d.open=true;}});"
        "(function(){var K='batterijplanpro_rapport_onderdeel',L=null;"  # (1.1.2) the report remembers, per browser and only here (localStorage), the part you opened last and opens there next time
        "function bewaar(id){try{localStorage.setItem(K,id);}catch(e){}}"
        "function open_(id){var el=id?document.getElementById(id):null;if(!el||!/^H2$/.test(el.tagName)&&el.id!=='ondersteuning')return false;var d=el.closest?el.closest('details.supp'):null;if(d){d.open=true;}el.scrollIntoView();return true;}"
        "document.addEventListener('click',function(e){var a=e.target.closest?e.target.closest('a[href^=\\'#\\']'):null;if(a){bewaar(a.getAttribute('href').slice(1));}});"
        "window.addEventListener('scroll',function(){if(L){clearTimeout(L);}L=setTimeout(function(){var hs=document.querySelectorAll('h2[id]'),h=null,i;for(i=0;i<hs.length;i++){if(hs[i].offsetParent&&hs[i].getBoundingClientRect().top<=80){h=hs[i];}}if(h){bewaar(h.id);}},400);},{passive:true});"
        "if(!location.hash){try{open_(localStorage.getItem(K));}catch(e){}}})();"
        "document.getElementById('dl').addEventListener('click',function(){var b=new Blob(['<!doctype html>'"
        "+document.documentElement.outerHTML],{type:'text/html'});var a=document.createElement('a');"
        f"a.href=URL.createObjectURL(b);a.download='{fname}';document.body.appendChild(a);a.click();a.remove();}});"
    )
    return (
        f'<!doctype html><html lang="{p.lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        f"<title>{escape(title)}</title><style>{CSS}</style></head><body><div class=\"wrap\">"
        f'<div class="top"><div><h1>{escape(title)}</h1><div class="sub">{name} · {t("gemaakt", "made", "erstellt")} {created} · v{ver}</div></div>'
        f'<div class="btns"><button id="back" class="sec">{t("← Terug naar Home Assistant", "← Back to Home Assistant", "← Zurück zu Home Assistant")}</button>'
        f'<button id="dl">{t("Rapport downloaden", "Download report", "Bericht herunterladen")}</button></div></div><div class="chips">{chips}</div>{body_html}</div>'
        f"<script>{script}</script></body></html>"
    )
