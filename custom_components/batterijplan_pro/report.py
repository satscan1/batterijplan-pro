"""The report of Batterijplan Pro: one full HTML page that the integration serves itself (no Home Assistant imports).

Built like the report of Marstek Capacity Monitor (and the report of HESC v4): a title with a sub line (name, made on, version), top right "Back to Home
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
    from . import tijd
except ImportError:  # pragma: no cover
    import tijd  # type: ignore[no-redef]

TREND_MIN = 0.01  # EUR: smaller changes between two periods count as "about the same"
TREND_PCT = 0.05
DAYS_SHOWN = 400  # the ledger keeps this many days in the view
LOG_SHOWN = 3000  # the whole log of the last 24 hours (actions.MAX_ROWS is the limit)
PLAN_SHOWN = 32
SHORT = 10  # a long table shows its newest rows first; the button 'show all' opens the rest (in the download too)

CSS = (
    ":root{--bg:#f6f7f9;--card:#fff;--tx:#1d2330;--mut:#667085;--ln:#e3e6ea;--ac:#1f7ae0;--ok:#2e9e5b;--wr:#d9822b;--bad:#d64545}"
    "@media (prefers-color-scheme: dark){:root{--bg:#15181e;--card:#1e2128;--tx:#e8eaed;--mut:#9aa0a6;--ln:#333744;--ac:#42a5f5;--ok:#66bb6a;--wr:#ff9800;--bad:#ef5350}}"
    "*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--tx);font:14px/1.45 system-ui,-apple-system,Segoe UI,Roboto,sans-serif}"
    ".wrap{max-width:1100px;margin:0 auto;padding:16px}h1{font-size:22px;margin:0 0 4px}h2{font-size:16px;margin:24px 0 8px}.sub{color:var(--mut);font-size:13px}"
    ".box{background:var(--card);border:1px solid var(--ln);border-radius:12px;padding:14px;margin-top:10px;overflow-x:auto}"
    "table{border-collapse:collapse;width:100%}td,th{padding:7px 10px;border-top:1px solid var(--ln);text-align:right;white-space:nowrap}"
    "th{color:var(--mut);font-weight:400;font-size:12px;border-top:0}td:first-child,th:first-child{text-align:left}"
    ".kv td{white-space:normal}.kv td:first-child{color:var(--mut)}.kv td:last-child{font-weight:600}"
    ".ok{color:var(--ok)}.wr{color:var(--wr)}.bad{color:var(--bad)}.mut{color:var(--mut)}"
    ".chips{display:flex;flex-wrap:wrap;gap:6px;margin-top:14px}.chips a{border:1px solid var(--ln);border-radius:14px;padding:4px 10px;color:var(--tx);text-decoration:none;font-size:12px;background:var(--card)}"
    ".top{display:flex;justify-content:space-between;align-items:flex-start;gap:12px;flex-wrap:wrap}"
    "button{background:var(--ac);color:#fff;border:0;border-radius:8px;padding:9px 14px;font-weight:600;cursor:pointer}.btns{display:flex;gap:8px;flex-wrap:wrap}"
    "button.sec{background:transparent;color:var(--tx);border:1px solid var(--ln)}.note{border-left:3px solid var(--ac);padding:10px 12px}"
    ".tw{white-space:normal;text-align:left}.collapsed .x{display:none}button.more{margin-top:10px;padding:6px 12px}"
    ".hl{margin:0 0 10px;font-size:13px}.hl summary{cursor:pointer;color:var(--ac);list-style:none}.hl summary::-webkit-details-marker{display:none}.hl .i{display:inline-block;width:18px;height:18px;line-height:17px;text-align:center;border:1px solid var(--ac);border-radius:50%;font-size:12px;margin-right:6px}"
    ".hl p{margin:8px 0 0;padding:10px 12px;border-left:3px solid var(--ac);color:var(--tx)}@media print{button,.chips{display:none}.collapsed .x{display:table-row}}"
)

ACTIONS = {
    "nl": {"L": "Laden", "O": "Ontladen", "H": "Vasthouden", "V": "Terugleveren", "Z": "Zon"},
    "en": {"L": "Charge", "O": "Discharge", "H": "Hold", "V": "Feed in", "Z": "Solar"},
    "de": {"L": "Laden", "O": "Entladen", "H": "Halten", "V": "Einspeisen", "Z": "Sonne"},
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


def trend(v: float, older: float | None) -> str:
    """The trend of a period against the one before it: ▲ more, ▼ less, = about the same, • no period before it."""
    if older is None:
        return '<span class="mut">•</span>'
    d = v - older
    if abs(d) < max(TREND_MIN, abs(older) * TREND_PCT):
        return '<span class="mut">=</span>'
    return '<span class="ok">▲</span>' if d > 0 else '<span class="wr">▼</span>'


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


def _periods_table(p: Page, rows: list[dict[str, Any]], label: str, fmt: Any, count: str) -> str:
    """Label, trend, days, grid difference, stored energy, total: newest first, the trend straight after the label."""
    out = []
    for i, g in enumerate(rows):
        older = rows[i + 1]["total"] if i + 1 < len(rows) else None
        out.append([fmt(g["k"]), trend(g["total"], older), str(g["n"]), p.eur(g["cash"]), p.eur(g["stock"]), f"<b>{p.eur(g['total'])}</b>"])
    return _table([label, p.t("trend", "trend", "Trend"), count, p.t("netverschil", "grid", "Netz"), p.t("opslag", "storage", "Speicher"), p.t("totaal", "total", "Gesamt")], out, p)


CAUSE_TXT = {"zonsprong": ("zonsprong", "solar jump", "Sonnensprung"), "auto": ("auto", "car", "Auto"), "wacht_batterij": ("wacht op batterij", "waiting for the battery", "wartet auf die Batterie"),
             "haalt_setpoint_niet": ("batterij haalt setpoint niet", "battery misses the set-point", "Batterie erreicht Sollwert nicht"), "overig": ("overig", "other", "sonstiges")}


LEER_TXT = {"lerend": ("Lerend", "Learning", "Lernend"), "afgesteld": ("Afgesteld", "Tuned", "Abgestimmt"), "opnieuw_lerend": ("Opnieuw lerend", "Learning again", "Lernt erneut")}
PARAM_TXT = {"nom_sprong_w": ("sprong vanaf (W)", "jump from (W)", "Sprung ab (W)"), "nom_terugloop_w_s": ("terugloop per seconde (W/s)", "fall-back per second (W/s)", "Rücklauf pro Sekunde (W/s)"),
             "nom_slinger_pct": ("slingerdemping (%)", "overshoot damping (%)", "Überschwingdämpfung (%)"), "nom_fijn_pct": ("versterking bij kleine fout (%)", "gain for small errors (%)", "Verstärkung bei kleinem Fehler (%)")}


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


def _core_table(p: Page, nom_days: list[Any], days: list[dict[str, Any]]) -> str:
    """The two core tasks of Pro per day, newest first, the trend straight after the label: (1) how tight Nul op de Meter held the grid (% of the time inside +-50 W, peaks above 300 W with the main
    cause) and (2) what the plan earned above Nul op de Meter in euro (never shown below 0: when the plan would cost more, Pro follows Nul op de Meter). Every day Pro knows is shown (30-11-2026,
    ), the newest 14; "–" where Nul op de Meter was not measured that day."""
    t = p.t
    gain = {x["d"]: max(float(x["total"]), 0.0) for x in days}
    nom = {str(x["dag"]): x for x in nom_days if isinstance(x, dict) and x.get("dag")}
    rows_in = [nom.get(d, {"dag": d}) for d in sorted(set(nom) | {str(d) for d in gain}, reverse=True)[:14]]
    if not rows_in:
        return f'<p class="mut">{t("Nog geen gegevens: de eerste dag verschijnt zodra Pro stuurt met Nul op de Meter.", "No data yet: the first day appears as soon as Pro steers with Zero Grid.", "Noch keine Daten: der erste Tag erscheint, sobald Pro mit Null am Zähler steuert.")}</p>'
    out = []
    for i, d in enumerate(rows_in):
        p50, p100, pieken, bewust = _f(d.get("p50")), _f(d.get("p100")), d.get("pieken"), _f(d.get("bewust"))
        older = next((v for v in (_f(r.get("p50")) for r in rows_in[i + 1:]) if v is not None), None)  # the trend compares measured days only
        main = CAUSE_TXT.get(str(d.get("hoofdoorzaak")), None)
        cause = f' <span class="mut">({main[{"nl": 0, "en": 1, "de": 2}.get(p.lang, 1)]})</span>' if main and pieken else ""
        g = gain.get(str(d["dag"]))
        pct = lambda v: "–" if v is None else f"{p.n(v, 0)} %"  # noqa: E731
        out.append([p.d(str(d["dag"])), "–" if p50 is None else trend(p50, older), pct(p50), pct(p100), "–" if pieken is None else f"{int(pieken)}{cause}", pct(bewust), p.eur(g) if g is not None else "–"])
    return _table([t("dag", "day", "Tag"), p.t("trend", "trend", "Trend"), t("binnen ±50 W", "within ±50 W", "innerhalb ±50 W"), t("binnen ±100 W", "within ±100 W", "innerhalb ±100 W"),
                   t("pieken > 300 W", "peaks > 300 W", "Spitzen > 300 W"), t("bewust afnemen", "import on purpose", "Bezug mit Absicht"), t("meer dan Nul op de Meter", "more than Zero Grid", "mehr als Null am Zähler")], out, p)


def _hour_table(p: Page, nom_leren: dict[str, Any]) -> str:
    """The hourly NOM quality table : newest first, colored good/fair/poor, plus today/yesterday summary."""
    t = p.t
    uren = nom_leren.get("nom_uren") or {}
    if not uren.get("aan"):
        return f'<p class="mut">{t("Uurgeschiedenis is uitgeschakeld.", "Hourly history is disabled.", "Stundenhistorie ist deaktiviert.")}</p>'
    rows_in = uren.get("uren") or []
    if not rows_in:
        return f'<p class="mut">{t("Nog geen uren gemeten.", "No hours measured yet.", "Noch keine Stunden gemessen.")}</p>'
    color_map = {"goed": "var(--ok)", "matig": "var(--wr)", "slecht": "var(--bad)"}
    oordeel_txt = {"goed": t("goed", "good", "gut"), "matig": t("matig", "fair", "mäßig"), "slecht": t("slecht", "poor", "schlecht")}
    toestand_txt = {"lerend": t("lerend", "learning", "lernend"), "afgesteld": t("afgesteld", "tuned", "eingestellt"), "opnieuw_lerend": t("opnieuw lerend", "re-learning", "neu lernend")}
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
        "De trendkolom vergelijkt de strakheid met de dag ervoor: ▲ strakker, ▼ minder strak, = ongeveer gelijk, • de eerste dag. Een klus is pas klaar als deze twee niet slechter worden.",
        "Pro has two core tasks: (1) Zero Grid where it can, and (2) smart charging and discharging that earns more than Zero Grid. Each row is a day, newest first. "
        "<b>Within ±50 W</b> and <b>within ±100 W</b>: what percent of the time Pro steered the grid stayed inside that limit (higher is tighter). "
        "<b>Peaks &gt; 300 W</b>: how often the grid strayed more than 300 W for a moment, with the most common cause in brackets: solar jump, car, waiting for the battery, the battery misses the set-point, or other. "
        "<b>Import on purpose</b>: the part of the time that Pro let the grid supply on purpose (quarters with hold or solar only, the battery at its lowest level, the car charging). That time does not count as a fault in the percentages and peaks. "
        "<b>More than Zero Grid</b>: what the plan earned extra that day in euro; never below 0 here, because when the plan would cost more Pro follows Zero Grid. "
        "The trend column compares the tightness with the day before: ▲ tighter, ▼ less tight, = about the same, • the first day. A job is only done when these two do not get worse.",
        "Pro hat zwei Kernaufgaben: (1) Null am Zähler, wo es geht, und (2) intelligentes Laden und Entladen, das mehr bringt als Null am Zähler. Jede Zeile ist ein Tag, neueste zuerst. "
        "<b>Innerhalb ±50 W</b> und <b>innerhalb ±100 W</b>: wie viel Prozent der Zeit, in der Pro steuerte, das Netz innerhalb dieser Grenze blieb (höher ist straffer). "
        "<b>Spitzen &gt; 300 W</b>: wie oft das Netz kurz mehr als 300 W abwich, mit der häufigsten Ursache in Klammern: Sonnensprung, Auto, Warten auf die Batterie, die Batterie erreicht den Sollwert nicht oder sonstiges. "
        "<b>Bezug mit Absicht</b>: der Teil der Zeit, in dem Pro das Netz absichtlich liefern ließ (Viertelstunden mit Halten oder nur Sonne, die Batterie auf ihrem niedrigsten Stand, das Auto lädt). Diese Zeit zählt in den Prozenten und Spitzen nicht als Fehler. "
        "<b>Mehr als Null am Zähler</b>: was der Plan an dem Tag zusätzlich einbrachte, in Euro; hier nie unter 0, denn wenn der Plan mehr kosten würde, folgt Pro Null am Zähler. "
        "Die Trendspalte vergleicht die Straffheit mit dem Vortag: ▲ straffer, ▼ weniger straff, = ungefähr gleich, • der erste Tag. Eine Aufgabe ist erst fertig, wenn diese beiden nicht schlechter werden.")
    tuner = t(
        "Pro leert zijn eigen Nul op de Meter-regeling en stelt hem bij, zonder dat jij iets hoeft in te stellen. Per situatie (rustig, wisselende zon, grote lasten) verandert hij één regelwaarde met één kleine stap (binnen veilige grenzen). De stap blijft alleen als 6 uur met de nieuwe waarde minstens 2 punten beter zijn dan 6 uur met de oude, twee keer achter elkaar; anders gaat hij terug. Geven 4 proeven op rij niets beters en heeft Pro minstens 14 dagen geleerd, dan is de regeling afgesteld; hij blijft rustig proeven (24 uur rust na elke proef). Pro leert doorlopend en gaat zo met de seizoenen mee. Houdt hij het net merkbaar minder strak, dan zoekt hij opnieuw. Nooit tijdens auto laden of bewust afnemen. Elke aanpassing staat hier met wat, waarom en effect.",
        "Pro learns its own Zero Grid regulation and adjusts it, without you having to set anything. Per situation (calm, changing sun, big loads) it changes one regulation value by one small step (inside safe limits). The step stays only when 6 hours with the new value are at least 2 points better than 6 hours with the old one, twice in a row; otherwise it goes back. When 4 trials in a row give nothing better and Pro has learned for at least 14 days, the regulation is tuned; it keeps trying quietly (24 hours of rest after every trial). Pro keeps learning and so moves along with the seasons. When it keeps the grid noticeably less tight, it searches anew. Never while the car charges or while import is on purpose. Every change is listed here with what, why and effect.",
        "Pro lernt seine eigene Null-am-Zähler-Regelung und stellt sie nach, ohne dass du etwas einstellen musst. Je Situation (ruhig, wechselnde Sonne, große Lasten) ändert es einen Regelwert um einen kleinen Schritt (innerhalb sicherer Grenzen). Der Schritt bleibt nur, wenn 6 Stunden mit dem neuen Wert mindestens 2 Punkte besser sind als 6 Stunden mit dem alten, zweimal nacheinander; sonst geht er zurück. Bringen 4 Versuche in Folge nichts Besseres und hat Pro mindestens 14 Tage gelernt, ist die Regelung abgestimmt; es probiert ruhig weiter (24 Stunden Pause nach jedem Versuch). Pro lernt laufend und geht so mit den Jahreszeiten mit. Hält es das Netz merklich weniger straff, sucht es neu. Nie während das Auto lädt oder bei Bezug mit Absicht. Jede Änderung steht hier mit was, warum und Wirkung.")
    nomhist = t(
        "Per afgelopen uur, nieuwste eerst: hoe strak het net bij 0 W bleef (gemeten t.o.v. 0 W, alleen de tijd dat Pro regelde, niet de tijd dat Pro bewust liet afnemen). "
        "<b>Oordeel</b>: groen ≥ 75 % binnen ±50 W, oranje ≥ 50 %, rood < 50 %. "
        "<b>Gem. net</b>: gemiddeld netvermogen (negatief = teruglevering). <b>Pieken</b>: keer dat het net meer dan 300 W afweek. <b>Schomm.</b>: hoe vaak het setpoint heen en weer schoot. "
        "<b>Plan</b>: de plan-acties dat uur (O = ontladen, Z = zelfverbruik, H = hold). <b>Auto</b>: of de auto dat uur laadde. "
        "<b>Toestand</b>: of Pro aan het leren was (lerend, afgesteld, opnieuw lerend). <b>Leerstap</b>: welke regelwaarde Pro aan het bijstellen was. "
        "De samenvatting bovenaan weegt elk uur naar de duur. Uitschakelen via Expert → Uurgeschiedenis Nul op de Meter. Bij herstart is het lopende uur kwijt.",
        "Per finished hour, newest first: how tight the grid stayed at 0 W (measured against 0 W, only while Pro regulated, not while Pro let the grid supply on purpose). "
        "<b>Rating</b>: green ≥ 75 % within ±50 W, orange ≥ 50 %, red < 50 %. "
        "<b>Avg grid</b>: average grid power (negative = feed-in). <b>Peaks</b>: times the grid strayed more than 300 W. <b>Swings</b>: how often the set-point swung back and forth. "
        "<b>Plan</b>: plan actions that hour (O = discharge, Z = self-use, H = hold). <b>Car</b>: whether the car charged that hour. "
        "<b>State</b>: whether Pro was learning (learning, tuned, re-learning). <b>Step</b>: which regulation value Pro was adjusting. "
        "The summary at the top weighs each hour by its duration. Disable via Expert → Hourly history Zero Grid. The running hour is lost on a restart.",
        "Pro abgeschlossener Stunde, neueste zuerst: wie straff das Netz bei 0 W blieb (gemessen gegen 0 W, nur während Pro regelte, nicht während Pro das Netz absichtlich liefern ließ). "
        "<b>Bewertung</b>: grün ≥ 75 % innerhalb ±50 W, orange ≥ 50 %, rot < 50 %. "
        "<b>Ø Netz</b>: durchschnittliche Netzleistung (negativ = Einspeisung). <b>Spitzen</b>: Male, die das Netz mehr als 300 W abwich. <b>Schwank.</b>: wie oft der Sollwert hin und her schwang. "
        "<b>Plan</b>: Planaktionen in der Stunde (O = Entladen, Z = Eigenverbrauch, H = Halten). <b>Auto</b>: ob das Auto in dieser Stunde geladen hat. "
        "<b>Zustand</b>: ob Pro lernte (lernend, eingestellt, neu lernend). <b>Schritt</b>: welchen Regelwert Pro anpasste. "
        "Die Zusammenfassung oben gewichtet jede Stunde nach ihrer Dauer. Deaktivieren über Expert → Stundenhistorie Null am Zähler. Die laufende Stunde geht bei einem Neustart verloren.")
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
        "settings": t("De instellingen waarmee Pro nu rekent. Alleen lezen; aanpassen doe je onder Instellingen in Home Assistant.",
                      "The settings Pro now calculates with. Read only; you change them under Settings in Home Assistant.",
                      "Die Einstellungen, mit denen Pro jetzt rechnet. Nur lesen; ändern kannst du sie unter Einstellungen in Home Assistant."),
        "runtime": t("De versies, wanneer het plan voor het laatst is berekend en hoe Pro denkt: de reserve, wat er aan het eind van het plan in de batterij zit en vanaf welke latere prijs laden van het net loont. Onderaan of elke rekeneenheid gezond is.",
                     "The versions, when the plan was last calculated and how Pro thinks: the reserve, what is in the battery at the end of the plan and from which later price charging from the grid pays. At the bottom whether every calculation unit is healthy.",
                     "Die Versionen, wann der Plan zuletzt berechnet wurde und wie Pro denkt: die Reserve, was am Ende des Plans in der Batterie ist und ab welchem späteren Preis Laden aus dem Netz sich lohnt. Unten, ob jede Recheneinheit gesund ist."),
    }
    body = texts.get(key)
    if not body:
        return ""
    return f'<details class="hl"><summary><span class="i">i</span>{t("Hoe lees je dit?", "How to read this?", "Wie liest du das?")}</summary><p>{body}</p></details>'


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


def render_html(data: dict[str, Any], meta: dict[str, Any]) -> str:
    """The report page. ``data``: the views of the coordinator (plan, shadow, total, battery, live, uitvoering, bronnen, *_health). ``meta``: name, created (ISO),
    version, lang, tz, ha_version, filename."""
    data = _zonder_namen(data)
    p = Page(str(meta.get("lang") or "en"), str(meta.get("tz") or "UTC"))
    t = p.t
    plan, shadow, total = _dct(data.get("plan")), _dct(data.get("shadow")), _dct(data.get("total"))
    live, uitv, bron = _dct(data.get("live")), _dct(data.get("uitvoering")), _dct(data.get("bronnen"))
    inst = _dct(plan.get("instellingen"))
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
    gaps = int(notes.get("gaten") or 0) + int(notes.get("bat_onbekend") or 0)
    if gaps > 0:
        note_txt.append(t(f"{gaps} kwartieren zonder volledige vergelijking (batterij of meting onbekend)", f"{gaps} quarters without a full comparison (battery or measurement unknown)", f"{gaps} Viertelstunden ohne vollständigen Vergleich (Batterie oder Messung unbekannt)"))
    first = pts[0] if pts else None
    rows = [
        (t("Modus", "Mode", "Modus"), f'<span class="{"ok" if steer else "mut"}">{t("Sturen", "Steer", "Steuern") if steer else t("Schaduw", "Shadow", "Schatten")}</span>'),
        (t("Komend kwartier", "Coming quarter", "Kommende Viertelstunde"), acts.get(str(first[6]), "–") if first else t("Nog geen plan", "No plan yet", "Noch kein Plan")),
        (t("Voordeel vandaag (t.o.v. Nul op de Meter)", "Benefit today (versus Zero Grid)", "Vorteil heute (gegenüber Null am Zähler)"), p.eur(today_row["total"]) if today_row else "–"),
        (t("Voordeel totaal", "Benefit total", "Vorteil gesamt"), f"{p.eur(sum(x['total'] for x in days))} · {len(days)} {t('dagen', 'days', 'Tage')}" if days else t("nog geen data", "no data yet", "noch keine Daten")),
        (t("Dit contractjaar", "This contract year", "Dieses Vertragsjahr") if cj.get("bekend") else t("Dit kalenderjaar", "This calendar year", "Dieses Kalenderjahr"),
         f"{p.eur(sum(x['total'] for x in since))} · {t('sinds', 'since', 'seit')} {p.d(str(cj.get('vanaf')))}" if since else "–"),
        (t("Plan tot einde prijzen", "Plan until the end of the prices", "Plan bis Preisende"), p.eur(vg.get("voordeel")) if vg else "–"),
        (t("Verbruik leren", "Learning use", "Verbrauch lernen"), learning(p, plan)),
        (t("Contract", "Contract", "Vertrag"), f"{escape(str(inst.get('contract') or '–'))} · {escape(str(inst.get('land') or '').upper())}"),
        (t("Vergeleken kwartieren vandaag", "Compared quarters today", "Verglichene Viertelstunden heute"), f"{int(shadow.get('vergeleken') or 0)}/96" if shadow.get("vergeleken") is not None else "–"),
        (t("Aantekening", "Note", "Hinweis"), escape("; ".join(note_txt))),
        (t("Gemaakt op", "Made on", "Erstellt am"), escape(str(meta.get("created") or "–"))[:16].replace("T", " ")),
    ]
    pi = _dct(plan.get("prijsbron_info"))
    if pi.get("sensor"):  # (1.0.9) which price source is read, with its first and last quarter
        rows.append((t("Prijsbron", "Price source", "Preisquelle"), escape(f"{pi['sensor']} · " + t(f"eerste kwartier {pi.get('eerste')}, laatste {pi.get('laatste')}", f"first quarter {pi.get('eerste')}, last {pi.get('laatste')}", f"erste Viertelstunde {pi.get('eerste')}, letzte {pi.get('laatste')}"))))
    gp = _dct(plan.get("geen_prijzen"))
    if gp:  # (punt 27) why there is no plan and what to do
        rows.insert(0, (t("Geen plan", "No plan", "Kein Plan"), escape(str(gp.get(p.lang) or gp.get("en") or ""))))
    sections.append(("summary", t("Samenvatting", "Summary", "Zusammenfassung"), _kv(rows)))

    # ---- per month and per day (newest first, trend straight after the label)
    if days:
        mrows = _group(days, lambda d: d[:7])
        sections.append(("months", t("Per maand", "Per month", "Pro Monat"), _periods_table(p, mrows, t("maand", "month", "Monat"), lambda k: escape(k), t("dagen", "days", "Tage"))))
        sections.append(("days", t("Per dag (nieuwste eerst)", "Per day (newest first)", "Pro Tag (neueste zuerst)"),
                         _periods_table(p, [{"k": x["d"], "n": x["q"], "cash": x["cash"], "stock": x["stock"], "total": x["total"]} for x in days], t("dag", "day", "Tag"), p.d, t("kwartieren", "quarters", "Viertelst."))))
    else:
        sections.append(("months", t("Per maand", "Per month", "Pro Monat"), f'<p class="mut">{t("Nog geen data: de eerste dag verschijnt na de eerste vergelijking.", "No data yet: the first day appears after the first comparison.", "Noch keine Daten: der erste Tag erscheint nach dem ersten Vergleich.")}</p>'))

    # ---- the core work : does Pro do its two tasks, per day, newest first, the trend straight after the label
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
    if units:
        sections.append(("batteries", t("Batterijen per eenheid", "Batteries per unit", "Batterien pro Einheit"), _table(
            [t("batterij", "battery", "Batterie"), t("lading", "charge", "Ladung"), t("vermogen", "power", "Leistung"), t("max laden / ontladen", "max charge / discharge", "max Laden / Entladen"),
             t("bruikbaar", "usable", "Nutzbar"), t("laagste–hoogste", "lowest–highest", "Niedrigste–höchste"), t("Pro doet", "Pro does", "Pro tut"), t("gestuurd", "steered", "gesteuert")],
            [[escape(str(u.get("naam") or u.get("id") or "–")), f"{p.n(u.get('soc'), 0)} % · {p.n(u.get('nu_kwh'), 2)} kWh", f"{p.n(u.get('vermogen_w'), 0)} W",
              f"{p.n(u.get('max_laden_w'), 0)} / {p.n(u.get('max_ontladen_w'), 0)} W", f"{p.n(u.get('bruikbaar_kwh'), 2)} kWh", f"{p.n(u.get('soc_min'), 0)}–{p.n(u.get('soc_max'), 0)} %",
              escape(str(u.get("actie") or "–")), f'<span class="{"ok" if u.get("gestuurd") else "mut"}">{t("ja", "yes", "ja") if u.get("gestuurd") else t("nee", "no", "nein")}</span>'] for u in units], p)))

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
              f'<span class="{"ok" if x.get("kwaliteit") == "actueel" else "wr"}">{escape(kw.get(str(x.get("kwaliteit")), str(x.get("kwaliteit") or "–")))}</span>', escape(str(x.get("entiteit") or "–"))] for x in srcs], p)))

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
    blk = [escape(reden.get(str(b), str(b))) for b in _lst(uitv.get("blokkades"))]
    rows = [(t("Stuurmodus gevraagd", "Mode requested", "Modus angefordert"), escape(str(uitv.get("stuurmodus") or "–"))), (t("Stuurmodus actief", "Mode active", "Modus aktiv"), escape(str(uitv.get("actief") or "–"))),
            (t("Blokkades voor sturen", "Blockades for steering", "Sperren für das Steuern"), ", ".join(blk) if blk else t("geen", "none", "keine")), (t("Bron van de actie", "Source of the action", "Quelle der Aktion"), escape(str(uitv.get("bron") or "–")))]
    wacht = [escape(str(x.get("id"))) for x in _lst(uitv.get("wacht")) if isinstance(x, dict)]
    if wacht:  # a battery that is away for a moment (an update): Pro keeps steering and waits for it
        rows.append((t("Wacht op batterijen", "Waiting for batteries", "Wartet auf Batterien"), ", ".join(wacht)))
    w = _dct(uitv.get("ander"))
    if w:  # what someone else changed last (doc 26): the value, from what to what, who, and from when Pro may begin again by itself
        rows.append((t("Door iets anders veranderd", "Changed by something else", "Von etwas anderem geändert"),
                     escape(f"{p.dm(w.get('t'))}: {w.get('entiteit')} {t('van', 'from', 'von')} {w.get('oud')} {t('naar', 'to', 'auf')} {w.get('nieuw')}" + (f" ({t('door', 'by', 'durch')} {w.get('door')})" if w.get("door") else ""))))
        if w.get("weer_vanaf"):
            rows.append((t("Pro begint vanzelf weer vanaf", "Pro starts again by itself from", "Pro beginnt von selbst wieder ab"), p.dm(w.get("weer_vanaf"))))
    body = _kv(rows)
    if log:
        body += f'<h3 style="font-size:13px;margin:14px 0 4px">{t(f"De laatste 24 uur: {len(log)} regels", f"The last 24 hours: {len(log)} lines", f"Die letzten 24 Stunden: {len(log)} Zeilen")}</h3>' + _table(
            [t("tijd", "time", "Zeit"), t("soort", "kind", "Art"), t("wat", "what", "Was"), t("waarde", "value", "Wert"), t("waarom", "why", "Warum"), t("eenheid", "unit", "Einheit")],
            [[p.dm(r[0]), escape(str(r[1])), escape(str(r[2])), escape("" if r[4] is None else str(r[4])), escape(str(r[5] or "")), escape(str(r[6] if len(r) > 6 else ""))] for r in log], p)
    sections.append(("actions", t("Acties", "Actions", "Aktionen"), body))

    # ---- settings (read only)
    pr, bt = _dct(inst.get("prijzen")), _dct(inst.get("batterij"))
    rows = [(t("Contract", "Contract", "Vertrag"), escape(str(inst.get("contract") or "–"))), (t("Land", "Country", "Land"), escape(str(inst.get("land") or "").upper())),
            (t("Ingangsdatum contract", "Contract start date", "Vertragsbeginn"), p.d(str(inst.get("contract_start"))) if inst.get("contract_start") else "–"),
            (t("Rendement", "Efficiency", "Wirkungsgrad"), f"{p.n(inst.get('rendement'), 1)} %"), (t("Ondergrens na verlies door rendement", "Floor after efficiency loss", "Untergrenze nach Wirkungsgradverlust"), f"{p.n(inst.get('prijsverschil'), 0)} ct"),
            (t("Veiligheidsmarge", "Safety margin", "Sicherheitsmarge"), f"{p.n(inst.get('marge'), 1)} kWh")]
    if inst.get("contract") == "vast":
        rows += [(t("Prijzen", "Prices", "Preise"), escape(json.dumps(pr, ensure_ascii=False).replace("{", "").replace("}", "").replace('"', ""))), (t("Terugleverprijs", "Feed-in price", "Einspeisepreis"), "€ " + p.n(inst.get("terugleverprijs"), 4))]
    else:
        rows += [(t("Prijsbasis", "Price basis", "Preisbasis"), escape(str(pr.get("basis") or "–"))), (t("Btw", "VAT", "MwSt."), f"{p.n(pr.get('btw'), 0)} %"), (t("Inkoopopslag", "Purchase mark-up", "Einkaufsaufschlag"), "€ " + p.n(pr.get("opslag"), 4)),
                 (t("Energiebelasting", "Energy tax", "Energiesteuer"), "€ " + p.n(pr.get("belasting"), 4)), (t("Teruglevertoeslag", "Feed-in add-on", "Einspeisezuschlag"), "€ " + p.n(pr.get("toeslag"), 3)),
                 (t("Teruglevering marktprijs +", "Feed-in market price +", "Einspeisung Marktpreis +"), f"{p.n(pr.get('opslag_pct'), 1)} %"), (t("Bonus overdag", "Daytime bonus", "Tagesbonus"), f"{p.n(pr.get('bonus'), 0)} %")]
    if bt:
        rows += [(t("Batterij: lading tussen", "Battery: charge between", "Batterie: Ladung zwischen"), f"{p.n(bt.get('soc_min'), 0)}–{p.n(bt.get('soc_max'), 0)} %"),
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
        think.append((t("Reserve", "Reserve", "Reserve"), t(f"ondergrens {p.n(bt.get('soc_min'), 0)} % + marge {p.n(inst.get('marge'), 1)} kWh", f"lowest level {p.n(bt.get('soc_min'), 0)} % + margin {p.n(inst.get('marge'), 1)} kWh", f"Untergrenze {p.n(bt.get('soc_min'), 0)} % + Marge {p.n(inst.get('marge'), 1)} kWh")
                      + mut(t("De batterij blijft boven zijn ondergrens en Pro houdt de marge extra vrij, zodat hij nooit helemaal leeg gaat op een verkeerde voorspelling.",
                              "The battery stays above its lowest level and Pro keeps the margin free on top, so it never runs completely empty on a wrong forecast.",
                              "Die Batterie bleibt über ihrer Untergrenze und Pro hält die Marge zusätzlich frei, damit sie bei einer falschen Prognose nie ganz leer wird."))))
    if _f(plan.get("eindlading")) is not None:
        think.append((t("Einde van het plan", "End of the plan", "Ende des Plans"), t(f"{p.n(plan.get('eindlading'), 1)} kWh over, gewaardeerd op {p.n((_f(plan.get('eindwaarde')) or 0) * 100, 1)} ct per kWh", f"{p.n(plan.get('eindlading'), 1)} kWh left, valued at {p.n((_f(plan.get('eindwaarde')) or 0) * 100, 1)} ct per kWh", f"{p.n(plan.get('eindlading'), 1)} kWh übrig, bewertet mit {p.n((_f(plan.get('eindwaarde')) or 0) * 100, 1)} ct je kWh")
                      + mut(t("Wat er aan het eind van de planperiode nog in zit, telt mee tegen de laagste inkoopprijs, zodat leegmaken niet als winst telt.",
                              "What is still in the battery at the end of the plan period counts at the lowest purchase price, so emptying it does not count as profit.",
                              "Was am Ende des Planzeitraums noch in der Batterie ist, zählt zum niedrigsten Einkaufspreis, damit Leeren nicht als Gewinn zählt."))))
    prices = [float(x[1]) * 100 for x in pts if _f(x[1]) is not None]
    if prices:
        rt = (_f(inst.get("rendement")) or 85.0) / 100 or 0.85  # round trip; charging and discharging each lose the square root of it
        dr = _f(inst.get("prijsverschil")) or 0.0  # ct per delivered kWh that must be left after the losses
        c0 = min(prices)
        later = c0 / rt + dr  # as the planner counts: the buying price divided by the round trip, plus the floor
        think.append((t("Wanneer laden loont", "When charging pays", "Wann Laden sich lohnt"), t(f"later minstens {p.n(later, 1)} ct", f"later at least {p.n(later, 1)} ct", f"später mindestens {p.n(later, 1)} ct")
                      + mut(t(f"Laden van het net loont als de prijs later minstens zoveel is (rendement {p.n(inst.get('rendement'), 1)} %, ondergrens {p.n(dr, 0)} ct na verliezen) tegenover de goedkoopste prijs van nu ({p.n(c0, 1)} ct).",
                              f"Charging from the grid pays when the price later is at least that high (efficiency {p.n(inst.get('rendement'), 1)} %, floor {p.n(dr, 0)} ct after losses) compared with the cheapest price now ({p.n(c0, 1)} ct).",
                              f"Laden aus dem Netz lohnt sich, wenn der Preis später mindestens so hoch ist (Wirkungsgrad {p.n(inst.get('rendement'), 1)} %, Untergrenze {p.n(dr, 0)} ct nach Verlusten) gegenüber dem günstigsten Preis jetzt ({p.n(c0, 1)} ct)."))))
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
                    lines.append(t(f"{name}: garantiegegevens onbekend (vul garantiecycli en garantiejaren in bij Standaard › Batterij, in de pop-up van de batterij): vaste post van 2 ct",
                                   f"{name}: warranty data unknown (fill in the warranty cycles and years under Standard › Battery, in the pop-up of the battery): fixed post of 2 ct",
                                   f"{name}: Garantiedaten unbekannt (Garantiezyklen und -jahre unter Standard › Batterie im Pop-up der Batterie eintragen): fester Posten von 2 ct"))
                else:
                    lines.append(t(f"{name}: nog te weinig gegevens, {u.get('dagen', 0)} van 30 volledige dagen cyclusgegevens: vaste post van 2 ct", f"{name}: too little data yet, {u.get('dagen', 0)} of 30 complete days of cycle data: fixed post of 2 ct",
                                   f"{name}: noch zu wenige Daten, {u.get('dagen', 0)} von 30 vollständigen Tagen Zyklusdaten: fester Posten von 2 ct"))
            think.insert(1, (t("Slijtage (cycli tegenover garantie)", "Wear (cycles against the warranty)", "Verschleiß (Zyklen gegenüber Garantie)"), head + mut("<br>".join(lines))))
    body = _kv(rows + think)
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

    chips = "".join(f'<a href="#{k}">{h}</a>' for k, h, _ in sections)
    body_html = "".join(f'<h2 id="{k}">{h}</h2><div class="box">{explain(p, k)}{html}</div>' for k, h, html in sections)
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
