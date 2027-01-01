"""De Engelse en Duitse tekst van de tegels: dezelfde nieuwe opbouw als het Nederlandse scherm, in drie talen.

De tekst van de tegels staat in ``tegels.py`` in het Nederlands. Wat daar uit de vertaalbestanden (``translations/*.json``) en uit de tekst van ``dashboard.py`` komt (namen van instellingen,
tabbladen, onderdelen, uitleg) is al vertaald; dit bestand vertaalt de rest: wat alleen in ``tegels.py``, ``contractmodel.py`` en ``leveranciers.py`` staat. De sleutel is steeds de Nederlandse tekst
zoals die in de code staat. Woorden zijn die van de bestaande vertalingen (Teruglevering = feed-in = Einspeisung, Toeslag = add-on = Zuschlag, Nettarief = network tariff = Netzentgelt,
Meldingen = Notifications = Benachrichtigungen, Batterijen afwisselen = Alternate batteries = Batterien abwechseln, Nul op de Meter = Zero on the Meter = Null am Zähler).
Wat hier niet staat blijft zoals het is (de namen van leveranciers en de namen van de batterijen zijn dezelfde in elke taal); er hoort geen Nederlandse
tegeltekst overblijft.
"""
from __future__ import annotations

# (Nederlands, Engels, Duits)
_ONZEKER_NL = "De leverancier noemt dit bedrag niet openbaar of bronnen verschillen erover: vergelijk het met je eigen contract."  # (22-12-2026) leveranciers.ONZEKER
_ONZEKER_EN = "The supplier does not publish this amount or sources differ about it: compare it with your own contract."
_ONZEKER_DE = "Der Lieferant nennt diesen Betrag nicht öffentlich oder die Quellen unterscheiden sich: vergleiche ihn mit deinem eigenen Vertrag."
_REGELS: tuple[tuple[str, str, str], ...] = (
    ("Gebruik je nog een SatScan-app, dan kunnen die app en Pro gegevens delen. Dat heet het EMS. Voorbeeld: Battery Capacity Pro meet hoeveel stroom er echt in je batterij past, en Pro rekent dan met dat getal.\n\nStandaard staat dit uit en werkt Pro helemaal zelfstandig. Vindt Pro zo'n app, dan vraagt Pro één keer of het mag aansluiten. Er worden alleen gegevens gedeeld: die app bedient je batterijen niet. Pro kan met die gegevens wel iets anders kiezen.",
     "If you use another SatScan app, that app and Pro can share data. That is called the EMS. Example: Battery Capacity Pro measures how much energy really fits in your battery, and Pro then calculates with that number.\n\nBy default this is off and Pro works entirely on its own. If Pro finds such an app, Pro asks once whether it may connect. Only data is shared: that app does not control your batteries. With that data Pro may choose something else.",
     "Nutzt du noch eine SatScan-App, können diese App und Pro Daten teilen. Das heißt EMS. Beispiel: Battery Capacity Pro misst, wie viel Strom wirklich in deine Batterie passt, und Pro rechnet dann mit dieser Zahl.\n\nStandardmäßig ist dies aus und Pro arbeitet ganz selbstständig. Findet Pro so eine App, fragt Pro einmal, ob es sich verbinden darf. Es werden nur Daten geteilt: Diese App bedient deine Batterien nicht. Mit diesen Daten kann Pro aber etwas anderes wählen."),
    # ---- (23-11-2026) de tegel Laadpaal / auto in Basis
    ("Laadpaal / auto", "Charger / car", "Ladestation / Auto"),
    ("Rekening houden met de auto", "Take the car into account", "Das Auto berücksichtigen"),  # the plain name of the switch Auto laadt in the window Laadpaal / auto
    ("Zet dit op ja als je een elektrische auto of een laadpaal hebt. Je thuisbatterij loopt dan niet leeg in je auto. Voorbeeld: een batterij van 5 kWh is al na ongeveer twee uur leeg als hij 2,5 kW aan de auto geeft. Heb je geen auto, zet het dan op nee. In deze tegel kies je ook waaraan Pro ziet dat de auto laadt.",
     "Set this to yes if you have an electric car or a charger. Your home battery then does not run empty into your car. Example: a 5 kWh battery is already empty after about two hours if it gives 2.5 kW to the car. If you have no car, set it to no. In this tile you also choose how Pro sees that the car is charging.",
     "Stelle dies auf Ja, wenn du ein Elektroauto oder eine Ladestation hast. Deine Heimbatterie läuft dann nicht in dein Auto leer. Beispiel: eine Batterie mit 5 kWh ist schon nach etwa zwei Stunden leer, wenn sie dem Auto 2,5 kW gibt. Hast du kein Auto, stelle es auf Nein. In dieser Kachel wählst du auch, woran Pro sieht, dass das Auto lädt."),
    # ---- namen van tegels, kopjes en korte namen op de tegel
    ("Sensoren en bronnen", "Sensors and sources", "Sensoren und Quellen"),
    ("Bronnen", "Sources", "Quellen"),
    ("Controleer mijn installatie", "Check my installation", "Meine Installation prüfen"),
    ("Pro kijkt je installatie voor je na. Groen is goed, oranje vraagt aandacht en rood moet je oplossen. Er staat bij waar je dat doet. Kijken verandert niets.", "Pro checks your installation for you. Green is fine, orange needs attention and red has to be solved. It says where you do that. Looking changes nothing.", "Pro prüft deine Anlage für dich. Grün ist gut, Orange braucht Aufmerksamkeit und Rot musst du lösen. Es steht dabei, wo du das tust. Schauen ändert nichts."),
    ("Sensoren", "Sensors", "Sensoren"),
    ("Batterijen", "Batteries", "Batterien"),
    ("Batterij", "Battery", "Batterie"),
    ("Batterijprofielen", "Battery profiles", "Batterieprofile"),
    ("Meldingen", "Notifications", "Benachrichtigungen"),
    ("Aansluiten op EMS", "Connect to EMS", "Mit dem EMS verbinden"),
    ("Batterij, regels en back-up", "Battery, rules and back-up", "Batterie, Regeln und Sicherung"),
    ("Batterijen afwisselen", "Alternate batteries", "Batterien abwechseln"),
    ("Contractmodel", "Contract model", "Vertragsmodell"),
    ("Experimenten", "Experiments", "Experimente"),
    ("Samen bruikbaar", "Usable together", "Zusammen nutzbar"),
    ("Netsensor", "Grid sensor", "Netzsensor"),
    ("Terugleversensor", "Feed-in sensor", "Einspeisesensor"),
    ("Zonsensor", "Solar sensor", "Solarsensor"),
    ("Laadpaalsensor", "Charger sensor", "Ladestationssensor"),
    ("Warmtepompsensor", "Heat pump sensor", "Wärmepumpensensor"),
    ("Aan/uit-sensor of schakelaar", "On/off sensor or switch", "Ein/Aus-Sensor oder Schalter"),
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
    ("Per batterij zie je wat Pro hem nu laat doen, hoeveel stroom erin past, hoeveel hij gebruikt is en hoe warm hij is. Wordt een batterij te warm, dan staat er 'ontlast: te warm' en neemt een andere batterij het over. Vanaf welke temperatuur dat gebeurt, kies je onder Meer, bij Te warm vanaf.",
     "For each battery you see what Pro lets it do now, how much energy fits in it, how much it has been used and how warm it is. If a battery gets too warm, it says 'relieved: too warm' and another battery takes over. You choose from which temperature under More, at Too warm from.",
     "Je Batterie siehst du, was Pro sie jetzt tun lässt, wie viel Strom hineinpasst, wie viel sie genutzt wurde und wie warm sie ist. Wird eine Batterie zu warm, steht dort 'entlastet: zu warm' und eine andere Batterie übernimmt. Ab welcher Temperatur das geschieht, wählst du unter Mehr, bei Zu warm ab."),
    # ---- Batterijprofielen, Meldingen, Slijtage verdelen, Experimenten, Nul op de Meter
    ("Per batterij zie je welk type Pro herkent, of Pro hem bedient of alleen meekijkt, en hoe snel hij reageert. Een snelle batterij houdt je meter elke seconde bij nul, een trage alleen gemiddeld over een kwartier. Weet Pro iets niet, dan staat er onbekend. Vul het dan zelf in; Pro verzint nooit een getal. Staat je batterij er niet bij, voeg hem dan toe onder Meer, bij Batterijen toevoegen of weghalen",
     "For each battery you see which type Pro recognises, whether Pro controls it or only watches, and how fast it reacts. A fast battery keeps your meter at zero every second, a slow one only on average over a quarter. If Pro does not know something, it says unknown. Fill it in yourself then; Pro never makes up a number. If your battery is not listed, add it under More, at Add or remove batteries",
     "Je Batterie siehst du, welchen Typ Pro erkennt, ob Pro sie bedient oder nur mitschaut, und wie schnell sie reagiert. Eine schnelle Batterie hält deinen Zähler jede Sekunde bei null, eine langsame nur im Mittel über eine Viertelstunde. Weiß Pro etwas nicht, steht dort unbekannt. Trage es dann selbst ein; Pro erfindet nie eine Zahl. Fehlt deine Batterie, füge sie unter Mehr hinzu, bei Batterien hinzufügen oder wegnehmen"),
    (", en onder Simulatie bootst Pro batterijen na om te laten zien wat het zou schrijven. In de simulatie wordt nooit iets naar een batterij gestuurd.",
     ", and under Simulation Pro imitates batteries to show what it would write. In the simulation nothing is ever sent to a battery.",
     ", und unter Simulation ahmt Pro Batterien nach, um zu zeigen, was es schreiben würde. In der Simulation wird nie etwas an eine Batterie gesendet."),
    ("Pro stuurt een bericht naar je telefoon als er iets mis is, bijvoorbeeld als een batterij of je stroommeter niet meer antwoordt. Je kunt ook elke dag een korte samenvatting krijgen, op een tijd die jij kiest. Elke soort zet je apart aan of uit.\n\nBij een storing krijg je één bericht, en nog een als het weer goed is. Tik je erop, dan opent het juiste venster. Kies je geen telefoon, dan stuurt Pro niets.",
     "Pro sends a message to your phone when something is wrong, for example when a battery or your electricity meter no longer answers. You can also get a short summary every day, at a time you choose. You switch each kind on or off separately.\n\nWith a fault you get one message, and another when it is fine again. Tap on it and the right window opens. If you choose no phone, Pro sends nothing.",
     "Pro schickt eine Nachricht an dein Telefon, wenn etwas nicht stimmt, zum Beispiel wenn eine Batterie oder dein Stromzähler nicht mehr antwortet. Du kannst auch jeden Tag eine kurze Zusammenfassung bekommen, zu einer Zeit, die du wählst. Jede Art schaltest du einzeln ein oder aus.\n\nBei einer Störung bekommst du eine Nachricht, und noch eine, wenn es wieder gut ist. Tippst du darauf, öffnet sich das richtige Fenster. Wählst du kein Telefon, schickt Pro nichts."),
    ("@uWissel",
     "@uWissel",
     "@uWissel"),
    ("Nachtvenster auto: van", "Car night window: from", "Nachtfenster Auto: von"),
    ("Nachtvenster auto: tot", "Car night window: to", "Nachtfenster Auto: bis"),
    ("Buiten de uren die je hier kiest, krijgt de auto niets. Ze staan los van de uren waarin je stroom goedkoper is.", "Outside the hours you choose here, the car gets nothing. They are separate from the hours in which your electricity is cheaper.", "Außerhalb der Stunden, die du hier wählst, bekommt das Auto nichts. Sie sind unabhängig von den Stunden, in denen dein Strom günstiger ist."),
    ("Auto uit thuisbatterij (knop in het menu)", "Car from home battery (button in the menu)", "Auto aus Heimspeicher (Schaltfläche im Menü)"),
    ("Batterijen afwisselen (tegel in Instellingen)", "Alternate batteries (tile in Settings)", "Batterien abwechseln (Kachel in den Einstellungen)"),
    ("Je auto krijgt 's nachts stroom uit de thuisbatterij, als de zon die de volgende dag weer aanvult. Dat werkt alleen als Pro op Sturen staat en EV-Control Pro de auto dan laat laden. Staat dit uit of staat Pro op Schaduw, dan laat Pro alleen zien wat er had gekund.", "Your car gets power from the home battery at night, if the sun tops it up again the next day. This only works when Pro is on Steer and EV-Control Pro lets the car charge then. If this is off or Pro is on Shadow, Pro only shows what would have been possible.", "Dein Auto bekommt nachts Strom aus der Heimbatterie, wenn die Sonne sie am nächsten Tag wieder auffüllt. Das geht nur, wenn Pro auf Steuern steht und EV-Control Pro das Auto dann laden lässt. Ist dies aus oder steht Pro auf Schatten, zeigt Pro nur, was möglich gewesen wäre."),
    ("Onderdelen die Pro nog uitprobeert. Met de schakelaar bepaal je of zo'n onderdeel in het menu staat. Alleen het menu verandert: het onderdeel zelf blijft werken. Staat een schakelaar uit, dan verdwijnt de knop of tegel; zet je hem weer aan, dan is hij terug. Uitzondering: bij Auto uit thuisbatterij zet de schakelaar ook het sturen aan. "
     "Experimenten nu: de knop Auto uit thuisbatterij en de tegel Batterijen afwisselen.",
     "Parts that Pro is still trying out. With the switch you decide whether such a part is in the menu. Only the menu changes: the part itself keeps working. If a switch is off, the button or tile disappears; switch it on again and it is back. Exception: with Car from home battery the switch also turns the steering on. "
     "Experiments now: the button Car from home battery and the tile Alternate batteries.",
     "Teile, die Pro noch ausprobiert. Mit dem Schalter bestimmst du, ob ein solcher Teil im Menü steht. Nur das Menü ändert sich: der Teil selbst arbeitet weiter. Ist ein Schalter aus, verschwindet die Schaltfläche oder Kachel; schaltest du ihn wieder an, ist sie zurück. Ausnahme: bei Auto aus Heimspeicher schaltet der Schalter auch das Steuern ein. "
     "Experimente jetzt: die Schaltfläche Auto aus Heimspeicher und die Kachel Batterien abwechseln."),
    ("**Nul op de Meter** betekent: de batterij geeft of neemt precies zoveel stroom dat je bijna niets van het net haalt en bijna niets teruglevert. Voorbeeld: je huis vraagt 600 W, dan geeft de batterij 600 W.\n\nHelemaal nul lukt nooit. Zet je een waterkoker aan, dan merkt Pro dat pas als hij aan staat. Je meter schommelt dan even, en dat is normaal.",
     "**Zero Grid** means: the battery gives or takes exactly so much power that you take almost nothing from the grid and feed in almost nothing. Example: your house asks for 600 W, then the battery gives 600 W.\n\nExactly zero never works out. If you switch on a kettle, Pro only notices once it is on. Your meter then swings for a moment, and that is normal.",
     "**Null am Zähler** bedeutet: die Batterie gibt oder nimmt genau so viel Strom, dass du fast nichts aus dem Netz holst und fast nichts einspeist. Beispiel: dein Haus verlangt 600 W, dann gibt die Batterie 600 W.\n\nGenau null gelingt nie. Schaltest du einen Wasserkocher ein, merkt Pro das erst, wenn er an ist. Dein Zähler schwankt dann kurz, und das ist normal."),
    # ---- de knop Terug naar standaard
    ("Terug naar standaard", "Back to standard", "Zurück zum Standard"),
    ("Zet alle instellingen van {naam} terug op de waarden die Pro zelf kiest.", "Puts all settings of {naam} back on the values Pro chooses itself.", "Setzt alle Einstellungen von {naam} auf die Werte zurück, die Pro selbst wählt."),
    ("Alle instellingen van {naam} terugzetten naar de standaardwaarden?", "Put all settings of {naam} back to the standard values?", "Alle Einstellungen von {naam} auf die Standardwerte zurücksetzen?"),
    (" Je eigen contractgegevens gaan daarmee verloren.", " Your own contract details will be lost.", " Deine eigenen Vertragsdaten gehen dabei verloren."),
    # ---- het contractmodel: de onderdelen
    ("Leverancier", "Supplier", "Lieferant"),
    ("@uLev",
     "@uLev",
     "@uLev"),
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
    ("[[vast:Zet dit aan als je stroomprijs vast is, maar je voor teruglevering de beursprijs krijgt. Pro kijkt dan elk kwartier wat je krijgt: de beursprijs zonder btw, met het deel en het bedrag die je hieronder invult. Wat je zelf voor stroom betaalt, blijft gelijk.]]",
     "[[vast:Switch this on if your electricity price is fixed, but feed-in is paid at the exchange price. Pro then looks every quarter at what you get: the exchange price without VAT, with the share and the amount you enter below. What you pay for electricity yourself stays the same.]]",
     "[[vast:Schalte dies ein, wenn dein Strompreis fest ist, du für die Einspeisung aber den Börsenpreis bekommst. Pro schaut dann jede Viertelstunde, was du bekommst: den Börsenpreis ohne MwSt., mit dem Anteil und dem Betrag, die du unten einträgst. Was du selbst für Strom zahlst, bleibt gleich.]]"),
    ("[[vast:Het deel van de beursprijs dat je krijgt. 1,00 is de hele beursprijs, 0,94 is 94 %. Voorbeeld: bij 0,94 en een beursprijs van 10 ct krijg je 9,4 ct. Je vindt dit in de voorwaarden van je contract.]]",
     "[[vast:The share of the exchange price that you get. 1.00 is the whole exchange price, 0.94 is 94 %. Example: with 0.94 and an exchange price of 10 ct you get 9.4 ct. You find this in the terms of your contract.]]",
     "[[vast:Der Anteil am Börsenpreis, den du bekommst. 1,00 ist der ganze Börsenpreis, 0,94 sind 94 %. Beispiel: bei 0,94 und einem Börsenpreis von 10 ct bekommst du 9,4 ct. Du findest das in den Bedingungen deines Vertrags.]]"),
    ("[[vast:Het bedrag in cent dat er voor elke kWh bij komt, of met een min eraf gaat, bijvoorbeeld −1,133. Kom je daarmee onder nul, dan levert de batterij niet terug. Zonnestroom die je over hebt, gaat dan de batterij in.]]",
     "[[vast:The amount in cents that is added for every kWh, or taken off with a minus, for example −1.133. If that brings you below zero, the battery does not feed in. Solar power you have left over then goes into the battery.]]",
     "[[vast:Der Betrag in Cent, der für jede kWh dazukommt oder mit einem Minus abgezogen wird, zum Beispiel −1,133. Kommst du damit unter null, speist die Batterie nicht ein. Übriger Solarstrom geht dann in die Batterie.]]"),
    ("Duitsland: vaste vergoeding en invoedgrens", "Germany: fixed compensation and feed-in limit", "Deutschland: feste Vergütung und Einspeisegrenze"),
    ("Regio in België", "Region in Belgium", "Region in Belgien"),
    ("Capaciteitstarief Vlaanderen", "Capacity tariff Flanders", "Kapazitätstarif Flandern"),
    ("Vaste vergoeding", "Fixed fee", "Feste Gebühr"),
    ("Pro toont alleen wat bij jouw land en contract hoort. Met deze schakelaar zie je alles.",
     "Pro only shows what belongs to your country and contract. With this switch you see everything.",
     "Pro zeigt nur, was zu deinem Land und Vertrag gehört. Mit diesem Schalter siehst du alles."),
    ("Dynamisch: de prijs wisselt per kwartier met de marktprijs. Variabel: een prijs die de leverancier per periode aanpast; Pro rekent met de prijs die jij invult en jij houdt hem bij. Vast: een prijs voor de hele looptijd.",
     "Dynamic: the price changes every quarter with the market price. Variable: a price that the supplier adjusts per period; Pro calculates with the price you enter and you keep it up to date. Fixed: one price for the whole term.",
     "Dynamisch: der Preis wechselt alle 15 Minuten mit dem Marktpreis. Variabel: ein Preis, den der Lieferant pro Zeitraum anpasst; Pro rechnet mit dem Preis, den du einträgst, und du hältst ihn aktuell. Fest: ein Preis für die gesamte Laufzeit."),
    ("Rekent je netbeheerder in drukke uren meer dan in rustige uren? Zet dit dan aan en vul beide bedragen in. Pro telt ze op bij je stroomprijs en laadt dus liever in de rustige uren. Voorbeeld: 8 ct per kWh in de drukke uren en 3 ct daarbuiten.",
     "Does your grid operator charge more in busy hours than in quiet hours? Switch this on and enter both amounts. Pro adds them to your electricity price and so prefers to charge in the quiet hours. Example: 8 ct per kWh in the busy hours and 3 ct outside them.",
     "Berechnet dein Netzbetreiber in vollen Stunden mehr als in ruhigen Stunden? Schalte dies ein und trage beide Beträge ein. Pro zählt sie zu deinem Strompreis und lädt darum lieber in den ruhigen Stunden. Beispiel: 8 ct je kWh in den vollen Stunden und 3 ct außerhalb."),
    ("Waarover je betaald wordt", "What you are paid on", "Worauf du bezahlt wirst"),
    ("[[dyn:**Automatisch**: Pro kiest wat bij je land hoort.\n\n**Marktprijs**: je krijgt de beursprijs.\n\n**Toeslag**: de beursprijs, met een vast bedrag erbij of eraf.\n\n**Maandindex**: de hele maand hetzelfde bedrag.\n\n**Vast bedrag**: altijd hetzelfde bedrag per kWh.\n\n**Afnameprijs zonder energiebelasting**: de beursprijs met btw, plus of min het bedrag dat je hieronder invult.[[nl: Tot je eigen verbruik krijg je ook de energiebelasting terug (salderen).\n\nSalderen stopt op 1-1-2027. Daarna vergoedt je leverancier tot 2030 minstens 50 % van het kale leveringstarief: de stroomprijs zonder belasting.]]]]",
     "[[dyn:**Automatic**: Pro chooses what belongs to your country.\n\n**Market price**: you get the exchange price.\n\n**Add-on**: the exchange price, with a fixed amount added or taken off.\n\n**Monthly index**: the same amount all month.\n\n**Fixed amount**: always the same amount per kWh.\n\n**Purchase price without energy tax**: the exchange price with VAT, plus or minus the amount you enter below.[[nl: Up to your own use you also get the energy tax back (net metering).\n\nNet metering stops on 1-1-2027. After that your supplier pays at least 50 % of the bare supply tariff until 2030: the electricity price without tax.]]]]",
     "[[dyn:**Automatisch**: Pro wählt, was zu deinem Land gehört.\n\n**Marktpreis**: du bekommst den Börsenpreis.\n\n**Zuschlag**: der Börsenpreis, mit einem festen Betrag dazu oder weniger.\n\n**Monatsindex**: den ganzen Monat derselbe Betrag.\n\n**Fester Betrag**: immer derselbe Betrag pro kWh.\n\n**Bezugspreis ohne Energiesteuer**: der Börsenpreis mit MwSt., plus oder minus den Betrag, den du unten einträgst.[[nl: Bis zu deinem eigenen Verbrauch bekommst du auch die Energiesteuer zurück (Saldierung).\n\nDie Saldierung endet am 1.1.2027. Danach vergütet dein Anbieter bis 2030 mindestens 50 % des reinen Liefertarifs: den Strompreis ohne Steuer.]]]]"),
    ("Sommige leveranciers geven tot een aantal kWh per jaar een ander bedrag dan daarna. Vul dat aantal hier in. Voorbeeld: tot 5.000 kWh krijg je 3 ct extra en daarna 1 ct. Krijg je altijd hetzelfde bedrag, laat dit dan op 0.",
     "Some suppliers pay a different amount up to a number of kWh per year than after that. Enter that number here. Example: up to 5,000 kWh you get 3 ct extra and after that 1 ct. If you always get the same amount, leave this at 0.",
     "Manche Anbieter zahlen bis zu einer Anzahl kWh im Jahr einen anderen Betrag als danach. Trage diese Anzahl hier ein. Beispiel: bis 5.000 kWh bekommst du 3 ct extra und danach 1 ct. Bekommst du immer denselben Betrag, lass dies auf 0."),
    ("@uPct",
     "@uPct",
     "@uPct"),
    ("Bij jouw contract krijg je de hele maand hetzelfde bedrag per kWh. Vul dat hier in, bijvoorbeeld 7 ct. Pro kan het niet zelf opzoeken: neem het laatste bedrag dat je leverancier noemt.",
     "With your contract you get the same amount per kWh all month. Enter it here, for example 7 ct. Pro cannot look it up by itself: use the last amount your supplier mentions.",
     "Bei deinem Vertrag bekommst du den ganzen Monat denselben Betrag je kWh. Trage ihn hier ein, zum Beispiel 7 ct. Pro kann ihn nicht selbst nachschlagen: nimm den letzten Betrag, den dein Anbieter nennt."),
    ("Het vaste bedrag dat je voor elke teruggeleverde kWh krijgt, bijvoorbeeld 7,8 ct.[[de: In Duitsland heet dit de EEG-vergoeding.]]", "The fixed amount you get for every kWh you feed in, for example 7.8 ct.[[de: In Germany this is called the EEG compensation.]]", "Der feste Betrag, den du für jede eingespeiste kWh bekommst, zum Beispiel 7,8 ct.[[de: In Deutschland heißt das die EEG-Vergütung.]]"),
    ("Bonus op de teruglevering", "Bonus on the feed-in", "Bonus auf die Einspeisung"),
    ("Bonus gebruiken", "Use the bonus", "Bonus verwenden"),
    ("Bonus in procent", "Bonus in percent", "Bonus in Prozent"),
    ("Wanneer geldt de bonus", "When the bonus applies", "Wann der Bonus gilt"),
    ("Sommige leveranciers geven overdag een percentage extra op wat je teruglevert. Voorbeeld: bij 10 % bonus en een prijs van 8 ct krijg je 8,8 ct. De bonus geldt van zonsopkomst tot zonsondergang (die tijden weet Pro zelf) of in uren die jij kiest.",
     "Some suppliers pay a percentage extra on what you feed in during the day. Example: with a 10 % bonus and a price of 8 ct you get 8.8 ct. The bonus applies from sunrise to sunset (Pro knows those times itself) or in hours you choose.",
     "Manche Anbieter zahlen tagsüber einen Prozentsatz extra auf das, was du einspeist. Beispiel: bei 10 % Bonus und einem Preis von 8 ct bekommst du 8,8 ct. Der Bonus gilt von Sonnenaufgang bis Sonnenuntergang (diese Zeiten kennt Pro selbst) oder in Stunden, die du wählst."),
    ("Aan: geen bonus als de prijs onder nul is. Uit: de bonus telt altijd.",
     "On: no bonus when the price is below zero. Off: the bonus always counts.",
     "An: kein Bonus, wenn der Preis unter null liegt. Aus: der Bonus zählt immer."),
    ("Na zoveel kWh in een jaar stopt de bonus. 0 is geen grens.",
     "After this many kWh in a year the bonus stops. 0 is no limit.",
     "Nach so vielen kWh in einem Jahr endet der Bonus. 0 ist keine Grenze."),
    ("Kalenderjaar telt vanaf 1 januari, contractjaar vanaf de dag dat je contract begon.",
     "Calendar year counts from 1 January, contract year from the day your contract started.",
     "Kalenderjahr zählt ab dem 1. Januar, Vertragsjahr ab dem Tag, an dem dein Vertrag begann."),
    ("Pro telt zelf wat je teruglevert, vanaf de dag dat je met Pro begon. Leverde je dit jaar daarvoor al terug, vul dat dan hier in. Voorbeeld: staat er op je eerste dag al 1.200 kWh voor dit jaar op de teller, dan is dat 1200.[[zonneplan: Bij Zonneplan vult Pro dit zelf in met de sensor Teruggeleverd dit jaar. Die telt ook wat je in het donker teruglevert, dus het getal kan iets te hoog zijn. Je kunt het aanpassen.]]",
     "Pro counts what you feed in by itself, from the day you started with Pro. If you already fed in this year before that, enter it here. Example: if the counter already shows 1,200 kWh for this year on your first day, that is 1200.[[zonneplan: With Zonneplan, Pro fills this in itself from the sensor for what was fed in this year. That sensor also counts what you feed in after dark, so the number can be a bit high. You can change it.]]",
     "Pro zählt selbst, was du einspeist, ab dem Tag, an dem du mit Pro begonnen hast. Hast du dieses Jahr davor schon eingespeist, trage das hier ein. Beispiel: zeigt der Zähler an deinem ersten Tag schon 1.200 kWh für dieses Jahr, dann sind das 1200.[[zonneplan: Bei Zonneplan trägt Pro das selbst ein, mit dem Sensor „Dieses Jahr eingespeist“. Der zählt auch mit, was du im Dunkeln einspeist, die Zahl kann also etwas zu hoch sein. Du kannst sie ändern.]]"),
    ("Is de prijs hoger dan dit bedrag, dan krijg je de bonus alleen over dit bedrag. 0 is geen maximum.",
     "If the price is higher than this amount, you only get the bonus on this amount. 0 is no maximum.",
     "Ist der Preis höher als dieser Betrag, bekommst du den Bonus nur auf diesen Betrag. 0 ist kein Maximum."),
    ("Aan (standaard): ook stroom uit je batterij krijgt de bonus, want de meter ziet het verschil niet. Uit: alleen zonnestroom die je over hebt.",
     "On (default): energy from your battery gets the bonus too, because the meter does not see the difference. Off: only solar power you have left over.",
     "An (Standard): auch Strom aus deiner Batterie bekommt den Bonus, denn der Zähler sieht den Unterschied nicht. Aus: nur übriger Solarstrom."),
    ("Soms spreekt je leverancier af dat je nooit minder krijgt dan een bepaald bedrag. Voorbeeld: dat bedrag is 1 ct en de beursprijs zakt naar −3 ct. Dan krijg je toch 1 ct.",
     "Sometimes your supplier agrees that you never get less than a certain amount. Example: that amount is 1 ct and the exchange price drops to −3 ct. You then still get 1 ct.",
     "Manchmal sichert dir dein Anbieter zu, dass du nie weniger als einen bestimmten Betrag bekommst. Beispiel: dieser Betrag ist 1 ct und der Börsenpreis fällt auf −3 ct. Dann bekommst du trotzdem 1 ct."),
    ("Dit geldt voor nieuwe installaties. Is de beursprijs onder nul, dan krijg je in dat kwartier niets voor teruglevering.", "This applies to new installations. If the exchange price is below zero, you get nothing for feed-in in that quarter.", "Das gilt für neue Anlagen. Liegt der Börsenpreis unter null, bekommst du in dieser Viertelstunde nichts für die Einspeisung."),
    ("Soms mag je maar een deel terugleveren van wat je panelen kunnen; bij nieuwe installaties is dat 60 %. Voorbeeld: met 10 kWp aan panelen mag je dan hooguit 6 kW terugleveren. 100 is geen grens.",
     "Sometimes you may only feed in part of what your panels can make; for new installations that is 60 %. Example: with 10 kWp of panels you may then feed in at most 6 kW. 100 is no limit.",
     "Manchmal darfst du nur einen Teil dessen einspeisen, was deine Module können; bei neuen Anlagen sind das 60 %. Beispiel: mit 10 kWp Modulen darfst du dann höchstens 6 kW einspeisen. 100 ist keine Grenze."),
    ("@uKwp",
     "@uKwp",
     "@uKwp"),
    ("geen plafond", "no limit", "keine Obergrenze"),
    ("Regio", "Region", "Region"),
    ("@uVl",
     "@uVl",
     "@uVl"),
    ("Het vaste bedrag dat je leverancier elke maand rekent, hoeveel stroom je ook gebruikt. Pro doet er niets anders door; het staat hier alleen zodat je alles bij elkaar hebt.",
     "The fixed amount your supplier charges every month, however much electricity you use. It changes nothing in what Pro does; it is only here so you have everything together.",
     "Der feste Betrag, den dein Anbieter jeden Monat berechnet, egal wie viel Strom du verbrauchst. Er ändert nichts an dem, was Pro tut; er steht nur hier, damit du alles beisammen hast."),
    ("Hier staat wat je betaalt voor stroom en wat je krijgt als je teruglevert. Kies eerst je leverancier; Pro vult dan de bedragen in. Je ziet alleen wat bij jouw land en contract hoort. Kloppen de bedragen, dan kiest Pro de beste momenten om te laden.",
     "Here you see what you pay for electricity and what you get when you feed in. Choose your supplier first; Pro then fills in the amounts. You only see what belongs to your country and contract. When the amounts are right, Pro picks the best moments to charge.",
     "Hier steht, was du für Strom zahlst und was du bekommst, wenn du einspeist. Wähle zuerst deinen Anbieter; Pro trägt dann die Beträge ein. Du siehst nur, was zu deinem Land und Vertrag gehört. Stimmen die Beträge, wählt Pro die besten Momente zum Laden."),
    # ---- de leveranciersprofielen: alleen de notities (de naam is de sleutel en blijft)
    ("De bonus geldt alleen als Slim Terugleveren aanstaat.", "The bonus only counts when Slim Terugleveren is on.", "Der Bonus gilt nur, wenn Slim Terugleveren eingeschaltet ist."),
    ("Dit contract begint in 2027.", "This contract starts in 2027.", "Dieser Vertrag beginnt 2027."),
    ("Niets krijgen bij een negatieve beursprijs geldt voor nieuwe installaties.", "Getting nothing at a negative market price applies to new installations.", "Nichts bei negativem Börsenpreis gilt für neue Anlagen."),
    (_ONZEKER_NL, _ONZEKER_EN, _ONZEKER_DE),
    ("Het percentage is ongeveer 15 procent en geldt alleen als Slim Terugleveren aanstaat. " + _ONZEKER_NL, "The percentage is about 15 percent and only applies when Slim Terugleveren is on. " + _ONZEKER_EN,
     "Der Prozentsatz beträgt etwa 15 Prozent und gilt nur, wenn Slim Terugleveren an ist. " + _ONZEKER_DE),
    ("Tot en met 31-12-2026 is de teruglevering de afnameprijs zonder energiebelasting, met de energiebelasting erbij tot je eigen verbruik (salderen). Vanaf 1-1-2027 krijg je de kale marktprijs zonder btw. Tussen zonsopkomst en zonsondergang, tot 7500 kWh per jaar, komt daar de inkoopvergoeding zonder btw (1,65 cent) bij, en 10 procent over het totaal als dat positief is. Van 2027 tot en met 2029 krijg je minstens de helft van marktprijs plus inkoopvergoeding, behalve als de marktprijs negatief is.", "Up to and including 31-12-2026 feed-in is the purchase price without energy tax, with the energy tax added up to your own consumption (net metering). From 1-1-2027 you get the bare market price without VAT. Between sunrise and sunset, up to 7500 kWh a year, the purchase fee without VAT (1.65 cents) is added, plus 10 percent over the total when that is positive. From 2027 up to and including 2029 you get at least half of the market price plus purchase fee, except when the market price is negative.",
     "Bis einschließlich 31.12.2026 ist die Einspeisung der Bezugspreis ohne Energiesteuer, mit der Energiesteuer dazu bis zu deinem eigenen Verbrauch (Saldierung). Ab dem 1.1.2027 bekommst du den reinen Marktpreis ohne MwSt. Zwischen Sonnenaufgang und Sonnenuntergang, bis 7500 kWh pro Jahr, kommt die Einkaufsvergütung ohne MwSt. (1,65 Cent) dazu, und 10 Prozent auf die Summe, wenn sie positiv ist. Von 2027 bis einschließlich 2029 bekommst du mindestens die Hälfte von Marktpreis plus Einkaufsvergütung, außer wenn der Marktpreis negativ ist."),
    ("Het contract begint in 2027; de bonus is over de basis tot hoogstens 0,20 per kWh.", "The contract starts in 2027; the bonus is over the basis up to at most 0.20 per kWh.", "Der Vertrag beginnt 2027; der Bonus gilt auf die Basis bis höchstens 0,20 pro kWh."),
    ("De toeslag geldt tot 5000 kWh teruglevering per jaar, daarboven de lagere waarde. " + _ONZEKER_NL, "The add-on applies up to 5000 kWh of feed-in per year, above that the lower value. " + _ONZEKER_EN,
     "Der Zuschlag gilt bis 5000 kWh Einspeisung pro Jahr, darüber der niedrigere Wert. " + _ONZEKER_DE),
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
    ("@uSoort",
     "@uSoort",
     "@uSoort"),
    ("Door Pro ingevuld", "Filled in by Pro", "Von Pro ausgefüllt"),
    ("land, prijsbasis, btw en energiebelasting", "country, price basis, VAT and energy tax", "Land, Preisbasis, MwSt. und Energiesteuer"),
    ("Dit vult Pro zelf in: je land, de btw, de belasting van dit jaar, en of je prijsbron al de hele prijs geeft. Pas het alleen aan als het bij jou echt anders is. Dan staat er eigen waarde bij.",
     "Pro fills this in itself: your country, the VAT, this year's tax, and whether your price source already gives the full price. Only change it if it is really different for you. It then says own value.",
     "Das trägt Pro selbst ein: dein Land, die MwSt., die Steuer dieses Jahres und ob deine Preisquelle schon den ganzen Preis liefert. Ändere es nur, wenn es bei dir wirklich anders ist. Dann steht dort eigener Wert."),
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

    def f(s):
        return tab.get(s, s)
    f.taal = lang
    return f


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
