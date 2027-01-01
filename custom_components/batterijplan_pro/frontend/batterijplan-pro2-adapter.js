// Translation layer for the cards taken over from the previous version.
// The cards of the previous version (batterijplan-pro2-*.js, copied one to one) read the entities of 2.x (sensor.batterijplan, sensor.batterijplan_meerwaarde,
// switch.batterijplan_live, ...) and the long-term statistics of the recorder. Pro has its own sensors. This file is the ONE place that gives the copied cards
// what they expect, made from Pro's own sensors, so the copied code stays as it is:
//   * states:   synthetic 2.x entities (and aliases of Pro's setting entities) next to the real ones;
//   * callWS:   the statistics of sensor.batterijplan_meerwaarde come from Pro's own day ledger (5 years) and today's quarters, not from the recorder;
//   * service:  switch.batterijplan_live -> Pro's mode (Shadow / Steer), the rule switches -> Pro's rule switches.
// "NOM alone" of 2.x is Pro's own reference: the ordinary zero-on-the-meter battery that Pro calculates itself.
// It reads states and Pro's own entities only. It never calls anything on its own.
(function () {
  if (window.proAdapt) return;
  var P = 'batterijplan_pro_', ID = {
    plan: 'sensor.' + P + 'plan', tot: 'sensor.' + P + 'verschil_totaal', dag: 'sensor.' + P + 'verschil_vandaag', uitv: 'sensor.' + P + 'uitvoering',
    bron: 'sensor.' + P + 'bronnen', live: 'sensor.' + P + 'live', bat: 'sensor.' + P + 'batterij', mode: 'select.' + P + 'stuurmodus', totb: 'sensor.' + P + 'tot_bruikbaar'
  };
  // 2.x entity -> Pro's own entity (same state, same attributes)
  var ALIAS = {
    'switch.batterijplan_regel_laden': 'switch.' + P + 'regel_laden',
    'switch.batterijplan_regel_ontladen': 'switch.' + P + 'regel_ontladen', 'switch.batterijplan_regel_vasthouden': 'switch.' + P + 'regel_vasthouden',
    'switch.batterijplan_regel_terugleveren': 'switch.' + P + 'regel_terugleveren', 'switch.batterijplan_regel_auto': 'switch.' + P + 'regel_auto',
    'switch.batterijplan_regel_piekafvlakking': 'switch.' + P + 'regel_piekafvlakking', 'switch.batterijplan_vlaanderen': 'switch.' + P + 'vlaanderen',
    'sensor.batterijplan_piek_maand': 'sensor.' + P + 'piek_maand', 'sensor.batterijplan_kwartier': 'sensor.' + P + 'kwartier'
  };
  function lijst(v) { if (typeof v === 'string') { try { v = JSON.parse(v.replace(/'/g, '"').replace(/None/g, 'null').replace(/True/g, 'true').replace(/False/g, 'false')); } catch (e) { v = []; } } return Array.isArray(v) ? v : []; }
  function num(v) { var n = Number(v); return v !== null && v !== undefined && v !== '' && isFinite(n) ? n : null; }
  function iso(d) { return d.getFullYear() + '-' + ('0' + (d.getMonth() + 1)).slice(-2) + '-' + ('0' + d.getDate()).slice(-2); }
  function tst(entity, state, attrs, bron) { var b = bron || {}; return { entity_id: entity, state: state === null || state === undefined ? 'unknown' : String(state), attributes: attrs || {}, last_updated: b.last_updated || 'x', last_changed: b.last_changed || b.last_updated || 'x', context: { id: '', parent_id: null, user_id: null } }; }

  // ---- the plan like 2.x publishes it: [t, price ct, kind, action NOM, charge NOM, action plan, charge plan, solar kW, cautious solar kW], kosten_nom, kosten_plan, ...
  // "NOM" is Pro's reference (Zero on the Meter). A quarter only counts as "different from the reference" when the battery movement really differs:
  // another label for doing nothing (hold or solar only) is not a difference, so the copied card colours the same quarters as Pro's own chart did.
  function plan2x(S) {
    var p = S[ID.plan], pa = (p && p.attributes) || {}, pts = lijst(pa.punten), ref = lijst(pa.referentie), refM = {}, onder = num(pa.onder_kwh) || 0, bat = ((S[ID.bat] || {}).attributes) || {};
    var lv0 = num(bat.bruikbaar), vg = pa.vergelijking || {}, uit = ((S[ID.uitv] || {}).attributes) || {}, inst = pa.instellingen || {};
    var delta = num(vg.start_verschil_kwh) || 0;  // what Pro holds more than Nul op de Meter (its own imaginary battery) now: it is already in the value of the past, not in the plan of what comes next
    ref.forEach(function (q) { refM[q[0]] = q; });
    var anders = Array.isArray(pa.afwijkend) ? pa.afwijkend : null;  // which quarters these are comes from Pro, the same list the shared plan uses; the sum below only without that list
    var rows = [], kw = [], prevP = lv0, prevR = lv0 === null ? null : lv0 - delta, minBuy = Infinity;
    pts.forEach(function (q) {
      var r = refM[q[0]], lp = Math.max(q[7] - onder, 0), lr = r ? Math.max(r[2] - onder, 0) : lp;
      var echt = anders ? !!r && anders.indexOf(q[0]) >= 0 : !!r && r[1] !== q[6] && prevP !== null && prevR !== null && Math.abs((lp - prevP) - (lr - prevR)) >= 0.05;
      rows.push([q[0], Math.round(q[1] * 1000) / 10, 0, echt ? r[1] : q[6], Math.round(lr * 1000) / 1000, q[6], Math.round(lp * 1000) / 1000, Math.round(q[4] * 400) / 100, Math.round(q[4] * 400) / 100,
        num(q[2]) === null ? null : Math.round(q[2] * 1000) / 10]);  // the feed-in price, shown in the quarters in which Pro feeds in: the purchase price says nothing about what that earns
      kw.push([r ? r[3] : q[10], q[10]]);
      prevP = lp; prevR = lr; minBuy = Math.min(minBuy, q[1]);
    });
    var first = rows[0], eind = num(pa.eindwaarde);
    var bruik = function (v) { var n = num(v); return n === null ? null : Math.round(Math.max(n - onder, 0) * 1000) / 1000; };  // (13-12-2026) the past in usable kWh, as the plan
    var terug = lijst(pa.terug).filter(Array.isArray).map(function (r) { return [num(r[0]), bruik(r[1]), bruik(r[2]), String(r[3] || '')]; });
    return tst('sensor.batterijplan', vg.voordeel === undefined ? 'unknown' : vg.voordeel, {
      punten: rows, terug: terug, terug_prijs: lijst(pa.terug_prijs).filter(Array.isArray).map(function (r) { return [num(r[0]), Math.round(num(r[1]) * 1000) / 10]; }), terug_zon: lijst(pa.terug_zon).filter(Array.isArray).map(function (r) { return [num(r[0]), num(r[1])]; }), zon_dag: pa.zon_dag || null, prijsbron_info: pa.prijsbron_info || {}, zon_ruw: lijst(pa.zon_ruw).filter(Array.isArray).map(function (r) { return [num(r[0]), num(r[1])]; }), kw: kw, pmin_b: eind !== null && eind > 0 ? eind : (isFinite(minBuy) ? minBuy : 0), nom_delta: delta, nom_lading: lv0 === null ? null : Math.max(Math.round((lv0 - delta) * 1000) / 1000, 0), kosten_nom: vg.kosten_gewoon, kosten_plan: vg.kosten_pro, opbrengst: vg.voordeel, volgt_nom: !!vg.volgt_nom,
      lading: lv0, start: first ? first[0] : null, komend_kwartier: first ? first[0] : null, actie: first ? first[5] : null, nom_actie: first ? first[3] : null,
      modus: uit.actief === 'sturen' ? 'live' : 'schaduw', contract: 'dynamisch', tarief: inst.tarief || 'enkel', versie: pa.versie, nom_strategie: null, zon_vandaag: null, zon_morgen: null, vlaanderen: !!inst.vlaanderen, prijsverschil_nu: pa.prijsverschil_nu || null, onderhoud: pa.onderhoud || null, prijsbron: pa.prijsbron || null, inhoud: pa.inhoud || null, geen_prijzen: pa.geen_prijzen || null
    }, p);
  }
  function profiel2x(S) {
    var pa = ((S[ID.plan] || {}).attributes) || {}, le = pa.leren || {}, dagen = Number(le.dagen) || 0, prof = Array.isArray(le.profiel) ? le.profiel : [], n = [], uur = [], i;
    for (i = 0; i < 24; i++) { n.push(Math.round(dagen * 4 * 100) / 100); uur.push(typeof prof[i] === 'number' ? prof[i] : null); }
    return { profiel: tst('sensor.batterijplan_verbruiksprofiel', le.staat === 'prima' ? 'prima' : le.staat === 'grof' ? 'grof' : 'meten', { n: n, uur: uur }, S[ID.plan]), voorspelling: tst('sensor.batterijplan_voorspelling', le.oordeel || 'nog aan het meten', {}, S[ID.plan]) };
  }
  // the day ledger of Pro as one list [day, benefit, benefit versus grid only, quarters], oldest first
  // The value of a day = the grid cost difference of the ledger + the value of the stored energy that Pro holds more (or less) than the ordinary battery at the end of the day (a column of its own,
  // dagboek_voorraad). Without that a night of charging looks like a loss on the day it is paid and a gain on the day it is used.
  function boek(S) {
    var a = (S[ID.tot] || {}).attributes || {}, vr = {};
    lijst(a.dagboek_voorraad).forEach(function (r) { if (Array.isArray(r) && r.length >= 2) vr[r[0]] = Number(r[1]) || 0; });
    return lijst(a.dagboek).filter(function (r) { return Array.isArray(r) && r.length >= 2; }).map(function (r) { var x = r.slice(); x[1] = (Number(r[1]) || 0) + (vr[r[0]] || 0); return x; });
  }
  function meerwaarde2x(S) {
    var b = boek(S), tot = 0; b.forEach(function (r) { tot += Number(r[1]) || 0; });
    var dmy = b.length ? String(b[0][0]).split('-').reverse().join('-') : '', ta = ((S[ID.tot] || {}).attributes) || {}, ac = ta.acties || {};
    var sturen = ((S[ID.mode] || {}).state) === 'sturen', tr = Math.round(tot * 10000) / 10000;
    // 2.x splits what was earned into "live" and "shadow": Pro has one ledger of what its decisions earn against Nul op de Meter; while Pro does not steer that is "shadow" (would have earned)
    return tst('sensor.batterijplan_meerwaarde', tr, { sinds: dmy, dag_datum: iso(new Date()), aantekeningen: (((S[ID.dag] || {}).attributes) || {}).aantekeningen || {}, niet_vergeleken: (((S[ID.dag] || {}).attributes) || {}).niet_vergeleken || 0,
      eur_live: sturen ? tr : 0, eur_schaduw: sturen ? 0 : tr, kwartieren_ontladen: Number(ac.O) || 0, kwartieren_vastgehouden: Number(ac.H) || 0, kwartieren_teruggeleverd: Number(ac.V) || 0 }, S[ID.tot]);
  }
  // the value of the contract year (from the day of the contract on): the days of the ledger with the value of the stored energy, like every other figure
  function periode2x(S) {
    var cj = ((((S[ID.tot] || {}).attributes) || {}).contractjaar) || {}, van = cj.vanaf, tot = 0, n = 0;
    boek(S).forEach(function (r) { if (!van || String(r[0]) >= van) { tot += Number(r[1]) || 0; n++; } });
    return tst('sensor.batterijplan_meerwaarde_periode', n ? Math.round(tot * 10000) / 10000 : 'unknown', { periode_start: van || '' }, S[ID.tot]);
  }
  function lading2x(S) {
    var bat = ((S[ID.bat] || {}).attributes) || {}, pa = ((S[ID.plan] || {}).attributes) || {}, now = num(bat.bruikbaar), onder = num(pa.onder_kwh) || 0, vw = num(pa.verwacht_nu_kwh), at = {};
    if (vw !== null && vw > onder + 0.05) at.lading_plan = Math.round((vw - onder) * 1000) / 1000;
    // the charge level of the batteries themselves and the reserve: the kWh above is only what lies above the lowest level, which a reserve raises
    var soc = num(bat.soc), res = num((((S[ID.totb] || {}).attributes) || {}).reserve_kwh);
    if (soc !== null) at.soc = soc;
    if (res !== null && res > 0) at.reserve = res;
    return tst('sensor.batterijplan_lading', now === null ? 'unknown' : now, at, S[ID.bat]);
  }
  function synth(S) {
    var o = {}, pr = profiel2x(S), md = (S[ID.mode] || {}).state;
    o['sensor.batterijplan'] = plan2x(S); o['sensor.batterijplan_lading'] = lading2x(S); o['sensor.batterijplan_meerwaarde'] = meerwaarde2x(S); o['sensor.batterijplan_meerwaarde_periode'] = periode2x(S);
    o['sensor.batterijplan_verbruiksprofiel'] = pr.profiel; o['sensor.batterijplan_voorspelling'] = pr.voorspelling; o['switch.batterijplan_live'] = tst('switch.batterijplan_live', md === 'sturen' ? 'on' : 'off', {}, S[ID.mode]);
    return o;
  }

  // ---- long-term statistics of sensor.batterijplan_meerwaarde from Pro's own data: days (and months, years) from the ledger, today's quarters from the shadow rows
  function kwartierenVandaag(S) { return lijst(((S[ID.dag] || {}).attributes || {}).kwartieren); }
  function statistieken(S, msg) {
    var id = (msg.statistic_ids || [])[0], out = {}, b = boek(S), per = msg.period || 'day', van = msg.start_time ? Date.parse(msg.start_time) : 0, tot = msg.end_time ? Date.parse(msg.end_time) : Infinity;
    var cum = {}, c = 0, vandaag = iso(new Date()), vNu = 0, rijen = [];
    if (id !== 'sensor.batterijplan_meerwaarde') return null;
    b.forEach(function (r) { c += Number(r[1]) || 0; cum[r[0]] = { cum: c, v: Number(r[1]) || 0 }; if (r[0] === vandaag) vNu = Number(r[1]) || 0; });
    var tijd = function (d) { var x = new Date(d + 'T00:00:00'); return x.getTime(); };
    if (per === 'day') b.forEach(function (r) { rijen.push({ start: tijd(r[0]), end: tijd(r[0]) + 86400000, change: Number(r[1]) || 0, state: cum[r[0]].cum, sum: cum[r[0]].cum }); });
    else if (per === 'month') {
      var m = {}; b.forEach(function (r) { var k = String(r[0]).slice(0, 7); m[k] = m[k] || { change: 0, state: 0 }; m[k].change += Number(r[1]) || 0; m[k].state = cum[r[0]].cum; });
      Object.keys(m).sort().forEach(function (k) { var d0 = new Date(k + '-01T00:00:00'); rijen.push({ start: d0.getTime(), end: new Date(d0.getFullYear(), d0.getMonth() + 1, 1).getTime(), change: m[k].change, state: m[k].state, sum: m[k].state }); });
    } else {  // 5 minutes / hour: today's quarters (one entry per quarter), and the value at the start of today
      var d0 = new Date(); d0.setHours(0, 0, 0, 0); var s0 = d0.getTime(), tot0 = c - vNu, run = tot0;
      rijen.push({ start: s0 - 300000, end: s0, change: 0, state: tot0, sum: tot0 });
      var vo = (((S[ID.dag] || {}).attributes || {}).voorraad) || {}, vp = Number(vo.prijs) || 0, dPrev = Number(vo.start_kwh) || 0;  // the change of the stored energy Pro holds more than NOM counts from the difference at the start of the day
      kwartierenVandaag(S).forEach(function (r) {
        var g = Number(r[11]), pr = Number(r[7]), ch = isFinite(g) && isFinite(pr) ? g - pr : 0;
        var dl = Number(r[9]) - Number(r[12]);  // the stored energy Pro holds more than the ordinary battery after this quarter: its change is valued like the day total
        if (isFinite(dl) && r[9] !== null && r[12] !== null && r[12] !== undefined) { ch += vp * (dl - dPrev); dPrev = dl; }
        run += ch;
        rijen.push({ start: Number(r[0]) * 1000, end: Number(r[0]) * 1000 + 900000, change: ch, state: run, sum: run });
      });
    }
    out[id] = rijen.filter(function (x) { return x.start >= van && x.start < tot; });
    return out;
  }

  var CACHE = new WeakMap();
  window.proAdapt = function (h) {
    if (!h || !h.states || h.__pro2) return h;
    if (CACHE.has(h)) return CACHE.get(h);
    var S = h.states, syn = null, get = function () { return syn || (syn = synth(S)); };
    var states = new Proxy(S, {
      get: function (t, k) { if (typeof k !== 'string') return t[k]; var s = get(); return k in s ? s[k] : (k in ALIAS ? t[ALIAS[k]] : t[k]); },
      has: function (t, k) { return k in get() || k in ALIAS || k in t; },
      ownKeys: function (t) { var keys = Reflect.ownKeys(t); Object.keys(get()).concat(Object.keys(ALIAS)).forEach(function (k) { if (keys.indexOf(k) < 0) keys.push(k); }); return keys; },
      getOwnPropertyDescriptor: function (t, k) { var d = Object.getOwnPropertyDescriptor(t, k); if (d) return d; var v = get()[k] || (ALIAS[k] ? t[ALIAS[k]] : undefined); return v ? { value: v, enumerable: true, configurable: true, writable: true } : undefined; }
    });
    var w = Object.create(h);
    Object.defineProperty(w, 'states', { value: states, enumerable: true });
    w.__pro2 = true;
    w.callService = function (domain, service, data, target) {
      var d = Object.assign({}, data || {}), e = d.entity_id;
      if (e === 'switch.batterijplan_live') return h.callService('select', 'select_option', { entity_id: ID.mode, option: service === 'turn_on' ? 'sturen' : service === 'turn_off' ? 'schaduw' : ((S[ID.mode] || {}).state === 'sturen' ? 'schaduw' : 'sturen') });
      if (e && ALIAS[e]) d.entity_id = ALIAS[e];
      // Whatever the copied code asks: only Pro's own entities are ever written (never NOM, 2.x or a battery). Anything else is refused here.
      if (!/^(number|switch|select|text)\.batterijplan_pro_[a-z0-9_]+$/.test(String(d.entity_id || ''))) { try { console.warn('Batterijplan Pro: service call refused (not a Pro entity)', domain, service, d.entity_id); } catch (x) { /* no console */ } return Promise.reject(new Error('refused: not a Pro entity')); }
      return h.callService(domain, service, d, target);
    };
    w.callWS = function (msg) {
      if (msg && msg.type === 'recorder/statistics_during_period') { var r = statistieken(S, msg); if (r) return Promise.resolve(r); }
      return h.callWS(msg);
    };
    CACHE.set(h, w);
    return w;
  };
  window.proAdaptHulp = { synth: synth, plan2x: plan2x, statistieken: statistieken, ALIAS: ALIAS };
})();
