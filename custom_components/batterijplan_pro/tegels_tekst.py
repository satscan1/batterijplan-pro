"""De Engelse en Duitse tekst van de tegels : dezelfde nieuwe opbouw als het Nederlandse scherm, in drie talen.

De tekst van de tegels staat in ``tegels.py`` in het Nederlands. Wat daar uit de vertaalbestanden (``translations/*.json``) en uit de tekst van ``dashboard.py`` komt (namen van instellingen,
tabbladen, onderdelen, uitleg) is al vertaald; dit bestand vertaalt de rest: wat alleen in ``tegels.py``, ``contractmodel.py`` en ``leveranciers.py`` staat. De sleutel is steeds de Nederlandse tekst
zoals die in de code staat. Woorden zijn die van de bestaande vertalingen (Teruglevering = feed-in = Einspeisung, Toeslag = add-on = Zuschlag, Nettarief = network tariff = Netzentgelt,
Meldingen = Notifications = Benachrichtigungen, Batterijen afwisselen = Alternate batteries = Batterien abwechseln, Nul op de Meter = Zero on the Meter = Null am Zähler).
Wat hier niet staat blijft zoals het is (de namen van leveranciers en de namen van de batterijen zijn dezelfde in elke taal); de test ``test_pro_tegels_talen.py`` controleert dat er geen Nederlandse
tegeltekst overblijft.
"""
from __future__ import annotations

# (Nederlands, Engels, Duits)
_REGELS: tuple[tuple[str, str, str], ...] = (
    ("Pro kan zijn gegevens delen met andere SatScan-apps (het EMS) en de capaciteit en de cycli van de batterijen daar lezen. Standaard staat dit uit: dan werkt Pro zoals altijd, zonder extra sensoren en zonder iets van andere apps te lezen. "
     "Vindt Pro een andere SatScan-app, dan vraagt hij of hij mag aansluiten; bij nee blijft het uit en vraagt hij het niet nog eens. Pro publiceert en leest alleen: er wordt niets mee aangestuurd.",
     "Pro can share its data with other SatScan apps (the EMS) and read the capacity and the cycles of the batteries there. This is off by default: Pro then works as it always did, without extra sensors and without reading anything from other apps. "
     "If Pro finds another SatScan app, it asks whether it may connect; with no it stays off and does not ask again. Pro only publishes and reads: nothing is controlled with it.",
     "Pro kann seine Daten mit anderen SatScan-Apps (dem EMS) teilen und dort die Kapazität und die Zyklen der Batterien lesen. Standardmäßig ist dies aus: Pro arbeitet dann wie immer, ohne zusätzliche Sensoren und ohne etwas aus anderen Apps zu lesen. "
     "Findet Pro eine andere SatScan-App, fragt es, ob es sich verbinden darf; bei Nein bleibt es aus und fragt nicht noch einmal. Pro veröffentlicht und liest nur: damit wird nichts gesteuert."),
    # ---- (23-11-2026) de tegel Laadpaal / auto in Basis
    ("Laadpaal / auto", "Charger / car", "Ladestation / Auto"),
    ("Rekening houden met de auto", "Take the car into account", "Das Auto berücksichtigen"),  # the plain name of the switch Auto laadt in the window Laadpaal / auto
    ("Heb je een laadpaal of een elektrische auto? Zet dit dan op ja: Pro houdt er dan rekening mee dat de batterij niet leegloopt in je auto zolang die laadt. Heb je geen auto, zet het dan op nee. "
     "Welke sensor de laadpaal meldt kies je onder Sensoren, de drempels (wanneer de auto \"laadt\") staan onder Expert, Auto laadt.",
     "Do you have a charger or an electric car? Then set this to yes: Pro makes sure the battery does not run empty into your car while it charges. No car? Set it to no. "
     "Which sensor the charger reports is chosen under Sensors, the thresholds (when the car \"charges\") are under Expert, Car charges.",
     "Hast du eine Ladestation oder ein Elektroauto? Dann stelle dies auf ja: Pro achtet darauf, dass sich die Batterie nicht in dein Auto leert, solange es lädt. Kein Auto? Stelle es auf nein. "
     "Welchen Sensor die Ladestation meldet, wählst du unter Sensoren, die Schwellen (wann das Auto \"lädt\") stehen unter Experte, Auto lädt."),
    # ---- namen van tegels, kopjes en korte namen op de tegel
    ("Instelscherm van Home Assistant", "Home Assistant settings screen", "Einstellungsseite von Home Assistant"),
    ("Sensoren en bronnen", "Sensors and sources", "Sensoren und Quellen"),
    ("Bronnen", "Sources", "Quellen"),
    ("Sensoren", "Sensors", "Sensoren"),
    ("Batterijen", "Batteries", "Batterien"),
    ("Batterij", "Battery", "Batterie"),
    ("Batterijprofielen", "Battery profiles", "Batterieprofile"),
    ("Meldingen", "Notifications", "Benachrichtigungen"),
    ("Aansluiten op EMS", "Connect to the EMS", "Mit dem EMS verbinden"),
    ("Batterij, regels en back-up", "Battery, rules and back-up", "Batterie, Regeln und Sicherung"),
    ("Batterijen afwisselen", "Alternate batteries", "Batterien abwechseln"),
    ("Contractmodel", "Contract model", "Vertragsmodell"),
    ("Experimenten", "Experiments", "Experimente"),
    ("Samen bruikbaar", "Usable together", "Zusammen nutzbar"),
    ("Netsensor", "Grid sensor", "Netzsensor"),
    ("Zonsensor", "Solar sensor", "Solarsensor"),
    ("Laadpaalsensor", "Charger sensor", "Ladestationssensor"),
    ("Warmtepompsensor", "Heat pump sensor", "Wärmepumpensensor"),
    ("Aan/uit-sensor", "On/off sensor", "Ein/Aus-Sensor"),
    ("Zonvoorspelling vandaag", "Solar forecast today", "Solarprognose heute"),
    ("Zonvoorspelling morgen", "Solar forecast tomorrow", "Solarprognose morgen"),
    ("Prijssensor", "Price sensor", "Preissensor"),
    ("Eigen netsensor", "Own grid sensor", "Eigener Netzsensor"),
    ("Eigen zonsensor", "Own solar sensor", "Eigener Solarsensor"),
    ("Eigen laadpaalsensor", "Own charger sensor", "Eigener Ladestationssensor"),
    ("Eigen sensor inkoopprijs", "Own sensor purchase price", "Eigener Sensor Bezugspreis"),
    ("Eigen sensor terugleverprijs", "Own sensor feed-in price", "Eigener Sensor Einspeisepreis"),
    ("Maandpiek-sensor", "Monthly peak sensor", "Monatsspitzen-Sensor"),
    ("Auto laadt via", "Car charges via", "Auto lädt über"),
    ("Contract", "Contract", "Vertrag"),
    ("Minimaal", "Minimum", "Minimum"),  # (21-11-2026) the short name on the tile Minimale reserve
    ("Rendement", "Efficiency", "Wirkungsgrad"),
    ("Prijsverschil", "Price difference", "Preisunterschied"),
    ("BTW", "VAT", "MwSt."),
    ("Btw", "VAT", "MwSt."),
    ("Opslag", "Mark-up", "Aufschlag"),
    ("Aan boven", "On above", "An über"),
    ("Uit onder", "Off below", "Aus unter"),
    ("Regeling", "Regulation", "Regelung"),
    ("Doel", "Target", "Ziel"),
    ("Uurgeschiedenis", "Hourly history", "Stundenhistorie"),
    ("Piek deze maand", "Peak this month", "Spitze diesen Monat"),
    ("Grens nu", "Limit now", "Grenze jetzt"),
    ("Teruglevering", "Feed-in", "Einspeisung"),
    # ---- de rijen per batterij in de tegel Batterijen (de namen van de batterijen zelf blijven)
    ("Bruikbare capaciteit", "Usable capacity", "Nutzbare Kapazität"),
    ("Pro laat hem nu doen", "What Pro has it do now", "Was Pro ihn jetzt tun lässt"),
    ("Slijtage (30 dagen)", "Wear (30 days)", "Verschleiß (30 Tage)"),
    ("In gebruik", "In use", "In Benutzung"),
    ("Celtemperatuur", "Cell temperature", "Zelltemperatur"),
    ("Per batterij: wat Pro hem nu laat doen, de bruikbare capaciteit, de slijtage, de grenzen waarmee Pro rekent en de celtemperatuur (de hoogste cel in °C, of geen sensor). Wordt een batterij te warm, dan staat er ontlast: te warm; de grens stel je in bij Batterijen afwisselen (Expert).",
     "Per battery: what Pro lets it do now, the usable capacity, the wear, the limits Pro works with and the cell temperature (the highest cell in °C, or no sensor). When a battery gets too warm it says relieved: too warm; you set the limit under Alternate batteries (Expert).",
     "Pro Batterie: was Pro sie jetzt tun lässt, die nutzbare Kapazität, der Verschleiß, die Grenzen, mit denen Pro rechnet, und die Zelltemperatur (die höchste Zelle in °C oder kein Sensor). Wird eine Batterie zu warm, steht dort entlastet: zu warm; die Grenze stellst du unter Batterien abwechseln (Experte) ein."),
    # ---- Batterijprofielen, Meldingen, Slijtage verdelen, Experimenten, Nul op de Meter
    ("Per batterij die Pro vindt: welk profiel erbij hoort, hoe Pro hem aanstuurt (instelpunt, geforceerd laden of ontladen, werkmodus met grenzen, of alleen uitlezen), hoe snel hij reageert en of Nul op de Meter per seconde kan of alleen per kwartier. "
     "Wat Pro niet weet, staat er als onbekend, vul in; Pro rekent nooit met een verzonnen getal. Een apparaat van een onbekend model beschrijf je hier zelf",
     "For each battery Pro finds: which profile belongs to it, how Pro steers it (set point, forced charging or discharging, work mode with limits, or read only), how fast it reacts and whether Zero Grid works per second or only per quarter. "
     "What Pro does not know shows as unknown, fill in; Pro never calculates with a made-up number. A device of an unknown model you describe here yourself",
     "Pro zeigt für jede gefundene Batterie: welches Profil dazugehört, wie Pro sie ansteuert (Sollwert, erzwungenes Laden oder Entladen, Arbeitsmodus mit Grenzen oder nur lesen), wie schnell sie reagiert und ob Null am Zähler pro Sekunde oder nur pro Viertelstunde möglich ist. "
     "Was Pro nicht weiß, steht als unbekannt da, bitte ausfüllen; Pro rechnet nie mit einer erfundenen Zahl. Ein Gerät eines unbekannten Modells beschreibst du hier selbst"),
    (", en onder Simulatie bootst Pro batterijen na om te laten zien wat het zou schrijven. In de simulatie wordt nooit iets naar een batterij gestuurd. (klus G, alleen proefbord)",
     ", and under Simulation Pro imitates batteries to show what it would write. In the simulation nothing is ever sent to a battery. (job G, demo board only)",
     ", und unter Simulation ahmt Pro Batterien nach, um zu zeigen, was es schreiben würde. In der Simulation wird nie etwas an eine Batterie gesendet. (Auftrag G, nur Demoboard)"),
    ("Pro stuurt meldingen naar de mobiele app: bij problemen (sensor of bron weg, netmeter weg, batterij niet bereikbaar, opdracht niet uitgevoerd, besparing onder Nul op de Meter) en elke dag een korte update. "
     "Je kiest de toestellen, zet elke soort melding apart aan of uit en stelt het tijdstip van de update in. Elke melding komt één keer, daarna volgt een melding als het weer goed is. "
     "Zonder gekozen toestel wordt er niets verstuurd. Tik op een melding en het juiste venster van Pro opent.",
     "Pro sends notifications to the mobile app: for problems (sensor or source gone, grid meter gone, battery not reachable, command not carried out, saving below Zero Grid) and a short update every day. "
     "You choose the devices, switch each kind of notification on or off separately and set the time of the update. Each notification comes once, then one follows when it is fine again. "
     "Without a chosen device nothing is sent. Tap a notification and the right window of Pro opens.",
     "Pro sendet Benachrichtigungen an die mobile App: bei Problemen (Sensor oder Quelle weg, Netzzähler weg, Batterie nicht erreichbar, Befehl nicht ausgeführt, Ersparnis unter Null am Zähler) und täglich ein kurzes Update. "
     "Du wählst die Geräte, schaltest jede Art von Benachrichtigung einzeln an oder aus und stellst die Uhrzeit des Updates ein. Jede Benachrichtigung kommt einmal, danach folgt eine, wenn alles wieder in Ordnung ist. "
     "Ohne gewähltes Gerät wird nichts gesendet. Tippe auf eine Benachrichtigung, und das passende Fenster von Pro öffnet sich."),
    ("Bij weinig vraag werkt één batterij; bij meer vraag komen er batterijen bij. Welke batterij voorgaat, wisselt per dag of per week (jouw keuze). Kent Pro de cycli van alle batterijen en kunnen ze evenveel vermogen leveren, dan gaat de batterij met de minste cycli vaker voorop.",
     "At low demand one battery works; as the demand grows, more batteries join. Which battery goes first changes per day or per week (your choice). If Pro knows the cycles of all batteries and they can deliver the same power, the battery with the fewest cycles goes first more often.",
     "Bei wenig Bedarf arbeitet eine Batterie; bei mehr Bedarf kommen Batterien dazu. Welche Batterie vorangeht, wechselt je Tag oder je Woche (deine Wahl). Kennt Pro die Zyklen aller Batterien und können sie gleich viel Leistung liefern, geht die Batterie mit den wenigsten Zyklen öfter voran."),
    ("Auto uit thuisbatterij (knop in het menu)", "Car from home battery (button in the menu)", "Auto aus Heimspeicher (Schaltfläche im Menü)"),
    ("Batterijen afwisselen (tegel in Instellingen)", "Alternate batteries (tile in Settings)", "Batterien abwechseln (Kachel in den Einstellungen)"),
    ("Aan en Pro op Sturen: de thuisbatterij ontlaadt 's nachts echt voor het huis en de auto, als EV-Control Pro de auto zo plant. Uit of in Schaduw: Pro rekent alleen.", "On and Pro on Steer: at night the home battery really discharges for the house and the car, when EV-Control Pro plans the car that way. Off or in Shadow: Pro only calculates.", "An und Pro auf Steuern: nachts entlädt der Heimspeicher wirklich für Haus und Auto, wenn EV-Control Pro das Auto so plant. Aus oder im Schatten: Pro rechnet nur."),
    ("De verdeling over de batterijen is nieuw (20-11-2026).", "The distribution over the batteries is new (20-11-2026).", "Die Verteilung auf die Batterien ist neu (20.11.2026)."),
    ("Onderdelen die Pro nog uitprobeert. Met de schakelaar bepaal je of zo'n onderdeel in het menu staat. Alleen het menu verandert: het onderdeel zelf blijft werken. Staat een schakelaar uit, dan verdwijnt de knop of tegel; zet je hem weer aan, dan is hij terug. Uitzondering: bij Auto uit thuisbatterij zet de schakelaar ook het sturen aan. "
     "Experimenten nu: de knop Auto uit thuisbatterij en de tegel Batterijen afwisselen.",
     "Parts that Pro is still trying out. With the switch you decide whether such a part is in the menu. Only the menu changes: the part itself keeps working. If a switch is off, the button or tile disappears; switch it on again and it is back. Exception: with Car from home battery the switch also turns the steering on. "
     "Experiments now: the button Car from home battery and the tile Alternate batteries.",
     "Teile, die Pro noch ausprobiert. Mit dem Schalter bestimmst du, ob ein solcher Teil im Menü steht. Nur das Menü ändert sich: der Teil selbst arbeitet weiter. Ist ein Schalter aus, verschwindet die Schaltfläche oder Kachel; schaltest du ihn wieder an, ist sie zurück. Ausnahme: bei Auto aus Heimspeicher schaltet der Schalter auch das Steuern ein. "
     "Experimente jetzt: die Schaltfläche Auto aus Heimspeicher und die Kachel Batterien abwechseln."),
    ("**NOM (Nul op de Meter)** is een begrip en een streven, geen norm die altijd gehaald wordt. De batterij probeert wat het huis van het net haalt zo dicht mogelijk bij nul te houden. "
     "Het verbruik van een huis is niet fijn te voorspellen en de regeling reageert pas als het verbruik verandert. De meter schommelt dus rond nul en dat is normaal.",
     "**NOM (Zero Grid)** is a notion and an aim, not a norm that is always met. The battery tries to keep what the house takes from the grid as close to zero as possible. "
     "The consumption of a house cannot be predicted finely and the regulation only reacts when the consumption changes. So the meter swings around zero and that is normal.",
     "**NOM (Null am Zähler)** ist ein Begriff und ein Ziel, keine Norm, die immer erreicht wird. Die Batterie versucht, das, was das Haus aus dem Netz bezieht, so nah wie möglich bei null zu halten. "
     "Der Verbrauch eines Hauses lässt sich nicht fein vorhersagen und die Regelung reagiert erst, wenn sich der Verbrauch ändert. Der Zähler schwankt also um null, und das ist normal."),
    # ---- de knop Terug naar standaard
    ("Terug naar standaard", "Back to standard", "Zurück zum Standard"),
    ("Zet alle instellingen van {naam} terug op de waarden die Pro zelf kiest.", "Puts all settings of {naam} back on the values Pro chooses itself.", "Setzt alle Einstellungen von {naam} auf die Werte zurück, die Pro selbst wählt."),
    ("Alle instellingen van {naam} terugzetten naar de standaardwaarden?", "Put all settings of {naam} back to the standard values?", "Alle Einstellungen von {naam} auf die Standardwerte zurücksetzen?"),
    (" Je eigen contractgegevens gaan daarmee verloren.", " Your own contract details will be lost.", " Deine eigenen Vertragsdaten gehen dabei verloren."),
    # ---- het contractmodel: de onderdelen
    ("Leverancier", "Supplier", "Lieferant"),
    ("Een profiel zet alle onderdelen van het contract in een keer op de beginwaarden van die leverancier. De waarden zijn van {stand}; een leverancier past ze vaak aan. Pas een waarde aan als jouw contract anders is.",
     "A profile sets all parts of the contract at once to the start values of that supplier. The values are from {stand}; a supplier often changes them. Change a value if your contract is different.",
     "Ein Profil setzt alle Teile des Vertrags auf einmal auf die Startwerte dieses Lieferanten. Die Werte stammen vom {stand}; ein Lieferant ändert sie oft. Ändere einen Wert, wenn dein Vertrag anders ist."),
    ("Soort contract", "Kind of contract", "Art des Vertrags"),
    ("Wat je betaalt bij afname", "What you pay for consumption", "Was du beim Bezug zahlst"),
    ("Tijdsafhankelijk nettarief", "Time-dependent network tariff", "Zeitabhängiges Netzentgelt"),
    ("Teruglevering: waarover je betaald wordt", "Feed-in: what you are paid on", "Einspeisung: worauf du bezahlt wirst"),
    ("Terugleverbonus in procent", "Feed-in bonus in percent", "Einspeisebonus in Prozent"),
    ("Bodem bij negatieve terugleverprijs", "Floor at a negative feed-in price", "Untergrenze bei negativem Einspeisepreis"),
    ('Voor een contract dat Pro nog niet kent. Kies een sensor met de prijzen per uur of per kwartier voor vandaag en morgen (zoals Nord Pool of ENTSO-e). Pro neemt de prijs over zoals de sensor hem geeft, alles inbegrepen, en rekent er geen belasting, opslag of btw bij. Heeft de sensor geen prijzen vooruit, dan gebruikt Pro hem niet en rekent het gewoon zelf. Leeg laten = Pro rekent zelf.',
     'For a contract Pro does not know yet. Choose a sensor with the prices per hour or per quarter for today and tomorrow (such as Nord Pool or ENTSO-e). Pro takes the price as the sensor gives it, everything included, and adds no tax, mark-up or VAT. If the sensor has no prices ahead, Pro does not use it and calculates by itself. Empty = Pro calculates by itself.',
     'Für einen Vertrag, den Pro noch nicht kennt. Wähle einen Sensor mit den Preisen pro Stunde oder Viertelstunde für heute und morgen (wie Nord Pool oder ENTSO-e). Pro übernimmt den Preis so, wie der Sensor ihn liefert, alles inklusive, und rechnet keine Steuer, keinen Aufschlag und keine MwSt. dazu. Hat der Sensor keine Preise im Voraus, nutzt Pro ihn nicht und rechnet selbst. Leer = Pro rechnet selbst.'),
    ("Eigen prijssensoren", "Own price sensors", "Eigene Preissensoren"),
    ("Teruglevering bij vast contract", "Feed-in with a fixed contract", "Einspeisung bei festem Vertrag"),
    ("Bij een vast contract betaalt je leverancier soms een terugleverprijs die de beurs volgt. Zet dit aan als dat bij jou zo is: Pro rekent dan per kwartier met de marktprijs (zonder btw) maal de factor plus de opslag. De prijs voor stroom die je afneemt blijft vast.",
     "With a fixed contract your supplier sometimes pays a feed-in price that follows the market. Switch this on if that is the case for you: Pro then calculates every quarter with the market price (excluding VAT) times the factor plus the add-on. The price of the electricity you take from the grid stays fixed.",
     "Bei einem festen Vertrag zahlt dein Lieferant manchmal einen Einspeisepreis, der der Börse folgt. Schalte dies ein, wenn das bei dir so ist: Pro rechnet dann pro Viertelstunde mit dem Marktpreis (ohne MwSt.) mal dem Faktor plus dem Aufschlag. Der Preis für Strom, den du aus dem Netz beziehst, bleibt fest."),
    ("De factor op de marktprijs. 1,00 is de marktprijs zelf; 0,94 betekent 94 % van de marktprijs. Je vindt hem in de voorwaarden van je contract.",
     "The factor on the market price. 1.00 is the market price itself; 0.94 means 94 % of the market price. You find it in the terms of your contract.",
     "Der Faktor auf den Marktpreis. 1,00 ist der Marktpreis selbst; 0,94 bedeutet 94 % des Marktpreises. Du findest ihn in den Vertragsbedingungen."),
    ("Het bedrag in cent per kWh dat erbij komt (plus) of eraf gaat (min), bijvoorbeeld −1,133. Pro rekent per kwartier: marktprijs maal factor plus opslag. Is de uitkomst negatief, dan levert de batterij niet terug en gaat het zonne-overschot de batterij in.",
     "The amount in cents per kWh that is added (plus) or deducted (minus), for example −1.133. Pro calculates every quarter: market price times factor plus add-on. If the result is negative, the battery does not feed back and the solar surplus goes into the battery.",
     "Der Betrag in Cent pro kWh, der hinzukommt (plus) oder abgezogen wird (minus), zum Beispiel −1,133. Pro rechnet pro Viertelstunde: Marktpreis mal Faktor plus Aufschlag. Ist das Ergebnis negativ, speist die Batterie nicht ein und der Solarüberschuss geht in die Batterie."),
    ("Duitsland: vaste vergoeding en invoedgrens", "Germany: fixed compensation and feed-in limit", "Deutschland: feste Vergütung und Einspeisegrenze"),
    ("Regio in België", "Region in Belgium", "Region in Belgien"),
    ("Capaciteitstarief Vlaanderen", "Capacity tariff Flanders", "Kapazitätstarif Flandern"),
    ("Vaste vergoeding", "Fixed fee", "Feste Gebühr"),
    ("Pro toont alleen de onderdelen die voor jouw land, regio en contract gelden. Met deze schakelaar zie je ze allemaal.",
     "Pro only shows the parts that apply to your country, region and contract. With this switch you see them all.",
     "Pro zeigt nur die Teile, die für dein Land, deine Region und deinen Vertrag gelten. Mit diesem Schalter siehst du alle."),
    ("Dynamisch: de prijs wisselt per kwartier met de marktprijs. Variabel: een prijs die de leverancier per periode aanpast; Pro rekent met de prijs die jij invult en jij houdt hem bij. Vast: een prijs voor de hele looptijd.",
     "Dynamic: the price changes every quarter with the market price. Variable: a price that the supplier adjusts per period; Pro calculates with the price you enter and you keep it up to date. Fixed: one price for the whole term.",
     "Dynamisch: der Preis wechselt alle 15 Minuten mit dem Marktpreis. Variabel: ein Preis, den der Lieferant pro Zeitraum anpasst; Pro rechnet mit dem Preis, den du einträgst, und du hältst ihn aktuell. Fest: ein Preis für die gesamte Laufzeit."),
    ("Een bedrag per kWh bovenop de afnameprijs in bepaalde uren (hoog tarief) en een ander bedrag erbuiten. Alleen waar je netbeheerder dat rekent (bijvoorbeeld Wallonië of Duitsland met Modul 3).",
     "An amount per kWh on top of the purchase price in certain hours (high tariff) and another amount outside them. Only where your grid operator charges it (for example Wallonia or Germany with Modul 3).",
     "Ein Betrag pro kWh zusätzlich zum Bezugspreis in bestimmten Stunden (Hochtarif) und ein anderer Betrag außerhalb davon. Nur dort, wo dein Netzbetreiber das berechnet (zum Beispiel Wallonien oder Deutschland mit Modul 3)."),
    ("Waarover je betaald wordt", "What you are paid on", "Worauf du bezahlt wirst"),
    ("Marktprijs: de kale marktprijs. Marktprijs plus toeslag: een vast bedrag erbij (of eraf: terugleverkosten). Vast: een vast bedrag per kWh. Maandindex: een bedrag dat de hele maand gelijk is. Afnameprijs zonder energiebelasting: de marktprijs met btw plus de toeslag; tot en met 31-12-2026 komt de energiebelasting erbij tot je eigen verbruik (saldering).",
     "Market price: the bare market price. Market price plus add-on: a fixed amount added (or taken off: feed-in costs). Fixed: a fixed amount per kWh. Monthly index: an amount that stays the same the whole month. Purchase price without energy tax: the market price with VAT plus the add-on; up to and including 31-12-2026 the energy tax is added up to your own consumption (net metering).",
     "Marktpreis: der reine Marktpreis. Marktpreis plus Zuschlag: ein fester Betrag dazu (oder abgezogen: Einspeisekosten). Fest: ein fester Betrag pro kWh. Monatsindex: ein Betrag, der den ganzen Monat gleich bleibt. Bezugspreis ohne Energiesteuer: der Marktpreis mit MwSt. plus der Zuschlag; bis einschließlich 31-12-2026 kommt die Energiesteuer bis zu deinem eigenen Verbrauch dazu (Saldierung)."),
    ("Sommige contracten betalen tot een aantal kWh teruglevering per jaar een toeslag en daarboven een andere. Zonder plafond (een toeslag voor alle teruglevering) laat je dit op 0 staan; dan staat er geen plafond.",
     "Some contracts pay an add-on up to a number of kWh of feed-in per year and another above that. Without a limit (one add-on for all feed-in) leave this on 0; then there is no limit.",
     "Manche Verträge zahlen bis zu einer Anzahl kWh Einspeisung pro Jahr einen Zuschlag und darüber einen anderen. Ohne Obergrenze (ein Zuschlag für die gesamte Einspeisung) lässt du dies auf 0; dann gibt es keine Obergrenze."),
    ("Betaalt je contract bij teruglevering de marktprijs plus een percentage? Vul dat hier in. Staat de terugleverbonus hieronder aan, dan vul je het percentage daar in: deze regel verdwijnt dan, zodat het percentage maar een keer geteld wordt.",
     "Does your contract pay the market price plus a percentage for feed-in? Enter it here. If the feed-in bonus below is on, you enter the percentage there: this line then disappears, so the percentage is counted only once.",
     "Zahlt dein Vertrag für die Einspeisung den Marktpreis plus einen Prozentsatz? Trage ihn hier ein. Ist der Einspeisebonus weiter unten an, trägst du den Prozentsatz dort ein: diese Zeile verschwindet dann, damit der Prozentsatz nur einmal gezählt wird."),
    ("Het bedrag per kWh dat de maandindex van de beurs betaalt. Pro heeft daar geen bron voor: vul de laatste bekende waarde in.",
     "The amount per kWh that the monthly index of the exchange pays. Pro has no source for it: enter the last known value.",
     "Der Betrag pro kWh, den der Monatsindex der Börse zahlt. Pro hat dafür keine Quelle: trage den zuletzt bekannten Wert ein."),
    ("Vast terugleveringstarief per kWh (Duitsland: de EEG-vergoeding).", "Fixed feed-in tariff per kWh (Germany: the EEG compensation).", "Fester Einspeisetarif pro kWh (Deutschland: die EEG-Vergütung)."),
    ("Bonus op de teruglevering", "Bonus on the feed-in", "Bonus auf die Einspeisung"),
    ("Bonus gebruiken", "Use the bonus", "Bonus verwenden"),
    ("Een percentage extra op de terugleververgoeding, binnen een tijdvenster en onder voorwaarden (hieronder).",
     "A percentage extra on the feed-in compensation, within a time window and under conditions (below).",
     "Ein zusätzlicher Prozentsatz auf die Einspeisevergütung, innerhalb eines Zeitfensters und unter Bedingungen (unten)."),
    ("Bonus in procent", "Bonus in percent", "Bonus in Prozent"),
    ("Wanneer geldt de bonus", "When the bonus applies", "Wann der Bonus gilt"),
    ("De bonus geldt overdag. Kies Overdag = zonsopkomst tot zonsondergang (Pro rekent die tijden zelf uit voor elke dag) of vaste uren.",
     "The bonus applies in the daytime. Choose Daytime = sunrise to sunset (Pro works out those times itself for every day) or fixed hours.",
     "Der Bonus gilt tagsüber. Wähle Tagsüber = Sonnenaufgang bis Sonnenuntergang (Pro berechnet diese Zeiten für jeden Tag selbst) oder feste Stunden."),
    ("Aan: de bonus telt alleen als de basis (marktprijs plus toeslag) positief is. Uit: het percentage telt over de grootte van de basis.",
     "On: the bonus only counts when the basis (market price plus add-on) is positive. Off: the percentage counts over the size of the basis.",
     "An: der Bonus zählt nur, wenn die Basis (Marktpreis plus Zuschlag) positiv ist. Aus: der Prozentsatz zählt über die Größe der Basis."),
    ("De bonus telt tot dit aantal kWh teruglevering per jaar. Staat dit op 0, dan is er geen plafond.",
     "The bonus counts up to this number of kWh of feed-in per year. If this is 0, there is no limit.",
     "Der Bonus zählt bis zu dieser Anzahl kWh Einspeisung pro Jahr. Steht dies auf 0, gibt es keine Obergrenze."),
    ("Welk jaar telt voor de plafonds in kWh: het kalenderjaar of het contractjaar (vanaf de ingangsdatum van je contract).",
     "Which year counts for the limits in kWh: the calendar year or the contract year (from the start date of your contract).",
     "Welches Jahr für die Obergrenzen in kWh zählt: das Kalenderjahr oder das Vertragsjahr (ab dem Beginn deines Vertrags)."),
    ("Pro telt zelf wat je teruglevert vanaf de eerste keer dat Pro draait. Wat je daarvoor dit jaar al teruggeleverd hebt, vul je hier in.",
     "Pro counts what you feed in itself from the first time Pro runs. What you already fed in this year before that, you enter here.",
     "Pro zählt selbst, was du einspeist, ab dem ersten Mal, dass Pro läuft. Was du dieses Jahr davor schon eingespeist hast, trägst du hier ein."),
    ("De bonus wordt berekend over de basis tot hoogstens dit bedrag per kWh. Staat dit op 0, dan is er geen maximum.",
     "The bonus is calculated over the basis up to at most this amount per kWh. If this is 0, there is no maximum.",
     "Der Bonus wird auf die Basis bis höchstens diesen Betrag pro kWh berechnet. Steht dies auf 0, gibt es kein Maximum."),
    ("Aan (standaard): de bonus telt ook als de stroom uit de batterij komt; de meter ziet het verschil niet. Uit: Pro telt de bonus alleen over het zonne-overschot.",
     "On (standard): the bonus also counts when the power comes from the battery; the meter does not see the difference. Off: Pro counts the bonus only over the solar surplus.",
     "An (Standard): der Bonus zählt auch, wenn der Strom aus der Batterie kommt; der Zähler sieht den Unterschied nicht. Aus: Pro zählt den Bonus nur auf den Solarüberschuss."),
    ("Sommige contracten betalen nooit minder dan een ondergrens, ook niet bij een negatieve marktprijs (België: nooit negatief, of minimaal 0,01).",
     "Some contracts never pay less than a lower limit, not even at a negative market price (Belgium: never negative, or at least 0.01).",
     "Manche Verträge zahlen nie weniger als eine Untergrenze, auch nicht bei einem negativen Marktpreis (Belgien: nie negativ, oder mindestens 0,01)."),
    ("Voor nieuwe installaties: geen vergoeding in kwartieren met een negatieve marktprijs.", "For new installations: no compensation in quarters with a negative market price.", "Für neue Anlagen: keine Vergütung in Viertelstunden mit negativem Marktpreis."),
    ("De invoedgrens als percentage van het piekvermogen van je panelen (60 voor nieuwe installaties). 100 = geen grens.",
     "The feed-in limit as a percentage of the peak power of your panels (60 for new installations). 100 = no limit.",
     "Die Einspeisegrenze als Prozentsatz der Spitzenleistung deiner Module (60 für neue Anlagen). 100 = keine Grenze."),
    ("geen plafond", "no limit", "keine Obergrenze"),
    ("Regio", "Region", "Region"),
    ("Vlaanderen betaalt mee op de maandpiek (capaciteitstarief); Wallonië heeft een tijdsafhankelijk nettarief.",
     "Flanders also charges on the monthly peak (capacity tariff); Wallonia has a time-dependent network tariff.",
     "Flandern berechnet auch nach der Monatsspitze (Kapazitätstarif); Wallonien hat ein zeitabhängiges Netzentgelt."),
    ("Wat je leverancier per maand vast rekent. Het verandert geen keuze van Pro en komt dus niet in het plan; het staat hier voor het overzicht.",
     "What your supplier charges per month as a fixed fee. It changes no choice of Pro and so is not in the plan; it is here for the overview.",
     "Was dein Lieferant pro Monat fest berechnet. Es ändert keine Entscheidung von Pro und kommt daher nicht in den Plan; es steht hier zur Übersicht."),
    ("Het contract in bouwstenen: wat je betaalt bij afname, waarover je betaald wordt bij teruglevering, de bonus en zijn voorwaarden, de bodem, het nettarief en de vaste vergoeding. Elk onderdeel is alleen zichtbaar als het voor jouw land en contract geldt (of bij Alles tonen). "
     "Kies eerst je leverancier: het profiel zet alles op de beginwaarden.",
     "The contract in building blocks: what you pay for consumption, what you are paid on for feed-in, the bonus and its conditions, the floor, the network tariff and the fixed fee. Each part is only visible if it applies to your country and contract (or with Show every block). "
     "Choose your supplier first: the profile sets everything to the start values.",
     "Der Vertrag in Bausteinen: was du beim Bezug zahlst, worauf du bei der Einspeisung bezahlt wirst, der Bonus und seine Bedingungen, die Untergrenze, das Netzentgelt und die feste Gebühr. Jeder Teil ist nur sichtbar, wenn er für dein Land und deinen Vertrag gilt (oder bei Jeden Teil zeigen). "
     "Wähle zuerst deinen Lieferanten: das Profil setzt alles auf die Startwerte."),
    # ---- de leveranciersprofielen: alleen de notities (de naam is de sleutel en blijft)
    ("Het percentage is ongeveer 15 procent en geldt alleen als Slim Terugleveren aanstaat.", "The percentage is about 15 percent and only applies when Slim Terugleveren is on.", "Der Prozentsatz beträgt etwa 15 Prozent und gilt nur, wenn Slim Terugleveren an ist."),
    ("Teruglevering is de afnameprijs zonder energiebelasting. Tot en met 31-12-2026 komt de energiebelasting erbij, tot je eigen verbruik (saldering). Vanaf 1-1-2027 hoort de inkoopvergoeding van 2 cent bij de Zonnebonus: alleen tussen zonsopkomst en zonsondergang, bij een positieve prijs en tot 7500 kWh per jaar; daarbuiten krijg je de kale marktprijs.", "Feed-in is the purchase price without energy tax. Up to and including 31-12-2026 the energy tax is added, up to your own consumption (net metering). From 1-1-2027 the purchase fee of 2 cents is part of the sun bonus: only between sunrise and sunset, at a positive price and up to 7500 kWh a year; outside that you get the bare market price.",
     "Einspeisung ist der Bezugspreis ohne Energiesteuer. Bis einschließlich 31-12-2026 kommt die Energiesteuer dazu, bis zu deinem eigenen Verbrauch (Saldierung). Ab dem 1.1.2027 gehört die Einkaufsvergütung von 2 Cent zum Sonnenbonus: nur zwischen Sonnenaufgang und Sonnenuntergang, bei positivem Preis und bis 7500 kWh pro Jahr; sonst bekommst du den reinen Marktpreis."),
    ("Het contract begint in 2027; de bonus is over de basis tot hoogstens 0,20 per kWh.", "The contract starts in 2027; the bonus is over the basis up to at most 0.20 per kWh.", "Der Vertrag beginnt 2027; der Bonus gilt auf die Basis bis höchstens 0,20 pro kWh."),
    ("De toeslag geldt tot 5000 kWh teruglevering per jaar, daarboven de lagere waarde.", "The add-on applies up to 5000 kWh of feed-in per year, above that the lower value.", "Der Zuschlag gilt bis 5000 kWh Einspeisung pro Jahr, darüber der niedrigere Wert."),
    ("Geen vergoeding bij een negatieve marktprijs (nieuwe installaties).", "No compensation at a negative market price (new installations).", "Keine Vergütung bei negativem Marktpreis (neue Anlagen)."),
    # ---- het contract in twee stappen: stap 1 in de tegel Contract, stap 2 het Contractmodel
    ("Je contract", "Your contract", "Dein Vertrag"),
    ("Vanaf", "From", "Ab"),
    ("Contract aanpassen", "Adjust the contract", "Vertrag anpassen"),
    ("Alle onderdelen van je contract: afname, teruglevering, bonus, bodem, nettarief, vaste vergoeding en wat Pro zelf invult. Alleen nodig als je contract afwijkt van het profiel.",
     "All parts of your contract: consumption, feed-in, bonus, floor, network tariff, fixed fee and what Pro fills in itself. Only needed when your contract differs from the profile.",
     "Alle Teile deines Vertrags: Bezug, Einspeisung, Bonus, Untergrenze, Netzentgelt, feste Gebühr und was Pro selbst ausfüllt. Nur nötig, wenn dein Vertrag vom Profil abweicht."),
    ("Het soort contract en de leverancier kies je in de tegel Contract (Basis). Wisselen van soort zet de regels op de standaard van dat contract.",
     "You choose the kind of contract and the supplier in the tile Contract (Basic). Switching the kind sets the rules to the standard of that contract.",
     "Die Art des Vertrags und den Lieferanten wählst du in der Kachel Vertrag (Basis). Ein Wechsel der Art setzt die Regeln auf den Standard dieses Vertrags."),
    ("Vast: een prijs voor de hele looptijd. Variabel: een prijs die de leverancier per periode aanpast; Pro rekent met de prijs die jij invult en jij houdt hem bij.",
     "Fixed: one price for the whole term. Variable: a price the supplier adjusts per period; Pro calculates with the price you enter and you keep it up to date.",
     "Fest: ein Preis für die ganze Laufzeit. Variabel: ein Preis, den der Lieferant pro Zeitraum anpasst; Pro rechnet mit dem Preis, den du eingibst, und du hältst ihn aktuell."),
    ("Door Pro ingevuld", "Filled in by Pro", "Von Pro ausgefüllt"),
    ("land, prijsbasis, btw en energiebelasting", "country, price basis, VAT and energy tax", "Land, Preisbasis, MwSt. und Energiesteuer"),
    ("Pro vult dit zelf in: het land uit Home Assistant, wat de prijs bevat uit de instelling van Nord Pool, de btw en de energiebelasting uit de tabel van Pro voor jouw land en dit jaar. "
     "Pas het alleen aan als je contract echt anders is; dan staat er eigen waarde.",
     "Pro fills this in itself: the country from Home Assistant, what the price contains from the Nord Pool setting, the VAT and the energy tax from Pro's table for your country and this year. "
     "Only change it when your contract really differs; it then says own value.",
     "Pro füllt dies selbst aus: das Land aus Home Assistant, was der Preis enthält aus der Einstellung von Nord Pool, die MwSt. und die Energiesteuer aus der Tabelle von Pro für dein Land und dieses Jahr. "
     "Ändere es nur, wenn dein Vertrag wirklich anders ist; dann steht dort eigener Wert."),
    # ---- de namen van twee algemene profielen worden getoond in de taal; de sleutel (het Nederlandse label) blijft
    ("België: maandindex", "Belgium: monthly index", "Belgien: Monatsindex"),
    ("Duitsland: dynamisch met EEG-vergoeding", "Germany: dynamic with EEG compensation", "Deutschland: dynamisch mit EEG-Vergütung"),
)

VERT: dict[str, dict[str, str]] = {"en": {nl: en for nl, en, _ in _REGELS}, "de": {nl: de for nl, _, de in _REGELS}}
# Sleutels van een tekst die in de configuratie van een tegel staat en dus vertaald wordt; niet de namen van de leveranciersprofielen (die zijn de sleutel van de keuze) en niet de gegevens van de kaart.
TEKSTSLEUTELS = ("naam", "name", "info", "hint", "kort", "vraag", "knop", "nul", "note", "notitie", "reden", "sub", "title", "label")


def vertaler(lang: str):
    """De functie die een Nederlandse tegeltekst in ``lang`` geeft (``nl`` of een onbekende tekst: ongewijzigd). Een tekst met ``{naam}`` of ``{stand}`` blijft een sjabloon voor ``.format``."""
    tab = VERT.get(lang)
    if tab is None:
        return lambda s: s
    return lambda s: tab.get(s, s)


def vertaal(obj, t, sla_over=("profielen",)):
    """Een kopie van ``obj`` (een tegel of een lijst) met elke tekst onder een tekstsleutel door ``t``; de sleutels in ``sla_over`` (de profielen van het contractmodel) worden niet vertaald."""
    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            if k in sla_over:
                out[k] = v
            elif k in TEKSTSLEUTELS and isinstance(v, str):
                out[k] = t(v)
            else:
                out[k] = vertaal(v, t, sla_over)
        return out
    if isinstance(obj, list):
        return [vertaal(x, t, sla_over) for x in obj]
    return obj
