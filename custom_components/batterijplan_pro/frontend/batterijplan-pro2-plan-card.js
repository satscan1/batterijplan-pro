// Batterijplan plan card: NOM and Batterijplan chart (weergave: samen | nom | plan) and the briefing (weergave: briefing).
// Config: entity (default sensor.batterijplan), weergave, titel (optional), taal: nl | en | de (default: user profile).
// Areas (kWh / kW, right axis): solar forecast (purple), Batterijplan charge (teal), NOM charge (yellow dashed line).
// Price (ct, left axis): thin grey step line. Bar: NOM row (muted), Plan row (only where it differs).
// Rule switches: switch.batterijplan_regel_laden|ontladen|vasthouden|terugleveren.
// PRO: the rules of the plan that Pro has (laden, vasthouden, ontladen, terugleveren, auto laadt, piekafvlakking in Flanders)
function proRegels(T, s) {
  const a = (s && s.attributes) || {};
  return [['laden', T('Laden van het net')]].concat([['vasthouden', T('Vasthouden voor later')], ['ontladen', T('Ontladen')], ['terugleveren', T('Terugleveren')], ['auto', T('Auto laadt: niet ontladen')]], a.vlaanderen ? [['piekafvlakking', T('Piekafvlakking')]] : []);
}
// PRO: the right axis (kW / kWh) of the main chart (2.x had it at least 9): the highest value that is drawn plus 20 %, rounded up to a whole number of nice steps,
// never below 1 (so a quiet day with noise is not blown up). Returns the top of the axis and the values with a number and a grid line.
function proRechterAs(waarden) {
  const hoogste = Math.max(0, ...waarden.map(Number).filter(Number.isFinite)), top = Math.max(1, hoogste * 1.2);
  const stap = [0.25, 0.5, 1, 2, 3, 5, 10, 20, 25, 50, 100, 200, 500].find(s => top / s <= 4 + 1e-9) || Math.ceil(top / 4);
  const aantal = Math.ceil(top / stap - 1e-9);
  return { cap: aantal * stap, ticks: Array.from({ length: aantal + 1 }, (_, i) => i * stap) };
}
// PRO: amounts are always the difference with Nul op de Meter: a plus is green, a minus orange (Huisstijl: groen #66bb6a = goed, oranje #ff9800 = let op)
// a window stays clear of the edges a phone keeps for itself: the clock and the camera at the top, the line at the bottom, the sides when it is turned. The dark layer gets a see-through border
// as wide as that edge: what scrolls is cut off there (nothing shows behind the clock), a tap on it is still a tap next to the window, and on a computer the border is 0, so nothing changes there.
const BP_RAND = 'border-style:solid;border-color:transparent;border-width:' + ['top', 'right', 'bottom', 'left'].map(function (k) { return 'var(--safe-area-inset-' + k + ',env(safe-area-inset-' + k + ',0px))'; }).join(' ');
// with a finger: Back and the cross can be tapped on 44 x 44 px (.bpp-tik; they do not look bigger), and a header that used to scroll away stays in view (.bpp-kop). --bt: the inner edge at the top of what scrolls,
// --bp and --bz: the inner edge of the window itself. Not with a mouse. The same as in batterijplanpro-card.js (this file works on its own; a test keeps them equal).
const BP_TIK = '@media (pointer:coarse){.bpp-tik{position:relative}.bpp-tik::after{content:"";position:absolute;left:50%;top:50%;width:max(100%,44px);height:max(100%,44px);transform:translate(-50%,-50%)}' +
  '.bpp-balk{min-height:44px}.bpp-kop{position:sticky;top:calc(-1*var(--bt,0px));z-index:6;display:flex;align-items:center;min-height:48px;box-sizing:border-box;margin-top:calc(-1*var(--bp,0px));margin-left:calc(-1*var(--bz,0px));margin-right:calc(-1*var(--bz,0px));padding:0 var(--bz,0px);background:inherit;border-radius:16px 16px 0 0}}';
const BP_PLUS = 'var(--bp-groen,#66bb6a)', BP_MIN = 'var(--bp-oranje,#ff9800)';
// PRO: away, from the two dates of Pro; null when not away and nothing is planned. tot '' = until switched off.
const BP_AW_TX = {
  nl: { naam: 'Afwezig', aan: 'aan', tot: 'tot {d}', vanaf: 'vanaf {d}', zin: 'Afwezig{p}: Pro leert je normale verbruik niet en rekent met het verbruik van een leeg huis (per uur wat Pro tijdens Afwezig mat; voor uren met minder dan 4 gemeten kwartieren het laagste geleerde nachtuur).', straks: 'Afwezig {p}: voor die dagen rekent het plan met het verbruik van een leeg huis.' },
  en: { naam: 'Away', aan: 'on', tot: 'until {d}', vanaf: 'from {d}', zin: 'Away{p}: Pro does not learn your normal use and counts with the use of an empty house (per hour what Pro measured while Away; for hours with fewer than 4 measured quarters the lowest learned night hour).', straks: 'Away {p}: for those days the plan counts with the use of an empty house.' },
  de: { naam: 'Abwesend', aan: 'an', tot: 'bis {d}', vanaf: 'ab {d}', zin: 'Abwesend{p}: Pro lernt deinen normalen Verbrauch nicht und rechnet mit dem Verbrauch eines leeren Hauses (je Stunde das, was Pro bei Abwesend gemessen hat; für Stunden mit weniger als 4 gemessenen Viertelstunden die niedrigste gelernte Nachtstunde).', straks: 'Abwesend {p}: für diese Tage rechnet der Plan mit dem Verbrauch eines leeren Hauses.' } };
// PRO: a phase that threatens to overload now, as Pro says it
function proOntlast(S) { return (((S['sensor.batterijplan_pro_fasebewaking'] || {}).attributes || {}).ontlast || []).map(x => String(x.tekst || '')).filter(Boolean); }
function proAfwezig(S, lang) {
  const iso = /^\d{4}-\d{2}-\d{2}$/, v = k => String((S['text.batterijplan_pro_' + k] || {}).state || ''), van = v('afwezig_van'), tot = v('afwezig_tot');
  const n = new Date(), nu = `${n.getFullYear()}-${String(n.getMonth() + 1).padStart(2, '0')}-${String(n.getDate()).padStart(2, '0')}`;
  if (!iso.test(van) || (iso.test(tot) && (tot < nu || tot < van))) return null;
  const W = BP_AW_TX[lang] || BP_AW_TX.nl, d = x => `${x.slice(8)}-${x.slice(5, 7)}`, nuWeg = van <= nu;
  const p = [nuWeg ? '' : W.vanaf.replace('{d}', d(van)), iso.test(tot) ? W.tot.replace('{d}', d(tot)) : ''].filter(Boolean).join(' ');
  return { W, nuWeg, p, zin: nuWeg ? W.zin.replace('{p}', p ? ' ' + p : '') : W.straks.replace('{p}', p), regel: nuWeg ? W.aan + (p ? ` (${p})` : '') : p };
}
const bpKl = v => (v == null || isNaN(v) ? 'var(--bpp-gedempt,var(--secondary-text-color))' : v > 0.005 ? BP_PLUS : v < -0.005 ? BP_MIN : 'var(--bpp-gedempt,var(--secondary-text-color))');
const bpEurS = (v, dec) => (v == null || isNaN(v) ? '–' : (v > 0.005 ? '+ ' : v < -0.005 ? '– ' : '') + '€ ' + dec(Math.abs(+v).toFixed(2)));
const BP_PLAN_TX = {
  en: {
    'laden van het net': 'charge from the grid', 'ontladen': 'discharge', 'eigen gebruik': 'own use', 'Terugleverprijs': 'Feed-in price', 'vasthouden': 'hold', 'terugleveren': 'feed in', 'niet laden / niet ontladen': 'no charge / no discharge', 'alleen zon / niets': 'solar only / nothing',
    'extra laden van het net': 'extra charge from the grid', 'extra ontladen': 'extra discharge', 'vasthouden voor later': 'hold for later',
    'Onderhoudslading gepland op': 'Maintenance charge planned on', 'Onderhoudslading, stap 1 van 2: de batterij loopt zo ver mogelijk leeg en de stroom gaat naar je huis, tot rond': 'Maintenance charge, step 1 of 2: the battery is running as empty as it can and the power goes to your house, until around', 'Onderhoudslading, stap 1 van 2: de batterij loopt leeg en de stroom gaat naar je huis. Leeg rond': 'Maintenance charge, step 1 of 2: the battery is running empty and the power goes to your house. Empty around', 'Onderhoudslading, stap 1 van 2: de batterij loopt leeg, eerst voor je huis en de rest naar het net. Leeg rond': 'Maintenance charge, step 1 of 2: the battery is running empty, first for your house and the rest to the grid. Empty around', 'Onderhoudslading, stap 2 van 2: de batterij gaat helemaal vol, klaar rond': 'Maintenance charge, step 2 of 2: the battery is getting completely full, ready around', 'Onderhoudslading bezig: de batterij gaat helemaal vol, klaar rond': 'Maintenance charge running: the battery is getting completely full, ready around', 'daarna helemaal vol, klaar rond': 'then completely full, ready around', 'Daarna helemaal vol, klaar rond': 'Then completely full, ready around', 'eerst leeg': 'first empty', 'Dat is het goedkoopste moment: met de zon.': 'That is the cheapest moment: with the sun.', 'Dat is het goedkoopste moment: met stroom van het net.': 'That is the cheapest moment: with power from the grid.', 'Dat is het goedkoopste moment: met de zon en met stroom van het net.': 'That is the cheapest moment: with the sun and with power from the grid.', 'Onderhoudslading aan de beurt. Pro wacht op nieuwe prijzen om het goedkoopste moment te kiezen, uiterlijk tot': 'Maintenance charge due. Pro is waiting for new prices to pick the cheapest moment, at the latest until', 'Prijzen uit eigen sensor': 'Prices from own sensor', 'inkoop': 'purchase', 'teruglevering': 'feed-in', 'Deze sensor geeft geen prijzen vooruit, kies een andere': 'This sensor gives no prices ahead, choose another one', 'Prijsbron is All-in, maar opslag en energiebelasting zijn 0: de terugleverprijs valt te hoog uit. Vul ze in bij Instellingen.': 'The price source is all-in, but mark-up and energy tax are 0: the feed-in price comes out too high. Fill them in under Settings.', 'de batterij gaat dan helemaal vol': 'the battery then goes completely full', 'Briefing en plan': 'Briefing and plan', 'klik: alleen deze / beide': 'click: only this / both', 'klik: tonen / verbergen': 'click: show / hide',
    'Nog geen berekening.': 'No calculation yet.', 'in de batterij': 'in the battery', 'Kwartier': 'Quarter', 'Uur': 'Hour', 'Prijs dit kwartier': 'Price this quarter', 'Prijs dit uur': 'Price this hour', 'Tot': 'Until', 'einde': 'end of', 'verwacht': 'expected', 
    
    'Extra laden van het net': 'Extra charging from the grid', 'Ontladen': 'Discharging', 'Vasthouden voor later': 'Holding for later', 'Terugleveren': 'Feeding in', 'aan': 'on', 'uit': 'off',
    'Waar Pro bijstuurt': 'Where Pro steers', 'Pro hoeft nergens bij te sturen.': 'Pro does not need to steer anywhere.', 't.o.v. Nul op de Meter': 'versus Zero Grid', 'Laden van het net': 'Charging from the grid', 'Nachtladen (dubbel tarief)': 'Night charging (dual rate)', 'Auto laadt: niet ontladen': 'Car charges: no discharge', 'Piekafvlakking': 'Peak shaving', 'Regels': 'Rules',
    'zon verwachting (kW)': 'solar forecast (kW)', 'zon gemeten (kW)': 'solar measured (kW)', 'zon tot nu': 'solar so far', 'verwacht': 'expected', 'zon bijgesteld (kW)': 'solar adjusted (kW)', 'lading Pro (kWh)': 'charge Pro (kWh)', 'lading Nul op de Meter (kWh)': 'charge Zero Grid (kWh)', 'prijs (ct)': 'price (ct)',
    'bijgestuurd kwartier (kleur = actie)': 'steered quarter (colour = action)',  'balk Plan': 'Plan bar', 'Nu': 'Now', 'Plan': 'Plan',
    'Zon verwacht': 'Solar expected', 'Zon voorzichtig': 'Solar cautious', 'Lading Nul op de Meter': 'Charge Zero Grid', 'Lading Pro': 'Charge Pro', 'Actie Pro': 'Action Pro',
    'stroomkosten': 'electricity cost', 'stroomkosten tot': 'electricity cost until', 'Nog te besparen tot': 'Still to save until', 'Pro volgt NOM (Nul op de Meter)': 'Pro follows NOM (Zero Grid)', 'vandaag': 'today', 'In de batterij nu': 'In the battery now',
  },
  de: {
    'laden van het net': 'aus dem Netz laden', 'ontladen': 'entladen', 'eigen gebruik': 'Eigenverbrauch', 'Terugleverprijs': 'Einspeisepreis', 'vasthouden': 'halten', 'terugleveren': 'einspeisen', 'niet laden / niet ontladen': 'nicht laden / nicht entladen', 'alleen zon / niets': 'nur Sonne / nichts',
    'extra laden van het net': 'zusätzlich aus dem Netz laden', 'extra ontladen': 'zusätzlich entladen', 'vasthouden voor later': 'für später halten',
    'Onderhoudslading gepland op': 'Wartungsladung geplant am', 'Onderhoudslading, stap 1 van 2: de batterij loopt zo ver mogelijk leeg en de stroom gaat naar je huis, tot rond': 'Wartungsladung, Schritt 1 von 2: Die Batterie läuft so weit wie möglich leer und der Strom geht in dein Haus, bis gegen', 'Onderhoudslading, stap 1 van 2: de batterij loopt leeg en de stroom gaat naar je huis. Leeg rond': 'Wartungsladung, Schritt 1 von 2: Die Batterie läuft leer und der Strom geht in dein Haus. Leer gegen', 'Onderhoudslading, stap 1 van 2: de batterij loopt leeg, eerst voor je huis en de rest naar het net. Leeg rond': 'Wartungsladung, Schritt 1 von 2: Die Batterie läuft leer, zuerst für dein Haus und der Rest ins Netz. Leer gegen', 'Onderhoudslading, stap 2 van 2: de batterij gaat helemaal vol, klaar rond': 'Wartungsladung, Schritt 2 von 2: Die Batterie wird ganz voll, fertig gegen', 'Onderhoudslading bezig: de batterij gaat helemaal vol, klaar rond': 'Wartungsladung läuft: Die Batterie wird ganz voll, fertig gegen', 'daarna helemaal vol, klaar rond': 'danach ganz voll, fertig gegen', 'Daarna helemaal vol, klaar rond': 'Danach ganz voll, fertig gegen', 'eerst leeg': 'zuerst leer', 'Dat is het goedkoopste moment: met de zon.': 'Das ist der günstigste Zeitpunkt: mit der Sonne.', 'Dat is het goedkoopste moment: met stroom van het net.': 'Das ist der günstigste Zeitpunkt: mit Strom aus dem Netz.', 'Dat is het goedkoopste moment: met de zon en met stroom van het net.': 'Das ist der günstigste Zeitpunkt: mit der Sonne und mit Strom aus dem Netz.', 'Onderhoudslading aan de beurt. Pro wacht op nieuwe prijzen om het goedkoopste moment te kiezen, uiterlijk tot': 'Wartungsladung fällig. Pro wartet auf neue Preise, um den günstigsten Zeitpunkt zu wählen, spätestens bis', 'Prijzen uit eigen sensor': 'Preise aus eigenem Sensor', 'inkoop': 'Bezug', 'teruglevering': 'Einspeisung', 'Deze sensor geeft geen prijzen vooruit, kies een andere': 'Dieser Sensor liefert keine Preise im Voraus, wähle einen anderen', 'Prijsbron is All-in, maar opslag en energiebelasting zijn 0: de terugleverprijs valt te hoog uit. Vul ze in bij Instellingen.': 'Die Preisquelle ist All-in, aber Aufschlag und Energiesteuer sind 0: der Einspeisepreis fällt zu hoch aus. Trage sie unter Einstellungen ein.', 'de batterij gaat dan helemaal vol': 'die Batterie wird dann ganz voll', 'Briefing en plan': 'Briefing und Plan', 'klik: alleen deze / beide': 'Klick: nur diese / beide', 'klik: tonen / verbergen': 'Klick: anzeigen / ausblenden',
    'Nog geen berekening.': 'Noch keine Berechnung.', 'in de batterij': 'in der Batterie', 'Kwartier': 'Viertelstunde', 'Uur': 'Stunde', 'Prijs dit kwartier': 'Preis dieser Viertelstunde', 'Prijs dit uur': 'Preis dieser Stunde', 'Tot': 'Bis', 'einde': 'Ende', 'verwacht': 'erwartet', 
    
    'Extra laden van het net': 'Zusätzliches Laden aus dem Netz', 'Ontladen': 'Entladen', 'Vasthouden voor later': 'Halten für später', 'Terugleveren': 'Einspeisen', 'aan': 'an', 'uit': 'aus',
    'Waar Pro bijstuurt': 'Wo Pro nachsteuert', 'Pro hoeft nergens bij te sturen.': 'Pro muss nirgends nachsteuern.', 't.o.v. Nul op de Meter': 'gegenüber Null am Zähler', 'Laden van het net': 'Laden aus dem Netz', 'Nachtladen (dubbel tarief)': 'Nachtladen (Zweitarif)', 'Auto laadt: niet ontladen': 'Auto lädt: nicht entladen', 'Piekafvlakking': 'Spitzenglättung', 'Regels': 'Regeln',
    'zon verwachting (kW)': 'Sonnenprognose (kW)', 'zon gemeten (kW)': 'Sonne gemessen (kW)', 'zon tot nu': 'Sonne bisher', 'verwacht': 'erwartet', 'zon bijgesteld (kW)': 'Sonne angepasst (kW)', 'lading Pro (kWh)': 'Ladung Pro (kWh)', 'lading Nul op de Meter (kWh)': 'Ladung Null am Zähler (kWh)', 'prijs (ct)': 'Preis (ct)',
    'bijgestuurd kwartier (kleur = actie)': 'nachgesteuerte Viertelstunde (Farbe = Aktion)',  'balk Plan': 'Balken Plan', 'Nu': 'Jetzt', 'Plan': 'Plan',
    'Zon verwacht': 'Sonne erwartet', 'Zon voorzichtig': 'Sonne vorsichtig', 'Lading Nul op de Meter': 'Ladung Null am Zähler', 'Lading Pro': 'Ladung Pro', 'Actie Pro': 'Aktion Pro',
    'stroomkosten': 'Stromkosten', 'stroomkosten tot': 'Stromkosten bis', 'Nog te besparen tot': 'Noch zu sparen bis', 'Pro volgt NOM (Nul op de Meter)': 'Pro folgt NOM (Null am Zähler)', 'vandaag': 'heute', 'In de batterij nu': 'Jetzt in der Batterie',
  },
};
// 2.0.0-dev1: Fixed contract (single / dual rate): the card shows tariffs instead of a plan (see _briefingVast / _renderVast)
Object.assign(BP_PLAN_TX.en, {
  'Vast contract, {x}.': 'Fixed contract, {x}.', 'Vast contract, {e} {p}.': 'Fixed contract, {e} {p}.', 'Nu {n} {p}.': 'Now {n} {p}.', 'Nu {d} {p}.': 'Now {d} {p}.',
  'Laden van het net vanaf {t} ({d} {p}).': 'Charging from the grid from {t} ({d} {p}).', 'Laden van het net tot {t}; daarna {n} {p}.': 'Charging from the grid until {t}; then {n} {p}.',
  'Weekend en feestdagen de hele dag dal.': 'Weekend and public holidays off-peak all day.',
  'Batterij op Self-consumption: eerst eigen zonne-energie, niet van het net laden.': 'Battery on Self-consumption: own solar first, no charging from the grid.',
  'Terugleveren levert {p} per kWh.': 'Feeding in earns {p} per kWh.', 'Maandpiek tot nu {m} kW, doelgrens {g} kW (minimum 2,5 kW).': 'Monthly peak so far {m} kW, target limit {g} kW (minimum 2.5 kW).',
  'Wat de batterij doet': 'What the battery does',  'Volgende wissel': 'Next change', '{d} vanaf {t}': '{d} from {t}', '{n} vanaf {t}': '{n} from {t}',
  'Alleen bij dynamisch contract': 'Only with a dynamic contract', 'Prijs': 'Price', 'Prijs nu': 'Price now', 'lading batterij (kWh)': 'battery charge (kWh)', 'Lading batterij': 'Battery charge',
  'Terugleververgoeding': 'Feed-in price', 'laadniveau': 'charge level', 'reserve': 'reserve', 'telt niet mee': 'not counted', 'Tarief': 'Rate', 'Nu': 'Now', 'Nachtladen ({d})': 'Night charging ({d})',
  'Weekend en feestdagen als dal': 'Weekend and public holidays off-peak', 'Vlaanderen (capaciteitstarief)': 'Flanders (capacity tariff)',
  'Nu: dekt je huisverbruik (NOM)': 'Now: covers your house use (NOM)', 'Nu: laadt met zon': 'Now: charging with solar', 'Nu: laadt van het net (dal)': 'Now: charging from the grid (off-peak)',
  'Nu: batterij leeg, het huis draait op het net of de zon': 'Now: battery empty, the house runs on the grid or the sun', 'Nu: batterij vol': 'Now: battery full',
  'Nu: lading op het doel, niets te doen': 'Now: charge at the target, nothing to do', 'verwacht leeg rond {t}': 'expected empty around {t}', 'verwacht vol rond {t}': 'expected full around {t}',
  '{a}–{b} laden van het net tot {x} kWh': '{a}–{b} charging from the grid up to {x} kWh', '{d} overdag NOM, zon vult bij': '{d} daytime NOM, sun tops up', '{d} overdag NOM': '{d} daytime NOM', 'vandaag': 'today', 'morgen': 'tomorrow',
  'lading gemeten (kWh)': 'measured charge (kWh)', 'lading verwacht (kWh)': 'expected charge (kWh)', 'eigen gebruik (NOM)': 'own use (NOM)', 'laden met zon': 'charging with solar', 'niets (leeg of vol)': 'nothing (empty or full)',
  'Verwachte lading': 'Expected charge', 'Actie': 'Action',
  'Laden van het net levert niets op: verschil {v} ct, drempel {g} ct.': 'Charging from the grid does not pay: difference {v} ct, threshold {g} ct.',
  'Laden van het net in het dal vult de reserve voor pieken, onder de doelgrens.': 'Charging from the grid in the off-peak hours fills the reserve for peaks, below the target limit.',
  'uit (loont niet)': 'off (not worth it)', 'nachtladen loont niet ({v} < {g} ct)': 'night charging does not pay ({v} < {g} ct)'
});
Object.assign(BP_PLAN_TX.de, {
  'Vast contract, {x}.': 'Festvertrag, {x}.', 'Vast contract, {e} {p}.': 'Festvertrag, {e} {p}.', 'Nu {n} {p}.': 'Jetzt {n} {p}.', 'Nu {d} {p}.': 'Jetzt {d} {p}.',
  'Laden van het net vanaf {t} ({d} {p}).': 'Laden aus dem Netz ab {t} ({d} {p}).', 'Laden van het net tot {t}; daarna {n} {p}.': 'Laden aus dem Netz bis {t}; danach {n} {p}.',
  'Weekend en feestdagen de hele dag dal.': 'Wochenende und Feiertage ganztägig Nebenzeit.',
  'Batterij op Self-consumption: eerst eigen zonne-energie, niet van het net laden.': 'Batterie auf Self-consumption: zuerst eigener Solarstrom, kein Laden aus dem Netz.',
  'Terugleveren levert {p} per kWh.': 'Einspeisen bringt {p} pro kWh.', 'Maandpiek tot nu {m} kW, doelgrens {g} kW (minimum 2,5 kW).': 'Monatsspitze bisher {m} kW, Zielgrenze {g} kW (Minimum 2,5 kW).',
  'Wat de batterij doet': 'Was die Batterie tut',  'Volgende wissel': 'Nächster Wechsel', '{d} vanaf {t}': '{d} ab {t}', '{n} vanaf {t}': '{n} ab {t}',
  'Alleen bij dynamisch contract': 'Nur bei dynamischem Vertrag', 'Prijs': 'Preis', 'Prijs nu': 'Preis jetzt', 'lading batterij (kWh)': 'Batterieladung (kWh)', 'Lading batterij': 'Batterieladung',
  'Terugleververgoeding': 'Einspeisevergütung', 'laadniveau': 'Ladestand', 'reserve': 'Reserve', 'telt niet mee': 'zählt nicht mit', 'Tarief': 'Tarif', 'Nu': 'Jetzt', 'Nachtladen ({d})': 'Nachtladen ({d})',
  'Weekend en feestdagen als dal': 'Wochenende und Feiertage als Nebenzeit', 'Vlaanderen (capaciteitstarief)': 'Flandern (Kapazitätstarif)',
  'Nu: dekt je huisverbruik (NOM)': 'Jetzt: deckt deinen Hausverbrauch (NOM)', 'Nu: laadt met zon': 'Jetzt: lädt mit Sonne', 'Nu: laadt van het net (dal)': 'Jetzt: lädt aus dem Netz (Nebenzeit)',
  'Nu: batterij leeg, het huis draait op het net of de zon': 'Jetzt: Batterie leer, das Haus läuft auf Netz oder Sonne', 'Nu: batterij vol': 'Jetzt: Batterie voll',
  'Nu: lading op het doel, niets te doen': 'Jetzt: Ladung am Ziel, nichts zu tun', 'verwacht leeg rond {t}': 'voraussichtlich leer gegen {t}', 'verwacht vol rond {t}': 'voraussichtlich voll gegen {t}',
  '{a}–{b} laden van het net tot {x} kWh': '{a}–{b} Laden aus dem Netz bis {x} kWh', '{d} overdag NOM, zon vult bij': '{d} tagsüber NOM, Sonne füllt auf', '{d} overdag NOM': '{d} tagsüber NOM', 'vandaag': 'heute', 'morgen': 'morgen',
  'lading gemeten (kWh)': 'gemessene Ladung (kWh)', 'lading verwacht (kWh)': 'erwartete Ladung (kWh)', 'eigen gebruik (NOM)': 'Eigenverbrauch (NOM)', 'laden met zon': 'Laden mit Sonne', 'niets (leeg of vol)': 'nichts (leer oder voll)',
  'Verwachte lading': 'Erwartete Ladung', 'Actie': 'Aktion',
  'Laden van het net levert niets op: verschil {v} ct, drempel {g} ct.': 'Laden aus dem Netz lohnt sich nicht: Unterschied {v} ct, Schwelle {g} ct.',
  'Laden van het net in het dal vult de reserve voor pieken, onder de doelgrens.': 'Laden aus dem Netz in der Nebenzeit füllt die Reserve für Spitzen, unter der Zielgrenze.',
  'uit (loont niet)': 'aus (lohnt nicht)', 'nachtladen loont niet ({v} < {g} ct)': 'Nachtladen lohnt sich nicht ({v} < {g} ct)'
});
// words per language and Home Assistant country: n = normal rate, d = off-peak rate, e = single rate, x = dual rate
const BP_VAST_WORDS = {
  nl: { nl: { n: 'normaaltarief', d: 'daltarief', e: 'enkeltarief', x: 'dubbeltarief' }, be: { n: 'dagprijs', d: 'nachtprijs', e: 'enkelvoudig', x: 'tweevoudig' }, de: { n: 'HT', d: 'NT', e: 'Eintarif', x: 'Zweitarif' } },
  en: { nl: { n: 'normal rate', d: 'off-peak rate', e: 'single rate', x: 'dual rate' }, be: { n: 'day price', d: 'night price', e: 'single rate', x: 'dual rate' }, de: { n: 'HT', d: 'NT', e: 'single rate', x: 'dual rate' } },
  de: { nl: { n: 'Normaltarif', d: 'Nebenzeittarif', e: 'Eintarif', x: 'Zweitarif' }, be: { n: 'Tagpreis', d: 'Nachtpreis', e: 'Eintarif', x: 'Zweitarif' }, de: { n: 'HT', d: 'NT', e: 'Eintarif', x: 'Zweitarif' } }
};
const BP_VAST_CSS = `
      ha-card{padding:12px 14px}
      .k{display:flex;justify-content:flex-start;align-items:baseline;flex-wrap:wrap;gap:6px 18px}
      .t{font-size:16px;font-weight:600;color:var(--bpp-tekst,var(--primary-text-color))}
      .s{font-size:13px;color:var(--bpp-gedempt,var(--secondary-text-color))}
      svg{width:100%;height:auto;display:block;margin-top:6px}
      .cw{position:relative;touch-action:pan-y;-webkit-user-select:none;user-select:none}
      .tip{position:absolute;top:10px;left:0;width:214px;display:none;pointer-events:none;z-index:2;will-change:transform;background:var(--bpp-kaart,var(--card-background-color,#fff));color:var(--bpp-tekst,var(--primary-text-color));border:1px solid var(--bpp-lijn,var(--divider-color,rgba(148,163,184,.4)));border-radius:8px;box-shadow:var(--ha-card-box-shadow,0 2px 8px rgba(0,0,0,.3));padding:6px 10px;font-size:12px;line-height:1.55;box-sizing:border-box}
      .tip .th{font-weight:600;margin-bottom:2px}.tip .tr{display:flex;justify-content:space-between;gap:10px;white-space:nowrap}.tip .tr span:first-child{color:var(--bpp-gedempt,var(--secondary-text-color))}.tip .tr i{display:inline-block;width:8px;height:8px;border-radius:2px;margin-right:5px}
      .top{display:grid;grid-template-columns:1fr 1fr 1fr;align-items:end;gap:10px;margin-top:8px}
      .kader{border:1px solid rgba(148,163,184,.25);border-radius:8px;padding:6px 10px;justify-self:start}
      .mid{text-align:center}.re{text-align:right}
      .g{font-size:26px;font-weight:400;color:var(--bpp-tekst,var(--primary-text-color));line-height:1.1}.g small{font-size:13px}
      .o{font-size:12px;color:var(--bpp-gedempt,var(--secondary-text-color));text-decoration:underline dotted;text-underline-offset:3px}
      .f{font-size:11px;color:var(--bpp-gedempt,var(--secondary-text-color));margin-top:4px;line-height:1.5}
      .l{display:flex;flex-wrap:wrap;gap:4px 14px;font-size:11px;color:var(--bpp-gedempt,var(--secondary-text-color));margin-top:4px}
      .solo{cursor:pointer;user-select:none}.solo.uit{opacity:.35;text-decoration:line-through}.kl{cursor:pointer;user-select:none}.kl:hover{color:var(--bpp-tekst,var(--primary-text-color))}.kl.uit{opacity:.35;text-decoration:line-through}
      .l i{display:inline-block;width:12px;height:10px;border-radius:2px;margin-right:4px;vertical-align:-1px}
    `;
// escape everything that ends up in innerHTML (card config, state attributes): & < > " '
const bpEsc = (v) => String(v == null ? '' : v).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
// plan points from an attribute (the entity is set in the card config, so it can be any entity): only numbers and action letters get through
const bpPts = (s) => {
  let v = [];
  try { v = s && s.attributes && s.attributes.punten ? (typeof s.attributes.punten === 'string' ? JSON.parse(s.attributes.punten.replace(/'/g, '"')) : s.attributes.punten) : []; } catch (e) { v = []; }
  if (!Array.isArray(v)) return [];
  const num = (x) => { const n = Number(x); return Number.isFinite(n) ? n : 0; }, act = (x) => ('LOHVZ'.includes(String(x)) && String(x).length === 1 ? String(x) : 'Z');
  return v.filter(Array.isArray).map((p) => [num(p[0]), num(p[1]), num(p[2]), act(p[3]), num(p[4]), act(p[5]), num(p[6]), num(p[7]), num(p[8]), p[9] == null ? null : num(p[9])]);
};
const BP_PLAN_LOC = { nl: 'nl-NL', en: 'en-GB', de: 'de-DE' };
// PRO: texts of the fixed line "Prijsverschil" ({d} day, {x}/{y} price in ct, {tx}/{ty} time, {v} difference, {n} needed, {l} loss, {dr} threshold, {a} charge time, {b} delivery time)
// (1.0.9) the price source Pro reads, with its first and last quarter, and why there are no prices
function bpBron(a, lg) {
  const i = a.prijsbron_info || {}, w = { nl: ['Prijsbron', 'eerste kwartier', 'laatste'], en: ['Price source', 'first quarter', 'last'], de: ['Preisquelle', 'erste Viertelstunde', 'letzte'] }[lg] || ['Price source', 'first quarter', 'last'];
  const gp = a.geen_prijzen;
  return (i.sensor ? ` ${w[0]}: ${i.sensor} (${w[1]} ${i.eerste}, ${w[2]} ${i.laatste}).` : '') + (gp ? ' ' + (gp[lg] || gp.en) : '');
}
const BP_PRIJS_UITLEG = {
  nl: 'Wat 1 kWh van het net je nu kost, met belasting en wat je leverancier erbij rekent. Vaste kosten per maand zitten er niet in; die betaal je toch. Voorbeeld: staat er 25 ct, dan kost een wasbeurt van 1 kWh je nu 25 ct.',
  en: 'What 1 kWh from the grid costs you now, with taxes and what your supplier adds. Fixed costs per month are not included; you pay those anyway. Example: if it says 25 ct, a wash of 1 kWh costs you 25 ct now.',
  de: 'Was 1 kWh aus dem Netz dich jetzt kostet, mit Steuer und dem, was dein Anbieter dazurechnet. Feste Kosten pro Monat sind nicht dabei; die zahlst du ohnehin. Beispiel: stehen dort 25 ct, kostet dich eine Wäsche mit 1 kWh jetzt 25 ct.',
};
const BP_PV_TX = {  // two sums, each with its own price: own use saves the purchase price, feeding in earns the feed-in price
  nl: { regel: 'Laden voor eigen gebruik tot einde {d}: laden kost {x} ct ({tx}), stroom die je niet hoeft te kopen kost {y} ct ({ty}). Prijsverschil: {v} ct. Nodig: {l} ct omzettingsverlies (rendement {r} %) + {dr} ct minimaal voordeel{sl} = {n} ct.',
    terug: 'Terugleveren aan het net tot einde {d}: laden kost {x} ct ({tx}), terugleveren levert {y} ct op ({ty}). Prijsverschil: {v} ct. Nodig: {l} ct omzettingsverlies (rendement {r} %) + {dr} ct minimaal voordeel{sl} = {n} ct. Terugleveren loont.',
    slijtage: ' + {s} ct slijtage', loont: 'Laden loont.', loontNiet: 'Laden loont niet.',
    geenHandel: 'Bijladen van het net loont pas als het prijsverschil minstens {n} ct is.', teKlein: 'Laden loont niet. Pro doet alleen Nul op de Meter.',
    wintNiets: 'Laden loont, maar levert nu niets extra op (batterij vol of een regel uit). Pro doet alleen Nul op de Meter.', budgetRuim: 'Cyclusbudget: {g} van {m} cycli gebruikt, ruimte genoeg.', budgetOp: 'Cyclusbudget bereikt: de handel met de kleinste winst is overgeslagen.', hoe: 'Uitleg',
    uitleg: '@uVerschil' },
  en: { regel: 'Charging for your own use until the end of {d}: charging costs {x} ct ({tx}), electricity you do not have to buy costs {y} ct ({ty}). Price difference: {v} ct. Needed: {l} ct conversion loss (efficiency {r} %) + {dr} ct minimum gain{sl} = {n} ct.',
    terug: 'Feeding in to the grid until the end of {d}: charging costs {x} ct ({tx}), feeding in earns {y} ct ({ty}). Price difference: {v} ct. Needed: {l} ct conversion loss (efficiency {r} %) + {dr} ct minimum gain{sl} = {n} ct. Feeding in pays.',
    slijtage: ' + {s} ct wear', loont: 'Charging pays.', loontNiet: 'Charging does not pay.',
    geenHandel: 'Topping up from the grid only pays when the price difference is at least {n} ct.', teKlein: 'Charging does not pay. Pro only does Zero Grid.',
    wintNiets: 'Charging pays, but gains nothing extra now (battery full or a rule off). Pro only does Zero Grid.', budgetRuim: 'Cycle budget: {g} of {m} cycles used, enough room.', budgetOp: 'Cycle budget reached: the trade with the smallest gain was skipped.', hoe: 'Explanation',
    uitleg: '@uVerschil' },
  de: { regel: 'Laden für den Eigenverbrauch bis Ende {d}: Laden kostet {x} ct ({tx}), Strom, den du nicht kaufen musst, kostet {y} ct ({ty}). Preisunterschied: {v} ct. Nötig: {l} ct Umwandlungsverlust (Wirkungsgrad {r} %) + {dr} ct Mindestvorteil{sl} = {n} ct.',
    terug: 'Einspeisen ins Netz bis Ende {d}: Laden kostet {x} ct ({tx}), Einspeisen bringt {y} ct ({ty}). Preisunterschied: {v} ct. Nötig: {l} ct Umwandlungsverlust (Wirkungsgrad {r} %) + {dr} ct Mindestvorteil{sl} = {n} ct. Einspeisen lohnt sich.',
    slijtage: ' + {s} ct Verschleiß', loont: 'Laden lohnt sich.', loontNiet: 'Laden lohnt sich nicht.',
    geenHandel: 'Nachladen aus dem Netz lohnt erst, wenn der Preisunterschied mindestens {n} ct beträgt.', teKlein: 'Laden lohnt sich nicht. Pro macht nur Null am Zähler.',
    wintNiets: 'Laden lohnt sich, bringt jetzt aber nichts zusätzlich (Batterie voll oder Regel aus). Pro macht nur Null am Zähler.', budgetRuim: 'Zyklenbudget: {g} von {m} Zyklen genutzt, genug Spielraum.', budgetOp: 'Zyklenbudget erreicht: der Handel mit dem kleinsten Gewinn wurde ausgelassen.', hoe: 'Erklärung',
    uitleg: '@uVerschil' }
};
class BatterijplanPlanCard extends HTMLElement {
  setConfig(c) { this._c = Object.assign({ entity: 'sensor.batterijplan', weergave: 'samen' }, c); this.style.display = 'block'; this._sig = null; this.style.display = 'block'; }
  // language: config taal first, then the user profile; anything else falls back to English
  _lng() {
    const o = String(this._c.taal || '').slice(0, 2).toLowerCase();
    if (['nl', 'en', 'de'].includes(o)) return o;
    const h = this._h, l = String((h && ((h.locale && h.locale.language) || h.language)) || 'nl').slice(0, 2).toLowerCase();
    return l === 'nl' || l === 'de' ? l : 'en';
  }
  _T(k) { const d = BP_PLAN_TX[this._lng()]; return (d && d[k]) || k; }
  _openVandaag() {
    if (this._pop) return;
    const self = this, taal = this._lng();  // the language of the user, like the card itself and the other windows
    const ov = document.createElement('div');
    ov.setAttribute('style', 'position:fixed;top:0;left:0;right:0;bottom:0;z-index:9999;background:rgba(0,0,0,.6);display:flex;align-items:flex-start;justify-content:center;overflow:auto;padding:40px 12px;box-sizing:border-box;' + BP_RAND);
    const pn = document.createElement('div');
    pn.style.cssText = 'width:min(820px,100%);background:var(--bpp-kaart,var(--card-background-color,#1c1c1c));border-radius:18px;padding:12px;box-shadow:0 8px 40px rgba(0,0,0,.6);box-sizing:border-box;';
    const kop = document.createElement('div'); kop.className = 'bpp-kop'; kop.setAttribute('style', '--bt:40px;--bp:12px;--bz:12px;display:flex;justify-content:space-between;align-items:center;margin-bottom:10px');
    const tik = document.createElement('style'); tik.textContent = BP_TIK; ov.appendChild(tik);
    const mk = (tekst, rond) => { const b = document.createElement('button'); b.className = 'bpp-tik'; b.textContent = tekst; b.style.cssText = 'cursor:pointer;border:1px solid var(--bpp-lijn,var(--divider-color,#555));background:transparent;color:var(--bpp-tekst,var(--primary-text-color,#fff));font-size:13px;padding:' + (rond ? '6px 11px' : '5px 12px') + ';border-radius:' + (rond ? '50%' : '16px') + ';'; return b; };
    const sluit = () => { document.removeEventListener('keydown', esc); ov.remove(); self._pop = null; self._popCards = null; };
    const esc = (e) => { if (e.key === 'Escape') sluit(); };
    const terug = mk('‹ ' + ({ nl: 'Terug', en: 'Back', de: 'Zurück' }[taal] || 'Terug'), false), x = mk('✕', true);
    terug.addEventListener('click', sluit); x.addEventListener('click', sluit);
    kop.appendChild(terug); kop.appendChild(x); pn.appendChild(kop);
    this._popCards = ['batterijplan-pro2-dag-card', 'batterijplan-pro2-spaarlijn-card', 'batterijplan-pro2-dagen-card'].map((tag) => {
      const el = document.createElement(tag); el.style.cssText = 'display:block;margin-bottom:12px;';
      if (el.setConfig) el.setConfig({ taal }); if (self._h) el.hass = self._h; pn.appendChild(el); return el;
    });
    ov.addEventListener('click', (e) => { if (window.BatterijplanProNaast ? window.BatterijplanProNaast(e, ov) : e.target === ov) sluit(); });
    ov.appendChild(pn); document.body.appendChild(ov); document.addEventListener('keydown', esc); this._pop = ov;
  }
  _eind(ts) { const L = BP_PLAN_LOC[this._lng()]; const d = new Date((ts + 900) * 1000); if (d.getHours() === 0 && d.getMinutes() === 0) return this._T('einde') + ' ' + new Date(ts * 1000).toLocaleDateString(L, { weekday: 'long' }) + ' (24:00)'; return d.toLocaleString(L, { weekday: 'short', hour: '2-digit', minute: '2-digit' }); }
  set hass(h) { h = window.proAdapt ? window.proAdapt(h) : h; /* PRO: the states and services of 2.x come from Pro (batterijplan-pro2-adapter.js) */
    this._h = h;
    if (this._popCards) this._popCards.forEach((e) => { e.hass = h; });
    // like the status card: with a second Batterijplan (sensor.batterijplan_2) the _2 one is the live one
    const id = this._c.entity === 'sensor.batterijplan' && h.states['sensor.batterijplan_2'] ? 'sensor.batterijplan_2' : this._c.entity;
    const s = h.states[id];
    const rg = ['laden', 'ontladen', 'vasthouden', 'terugleveren'].map(k => (h.states['switch.batterijplan_regel_' + k] || {}).state).join() + ['van', 'tot'].map(k => (h.states['text.batterijplan_pro_afwezig_' + k] || {}).state).join() + ((h.states['sensor.batterijplan_pro_fasebewaking'] || {}).state || '') + this._lng();
    if (rg !== this._rg) { this._rg = rg; this._sig = null; }
    const sig = (s ? s.last_updated : '') + '|' + this._liveState().last_updated + '|' + (h.themes && h.themes.darkMode);
    this._s = s;
    if (sig === this._sig) return;
    this._sig = sig;
    this._render(s);
  }
  // live charge level: small sensor sensor.batterijplan_lading (_2 when a second Batterijplan exists)
  _liveState() { const S = (this._h || {}).states || {}; return S['sensor.batterijplan_lading_2'] || S['sensor.batterijplan_lading'] || {}; }
  _liveLading(a) { const v = parseFloat(this._liveState().state); return Number.isFinite(v) ? v : +a.lading; }
  getCardSize() { return 5; }
  // Tooltip: only the line and the box move on pointer move; the card is not re-rendered. Mouse: hover; phone: tap.
  _hover(pts, g, html) {
    // PRO: the listeners sit on the card itself and are made once (the chart is redrawn by changing only what changed, so nodes with listeners must not be replaced);
    // what the redraw gives them is in this._hv. The line and the box (data-dyn) are kept by the redraw.
    this._hv = pts.length ? { pts, g, html } : null;
    if (!this._hvWired) {
      this._hvWired = true;
      const nodes = () => { const sr = this.shadowRoot; return { cw: sr.querySelector('.cw'), sv: sr.querySelector('.cw svg'), hl: sr.querySelector('.hl'), tip: sr.querySelector('.tip') }; };
      const hide = () => { const n = nodes(); if (n.hl) n.hl.setAttribute('visibility', 'hidden'); if (n.tip) n.tip.style.display = 'none'; this._hvLast = -1; this._hvOn = false; };
      const show = () => {
        this._hvRaf = 0;
        const v = this._hv, n = nodes(), px = this._hvX;
        if (!v || !n.cw || !n.sv || !n.hl || !n.tip || px == null) return;
        const r = n.sv.getBoundingClientRect();
        if (!r.width) return;
        const sx = (px - r.left) * (v.g.W / r.width);
        if (sx < v.g.L || sx > v.g.xn) { hide(); return; }
        const i = Math.min(v.pts.length - 1, Math.floor((sx - v.g.L) / v.g.bw));
        n.hl.setAttribute('x1', sx); n.hl.setAttribute('x2', sx); n.hl.setAttribute('visibility', 'visible');
        if (i !== this._hvLast || !n.tip.innerHTML) { this._hvLast = i; n.tip.innerHTML = v.html(v.pts[i]); }  // text only changes per quarter
        n.tip.style.display = 'block';
        const c = n.cw.getBoundingClientRect(), tw = n.tip.offsetWidth;
        let left = px - c.left + 14;
        if (left + tw > c.width) left = px - c.left - 14 - tw;
        n.tip.style.transform = 'translateX(' + Math.max(0, left) + 'px)';
      };
      const move = (e) => { if (!e.composedPath().some((x) => x.classList && x.classList.contains && x.classList.contains('cw'))) return; this._hvX = e.clientX; this._hvOn = true; if (!this._hvRaf) this._hvRaf = requestAnimationFrame(show); };
      this._hvShow = show;
      this.addEventListener('pointermove', move); this.addEventListener('pointerdown', move);
      this.addEventListener('pointerleave', (e) => { if (e.pointerType === 'mouse') hide(); });
      this._hide = hide;
      this._docDown = (e) => { if (this._hide && !e.composedPath().includes(this)) this._hide(); }; document.addEventListener('pointerdown', this._docDown);
    }
    if (this._hv && this._hvOn && this._hvX != null) this._hvShow();  // card was redrawn while the pointer is over it
  }
  disconnectedCallback() {
    if (this._docDown) { document.removeEventListener('pointerdown', this._docDown); this._docDown = null; this._hvWired = false; this._hvHost = false; }
    if (this._ro) { this._ro.disconnect(); this._ro = null; this._sig = null; }  // re-observed at the next render
  }
  _glad(pt) {
    if (pt.length < 2) return '';
    let d = `M${pt[0][0]},${pt[0][1]}`;
    for (let i = 0; i < pt.length - 1; i++) {
      const p0 = pt[i - 1] || pt[i], p1 = pt[i], p2 = pt[i + 1], p3 = pt[i + 2] || p2;
      const c1x = p1[0] + (p2[0] - p0[0]) / 6, c2x = p2[0] - (p3[0] - p1[0]) / 6;
      // never past its own points: level on a top or in a dip, and the handles stay between the two heights
      const helling = (a, b, c) => ((b[1] - a[1]) * (c[1] - b[1]) <= 0 && a !== b && b !== c ? 0 : (c[1] - a[1]) / 6);
      const vast = y => Math.min(Math.max(y, Math.min(p1[1], p2[1])), Math.max(p1[1], p2[1]));
      const c1y = vast(p1[1] + helling(p0, p1, p2)), c2y = vast(p2[1] - helling(p1, p2, p3));
      const tussen = x => Math.min(Math.max(x, p1[0]), p2[0]);
      d += `C${tussen(c1x)},${c1y} ${tussen(c2x)},${c2y} ${p2[0]},${p2[1]}`;
    }
    return d;
  }
  // ---- Fixed contract (2.0.0-dev1) ----------------------------------------------------------------------------------
  _vastOf(s) { const a = s ? s.attributes : null; return a && a.contract && a.contract !== 'dynamisch' && a.vast && typeof a.vast === 'object' ? a.vast : null; }
  _wd() { const c = String(((this._h || {}).config || {}).country || '').toLowerCase(), co = ['nl', 'be', 'de'].includes(c) ? c : 'nl'; return BP_VAST_WORDS[this._lng()][co]; }
  _uur(a) { return ((a || {}).prijsbron_info || {}).stap_s === 3600; }  // (1.1.2) the price list of the source is per hour: say hour, not quarter
  _F(k, o) { return this._T(k).replace(/\{(\w+)\}/g, (m, x) => (o[x] != null ? o[x] : m)); }
  _eur(v) { const d = x => (this._lng() === 'en' ? x : String(x).replace('.', ',')); return v == null || isNaN(v) ? '–' : '€ ' + d((+v).toFixed(2)); }  // amounts on the dashboard: two decimals (the settings fields keep five)
  _wanneer(ts) { const L = BP_PLAN_LOC[this._lng()], d = new Date(ts * 1000), t = d.toLocaleTimeString(L, { hour: '2-digit', minute: '2-digit' }); return d.toDateString() === new Date().toDateString() ? t : d.toLocaleDateString(L, { weekday: 'short' }) + ' ' + t; }
  _socNu() { const v = (this._liveState().attributes || {}).soc; return v == null || !Number.isFinite(+v) ? null : Math.round(+v); }
  _socRegel(dec) {  // "charge level 42 %", and the reserve that the kWh above leaves out
    const soc = this._socNu(), res = +(this._liveState().attributes || {}).reserve;
    if (soc == null) return '';
    return `<div class="o soc">${this._T('laadniveau')} ${soc} %${res > 0 ? ` · ${this._T('reserve')} ${dec(res.toFixed(1))} kWh ${this._T('telt niet mee')}` : ''}</div>`;
  }
  _levelNu() { const v = parseFloat(this._liveState().state); return Number.isFinite(v) ? v : null; }
  // the one-line story of the contract: price now, when charging from the grid starts or stops, weekend rule, feed-in, Flanders peak
  _vastTekst(vd) {
    const w = this._wd(), dec = x => (this._lng() === 'en' ? x : String(x).replace('.', ',')), dual = vd.tarief === 'dubbel', d = [];
    if (dual) {
      d.push(this._F('Vast contract, {x}.', { x: w.x }));
      const ld = vd.laden || { actief: true }, c1 = x => dec((+x).toFixed(1));
      // charging from the grid in the off-peak hours only when it pays (rate difference >= NOM's threshold), or in Flanders for the peak reserve
      if (vd.dal_nu) { d.push(this._F('Nu {d} {p}.', { d: w.d, p: this._eur(vd.prijs_nu) }));
        if (ld.actief && vd.volgende_wissel) d.push(this._F('Laden van het net tot {t}; daarna {n} {p}.', { t: this._wanneer(vd.volgende_wissel), n: w.n, p: this._eur(vd.prijs_normaal) })); }
      else { d.push(this._F('Nu {n} {p}.', { n: w.n, p: this._eur(vd.prijs_nu) }));
        if (ld.actief && vd.volgende_wissel) d.push(this._F('Laden van het net vanaf {t} ({d} {p}).', { t: this._wanneer(vd.volgende_wissel), d: w.d, p: this._eur(vd.prijs_dal) })); }
      if (!ld.actief) d.push(this._F('Laden van het net levert niets op: verschil {v} ct, drempel {g} ct.', { v: c1(ld.verschil_ct), g: c1(ld.drempel_ct) }));
      else if (ld.reden === 'vlaanderen' && +ld.verschil_ct < +ld.drempel_ct) d.push(this._T('Laden van het net in het dal vult de reserve voor pieken, onder de doelgrens.'));
      if (vd.weekend) d.push(this._T('Weekend en feestdagen de hele dag dal.'));
    } else {
      d.push(this._F('Vast contract, {e} {p}.', { e: w.e, p: this._eur(vd.prijs_nu) }));
      d.push(this._T('Batterij op Self-consumption: eerst eigen zonne-energie, niet van het net laden.'));
    }
    if (+vd.terugleverprijs > 0) d.push(this._F('Terugleveren levert {p} per kWh.', { p: this._eur(vd.terugleverprijs) }));
    const pk = ((this._h || {}).states || {})['sensor.batterijplan_piek_maand'], pw = pk ? parseFloat(pk.state) : NaN;
    if (vd.vlaanderen && Number.isFinite(pw)) d.push(this._F('Maandpiek tot nu {m} kW, doelgrens {g} kW (minimum 2,5 kW).', { m: dec((pw / 1000).toFixed(1)), g: dec((((pk.attributes || {}).doelgrens || 2500) / 1000).toFixed(1)) }));
    return d.join(' ');
  }
  // the switches of 2.0.0-dev1 in the RULES block: name + on / off only (no numbers or prices), and only when they belong to the chosen
  // contract: night charging and the weekend rule with Fixed + dual rate, Flanders only when it is on. Otherwise not shown at all.
  _awRegel(aw, kleur) { return aw ? `<div class="awr"><span style="color:var(--bpp-gedempt,var(--secondary-text-color))">${aw.W.naam}</span> <b style="color:${kleur}">${bpEsc(aw.regel)}</b></div>` : ''; }
  _nieuweRegels(a, ACT) {  // 20-11-2026: no night-charging rule and no weekend rule any more (a fixed contract steers like Nul op de Meter); only Flanders is left, when it is on
    const T = k => this._T(k), S = (this._h || {}).states || {}, st = id => (S[id] || {}).state === 'on';
    const row = (n, on) => `<div><span style="color:var(--bpp-gedempt,var(--secondary-text-color))">${n}</span> <b style="color:${on ? ACT.O : ACT.H}">${on ? T('aan') : T('uit')}</b></div>`;
    return st('switch.batterijplan_vlaanderen') ? row(T('Vlaanderen (capaciteitstarief)'), true) : '';
  }
  // day word relative to now by calendar day: 'vandaag' only when the block is still on today's date, then 'morgen', then the weekday name
  _dagnaam(ts) {
    const d = new Date(ts * 1000), n = new Date(), L = BP_PLAN_LOC[this._lng()];
    const dd = Math.round((new Date(d.getFullYear(), d.getMonth(), d.getDate()) - new Date(n.getFullYear(), n.getMonth(), n.getDate())) / 86400000);
    return dd <= 0 ? this._T('vandaag') : (dd === 1 ? this._T('morgen') : d.toLocaleDateString(L, { weekday: 'long' }));
  }
  // the short timeline under 'What the battery does': from the simulated levels (see vastsim.py), real calculated values
  _tijdlijn(vd) {
    const tl = vd.tijdlijn; if (!tl) return '';
    const T = k => this._T(k), L = BP_PLAN_LOC[this._lng()], dec = x => (this._lng() === 'en' ? x : String(x).replace('.', ','));
    const tm = ts => new Date(ts * 1000).toLocaleTimeString(L, { hour: '2-digit', minute: '2-digit' });
    const lv = vd.niveau_nu, cap = +vd.capaciteit || 0, d = [];
    const nu = { O: 'Nu: dekt je huisverbruik (NOM)', Z: 'Nu: laadt met zon', L: 'Nu: laadt van het net (dal)' }[tl.nu];
    d.push(T(nu || (lv != null && lv <= 0.05 ? 'Nu: batterij leeg, het huis draait op het net of de zon' : (lv != null && cap && lv >= cap - 0.05 ? 'Nu: batterij vol' : 'Nu: lading op het doel, niets te doen'))));
    if (tl.leeg) d.push(this._F('verwacht leeg rond {t}', { t: this._wanneer(tl.leeg) }));
    else if (tl.vol && !(tl.dal && tl.dal.van <= tl.vol)) d.push(this._F('verwacht vol rond {t}', { t: this._wanneer(tl.vol) }));
    if (vd.laden && !vd.laden.actief) d.push(this._F('nachtladen loont niet ({v} < {g} ct)', { v: dec((+vd.laden.verschil_ct).toFixed(1)), g: dec((+vd.laden.drempel_ct).toFixed(1)) }));
    if (tl.dal && tl.dal.laadt) d.push(this._F('{a}–{b} laden van het net tot {x} kWh', { a: tm(tl.dal.van), b: tm(tl.dal.tot), x: dec((+tl.dal.naar).toFixed(1)) }));
    if (tl.dag && tl.dag.dag_ts) {
      d.push(this._F(tl.dag.zon ? '{d} overdag NOM, zon vult bij' : '{d} overdag NOM', { d: this._dagnaam(tl.dag.dag_ts) }));
    }
    return d.join(' · ');
  }
  _briefingVast(s, vd) {
    if (!this.shadowRoot) (window.batterijplanproBewaarRoot || function (r) { return r; })(this.attachShadow({ mode: 'open' })) /* PRO: a redraw only changes what changed (phone) */;
    const LICHT = !!(this._h && this._h.themes && this._h.themes.darkMode === false); const BG = LICHT ? '#05a1bb' : '#06B6D4', BGT = LICHT ? '#047f94' : BG, ACT = LICHT ? '#1dab52' : '#22c55e';
    const T = k => this._T(k), w = this._wd(), dec = x => (this._lng() === 'en' ? x : String(x).replace('.', ','));
    const lv = this._levelNu(), dual = vd.tarief === 'dubbel';
    const strat = vd.strategie === 'Charge' ? `Charge (${w.d})` : (dual ? `Self-consumption (${vd.dal_nu ? w.d : w.n})` : 'Self-consumption');
    const rij = (kl, txt) => `<div class="r"><i style="background:${kl}"></i><span>${txt}</span></div>`;
    let lijst = rij(BG, `<b>${lv != null ? dec(lv.toFixed(1)) : '–'} kWh</b> ${T('in de batterij')}`) + rij(ACT, `${T('NOM-strategie nu')}: <b>${bpEsc(strat)}</b>`);
    const tlTxt = this._tijdlijn(vd); if (tlTxt) lijst += rij('#8b5cf6', bpEsc(tlTxt));
    if (dual && vd.volgende_wissel) lijst += rij('#8b5cf6', `${T('Volgende wissel')}: <b>${this._F(vd.dal_nu ? '{n} vanaf {t}' : '{d} vanaf {t}', { n: w.n, d: w.d, t: this._wanneer(vd.volgende_wissel) })}</b>`);
    const RG = proRegels(T, this._s);  // PRO: the rules of Pro
    const aw = proAfwezig((this._h || {}).states || {}, this._lng());
    if (aw) lijst += rij('#8b5cf6', bpEsc(aw.zin));
    for (const x of proOntlast((this._h || {}).states || {})) lijst += rij('var(--bp-oranje,#ff9800)', bpEsc(x));
    const a = s ? s.attributes : {}, ACTC = { O: ACT, H: LICHT ? '#ca8208' : '#f59e0b' };
    // 20-11-2026: a fixed contract does what Nul op de Meter does; only the car rule and peak shaving (Flanders) are Pro's. The rules of the plan are dimmed under their label.
    const DYN = ['laden', 'vasthouden', 'ontladen', 'terugleveren'], aanUit = k => (((this._h && this._h.states['switch.batterijplan_regel_' + k]) || {}).state !== 'off');
    const rijR = ([k, n], dim) => { const on = aanUit(k); return `<div${dim ? ' style="opacity:.45"' : ''}><span style="color:var(--bpp-gedempt,var(--secondary-text-color))">${n}</span> <b style="color:${on ? ACTC.O : ACTC.H}">${on ? T('aan') : T('uit')}</b></div>`; };
    const regels = RG.filter(([k]) => !DYN.includes(k)).map(x => rijR(x, false)).join('') + this._nieuweRegels(a, ACTC) + RG.filter(([k]) => DYN.includes(k)).map(x => rijR(x, true)).join('')
      + `<div class="rn">${T('Alleen bij dynamisch contract')}</div>` + this._awRegel(aw, ACT);
    this.shadowRoot.innerHTML = `<style>
      ha-card{padding:12px 16px;flex:1 1 auto}
      .t{font-size:16px;font-weight:600;color:var(--bpp-tekst,var(--primary-text-color));margin-bottom:8px}
      .b{display:grid;grid-template-columns:1fr auto;gap:6px 24px;align-items:start;border-left:3px solid ${BG};background:rgba(6,182,212,.08);padding:8px 12px;border-radius:6px;font-size:13px;line-height:1.6;color:var(--bpp-tekst,var(--primary-text-color))}
      .rg{font-size:12px;line-height:1.7;white-space:nowrap}.rh{font-size:11px;letter-spacing:.06em;color:var(--bpp-gedempt,var(--secondary-text-color))}.rn{font-size:11px;font-style:italic;color:var(--bpp-gedempt,var(--secondary-text-color));margin:0 0 4px;white-space:normal;max-width:190px;opacity:.8}
      @media (max-width:700px){.b{grid-template-columns:1fr}}
      .h{font-size:11px;letter-spacing:.06em;color:var(--bpp-gedempt,var(--secondary-text-color));margin:12px 0 4px}
      .r{display:flex;align-items:baseline;gap:8px;padding:5px 0;border-bottom:1px solid rgba(148,163,184,.12);font-size:13px}
      .r i{width:10px;height:10px;border-radius:2px;flex:none;display:inline-block}
    </style><style>ha-card{background:var(--bpp-kaart,var(--ha-card-background,var(--card-background-color,#fff)));color:var(--bpp-tekst,var(--primary-text-color,#e1e1e1));border-color:var(--bpp-lijn,var(--ha-card-border-color,var(--divider-color,#e0e0e0)))}</style><ha-card>
      <div class="t">${bpEsc(this._c.titel || T('Briefing en plan'))}</div>
      <div class="b"><div>${bpEsc(this._vastTekst(vd))}</div><div class="rg"><div class="rh">${T('Regels').toUpperCase()}</div>${regels}</div></div>
      <div class="h">${T('Wat de batterij doet').toUpperCase()}</div>
      ${lijst}
    </ha-card>`;
  }
  _renderVast(s, vd) {
    if (!this.shadowRoot) (window.batterijplanproBewaarRoot || function (r) { return r; })(this.attachShadow({ mode: 'open' })) /* PRO: a redraw only changes what changed (phone) */;
    const LICHT = !!(this._h && this._h.themes && this._h.themes.darkMode === false); const BG = LICHT ? '#05a1bb' : '#06B6D4', BGT = LICHT ? '#047f94' : BG, ZON = '#8b5cf6', DAL = '#6366f1';
    const T = k => this._T(k), LOC = BP_PLAN_LOC[this._lng()], w = this._wd(), dec = x => (this._lng() === 'en' ? x : String(x).replace('.', ','));
    const rows = Array.isArray(vd.kwartieren) ? vd.kwartieren : [], hist = Array.isArray(vd.lading) ? vd.lading : [], dual = vd.tarief === 'dubbel', sim = Array.isArray(vd.sim) ? vd.sim : [];
    const AC = LICHT ? { L: '#3b82f6', O: '#1dab52', Z: '#ca8208' } : { L: '#3b82f6', O: '#22c55e', Z: '#f59e0b' };  // same colours as the legend of the plan chart
    const W = Math.max(480, Math.round((this.getBoundingClientRect().width || 748) - 28)), H = 272, L = 14, R = 30, Tp = 22, B = 48;
    const iw = W - L - R, ih = H - Tp - B, n = rows.length || 1, bw = iw / n, first = rows.length ? rows[0][0] : 0;
    const lv = this._levelNu(), nowTs = Date.now() / 1000;
    const inBeeld = t => t >= first - 450 && t <= first + n * 900;  // PRO: the right axis follows what is drawn today
    const as = proRechterAs([...rows.map(r => r[1]), ...hist.filter(h => inBeeld(h[0])).map(h => h[1]), ...sim.filter(r => inBeeld(r[0])).map(r => r[1]), lv]), cap = as.cap;
    const yE = v => Tp + ih - v / cap * ih, x0 = L, xn = L + n * bw, y0 = yE(0);
    let svg = '';
    for (const k of as.ticks) svg += `<line x1="${x0}" x2="${xn}" y1="${yE(k)}" y2="${yE(k)}" stroke="rgba(148,163,184,.10)" stroke-dasharray="2 4"/>`;
    // off-peak hours as a background band (instead of prices)
    let run = null;
    rows.forEach((r, i) => { const dl = dual && r[2]; if (dl && run == null) run = i; if ((!dl || i === rows.length - 1) && run != null) { const e = dl ? i + 1 : i; svg += `<rect x="${L + run * bw}" y="${Tp}" width="${(e - run) * bw}" height="${ih}" fill="${DAL}" fill-opacity=".16"/>`; run = null; } });
    const zp = rows.map((r, i) => [L + (i + 0.5) * bw, yE(r[1] || 0)]);
    if (zp.length > 1 && rows.some(r => (r[1] || 0) > 0.01)) { const d = this._glad(zp); svg += `<path d="${d}L${zp[zp.length - 1][0]},${y0}L${zp[0][0]},${y0}Z" fill="rgba(139,92,246,.40)"/><path d="${d}" fill="none" stroke="${ZON}" stroke-width="2.5"/>`; }
    const lp = hist.map(h => [L + ((h[0] - first) / 900 + 0.5) * bw, yE(h[1])]).filter(q => q[0] >= x0 && q[0] <= xn);
    const xNu = Math.min(xn, Math.max(x0, L + ((nowTs - first) / 900) * bw));
    if (lv != null) lp.push([xNu, yE(lv)]);
    if (lp.length > 1) { const d = this._glad(lp); svg += `<path d="${d}L${lp[lp.length - 1][0]},${y0}L${lp[0][0]},${y0}Z" fill="rgba(6,182,212,.30)"/><path d="${d}" fill="none" stroke="${BG}" stroke-width="2.5"/>`; }
    // expected level: dashed line from now on, one coloured bar per quarter with the action
    if (sim.length && lv != null) {
      const sp = [[xNu, yE(lv)]].concat(sim.map(r => [L + ((r[0] - first) / 900 + 1) * bw, yE(r[1])])).filter(q => q[0] <= xn + 0.5);
      if (sp.length > 1) svg += `<path d="${this._glad(sp)}" fill="none" stroke="${BG}" stroke-width="2.2" stroke-dasharray="6 4"/>`;
      sim.forEach(r => { const x = L + (r[0] - first) / 900 * bw; if (x + bw <= xn + 0.5) svg += `<rect x="${x}" y="${y0 + 6}" width="${bw + 0.2}" height="9" fill="${AC[r[2]] || 'rgba(148,163,184,.10)'}"/>`; });
    }
    if (lp.length) svg += `<circle cx="${lp[lp.length - 1][0]}" cy="${lp[lp.length - 1][1]}" r="4" fill="${BG}"/>`;
    svg += `<line x1="${x0}" x2="${xn}" y1="${y0}" y2="${y0}" stroke="rgba(148,163,184,.35)"/>`;
    svg += `<line class="hl" data-dyn="1" x1="0" x2="0" y1="${Tp}" y2="${H - B}" stroke="var(--bpp-gedempt,var(--secondary-text-color))" stroke-width="1" visibility="hidden" pointer-events="none"/>`;
    svg += `<line x1="${xNu}" x2="${xNu}" y1="${Tp}" y2="${y0}" class="nulijn" stroke="var(--bpp-tekst,var(--primary-text-color))" stroke-width="3"/><rect x="${xNu - 13}" y="${Tp - 11}" width="26" height="13" rx="3" fill="#0e7490"/><text x="${xNu}" y="${Tp - 1}" font-size="9" text-anchor="middle" fill="#fff">${T('Nu')}</text>`;
    if (this._socNu() != null) svg += `<text class="socnu" x="${xNu + 4}" y="${Tp + 12}" font-size="10" fill="${BGT}">${this._socNu()} %</text>`;
    rows.forEach((r, i) => { if (i % 12 === 0) { const x = L + i * bw, tl = new Date(r[0] * 1000).toLocaleTimeString(LOC, { hour: '2-digit', minute: '2-digit' });
      svg += `<line x1="${x}" x2="${x}" y1="${Tp}" y2="${y0}" stroke="rgba(148,163,184,.10)" stroke-dasharray="2 4"/><text x="${x}" y="${H - 8}" font-size="10" fill="var(--bpp-gedempt,var(--secondary-text-color))">${tl}</text>`; } });
    for (const k of as.ticks) svg += `<text class="asr" x="${W - R + 4}" y="${yE(k) + 3}" font-size="10" fill="var(--bpp-gedempt,var(--secondary-text-color))">${dec(k)}</text>`;
    const i = (k, t, lijn) => `<span><i style="background:${k}${lijn ? ';height:3px;vertical-align:3px' : ''}"></i>${t}</span>`;
    const leg = i('rgba(139,92,246,.7)', T('zon verwachting (kW)')) + i(BG, T('lading gemeten (kWh)')) + (sim.length ? i(BG, T('lading verwacht (kWh)'), 1) : '') + (dual ? i('rgba(99,102,241,.5)', bpEsc(w.d)) : '');
    const legAct = sim.length ? ['L', 'O', 'Z'].map(k => i(AC[k], T({ L: 'laden van het net', O: 'eigen gebruik (NOM)', Z: 'laden met zon' }[k]))).join('') + i('rgba(148,163,184,.35)', T('niets (leeg of vol)')) : '';
    const titel = this._c.titel ? bpEsc(this._c.titel) : `<span style="color:${BGT}">Batterijplan</span>`;
    const second = dual ? `<div class="f">${bpEsc(this._F(vd.dal_nu ? '{n} vanaf {t}' : '{d} vanaf {t}', { n: w.n + ' ' + this._eur(vd.prijs_normaal), d: w.d + ' ' + this._eur(vd.prijs_dal), t: vd.volgende_wissel ? this._wanneer(vd.volgende_wissel) : '–' }))}</div>` : '';
    const top = `<div class="top vast"><div class="kader"><div class="g">${this._eur(vd.prijs_nu)}<small> /kWh</small></div><div class="o">${T(this._uur(s && s.attributes) ? 'Prijs dit uur' : 'Prijs dit kwartier')} · ${bpEsc(dual ? (vd.dal_nu ? w.d : w.n) : w.e)}</div>${second}</div>
      <div class="re"><div class="g" style="color:${BGT}">${lv != null ? dec(lv.toFixed(2)) : '–'}<small> kWh</small></div><div class="o">${T('In de batterij nu')}</div>${this._socRegel(dec)}${+vd.terugleverprijs > 0 ? `<div class="f">${T('Terugleververgoeding')} ${this._eur(vd.terugleverprijs)}</div>` : ''}</div></div>`;
    this.shadowRoot.innerHTML = `<style>${BP_VAST_CSS}
      .top.vast{grid-template-columns:1fr 1fr}</style><style>ha-card{background:var(--bpp-kaart,var(--ha-card-background,var(--card-background-color,#fff)));color:var(--bpp-tekst,var(--primary-text-color,#e1e1e1));border-color:var(--bpp-lijn,var(--ha-card-border-color,var(--divider-color,#e0e0e0)))}</style><ha-card>
      <div class="k"><span class="t">${titel}</span></div>${top}
      ${rows.length ? `<div class="cw"><svg viewBox="0 0 ${W} ${H}">${svg}</svg><div class="tip" data-dyn="1"></div></div>` : `<div class="s">${T('Nog geen berekening.')}</div>`}
      <div class="l">${leg}</div>${legAct ? `<div class="l">${legAct}</div>` : ''}
    </ha-card>`;
    if (!this._ro && window.ResizeObserver) { this._ro = new ResizeObserver(() => { const cw = this.getBoundingClientRect().width; if (Math.abs(cw - (this._cw || 0)) > 20) { this._cw = cw; this._render(this._s); } }); this._ro.observe(this); }
    const f2 = v => (v == null || isNaN(v) ? '–' : dec((+v).toFixed(2)));
    const hvHtml = r => {
      const d = new Date(r[0] * 1000), tm = t => t.toLocaleTimeString(LOC, { hour: '2-digit', minute: '2-digit' });
      const row = (k, v) => `<div class="tr"><span>${T(k)}</span><b>${v}</b></div>`;
      const near = hist.filter(h => Math.abs(h[0] - r[0]) <= 450)[0], sr = sim.filter(x => x[0] === r[0])[0];
      return `<div class="th">${d.toLocaleDateString(LOC, { weekday: 'short' })} ${tm(d)}–${tm(new Date(d.getTime() + 900000))}</div>`
        + row('Tarief', bpEsc(dual ? (r[2] ? w.d + ' ' + this._eur(vd.prijs_dal) : w.n + ' ' + this._eur(vd.prijs_normaal)) : w.e + ' ' + this._eur(vd.prijs_nu)))
        + row('Zon verwacht', `${f2(r[1])} kW`) + (near ? row('Lading batterij', `${f2(near[1])} kWh`) : '')
        + (sr ? row('Verwachte lading', `${f2(sr[1])} kWh`) + row('Actie', `<i style="background:${AC[sr[2]] || 'rgba(148,163,184,.35)'}"></i>${T({ L: 'laden van het net', O: 'eigen gebruik (NOM)', Z: 'laden met zon', N: 'niets (leeg of vol)' }[sr[2]] || 'niets (leeg of vol)')}`) : '');
    };
    this._hover(rows, { W, L, xn, bw }, hvHtml);
  }
  _briefing(s) {
    if (!this.shadowRoot) (window.batterijplanproBewaarRoot || function (r) { return r; })(this.attachShadow({ mode: 'open' })) /* PRO: a redraw only changes what changed (phone) */;
    this._pvTik();
    const LICHT = !!(this._h && this._h.themes && this._h.themes.darkMode === false); const GEEL = LICHT ? '#b49104' : '#facc15', BG = LICHT ? '#05a1bb' : '#06B6D4', GEELT = LICHT ? '#8c7103' : GEEL, BGT = LICHT ? '#047f94' : BG;
    const ACT = LICHT ? { L: '#3b82f6', O: '#1dab52', H: '#ca8208', V: '#ec4899', Z: '#8596ae' } : { L: '#3b82f6', O: '#22c55e', H: '#f59e0b', V: '#ec4899', Z: '#94a3b8' };
    const T = k => this._T(k), LOC = BP_PLAN_LOC[this._lng()];
    const NAAM = { L: T('laden van het net'), O: T('eigen gebruik'), H: T('vasthouden'), V: T('terugleveren'), Z: T('alleen zon / niets') };
    const NAAMB = { L: T('extra laden van het net'), O: T('eigen gebruik'), H: T('vasthouden voor later'), V: T('terugleveren'), Z: T('niet laden / niet ontladen') };
    let pts = [];
    pts = bpPts(s);
    const a = s ? s.attributes : {};
    const tijd = t => new Date(t * 1000).toLocaleTimeString(LOC, { hour: '2-digit', minute: '2-digit' });
    const dag = t => new Date(t * 1000).toLocaleDateString(LOC, { weekday: 'short' });
    const dec = x => (this._lng() === 'en' ? x : String(x).replace('.', ','));
    const eur = v => (v == null || isNaN(v) ? '–' : '€ ' + dec((+v).toFixed(2)));
    const opb = s ? parseFloat(s.state) : NaN;
    const gp = a.geen_prijzen;  // PRO: why there is no plan and what to do
    let kop = gp ? bpEsc(gp[this._lng()] || gp.en) : T('Nog geen berekening.'), lijst = '';
    if (pts.length) {
      const p = pts[0];
      kop = `${`<b>${dec(this._liveLading(a).toFixed(1))} kWh</b> ${T('in de batterij')}.`} ${T(this._uur(a) ? 'Uur' : 'Kwartier')} ${tijd(p[0])} (${dec(p[5] === 'V' && p[9] != null ? p[9] : p[1])} ct): Pro <b style="color:${BGT}">${NAAM[p[5]]}</b>.`
        + `<br>${T('Tot')} ${this._eind(pts[pts.length - 1][0])}: <b style="color:${bpKl(opb)}">${bpEurS(opb, dec)}</b> ${T('t.o.v. Nul op de Meter')}.`;
      const om = a.onderhoud;  // the planned maintenance charge: the day, the quarters in which Pro charges from the grid for it, and why then; or until when Pro waits for new prices
      const dmd = t => new Date(t * 1000).toLocaleDateString(LOC, { weekday: 'short', day: 'numeric', month: 'short' });
      const ddag = (t, bij) => (dmd(t) === dmd(bij) ? '' : dag(t).replace(/\.$/, '') + ' ') + tijd(t);  // the time, with the day when that is another one
      const rwaarom = om && { zon: T('Dat is het goedkoopste moment: met de zon.'), net: T('Dat is het goedkoopste moment: met stroom van het net.'), beide: T('Dat is het goedkoopste moment: met de zon en met stroom van het net.') }[om.waar];
      const nu = Date.now() / 1000;
      const TO = t => (om.naam ? T(t).replace(/^(Onderhoudslading|Maintenance charge|Wartungsladung)/, (w) => `${w} ${bpEsc(om.naam)}`) : T(t));  // two or more batteries: which one it is
      if (om && om.stap === 'leeg') {  // the round: first empty, then full; which step runs now, and until when
        kop += `<br>${TO(om.half ? 'Onderhoudslading, stap 1 van 2: de batterij loopt zo ver mogelijk leeg en de stroom gaat naar je huis, tot rond' : om.net ? 'Onderhoudslading, stap 1 van 2: de batterij loopt leeg, eerst voor je huis en de rest naar het net. Leeg rond' : 'Onderhoudslading, stap 1 van 2: de batterij loopt leeg en de stroom gaat naar je huis. Leeg rond')} <b>${ddag(om.leeg_tot, nu)}</b>${om.half ? '. ' + T('Daarna helemaal vol, klaar rond') : ', ' + T('daarna helemaal vol, klaar rond')} <b>${ddag(om.vol_om, nu)}</b>.`;
      } else if (om && om.stap === 'vol') {
        kop += `<br>${TO(om.ronde ? 'Onderhoudslading, stap 2 van 2: de batterij gaat helemaal vol, klaar rond' : 'Onderhoudslading bezig: de batterij gaat helemaal vol, klaar rond')} <b>${ddag(om.vol_om, nu)}</b>.`;
      } else if (om && om.leeg_van) {
        kop += `<br>${TO('Onderhoudslading gepland op')} <b>${dmd(om.leeg_van)}</b>: ${T('eerst leeg')}${om.leeg_tot > om.leeg_van ? ` <b>${tijd(om.leeg_van)}–${tijd(om.leeg_tot)}</b>` : ''}, ${T('daarna helemaal vol, klaar rond')} <b>${ddag(om.vol_om, om.leeg_van)}</b>.${rwaarom ? ' ' + rwaarom : ''}`;
      } else if (om && om.dag) {
        kop += `<br>${TO('Onderhoudslading gepland op')} <b>${dmd(om.van || om.dag)}${om.van ? ', ' + tijd(om.van) + '–' + tijd(om.tot) : ''}</b> (${T('de batterij gaat dan helemaal vol')}).${rwaarom ? ' ' + rwaarom : ''}`;
      } else if (om && om.wacht) {
        kop += `<br>${TO('Onderhoudslading aan de beurt. Pro wacht op nieuwe prijzen om het goedkoopste moment te kiezen, uiterlijk tot')} <b>${dmd(om.wacht).replace(/\.$/, '')}</b>.`;
      }
      const pb = a.prijsbron;  // (1.0.1) where the prices come from: the own price sensors, and a chosen sensor that lists no prices ahead (then Pro calculates by itself)
      if (pb && (pb.inkoop === 'eigen' || pb.teruglever === 'eigen')) {
        kop += `<br>${T('Prijzen uit eigen sensor')}: ${[pb.inkoop === 'eigen' ? T('inkoop') : '', pb.teruglever === 'eigen' ? T('teruglevering') : ''].filter(Boolean).join(' + ')}.`;
      }
      if (pb && pb.all_in_leeg) {
        kop += `<br>${T('Prijsbron is All-in, maar opslag en energiebelasting zijn 0: de terugleverprijs valt te hoog uit. Vul ze in bij Instellingen.')}`;
      }
      if (pb && pb.geen_vooruit && pb.geen_vooruit.length) {
        kop += `<br>${T('Deze sensor geeft geen prijzen vooruit, kies een andere')} (${pb.geen_vooruit.map(k => k === 'inkoop' ? T('inkoop') : T('teruglevering')).join(' + ')}).`;
      }
      const runs = [];
      pts.forEach(q => { const k = q[5] !== q[3] ? q[5] : null; const l = runs[runs.length - 1]; if (l && l.k === k) { l.e = q; l.p.push(q[1]); } else runs.push({ k, b: q, e: q, p: [q[1]] }); const r2 = runs[runs.length - 1]; if (k === 'V' && q[9] != null) (r2.v = r2.v || []).push(q[9]); });
      const bij = runs.filter(r => r.k).slice(0, 16);
      lijst = bij.length ? bij.map(r => { const prijzen = r.v && r.v.length === r.p.length ? r.v : r.p, mn = Math.min(...prijzen), mx = Math.max(...prijzen);  // feeding in: what it earns, not what buying would cost
        return `<div class="r"><i style="background:${ACT[r.k]}"></i><b>${dag(r.b[0])} ${tijd(r.b[0])}–${tijd(r.e[0] + 900)}</b> <span>${NAAMB[r.k]} (${mn === mx ? dec(mn) : dec(mn) + '–' + dec(mx)} ct)</span></div>`; }).join('')
        : '<div class="r"><span>' + T('Pro hoeft nergens bij te sturen.') + '</span></div>';
    }
    const RG = proRegels(T, this._s);  // PRO: the rules of Pro
    const aw = proAfwezig((this._h || {}).states || {}, this._lng());
    if (aw) kop += `<br><span class="aw">${bpEsc(aw.zin)}</span>`;
    for (const x of proOntlast((this._h || {}).states || {})) kop += `<br><b class="fo" style="color:var(--bp-oranje,#ff9800)">${bpEsc(x)}</b>`;
    const regels = RG.map(([k, n]) => { const on = ((this._h && this._h.states['switch.batterijplan_regel_' + k]) || {}).state !== 'off'; return `<div><span style="color:var(--bpp-gedempt,var(--secondary-text-color))">${n}</span> <b style="color:${on ? ACT.O : ACT.H}">${on ? T('aan') : T('uit')}</b></div>`; }).join('') + this._nieuweRegels(a, ACT) + this._awRegel(aw, ACT.O);
    this.shadowRoot.innerHTML = `<style>
      ha-card{padding:12px 16px;flex:1 1 auto}
      .t{font-size:16px;font-weight:600;color:var(--bpp-tekst,var(--primary-text-color));margin-bottom:8px}
      .b{display:grid;grid-template-columns:1fr auto;gap:6px 24px;align-items:start}
      .rg{font-size:12px;line-height:1.7;white-space:nowrap}.rg b{font-weight:600}.rh{font-size:11px;letter-spacing:.06em;color:var(--bpp-gedempt,var(--secondary-text-color))}
      @media (max-width:700px){.b{grid-template-columns:1fr}}
      .b{border-left:3px solid ${BG};background:rgba(6,182,212,.08);padding:8px 12px;border-radius:6px;font-size:13px;line-height:1.6;color:var(--bpp-tekst,var(--primary-text-color))}
      .h{font-size:11px;letter-spacing:.06em;color:var(--bpp-gedempt,var(--secondary-text-color));margin:12px 0 4px}
      .r{display:flex;align-items:baseline;gap:8px;padding:5px 0;border-bottom:1px solid rgba(148,163,184,.12);font-size:13px}
      .cols{display:grid;grid-template-columns:1fr 1fr;column-gap:24px}
      @media (max-width:700px){.cols{grid-template-columns:1fr}}
      .r i{width:10px;height:10px;border-radius:2px;flex:none;display:inline-block}
      .r span{color:var(--bpp-gedempt,var(--secondary-text-color))}
    </style><style>ha-card{background:var(--bpp-kaart,var(--ha-card-background,var(--card-background-color,#fff)));color:var(--bpp-tekst,var(--primary-text-color,#e1e1e1));border-color:var(--bpp-lijn,var(--ha-card-border-color,var(--divider-color,#e0e0e0)))}</style><ha-card>
      <div class="t">${bpEsc(this._c.titel || T('Briefing en plan'))}</div>
      <div class="b"><div>${kop}${this._pvRegel(a.prijsverschil_nu)}</div><div class="rg"><div class="rh">${T('Regels').toUpperCase()}</div>${regels}</div></div>
      <div class="h">${T('Waar Pro bijstuurt').toUpperCase()}</div>
      <div class="cols">${lijst}</div>
    </ha-card>`;
  }
  // PRO: the fixed line "Prijsverschil": the figures come from Pro's plan (the attribute prijsverschil_nu); nothing is calculated here
  _pvRegel(v) {
    if (!v || !v.laag || !v.hoog) return '';
    const lang = this._lng(), W = BP_PV_TX[lang] || BP_PV_TX.nl, LOC = BP_PLAN_LOC[lang];
    const dec = x => (x == null || isNaN(x) ? '–' : lang === 'en' ? (+x).toFixed(1) : (+x).toFixed(1).replace('.', ','));
    const dag = (t, lengte) => new Date(t * 1000).toLocaleDateString(LOC, { weekday: lengte });
    const tijd = t => (t == null ? '' : (new Date(t * 1000).toDateString() === new Date().toDateString() ? '' : dag(t, 'short') + ' ') + new Date(t * 1000).toLocaleTimeString(LOC, { hour: '2-digit', minute: '2-digit' }));
    // the figures of one sum; the minimum gain and the wear are named apart, wear only when it counts
    const cijfers = s => ({ d: dag(+v.tot, 'long'), x: dec(s.laag.ct), tx: tijd(s.laag.t), y: dec(s.hoog.ct), ty: tijd(s.hoog.t), v: dec(s.verschil_ct), n: dec(s.nodig_ct), l: dec(s.verlies_ct), r: dec(v.rendement_pct),
      dr: dec(v.minimaal_ct != null ? v.minimaal_ct : v.drempel_ct), sl: +v.slijtage_ct > 0 ? W.slijtage.replace('{s}', dec(v.slijtage_ct)) : '', g: v.budget ? v.budget.gebruikt : null, m: v.budget ? v.budget.mag : null });
    const w = cijfers(v);
    const invul = (s, w) => bpEsc(s.replace(/\{(\w+)\}/g, (m, k) => (w[k] != null ? w[k] : m))), vul = s => invul(s, w);
    const wat = v.soort === 'te_klein' ? W.teKlein : v.soort === 'wint_niets' ? W.wintNiets : '';  // (13-12-2026) when Pro charges or delivers is not said here: "Where Pro steps in" and the chart show it
    const oordeel = wat ? '' : vul(v.genoeg ? W.loont : W.loontNiet);
    const klein = ['houdt', 'terug', 'anders'].includes(v.soort) && v.genoeg === false ? vul(W.geenHandel) : '';  // below what charging from the grid needs: say so
    // the feed-in sum is a paragraph of its own; the (i) follows its last sentence, so the block is left open until then
    const terug = v.terug && v.terug.laag && v.terug.hoog ? `<div style="margin-top:4px">${invul(W.terug, cijfers(v.terug))} ` : '';
    return `<div class="pv" style="margin-top:6px">${[vul(W.regel), oordeel, klein, vul(v.budget && v.budget.bereikt && v.soort === 'wint_niets' ? wat.replace(/\s*\([^)]*\)/, '') : wat), v.budget ? vul(v.budget.bereikt ? W.budgetOp : W.budgetRuim) : ''].filter(Boolean).join(' ')}${terug || ' '}<span class="pvi" role="button" tabindex="0" title="${bpEsc(W.hoe)}" style="cursor:pointer;color:var(--bp-info,#8ab4f8)">(i)</span>${terug ? '</div>' : ''}${this._pvUit ? `<div style="color:var(--bpp-gedempt,var(--secondary-text-color));margin-top:4px">${bpEsc(window.BatterijplanProUitleg ? window.BatterijplanProUitleg(W.uitleg, this._lng(), this._hass) : '').replace(/\n\n/g, '<br><br>')}</div>` : ''}</div>`;
  }
  _pvTik() {
    if (this._pvWired || !this.shadowRoot || !this.shadowRoot.addEventListener) return;
    this._pvWired = true;
    const tik = e => {
      const raak = k => e.composedPath().some(x => x.classList && x.classList.contains && x.classList.contains(k));
      if (raak('pvi')) { e.preventDefault(); this._pvUit = !this._pvUit; this._render(this._s); }
    };
    this.shadowRoot.addEventListener('click', tik);
    this.shadowRoot.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') tik(e); });
  }
  _render(s) {
    const vd = this._vastOf(s);
    if (vd) { if (this._c.weergave === 'briefing') this._briefingVast(s, vd); else this._renderVast(s, vd); return; }
    if (this._c.weergave === 'briefing') { this._briefing(s); return; }
    if (!this.shadowRoot) (window.batterijplanproBewaarRoot || function (r) { return r; })(this.attachShadow({ mode: 'open' })) /* PRO: a redraw only changes what changed (phone) */;
    const w = this._c.weergave;
    let toonH = w !== 'plan', toonP = w !== 'nom';
    if (w === 'samen' && this._solo === 'nom') toonP = false;
    if (w === 'samen' && this._solo === 'plan') toonH = false;
    if (!this._uit) { try { this._uit = new Set(JSON.parse(localStorage.getItem('batterijplanpro_legenda_' + w) || '[]')); } catch (e) { this._uit = new Set(); } }
    const aan = k => !this._uit.has(k);
    const LICHT = !!(this._h && this._h.themes && this._h.themes.darkMode === false); const GEEL = LICHT ? '#b49104' : '#facc15', BG = LICHT ? '#05a1bb' : '#06B6D4', ZON = '#8b5cf6', GEELT = LICHT ? '#8c7103' : GEEL, BGT = LICHT ? '#047f94' : BG;
    const ACT = LICHT ? { L: '#3b82f6', O: '#1dab52', H: '#ca8208', V: '#ec4899', Z: '#8596ae' } : { L: '#3b82f6', O: '#22c55e', H: '#f59e0b', V: '#ec4899', Z: '#94a3b8' };
    const T = k => this._T(k), LOC = BP_PLAN_LOC[this._lng()];
    const dec = x => (this._lng() === 'en' ? x : String(x).replace('.', ','));
    const NAAM = { L: T('laden van het net'), O: T('eigen gebruik'), H: T('vasthouden'), V: T('terugleveren'), Z: T('niet laden / niet ontladen') };
    const sol = k => `data-solo="${k}" class="solo${this._solo && this._solo !== k ? ' uit' : ''}" title="${T('klik: alleen deze / beide')}"`;
    const titel = this._c.titel ? bpEsc(this._c.titel) : (w === 'samen' ? `<span ${sol('plan')} style="color:${BGT}">Batterijplan Pro</span>` :  /* PRO: one title, no "NOM +" */ w === 'plan' ? `<span style="color:${BGT}">Batterijplan</span>` : `<span style="color:${GEELT}">Nul op de Meter</span>`);
    let pts = [];
    pts = bpPts(s);
    const a = s ? s.attributes : {};
    const W = Math.max(480, Math.round((this.getBoundingClientRect().width || 748) - 28)), H = 290, L = 34, R = 30, Tp = 22, B = 64;
    const iw = W - L - R, ih = H - Tp - B;
    // the main chart starts 24 hours back: one slot per quarter, empty where Pro has nothing
    const t0 = pts.length ? pts[0][0] : 0, num = v => (v == null || !Number.isFinite(+v) ? null : +v);
    const oud = (w === 'samen' && toonP && pts.length && Array.isArray(a.terug) ? a.terug : []).filter(r => Array.isArray(r) && +r[0] >= t0 - 96 * 900 && +r[0] < t0);
    // (1.0.5) the price of the past 24 hours, from the prices Pro keeps itself
    const prijsOud = (w === 'samen' && toonP && pts.length && Array.isArray(a.terug_prijs) ? a.terug_prijs : []).filter(r => Array.isArray(r) && +r[0] >= t0 - 96 * 900 && +r[0] < t0 && num(r[1]) != null);
    // (1.0.7) the solar yield of the past 24 hours, measured, like the prices
    const zonOud = (w === 'samen' && toonP && pts.length && Array.isArray(a.terug_zon) ? a.terug_zon : []).filter(r => Array.isArray(r) && +r[0] >= t0 - 96 * 900 && +r[0] < t0 && num(r[1]) != null);
    const zonVwOud = (toonP && w === 'samen' && Array.isArray(a.zon_ruw) ? a.zon_ruw : []).filter(x => Array.isArray(x) && +x[0] >= t0 - 96 * 900 && +x[0] < t0 && num(x[1]) != null);  // (1.1.0) the forecast of today as it was then, from midnight
    const bijg = !!(a.zon_dag && a.zon_dag.bijgesteld);
    const m = oud.length || prijsOud.length || zonOud.length || zonVwOud.length ? 96 : 0, verleden = Array(m).fill(null), prijs = Array(m).fill(null), zonVerl = Array(m).fill(null), zonVw = Array(m).fill(null);
    zonVwOud.forEach(x => { const k = Math.round((+x[0] - t0) / 900) + m; if (k >= 0 && k < m) zonVw[k] = +x[1]; });
    zonOud.forEach(r => { const k = Math.round((+r[0] - t0) / 900) + m; if (k >= 0 && k < m) zonVerl[k] = +r[1]; });
    prijsOud.forEach(r => { const k = Math.round((+r[0] - t0) / 900) + m; if (k >= 0 && k < m) prijs[k] = +r[1]; });
    oud.forEach(r => { const k = Math.round((+r[0] - t0) / 900) + m; if (k >= 0 && k < m) verleden[k] = [+r[0], num(r[1]), num(r[2]), 'LZOVH'.includes(String(r[3])) && String(r[3]).length === 1 ? String(r[3]) : '']; });
    const n = (pts.length || 1) + m, bw = iw / n, xs0 = L + m * bw;
    const prijzen = [...prijsOud.map(r => +r[1]), ...pts.map(p => p[1])];
    const pmax = Math.max(40, ...prijzen), pmin = Math.min(0, ...prijzen);
    // PRO: the right axis follows the lines that are shown, with their start level
    const as = proRechterAs([...(aan('zon') ? [...pts.map(p => p[7]), ...zonOud.map(r => +r[1]), ...zonVwOud.map(x => +x[1])] : []), ...(toonP && aan('plan') ? [a.lading, ...pts.map(p => p[6])] : []), ...(toonH && aan('nom') ? [a.nom_lading != null ? a.nom_lading : a.lading, ...pts.map(p => p[4])] : []), ...oud.flatMap(r => [num(r[1]), num(r[2])])]), cap = as.cap;
    const yP = v => Tp + ih - (v - pmin) / (pmax - pmin) * ih;
    const yE = v => Tp + ih - v / cap * ih;
    const x0 = L, xn = L + n * bw, y0 = yE(0);
    const anders = p => p[5] !== p[3];
    const r1 = H - B + 8, r2 = r1 + 12;
    // Nu lies inside the first quarter of the plan, also when the clock does not match the data (a plan of an earlier quarter, the example board). With a past, the measured line ends and the plan line starts in ONE point there
    const xKlok = xs0 + ((Date.now() / 1000 - t0) / 900) * bw, xNu = m ? Math.min(xs0 + bw * 0.999, Math.max(xs0, xKlok)) : Math.min(xn, Math.max(x0, xKlok));
    const nuKwh = this._levelNu() != null ? this._levelNu() : num(a.lading);
    let svg = '';
    // raster
    for (const k of as.ticks) svg += `<line x1="${x0}" x2="${xn}" y1="${yE(k)}" y2="${yE(k)}" stroke="rgba(148,163,184,.10)" stroke-dasharray="2 4"/>`;
    // bijgestuurde kwartieren: zachte band
    if (toonP && aan('band')) pts.forEach((p, i) => { if (anders(p)) svg += `<rect x="${xs0 + i * bw}" y="${Tp}" width="${bw + 0.2}" height="${ih}" fill="${ACT[p[5]]}" fill-opacity=".16"/>`; });
    // zon verwachting (paars vlak)
    // the solar forecast like in the solar chart of EV-Control Pro: one purple area (45 %) with its line (2 px), over the past of today as it was then and the future as it is now (last update, adjusted when there is an adjustment)
    const zp = pts.map((p, i) => [xs0 + (i + 0.5) * bw, yE(p[7] || 0)]);
    if (aan('zon') && (zonVw.some(v => v != null && v > 0.01) || (zp.length > 1 && pts.some(p => (p[7] || 0) > 0.01)))) {
      let stuk = [];
      const sluitVw = () => { if (stuk.length > 1) { const d = this._glad(stuk); svg += `<path d="${d}L${stuk[stuk.length - 1][0]},${y0}L${stuk[0][0]},${y0}Z" fill="${ZON}" fill-opacity=".45"/><path d="${d}" fill="none" stroke="${ZON}" stroke-width="2"/>`; } stuk = []; };
      zonVw.forEach((v, k) => { if (v == null) sluitVw(); else stuk.push([L + (k + 0.5) * bw, yE(v)]); });
      zp.forEach(q => stuk.push(q));
      sluitVw();
    }
    // zon 24 uur terug (oranje vlak, gedempt; 1.1.0): what the panels really delivered, in pieces where a quarter is missing
    if (aan('zonreal') && zonVerl.some(v => v != null && v > 0.01)) {
      let stuk = [];
      const sluitStuk = () => { if (stuk.length > 1) { const d = this._glad(stuk); svg += `<path d="${d}L${stuk[stuk.length - 1][0]},${y0}L${stuk[0][0]},${y0}Z" fill="#F59E0B" fill-opacity=".9"/><path d="${d}" fill="none" stroke="#F59E0B" stroke-width="2"/>`; } stuk = []; };
      zonVerl.forEach((v, k) => { if (v == null) sluitStuk(); else stuk.push([L + (k + 0.5) * bw, yE(v)]); });
      sluitStuk();
    }
    if (aan('zonbij') && bijg && pts.length > 1) svg += `<path d="${this._glad(zp)}" fill="none" stroke="${ZON}" stroke-width="2" stroke-dasharray="4 3"/>`;  // the adjusted forecast: a dotted line on top
    // prijs (dunne trap)
    let dp = '', pen = false;  // one line from the past into the plan; a quarter without a price leaves a gap
    prijs.concat(pts.map(p => p[1])).forEach((v, k) => { if (v == null) { pen = false; return; } const x = L + k * bw; dp += `${pen ? 'L' : 'M'}${x},${yP(v)}L${x + bw},${yP(v)}`; pen = true; });
    if (aan('prijs')) svg += `<path d="${dp}" fill="none" stroke="${LICHT ? 'rgba(100,116,139,.8)' : 'rgba(203,213,225,.55)'}" stroke-width="1.2"/>`;
    // lading
    // PRO: the line of Nul op de Meter starts at the level of its own imaginary battery (nom_lading), not at what the real battery holds
    const lp = idx => { const st = idx === 4 && a.nom_lading != null ? +a.nom_lading : (a.lading != null ? +a.lading : pts[0] ? pts[0][idx] : 0); return [m && nuKwh != null ? [xNu, yE(idx === 4 && a.nom_lading != null ? st : nuKwh)] : [xs0, yE(st)]].concat(pts.map((p, i) => [xs0 + (i + 1) * bw, yE(p[idx])])); };
    if (toonP && aan('plan')) {
      const q = lp(6), d = this._glad(q);
      svg += `<path d="${d}L${xn},${y0}L${q[0][0]},${y0}Z" fill="rgba(6,182,212,.30)"/>`;
      svg += `<path d="${d}" fill="none" stroke="${BG}" stroke-width="2.5"/>`;
    }
    if (toonH && aan('nom')) svg += `<path d="${this._glad(lp(4))}" fill="none" stroke="${GEEL}" stroke-width="2" stroke-dasharray="5 4"/>`;
    svg += `<line x1="${x0}" x2="${xn}" y1="${y0}" y2="${y0}" stroke="rgba(148,163,184,.35)"/>`;
    svg += `<line class="hl" data-dyn="1" x1="0" x2="0" y1="${Tp}" y2="${r1 + 8}" stroke="var(--bpp-gedempt,var(--secondary-text-color))" stroke-width="1" visibility="hidden" pointer-events="none"/>`;
    // the past, left of Nu and a little dimmed: measured (solid), what the plan expected then (dotted), and what Pro really did (bars)
    const DEED = { L: ACT.L, Z: ZON, O: ACT.O, V: ACT.V, H: '#94a3b8' };  // (1.0.9) holding is a visible grey in the past
    if (m) {
      const stukken = punt => verleden.reduce((uit, r, k) => { const q = r && punt(r, k); if (!q) uit.push([]); else uit[uit.length - 1].push(q); return uit; }, [[]]).filter(x => x.length);
      const recht = q => 'M' + q.map(p => `${p[0]},${p[1]}`).join('L');  // straight pieces through the points, never a curl
      let g = '';
      if (aan('gemeten')) {
        const delen = stukken((r, k) => (r[1] == null ? null : [L + k * bw, yE(r[1])])), tot = r => r && r[1] != null;
        // to Nu; the quarter that just ended may not be settled yet, so one empty slot is still bridged
        if (delen.length && (tot(verleden[m - 1]) || tot(verleden[m - 2])) && nuKwh != null) delen[delen.length - 1].push([xNu, yE(nuKwh)]);
        delen.forEach(q => { if (q.length < 2) return; const d = recht(q); g += `<path d="${d}L${q[q.length - 1][0]},${y0}L${q[0][0]},${y0}Z" fill="rgba(6,182,212,.30)"/><path class="gemeten" d="${d}" fill="none" stroke="${BG}" stroke-width="2.5"/>`; });
      }
      if (aan('verwacht')) stukken((r, k) => (r[2] == null ? null : [L + (k + 1) * bw, yE(r[2])])).forEach(q => { if (q.length > 1) g += `<path class="verwacht" d="${recht(q)}" fill="none" stroke="${BG}" stroke-width="2" stroke-dasharray="2 4"/>`; });
      // (1.0.9) what was done keeps its colour, muted (with the opacity of the group: half)
      if (aan('rijP')) verleden.forEach((r, k) => { if (r && DEED[r[3]]) g += `<rect class="deed" x="${L + k * bw}" y="${r1}" width="${bw + 0.2}" height="8" fill="${DEED[r[3]]}" fill-opacity="${r[3] === 'H' ? .7 : .77}"/>`; });
      svg += `<g class="terug" opacity=".65">${g}</g>`;
    }
    // nu-lijn
    if (pts.length) { const xs = xNu; svg += `<line x1="${xs}" x2="${xs}" y1="${Tp}" y2="${y0}" class="nulijn" stroke="var(--bpp-tekst,var(--primary-text-color))" stroke-width="3"/><rect x="${xs - 13}" y="${Tp - 11}" width="26" height="13" rx="3" fill="#0e7490"/><text x="${xs}" y="${Tp - 1}" font-size="9" text-anchor="middle" fill="#fff">${T('Nu')}</text>`; if (this._socNu() != null) svg += `<text class="socnu" x="${xs + 4}" y="${Tp + 12}" font-size="10" fill="${BGT}">${this._socNu()} %</text>`; }
    // balk
    pts.forEach((p, i) => {
      const x = xs0 + i * bw;
 /* PRO: no second (reference) bar row */ if (false && toonH && aan('rijH')) svg += `<rect x="${x}" y="${r1}" width="${bw + 0.2}" height="8" fill="${p[3] === 'Z' ? 'rgba(148,163,184,.10)' : ACT[p[3]]}" opacity="${toonP ? .45 : 1}"/>`;
      if (toonP && aan('rijP')) svg += `<rect x="${x}" y="${r1}" width="${bw + 0.2}" height="8" fill="${anders(p) ? ACT[p[5]] : 'rgba(148,163,184,.10)'}"/>`;
    });
    // the time axis over the whole chart; with the past in it the labels stand further apart where needed
    const stap = m ? Math.max(12, Math.ceil(40 / bw / 12) * 12) : 12;
    if (pts.length) for (let k = 0; k < n; k += stap) {
      const x = L + k * bw, tl = new Date((t0 + (k - m) * 900) * 1000).toLocaleTimeString(LOC, { hour: '2-digit', minute: '2-digit' });
      svg += `<line x1="${x}" x2="${x}" y1="${Tp}" y2="${y0}" stroke="rgba(148,163,184,.10)" stroke-dasharray="2 4"/>`;
      svg += `<text x="${x}" y="${H - 6}" font-size="10" fill="var(--bpp-gedempt,var(--secondary-text-color))">${tl}</text>`;
    }
    if (toonP) svg += `<text x="${L - 4}" y="${r1 + 7}" font-size="9" text-anchor="end" fill="${BG}">Pro</text>`;
    for (const k of as.ticks) svg += `<text class="asr" x="${W - R + 4}" y="${yE(k) + 3}" font-size="10" fill="var(--bpp-gedempt,var(--secondary-text-color))">${dec(k)}</text>`;
    for (let k = 0; k <= pmax; k += 10) svg += `<text x="${L - 6}" y="${yP(k) + 3}" font-size="10" text-anchor="end" fill="var(--bpp-gedempt,var(--secondary-text-color))">${k}</text>`;
    const eur = v => (v == null || isNaN(v) ? '–' : '€ ' + dec((+v).toFixed(2)));
    const opb = s ? parseFloat(s.state) : NaN;
    const ok = bpKl(opb);
    const kop = `${T('stroomkosten')} ${eur(a.kosten_plan)} · <b style="color:${ok}">${bpEurS(opb, dec)} ${T('t.o.v. Nul op de Meter')}</b>`;  // PRO: Pro's own cost and the difference with Nul op de Meter
    const i = (k, t, lijn, id, tk) => `<span${tk ? ` style="color:${tk}"` : ''}${id ? ` data-k="${id}" class="kl${aan(id) ? '' : ' uit'}" title="${T('klik: tonen / verbergen')}"` : ''}><i style="background:${k}${lijn ? ';height:3px;vertical-align:3px' : ''}"></i>${t}</span>`;
    const legLijn = i('rgba(139,92,246,.7)', T('zon verwachting (kW)'), 0, 'zon') + (zonOud.length ? i('rgba(245,158,11,.8)', T('zon gemeten (kW)'), 0, 'zonreal') : '') + (bijg ? i('rgba(139,92,246,.7)', T('zon bijgesteld (kW)'), 1, 'zonbij', ZON) : '') + (toonP ? i(BG, T('lading Pro (kWh)'), 0, 'plan', BG) : '') + (toonH ? i(GEEL, T('lading Nul op de Meter (kWh)'), 1, 'nom', GEEL) : '') + i(LICHT ? 'rgba(100,116,139,.9)' : 'rgba(203,213,225,.7)', T('prijs (ct)'), 1, 'prijs') + (toonP ? i('linear-gradient(90deg,rgba(59,130,246,.45),rgba(34,197,94,.45),rgba(245,158,11,.45))', T('bijgestuurd kwartier (kleur = actie)'), 0, 'band') : '')
      + (toonP ? i(LICHT ? BG : 'rgba(6,182,212,.8)', T('balk Plan'), 0, 'rijP', BG) : '')
      + (m ? i(BG, T('lading gemeten (kWh)'), 0, 'gemeten', BG) + i(BG, T('lading verwacht (kWh)'), 1, 'verwacht', BG) : '');
    const legAct = ['L', 'O', 'H', 'V', 'Z'].filter(k => toonP || k !== 'Z').map(k => i(ACT[k], NAAM[k])).join('') + (m ? i(ZON, T('laden met zon')) : '');
    const pNu = pts.length ? pts[0][1] : null;
    const tEind = pts.length ? this._eind(pts[pts.length - 1][0]) : '';
    // 14-11-2026 : the figure runs from now to the end of the plan, so say until when (today or the named day)
    const tNog = (() => { if (!pts.length) return ''; const ls = pts[pts.length - 1][0], e = new Date((ls + 900) * 1000), d = new Date(ls * 1000);
      if (e.getHours() !== 0 || e.getMinutes() !== 0) return tEind;
      return T('einde') + ' ' + (d.toDateString() === new Date().toDateString() ? T('vandaag') : d.toLocaleDateString(LOC, { weekday: 'long' })) + ' (24:00)'; })();
    const zd = a.zon_dag || {};  // (1.1.0) the solar of today so far and the forecast for the whole day, in kWh, left under the costs
    const zonNu = zd.tot_nu_kwh != null && zd.verwacht_kwh != null ? `<br>${T('zon tot nu')} ${dec((+zd.tot_nu_kwh).toFixed(1))} kWh · ${T('verwacht')} ${dec((+zd.verwacht_kwh).toFixed(1))} kWh` : '';
    const kop3 = `<div class="top"><div class="kader"><div class="g">${pNu != null ? dec((+pNu).toFixed(1)) : '–'}<small> ct</small></div><div class="o">${T(this._uur(a) ? 'Prijs dit uur' : 'Prijs dit kwartier')} <span class="pni" role="button" tabindex="0" title="${bpEsc(BP_PRIJS_UITLEG[this._lng()])}" style="cursor:pointer;color:var(--bp-info,#8ab4f8)">(i)</span></div>${this._pnUit ? `<div class="f pnu" style="max-width:220px">${bpEsc(BP_PRIJS_UITLEG[this._lng()] + bpBron(a, this._lng()))}</div>` : ''}<div class="f"><span style="color:${BGT}">Pro ${eur(a.kosten_plan)}</span><br>${T('stroomkosten tot')} ${tEind}${zonNu}</div></div><div class="mid" style="cursor:pointer" title="${a.volgt_nom ? ({ nl: 'NOM (Nul op de Meter) is een begrip en een streven, geen norm die altijd gehaald wordt. Het verbruik is niet fijn te voorspellen: de meter schommelt rond nul en dat is normaal. Pro volgt NOM als het plan voor de komende kwartieren niets wint. Tik voor vandaag in detail.', en: 'NOM (Zero Grid) is a notion and an aim, not a norm that is always met. Use is hard to predict finely: the meter swings around zero and that is normal. Pro follows NOM when the plan for the coming quarters wins nothing. Tap for today in detail.', de: 'NOM (Null am Zähler) ist ein Begriff und ein Ziel, keine Norm, die immer erreicht wird. Der Verbrauch lässt sich nicht fein vorhersagen: der Zähler schwankt um null und das ist normal. Pro folgt NOM, wenn der Plan für die nächsten Viertelstunden nichts gewinnt. Tippen für heute im Detail.' })[this._lng()] : ({ nl: 'Tik voor vandaag in detail', en: 'Tap for today in detail', de: 'Tippen für heute im Detail' })[this._lng()] || ''}"><div class="g" style="color:${a.volgt_nom ? bpKl(0) : ok}">${bpEurS(a.volgt_nom ? 0 : opb, dec)}</div><div class="o">${a.volgt_nom ? T('Pro volgt NOM (Nul op de Meter)') : T('Nog te besparen tot') + ' ' + tNog}</div></div><div class="re">${(() => {
      const ls = this._liveState() || {};
      const real = parseFloat(ls.state);
      // never a deviation when the expected level is unknown or 0 (Number(null) is 0: that gave "+610 %" without a plan)
      const e0 = (ls.attributes || {}).lading_plan, eP = e0 != null ? Number(e0) : (a.lading != null ? Number(a.lading) : NaN);
      const e = Number.isFinite(eP) && eP > 0 ? eP : NaN;
      if (!Number.isFinite(real) || !Number.isFinite(e)) return `<div class="g" style="color:${BGT}">${Number.isFinite(real) ? dec(real.toFixed(2)) : (a.lading != null ? dec((+a.lading).toFixed(2)) : '–')}<small> kWh</small></div><div class="o">${T('In de batterij nu')}</div>${this._socRegel(dec)}`;
      const dev = (real - e) / Math.max(e, 1);
      const kl = dev > 0.10 ? '#a855f7' : dev < -0.25 ? '#ef4444' : dev < -0.10 ? '#f97316' : '#1dab52';
      const pct = Math.round(dev * 100);
      return `<div class="g" style="color:${kl}">${dec(real.toFixed(2))}<small> kWh</small></div><div class="o">${T('In de batterij nu')}</div>${this._socRegel(dec)}<div class="o" style="color:${kl}">${T('verwacht')} ${dec(e.toFixed(2))} kWh (${pct > 0 ? '+' : ''}${pct} %)</div>`;
    })()}</div></div>`;
    this.shadowRoot.innerHTML = `<style>
      ha-card{padding:12px 14px}
      .k{display:flex;justify-content:flex-start;align-items:baseline;flex-wrap:wrap;gap:6px 18px}
      .t{font-size:16px;font-weight:600;color:var(--bpp-tekst,var(--primary-text-color))}
      .s{font-size:13px;color:var(--bpp-gedempt,var(--secondary-text-color))}
      svg{width:100%;height:auto;display:block;margin-top:6px}
      .cw{position:relative;touch-action:pan-y;-webkit-user-select:none;user-select:none}
      .tip{position:absolute;top:10px;left:0;width:214px;display:none;pointer-events:none;z-index:2;will-change:transform;background:var(--bpp-kaart,var(--card-background-color,#fff));color:var(--bpp-tekst,var(--primary-text-color));border:1px solid var(--bpp-lijn,var(--divider-color,rgba(148,163,184,.4)));border-radius:8px;box-shadow:var(--ha-card-box-shadow,0 2px 8px rgba(0,0,0,.3));padding:6px 10px;font-size:12px;line-height:1.55;box-sizing:border-box}
      .tip .th{font-weight:600;margin-bottom:2px}.tip .tr{display:flex;justify-content:space-between;gap:10px;white-space:nowrap}.tip .tr span:first-child{color:var(--bpp-gedempt,var(--secondary-text-color))}.tip .tr i{display:inline-block;width:8px;height:8px;border-radius:2px;margin-right:5px}
      .top{display:grid;grid-template-columns:1fr 1fr 1fr;align-items:end;gap:10px;margin-top:8px}
      .kader{border:1px solid rgba(148,163,184,.25);border-radius:8px;padding:6px 10px;justify-self:start}
      .mid{text-align:center}.re{text-align:right}
      .g{font-size:26px;font-weight:400;color:var(--bpp-tekst,var(--primary-text-color));line-height:1.1}.g small{font-size:13px}
      .o{font-size:12px;color:var(--bpp-gedempt,var(--secondary-text-color));text-decoration:underline dotted;text-underline-offset:3px}
      .f{font-size:11px;color:var(--bpp-gedempt,var(--secondary-text-color));margin-top:4px;line-height:1.5}
      .l{display:flex;flex-wrap:wrap;gap:4px 14px;font-size:11px;color:var(--bpp-gedempt,var(--secondary-text-color));margin-top:4px}
      .solo{cursor:pointer;user-select:none}.solo.uit{opacity:.35;text-decoration:line-through}.kl{cursor:pointer;user-select:none}.kl:hover{color:var(--bpp-tekst,var(--primary-text-color))}.kl.uit{opacity:.35;text-decoration:line-through}
      .l i{display:inline-block;width:12px;height:10px;border-radius:2px;margin-right:4px;vertical-align:-1px}
    </style><style>ha-card{background:var(--bpp-kaart,var(--ha-card-background,var(--card-background-color,#fff)));color:var(--bpp-tekst,var(--primary-text-color,#e1e1e1));border-color:var(--bpp-lijn,var(--ha-card-border-color,var(--divider-color,#e0e0e0)))}</style><ha-card>
      <div class="k"><span class="t">${titel}</span>${w === 'samen' ? '' : `<span class="s">${kop}</span>`}</div>${w === 'samen' ? kop3 : ''}
      ${pts.length ? `<div class="cw"><svg viewBox="0 0 ${W} ${H}">${svg}</svg><div class="tip" data-dyn="1"></div></div>` : `<div class="s">${a.geen_prijzen ? bpEsc(a.geen_prijzen[this._lng()] || a.geen_prijzen.en) : T('Nog geen berekening.')}</div>`}
      <div class="l">${legLijn}</div><div class="l">${legAct}</div>
    </ha-card>`;
    if (!this._ro && window.ResizeObserver) { this._ro = new ResizeObserver(() => { const cw = this.getBoundingClientRect().width; if (Math.abs(cw - (this._cw || 0)) > 20) { this._cw = cw; this._render(this._s); } }); this._ro.observe(this); }
    const f2 = v => (v == null || isNaN(v) ? '–' : dec((+v).toFixed(2)));
    const hvHtml = p => {
      const d = new Date(p[0] * 1000), tm = t => t.toLocaleTimeString(LOC, { hour: '2-digit', minute: '2-digit' });
      const row = (k, v) => `<div class="tr"><span>${T(k)}</span><b>${v}</b></div>`;
      const act = (k, c) => `<i style="background:${ACT[c]}"></i>${NAAM[c] || '–'}`;
      return `<div class="th">${d.toLocaleDateString(LOC, { weekday: 'short' })} ${tm(d)}–${tm(new Date(d.getTime() + 900000))}</div>`
        + row('Prijs', `${dec((+p[1]).toFixed(1))} ct`) + (p[5] === 'V' && p[9] != null ? row('Terugleverprijs', `${dec((+p[9]).toFixed(1))} ct`) : '') + row('Zon verwacht', `${f2(p[7])} kW`) + row('Zon voorzichtig', `${f2(p[8])} kW`)
        + (toonH ? row('Lading Nul op de Meter', `${f2(p[4])} kWh`) : '') + (toonP ? row('Lading Pro', `${f2(p[6])} kWh`) : '')
        + (toonP ? row('Actie Pro', act('p', p[5])) : '');
    };
    const oudHtml = (s, k) => {
      const pr = prijs[k];
      const d = new Date((t0 + (k - m) * 900) * 1000), tm = t => t.toLocaleTimeString(LOC, { hour: '2-digit', minute: '2-digit' });
      const row = (k, v) => `<div class="tr"><span>${T(k)}</span><b>${v}</b></div>`;
      const DEDE = { L: T('laden van het net'), Z: T('laden met zon'), O: T('eigen gebruik'), V: T('terugleveren'), H: T('niet laden / niet ontladen') };
      return `<div class="th">${d.toLocaleDateString(LOC, { weekday: 'short' })} ${tm(d)}–${tm(new Date(d.getTime() + 900000))}</div>`
        + (pr != null ? row('Prijs', `${dec(pr.toFixed(1))} ct`) : '') + row('lading gemeten (kWh)', s ? f2(s[1]) : '–') + row('lading verwacht (kWh)', s ? f2(s[2]) : '–') + row('Actie Pro', s && DEDE[s[3]] ? `<i style="background:${DEED[s[3]]}"></i>${DEDE[s[3]]}` : '–');
    };
    this._hover(pts.length ? verleden.map((s, k) => ({ oud: s, k })).concat(pts) : [], { W, L, xn, bw }, p => (p.oud !== undefined ? oudHtml(p.oud, p.k) : hvHtml(p)));
    // PRO: clicks are handled once on the card itself (a redraw only changes what changed, so nodes are not replaced and listeners are not made again)
    this._w = w;
    if (!this._klikWired) {
      this._klikWired = true;
      this.shadowRoot.addEventListener('click', (e) => {
        const path = e.composedPath(), el = (cls) => path.find((x) => x.classList && x.classList.contains && x.classList.contains(cls));
        let n;
        if ((n = el('solo'))) { const k = n.dataset.solo; this._solo = this._solo === k ? null : k; this._render(this._s); }
        else if (el('kl')) { const k = el('kl').dataset.k; if (this._uit.has(k)) this._uit.delete(k); else this._uit.add(k); try { localStorage.setItem('batterijplanpro_legenda_' + this._w, JSON.stringify([...this._uit])); } catch (x) {} this._render(this._s); }
        else if (el('mid')) this._openVandaag();
        else if (el('pni')) { this._pnUit = !this._pnUit; this._render(this._s); }
      });
    }
  }
}
if (!customElements.get('batterijplan-pro2-plan-card')) customElements.define('batterijplan-pro2-plan-card', BatterijplanPlanCard);
window.customCards = window.customCards || [];
window.customCards.push({ type: 'batterijplan-pro2-plan-card', name: 'Batterijplan plan', description: 'NOM and Batterijplan chart (together or separate) and briefing' });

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
