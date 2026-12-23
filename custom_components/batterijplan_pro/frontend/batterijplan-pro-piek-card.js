// Versie: 17-11-2026 (Batterijplan Pro 1.0.0)
// Project tag: [BATTERIJPLAN PRO]
// Kaart "batterijplanpro-piek": Vlaams capaciteitstarief, per dag de hoogste kwartierpiek met de doelgrens en de maandpieken van de laatste 12 maanden.
// Bron: sensor.batterijplan_pro_piek_maand. De kaart rekent niets en leest alleen de staat van die sensor.
(function () {
  var TXT = {
  "nl": {
    "piekTitel": "Piek deze maand",
    "piekSub": "Hoogste kwartierpiek per dag, met de doelgrens van Pro",
    "uit": "Alleen met Vlaanderen aan. Nu is de kwartierberekening uit.",
    "leeg": "Nog geen kwartieren gemeten. Na het eerste volle kwartier verschijnt hier de piek.",
    "lijn": "Hoogste kwartier van de dag",
    "grens": "Doelgrens",
    "kw": "kW",
    "maanden": "Maandpieken, laatste 12 maanden",
    "hMaand": "Maand",
    "hPiek": "Piek",
    "hMet": "Met batterij",
    "hZonder": "Alleen net",
    "hBesp": "Besparing",
    "lopend": "lopend",
    "lz": "Hoogste kwartier alleen net",
    "fl": "Gemiddelde dat Fluvius rekent (laatste 12 maandpieken, elke maand minstens {min} kW): met batterij {g} kW; alleen net {z} kW (over {nz} {mnd}).",
    "fl2": "Met batterij is dat ongeveer € {k} per jaar capaciteitstarief. De batterij scheelt ongeveer € {b} per jaar (verschil in kW × € {t} per kW per jaar).",
    "uitleg": "De maandpiek is het kwartier waarin je die maand het meeste stroom van het net haalde. Alleen net is wat die piek zonder je batterijen was geweest. Voorbeeld: een piek die 2 kW lager is, scheelt bij € 50 per kW per jaar ongeveer € 8 per maand. Een piek telt altijd voor minstens 2,5 kW. ▲ is hoger dan de maand ervoor, ▼ is lager.",
    "maand1": "maand",
    "maand2": "maanden"
  },
  "en": {
    "piekTitel": "Peak this month",
    "piekSub": "Highest quarter-hour peak per day, with the Pro target limit",
    "uit": "Only with Flanders on. The quarter calculation is off now.",
    "leeg": "No quarters measured yet. The peak appears after the first full quarter.",
    "lijn": "Highest quarter of the day",
    "grens": "Target limit",
    "kw": "kW",
    "maanden": "Monthly peaks, last 12 months",
    "hMaand": "Month",
    "hPiek": "Peak",
    "hMet": "With battery",
    "hZonder": "Grid only",
    "hBesp": "Saving",
    "lopend": "running",
    "lz": "Highest quarter grid only",
    "fl": "Average Fluvius calculates (last 12 monthly peaks, each month at least {min} kW): with battery {g} kW; grid only {z} kW (over {nz} {mnd}).",
    "fl2": "With the battery that is about € {k} per year capacity tariff. The battery saves about € {b} per year (difference in kW × € {t} per kW per year).",
    "uitleg": "The monthly peak is the quarter in which you took the most power from the grid that month. Grid only is what that peak would have been without your batteries. Example: a peak that is 2 kW lower saves about € 8 per month at € 50 per kW per year. A peak always counts for at least 2.5 kW. ▲ is higher than the month before, ▼ is lower.",
    "maand1": "month",
    "maand2": "months"
  },
  "de": {
    "piekTitel": "Spitze diesen Monat",
    "piekSub": "Höchste Viertelstundenspitze pro Tag, mit der Zielgrenze von Pro",
    "uit": "Nur mit Flandern an. Die Viertelstundenberechnung ist jetzt aus.",
    "leeg": "Noch keine Viertelstunden gemessen. Nach der ersten vollen Viertelstunde erscheint hier die Spitze.",
    "lijn": "Höchste Viertelstunde des Tages",
    "grens": "Zielgrenze",
    "kw": "kW",
    "maanden": "Monatsspitzen, letzte 12 Monate",
    "hMaand": "Monat",
    "hPiek": "Spitze",
    "hMet": "Mit Batterie",
    "hZonder": "Nur Netz",
    "hBesp": "Ersparnis",
    "lopend": "laufend",
    "lz": "Höchste Viertelstunde nur Netz",
    "fl": "Durchschnitt, den Fluvius rechnet (letzte 12 Monatsspitzen, jeder Monat mindestens {min} kW): mit Batterie {g} kW; nur Netz {z} kW (über {nz} {mnd}).",
    "fl2": "Mit Batterie sind das etwa € {k} pro Jahr Kapazitätstarif. Die Batterie spart etwa € {b} pro Jahr (Unterschied in kW × € {t} pro kW und Jahr).",
    "uitleg": "Die Monatsspitze ist die Viertelstunde, in der du in dem Monat am meisten Strom aus dem Netz geholt hast. Nur Netz ist, was diese Spitze ohne deine Batterien gewesen wäre. Beispiel: eine Spitze, die 2 kW niedriger ist, spart bei 50 € je kW und Jahr etwa 8 € im Monat. Eine Spitze zählt immer für mindestens 2,5 kW. ▲ ist höher als im Monat davor, ▼ ist niedriger.",
    "maand1": "Monat",
    "maand2": "Monate"
  }
};
  // Kleuren zoals de capaciteitskaart: paars = wat nodig is/was, geel = grens, groen = ruimte
  var PAARS = '#8B5CF6', GEEL = '#F59E0B', GROEN = '#22C55E', ROOD = '#EF4444';
  var CSS = ':host{display:block}.kop{display:flex;align-items:baseline;gap:10px;flex-wrap:wrap}' +
    '.titel{font-size:18px;font-weight:600;color:var(--bpp-tekst,var(--primary-text-color,#fff))}' +
    '.exp{font-size:11px;letter-spacing:.06em;text-transform:uppercase;color:#f59e0b;border:1px solid #f59e0b;border-radius:10px;padding:1px 8px}' +
    '.sub{font-size:12.5px;color:var(--bpp-gedempt,var(--secondary-text-color,#9ca3af));margin:2px 0 8px}' +
    '.leg{display:flex;gap:16px;font-size:12px;color:var(--bpp-gedempt,var(--secondary-text-color,#9ca3af));margin:4px 0 8px;flex-wrap:wrap}.leg i{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:5px}' +
    '.tekst{font-size:13px;line-height:1.5;color:var(--bpp-tekst,var(--primary-text-color,#fff));margin:6px 0}' +
    '.ptit{margin-top:14px;font-weight:600;color:var(--bpp-tekst,var(--primary-text-color,#fff))}' +
    'table{border-collapse:collapse;width:100%;font-size:13px;margin-top:6px;color:var(--bpp-tekst,var(--primary-text-color,#fff))}' +
    'th,td{padding:5px 8px;border-bottom:1px solid #ffffff14;text-align:right;font-weight:400}th:first-child,td:first-child{text-align:center;width:28px}' +
    'td.m,th.m{text-align:left}tr.hd th{font-size:11.5px;color:var(--bpp-gedempt,var(--secondary-text-color,#9ca3af))}tr.nu td{font-weight:600}' +
    '.up{color:#f59e0b}.down{color:#22c55e}' +
    '.voet{font-size:11.5px;line-height:1.5;color:var(--bpp-gedempt,var(--secondary-text-color,#9ca3af));border-top:1px solid #ffffff14;margin-top:10px;padding-top:8px}' +
    '.fl{font-size:13px;line-height:1.55;color:var(--bpp-tekst,var(--primary-text-color,#fff));margin-top:10px}' +
    '.grid3{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin:8px 0}' +
    '.box{background:#ffffff0d;border-radius:12px;padding:10px 12px}.box b{display:block;font-size:22px;color:var(--bpp-tekst,var(--primary-text-color,#fff))}' +
    '.box span{font-size:11.5px;color:var(--bpp-gedempt,var(--secondary-text-color,#9ca3af))}' +
    '.bar{height:8px;border-radius:4px;background:#ffffff14;margin:4px 0 10px;overflow:hidden}.bar i{display:block;height:100%}' +
    '.bl{font-size:12px;color:var(--bpp-gedempt,var(--secondary-text-color,#9ca3af));display:flex;justify-content:space-between}';
  function esc(s) { return String(s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  function fill(s, o) { return s.replace(/\{(\w+)\}/g, function (m, k) { return o[k] !== undefined ? o[k] : m; }); }

  // A card is drawn again when a state changes (every ~10 s). On a phone (touch scrolling) a redraw that replaces the elements under the finger, or that sets the scroll
  // position again, makes the screen jump. So bewaarRoot makes every redraw of a card change only what really differs: the new HTML is compared with what is on the screen
  // and only the changed text, attributes and elements are touched (nothing changed = nothing touched). Elements that carry an event listener are kept as they are
  // when they did not change, so their listeners stay and are not added twice. The scroll positions of the window around the card (also through slots), of lists in
  // the card and the focus with typed text and cursor are kept too, and a scroll position is only set when it really moved.
  var BP_RONDE = { nodes: [], plan: false };
  (function () {  // remember which elements got a listener, and do not give a kept element the same listeners again in the same redraw
    if (typeof EventTarget === 'undefined' || EventTarget.prototype.__bppBewaar) return;
    var orig = EventTarget.prototype.addEventListener;
    EventTarget.prototype.addEventListener = function (t, f, o) {
      if (this && this.nodeType === 1) { if (this.__bppRonde) return; this.__bppL = true; }
      return orig.call(this, t, f, o);
    };
    EventTarget.prototype.__bppBewaar = true;
  })();
  function bpHoud(n) {
    var all = [n].concat(n.querySelectorAll ? Array.prototype.slice.call(n.querySelectorAll('*')) : []);
    all.forEach(function (x) { x.__bppRonde = true; BP_RONDE.nodes.push(x); });
    if (!BP_RONDE.plan) { BP_RONDE.plan = true; Promise.resolve().then(function () { BP_RONDE.nodes.forEach(function (x) { x.__bppRonde = false; }); BP_RONDE.nodes = []; BP_RONDE.plan = false; }); }
  }
  function bpAttrs(a, b, actief) {
    var i, x;
    for (i = b.attributes.length - 1; i >= 0; i--) { x = b.attributes[i]; if (a.getAttribute(x.name) !== x.value) a.setAttribute(x.name, x.value); }
    for (i = a.attributes.length - 1; i >= 0; i--) { x = a.attributes[i]; if (!b.hasAttribute(x.name)) a.removeAttribute(x.name); }
    if (/^(INPUT|TEXTAREA|SELECT)$/.test(a.nodeName) && a !== actief) {  // the shown value follows the new HTML, except in the field the user is typing in
      if (a.value !== b.value) a.value = b.value;
      if ('checked' in a && a.checked !== b.checked) a.checked = b.checked;
    }
  }
  function bpSync(oud, nieuw, actief) {
    var nn = Array.prototype.slice.call(nieuw.childNodes), i, a, b;
    for (i = 0; i < nn.length; i++) {
      a = oud.childNodes[i]; b = nn[i];
      if (!a) { oud.appendChild(b); continue; }
      if (a.nodeType !== b.nodeType || (a.nodeType === 1 && (a.nodeName !== b.nodeName || a.namespaceURI !== b.namespaceURI))) { oud.replaceChild(b, a); continue; }
      if (a.nodeType !== 1) { if (a.nodeValue !== b.nodeValue) a.nodeValue = b.nodeValue; continue; }
      if (a.hasAttribute('data-dyn') && b.hasAttribute('data-dyn')) continue;  // state that a script keeps on the page (the line and the box of the hover): a redraw leaves it
      if (a.__bppL) {  // an element with listeners: kept when it is the same, otherwise built again (the redraw wires it again)
        if (a.outerHTML === b.outerHTML) bpHoud(a); else oud.replaceChild(b, a);
        continue;
      }
      bpAttrs(a, b, actief);
      bpSync(a, b, actief);
    }
    while (oud.childNodes.length > nn.length) oud.removeChild(oud.lastChild);
  }
  function bewaarRoot(root) {
    if (!root || root.__bewaard) return root;
    var d = null, p = Object.getPrototypeOf(root), plain = '';
    while (p && !d) { d = Object.getOwnPropertyDescriptor(p, 'innerHTML'); p = Object.getPrototypeOf(p); }
    var zet = d && d.set ? function (v) { d.set.call(root, v); } : function (v) { plain = v; }, haal = d && d.get ? function () { return d.get.call(root); } : function () { return plain; };
    var kan = function () { try { return typeof document !== 'undefined' && root.nodeType === 11 && root.childNodes && root.childNodes.length > 0 && 'content' in document.createElement('template'); } catch (e) { return false; } };
    var op = function (n) { return n.assignedSlot || n.parentElement || (n.getRootNode && n.getRootNode() && n.getRootNode().host) || null; };  // up the tree as drawn, also through slots
    var vang = function () {
      var st = { sc: [], inner: [], foc: null }, n = root.host, i, els, a;
      while (n) { if (n.scrollTop > 0 || n.scrollLeft > 0) st.sc.push([n, n.scrollTop, n.scrollLeft]); n = op(n); }
      var se = typeof document !== 'undefined' && document.scrollingElement; if (se && (se.scrollTop > 0 || se.scrollLeft > 0)) st.sc.push([se, se.scrollTop, se.scrollLeft]);
      els = root.querySelectorAll ? root.querySelectorAll('*') : [];
      for (i = 0; i < els.length; i++) if (els[i].scrollTop > 0 || els[i].scrollLeft > 0) st.inner.push([i, els[i].tagName, els[i].scrollTop, els[i].scrollLeft]);
      a = root.activeElement;
      if (a && /^(INPUT|TEXTAREA|SELECT)$/.test(a.tagName)) {
        var fl = root.querySelectorAll('input,textarea,select');
        for (i = 0; i < fl.length; i++) if (fl[i] === a) st.foc = { i: i, v: a.value, s: a.selectionStart, e: a.selectionEnd, rng: a.type === 'range' };
      }
      return st;
    };
    var zetBack = function (st) {
      st.sc.forEach(function (x) { if (x[0].scrollTop !== x[1]) x[0].scrollTop = x[1]; if (x[0].scrollLeft !== x[2]) x[0].scrollLeft = x[2]; });  // only when it really moved: a scroll that is still going on is not interrupted
      var els = root.querySelectorAll ? root.querySelectorAll('*') : [];
      st.inner.forEach(function (x) { var e = els[x[0]]; if (e && e.tagName === x[1]) { if (e.scrollTop !== x[2]) e.scrollTop = x[2]; if (e.scrollLeft !== x[3]) e.scrollLeft = x[3]; } });
    };
    Object.defineProperty(root, 'innerHTML', { configurable: true, get: haal, set: function (v) {
      var st = vang(), s = String(v);
      if (kan()) { var tpl = document.createElement('template'); tpl.innerHTML = s; bpSync(root, tpl.content, root.activeElement); } else zet(s);
      zetBack(st);
      if (st.foc) {
        var fl = root.querySelectorAll('input,textarea,select'), e = fl[st.foc.i];
        if (e && e !== root.activeElement) { try { e.focus({ preventScroll: true }); if (!st.foc.rng && e.value !== st.foc.v) e.value = st.foc.v; if (st.foc.s !== null && e.setSelectionRange) e.setSelectionRange(st.foc.s, st.foc.e); } catch (err) { /* a field type without a cursor */ } }
      }
      if (typeof requestAnimationFrame === 'function') requestAnimationFrame(function () { zetBack(st); });  // once more after the browser has laid the new content out
    } });
    root.__bewaard = true;
    return root;
  }
  class Basis extends HTMLElement {
    setConfig(c) {
      this._c = Object.assign({ taal: '' }, c || {});
      if (!this.shadowRoot) bewaarRoot(this.attachShadow({ mode: 'open' }));
      this._sig = null;
    }
    getCardSize() { return 6; }
    getGridOptions() { return { columns: 'full', rows: 'auto' }; }
    _lng() { var l = this._c.taal || String((this._h && this._h.language) || 'nl').slice(0, 2); return TXT[l] ? l : 'nl'; }
    _t() { return TXT[this._lng()]; }
    _num(v, d) { return Number(v).toLocaleString(this._lng(), { minimumFractionDigits: d, maximumFractionDigits: d }); }
    _kw(w, d) { return this._num(Number(w) / 1000, d === undefined ? 1 : d); }
    set hass(h) {
      this._h = h;
      var s = h.states[this._id];
      var extra = this._extra ? this._extra(h) : '';
      var sig = (s ? s.last_updated + s.state : '-') + '|' + extra + '|' + this._lng();
      if (sig === this._sig) return;
      this._sig = sig;
      this.shadowRoot.innerHTML = '<style>' + CSS + '</style><style>ha-card{background:var(--bpp-kaart,var(--ha-card-background,var(--card-background-color,#fff)));color:var(--bpp-tekst,var(--primary-text-color,#e1e1e1));border-color:var(--bpp-lijn,var(--ha-card-border-color,var(--divider-color,#e0e0e0)))}</style><ha-card>' + this._body(s, h) + '</ha-card>';
    }
    _kop(titel, sub) {
      return '<div class="kop"><span class="titel">' + esc(titel) + '</span></div><div class="sub">' + esc(sub) + '</div>';
    }
    _geen(titel, sub, t) { return this._kop(titel, sub) + '<div class="tekst">' + esc(t.uit) + '</div>'; }
  }

  // ---------- custom:batterijplan-piek ----------
  class BatterijplanPiekCard extends Basis {
    constructor() { super(); this._id = 'sensor.batterijplan_pro_piek_maand'; }
    _chart(a, t) {
      var W = 700, H = 230, L = 44, R = 12, T = 14, B = 30, self = this;
      var mk = String(a.maand || ''), y0 = +mk.slice(0, 4), m0 = +mk.slice(5, 7);
      var n = new Date(y0, m0, 0).getDate();
      var pts = (a.dagen || []).map(function (d) { return [+String(d[0]).slice(8, 10), Number(d[1])]; });
      var ptz = (a.dagen_zonder || []).map(function (d) { return [+String(d[0]).slice(8, 10), Number(d[1])]; });
      var gr = Number(a.doelgrens) || 0, mx = Math.max(gr, 1000);
      pts.forEach(function (p) { mx = Math.max(mx, p[1]); });
      ptz.forEach(function (p) { mx = Math.max(mx, p[1]); });
      mx = Math.ceil(mx * 1.1 / 1000) * 1000;
      var pw = W - L - R, ph = H - T - B;
      function x(d) { return L + (d - 1) / Math.max(n - 1, 1) * pw; }
      function y(w) { return T + ph - (w / mx) * ph; }
      var base = y(0), o = '<svg viewBox="0 0 ' + W + ' ' + H + '" width="100%" role="img" aria-label="' + esc(t.piekTitel) + '">';
      for (var g = 0; g <= 4; g++) {
        var gv = mx * g / 4;
        o += '<line x1="' + L + '" x2="' + (W - R) + '" y1="' + y(gv) + '" y2="' + y(gv) + '" stroke="#ffffff" stroke-opacity=".08"/>' +
          '<text x="' + (L - 6) + '" y="' + (y(gv) + 4) + '" text-anchor="end" font-size="11" fill="#9ca3af">' + self._num(gv / 1000, 1) + '</text>';
      }
      if (ptz.length > 1) {
        var dz = 'M' + x(ptz[0][0]) + ',' + y(ptz[0][1]);
        ptz.slice(1).forEach(function (p) { dz += ' L' + x(p[0]) + ',' + y(p[1]); });
        o += '<path d="' + dz + '" fill="none" stroke="#9ca3af" stroke-width="1.6" stroke-opacity=".8"/>';
      }
      if (pts.length) {
        var d = 'M' + x(pts[0][0]) + ',' + y(pts[0][1]);
        pts.slice(1).forEach(function (p) { d += ' L' + x(p[0]) + ',' + y(p[1]); });
        o += '<path d="' + d + ' L' + x(pts[pts.length - 1][0]) + ',' + base + ' L' + x(pts[0][0]) + ',' + base + ' Z" fill="' + PAARS + '" fill-opacity=".45"/>' +
          '<path d="' + d + '" fill="none" stroke="' + PAARS + '" stroke-width="2.2"/>';
        pts.forEach(function (p) {
          var over = gr > 0 && p[1] > gr;
          o += '<circle cx="' + x(p[0]) + '" cy="' + y(p[1]) + '" r="' + (n <= 31 ? 3 : 2) + '" fill="' + (over ? ROOD : PAARS) + '"><title>' + esc(p[0] + '-' + mk.slice(5, 7) + ': ' + self._kw(p[1], 1) + ' ' + t.kw) + '</title></circle>';
        });
      }
      if (gr > 0) {
        o += '<line x1="' + L + '" x2="' + (W - R) + '" y1="' + y(gr) + '" y2="' + y(gr) + '" stroke="' + GEEL + '" stroke-width="2.2" stroke-dasharray="7 4"/>' +
          '<text x="' + (W - R - 4) + '" y="' + (y(gr) - 7) + '" text-anchor="end" font-size="11.5" font-weight="600" fill="' + GEEL + '">' + esc(t.grens) + ' ' + self._kw(gr, 1) + ' ' + t.kw + '</text>';
      }
      for (var d2 = 1; d2 <= n; d2++) {
        if (d2 === 1 || d2 % 5 === 0 || d2 === n) o += '<text x="' + x(d2) + '" y="' + (H - 10) + '" text-anchor="middle" font-size="10.5" fill="#9ca3af">' + d2 + '</text>';
      }
      return o + '</svg>';
    }
    _tabel(a, t) {
      var self = this, lng = this._lng(), rows = a.maanden || [];
      if (!rows.length) return '';
      var naam = function (mk) { return new Date(+mk.slice(0, 4), +mk.slice(5, 7) - 1, 1).toLocaleDateString(lng, { month: 'short', year: 'numeric' }); };
      var pijl = { up: '<span class="up">▲</span>', down: '<span class="down">▼</span>', same: '=' };
      var eur = function (v) { return v === null || v === undefined ? '–' : (v < 0 ? '-' : '') + '€ ' + self._num(Math.abs(v), 2); };
      var body = rows.map(function (r) {
        return '<tr' + (r.lopend ? ' class="nu"' : '') + '><td>' + (pijl[r.trend] || '') + '</td><td class="m">' + esc(naam(r.maand)) +
          (r.lopend ? ' <small>(' + esc(t.lopend) + ')</small>' : '') + '</td><td>' + self._kw(r.piek, 1) + ' ' + esc(t.kw) + '</td><td>' +
          (r.zonder === null || r.zonder === undefined ? '–' : self._kw(r.zonder, 1) + ' ' + esc(t.kw)) + '</td><td>' + eur(r.besparing_eur) + '</td></tr>';
      }).join('');
      return '<div class="ptit">' + esc(t.maanden) + '</div><table><tr class="hd"><th></th><th class="m">' + esc(t.hMaand) + '</th><th>' + esc(t.hMet) + '</th><th>' +
        esc(t.hZonder) + '</th><th>' + esc(t.hBesp) + '</th></tr>' + body + '</table>';
    }
    _body(s, h) {
      var t = this._t();
      if (!s || s.state === 'unavailable' || s.state === 'unknown') return this._geen(t.piekTitel, t.piekSub, t);
      var a = s.attributes || {};
      var out = this._kop(t.piekTitel, t.piekSub);
      if (!(a.dagen || []).length && !(a.maanden || []).length) return out + '<div class="tekst">' + esc(t.leeg) + '</div>';
      out += this._chart(a, t) + '<div class="leg"><span><i style="background:' + PAARS + ';opacity:.6"></i>' + esc(t.lijn) + '</span><span><i style="background:#9ca3af"></i>' + esc(t.lz) + '</span><span><i style="background:' + GEEL + '"></i>' + esc(t.grens) + '</span></div>';
      out += this._tabel(a, t);
      if (a.gemiddelde !== null && a.gemiddelde !== undefined) {
        var mnd = a.aantal_maanden_zonder === 1 ? t.maand1 : t.maand2;
        out += '<div class="fl">' + esc(fill(t.fl, { g: this._kw(a.gemiddelde, 1), z: a.gemiddelde_zonder === null || a.gemiddelde_zonder === undefined ? '–' : this._kw(a.gemiddelde_zonder, 1),
          nz: a.aantal_maanden_zonder || 0, mnd: mnd, min: this._kw(a.minimum || 2500, 1) })) + '</div>';
        if (a.besparing_jaar !== null && a.besparing_jaar !== undefined) {
          out += '<div class="fl">' + esc(fill(t.fl2, { k: this._num(a.kosten_jaar || 0, 0), b: this._num(a.besparing_jaar, 0), t: this._num(a.tarief || 0, 2) })) + '</div>';
        }
      }
      out += '<div class="voet">' + esc(t.uitleg) + '</div>';
      return out;
    }
  }

  if (!customElements.get('batterijplanpro-piek')) customElements.define('batterijplanpro-piek', BatterijplanPiekCard);
  window.customCards = window.customCards || [];
  window.customCards.push({ type: 'batterijplanpro-piek', name: 'Batterijplan Pro piek', description: 'Vlaanderen: piek deze maand en maandpieken' });
})();

// (1.0.9) the cards start by themselves: a dashboard opened while this file was still loading shows an error card for each card of Pro, and Home Assistant does not always try again. Ask those cards to rebuild a few times.
(function () {
  if (typeof document === 'undefined' || !document.querySelector || !document.querySelector('home-assistant')) return;
  const rescue = root => {
    root.querySelectorAll('hui-error-card').forEach(el => {
      let cfg = '';
      try { cfg = JSON.stringify(el._config || el.config || {}); } catch (e) { /* not readable: leave it */ }
      if (/batterijplan(pro|-pro2)-/.test(cfg)) el.dispatchEvent(new Event('ll-rebuild', { bubbles: true, composed: true }));
    });
    root.querySelectorAll('*').forEach(el => { if (el.shadowRoot) rescue(el.shadowRoot); });
  };
  [300, 1000, 2500, 5000, 10000].forEach(ms => setTimeout(() => rescue(document), ms));
})();
