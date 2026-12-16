// Batterijplan cards in the house style.
//   custom:batterijplan-pro2-opbrengst Earnings (counters from sensor.batterijplan_meerwaarde), explanation behind the (i)
//   custom:batterijplan-pro2-status    Status with logo; every line has an (i) with an explanation
// Texts in Dutch, English and German; the language follows the user profile unless the card config has taal: nl|en|de.
// Served by the integration under /batterijplan_frontend/.
(() => {
  if (customElements.get("batterijplan-pro2-status")) return;
  const BASE = "/batterijplan_pro_frontend/img/";

  const IDS = {
    plan: "sensor.batterijplan",
    marks: "sensor.nom_energy_prices_data",
  };
  // Solcast sensors chosen by the backend (filled-in fields, then Solcast by platform, then known names); old backend: English ids
  const zonIds = (S) => { const pa = ((S["sensor.batterijplan_2"] || S[IDS.plan] || {}).attributes) || {};
    return { vandaag: "zon_vandaag" in pa ? pa.zon_vandaag : "sensor.solcast_pv_forecast_forecast_today",
             morgen: "zon_morgen" in pa ? pa.zon_morgen : "sensor.solcast_pv_forecast_forecast_tomorrow" }; };
  // Dutch is the source language; English and German come from I18N (below). Translation key = the Dutch text.
  const TIP = {};
  let LANG = "nl";
  const DAGEN = { nl: ["zo", "ma", "di", "wo", "do", "vr", "za"], en: ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"], de: ["So", "Mo", "Di", "Mi", "Do", "Fr", "Sa"] };
  const MAANDEN = { nl: ["jan", "feb", "mrt", "apr", "mei", "jun", "jul", "aug", "sep", "okt", "nov", "dec"], en: ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"], de: ["Jan", "Feb", "Mär", "Apr", "Mai", "Jun", "Jul", "Aug", "Sep", "Okt", "Nov", "Dez"] };
  const LOC = { nl: "nl-NL", en: "en-GB", de: "de-DE" };
  let DAG = DAGEN.nl, MAAND = MAANDEN.nl;
  const I18N = {
   "en": {
    "Goedkoopste en duurste kwartier van die dag.": "Cheapest and most expensive quarter of that day.",
    
    
    "prijs all-in": "price all-in",
    "prijs all-in (ct)": "price all-in (ct)",
    "Gemiddelde prijs (all-in)": "Average price (all-in)",
    "Prijs nu (all-in)": "Price now (all-in)",
    "Terug": "Back",
    "Hoe lees je dit?": "How to read this?",
    
    
    "Sensoren": "Sensors",
    "Instellingen": "Settings",
    
    "Opbrengst": "Earnings",
    
    "Hier is iets te doen": "Something needs attention here",
    "Sluiten": "Close",
    "schaduw": "shadow",
    
    "7 dagen": "7 days",
    "Aanpassen naar": "Change to",
    "Advies volgt als je verbruik geleerd is en er een week gemeten is": "Advice follows once your consumption is learned and a week has been measured",
    
    "geen grens": "no limit",
    "Aantal goedkope uren": "Cheapest hours",
    "Aantal dure uren": "Expensive hours",
    "Huisverbruik op zon": "House use on solar",
    "Gemiddeld {x} kWh huisverbruik op zon in de laatste 7 dagen.": "On average {x} kWh of house use on solar in the last 7 days.",
    "De laatste 7 dagen opnieuw doorgerekend: {x} goedkoper dan nu.": "The last 7 days calculated again: {x} cheaper than now.",
    "Past het best bij de laatste 7 dagen.": "Fits the last 7 days best.",
    "Advies wijkt minder dan {x} af: Batterijplan laat het zoals het is.": "Advice differs by less than {x}: Batterijplan leaves it as it is.",
    "Nog aan het meten: dag {x} van 7": "Still measuring: day {x} of 7",
    "Batterijplan bewaart per kwartier de prijs, je huisverbruik en je zon. Na 7 volle dagen rekent het die opnieuw door en komt het advies. Tot die tijd verandert er niets.": "Batterijplan keeps the price, your house use and your solar per quarter. After 7 full days it calculates them again and the advice follows. Until then nothing changes.",
    "Zonnesensor ontbreekt: kies die bij Sensoren, anders kan er niet worden doorgerekend.": "Solar sensor missing: choose it under Sensors, otherwise nothing can be calculated.",
    
    "Berekend op": "Calculated on",
    "duurde": "took",
    
    
    
    
    "Batterijplan bewaart 7 dagen per kwartier de prijs, je huisverbruik en je zon. Elke nacht rekent het die 7 dagen opnieuw door met zijn eigen plan, voor verschillende waarden van cheapest hrs en expensive hrs, en kiest de goedkoopste. Bij een gelijke uitkomst blijft het bij de waarde die het dichtst bij de huidige ligt.": "Batterijplan keeps 7 days of the price, your house use and your solar per quarter. Every night it calculates those 7 days again with its own plan, for different values of cheapest hrs and expensive hrs, and picks the cheapest. With an equal result it stays with the value closest to the current one.",
    
    
    "Batterijplan rekent elke dag uit wat je huis op zon kan gebruiken vanaf het eerste goedkope kwartier tot het eind van de dag (geleerd verbruik naast de zonverwachting) en vergelijkt het gemiddelde van de laatste 7 dagen met jouw instelling.": "Every day Batterijplan works out how much solar your house can use from the first cheap quarter to the end of the day (learned usage next to the solar forecast) and compares the average of the last 7 days with your setting.",
    "Batterijplan staat stil": "Batterijplan is paused",
    
    "Beste dag": "Best day",
    "Beste dag:": "Best day:",
    "Beste maand:": "Best month:",
    "Bij overschot ontladen telt alleen de lading die echt uit de batterij ging: wat je daardoor niet hoeft te kopen, min wat het kost om die lading op het goedkope moment terug te laden (inclusief verlies in de batterij).": "For surplus discharging only the charge that really left the battery counts: what you did not have to buy, minus the cost of recharging that charge at the cheap moment (including battery losses).",
    "Bij vasthouden telt de lading mee tegen de gemiddelde prijs van de dure kwartieren waar het plan haar later voor inzet.": "For holding, the charge counts at the average price of the expensive quarters the plan uses it for later.",
    
    
    "De blauwe lijn is de lading in kWh (as rechts): doorgetrokken = gemeten, gestreept = verwacht volgens het plan. Links van Nu is voorbij en iets gedempt.": "The blue line is the charge in kWh (right axis): solid = measured, dashed = expected by the plan. Left of Now is the past and slightly dimmed.",
    "Dure kwartieren waarin de batterij bewust niet ontlaadt, omdat dezelfde lading later in een nog duurder kwartier meer oplevert.": "Expensive quarters in which the battery deliberately does not discharge, because the same charge earns more later in an even more expensive quarter.",
    
    "Gemiddeld per dag": "Average per day",
    "Gemiddeld per maand": "Average per month",
    "Gemiddelde inkoopprijs van die dag, zonder energiebelasting, opslag en btw.": "Average purchase price of that day, without energy tax, supplier mark-up and VAT.",
    
    "Groen": "Green",
    
    
    
    "Het plan loopt tot het volgende goedkope moment": "The plan runs until the next cheap moment",
    "Hoe lang de batterij tot het volgende goedkope moment aan het huis levert, in de duurste kwartieren die Batterijplan daarvoor kiest.": "How long the battery supplies the house until the next cheap moment, in the most expensive quarters Batterijplan picks for it.",
    "Huisverbruik op zon (Solar reserved for house)": "House consumption on solar (Solar reserved for house)",
    
    "In de batterij nu": "In the battery now",
    "Ingesteld": "Set to",
    "Kies de dag of periode met de datumkiezer erboven. Ga met de muis over de grafiek voor de cijfers per kwartier.": "Pick the day or period with the date picker above. Hover over the chart for the numbers per quarter.",
    "Kwartieren ontladen / vastgehouden / overschot": "Quarters discharged / held / surplus",
    "Laagste – hoogste": "Lowest – highest",
    "Lading die er tot het volgende goedkope moment te veel in zit. Batterijplan levert die nu al aan het huis, in plaats van met een volle batterij te gaan laden. Met de geschatte opbrengst.": "Charge that is more than needed until the next cheap moment. Batterijplan already supplies it to the house now, instead of going into charging with a full battery. With the estimated gain.",
    "Lading verschoven naar duurdere momenten": "Charge moved to more expensive moments",
    
    "Live": "Live",
    "Morgen": "Tomorrow",
    "Niets bij te sturen": "Nothing to steer",
    "Nog aan het meten": "Still measuring",
    "Nu": "Now",
    "Nu ingesteld": "Now set to",
    "Ontladen in dure kwartieren": "Discharging in expensive quarters",
    "Opgeleverd in deze periode": "Gained in this period",
    "Overschot ontladen": "Surplus discharging",
    
    "Per dag:": "Per day:",
    "Per week of maand:": "Per week or month:",
    "Plan": "Plan",
    "Plan vandaag en morgen": "Plan today and tomorrow",
    "Prijs en batterij": "Price and battery",
    "Schaduw": "Shadow",
    
    "Staat goed": "Set correctly",
    "Totaal sinds": "Total since",
    "Uitleg: wat zie ik hier?": "Explanation: what am I looking at?",
    "Vandaag": "Today",
    "Vannacht extra laden:": "Extra charging tonight:",
    "Vasthouden voor later": "Holding for later",
    "Voor deze dag zijn (nog) geen prijzen bekend.": "No prices are known (yet) for this day.",
    "Voor deze periode is nog niets opgeteld. Batterijplan telt vanaf de eerste dag dat het draait.": "Nothing has been added up for this period yet. Batterijplan counts from the first day it runs.",
    "Wat er gebeurde": "What happened",
    "Wat is dit?": "What is this?",
    "Wat levert het op": "What does it earn",
    "Wat telt hier?": "What counts here?",
    "Wat zie je?": "What do you see?",
    
    "een andere strategie": "another strategy",
    
    "geen gegevens": "no data",
    "gemiddeld nodig": "average needed",
    
    
    "laden van het net (goedkoop)": "charging from the grid (cheap)",
    "lading": "charge",
    "lading (kWh): doorgetrokken = gemeten, gestreept = verwacht volgens plan": "charge (kWh): solid = measured, dashed = expected by plan",
    "lading daarna ±": "charge afterwards ±",
    "lading vasthouden voor een later, duurder kwartier": "holding charge for a later, more expensive quarter",
    "paars": "purple",
    "nu ingesteld": "now set to",
    "om": "at",
    "ontladen in een duur kwartier": "discharging in an expensive quarter",
    "ontladen voor het huis": "discharging for the house",
    "opgeleverd": "gained",
    
    
    "oranje": "orange",
    "overschot ontladen": "surplus discharging",
    "start": "start",
    "tot": "until",
    "u": "h",
    "vasthouden (Batterijplan stuurt bij)": "holding (Batterijplan steers)",
    "voorbij": "past",
    "waarvan live (echt gestuurd)": "of which live (really steered)",
    "waarvan schaduw (zou opleveren)": "of which shadow (would earn)",
    "wat het had opgeleverd terwijl Live uit stond (niet echt verdiend).": "what it would have earned while Live was off (not really earned).",
    "wat het opleverde terwijl Batterijplan echt stuurde.": "what it earned while Batterijplan was really steering.",
    "Laatste back-up": "Last back-up",
    "instellingen": "settings",
    "Nog geen back-up": "No back-up yet",
    "Zeker? Tik nog een keer": "Sure? Tap once more",
    "niet gevonden": "not found",
    "zonvoorspelling vandaag": "solar forecast today",
    "zonvoorspelling morgen": "solar forecast tomorrow",
    "Zonvoorspelling niet gevonden. Vul de velden 'Zonvoorspelling vandaag' en 'Zonvoorspelling morgen' in bij Instellingen.": "Solar forecast not found. Fill in the fields 'Solar forecast today' and 'Solar forecast tomorrow' in Settings.",
    "Tik om te typen": "Tap to type",
    "minder": "less",
    "meer": "more",
    "nu": "now",
    "sensor niet gevonden": "sensor not found",
    "leeg · tik om in te vullen": "empty · tap to fill in",
    "Uitvoeren": "Run",
    "klaar met leren": "done learning",
    "voorspelling": "forecast",
    "aan het leren": "learning", "grof geleerd": "roughly learned",
    "dag": "day",
    "van": "of",
    "van 24 uren al gezien": "of 24 hours seen so far",
    
    "Modus": "Mode",
    "live": "live",
    "rekent mee, stuurt niet": "calculates along, does not steer",
    "Verbruik leren": "Learning usage",
    
    "plan wacht tot Dynamic": "plan waits for Dynamic",
    "Komend kwartier": "Next quarter",
    "zeer goed": "very good",
    "goed": "good",
    "redelijk": "fair",
    "wisselvallig": "variable",
    "nog aan het meten": "still measuring",
    "Ontladen": "Discharging",
    
    "goedkoop: laden": "cheap: charging",
    "duur: ontladen": "expensive: discharging",
    
    "zon": "solar",
    "Advies huisverbruik": "Advice house use",
"ingesteld": "set",
"advies": "advice",

"Batterijplan-rapport": "Batterijplan report",
"Rapport downloaden": "Download report",
"Samenvatting": "Summary",
"Status": "Status",
"Techniek": "Technical",

"Batterijplan staat in schaduw: het rekent mee maar stuurt niets.": "Batterijplan is in shadow mode: it calculates along but steers nothing.",


"Komend kwartier:": "Next quarter:",
"Verbruik leren:": "Learning consumption:",

"Opgeleverd sinds": "Earned since",
"Ontbreekt:": "Missing:",

"Prijs nu": "Price now",
"Huisverbruik nu": "House consumption now",
"Voorspelling": "Forecast",
"Plan tot": "Plan until",
"Dure kwartieren": "Expensive quarters",
"Tekort": "Shortfall",
"Bijsturen": "Adjusting",
"kwartieren": "quarters",
"Extra dit blok": "Extra this block",
"ja": "yes",
"nee": "no",
"Stand": "State",
"Toelichting": "Explanation",

"Advies vandaag": "Advice today",
"Advies morgen": "Advice tomorrow",
"Dagen gemeten": "Days measured",
"Zelf instellen": "Set automatically",
"aan": "on",
"uit": "off",
"Totaal": "Total",
"Instelling": "Setting",
"Waarde": "Value",
"Sinds": "Since",
"Tijd": "Time",
"Besluit": "Decision",
"Laatst uitgevoerd": "Last run",
"Alle planwaarden": "All plan values",

"Rapport bekijken opent het volledige rapport in een nieuw tabblad. Kopiëren voor GitHub zet een tekstversie klaar om in een melding te plakken.": "View report opens the full report in a new tab. Copy for GitHub prepares a text version to paste into an issue.",
"Rapport bekijken": "View report",
"Downloaden (.html)": "Download (.html)",
"Kopiëren voor GitHub": "Copy for GitHub",
"Het rapport opent in een nieuw tabblad.": "The report opens in a new tab.",
"Je browser blokkeerde het nieuwe tabblad. Sta pop-ups toe voor Home Assistant.": "Your browser blocked the new tab. Allow pop-ups for Home Assistant.",
"Kopiëren lukte niet. Download het rapport en voeg het bestand toe.": "Copying failed. Download the report and attach the file.",
"Het rapport wordt in je browser gemaakt uit wat Home Assistant al laat zien. Er wordt niets op de server bewaard.": "The report is made in your browser from what Home Assistant already shows. Nothing is stored on the server.",
"Opnieuw maken": "Make again",
"Nu ingesteld:": "Set now:",
"Wacht op het leren": "Waiting for the learning",
"Batterijplan leert eerst 7 dagen je verbruik (Verbruik leren). Daarna meet het 7 dagen hoeveel zon je huis gebruikt, en dan komt het eerste advies.": "Batterijplan first learns your consumption for 7 days (Learning consumption). Then it measures for 7 days how much solar your house uses, and then the first advice follows.",
"Gegevens ophalen…": "Fetching data…",
"Nog aan het meten:": "Still measuring:",
"van 7 dagen": "of 7 days",
"Wacht op 7 dagen meting van hoeveel zon je huis gebruikt na het goedkope laden. Eerste advies rond": "Waiting for 7 days of measuring how much solar your house uses after the cheap charging. First advice around",
"Back-up gemaakt.": "Back-up made.",
"Je hebt in dit venster nog geen back-up gemaakt.": "You have not made a back-up in this window yet.",
"Back-up maken": "Make back-up",
"Weet je het zeker?": "Are you sure?",
"Ik weet het zeker": "I am sure",
"Annuleren": "Cancel",
"Ja, uitvoeren": "Yes, run",
"Rapport": "Report",
"Alles wat Batterijplan nu weet en besluit, voor jezelf of als je om hulp vraagt. Er staan geen namen of adressen in. Lees het na voordat je het deelt.": "Everything Batterijplan knows and decides right now, for yourself or when you ask for help. It contains no names or addresses. Read it before you share it.",
"Kopiëren": "Copy",
"Downloaden (.md)": "Download (.md)",
"Melding maken op GitHub": "Open an issue on GitHub",
"Gekopieerd": "Copied",
"Selecteer de tekst en kopieer met Ctrl+C.": "Select the text and copy with Ctrl+C.",
"Gedownload:": "Downloaded:",
"Gekopieerd. Plak het rapport in de melding.": "Copied. Paste the report into the issue.",
"sinds": "since",
"Gemaakt op": "Made on",
"Er staan geen namen of adressen in. Lees het na voordat je het deelt.": "It contains no names or addresses. Read it before you share it.",
"Taal": "Language",
"tijdzone": "time zone",
"prijzen": "prices",
"Advies": "Advice",
"dagen gemeten": "days measured",
"gemiddeld": "average",
"Automatiseringen": "Automations",
"laatst": "last",
"Overige sensoren": "Other sensors",
"Laatste 24 uur": "Last 24 hours",
"Alle wisselingen": "All changes",
"geschiedenis niet beschikbaar": "history not available",
"Ontbreekt": "Missing",
"niets": "nothing",
"Per periode:": "Per period:",

"Dagen": "Days",
"Weken": "Weeks",
"Maanden": "Months",
"Kwartalen": "Quarters",
"Jaar": "Year",

"nog niet geteld": "not counted yet",
"Week": "Week",
"Nog niets geteld.": "Nothing counted yet.",
"deze maand": "this month",
"laatste 12 weken": "last 12 weeks",
"laatste 12 maanden": "last 12 months",
"laatste 4 kwartalen": "last 4 quarters",
"dit jaar": "this year",
"Totalen": "Totals",
"geteld sinds": "counting since",
"Opgeleverd": "Earned",
"Live (echt gestuurd)": "Live (really steered)", "Capaciteit (experiment)": "Capacity (experiment)", "Extra besparing als je de optimale capaciteit had gehad. Alleen echte dagbedragen, niets doorgerekend.": "Extra savings had you had the optimal capacity. Only real day amounts, nothing extrapolated.", "Per jaar": "Per year", "Maanden dit jaar": "Months this year", "Periode": "Period", "Trend": "Trend", "Extra besparing": "Extra savings", "Optimaal": "Optimal", "Maand": "Month", "K": "Q",
"Schaduw (zou opleveren)": "Shadow (would earn)",
"Balk: groen = live, grijs = schaduw (totaal sinds de start).": "Bar: green = live, grey = shadow (total since the start).",
"Kwartieren ontladen / vastgehouden / overschot:": "Quarters discharged / held / surplus:",
"lading verschoven:": "charge shifted:",
"▲ meer opgeleverd dan de periode ervoor · ▼ minder · = ongeveer gelijk. Balk: opbrengst vergeleken met de beste getoonde periode.": "▲ earned more than the period before · ▼ less · = about the same. Bar: earnings compared with the best period shown.",
"Exporteren naar spreadsheet (CSV)": "Export to spreadsheet (CSV)",
"Eén regel per dag, sinds de start. Wordt gedownload naar dit apparaat.": "One line per day, since the start. Downloaded to this device.",
"datum": "date",
"opgeleverd (EUR)": "earned (EUR)",
"dagen": "days",
"plan tot hier": "plan up to here",




"Zodra bijsturen genoeg oplevert, krijgen die kwartieren hier een eigen kleur.": "As soon as adjusting pays off, those quarters get their own colour here.",

    "lading (kWh)": "charge (kWh)",
    "vasthouden": "holding",
    "niet van het net geladen": "no grid charging",
    "niet van het net geladen (niet nodig)": "no grid charging (not needed)",
    "bijladen van het net (tekort)": "topping up from the grid (shortfall)",
    "bijladen van het net": "topping up from the grid",
    "Pas als het 1 kWh of meer afwijkt, krijg je een advies.": "Only when it differs by 1 kWh or more do you get advice.",
    
    
    "Solar reserved for house zelf instellen": "Set Solar reserved for house automatically",
    "Briefing en plan": "Briefing and plan",
    "Bovenaan een korte briefing: wat er nu speelt, wat Batterijplan doet en wanneer de volgende laadkans is.": "At the top a short briefing: what is happening now, what Batterijplan does and when the next charging opportunity is.",
    "Daaronder het plan voor de komende 24 uur, in zinnen. Het rolt mee: elk kwartier rekent Batterijplan opnieuw, wat voorbij is valt eraf en aan de achterkant komt er een kwartier bij. Zolang de prijzen van morgen er nog niet zijn (rond 13:00), loopt het tot het einde van de bekende prijzen.": "Below it the plan for the next 24 hours, in sentences. It rolls along: every quarter Batterijplan recalculates, what has passed drops off and a quarter is added at the end. Until tomorrow's prices are in (around 13:00), it runs to the end of the known prices.",
    "Tot het volgende goedkope moment is het plan zeker: daar stuurt Batterijplan nu op. Na de streep 'verwacht' is het een vooruitblik, die zeker wordt zodra dat goedkope moment voorbij is. De bolletjes hebben dezelfde kleuren als de grafiek.": "Up to the next cheap moment the plan is firm: that is what Batterijplan steers on now. After the line 'expected' it is a look ahead, which becomes firm once that cheap moment has passed. The dots have the same colours as the chart.",
    "duur": "expensive",
    "duur, vasthouden": "expensive, holding",
    "goedkoop": "cheap",
    "goedkoop, niet van het net laden": "cheap, no grid charging",
    "in stukjes": "in pieces",
    "loopt door": "continues",
    "verwacht": "expected",
    "komende": "next",
    "uur": "hours",
    "De batterij levert aan het huis": "The battery supplies the house",
    "tot ca.": "until approx.",
    "dan is hij leeg": "then it is empty",
    "Lading bewaren voor het duurdere moment": "Keeping the charge for the more expensive moment",
    
    "Er zit genoeg in": "There is enough in it",
    "voor de dure kwartieren om": "for the expensive quarters at",
    "Er komt ca.": "Approx.",
    "bij": "is added",
    "levert ca.": "earns approx.",
    "op": " ",
    "Er zit ca.": "There is approx.",
    "te veel in tot het volgende goedkope moment; dat gaat nu al naar het huis.": "too much in it until the next cheap moment; it already goes to the house now.",
    "Duur blok tot": "Expensive block until",
    "De batterij": "The battery",
    "houdt het vol tot ca.": "lasts until approx.",
    "daarna komt ca.": "after that approx.",
    "van het net": "comes from the grid",
    "daarna komt de rest van het net": "after that the rest comes from the grid",
    "houdt het hele blok vol": "lasts the whole block",
    "Goedkoop tot": "Cheap until",
    "niet van het net laden, er zit genoeg in": "no grid charging, there is enough in it",
    "In de batterij": "In the battery",
    "in de batterij": "in the battery",
    "Volgend duur blok": "Next expensive block",
    "de batterij houdt het vol tot ca.": "the battery lasts until approx.",
    "daar is genoeg voor": "there is enough for it",
    "Geen duur blok in de komende uren": "No expensive block in the coming hours",
    
    "ca.": "approx.",
    "kwartier vasthouden": "quarter holding",
    "kwartieren vasthouden": "quarters holding",
    "Batterijplan stuurt bij": "Batterijplan adjusts",
    "en": "and",
    
    "Volgende laadkans": "Next charging opportunity",
    
    "Bijladen van het net": "Topping up from the grid",
    "Bijladen van het net:": "Topping up from the grid:",
    "Vasthouden": "Holding",
    
    
    "Niet ingesteld": "Not set up",
    "Geen batterijdata": "No battery data",
    "Geen prijsdata": "No price data",
    
    
    "Batterijplan leert per uur van de dag hoeveel je huis gebruikt. Na 3 dagen kent het je verbruik grof, na 7 dagen goed. Daarna leert het glijdend door, zodat het met de seizoenen meegaat.\n\nDe **voorspelling** zegt hoe goed het geleerde verbruik het echte verbruik raakt, per blok van 3 uur:\n- wisselvallig: minder dan 55 %\n- redelijk: 55 % of meer\n- goed: 65 % of meer\n- zeer goed: 75 % of meer\n- uitstekend: 85 % of meer\n\nZolang er nog geen blok van 3 uur gemeten is, staat er: nog aan het meten.\n\nIs de voorspelling **wisselvallig**, dan rekent het plan zelf met **extra marge**: de gemiddelde afwijking per blok van 3 uur, maximaal 1 kWh, bovenop je eigen veiligheidsmarge. De batterij raakt dan minder vaak te vroeg leeg. Wordt de voorspelling beter, dan valt die extra marge vanzelf weg.": "Batterijplan learns per hour of the day how much your house uses. After 3 days it knows your usage roughly, after 7 days well. After that it keeps learning gradually, so it follows the seasons.\n\nThe **forecast** says how well the learned usage matches the real usage, per 3-hour block:\n- variable: less than 55 %\n- fair: 55 % or more\n- good: 65 % or more\n- very good: 75 % or more\n- excellent: 85 % or more\n\nAs long as no 3-hour block has been measured yet, it says: still measuring.\n\nIf the forecast is **variable**, the plan adds an **extra margin** itself: the average deviation per 3-hour block, at most 1 kWh, on top of your own safety margin. The battery then runs empty too early less often. When the forecast improves, the extra margin goes away by itself.",
    
    
    "Geen vermogenssensor gevonden. Typ de naam zelf.": "No power sensor found. Type the name yourself.",
    "Kies je sensor; rechts staat wat hij nu meldt.": "Pick your sensor; on the right is what it reports now.",
    "Afname is +, teruglevering is −. Kies de sensor die nu het netvermogen van je hele huis meldt.": "Import is +, export is −. Pick the sensor that reports the grid power of your whole house now.",
    "Kies de sensor met wat al je zonnepanelen samen nu opwekken.": "Pick the sensor with what all your solar panels together produce now.",
    
    "Kies het laadvermogen van je auto-lader.": "Pick the charging power of your EV charger.",
    "uitstekend": "excellent",
    "extra marge": "extra margin",
    "Niet van het net laden": "No grid charging",
    
    "Regels": "Rules",
    "Regel": "Rule",
    "laden": "charging",
    "ontladen": "discharging",
    "terugleveren": "feeding in",
    "laden van het net": "charge from the grid",
    "alleen zon / niets": "solar only / nothing",
    "Dit contractjaar": "This contract year",
    "Kwartieren ontladen / vastgehouden / teruggeleverd": "Quarters discharged / held / fed in",
    "Kwartieren ontladen / vastgehouden / teruggeleverd:": "Quarters discharged / held / fed in:",
    
    "Kosten met Batterijplan": "Cost with Batterijplan",
     "Nog te besparen tot": "Still to save until", "einde": "end of", "vandaag": "today",
    "Kwartieren in het plan": "Quarters in the plan",
    "Acties in het plan": "Actions in the plan",
    "Bij terugleveren telt wat je ontvangt, minus wat het kost om die lading later weer goedkoop in te kopen.": "When feeding in, what counts is what you receive, minus what it costs to buy that charge back cheaply later.",
    
    
    
    
    "Wat je per kWh bovenop de beursprijs ontvangt voor teruggeleverde stroom, zonder btw. Bij een negatief getal ontvang je minder.\n\nVoorbeeld: 0,02 betekent beurs + € 0,02 per kWh. Je vindt dit bij de voorwaarden van je contract.": "What you receive per kWh on top of the market price for electricity fed back, excluding VAT. A negative number means you receive less.\n\nExample: 0.02 means market + € 0.02 per kWh. You can find this in the terms of your contract.",
    "Extra percentage dat je overdag (met zon, of tussen 08:00 en 17:00) bovenop de terugleververgoeding krijgt, als die positief is.\n\nVoorbeeld: 10 % betekent dat de vergoeding overdag 10 % hoger is. Heeft je contract geen bonus, zet dit dan op 0.": "Extra percentage you receive during the day (with sun, or between 08:00 and 17:00) on top of the feed-in payment, when that is positive.\n\nExample: 10 % means the payment is 10 % higher in the daytime. If your contract has no bonus, set this to 0.",
    "Btw": "VAT",
    "Teruglever-toeslag (excl. btw)": "Feed-in supplement (excl. VAT)",
    "Teruglever-bonus overdag": "Daytime feed-in bonus",
    "Alleen bij een dynamisch contract": "Only with a dynamic contract",
    "Alleen bij contract Vast": "Only with a fixed contract",
    "Alleen bij contract Dag/nacht": "Only with a day/night contract",
    "Wat doet de batterij bij jouw vaste contract?": "What does the battery do with your fixed contract?",
    
    "Wat een kWh je nu kost volgens je vaste contract: het normaaltarief of het daltarief, met de prijzen die je zelf hebt ingevuld. Bij een dubbel tarief staat in de briefing wanneer het tarief wisselt.": "What a kWh costs you now under your fixed contract: the normal rate or the off-peak rate, with the prices you entered. With a dual rate the briefing says when the rate changes.",
    "laden loont niet": "charging does not pay",
    "Contract": "Contract",
    "Vast": "Fixed",
    "Daluren": "Off-peak hours",
    "weekend en feestdagen de hele dag": "weekend and public holidays all day",
    "Nachtladen": "Night charging",
    "verschil": "difference",
    "drempel": "threshold",
    "aan (Vlaanderen: reserve voor pieken, onder de doelgrens)": "on (Flanders: reserve for peaks, below the target limit)",
    "uit (loont niet)": "off (not worth it)",
    "Prijs": "Price",
    
    "Gedrag": "Behaviour",
    "NOM: de batterij dekt eerst het huisverbruik en laadt met zonneoverschot": "NOM: the battery covers the house use first and charges with a solar surplus",
    "Terugleververgoeding": "Feed-in price",
    "Verwacht leeg rond": "Expected empty around",
    "Zelfverbruik via de batterij vandaag": "Self-consumption via the battery today",
    "naar het huis": "to the house",
    "geladen met zon": "charged with solar",
    "geladen van het net": "charged from the grid",
    "Vast contract": "Fixed contract",
    
    "Met batterij": "With battery",
    "Alleen net": "Grid only",
    "Besparing": "Saving",
    "lopend": "running",
    "Doelgrens": "Target limit",
    "Maandpiek tot nu": "Monthly peak so far",
    "Minimum per maand": "Minimum per month",
    "Gemiddelde laatste 12 maandpieken met batterij": "Average of the last 12 monthly peaks with battery",
    "Gemiddelde laatste 12 maandpieken alleen net": "Average of the last 12 monthly peaks grid only",
    "maanden": "months",
    "Besparing per jaar door de batterij": "Saving per year through the battery",
    "Capaciteitstarief": "Capacity tariff",
    "jaar": "year",
    "Capaciteitstarief (Vlaanderen)": "Capacity tariff (Flanders)",
    
    "Alleen met Vlaanderen aan": "Only with Flanders on",
    "Alleen bij een vast contract": "Only with a fixed contract",
    "Alleen bij Vast met een enkel tarief": "Only with Fixed and a single rate",
    "Alleen bij Vast met een dubbel tarief": "Only with Fixed and a dual rate",
    "Niet beschikbaar": "Not available"
   },
   "de": {
    "Goedkoopste en duurste kwartier van die dag.": "Günstigste und teuerste Viertelstunde dieses Tages.",
    
    
    "prijs all-in": "Preis all-in",
    "prijs all-in (ct)": "Preis all-in (ct)",
    "Gemiddelde prijs (all-in)": "Durchschnittspreis (all-in)",
    "Prijs nu (all-in)": "Preis jetzt (all-in)",
    "Terug": "Zurück",
    "Hoe lees je dit?": "Wie liest man das?",
    
    
    "Sensoren": "Sensoren",
    "Instellingen": "Einstellungen",
    
    "Opbrengst": "Ertrag",
    
    "Hier is iets te doen": "Hier ist etwas zu tun",
    "Sluiten": "Schließen",
    "schaduw": "Schatten",
    
    "7 dagen": "7 Tage",
    "Aanpassen naar": "Ändern auf",
    "Advies volgt als je verbruik geleerd is en er een week gemeten is": "Empfehlung folgt, sobald dein Verbrauch gelernt ist und eine Woche gemessen wurde",
    
    "geen grens": "keine Grenze",
    "Aantal goedkope uren": "Günstigste Stunden",
    "Aantal dure uren": "Teuerste Stunden",
    "Huisverbruik op zon": "Hausverbrauch aus Solar",
    "Gemiddeld {x} kWh huisverbruik op zon in de laatste 7 dagen.": "Im Durchschnitt {x} kWh Hausverbrauch aus Solar in den letzten 7 Tagen.",
    "De laatste 7 dagen opnieuw doorgerekend: {x} goedkoper dan nu.": "Die letzten 7 Tage neu berechnet: {x} günstiger als jetzt.",
    "Past het best bij de laatste 7 dagen.": "Passt am besten zu den letzten 7 Tagen.",
    "Advies wijkt minder dan {x} af: Batterijplan laat het zoals het is.": "Die Empfehlung weicht um weniger als {x} ab: Batterijplan lässt es so.",
    "Nog aan het meten: dag {x} van 7": "Noch am Messen: Tag {x} von 7",
    "Batterijplan bewaart per kwartier de prijs, je huisverbruik en je zon. Na 7 volle dagen rekent het die opnieuw door en komt het advies. Tot die tijd verandert er niets.": "Batterijplan speichert pro Viertelstunde den Preis, deinen Hausverbrauch und deine Solarerzeugung. Nach 7 vollen Tagen rechnet es sie neu durch und die Empfehlung folgt. Bis dahin ändert sich nichts.",
    "Zonnesensor ontbreekt: kies die bij Sensoren, anders kan er niet worden doorgerekend.": "Solarsensor fehlt: wähle ihn unter Sensoren, sonst kann nicht gerechnet werden.",
    
    "Berekend op": "Berechnet am",
    "duurde": "dauerte",
    
    
    
    
    "Batterijplan bewaart 7 dagen per kwartier de prijs, je huisverbruik en je zon. Elke nacht rekent het die 7 dagen opnieuw door met zijn eigen plan, voor verschillende waarden van cheapest hrs en expensive hrs, en kiest de goedkoopste. Bij een gelijke uitkomst blijft het bij de waarde die het dichtst bij de huidige ligt.": "Batterijplan speichert 7 Tage lang pro Viertelstunde den Preis, deinen Hausverbrauch und deine Solarerzeugung. Jede Nacht rechnet es diese 7 Tage mit seinem eigenen Plan neu durch, für verschiedene Werte von cheapest hrs und expensive hrs, und wählt den günstigsten. Bei gleichem Ergebnis bleibt es bei dem Wert, der dem aktuellen am nächsten liegt.",
    
    
    "Batterijplan rekent elke dag uit wat je huis op zon kan gebruiken vanaf het eerste goedkope kwartier tot het eind van de dag (geleerd verbruik naast de zonverwachting) en vergelijkt het gemiddelde van de laatste 7 dagen met jouw instelling.": "Batterijplan berechnet jeden Tag, wie viel Solarstrom dein Haus ab der ersten günstigen Viertelstunde bis zum Tagesende nutzen kann (gelerntes Verbrauchsprofil neben der Solarprognose) und vergleicht den Durchschnitt der letzten 7 Tage mit deiner Einstellung.",
    "Batterijplan staat stil": "Batterijplan pausiert",
    
    "Beste dag": "Bester Tag",
    "Beste dag:": "Bester Tag:",
    "Beste maand:": "Bester Monat:",
    "Bij overschot ontladen telt alleen de lading die echt uit de batterij ging: wat je daardoor niet hoeft te kopen, min wat het kost om die lading op het goedkope moment terug te laden (inclusief verlies in de batterij).": "Beim Überschuss-Entladen zählt nur die Ladung, die wirklich aus der Batterie kam: was du dadurch nicht kaufen musst, abzüglich der Kosten, diese Ladung im günstigen Moment wieder zu laden (inklusive Batterieverluste).",
    "Bij vasthouden telt de lading mee tegen de gemiddelde prijs van de dure kwartieren waar het plan haar later voor inzet.": "Beim Halten zählt die Ladung zum Durchschnittspreis der teuren Viertelstunden, für die der Plan sie später einsetzt.",
    
    
    "De blauwe lijn is de lading in kWh (as rechts): doorgetrokken = gemeten, gestreept = verwacht volgens het plan. Links van Nu is voorbij en iets gedempt.": "Die blaue Linie ist die Ladung in kWh (rechte Achse): durchgezogen = gemessen, gestrichelt = laut Plan erwartet. Links von Jetzt ist Vergangenheit und leicht abgedunkelt.",
    "Dure kwartieren waarin de batterij bewust niet ontlaadt, omdat dezelfde lading later in een nog duurder kwartier meer oplevert.": "Teure Viertelstunden, in denen die Batterie bewusst nicht entlädt, weil dieselbe Ladung später in einer noch teureren Viertelstunde mehr bringt.",
    
    "Gemiddeld per dag": "Durchschnitt pro Tag",
    "Gemiddeld per maand": "Durchschnitt pro Monat",
    "Gemiddelde inkoopprijs van die dag, zonder energiebelasting, opslag en btw.": "Durchschnittlicher Einkaufspreis dieses Tages, ohne Energiesteuer, Aufschlag und MwSt.",
    
    "Groen": "Grün",
    
    
    
    "Het plan loopt tot het volgende goedkope moment": "Der Plan läuft bis zum nächsten günstigen Moment",
    "Hoe lang de batterij tot het volgende goedkope moment aan het huis levert, in de duurste kwartieren die Batterijplan daarvoor kiest.": "Wie lange die Batterie bis zum nächsten günstigen Moment das Haus versorgt, in den teuersten Viertelstunden, die Batterijplan dafür wählt.",
    "Huisverbruik op zon (Solar reserved for house)": "Hausverbrauch aus Solar (Solar reserved for house)",
    
    "In de batterij nu": "In der Batterie jetzt",
    "Ingesteld": "Eingestellt",
    "Kies de dag of periode met de datumkiezer erboven. Ga met de muis over de grafiek voor de cijfers per kwartier.": "Wähle den Tag oder Zeitraum mit der Datumsauswahl darüber. Fahre mit der Maus über das Diagramm für die Zahlen pro Viertelstunde.",
    "Kwartieren ontladen / vastgehouden / overschot": "Viertelstunden entladen / gehalten / Überschuss",
    "Laagste – hoogste": "Niedrigster – höchster",
    "Lading die er tot het volgende goedkope moment te veel in zit. Batterijplan levert die nu al aan het huis, in plaats van met een volle batterij te gaan laden. Met de geschatte opbrengst.": "Ladung, die bis zum nächsten günstigen Moment zu viel ist. Batterijplan liefert sie jetzt schon ans Haus, statt mit voller Batterie ins Laden zu gehen. Mit dem geschätzten Ertrag.",
    "Lading verschoven naar duurdere momenten": "Ladung auf teurere Momente verschoben",
    
    "Live": "Live",
    "Morgen": "Morgen",
    "Niets bij te sturen": "Nichts zu steuern",
    "Nog aan het meten": "Noch am Messen",
    "Nu": "Jetzt",
    "Nu ingesteld": "Jetzt eingestellt",
    "Ontladen in dure kwartieren": "Entladen in teuren Viertelstunden",
    "Opgeleverd in deze periode": "Ertrag in diesem Zeitraum",
    "Overschot ontladen": "Überschuss entladen",
    
    "Per dag:": "Pro Tag:",
    "Per week of maand:": "Pro Woche oder Monat:",
    "Plan": "Plan",
    "Plan vandaag en morgen": "Plan heute und morgen",
    "Prijs en batterij": "Preis und Batterie",
    "Schaduw": "Schatten",
    
    "Staat goed": "Passt",
    "Totaal sinds": "Gesamt seit",
    "Uitleg: wat zie ik hier?": "Erklärung: was sehe ich hier?",
    "Vandaag": "Heute",
    "Vannacht extra laden:": "Heute Nacht zusätzlich laden:",
    "Vasthouden voor later": "Für später halten",
    "Voor deze dag zijn (nog) geen prijzen bekend.": "Für diesen Tag sind (noch) keine Preise bekannt.",
    "Voor deze periode is nog niets opgeteld. Batterijplan telt vanaf de eerste dag dat het draait.": "Für diesen Zeitraum wurde noch nichts gezählt. Batterijplan zählt ab dem ersten Tag, an dem es läuft.",
    "Wat er gebeurde": "Was passiert ist",
    "Wat is dit?": "Was ist das?",
    "Wat levert het op": "Was bringt es",
    "Wat telt hier?": "Was zählt hier?",
    "Wat zie je?": "Was siehst du?",
    
    "een andere strategie": "eine andere Strategie",
    
    "geen gegevens": "keine Daten",
    "gemiddeld nodig": "durchschnittlich nötig",
    
    
    "laden van het net (goedkoop)": "Laden aus dem Netz (günstig)",
    "lading": "Ladung",
    "lading (kWh): doorgetrokken = gemeten, gestreept = verwacht volgens plan": "Ladung (kWh): durchgezogen = gemessen, gestrichelt = laut Plan erwartet",
    "lading daarna ±": "Ladung danach ±",
    "lading vasthouden voor een later, duurder kwartier": "Ladung halten für eine spätere, teurere Viertelstunde",
    "paars": "lila",
    "nu ingesteld": "jetzt eingestellt",
    "om": "um",
    "ontladen in een duur kwartier": "Entladen in einer teuren Viertelstunde",
    "ontladen voor het huis": "Entladen fürs Haus",
    "opgeleverd": "Ertrag",
    
    
    "oranje": "orange",
    "overschot ontladen": "Überschuss entladen",
    "start": "Start",
    "tot": "bis",
    "u": "h",
    "vasthouden (Batterijplan stuurt bij)": "halten (Batterijplan steuert)",
    "voorbij": "vorbei",
    "waarvan live (echt gestuurd)": "davon live (wirklich gesteuert)",
    "waarvan schaduw (zou opleveren)": "davon Schatten (würde bringen)",
    "wat het had opgeleverd terwijl Live uit stond (niet echt verdiend).": "was es gebracht hätte, während Live aus war (nicht wirklich verdient).",
    "wat het opleverde terwijl Batterijplan echt stuurde.": "was es gebracht hat, während Batterijplan wirklich gesteuert hat.",
    "Laatste back-up": "Letzte Sicherung",
    "instellingen": "Einstellungen",
    "Nog geen back-up": "Noch keine Sicherung",
    "Zeker? Tik nog een keer": "Sicher? Nochmal tippen",
    "niet gevonden": "nicht gefunden",
    "zonvoorspelling vandaag": "Solarprognose heute",
    "zonvoorspelling morgen": "Solarprognose morgen",
    "Zonvoorspelling niet gevonden. Vul de velden 'Zonvoorspelling vandaag' en 'Zonvoorspelling morgen' in bij Instellingen.": "Solarprognose nicht gefunden. Fülle die Felder 'Solarprognose heute' und 'Solarprognose morgen' in den Einstellungen aus.",
    "Tik om te typen": "Tippen zum Eingeben",
    "minder": "weniger",
    "meer": "mehr",
    "nu": "jetzt",
    "sensor niet gevonden": "Sensor nicht gefunden",
    "leeg · tik om in te vullen": "leer · zum Ausfüllen tippen",
    "Uitvoeren": "Ausführen",
    "klaar met leren": "fertig gelernt",
    "voorspelling": "Prognose",
    "aan het leren": "lernt", "grof geleerd": "grob gelernt",
    "dag": "Tag",
    "van": "von",
    "van 24 uren al gezien": "von 24 Stunden schon gesehen",
    
    "Modus": "Modus",
    "live": "live",
    "rekent mee, stuurt niet": "rechnet mit, steuert nicht",
    "Verbruik leren": "Verbrauch lernen",
    
    "plan wacht tot Dynamic": "Plan wartet auf Dynamic",
    "Komend kwartier": "Nächste Viertelstunde",
    "zeer goed": "sehr gut",
    "goed": "gut",
    "redelijk": "ordentlich",
    "wisselvallig": "schwankend",
    "nog aan het meten": "wird noch gemessen",
    "Ontladen": "Entladen",
    
    "goedkoop: laden": "günstig: laden",
    "duur: ontladen": "teuer: entladen",
    
    "zon": "Sonne",
    "Advies huisverbruik": "Empfehlung Hausverbrauch",
"ingesteld": "eingestellt",
"advies": "Empfehlung",

"Batterijplan-rapport": "Batterijplan-Bericht",
"Rapport downloaden": "Bericht herunterladen",
"Samenvatting": "Zusammenfassung",
"Status": "Status",
"Techniek": "Technik",

"Batterijplan staat in schaduw: het rekent mee maar stuurt niets.": "Batterijplan ist im Schattenmodus: es rechnet mit, steuert aber nichts.",


"Komend kwartier:": "Nächste Viertelstunde:",
"Verbruik leren:": "Verbrauch lernen:",

"Opgeleverd sinds": "Eingebracht seit",
"Ontbreekt:": "Fehlt:",

"Prijs nu": "Preis jetzt",
"Huisverbruik nu": "Hausverbrauch jetzt",
"Voorspelling": "Vorhersage",
"Plan tot": "Plan bis",
"Dure kwartieren": "Teure Viertelstunden",
"Tekort": "Defizit",
"Bijsturen": "Nachsteuern",
"kwartieren": "Viertelstunden",
"Extra dit blok": "Extra in diesem Block",
"ja": "ja",
"nee": "nein",
"Stand": "Stand",
"Toelichting": "Erläuterung",

"Advies vandaag": "Empfehlung heute",
"Advies morgen": "Empfehlung morgen",
"Dagen gemeten": "Tage gemessen",
"Zelf instellen": "Selbst einstellen",
"aan": "an",
"uit": "aus",
"Totaal": "Gesamt",
"Instelling": "Einstellung",
"Waarde": "Wert",
"Sinds": "Seit",
"Tijd": "Zeit",
"Besluit": "Entscheidung",
"Laatst uitgevoerd": "Zuletzt ausgeführt",
"Alle planwaarden": "Alle Planwerte",

"Rapport bekijken opent het volledige rapport in een nieuw tabblad. Kopiëren voor GitHub zet een tekstversie klaar om in een melding te plakken.": "Bericht ansehen öffnet den ganzen Bericht in einem neuen Tab. Für GitHub kopieren legt eine Textfassung bereit, die du in ein Issue einfügen kannst.",
"Rapport bekijken": "Bericht ansehen",
"Downloaden (.html)": "Herunterladen (.html)",
"Kopiëren voor GitHub": "Für GitHub kopieren",
"Het rapport opent in een nieuw tabblad.": "Der Bericht öffnet sich in einem neuen Tab.",
"Je browser blokkeerde het nieuwe tabblad. Sta pop-ups toe voor Home Assistant.": "Dein Browser hat den neuen Tab blockiert. Erlaube Pop-ups für Home Assistant.",
"Kopiëren lukte niet. Download het rapport en voeg het bestand toe.": "Kopieren hat nicht geklappt. Lade den Bericht herunter und hänge die Datei an.",
"Het rapport wordt in je browser gemaakt uit wat Home Assistant al laat zien. Er wordt niets op de server bewaard.": "Der Bericht wird in deinem Browser aus dem erstellt, was Home Assistant ohnehin zeigt. Auf dem Server wird nichts gespeichert.",
"Opnieuw maken": "Neu erstellen",
"Nu ingesteld:": "Jetzt eingestellt:",
"Wacht op het leren": "Wartet auf das Lernen",
"Batterijplan leert eerst 7 dagen je verbruik (Verbruik leren). Daarna meet het 7 dagen hoeveel zon je huis gebruikt, en dan komt het eerste advies.": "Batterijplan lernt zuerst 7 Tage deinen Verbrauch (Verbrauch lernen). Danach misst es 7 Tage, wie viel Sonne dein Haus nutzt, und dann kommt die erste Empfehlung.",
"Gegevens ophalen…": "Daten werden geladen…",
"Nog aan het meten:": "Noch am Messen:",
"van 7 dagen": "von 7 Tagen",
"Wacht op 7 dagen meting van hoeveel zon je huis gebruikt na het goedkope laden. Eerste advies rond": "Wartet auf 7 Tage Messung, wie viel Sonne dein Haus nach dem günstigen Laden nutzt. Erste Empfehlung um den",
"Back-up gemaakt.": "Sicherung erstellt.",
"Je hebt in dit venster nog geen back-up gemaakt.": "Du hast in diesem Fenster noch keine Sicherung erstellt.",
"Back-up maken": "Sicherung erstellen",
"Weet je het zeker?": "Bist du sicher?",
"Ik weet het zeker": "Ich bin sicher",
"Annuleren": "Abbrechen",
"Ja, uitvoeren": "Ja, ausführen",
"Rapport": "Bericht",
"Alles wat Batterijplan nu weet en besluit, voor jezelf of als je om hulp vraagt. Er staan geen namen of adressen in. Lees het na voordat je het deelt.": "Alles, was Batterijplan gerade weiß und entscheidet, für dich selbst oder wenn du um Hilfe bittest. Es enthält keine Namen oder Adressen. Lies es durch, bevor du es teilst.",
"Kopiëren": "Kopieren",
"Downloaden (.md)": "Herunterladen (.md)",
"Melding maken op GitHub": "Issue auf GitHub öffnen",
"Gekopieerd": "Kopiert",
"Selecteer de tekst en kopieer met Ctrl+C.": "Markiere den Text und kopiere mit Strg+C.",
"Gedownload:": "Heruntergeladen:",
"Gekopieerd. Plak het rapport in de melding.": "Kopiert. Füge den Bericht in das Issue ein.",
"sinds": "seit",
"Gemaakt op": "Erstellt am",
"Er staan geen namen of adressen in. Lees het na voordat je het deelt.": "Es enthält keine Namen oder Adressen. Lies es durch, bevor du es teilst.",
"Taal": "Sprache",
"tijdzone": "Zeitzone",
"prijzen": "Preise",
"Advies": "Empfehlung",
"dagen gemeten": "Tage gemessen",
"gemiddeld": "Durchschnitt",
"Automatiseringen": "Automationen",
"laatst": "zuletzt",
"Overige sensoren": "Weitere Sensoren",
"Laatste 24 uur": "Letzte 24 Stunden",
"Alle wisselingen": "Alle Wechsel",
"geschiedenis niet beschikbaar": "Verlauf nicht verfügbar",
"Ontbreekt": "Fehlt",
"niets": "nichts",
"Per periode:": "Pro Zeitraum:",

"Dagen": "Tage",
"Weken": "Wochen",
"Maanden": "Monate",
"Kwartalen": "Quartale",
"Jaar": "Jahr",

"nog niet geteld": "noch nicht gezählt",
"Week": "Woche",
"Nog niets geteld.": "Noch nichts gezählt.",
"deze maand": "diesen Monat",
"laatste 12 weken": "letzte 12 Wochen",
"laatste 12 maanden": "letzte 12 Monate",
"laatste 4 kwartalen": "letzte 4 Quartale",
"dit jaar": "dieses Jahr",
"Totalen": "Summen",
"geteld sinds": "gezählt seit",
"Opgeleverd": "Eingebracht",
"Live (echt gestuurd)": "Live (wirklich gesteuert)", "Capaciteit (experiment)": "Kapazität (Experiment)", "Extra besparing als je de optimale capaciteit had gehad. Alleen echte dagbedragen, niets doorgerekend.": "Zusätzliche Ersparnis mit der optimalen Kapazität. Nur echte Tagesbeträge, nichts hochgerechnet.", "Per jaar": "Pro Jahr", "Maanden dit jaar": "Monate dieses Jahr", "Periode": "Zeitraum", "Trend": "Trend", "Extra besparing": "Zusätzliche Ersparnis", "Optimaal": "Optimal", "Maand": "Monat", "K": "Q",
"Schaduw (zou opleveren)": "Schatten (würde einbringen)",
"Balk: groen = live, grijs = schaduw (totaal sinds de start).": "Balken: grün = live, grau = Schatten (gesamt seit dem Start).",
"Kwartieren ontladen / vastgehouden / overschot:": "Viertelstunden entladen / gehalten / Überschuss:",
"lading verschoven:": "Ladung verschoben:",
"▲ meer opgeleverd dan de periode ervoor · ▼ minder · = ongeveer gelijk. Balk: opbrengst vergeleken met de beste getoonde periode.": "▲ mehr eingebracht als der Zeitraum davor · ▼ weniger · = etwa gleich. Balken: Ertrag im Vergleich zum besten gezeigten Zeitraum.",
"Exporteren naar spreadsheet (CSV)": "In Tabelle exportieren (CSV)",
"Eén regel per dag, sinds de start. Wordt gedownload naar dit apparaat.": "Eine Zeile pro Tag, seit dem Start. Wird auf dieses Gerät heruntergeladen.",
"datum": "Datum",
"opgeleverd (EUR)": "eingebracht (EUR)",
"dagen": "Tage",
"plan tot hier": "Plan bis hier",




"Zodra bijsturen genoeg oplevert, krijgen die kwartieren hier een eigen kleur.": "Sobald sich das Nachsteuern lohnt, bekommen diese Viertelstunden hier eine eigene Farbe.",

    "lading (kWh)": "Ladung (kWh)",
    "vasthouden": "halten",
    "niet van het net geladen": "nicht aus dem Netz geladen",
    "niet van het net geladen (niet nodig)": "nicht aus dem Netz geladen (nicht nötig)",
    "bijladen van het net (tekort)": "Nachladen aus dem Netz (Fehlmenge)",
    "bijladen van het net": "Nachladen aus dem Netz",
    "Pas als het 1 kWh of meer afwijkt, krijg je een advies.": "Erst bei 1 kWh Abweichung oder mehr bekommst du eine Empfehlung.",
    
    
    "Solar reserved for house zelf instellen": "Solar reserved for house selbst einstellen",
    "Briefing en plan": "Briefing und Plan",
    "Bovenaan een korte briefing: wat er nu speelt, wat Batterijplan doet en wanneer de volgende laadkans is.": "Oben eine kurze Übersicht: was gerade passiert, was Batterijplan tut und wann die nächste Lademöglichkeit ist.",
    "Daaronder het plan voor de komende 24 uur, in zinnen. Het rolt mee: elk kwartier rekent Batterijplan opnieuw, wat voorbij is valt eraf en aan de achterkant komt er een kwartier bij. Zolang de prijzen van morgen er nog niet zijn (rond 13:00), loopt het tot het einde van de bekende prijzen.": "Darunter der Plan für die nächsten 24 Stunden, in Sätzen. Er rollt mit: jede Viertelstunde rechnet Batterijplan neu, Vergangenes fällt weg und hinten kommt eine Viertelstunde dazu. Solange die Preise von morgen noch fehlen (gegen 13:00), reicht er bis zum Ende der bekannten Preise.",
    "Tot het volgende goedkope moment is het plan zeker: daar stuurt Batterijplan nu op. Na de streep 'verwacht' is het een vooruitblik, die zeker wordt zodra dat goedkope moment voorbij is. De bolletjes hebben dezelfde kleuren als de grafiek.": "Bis zum nächsten günstigen Moment ist der Plan fest: darauf steuert Batterijplan jetzt. Nach der Linie 'erwartet' ist es ein Ausblick, der fest wird, sobald dieser günstige Moment vorbei ist. Die Punkte haben dieselben Farben wie das Diagramm.",
    "duur": "teuer",
    "duur, vasthouden": "teuer, halten",
    "goedkoop": "günstig",
    "goedkoop, niet van het net laden": "günstig, nicht aus dem Netz laden",
    "in stukjes": "in Stücken",
    "loopt door": "läuft weiter",
    "verwacht": "erwartet",
    "komende": "nächste",
    "uur": "Stunden",
    "De batterij levert aan het huis": "Die Batterie versorgt das Haus",
    "tot ca.": "bis ca.",
    "dan is hij leeg": "dann ist sie leer",
    "Lading bewaren voor het duurdere moment": "Ladung aufheben für den teureren Moment",
    
    "Er zit genoeg in": "Es ist genug drin",
    "voor de dure kwartieren om": "für die teuren Viertelstunden um",
    "Er komt ca.": "Es kommen ca.",
    "bij": "dazu",
    "levert ca.": "bringt ca.",
    "op": " ",
    "Er zit ca.": "Es sind ca.",
    "te veel in tot het volgende goedkope moment; dat gaat nu al naar het huis.": "zu viel drin bis zum nächsten günstigen Moment; das geht schon jetzt ans Haus.",
    "Duur blok tot": "Teurer Block bis",
    "De batterij": "Die Batterie",
    "houdt het vol tot ca.": "hält durch bis ca.",
    "daarna komt ca.": "danach kommen ca.",
    "van het net": "aus dem Netz",
    "daarna komt de rest van het net": "danach kommt der Rest aus dem Netz",
    "houdt het hele blok vol": "hält den ganzen Block durch",
    "Goedkoop tot": "Günstig bis",
    "niet van het net laden, er zit genoeg in": "nicht aus dem Netz laden, es ist genug drin",
    "In de batterij": "In der Batterie",
    "in de batterij": "in der Batterie",
    "Volgend duur blok": "Nächster teurer Block",
    "de batterij houdt het vol tot ca.": "die Batterie hält durch bis ca.",
    "daar is genoeg voor": "dafür reicht es",
    "Geen duur blok in de komende uren": "Kein teurer Block in den nächsten Stunden",
    
    "ca.": "ca.",
    "kwartier vasthouden": "Viertelstunde halten",
    "kwartieren vasthouden": "Viertelstunden halten",
    "Batterijplan stuurt bij": "Batterijplan steuert nach",
    "en": "und",
    
    "Volgende laadkans": "Nächste Lademöglichkeit",
    
    "Bijladen van het net": "Nachladen aus dem Netz",
    "Bijladen van het net:": "Nachladen aus dem Netz:",
    "Vasthouden": "Halten",
    
    
    "Niet ingesteld": "Nicht eingerichtet",
    "Geen batterijdata": "Keine Batteriedaten",
    "Geen prijsdata": "Keine Preisdaten",
    
    
    "Batterijplan leert per uur van de dag hoeveel je huis gebruikt. Na 3 dagen kent het je verbruik grof, na 7 dagen goed. Daarna leert het glijdend door, zodat het met de seizoenen meegaat.\n\nDe **voorspelling** zegt hoe goed het geleerde verbruik het echte verbruik raakt, per blok van 3 uur:\n- wisselvallig: minder dan 55 %\n- redelijk: 55 % of meer\n- goed: 65 % of meer\n- zeer goed: 75 % of meer\n- uitstekend: 85 % of meer\n\nZolang er nog geen blok van 3 uur gemeten is, staat er: nog aan het meten.\n\nIs de voorspelling **wisselvallig**, dan rekent het plan zelf met **extra marge**: de gemiddelde afwijking per blok van 3 uur, maximaal 1 kWh, bovenop je eigen veiligheidsmarge. De batterij raakt dan minder vaak te vroeg leeg. Wordt de voorspelling beter, dan valt die extra marge vanzelf weg.": "Batterijplan lernt pro Stunde des Tages, wie viel dein Haus verbraucht. Nach 3 Tagen kennt es deinen Verbrauch grob, nach 7 Tagen gut. Danach lernt es gleitend weiter, damit es den Jahreszeiten folgt.\n\nDie **Prognose** sagt, wie gut der gelernte Verbrauch den echten Verbrauch trifft, pro Block von 3 Stunden:\n- schwankend: weniger als 55 %\n- ordentlich: 55 % oder mehr\n- gut: 65 % oder mehr\n- sehr gut: 75 % oder mehr\n- ausgezeichnet: 85 % oder mehr\n\nSolange noch kein 3-Stunden-Block gemessen ist, steht dort: wird noch gemessen.\n\nIst die Prognose **schwankend**, rechnet der Plan selbst mit **zusätzlicher Reserve**: die durchschnittliche Abweichung pro 3-Stunden-Block, höchstens 1 kWh, zusätzlich zu deiner eigenen Sicherheitsreserve. Die Batterie ist dann seltener zu früh leer. Wird die Prognose besser, fällt die zusätzliche Reserve von selbst weg.",
    
    
    "Geen vermogenssensor gevonden. Typ de naam zelf.": "Kein Leistungssensor gefunden. Gib den Namen selbst ein.",
    "Kies je sensor; rechts staat wat hij nu meldt.": "Wähle deinen Sensor; rechts steht, was er gerade meldet.",
    "Afname is +, teruglevering is −. Kies de sensor die nu het netvermogen van je hele huis meldt.": "Bezug ist +, Einspeisung ist −. Wähle den Sensor, der gerade die Netzleistung deines ganzen Hauses meldet.",
    "Kies de sensor met wat al je zonnepanelen samen nu opwekken.": "Wähle den Sensor mit dem, was alle deine Solarmodule zusammen gerade erzeugen.",
    
    "Kies het laadvermogen van je auto-lader.": "Wähle die Ladeleistung deiner Wallbox.",
    "uitstekend": "ausgezeichnet",
    "extra marge": "zusätzliche Reserve",
    "Niet van het net laden": "Nicht aus dem Netz laden",
    
    "Regels": "Regeln",
    "Regel": "Regel",
    "laden": "Laden",
    "ontladen": "Entladen",
    "terugleveren": "Einspeisen",
    "laden van het net": "aus dem Netz laden",
    "alleen zon / niets": "nur Sonne / nichts",
    "Dit contractjaar": "Dieses Vertragsjahr",
    "Kwartieren ontladen / vastgehouden / teruggeleverd": "Viertelstunden entladen / gehalten / eingespeist",
    "Kwartieren ontladen / vastgehouden / teruggeleverd:": "Viertelstunden entladen / gehalten / eingespeist:",
    
    "Kosten met Batterijplan": "Kosten mit Batterijplan",
     "Nog te besparen tot": "Noch zu sparen bis", "einde": "Ende", "vandaag": "heute",
    "Kwartieren in het plan": "Viertelstunden im Plan",
    "Acties in het plan": "Aktionen im Plan",
    "Bij terugleveren telt wat je ontvangt, minus wat het kost om die lading later weer goedkoop in te kopen.": "Beim Einspeisen zählt, was du erhältst, abzüglich der Kosten, diese Ladung später wieder günstig einzukaufen.",
    
    
    
    
    "Wat je per kWh bovenop de beursprijs ontvangt voor teruggeleverde stroom, zonder btw. Bij een negatief getal ontvang je minder.\n\nVoorbeeld: 0,02 betekent beurs + € 0,02 per kWh. Je vindt dit bij de voorwaarden van je contract.": "Was du pro kWh zusätzlich zum Börsenpreis für eingespeisten Strom erhältst, ohne MwSt. Bei einer negativen Zahl erhältst du weniger.\n\nBeispiel: 0,02 bedeutet Börse + 0,02 € pro kWh. Das findest du in den Bedingungen deines Vertrags.",
    "Extra percentage dat je overdag (met zon, of tussen 08:00 en 17:00) bovenop de terugleververgoeding krijgt, als die positief is.\n\nVoorbeeld: 10 % betekent dat de vergoeding overdag 10 % hoger is. Heeft je contract geen bonus, zet dit dan op 0.": "Zusätzlicher Prozentsatz, den du tagsüber (bei Sonne oder zwischen 08:00 und 17:00 Uhr) auf die Einspeisevergütung erhältst, wenn diese positiv ist.\n\nBeispiel: 10 % bedeutet, dass die Vergütung tagsüber 10 % höher ist. Hat dein Vertrag keinen Bonus, setze dies auf 0.",
    "Btw": "MwSt",
    "Teruglever-toeslag (excl. btw)": "Einspeise-Zuschlag (ohne MwSt)",
    "Teruglever-bonus overdag": "Einspeise-Bonus tagsüber",
    "Alleen bij een dynamisch contract": "Nur bei einem dynamischen Vertrag",
    "Alleen bij contract Vast": "Nur bei einem Festvertrag",
    "Alleen bij contract Dag/nacht": "Nur bei einem Tag/Nacht-Vertrag",
    "Wat doet de batterij bij jouw vaste contract?": "Was tut die Batterie bei deinem Festvertrag?",
    
    "Wat een kWh je nu kost volgens je vaste contract: het normaaltarief of het daltarief, met de prijzen die je zelf hebt ingevuld. Bij een dubbel tarief staat in de briefing wanneer het tarief wisselt.": "Was eine kWh dich jetzt bei deinem Festvertrag kostet: der Normaltarif oder der Nebenzeittarif, mit den Preisen, die du eingetragen hast. Bei einem Zweitarif steht im Bericht, wann der Tarif wechselt.",
    "laden loont niet": "Laden lohnt sich nicht",
    "Contract": "Vertrag",
    "Vast": "Fest",
    "Daluren": "Nebenzeiten",
    "weekend en feestdagen de hele dag": "Wochenende und Feiertage ganztägig",
    "Nachtladen": "Nachtladen",
    "verschil": "Unterschied",
    "drempel": "Schwelle",
    "aan (Vlaanderen: reserve voor pieken, onder de doelgrens)": "an (Flandern: Reserve für Spitzen, unter der Zielgrenze)",
    "uit (loont niet)": "aus (lohnt nicht)",
    "Prijs": "Preis",
    
    "Gedrag": "Verhalten",
    "NOM: de batterij dekt eerst het huisverbruik en laadt met zonneoverschot": "NOM: die Batterie deckt zuerst den Hausverbrauch und lädt mit Solarüberschuss",
    "Terugleververgoeding": "Einspeisevergütung",
    "Verwacht leeg rond": "Voraussichtlich leer gegen",
    "Zelfverbruik via de batterij vandaag": "Eigenverbrauch über die Batterie heute",
    "naar het huis": "ins Haus",
    "geladen met zon": "mit Sonne geladen",
    "geladen van het net": "aus dem Netz geladen",
    "Vast contract": "Festvertrag",
    
    "Met batterij": "Mit Batterie",
    "Alleen net": "Nur Netz",
    "Besparing": "Ersparnis",
    "lopend": "laufend",
    "Doelgrens": "Zielgrenze",
    "Maandpiek tot nu": "Monatsspitze bisher",
    "Minimum per maand": "Minimum pro Monat",
    "Gemiddelde laatste 12 maandpieken met batterij": "Durchschnitt der letzten 12 Monatsspitzen mit Batterie",
    "Gemiddelde laatste 12 maandpieken alleen net": "Durchschnitt der letzten 12 Monatsspitzen nur Netz",
    "maanden": "Monate",
    "Besparing per jaar door de batterij": "Ersparnis pro Jahr durch die Batterie",
    "Capaciteitstarief": "Kapazitätstarif",
    "jaar": "Jahr",
    "Capaciteitstarief (Vlaanderen)": "Kapazitätstarif (Flandern)",
    
    "Alleen met Vlaanderen aan": "Nur mit Flandern an",
    "Alleen bij een vast contract": "Nur bei einem Festvertrag",
    "Alleen bij Vast met een enkel tarief": "Nur bei Fest mit Eintarif",
    "Alleen bij Vast met een dubbel tarief": "Nur bei Fest mit Zweitarif",
    "Niet beschikbaar": "Nicht verfügbar"
   }
  };
  const t = (s) => (LANG !== "nl" && I18N[LANG] && I18N[LANG][s] != null ? I18N[LANG][s] : s);
  // language: card config taal (nl|en|de) first, then the user profile; anything else falls back to English
  const zetTaal = (h, c) => {
    const o = String((c && c.taal) || "").slice(0, 2).toLowerCase();
    const l = ["nl", "en", "de"].includes(o) ? o : String((h && ((h.locale && h.locale.language) || h.language)) || "nl").slice(0, 2).toLowerCase();
    LANG = l === "nl" || l === "de" ? l : "en"; DAG = DAGEN[LANG]; MAAND = MAANDEN[LANG];
    // number notation follows the HA profile setting
    const nf = h && h.locale && h.locale.number_format;
    NUMLOC = nf === "comma_decimal" || nf === "none" ? "en-US" : nf === "decimal_comma" ? "de-DE" : nf === "space_comma" ? "fr-FR" : nf === "system" ? undefined : (LOC[LANG] || "nl-NL");
  };
  let NUMLOC = "nl-NL";
  const pad = (n) => String(n).padStart(2, "0");
  // also escape ': the cards often put values between single quotes in attributes
  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const nl = (v, d) => (Number.isFinite(v) ? v.toLocaleString(NUMLOC, { minimumFractionDigits: d, maximumFractionDigits: d }) : "—");
  // money in the house style: more than 0 = "+ € x" green, exactly 0 = "€ 0,00" grey, less than 0 = "– € x" orange
  const geld = (v) => { const r = Math.round((Number(v) || 0) * 100) / 100;
    return r > 0 ? { txt: "+ € " + nl(r, 2), kleur: "var(--bp-groen,#66bb6a)" } : r < 0 ? { txt: "– € " + nl(-r, 2), kleur: "var(--bp-oranje,#ff9800)" } : { txt: "€ " + nl(0, 2), kleur: "var(--secondary-text-color)" }; };
  const arr = (v) => { if (Array.isArray(v)) return v; try { return JSON.parse(v); } catch (e) { return []; } };

  class BpBase extends HTMLElement {
    setConfig(c) { this._config = Object.assign({}, c || {}); this._key = null; if (this._hass) this._render(); }
    set hass(h) { h = window.proAdapt ? window.proAdapt(h) : h; /* PRO: the states and services of 2.x come from Pro (batterijplan-pro2-adapter.js) */
      this._hass = h;
      zetTaal(h, this._config);
      if (this._lang !== LANG) { this._lang = LANG; this._key = null; if (this._card) { this._card.remove(); this._card = null; this._knoppen = false; this.shadowRoot.innerHTML = ""; } }
      const key = [IDS.plan, IDS.marks, zonIds(h.states).vandaag, "sensor.batterijplan_meerwaarde", "sensor.batterijplan_meerwaarde_periode", "switch.batterijplan_live"].map((id) => (h.states[id] || {}).last_updated || "").join("|");
      if (key !== this._key) { this._key = key; this._render(); }
    }
    connectedCallback() { if (!this._tick) this._tick = setInterval(() => this._render(), 60000); }
    disconnectedCallback() { clearInterval(this._tick); this._tick = null; if (this._uiDicht) this._uiDicht(); }
    getCardSize() { return 6; }
    getGridOptions() { return { columns: "full", rows: "auto" }; }
    _shell() {
      zetTaal(this._hass, this._config);
      if (this._card) return;
      if (!this.shadowRoot) (window.batterijplanproBewaarRoot || function (r) { return r; })(this.attachShadow({ mode: "open" })) /* PRO: a redraw only changes what changed (phone) */;
      const c = this._config;
      this.shadowRoot.innerHTML =
        "<style>:host{display:block}ha-card{overflow:hidden}" +
        ".hdr{display:flex;flex-direction:column;gap:10px;padding:16px 16px 0}" +
        ".title{font-size:20px;font-weight:700;color:var(--primary-text-color);display:flex;align-items:center;gap:8px}.title ha-icon{--mdc-icon-size:24px}" +
        ".chips{display:flex;gap:16px;flex-wrap:wrap;justify-content:space-between}" +
        ".chip{display:flex;flex-direction:column}.chip .v{font-size:24px;line-height:1.2}.chip .u{font-size:15px;margin-left:2px;opacity:.9}" +
        ".chip .n{font-size:12px;color:var(--secondary-text-color)}.chip[title]{cursor:help}.chip[title] .n{text-decoration:underline dotted;text-underline-offset:3px}" +
        ".i{--mdc-icon-size:20px;color:var(--bp-info,#8ab4f8);cursor:pointer}.uitleg{display:none}" +
        ".ui-scherm{position:fixed;inset:0;z-index:999;background:rgba(0,0,0,.55);display:flex;align-items:center;justify-content:center;padding:16px}" +
        ".ui-paneel{width:100%;max-width:560px;max-height:85vh;overflow:auto;border-radius:12px;background:var(--card-background-color);border:1px solid var(--divider-color);box-shadow:0 8px 30px rgba(0,0,0,.5);padding:14px 16px;font-size:13px;line-height:1.55;color:var(--primary-text-color)}" +
        ".ui-kop{display:flex;align-items:center;gap:10px;margin-bottom:10px}.ui-kop b{font-size:15px}.terug{cursor:pointer;color:var(--primary-color);font-size:13px;padding:2px 10px;border:1px solid var(--divider-color);border-radius:14px;user-select:none}" +
        ".ui-paneel p{margin:0 0 8px}.ui-paneel p:last-child{margin:0}" +
        ".body{position:relative;padding:0 16px 16px}.tip{position:absolute;pointer-events:none;z-index:2;display:none}" +
        "table{border-collapse:collapse;font-size:13px;margin-top:10px}td{padding:3px 10px 3px 0;vertical-align:top}" +
        ".leg{display:flex;flex-wrap:wrap;gap:4px 12px;font-size:12px;color:var(--secondary-text-color);margin-top:8px}" +
        ".leg span{display:inline-flex;align-items:center;gap:4px}.dot{width:10px;height:10px;border-radius:2px;display:inline-block}" +
        "</style><ha-card><div class='hdr'><div class='title'>" + (c.icon ? "<ha-icon icon='" + esc(c.icon) + "'></ha-icon>" : "") +
        "<span>" + esc(t(c.title || "")) + "</span><ha-icon class='i' icon='mdi:information-outline' title='" + esc(t("Hoe lees je dit?")) + "'></ha-icon></div><div class='uitleg'></div><div class='chips'></div></div><div class='body'></div></ha-card>";
      this._card = this.shadowRoot.querySelector("ha-card");
      this._chips = this.shadowRoot.querySelector(".chips");
      this._body = this.shadowRoot.querySelector(".body");
      this._uitlegEl = this.shadowRoot.querySelector(".uitleg");
      this.shadowRoot.querySelector(".i").addEventListener("click", () => this._toonUitleg());
    }
    // explanation as a window (house style): header "How to read this?" with a Back button; also closes with Esc or a click outside
    _toonUitleg() {
      if (this._uiScherm) return;
      const scherm = document.createElement("div"); scherm.className = "ui-scherm";
      scherm.innerHTML = "<div class='ui-paneel'><div class='ui-kop'><span class='terug'>‹ " + esc(t("Terug")) + "</span><b>" + esc(t("Hoe lees je dit?")) + "</b></div><div class='ui-tekst'></div></div>";
      scherm.querySelector(".ui-tekst").innerHTML = this._uitlegHtml || "";
      const dicht = () => { scherm.remove(); this._uiScherm = null; this._uiDicht = null; document.removeEventListener("keydown", esc_); };
      const esc_ = (e) => { if (e.key === "Escape") dicht(); };
      scherm.addEventListener("click", (e) => { if (e.target === scherm || e.target.classList.contains("terug")) dicht(); });
      document.addEventListener("keydown", esc_);
      this.shadowRoot.appendChild(scherm); this._uiScherm = scherm; this._uiDicht = dicht;
    }
    _setUitleg(html) {
      this._uitlegHtml = html;
      if (this._uiScherm) { const el = this._uiScherm.querySelector(".ui-tekst"); if (el && el.innerHTML !== html) el.innerHTML = html; }
    }
    _setChips(list) {
      this._chips.innerHTML = list.map((c) => "<div class='chip'" + (TIP[c.name] ? ' title="' + esc(t(TIP[c.name])) + '"' : "") + "><span class='v' style='color:" + esc(c.color) + "'>" + esc(c.value) +
        (c.unit ? "<span class='u'>" + esc(c.unit) + "</span>" : "") + "</span><span class='n'>" + esc(t(c.name)) + "</span></div>").join("");
    }
  }

  // ------------------------------------------------------------------------------------------------
  // Earnings: counters from sensor.batterijplan_meerwaarde (total) and sensor.batterijplan_meerwaarde_periode (contract year), explanation behind the (i)
  class BpOpbrengst extends BpBase {
    static getStubConfig() { return { title: "Wat levert het op", icon: "batterijplanpro:euro" }; }
    getGridOptions() { return { columns: 12, rows: "auto" }; }
    // option perioden: true = Days / Weeks / Months / Quarters / Year, totals, one tile per period with up/down versus the previous one, and CSV export
    _render() {
      if (!this._hass) return;
      this._shell();
      this._chips.style.display = "none";
      this._setUitleg("<p><b>" + t("Wat telt hier?") + "</b> " + t("Elk kwartier berekent Pro het verschil met Nul op de Meter, inclusief btw.") + " " +
        t("Energie die Pro meer in de batterij heeft dan Nul op de Meter telt mee tegen de laagste inkoopprijs van het plan, zodat een nacht bijladen niet als verlies telt.") + "</p>" +
        "<p><b>" + t("Per periode:") + "</b> " + t("kies Dagen, Weken, Maanden, Kwartalen of Jaar. Elk vakje is wat Pro in die periode opleverde bovenop Nul op de Meter. ▲ is meer dan de periode ervoor, ▼ minder, = ongeveer gelijk. De balk vergelijkt met de beste getoonde periode.") + "</p>" +
        "<p><b>" + t("Schaduw") + "</b> = " + t("wat het had opgeleverd terwijl Pro niet stuurde (niet echt verdiend).") + " <b>" + t("Sturen") + "</b> = " + t("wat het opleverde terwijl Pro echt stuurde.") + "</p>" +
        "<p>" + t("Het blijft een schatting; je energierekening is het echte bewijs.") + "</p>");
      const uur = Math.floor(Date.now() / 3600000);
      if (this._dataUur !== uur && !this._laden) {
        this._laden = true;
        // history: the statistic of sensor.batterijplan_meerwaarde (kept in the recorder; the integration takes this name once the old package is gone)
        const id = "sensor.batterijplan_meerwaarde";
        const vraag = (period, van) => this._hass.callWS({ type: "recorder/statistics_during_period", start_time: new Date(van).toISOString(), statistic_ids: [id], period, types: ["change"] })
          .then((r) => (r[id] || []).map((x) => ({ d: new Date(typeof x.start === "number" ? x.start : Date.parse(x.start)), v: Number(x.change) || 0 })));
        Promise.all([vraag("day", Date.now() - 400 * 86400000), vraag("month", new Date(new Date().getFullYear() - 4, 0, 1))])
          .then(([dagen, maanden]) => { this._dagen = dagen; this._maanden = maanden; this._dataUur = uur; this._laden = false; this._teken(); })
          .catch(() => { this._laden = false; this._dagen = this._dagen || []; this._maanden = this._maanden || []; this._teken(); });
      }
      this._teken();
    }
    _teken() {
      if (!this._body || !this._hass) return;
      zetTaal(this._hass, this._config);
      const a = (this._hass.states[(this._hass.states["sensor.batterijplan_meerwaarde_2"] ? "sensor.batterijplan_meerwaarde_2" : "sensor.batterijplan_meerwaarde")] || {}).attributes || {};
      if (!this._P) { try { this._P = localStorage.getItem("batterijplan-pro2-opbrengst-periode") || "Days"; } catch (e) { this._P = "Days"; } }
      const P = this._P, dagen = this._dagen, maanden = this._maanden || [];
      const css = "<style>.pp{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:6px;margin:6px 0 10px}" +
        ".pk{font:inherit;font-size:13px;font-weight:600;border:1px solid var(--divider-color);border-radius:10px;background:var(--card-background-color);color:var(--primary-text-color);padding:8px 2px;cursor:pointer;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}" +
        ".pk.on{background:var(--bp-groen,#66bb6a);border-color:var(--bp-groen,#66bb6a);color:#0b1220}.tot{border:1px solid var(--divider-color);border-radius:10px;padding:10px 12px;margin-bottom:10px}" +
        ".tot .k{font-size:12px;color:var(--secondary-text-color);margin-bottom:6px}.bxs{display:flex;flex-wrap:wrap;gap:12px}.bx{flex:1;min-width:110px}.bx .l{font-size:11px;color:var(--secondary-text-color)}.bx .w{font-size:20px;font-weight:700}" +
        ".lb{height:8px;border-radius:4px;background:rgba(148,163,184,.15);overflow:hidden;margin:8px 0 4px;display:flex}.vt{font-size:11px;color:var(--secondary-text-color)}" +
        ".kal{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:6px}.wd{text-align:center;font-size:11px;color:var(--secondary-text-color)}.tls{display:grid;grid-template-columns:repeat(auto-fill,minmax(130px,1fr));gap:8px}" +
        ".tl{border:1px solid var(--divider-color);border-radius:10px;padding:8px 10px;min-width:0}.tl.dim{opacity:.35}.tl .h{display:flex;gap:6px;align-items:center;font-size:12px;color:var(--secondary-text-color)}" +
        ".tl .bar{height:8px;border-radius:4px;background:rgba(148,163,184,.15);overflow:hidden;margin:6px 0 4px}.tl .bar i{display:block;height:100%}.tl .w{font-size:16px;font-weight:600;white-space:nowrap}.tl .s{font-size:11px;color:var(--secondary-text-color);min-height:14px}" +
        ".mnd{font-size:14px;font-weight:600;margin-bottom:8px}.exp{display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin-top:12px}" +
        ".exp button{font:inherit;font-size:13px;border-radius:999px;border:1.5px solid var(--primary-color);background:none;color:var(--primary-text-color);padding:7px 16px;cursor:pointer}" +
        "@media (max-width:600px){.kal .tl{padding:5px 4px}.kal .tl .w{font-size:11px}.kal .tl .s{display:none}.pk{font-size:11px}}</style>";
      const knop = [["Days", "Dagen"], ["Weeks", "Weken"], ["Months", "Maanden"], ["Quarters", "Kwartalen"], ["Year", "Jaar"]];
      const kop = "<div class='pp'>" + knop.map(([k, n]) => "<button class='pk" + (k === P ? " on" : "") + "' data-per='" + k + "'>" + esc(t(n)) + "</button>").join("") + "</div>";
      if (!dagen) { this._body.innerHTML = css + kop + "<div class='vt'>" + esc(t("Gegevens ophalen…")) + "</div>"; this._wireP(); return; }
      const loc = LOC[LANG] || "nl-NL", MN = MAANDEN[LANG] || MAANDEN.nl, DG = DAGEN[LANG] || DAGEN.nl;
      const vandaag = new Date(); vandaag.setHours(0, 0, 0, 0);
      const sm = String(a.sinds || "").match(/^(\d{1,2})-(\d{1,2})-(\d{4})/), si = String(a.sinds || "").match(/^(\d{4})-(\d{2})-(\d{2})/), sinds = sm ? new Date(+sm[3], +sm[2] - 1, +sm[1]) : si ? new Date(+si[1], +si[2] - 1, +si[3]) : null;
      const som = (l) => l.reduce((x, y) => x + y.v, 0);
      const eurK = (v) => { const g = geld(v); return "<span style='color:" + g.kleur + "'>" + esc(g.txt) + "</span>"; };
      const trend = (v, vorig) => { if (vorig == null) return "<span>•</span>"; const d = v - vorig, drempel = Math.max(0.01, Math.abs(vorig) * 0.05);
        return Math.abs(d) < drempel ? "<span>=</span>" : d > 0 ? "<span style='color:var(--bp-groen,#66bb6a)'>▲</span>" : "<span style='color:var(--bp-oranje,#ff9800)'>▼</span>"; };
      const vak = (label, v, max, vorig, dim, onder) => { const w = v != null && max > 0 ? Math.max(Math.abs(v) / max * 100, Math.abs(v) >= 0.005 ? 6 : 0) : 0;
        return "<div class='tl" + (dim ? " dim" : "") + "'><div class='h'>" + (dim ? "<span>•</span>" : trend(v, vorig)) + "<span>" + esc(label) + "</span></div>" +
          "<div class='bar'><i style='width:" + w + "%;background:" + (v < 0 ? "var(--bp-oranje,#ff9800)" : "var(--bp-groen,#66bb6a)") + "'></i></div><div class='w'>" + (v != null && !dim ? eurK(v) : "–") + "</div><div class='s'>" + esc(onder || "") + "</div></div>"; };
      const isoWeek = (dt) => { const x = new Date(Date.UTC(dt.getFullYear(), dt.getMonth(), dt.getDate())), dn = x.getUTCDay() || 7; x.setUTCDate(x.getUTCDate() + 4 - dn);
        const jr = x.getUTCFullYear(); return { y: jr, w: Math.ceil(((x - Date.UTC(jr, 0, 1)) / 86400000 + 1) / 7) }; };
      let raster = "";
      if (P === "Days") {
        const jr = vandaag.getFullYear(), mn = vandaag.getMonth(), eerste = new Date(jr, mn, 1), nDag = new Date(jr, mn + 1, 0).getDate(), off = (eerste.getDay() + 6) % 7;
        const perDag = {}; dagen.forEach((x) => { if (x.d.getFullYear() === jr && x.d.getMonth() === mn) perDag[x.d.getDate()] = (perDag[x.d.getDate()] || 0) + x.v; });
        const max = Math.max(...Object.values(perDag).map(Math.abs), 0.01);
        raster = "<div class='mnd'>" + esc(MN[mn] + " " + jr) + "</div><div class='kal'>" + [1, 2, 3, 4, 5, 6, 0].map((k) => "<div class='wd'>" + esc(DG[k]) + "</div>").join("") + "<div></div>".repeat(off);
        for (let dd = 1; dd <= nDag; dd++) { const dt = new Date(jr, mn, dd), v = perDag[dd], voor = sinds && dt < sinds, later = dt > vandaag;
          raster += v != null ? vak(String(dd), v, max, perDag[dd - 1], false, Math.abs(v) < 0.005 ? t("geen verschil") : "") : vak(String(dd), null, max, null, true, voor ? t("nog niet geteld") : later ? "" : t("geen verschil")); }
        raster += "</div>";
      } else {
        const groep = new Map(), bron = P === "Weeks" ? dagen : maanden;
        bron.forEach((x) => { let k, label;
          if (P === "Weeks") { const w = isoWeek(x.d); k = w.y * 100 + w.w; label = t("Week") + " " + w.w + " · " + w.y; }
          else if (P === "Months") { k = x.d.getFullYear() * 100 + x.d.getMonth(); label = MN[x.d.getMonth()] + " " + x.d.getFullYear(); }
          else if (P === "Quarters") { const kw = Math.floor(x.d.getMonth() / 3) + 1; k = x.d.getFullYear() * 10 + kw; label = "Q" + kw + " " + x.d.getFullYear(); }
          else { k = x.d.getFullYear(); label = String(k); }
          if (!groep.has(k)) groep.set(k, { label, v: 0 }); groep.get(k).v += x.v; });
        const sl = [...groep.keys()].sort((p, q) => q - p), neem = { Weeks: 12, Months: 12, Quarters: 4, Year: 5 }[P] || 12;
        const rijen = sl.slice(0, neem + 1).map((k) => groep.get(k)), toon = rijen.slice(0, neem), max = Math.max(...toon.map((x) => Math.abs(x.v)), 0.01);
        raster = toon.length ? "<div class='tls'>" + toon.map((x, i) => vak(x.label, x.v, max, rijen[i + 1] ? rijen[i + 1].v : null, false, "")).join("") + "</div>" : "<div class='vt'>" + esc(t("Nog niets geteld.")) + "</div>";
      }
      // totals over the same scope as the tiles
      let van, scope;
      if (P === "Days") { van = new Date(vandaag.getFullYear(), vandaag.getMonth(), 1); scope = t("deze maand"); }
      else if (P === "Weeks") { van = new Date(vandaag); van.setDate(van.getDate() - 7 * 12 + 1); scope = t("laatste 12 weken"); }
      else if (P === "Months") { van = new Date(vandaag.getFullYear(), vandaag.getMonth() - 11, 1); scope = t("laatste 12 maanden"); }
      else if (P === "Quarters") { van = new Date(vandaag.getFullYear(), Math.floor(vandaag.getMonth() / 3) * 3 - 9, 1); scope = t("laatste 4 kwartalen"); }
      else { van = new Date(vandaag.getFullYear(), 0, 1); scope = t("dit jaar"); }
      const inScope = dagen.filter((x) => x.d >= van), tot = som(inScope), beste = inScope.reduce((p, q) => (q.v > p.v ? q : p), { v: 0, d: null });
      const pk = this._hass.states[(this._hass.states["sensor.batterijplan_meerwaarde_periode_2"] ? "sensor.batterijplan_meerwaarde_periode_2" : "sensor.batterijplan_meerwaarde_periode")] || {};
      const live = Number(a.eur_live) || 0, schaduw = Number(a.eur_schaduw) || 0, totaal = Math.abs(live) + Math.abs(schaduw);
      const bx = (l, w, kl) => "<div class='bx'><div class='l'>" + esc(l) + "</div><div class='w'" + (kl ? " style='color:" + kl + "'" : "") + ">" + w + "</div></div>";
      const totalen = "<div class='tot'><div class='k'>" + esc(t("Totalen") + " · " + scope + (sinds ? " · " + t("geteld sinds") + " " + sinds.toLocaleDateString(loc) : "")) + "</div><div class='bxs'>" +
        bx(t("Opgeleverd"), eurK(tot)) + bx(t("Gemiddeld per dag"), eurK(inScope.length ? tot / inScope.length : 0)) +
        bx(t("Beste dag"), beste.d ? eurK(beste.v) + "<div class='vt'>" + esc((DG[beste.d.getDay()] || "") + " " + beste.d.getDate() + " " + MN[beste.d.getMonth()]) + "</div>" : "–") +
        ((this._hass.states["switch.batterijplan_live"] || {}).state === "on" ? "" : bx(t("Schaduw (zou opleveren)"), eurK(schaduw), "var(--secondary-text-color)")) +  // schaduw alleen tonen als Live uit staat
        
        bx(t("Dit contractjaar"), pk.state && !["unknown", "unavailable"].includes(pk.state) ? eurK(Number(pk.state) || 0) + (pk.attributes && pk.attributes.periode_start ? "<div class='vt'>" + esc(t("sinds") + " " + String(pk.attributes.periode_start).split("-").reverse().join("-")) + "</div>" : "") : "–") + "</div>" +
        ((this._hass.states["switch.batterijplan_live"] || {}).state === "on" ? "" : "<div class='lb'><i style='width:" + (totaal ? Math.abs(live) / totaal * 100 : 0) + "%;background:var(--bp-groen,#66bb6a)'></i><i style='flex:1;background:#94a3b8'></i></div>") +
        "<div class='vt'>" + esc(((this._hass.states["switch.batterijplan_live"] || {}).state === "on" ? "" : t("Balk: groen = sturen, grijs = schaduw (totaal sinds de start).") + " ") + t("Kwartieren ontladen / vastgehouden / teruggeleverd:") + " " + (a.kwartieren_ontladen || 0) + " / " + (a.kwartieren_vastgehouden || 0) + " / " + (a.kwartieren_teruggeleverd || 0)) + "</div></div>";
      const voet = "<div class='vt' style='margin-top:8px'>" + esc(t("▲ meer opgeleverd dan de periode ervoor · ▼ minder · = ongeveer gelijk. Balk: opbrengst vergeleken met de beste getoonde periode.")) + "</div>";
      const exp = "<div class='exp'><button data-csv='1'>" + esc(t("Exporteren naar spreadsheet (CSV)")) + "</button><span class='vt' data-csvmsg='1'>" + esc(this._csvMsg || t("Eén regel per dag, sinds de start. Wordt gedownload naar dit apparaat.")) + "</span></div>";
      this._body.innerHTML = css + kop + totalen + raster + voet + exp;
      this._wireP();
    }
    _wireP() {
      this._body.querySelectorAll("[data-per]").forEach((b) => b.addEventListener("click", () => { this._P = b.dataset.per; try { localStorage.setItem("batterijplan-pro2-opbrengst-periode", this._P); } catch (e) {} this._teken(); }));
      const c = this._body.querySelector("[data-csv]");
      if (c) c.addEventListener("click", () => {
        const sep = LANG === "en" ? "," : ";", dec = (v) => (LANG === "en" ? v.toFixed(4) : v.toFixed(4).replace(".", ",")), p = (n) => String(n).padStart(2, "0");
        const rijen = (this._dagen || []).slice().sort((x, y) => x.d - y.d).map((x) => x.d.getFullYear() + "-" + p(x.d.getMonth() + 1) + "-" + p(x.d.getDate()) + sep + dec(x.v));
        const tekst = "\ufeff" + [t("datum") + sep + t("opgeleverd (EUR)")].concat(rijen).join("\r\n");
        const url = URL.createObjectURL(new Blob([tekst], { type: "text/csv;charset=utf-8" })), el = document.createElement("a"); el.href = url; el.download = "batterijplan-pro2-opbrengst-per-dag.csv"; document.body.appendChild(el); el.click(); el.remove(); setTimeout(() => URL.revokeObjectURL(url), 2000);
        this._csvMsg = "✓ " + t("Gedownload:") + " batterijplan-pro2-opbrengst-per-dag.csv (" + rijen.length + " " + t("dagen") + ")"; this._teken();
      });
    }
  }

  // ---------- custom:batterijplan-pro2-velden — own input fields in the house style (own element name) ----------
  // Rows: entity (number = slider or - value + pill, select = chips, switch = toggle, text = edit on the line, date) and "section".
  // Optional "tabs: [{naam, rows}]" for setting levels; "info" on the card or on a row opens a "Hoe lees je dit?" window.
  const VCSS =
    ".gr{opacity:.45;pointer-events:none;filter:grayscale(.6)}.gr .grr{font-size:12px;color:var(--muted);padding:0 0 8px;font-style:italic}" +
    ":host{display:block;--line:var(--divider-color,#30333c);--muted:var(--secondary-text-color,#9aa0aa);--card2:var(--secondary-background-color,#262932)}" +
    "ha-card{padding:16px 18px 8px;container-type:inline-size}" +
    ".title{font-size:20px;font-weight:700;color:var(--primary-text-color);display:flex;align-items:center;gap:8px;margin-bottom:6px}.title ha-icon{--mdc-icon-size:24px}" +
    ".i{--mdc-icon-size:20px;color:var(--bp-info,#8ab4f8);cursor:pointer}.title .i{margin-left:auto}" +
    ".tabs{display:grid;grid-auto-flow:column;grid-auto-columns:1fr;background:var(--card2);border-radius:12px;padding:4px;gap:4px;margin:6px 0 4px}" +
    ".tab{font:inherit;font-size:14px;border:0;border-radius:9px;background:none;color:var(--muted);padding:8px 6px;cursor:pointer}" +
    ".tab.on{background:var(--primary-color);color:var(--text-primary-color,#fff);font-weight:600}" +
    ".tabsub{font-size:12px;color:var(--muted);margin:2px 2px 0}" +
    ".f{display:grid;grid-template-columns:minmax(110px,1fr) minmax(0,auto);gap:6px 16px;align-items:center;padding:12px 0;border-top:1px solid var(--line)}" +
    ".rows>.f:first-child,.sec+.f{border-top:0}" +
    ".sec{font-size:15px;font-weight:500;margin:14px 0 2px;padding-top:12px;border-top:2px solid var(--line)}.rows>.sec:first-child{border-top:0;margin-top:4px;padding-top:0}" +
    ".nm{font-size:14px;line-height:1.3;display:flex;align-items:flex-start;gap:6px}.nm small{display:block;color:var(--muted);font-size:12px}.nm .i{--mdc-icon-size:17px;flex:none;margin-top:1px}" +
    ".f.wide{grid-template-columns:minmax(0,1fr)}.f.na{opacity:.45}" +
    ".stp{display:inline-flex;align-items:center;border:1.5px solid var(--line);border-radius:999px;background:var(--card2);height:36px;justify-self:end}" +
    ".stp button{width:36px;height:36px;border:0;background:none;color:var(--primary-text-color);font-size:19px;cursor:pointer;border-radius:50%}" +
    ".stp button:hover{background:color-mix(in srgb,var(--c) 25%,transparent)}" +
    ".stp b{min-width:64px;text-align:center;font-size:15px;font-weight:600;font-variant-numeric:tabular-nums;white-space:nowrap;cursor:text}" +
    ".stp input{width:96px;font:inherit;font-size:15px;font-weight:600;text-align:center;border:0;background:none;color:var(--primary-text-color);outline:none}" +
    ".sl{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:12px;align-items:center}" +
    ".sl output{font-size:15px;font-weight:600;min-width:74px;text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}" +
    ".sl input{-webkit-appearance:none;appearance:none;width:100%;height:10px;border-radius:999px;margin:0;cursor:pointer;background:linear-gradient(90deg,var(--c) 0 var(--v),var(--card2) var(--v) 100%);border:1px solid var(--line)}" +
    ".sl input::-webkit-slider-thumb{-webkit-appearance:none;width:22px;height:22px;border-radius:50%;background:#fff;border:3px solid var(--c);box-shadow:0 1px 4px rgba(0,0,0,.4)}" +
    ".sl input::-moz-range-thumb{width:18px;height:18px;border-radius:50%;background:#fff;border:3px solid var(--c)}" +
    ".tg{width:48px;height:28px;border-radius:999px;border:0;background:var(--card2);box-shadow:inset 0 0 0 1.5px var(--line);position:relative;cursor:pointer;justify-self:end}" +
    ".tg::after{content:'';position:absolute;top:4px;left:4px;width:20px;height:20px;border-radius:50%;background:var(--muted);transition:left .15s,background .15s}" +
    ".tg.on{background:var(--c);box-shadow:none}.tg.on::after{left:24px;background:#fff}" +
    ".chips{display:flex;gap:6px;flex-wrap:wrap;justify-content:flex-end}" +
    ".chip{font:inherit;font-size:13px;border-radius:999px;border:1.5px solid var(--line);background:none;color:var(--primary-text-color);padding:6px 12px;cursor:pointer}" +
    ".chip.on{border-color:var(--c);background:color-mix(in srgb,var(--c) 25%,transparent);font-weight:600}" +
    ".knoppen{display:flex;gap:8px;flex-wrap:wrap}" +
    ".btn{font:inherit;font-size:13px;border-radius:999px;border:1.5px solid var(--primary-color);background:none;color:var(--primary-text-color);padding:7px 16px;cursor:pointer}" +
    ".btn:hover{background:color-mix(in srgb,var(--primary-color) 22%,transparent)}.btn.zeker{border-color:var(--bp-oranje,#ff9800);background:rgba(255,152,0,.18)}" +
    ".val{font-size:14px;font-weight:600;text-align:right;min-width:0;overflow-wrap:anywhere}.val small{display:block;color:var(--muted);font-weight:400;font-size:12px}" +
    ".bk{font-size:12px;color:var(--muted);padding:2px 0 10px}" +
    ".txt{font:inherit;font-size:14px;font-weight:600;border-radius:10px;border:1.5px solid var(--line);background:var(--card2);color:var(--primary-text-color);padding:7px 12px;cursor:pointer;text-align:left;max-width:100%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}" +
    ".txt.empty{color:var(--muted);font-weight:400;font-style:italic}" +
    ".ed{display:flex;gap:8px;align-items:center}" +
    ".ed input{font:inherit;font-size:14px;flex:1;min-width:0;border-radius:10px;border:1.5px solid var(--c);background:var(--card2);color:var(--primary-text-color);padding:7px 12px;outline:none}" +
    ".date{font:inherit;font-size:14px;font-weight:600;border-radius:10px;border:1.5px solid var(--line);background:var(--card2);color:var(--primary-text-color);padding:6px 10px;color-scheme:dark;justify-self:end}" +
    ".f.wide .txt,.f.wide .ed{width:100%}" +
    ".kies{display:grid;gap:4px;margin-top:8px;max-height:260px;overflow:auto}.kies .hulp{font-size:12px;color:var(--muted);margin:2px 2px 4px}" +
    ".opt{font:inherit;text-align:left;display:grid;grid-template-columns:minmax(0,1fr) auto;gap:2px 12px;align-items:center;border:1.5px solid var(--line);border-radius:10px;background:none;color:var(--primary-text-color);padding:7px 12px;cursor:pointer}" +
    ".opt:hover{border-color:var(--c);background:color-mix(in srgb,var(--c) 15%,transparent)}.opt.top{border-color:color-mix(in srgb,var(--c) 60%,var(--line))}.opt b{font-size:14px;font-weight:600;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}" +
    ".opt small{grid-column:1;color:var(--muted);font-size:12px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.opt span{grid-row:1/3;grid-column:2;font-size:13px;font-weight:600;font-variant-numeric:tabular-nums}" +
    "@container (max-width:460px){.f.tx{grid-template-columns:minmax(0,1fr)}}" +
    ".ui-scherm{position:fixed;inset:0;z-index:1000;background:rgba(0,0,0,.55);display:flex;align-items:center;justify-content:center;padding:16px}" +
    ".ui-paneel{width:100%;max-width:560px;max-height:85vh;overflow:auto;border-radius:12px;background:var(--card-background-color);border:1px solid var(--divider-color);box-shadow:0 8px 30px rgba(0,0,0,.5);padding:14px 16px;font-size:13px;line-height:1.55;color:var(--primary-text-color)}" +
    ".ui-kop{display:flex;align-items:center;gap:10px;margin-bottom:10px}.ui-kop b{font-size:15px}.terug{cursor:pointer;color:var(--primary-color);font-size:13px;padding:2px 10px;border:1px solid var(--divider-color);border-radius:14px;user-select:none}" +
    ".ui-paneel p{margin:0 0 8px}.ui-paneel p:last-child,.ui-paneel ul:last-child{margin-bottom:0}.ui-paneel ul{margin:0 0 8px;padding-left:18px}" +
  ".btn.danger{border-color:#ef5350}.btn.danger:hover{background:color-mix(in srgb,#ef5350 18%,transparent)}.btn.dim{opacity:.45}.btn[disabled]{cursor:default}" +
  ".ask{border:1.5px solid #ef5350;border-radius:12px;background:color-mix(in srgb,#ef5350 14%,transparent);padding:14px 16px;margin:4px 0 10px;display:grid;gap:10px;font-size:14px;line-height:1.45}" +
  ".ask.neutraal{border-color:var(--primary-color);background:color-mix(in srgb,var(--primary-color) 12%,transparent)}.ask p{margin:0}.ask .f{border-top:0;padding:0}.ask .okline{color:var(--bp-groen,#66bb6a)}" +
  ".askbtns{display:flex;gap:10px;justify-content:flex-end;flex-wrap:wrap}.btn.yes{background:#ef5350;border-color:#ef5350;color:#fff;font-weight:600}.btn.yes[disabled]{opacity:.45}" +
  ".btn.ok{background:var(--primary-color);color:var(--text-primary-color,#fff);font-weight:600}.tg.rood.on{background:#ef5350}";
  // info text: blank line = new paragraph, "- " lines = list, **bold**
  const infoHtml = (text) => String(t(text)).split(/\n\s*\n/).map((blk) => {
    const e = (s) => esc(s).replace(/\*\*(.+?)\*\*/g, "<b>$1</b>"), lines = blk.split("\n");
    return lines.every((l) => l.startsWith("- ")) ? "<ul>" + lines.map((l) => "<li>" + e(l.slice(2)) + "</li>").join("") + "</ul>" : "<p>" + e(blk) + "</p>";
  }).join("");

  class BpVelden {
    _uitleg(text) {
      zetTaal(this._hass, this._config);
      const scherm = document.createElement("div"); scherm.className = "ui-scherm";
      scherm.innerHTML = "<div class='ui-paneel'><div class='ui-kop'><span class='terug'>‹ " + esc(t("Terug")) + "</span><b>" + esc(t("Hoe lees je dit?")) + "</b></div>" + infoHtml(text) + "</div>";
      const dicht = (e) => { if (e && e.type === "keydown") { if (e.key !== "Escape") return; e.stopPropagation(); } scherm.remove(); this._uiDicht = null; document.removeEventListener("keydown", dicht, true); };
      scherm.addEventListener("click", (e) => { if (e.target === scherm || e.target.classList.contains("terug")) dicht(); });
      document.addEventListener("keydown", dicht, true);
      this.shadowRoot.appendChild(scherm); this._uiDicht = dicht;
    }
  }

  // ---------- custom:batterijplan-pro2-status — status with logo; every line has an (i) with "Hoe lees je dit?" ----------
  const ST_INFO = {
    // PRO: the explanations of the three rows (Mode, Learning use, Next quarter); the texts say nothing about the other card
    ems: "**Groen**: de EMS-koppeling werkt, alle gedeelde gegevens zijn in orde en er is minstens één andere SatScan-app gevonden.\n\n**Oranje**: de koppeling staat aan maar een gedeeld gegeven is geblokkeerd of ontbreekt, een waarde geeft een fout, of er is geen andere SatScan-app gevonden.\n\n**Rood**: de koppeling staat aan maar er wordt niets gedeeld door fouten.\n\n**Grijs**: de EMS-koppeling staat uit.\n\nDe details per gedeeld gegeven staan bij het (i)-pictogram.",
    nom: "Pro leert hoe strak hij het net op nul houdt.\n\n**Lerend**: Pro meet en stelt de vier regelwaarden bij in kleine stappen. Leren telt alleen tijdens Nul op de Meter of overschot.\n\n**Afgesteld**: de kwaliteit is al een tijd goed en de laatste stappen gaven geen winst meer. Pro doet nog af en toe een controlestap.\n\n**Opnieuw lerend**: de kwaliteit liep terug of de batterijen veranderden — Pro leert opnieuw.",
    leren: "Pro leert per uur van de dag hoeveel je huis gebruikt.\n\n**Aan het leren**: de eerste drie dagen, tot Pro van elk uur van de dag genoeg metingen heeft.\n\n**Grof geleerd**: vanaf drie dagen kent Pro je verbruik grof en kun je op Sturen zetten; na zeven dagen kent hij het goed.\n\n**Continu leren**: daarna leert Pro elk kwartier bij, zodat het profiel met je huis meebeweegt.\n\nBij de eerste start nam Pro eenmalig over wat de vorige versie al had geleerd (als die er is; die blijft ongewijzigd).\n\nDe **voorspelling** zegt hoe goed het geleerde verbruik het echte verbruik raakt:\n- wisselvallig: minder dan 55 %\n- redelijk: 55 tot 65 %\n- goed: 65 tot 75 %\n- zeer goed: 75 tot 85 %\n- uitstekend: 85 % of meer",
    kwartier: "Wat Pro voor het komende kwartier besluit:\n- **Laden**: de batterij wordt van het net geladen.\n- **Ontladen**: de batterij levert aan het huis.\n- **Vasthouden**: de lading wordt bewaard voor een duurder moment.\n- **Terugleveren**: de batterij levert aan het net.\n- **Zon**: alleen zon, de batterij doet niets of laadt met overschot.",
    auto: "Hier zie je of de auto aan de lader laadt en wat Pro dan met de batterijen doet.\n\n**laadt niet**: Pro rekent en stuurt zoals gewoonlijk.\n\n**laadt**: Pro merkt dat aan de aan/uit-sensor van de auto, de laadsessie van EV-Control Pro of het vermogen van de laadpaal (in die volgorde). Wat de batterijen dan doen hangt af van wie er voorgaat:\n- **voorrang thuisbatterij** of **voorrang auto en thuisbatterij (via EMS)**: Pro volgt het plan, ook terwijl de auto laadt.\n- **voorrang auto (via EMS)**: de auto gaat voor. De batterijen laden niet van het net, leveren niet terug en ontladen niet; zonoverschot gaat wel de batterij in.\n- **voorrang geen (via EMS)**: Pro volgt het plan, maar laadt de batterijen niet van het net.\n- **eigen regel**: er is geen EMS of geen bruikbaar antwoord. Pro past dan zijn eigen regel toe: de auto laadt, dus staan de batterijen stil (niet laden van het net, niet terugleveren, niet ontladen; zonoverschot gaat wel de batterij in).\n\nPro stuurt de batterijen altijd zelf; dit zegt alleen wat hij nu doet. In de stand Schaduw laat Pro alleen zien wat hij zou doen. Is er geen auto of laadpaal gevonden, of staat de regel Auto laadt uit, dan is deze rij er niet.",
  };
  // PRO: the row Auto : shows whether the car charges and what Pro does with the batteries then; only reads sensor.batterijplan_pro_uitvoering (auto, voorrang)
  Object.assign(I18N.en, {"Auto": "Car", "laadt": "charging", "laadt niet": "not charging", "onbekend": "unknown", "voorrang": "priority", "auto": "car", "thuisbatterij": "home battery", "auto en thuisbatterij": "car and home battery", "geen": "none", "via EMS": "via EMS", "eigen regel": "own rule", "batterijen staan stil": "batteries stand still", [ST_INFO.auto]: "Here you see whether the car is charging at the charger and what Pro then does with the batteries.\n\n**not charging**: Pro calculates and controls as usual.\n\n**charging**: Pro notices this from the on/off sensor of the car, the charging session of EV-Control Pro or the power of the charger (in that order). What the batteries then do depends on who goes first:\n- **priority home battery** or **priority car and home battery (via EMS)**: Pro follows the plan, also while the car charges.\n- **priority car (via EMS)**: the car goes first. The batteries do not charge from the grid, do not feed in and do not discharge; solar surplus still goes into the battery.\n- **priority none (via EMS)**: Pro follows the plan, but does not charge the batteries from the grid.\n- **own rule**: there is no EMS or no usable answer. Pro then applies its own rule: the car charges, so the batteries stand still (no charging from the grid, no feeding in, no discharging; solar surplus still goes into the battery).\n\nPro always controls the batteries itself; this only says what he is doing now. In the Shadow mode Pro only shows what he would do. If no car or charger was found, or the rule Car charges is off, this row is not there."});
  Object.assign(I18N.de, {"Auto": "Auto", "laadt": "lädt", "laadt niet": "lädt nicht", "onbekend": "unbekannt", "voorrang": "Vorrang", "auto": "Auto", "thuisbatterij": "Heimbatterie", "auto en thuisbatterij": "Auto und Heimbatterie", "geen": "keiner", "via EMS": "über EMS", "eigen regel": "eigene Regel", "batterijen staan stil": "Batterien stehen still", [ST_INFO.auto]: "Hier siehst du, ob das Auto an der Ladestation lädt und was Pro dann mit den Batterien macht.\n\n**lädt nicht**: Pro rechnet und steuert wie gewohnt.\n\n**lädt**: Pro erkennt das am Ein/Aus-Sensor des Autos, an der Ladesitzung von EV-Control Pro oder an der Leistung der Ladestation (in dieser Reihenfolge). Was die Batterien dann tun, hängt davon ab, wer Vorrang hat:\n- **Vorrang Heimbatterie** oder **Vorrang Auto und Heimbatterie (über EMS)**: Pro folgt dem Plan, auch während das Auto lädt.\n- **Vorrang Auto (über EMS)**: das Auto hat Vorrang. Die Batterien laden nicht aus dem Netz, speisen nicht ein und entladen nicht; Solarüberschuss geht trotzdem in die Batterie.\n- **Vorrang keiner (über EMS)**: Pro folgt dem Plan, lädt die Batterien aber nicht aus dem Netz.\n- **eigene Regel**: es gibt kein EMS oder keine brauchbare Antwort. Pro wendet dann seine eigene Regel an: das Auto lädt, also stehen die Batterien still (kein Laden aus dem Netz, kein Einspeisen, kein Entladen; Solarüberschuss geht trotzdem in die Batterie).\n\nPro steuert die Batterien immer selbst; das sagt nur, was er gerade tut. Im Modus Schatten zeigt Pro nur, was er täte. Wurde kein Auto oder keine Ladestation gefunden, oder ist die Regel Auto lädt aus, gibt es diese Zeile nicht."});
  // PRO: texts of the Earnings window
  Object.assign(I18N.en, {"Elk kwartier berekent Pro het verschil met Nul op de Meter, inclusief btw.": "Every quarter Pro works out the difference with Zero Grid, including VAT.", "Energie die Pro meer in de batterij heeft dan Nul op de Meter telt mee tegen de laagste inkoopprijs van het plan, zodat een nacht bijladen niet als verlies telt.": "Energy that Pro holds in the battery beyond what Zero Grid holds counts at the lowest purchase price of the plan, so a night of charging does not count as a loss.", "kies Dagen, Weken, Maanden, Kwartalen of Jaar. Elk vakje is wat Pro in die periode opleverde bovenop Nul op de Meter. ▲ is meer dan de periode ervoor, ▼ minder, = ongeveer gelijk. De balk vergelijkt met de beste getoonde periode.": "choose Days, Weeks, Months, Quarters or Year. Each tile is what Pro earned in that period on top of Zero Grid. ▲ is more than the period before, ▼ less, = about the same. The bar compares with the best period shown.", "wat het had opgeleverd terwijl Pro niet stuurde (niet echt verdiend).": "what it would have earned while Pro was not steering (not really earned).", "wat het opleverde terwijl Pro echt stuurde.": "what it earned while Pro was really steering.", "Sturen": "Steer", "Het blijft een schatting; je energierekening is het echte bewijs.": "It stays an estimate; your energy bill is the real proof.", "geen verschil": "no difference", "Balk: groen = sturen, grijs = schaduw (totaal sinds de start).": "Bar: green = steering, grey = shadow (total since the start)."});
  Object.assign(I18N.de, {"Elk kwartier berekent Pro het verschil met Nul op de Meter, inclusief btw.": "Jede Viertelstunde berechnet Pro den Unterschied zu Null am Zähler, inklusive MwSt.", "Energie die Pro meer in de batterij heeft dan Nul op de Meter telt mee tegen de laagste inkoopprijs van het plan, zodat een nacht bijladen niet als verlies telt.": "Energie, die Pro mehr in der Batterie hat als Null am Zähler, zählt zum niedrigsten Einkaufspreis des Plans, damit eine Nacht Nachladen nicht als Verlust zählt.", "kies Dagen, Weken, Maanden, Kwartalen of Jaar. Elk vakje is wat Pro in die periode opleverde bovenop Nul op de Meter. ▲ is meer dan de periode ervoor, ▼ minder, = ongeveer gelijk. De balk vergelijkt met de beste getoonde periode.": "wähle Tage, Wochen, Monate, Quartale oder Jahr. Jedes Feld ist das, was Pro in dieser Periode zusätzlich zu Null am Zähler erbrachte. ▲ ist mehr als die Periode davor, ▼ weniger, = ungefähr gleich. Der Balken vergleicht mit der besten gezeigten Periode.", "wat het had opgeleverd terwijl Pro niet stuurde (niet echt verdiend).": "was es erbracht hätte, während Pro nicht steuerte (nicht wirklich verdient).", "wat het opleverde terwijl Pro echt stuurde.": "was es erbrachte, während Pro wirklich steuerte.", "Sturen": "Steuern", "Het blijft een schatting; je energierekening is het echte bewijs.": "Es bleibt eine Schätzung; deine Energierechnung ist der echte Beweis.", "geen verschil": "kein Unterschied", "Balk: groen = sturen, grijs = schaduw (totaal sinds de start).": "Balken: grün = steuern, grau = Schatten (Gesamt seit dem Start)."});
  const VOORSPELLING_KLEUR = { uitstekend: "#1b5e20", "zeer goed": "#2e7d32", goed: "#43a047", redelijk: "#9ccc65" };
  const REGELS = [["laden", "laden"], ["ontladen", "ontladen"], ["vasthouden", "vasthouden"], ["terugleveren", "terugleveren"]]; // PRO: the four rules of the plan (the other rules of Pro are in the settings)
  // PRO: translations of the Pro texts (Dutch is the source; the key is the Dutch text)
  Object.assign(I18N.en, {"Haalt Pro meer uit de batterij dan Nul op de Meter?": "Does Pro get more out of the battery than Zero Grid?", "sturen": "steer", "schaduw": "shadow", "Pro stuurt de batterijen": "Pro controls the batteries", "rekent mee, stuurt niet": "calculates along, controls nothing", "aan het leren": "learning", "continu leren": "learning continuously", "Komend kwartier": "Next quarter", "Verbruik leren": "Learning use", "EMS-koppeling": "EMS coupling", "Nul op de Meter": "Zero Grid", "Lerend": "Learning", "Afgesteld": "Tuned", "Opnieuw lerend": "Re-learning", "uit": "off", "dag": "day", "van": "of", "voorspelling": "forecast", "van 24 uren al gezien": "of 24 hours seen", "nog geen plan": "no plan yet", "Laden": "Charge", "Ontladen": "Discharge", "Vasthouden": "Hold", "Terugleveren": "Feed in", "Zon": "Solar", [ST_INFO.ems]: "**Green**: the EMS coupling works, all shared data is fine and at least one other SatScan app is found.\n\n**Orange**: the coupling is on but a shared datum is blocked or missing, a value gives an error, or no other SatScan app is found.\n\n**Red**: the coupling is on but nothing is shared due to errors.\n\n**Grey**: the EMS coupling is off.\n\nThe details per shared datum are at the (i) icon.", [ST_INFO.nom]: "Pro learns how tightly it holds the grid at zero.\n\n**Learning**: Pro measures and adjusts the four regulation values in small steps. Learning only counts during Zero Grid or surplus.\n\n**Tuned**: the quality has been good for a while and the last steps no longer improved. Pro still runs a check step now and then.\n\n**Re-learning**: the quality dropped back or the batteries changed — Pro learns again.", "Pro leert per uur van de dag hoeveel je huis gebruikt.\n\n**Aan het leren**: de eerste drie dagen, tot Pro van elk uur van de dag genoeg metingen heeft.\n\n**Grof geleerd**: vanaf drie dagen kent Pro je verbruik grof en kun je op Sturen zetten; na zeven dagen kent hij het goed.\n\n**Continu leren**: daarna leert Pro elk kwartier bij, zodat het profiel met je huis meebeweegt.\n\nBij de eerste start nam Pro eenmalig over wat de vorige versie al had geleerd (als die er is; die blijft ongewijzigd).\n\nDe **voorspelling** zegt hoe goed het geleerde verbruik het echte verbruik raakt:\n- wisselvallig: minder dan 55 %\n- redelijk: 55 tot 65 %\n- goed: 65 tot 75 %\n- zeer goed: 75 tot 85 %\n- uitstekend: 85 % of meer": "Pro learns per hour of the day how much your house uses.\n\n**Learning**: the first three days, until Pro has enough measurements for every hour of the day.\n\n**Roughly learned**: from three days Pro knows your use roughly and you can switch to Steer; after seven days it knows it well.\n\n**Learning continuously**: after that Pro keeps learning every quarter, so the profile moves along with your house.\n\nAt the first start Pro took over once what the previous version had already learned (if there is one; it stays untouched).\n\nThe **forecast** says how well the learned use matches the real use:\n- variable: less than 55 %\n- fair: 55 to 65 %\n- good: 65 to 75 %\n- very good: 75 to 85 %\n- excellent: 85 % or more", "Wat Pro voor het komende kwartier besluit:\n- **Laden**: de batterij wordt van het net geladen.\n- **Ontladen**: de batterij levert aan het huis.\n- **Vasthouden**: de lading wordt bewaard voor een duurder moment.\n- **Terugleveren**: de batterij levert aan het net.\n- **Zon**: alleen zon, de batterij doet niets of laadt met overschot.": "What Pro decides for the next quarter:\n- **Charge**: the battery is charged from the grid.\n- **Discharge**: the battery supplies the house.\n- **Hold**: the charge is kept for a more expensive moment.\n- **Feed in**: the battery supplies the grid.\n- **Solar**: only solar, the battery does nothing or charges with surplus."});
  Object.assign(I18N.de, {"Haalt Pro meer uit de batterij dan Nul op de Meter?": "Holt Pro mehr aus der Batterie als Null am Zähler?", "sturen": "steuern", "schaduw": "schatten", "Pro stuurt de batterijen": "Pro steuert die Batterien", "rekent mee, stuurt niet": "rechnet mit, steuert nichts", "aan het leren": "lernt noch", "continu leren": "lernt laufend", "Komend kwartier": "Nächste Viertelstunde", "Verbruik leren": "Verbrauch lernen", "EMS-koppeling": "EMS-Verbindung", "Nul op de Meter": "Null am Zähler", "Lerend": "Lernend", "Afgesteld": "Eingestellt", "Opnieuw lerend": "Neu lernend", "uit": "aus", "dag": "Tag", "van": "von", "voorspelling": "Prognose", "van 24 uren al gezien": "von 24 Stunden gesehen", "nog geen plan": "noch kein Plan", "Laden": "Laden", "Ontladen": "Entladen", "Vasthouden": "Halten", "Terugleveren": "Einspeisen", "Zon": "Sonne", [ST_INFO.ems]: "**Grün**: die EMS-Verbindung funktioniert, alle geteilten Daten sind in Ordnung und mindestens eine andere SatScan-App wurde gefunden.\n\n**Orange**: die Verbindung ist an, aber ein geteiltes Datum ist blockiert oder fehlt, ein Wert meldet einen Fehler, oder es wurde keine andere SatScan-App gefunden.\n\n**Rot**: die Verbindung ist an, aber nichts wird geteilt wegen Fehlern.\n\n**Grau**: die EMS-Verbindung ist aus.\n\nDie Details pro geteiltem Datum stehen beim (i)-Symbol.", [ST_INFO.nom]: "Pro lernt, wie eng er das Netz auf Null hält.\n\n**Lernend**: Pro misst und stellt die vier Regelwerte in kleinen Schritten ein. Lernen zählt nur während Null am Zähler oder Überschuss.\n\n**Eingestellt**: die Qualität ist schon eine Weile gut und die letzten Schritte brachten keine Verbesserung mehr. Pro macht trotzdem ab und zu einen Kontrollschritt.\n\n**Neu lernend**: die Qualität sank zurück oder die Batterien änderten sich — Pro lernt erneut.", "Pro leert per uur van de dag hoeveel je huis gebruikt.\n\n**Aan het leren**: de eerste drie dagen, tot Pro van elk uur van de dag genoeg metingen heeft.\n\n**Grof geleerd**: vanaf drie dagen kent Pro je verbruik grof en kun je op Sturen zetten; na zeven dagen kent hij het goed.\n\n**Continu leren**: daarna leert Pro elk kwartier bij, zodat het profiel met je huis meebeweegt.\n\nBij de eerste start nam Pro eenmalig over wat de vorige versie al had geleerd (als die er is; die blijft ongewijzigd).\n\nDe **voorspelling** zegt hoe goed het geleerde verbruik het echte verbruik raakt:\n- wisselvallig: minder dan 55 %\n- redelijk: 55 tot 65 %\n- goed: 65 tot 75 %\n- zeer goed: 75 tot 85 %\n- uitstekend: 85 % of meer": "Pro lernt je Stunde des Tages, wie viel dein Haus verbraucht.\n\n**Lernt noch**: die ersten drei Tage, bis Pro für jede Stunde des Tages genug Messungen hat.\n\n**Grob gelernt**: ab drei Tagen kennt Pro deinen Verbrauch grob und du kannst auf Steuern schalten; nach sieben Tagen kennt er ihn gut.\n\n**Lernt laufend**: danach lernt Pro jede Viertelstunde weiter, damit das Profil mit deinem Haus mitgeht.\n\nBeim ersten Start übernahm Pro einmalig, was die Vorversion schon gelernt hatte (falls vorhanden; sie bleibt unverändert).\n\nDie **Prognose** sagt, wie gut der gelernte Verbrauch den echten trifft:\n- schwankend: unter 55 %\n- ordentlich: 55 bis 65 %\n- gut: 65 bis 75 %\n- sehr gut: 75 bis 85 %\n- ausgezeichnet: 85 % oder mehr", "Wat Pro voor het komende kwartier besluit:\n- **Laden**: de batterij wordt van het net geladen.\n- **Ontladen**: de batterij levert aan het huis.\n- **Vasthouden**: de lading wordt bewaard voor een duurder moment.\n- **Terugleveren**: de batterij levert aan het net.\n- **Zon**: alleen zon, de batterij doet niets of laadt met overschot.": "Was Pro für die nächste Viertelstunde entscheidet:\n- **Laden**: die Batterie wird aus dem Netz geladen.\n- **Entladen**: die Batterie versorgt das Haus.\n- **Halten**: die Ladung wird für einen teureren Moment aufbewahrt.\n- **Einspeisen**: die Batterie speist ins Netz ein.\n- **Sonne**: nur Sonne, die Batterie tut nichts oder lädt mit Überschuss."});
  class BpStatus extends HTMLElement {
    setConfig(c) { this._config = Object.assign({ logo: BASE + "logo-pro-neon-ademend.webp?v=1" }, c || {}); this._sig = ""; if (this._hass) this._render(); }
    set hass(h) { h = window.proAdapt ? window.proAdapt(h) : h; /* PRO: the states and services of 2.x come from Pro (batterijplan-pro2-adapter.js) */
      this._pid = h.states["sensor.batterijplan_2"] ? "sensor.batterijplan_2" : "sensor.batterijplan";
      this._hass = h; zetTaal(h, this._config);
      const ids = ["switch.batterijplan_live", "sensor.batterijplan_verbruiksprofiel", "sensor.batterijplan_voorspelling", "sensor.batterijplan_advies_zon_na_goedkoop_laden", this._pid]
        .concat(REGELS.map((r) => "switch.batterijplan_regel_" + r[0]), ["text.batterijplan_pro_afwezig_van", "text.batterijplan_pro_afwezig_tot", "sensor.batterijplan_pro_fasebewaking"]);
      const pa = (h.states[this._pid] || {}).attributes || {};
      const sig = ids.map((id) => (h.states[id] || {}).state).join("|") + pa.actie + pa.nom_actie + pa.komend_kwartier + "|" + pa.versie + LANG + "|" + pa.contract + (pa.vast ? pa.vast.prijs_nu + "|" + pa.vast.dal_nu + "|" + pa.vast.strategie : "") + "|" + JSON.stringify([((h.states["sensor.batterijplan_pro_uitvoering"] || {}).attributes || {}).auto, ((h.states["sensor.batterijplan_pro_uitvoering"] || {}).attributes || {}).voorrang]) + "|" + JSON.stringify(((h.states["sensor.batterijplan_pro_bronnen"] || {}).attributes || {}).ems) + "|" + (h.states["sensor.batterijplan_pro_nom_leren"] || {}).state;
      if (sig !== this._sig) { this._sig = sig; this._render(); }
    }
    getCardSize() { return 5; }
    // PRO (punt 17): a row while away (or when it is planned), from the two dates of Pro
    _afwRij(S, ic) {
      const iso = /^\d{4}-\d{2}-\d{2}$/, v = (k) => String((S["text.batterijplan_pro_" + k] || {}).state || ""), van = v("afwezig_van"), tot = v("afwezig_tot"), n = new Date();
      const nu = n.getFullYear() + "-" + String(n.getMonth() + 1).padStart(2, "0") + "-" + String(n.getDate()).padStart(2, "0");
      if (!iso.test(van) || (iso.test(tot) && (tot < nu || tot < van))) return "";
      const W = { nl: ["Afwezig", "tot", "vanaf", "leren staat stil"], en: ["Away", "until", "from", "learning paused"], de: ["Abwesend", "bis", "ab", "Lernen pausiert"] }[LANG] || ["Afwezig", "tot", "vanaf", "leren staat stil"];
      const d = (x) => x.slice(8) + "-" + x.slice(5, 7), weg = van <= nu;
      const tx = [weg ? "" : W[2] + " " + d(van), iso.test(tot) ? W[1] + " " + d(tot) : ""].filter(Boolean).join(" ");
      return "<div class='r afw'>" + ic("kalender-klok") + "<span class='n'>" + W[0] + "</span><span class='w'><b>" + esc(tx) + "</b>" + (weg ? (tx ? " · " : "") + esc(W[3]) : "") + "</span><span></span></div>";
    }
    disconnectedCallback() { if (this._uiDicht) this._uiDicht(); }
    getGridOptions() { return { columns: "full", rows: "auto" }; }
    _render() {
      if (!this._hass) return;
      zetTaal(this._hass, this._config);
      if (!this.shadowRoot) (window.batterijplanproBewaarRoot || function (r) { return r; })(this.attachShadow({ mode: "open" })) /* PRO: a redraw only changes what changed (phone) */;
      const S = this._hass.states, st = (id) => (S[id] || {}).state, at = (id) => (S[id] || {}).attributes || {};
      const live = st("switch.batterijplan_live") === "on", p = "sensor.batterijplan_verbruiksprofiel", prima = st(p) === "prima", grof = st(p) === "grof";
      const nn = arr(at(p).n), dag = Math.min(Math.floor(nn.reduce((a, b) => a + (Number(b) || 0), 0) / 96) + 1, grof ? 7 : 3);
      const gezien = arr(at(p).uur).filter((x) => typeof x === "number").length;
      const vo = st("sensor.batterijplan_voorspelling") || "", vk = VOORSPELLING_KLEUR[vo];
      const vtxt = vk ? "<b style='color:" + vk + "'>" + esc(t(vo)) + "</b>" : esc(t(vo));
      // PRO: rows — EMS-koppeling, Verbruik leren, Nul op de Meter, Komend kwartier, Auto
      const ic = (n) => "<img src='" + BASE + n + ".png?v=1' alt=''>";
      const pa = at(this._pid), versie = pa.versie;
      const leren = prima ? "<b>" + esc(t("continu leren")) + "</b> · " + esc(t("voorspelling")) + " " + vtxt
        : "<b>" + esc(t(grof ? "grof geleerd" : "aan het leren")) + "</b> · " + esc(t("dag")) + " " + dag + " " + esc(t("van")) + " " + (grof ? 7 : 3) + " · " + esc(t("voorspelling")) + " " + vtxt +
          (gezien >= 24 ? "" : " · " + gezien + " " + esc(t("van 24 uren al gezien")));
      // EMS-koppeling: four colours from the backend
      const emsData = (at("sensor.batterijplan_pro_bronnen").ems || {}).ems_status || {};
      const emsKleur = emsData.kleur || "grijs";
      const emsHex = /^(#[0-9a-fA-F]{3,8}|var\(--[a-z0-9-]+\))$/.test(String(emsData.hex || "")) ? emsData.hex : "var(--secondary-text-color)";  /* PRO: only a colour reaches the style (29-11-2026) */
      const emsTekst = ((emsData.tekst || {})[LANG]) || ((emsData.tekst || {}).nl) || esc(t("uit"));
      const emsDetail = ((emsData.detail || {})[LANG]) || ((emsData.detail || {}).nl) || "";
      const emsIc = emsKleur === "groen" ? "vinkje-cirkel" : emsKleur === "grijs" ? "spook" : "zandloper";
      const emsW = "<b style='color:" + emsHex + "'>" + esc(emsTekst) + "</b>";
      // Nul op de Meter leren: state from the nom_leren sensor
      const nomS = S["sensor.batterijplan_pro_nom_leren"] || {}, nomA = nomS.attributes || {};
      const NOM_TEKST = { lerend: "Lerend", afgesteld: "Afgesteld", opnieuw_lerend: "Opnieuw lerend" };
      const nomToestand = nomA.toestand || "lerend";
      const nomLabel = NOM_TEKST[nomToestand] || nomToestand;
      const nomIc = nomToestand === "afgesteld" ? "vinkje-cirkel" : "zandloper";
      // PRO : the line comes from Pro ("Lerend · goed", "Afgesteld · uitstekend"), no percentages; only Afgesteld is green
      const nomRegel = String((nomA.nom_regel || {})[LANG] || (nomA.nom_regel || {}).nl || "");
      const nomDelen = nomRegel.split(" · ");
      const nomW = !nomRegel ? "<b>" + esc(t(nomLabel)) + "</b>"
        : nomToestand === "afgesteld" ? "<b style='color:" + VOORSPELLING_KLEUR["zeer goed"] + "'>" + esc(nomRegel) + "</b>"
        : "<b>" + esc(nomDelen[0]) + "</b>" + (nomDelen.length > 1 ? " · " + esc(nomDelen.slice(1).join(" · ")) : "");
      // next quarter: only the action of Pro
      const KORT = { L: "Laden", O: "Ontladen", H: "Vasthouden", V: "Terugleveren", Z: "Zon" };
      const kw = KORT[pa.actie] ? "<b>" + esc(t(KORT[pa.actie])) + "</b>" : esc(t("nog geen plan"));
      // PRO: row Auto (only when a car or charger was found and the rule Car charges is on): charging with power and what the batteries do (priority via EMS or own rule), or not charging
      const ua = at("sensor.batterijplan_pro_uitvoering"), av = ua.auto || {}, vr = ua.voorrang || {};
      let autoW = "";
      if (av.toestand === "aan" || av.actief === true) {
        const vrNaam = { auto: "auto", thuisbatterij: "thuisbatterij", beide: "auto en thuisbatterij", geen: "geen" }[vr.regel];
        autoW = "<b>" + esc(t("laadt")) + "</b>" + (typeof av.w === "number" && Number.isFinite(av.w) ? " · " + nl(av.w / 1000, 1) + " kW" : "") +
          " · " + (vrNaam ? esc(t("voorrang") + " " + t(vrNaam) + " (" + t("via EMS") + ")") : esc(t("batterijen staan stil") + " (" + t("eigen regel") + ")"));
      } else if (av.toestand === "uit") autoW = "<span style='color:var(--secondary-text-color)'>" + esc(t("laadt niet")) + "</span>";
      else if (av.toestand === "onbekend") autoW = "<span style='color:var(--secondary-text-color)'>" + esc(t("onbekend")) + "</span>";
      const rij = (icoon, naam, waarde, info) => "<div class='r'>" + icoon + "<span class='n'>" + naam + "</span><span class='w'>" + waarde + "</span>" +
        "<ha-icon class='i' data-info='" + info + "' icon='mdi:information-outline' title='" + esc(t("Hoe lees je dit?")) + "'></ha-icon></div>";
      // dynamic (i): EMS detail comes from the backend, not from ST_INFO
      this._emsDetail = emsDetail;
      this.shadowRoot.innerHTML = "<style>" + VCSS +
        /* PRO : the card is as wide as its longest line (the row on top, batterijplan-pro2-boven); the names and values share their columns */
        "ha-card{padding:16px 18px 10px;container-type:normal}.kop{display:flex;align-items:center;gap:12px}.kop img{height:64px;border-radius:12px}.kop .tt{font-size:20px;font-weight:700}.kop small{font-size:14px;font-weight:600;color:var(--secondary-text-color);margin-left:6px}" +
        ".vraag{font-weight:600;margin:10px 0 6px;font-size:14px}" +
        ".rijen{display:grid;grid-template-columns:24px max-content minmax(0,1fr) 20px;column-gap:10px}" +
        ".r{display:grid;grid-column:1/-1;grid-template-columns:24px minmax(90px,.8fr) minmax(0,1.6fr) 20px;grid-template-columns:subgrid;gap:10px;align-items:center;padding:9px 0;border-top:1px solid var(--line);font-size:14px}" +
        ".r img{height:22px}.r .n{color:var(--secondary-text-color)}.r .i{--mdc-icon-size:18px}" +
        "@media (max-width:600px){ha-card{padding:14px 12px 8px;container-type:normal}.rijen{column-gap:6px}.r{gap:6px}}</style>" +  /* a phone: less space around, so the value keeps more room */
        "<ha-card><div class='kop'><img class='logo' src='" + esc(this._config.logo) + "' alt='' title='" + esc(t("Seizoen")) + "'><span class='tt'>Batterijplan Pro" + (versie ? "<small>v" + esc(versie) + "</small>" : "") + "</span></div>" +
        "<div class='vraag'>" + esc(t("Haalt Pro meer uit de batterij dan Nul op de Meter?")) + "</div>" +
        "<div class='rijen'>" + rij(ic(emsIc), esc(t("EMS-koppeling")), emsW, "ems") +
        rij(ic(prima ? "vinkje-cirkel" : "zandloper"), esc(t("Verbruik leren")), leren, "leren") +
        rij(ic(nomIc), esc(t("Nul op de Meter")), nomW, "nom") +
        rij(ic("kalender-klok"), esc(t("Komend kwartier")), kw, "kwartier") +
        (autoW ? rij(ic("auto"), esc(t("Auto")), autoW, "auto") : "") + this._afwRij(S, ic) + (((S["sensor.batterijplan_pro_fasebewaking"] || {}).attributes || {}).ontlast || []).map((x) => "<div class='r fo'>" + ic("zandloper") + "<span class='n'>" + esc({ en: "Main fuse", de: "Hauptsicherung" }[LANG] || "Hoofdzekering") + "</span><span class='w'><b style='color:var(--bp-oranje,#ff9800)'>" + esc(x.tekst || "") + "</b></span><span></span></div>").join("") +
        "</div></ha-card>";
      this.shadowRoot.querySelectorAll("[data-info]").forEach((b) => b.addEventListener("click", () => {
        const key = b.dataset.info;
        // PRO : the paragraph "at the first start Pro took over once what 2.x had learned" shows only on the day of the first start and the day after (Pro decides: leren.overname_melding)
        const lerenTxt = () => { const le = ((this._hass.states["sensor.batterijplan_pro_plan"] || {}).attributes || {}).leren || {};
          return le.overname_melding === false ? String(t(ST_INFO.leren)).split(/\n\s*\n/).filter((blk) => !/vorige versie|previous version|Vorversion/.test(blk)).join("\n\n") : ST_INFO.leren; };
        const nomTxt = () => { const u = ((this._hass.states["sensor.batterijplan_pro_nom_leren"] || {}).attributes || {}).nom_uitleg || {}; return u[LANG] || u.nl || ST_INFO.nom; };
        // the row Auto names the coordination only when that app is installed and found
        const autoTxt = () => { const apps = (((this._hass.states["sensor.batterijplan_pro_bronnen"] || {}).attributes || {}).ems || {}).apps || [];
          if (apps.indexOf("satscan_hub") < 0) return ST_INFO.auto;
          const wie = { nl: ["Pro volgt het plan, ook terwijl", "EMS Command Pro laat de batterijen doorgaan. "], en: ["Pro follows the plan, also while", "EMS Command Pro lets the batteries carry on. "], de: ["Pro folgt dem Plan, auch während", "EMS Command Pro lässt die Batterien weitermachen. "] }[LANG] || null;
          return wie ? String(t(ST_INFO.auto)).replace(wie[0], wie[1] + wie[0]) : ST_INFO.auto; };
        BpVelden.prototype._uitleg.call(this, key === "ems" ? (this._emsDetail || ST_INFO.ems) : key === "leren" ? lerenTxt() : key === "nom" ? nomTxt() : key === "auto" ? autoTxt() : (ST_INFO[key] || ""));
      }));
      // klik op het logo: seizoensplaat groot (huisstijl)
      const lg = this.shadowRoot.querySelector("img.logo");
      if (lg) lg.addEventListener("click", () => {  // PRO (30-11-2026): the logo on top, the plate under it over the full width (smaller when the screen is too low for it)
        if (document.getElementById("batterijplanpro-logovenster")) return;
        const m = new Date().getMonth() + 1, s = [3, 4, 5].includes(m) ? "lente" : [6, 7, 8].includes(m) ? "zomer" : [9, 10, 11].includes(m) ? "herfst" : "winter";
        const ov = document.createElement("div");
        ov.id = "batterijplanpro-logovenster";
        ov.style.cssText = "position:fixed;inset:0;z-index:9999;background:rgba(0,0,0,.82);display:flex;flex-direction:column;align-items:center;justify-content:center;gap:16px;cursor:pointer;padding:16px;box-sizing:border-box";
        ov.innerHTML = "<img src='" + BASE + "logo-pro-neon.png' alt='' style='height:96px;max-height:22vh;border-radius:12px'>" +
          "<img src='" + BASE + "seizoen-" + s + ".webp?v=1' alt='' style='display:block;width:100%;max-width:min(1670px,calc((100vh - 160px) * 1.77));min-height:0;height:auto;border-radius:12px;box-shadow:0 0 40px rgba(6,182,212,.35)'>";
        const weg = () => { ov.remove(); document.removeEventListener("keydown", esc2); };
        const esc2 = (ev) => { if (ev.key === "Escape") weg(); };
        ov.addEventListener("click", weg); document.addEventListener("keydown", esc2);
        document.body.appendChild(ov);
      });
    }
  }

  // ---------- custom:batterijplan-pro2-boven — PRO : status card | briefing and plan on one row ----------
  // The status card is as wide as its longest line, so no line runs over; the briefing takes the rest and gets narrower. When it no longer fits next to it (under 460 px), they come
  // under each other, each over the full width. Only a screen narrower than a line itself (a phone) still breaks that line. No containment or transform here: the windows of both
  // cards are fixed over the whole screen.
  class BpBoven extends HTMLElement {
    setConfig(c) { this._config = c || {}; this._bouw(); }
    set hass(h) { this._hass = h; (this._kaarten || []).forEach((k) => { k.hass = h; }); }
    getCardSize() { return 8; }
    getGridOptions() { return { columns: "full", rows: "auto" }; }
    _bouw() {
      if (this.shadowRoot) return;
      const R = this.attachShadow({ mode: "open" }), taal = this._config.taal;
      R.innerHTML = "<style>:host{display:block}.boven{display:flex;flex-wrap:wrap;align-items:flex-start;gap:var(--ha-view-sections-row-gap,8px) var(--ha-view-sections-column-gap,32px)}" +
        ".links{flex:1 1 auto;width:max-content;max-width:100%}.rechts{flex:999 1 460px;min-width:0;max-width:100%}</style><div class='boven'><div class='links'></div><div class='rechts'></div></div>";
      this._kaarten = [];
      for (const [vak, tag, cfg] of [["links", "batterijplan-pro2-status", { taal }], ["rechts", "batterijplan-pro2-plan-card", { taal, weergave: "briefing" }]]) {
        customElements.whenDefined(tag).then(() => {  // the plan card comes from its own file, maybe a moment later
          const el = document.createElement(tag); el.setConfig(cfg); R.querySelector("." + vak).appendChild(el); this._kaarten.push(el);
          if (this._hass) el.hass = this._hass;
        });
      }
    }
  }

  customElements.define("batterijplan-pro2-status", BpStatus);
  customElements.define("batterijplan-pro2-opbrengst", BpOpbrengst);
  customElements.define("batterijplan-pro2-boven", BpBoven);
  window.customCards = window.customCards || [];
  window.customCards.push({ type: "batterijplan-pro2-opbrengst", name: "Batterijplan Pro - earnings" }, { type: "batterijplan-pro2-status", name: "Batterijplan Pro - status" });
})();
