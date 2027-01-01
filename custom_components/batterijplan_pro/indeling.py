"""De indeling van de instellingen : negen tegels per onderwerp, elk met drie lagen. Alleen gegevens en het samenvoegen ervan; geen scherm, geen sturing.

Wat hier staat: welke regel in welke tegel en op welke laag staat, hoe hij heet, waarmee je hem vindt en wat er per blok teruggaat naar de standaard. Wat hier NIET staat: grenzen, keuzes, uitleg en
voorwaarden van een instelling. Die komen uit de rijen die ``dashboard.py`` en ``tegels.py`` al maken; ``maak`` zet die rijen ongewijzigd onder de sleutel ``rijen`` in de kaart en de kaart zoekt ze op
naam op. Zo is er een bron voor elke instelling en blijven dashboards van vroeger met de oude tegels werken.

``mtX`` in een sleutel = per batterij. ``nrs`` = het nummer uit de bouwspec (alleen voor de test). ``laag``: zicht (meteen zichtbaar), meer, pro (doet Pro zelf). ``wanneer``: wanneer de regel er is, naast de
voorwaarden die de rij zelf al heeft; ``reden_weg`` zegt met Toon alles of na zoeken waarom hij nu niet geldt. ``stil``: {sleutel: waarde} waarbij de regel niets doet; kent Pro het contract en staat alles zo,
dan hoort de regel niet bij dit contract en staat hij alleen onder Toon alles. ``telt`` False: hoort bij een blok, is geen regel in de telling. ``exp``: experiment, blauwe rand. ``nodig``: wat er in het venster staat als het experiment hier nog niet kan, met ``nodig_naar`` de regel waar je dat regelt.

"""
from __future__ import annotations

import re
from typing import Any

try:
    from . import const as C
    from . import fasegrens as FG
    from . import tegels_tekst as TT
except ImportError:  # standalone tests import this module without the package
    import const as C  # type: ignore[no-redef]
    import fasegrens as FG  # type: ignore[no-redef]
    import tegels_tekst as TT  # type: ignore[no-redef]

ELEMENT = "custom:batterijplanpro-indeling"
LANGS = ("nl", "en", "de")


class T(tuple):
    """Een tekst in de drie talen van het scherm: (Nederlands, Engels, Duits)."""

    def __new__(cls, nl: str, en: str, de: str) -> "T":
        return super().__new__(cls, (nl, en, de))


TEGELS: list[dict[str, Any]] = [
    {"id": "batterijen", "breed": 760, "naam": T("Batterijen", "Batteries", "Batterien"),
     "sub": T("Sturen, hoe laag en hoe hoog, reserve, slijtage", "Steering, how low and how high, reserve, wear", "Steuern, wie tief und wie hoch, Reserve, Verschleiß")},
    {"id": "contract", "naam": T("Contract en prijzen", "Contract and prices", "Vertrag und Preise"),
     "sub": T("Leverancier, tarieven, teruglevering, prijsbron", "Supplier, rates, feed-in, price source", "Lieferant, Tarife, Einspeisung, Preisquelle"),
     "meer": T("Klopt er iets niet?", "Is something not right?", "Stimmt etwas nicht?")},
    {"id": "meter", "naam": T("Meter en zon", "Meter and solar", "Zähler und Solar"),
     "sub": T("Slimme meter, zonnepanelen, zonvoorspelling", "Smart meter, solar panels, solar forecast", "Stromzähler, Solaranlage, Solarprognose")},
    {"id": "mag", "naam": T("Sturen en regels", "Control and rules", "Steuern und Regeln"),
     "sub": T("Laden van het net, terugleveren, afwezig, Nul op de Meter", "Charging from the grid, feeding in, away, Zero Grid", "Laden aus dem Netz, Einspeisen, abwesend, Null am Zähler")},
    {"id": "auto", "naam": T("EV en grootverbruikers", "EV and large consumers", "E-Auto und Großverbraucher"),
     "sub": T("Laadpaal, wat de batterij doet als de auto laadt, warmtepomp", "Charger, what the battery does while the car charges, heat pump", "Ladestation, was die Batterie tut, wenn das Auto lädt, Wärmepumpe")},
    {"id": "meldingen", "naam": T("Meldingen", "Notifications", "Benachrichtigungen"),
     "sub": T("Telefoons, type meldingen, dagelijkse update", "Phones, types of notifications, daily update", "Telefone, Benachrichtigungstypen, tägliches Update")},
    {"id": "aansluiting", "naam": T("Aansluiting", "Grid connection", "Anschluss"),
     "sub": T("Fasen, zekering, piekafvlakking in Vlaanderen", "Phases, fuse, peak shaving in Flanders", "Phasen, Sicherung, Spitzenkappung in Flandern")},
    {"id": "systeem", "naam": T("Systeem", "System", "System"),
     "sub": T("EMS, back-up, eerste start", "EMS, back-up, first start", "EMS, Sicherung, erster Start")},
    {"id": "experimenten", "exp": True, "naam": T("Experimenten", "Experiments", "Experimente"),  # de negende tegel: hij staat er altijd
     "sub": T("Nieuwe functies om te proberen. Standaard uit.", "New features to try. Off by default.", "Neue Funktionen zum Ausprobieren. Standardmäßig aus."),
     "intro": T("Nieuwe functies om te proberen. Ze werken, maar kunnen nog veranderen. Bevalt er een niet, zet hem dan gewoon weer uit.", "New features to try. They work, but can still change. If you do not like one, just switch it off again.",
                "Neue Funktionen zum Ausprobieren. Sie funktionieren, können sich aber noch ändern. Gefällt dir eine nicht, schalte sie einfach wieder aus.")},
]


# De drie lagen van een tegel, in deze volgorde. De laag Meer heet bij Contract en prijzen "Klopt er iets niet?" (``meer`` van de tegel).
LAGEN: dict[str, T] = {
    "zicht": T("Meteen zichtbaar", "Visible right away", "Sofort sichtbar"),
    "meer": T("Meer", "More", "Mehr"),
    "pro": T("Doet Pro zelf", "Pro does this itself", "Macht Pro selbst"),
}


def r(id_: str, tegel: str, laag: str, naam: T, nrs: list[int], velden: list[str], **kw: Any) -> dict[str, Any]:
    return {"id": id_, "tegel": tegel, "laag": laag, "naam": naam, "nrs": nrs, "velden": velden, **kw}


Z, M, P = "zicht", "meer", "pro"
_VL_WEG = T("Alleen in België.", "Only in Belgium.", "Nur in Belgien.")
_VLA_WEG = T("Alleen in Vlaanderen.", "Only in Flanders.", "Nur in Flandern.")
_DYN_WEG = T("Alleen bij een dynamisch contract.", "Only with a dynamic contract.", "Nur bei einem dynamischen Vertrag.")
_EMS_WEG = T("Alleen nodig als EMS aanstaat.", "Only needed when the EMS is on.", "Nur nötig, wenn das EMS an ist.")
_BALK = T("Staat ook in de knoppenbalk.", "Also in the button bar.", "Steht auch in der Schaltflächenleiste.")

REGELS: list[dict[str, Any]] = [
    # ---- Contract en prijzen
    r("c_lev", "contract", Z, T("Leverancier", "Supplier", "Lieferant"), [2, 3], ["leverancier"], vorm="leverancier", altijd=True, acties=["A10"],
      hint=T("Kies uit de lijst, of typ zelf een naam.", "Choose from the list, or type a name yourself.", "Wähle aus der Liste oder tippe selbst einen Namen."),
      zoek=T("energieleverancier profiel", "energy supplier profile", "Energielieferant Profil Anbieter")),
    # een vraag met drie knoppen in plaats van Vast of dynamisch en Vast of variabel; de twee instellingen blijven bestaan en worden samen geschreven
    r("c_soort", "contract", Z, T("Soort contract", "Kind of contract", "Art des Vertrags"), [1, 5], ["contract_soort", "vast_soort"], vorm="soort", altijd=True,
      info=T("@uSoort",
             "@uSoort",
             "@uSoort"),
      zoek=T("vast variabel dynamisch", "fixed variable dynamic", "fest variabel dynamisch")),
    r("c_start", "contract", Z, T("Ingangsdatum", "Start date", "Startdatum"), [4], ["contract_start"], zoek=T("begin contractjaar", "begin contract year", "Beginn Vertragsjahr")),
    r("c_tarief", "contract", Z, T("Enkel of dubbel tarief", "Single or dual rate", "Ein- oder Zweitarif"), [6], ["tarief"]),
    r("c_prijs", "contract", Z, T("Je prijs, of normaal- en daltarief", "Your price, or normal and off-peak rate", "Dein Preis, oder Normal- und Niedertarif"), [7, 8, 9], ["prijs_vast", "prijs_dag", "prijs_nacht"], grijs_weg=True,
      zoek=T("stroomprijs kwh", "electricity price kwh", "Strompreis kWh")),
    r("c_terug", "contract", Z, T("Terugleververgoeding", "Feed-in price", "Einspeisevergütung"), [12], ["terugleverprijs_vast"], vorm="terugvast"),
    r("c_dal", "contract", M, T("Daluren van en tot", "Off-peak hours from and until", "Niedertarifzeiten von und bis"), [10, 11], ["daluren_van", "daluren_tot"], zoek=T("nachttarief laagtarief", "night rate low rate", "Nachttarif Schwachlast")),
    r("c_opslag", "contract", M, T("Inkoopvergoeding", "Purchase fee", "Einkaufsaufschlag"), [14], ["opslag"],
      hint=T("Wat je leverancier per kWh bovenop de beursprijs rekent, zonder btw.", "What your supplier charges per kWh on top of the market price, without VAT.", "Was dein Anbieter pro kWh auf den Börsenpreis aufschlägt, ohne MwSt."),
      zoek=T("inkoopopslag opslag bij afname", "purchase mark-up on consumption", "Aufschlag beim Bezug")),
    r("c_factor", "contract", M, T("Welk deel van de beursprijs je betaalt", "Which part of the market price you pay", "Welchen Teil des Börsenpreises du zahlst"), [15], ["marktprijs_factor"], stil={"marktprijs_factor": 1},
      hint=T("1 is de hele beursprijs, 0,94 is 94 procent.", "1 is the whole market price, 0.94 is 94 percent.", "1 ist der ganze Börsenpreis, 0,94 sind 94 Prozent."), zoek=T("factor bij afname", "factor on consumption", "Faktor beim Bezug")),
    r("c_net", "contract", M, T("Nettarief dat per uur verschilt", "Network tariff that differs per hour", "Netzentgelt, das sich je Stunde ändert"), [21, 22, 23, 24, 25], ["nettarief_aan", "nettarief_hoog", "nettarief_laag", "nettarief_van", "nettarief_tot"],
      zoek=T("tijdsafhankelijk nettarief netbeheerder wallonië modul 3", "time-dependent network tariff grid operator wallonia module 3", "zeitabhängiges Netzentgelt Netzbetreiber Wallonien Modul 3")),
    r("c_tbasis", "contract", M, T("Waarover je teruglevering betaald krijgt", "What your feed-in is paid on", "Wonach deine Einspeisung bezahlt wird"), [26, 32], ["teruglever_basis", "teruglever_volgt_beurs"],
      zoek=T("beurs marktprijs basis", "exchange market price basis", "Börse Marktpreis Basis")),
    r("c_topslag", "contract", M, T("Bedrag erbij of eraf bij teruglevering", "Amount added or taken off for feed-in", "Betrag dazu oder ab bei Einspeisung"), [27, 34], ["teruglever_toeslag", "teruglever_opslag_ct"],
      hint=T("Altijd in centen per kWh. Min = kosten.", "Always in cents per kWh. Minus = costs.", "Immer in Cent pro kWh. Minus = Kosten."), zoek=T("terugleverkosten toeslag opslag", "feed-in costs surcharge add-on", "Einspeisekosten Aufschlag Zuschlag")),
    r("c_tfactor", "contract", M, T("Welk deel van de beursprijs je terugkrijgt", "Which part of the market price you get back", "Welchen Teil des Börsenpreises du zurückbekommst"), [28, 33], ["marktprijs_factor_terug", "teruglever_factor"],
      stil={"marktprijs_factor_terug": 1, "teruglever_factor": 1}, hint=T("1 is de hele beursprijs, 0,94 is 94 procent.", "1 is the whole market price, 0.94 is 94 percent.", "1 ist der ganze Börsenpreis, 0,94 sind 94 Prozent."),
      zoek=T("teruglevering factor", "feed-in factor", "Einspeisung Faktor")),
    r("c_tpct", "contract", M, T("Percentage erbij bij teruglevering", "Percentage added for feed-in", "Prozentsatz dazu bei Einspeisung"), [29], ["teruglever_opslag_pct"], stil={"teruglever_opslag_pct": 0}),
    r("c_ttrap", "contract", M, T("Ander bedrag boven een aantal kWh per jaar", "Other amount above a number of kWh per year", "Anderer Betrag ab einer Anzahl kWh pro Jahr"), [30, 31], ["toeslag_trap_kwh", "toeslag_boven"], vorm="trap", stil={"toeslag_trap_kwh": 0},
      zoek=T("teruglevering grens plafond trap", "feed-in limit cap step", "Einspeisung Grenze Obergrenze Staffel")),
    r("c_maand", "contract", M, T("Maandprijs voor teruglevering", "Monthly price for feed-in", "Monatspreis für Einspeisung"), [35], ["teruglever_maandindex"],
      hint=T("Vul elke maand de prijs van je leverancier in.", "Fill in the price of your supplier every month.", "Trage jeden Monat den Preis deines Anbieters ein."), zoek=T("maandindex", "monthly index", "Monatsindex")),
    r("c_de", "contract", M, T("Vaste vergoeding voor teruglevering", "Fixed compensation for feed-in", "Feste Vergütung für Einspeisung"), [36], ["teruglever_vast"], zoek=T("eeg vast tarief duitsland", "eeg fixed tariff germany", "EEG fester Tarif Deutschland")),
    r("c_bonus", "contract", M, T("Bonus op de teruglevering", "Bonus on the feed-in", "Bonus auf die Einspeisung"), [37, 38, 39, 40, 41, 42, 43, 44, 46, 47],
      ["bonus_aan", "teruglever_bonus", "bonus_auto", "bonus_van", "bonus_tot", "bonus_alleen_positief", "bonus_max_kwh", "bonus_jaar", "bonus_max_basis", "bonus_ook_batterij"], vorm="bonus", stil={"bonus_aan": False},
      zoek=T("zonnebonus percentage", "sun bonus percentage", "Sonnenbonus Prozentsatz")),
    r("c_begin", "contract", M, T("Dit jaar al teruggeleverd vóór Pro", "Already fed in this year before Pro", "Dieses Jahr schon eingespeist vor Pro"), [45], ["teruglever_beginstand_kwh"]),
    r("c_bodem", "contract", M, T("Terugleverprijs nooit lager dan", "Feed-in price never below", "Einspeisepreis nie niedriger als"), [48, 49], ["teruglever_bodem_aan", "teruglever_bodem"], stil={"teruglever_bodem_aan": False},
      zoek=T("bodem negatief", "floor negative", "Untergrenze negativ")),
    r("c_eeg", "contract", M, T("Duitsland: negatieve prijs en invoedgrens", "Germany: negative price and feed-in limit", "Deutschland: negativer Preis und Einspeisegrenze"), [50, 51], ["eeg_geen_bij_negatief", "invoedgrens_pct"], vorm="eeg"),
    r("c_maandkosten", "contract", M, T("Vaste kosten per maand", "Fixed costs per month", "Feste Kosten pro Monat"), [20], ["vaste_kosten_maand"], zoek=T("vaste vergoeding vastrecht abonnement", "fixed fee standing charge subscription", "Grundgebühr Abonnement")),
    r("c_eigen", "contract", M, T("Eigen prijssensoren, voor inkoop en teruglevering", "Own price sensors, for consumption and feed-in", "Eigene Preissensoren, für Bezug und Einspeisung"), [65, 66], ["eigen_prijs_inkoop", "eigen_prijs_teruglever"], acties=["A11"]),
    # staat helemaal onderaan het venster en geldt alleen zolang het open is; de entiteit alles_tonen is er nog voor dashboards van vroeger (zie BEWUST)
    r("c_alles", "contract", Z, T("Toon alles", "Show everything", "Alles zeigen"), [13], [], vorm="alles", telt=False,
      hint=T("Laat ook zien wat niet bij jouw land of contract hoort. Dit geldt tot je het venster sluit.", "Also shows what does not belong to your country or contract. This lasts until you close the window.", "Zeigt auch, was nicht zu deinem Land oder Vertrag gehört. Das gilt, bis du das Fenster schließt.")),
    r("c_bron", "contract", P, T("Prijsbron", "Price source", "Preisquelle"), [64], ["prijs_sensor"], zoek=T("prijssensor nord pool", "price sensor nord pool", "Preissensor Nord Pool")),
    r("c_basis", "contract", P, T("Wat de prijs bevat", "What the price contains", "Was der Preis enthält"), [16], ["prijs_basis"]),
    r("c_btw", "contract", P, T("Btw", "VAT", "MwSt."), [17], ["btw"]),
    r("c_eb", "contract", P, T("Energiebelasting", "Energy tax", "Energiesteuer"), [18], ["energiebelasting"]),
    r("c_land", "contract", P, T("Land", "Country", "Land"), [19], ["prijs_land"]),
    # ---- Batterijen
    r("b_sturen", "batterijen", Z, T("Sturen aan of uit", "Steering on or off", "Steuern an oder aus"), [70], ["stuur_mtX", "bevestigd_mtX", "pauze_mtX"], vorm="batterijen", acties=["A1", "A2", "A3", "A8", "A9"], waarden=["W1"]),
    r("b_balk", "batterijen", Z, T("Laagste en hoogste lading", "Lowest and highest charge", "Niedrigster und höchster Ladestand"), [75, 76], ["mtX_soc_min", "mtX_soc_max"], vorm="in_batterijen",
      zoek=T("ondergrens bovengrens balk schuiven", "lower limit upper limit bar slide", "Untergrenze Obergrenze Balken schieben")),
    r("b_reserve", "batterijen", Z, T("Reserve voor alle batterijen samen", "Reserve for all batteries together", "Reserve für alle Batterien zusammen"), [82, 85], ["minimale_reserve_kwh", "reserve_modus"],
      info=T("@uReserve", "@uReserve", "@uReserve"),
      zoek=T("minimale reserve stroomuitval noodstroom pieken", "minimum reserve power cut backup power peaks", "Mindestreserve Stromausfall Notstrom Spitzen")),
    r("b_vermogen", "batterijen", M, T("Laad- en ontlaadvermogen begrenzen", "Limit charge and discharge power", "Lade- und Entladeleistung begrenzen"), [73, 74], ["mtX_max_laden_w", "mtX_max_ontladen_w"], vorm="perbat"),
    r("b_marge", "batterijen", M, T("Veiligheidsmarge", "Safety margin", "Sicherheitsmarge"), [83], ["marge"]),
    r("b_warm", "batterijen", M, T("Te warm vanaf", "Too warm from", "Zu warm ab"), [93], ["te_warm_vanaf"], vorm="warm", wanneer="warm", zoek=T("temperatuur celtemperatuur", "temperature cell temperature", "Temperatur Zelltemperatur")),
    r("b_onderhoud", "batterijen", M, T("Onderhoudslading", "Maintenance charge", "Wartungsladung"), [88], ["onderhoudslading"], zoek=T("helemaal vol", "completely full", "ganz voll")),
    r("b_slijtage", "batterijen", M, T("Slijtage meerekenen", "Include wear", "Verschleiß einrechnen"), [86, 87], ["slijtage_meerekenen", "slijtage_ct"],
      hint=T("Met het bedrag per kWh.", "With the amount per kWh.", "Mit dem Betrag pro kWh."), als={"slijtage_ct": ["slijtage_meerekenen", True]}),
    r("b_beheer", "batterijen", M, T("Batterijen toevoegen of weghalen", "Add or take away batteries", "Batterien hinzufügen oder entfernen"), [], [], vorm="beheer", acties=["A6", "A7"], telt=False,
      zoek=T("onbekende batterij verwijderen apparaat", "unknown battery remove device", "unbekannte Batterie löschen Gerät")),
    r("b_model", "batterijen", P, T("Model en versie", "Model and version", "Modell und Version"), [71], [], vorm="model", acties=["A5"],
      zoek=T("batterijprofielen profiel plus min richting vermogen aansturing reactietijd", "battery profiles profile plus minus direction power control reaction time", "Batterieprofile Profil Plus Minus Richtung Leistung Ansteuerung Reaktionszeit")),
    r("b_cap", "batterijen", P, T("Capaciteit", "Capacity", "Kapazität"), [72], ["mtX_capaciteit_kwh"], vorm="perbat", acties=["A4"]),
    r("b_garantie", "batterijen", P, T("Garantie, in cycli en jaren", "Warranty, in cycles and years", "Garantie, in Zyklen und Jahren"), [77, 78], ["mtX_garantie_cycli", "mtX_garantie_jaren"], vorm="perbat"),
    r("b_standby", "batterijen", P, T("Standby-verbruik", "Standby use", "Standby-Verbrauch"), [79], ["mtX_standby_w"], vorm="perbat", zoek=T("ruststroom eigen verbruik", "idle current own use", "Ruhestrom Eigenverbrauch")),
    r("b_rend", "batterijen", P, T("Rendement", "Efficiency", "Wirkungsgrad"), [80, 84], ["mtX_rendement", "rendement"], vorm="perbat",
      hint=T("Gemeten per batterij; tot die tijd telt het algemene getal.", "Measured per battery; until then the general number counts.", "Pro Batterie gemessen; bis dahin zählt die allgemeine Zahl."),
      zoek=T("verlies laden ontladen", "loss charging discharging", "Verlust Laden Entladen")),
    r("b_w", "batterijen", P, T("Vermogen als een batterij het niet doorgeeft", "Power when a battery does not report it", "Leistung, wenn eine Batterie sie nicht meldet"), [89], ["standaard_vermogen_w"]),
    # ---- Meter en zon
    r("m_net", "meter", Z, T("Slimme meter", "Smart meter", "Stromzähler"), [58], ["sensor_net", "sensor_net_terug"], vorm="meter", bron="net", acties=["A11", "A16"], zoek=T("netsensor p1 netmeter dsmr", "grid sensor p1 grid meter dsmr", "Netzsensor P1 Netzzähler DSMR")),
    r("m_zon", "meter", Z, T("Zonnepanelen", "Solar panels", "Solaranlage"), [59, 52], ["sensor_zon", "zon_kwp"], vorm="zon", bron="zon", acties=["A11"],
      zoek=T("zonsensor omvormer piekvermogen kwp", "solar sensor inverter peak power kwp", "Solarsensor Wechselrichter Spitzenleistung kWp")),
    r("m_voorspel", "meter", Z, T("Zonvoorspelling, vandaag en morgen", "Solar forecast, today and tomorrow", "Solarprognose, heute und morgen"), [62, 63], ["sensor_zon_vandaag", "sensor_zon_morgen"], bron="zonvoorspelling", acties=["A11"],
      zoek=T("solcast", "solcast", "Solcast")),
    r("m_eigen", "meter", M, T("Eigen meter en zon, voor als EMS wegvalt", "Own meter and solar, for when EMS drops out", "Eigener Zähler und Solar, falls EMS ausfällt"), [67, 68], ["sensor_net_eigen", "sensor_zon_eigen"], wanneer="terugval", reden_weg=_EMS_WEG, acties=["A11"]),
    # ---- EV en grootverbruikers (``kop``: een kopje boven de regel; de rest van de laag hoort eronder)
    r("a_aan", "auto", Z, T("Rekening houden met de auto", "Take the car into account", "Das Auto berücksichtigen"), [94], ["regel_auto"], kop=T("Auto", "Car", "Auto"),
      zoek=T("ev elektrische auto laadpaal grootverbruikers", "ev electric car charger large consumers", "ev e-auto Elektroauto Ladestation Großverbraucher")),
    r("a_hoe", "auto", Z, T("Hoe ziet Pro dat de auto laadt", "How Pro sees that the car charges", "Wie Pro sieht, dass das Auto lädt"), [60, 61], ["sensor_ev", "sensor_ev_aan", "ev_aan_gebruiken"], vorm="autohoe", acties=["A11"], waarden=["W3"],
      zoek=T("laadpaal laadpaalsensor aan/uit-sensor schakelaar wallbox", "charger charger sensor on/off sensor switch wallbox", "Ladestation Ladestationssensor Ein/Aus-Sensor Schalter Wallbox")),
    r("a_als", "auto", Z, T("Als de auto laadt", "While the car charges", "Während das Auto lädt"), [95], ["bij_auto_laden"]),
    r("a_wp", "auto", Z, T("Warmtepompsensor", "Heat pump sensor", "Wärmepumpensensor"), [133], ["sensor_warmtepomp"], kop=T("Warmtepomp", "Heat pump", "Wärmepumpe"), acties=["A11"],
      hint=T("Je ziet hier wat je warmtepomp verbruikt. Dat telt mee in het huisverbruik. Pro regelt er (nog) niets mee.", "Here you see what your heat pump uses. It counts in the house use. Pro does not control anything with it (yet).",
             "Hier siehst du, was deine Wärmepumpe verbraucht. Das zählt zum Hausverbrauch. Pro regelt damit (noch) nichts."), zoek=T("warmtepomp grootverbruikers", "heat pump large consumers", "Wärmepumpe Großverbraucher")),
    r("a_drempel", "auto", M, T("Wanneer telt het als laden", "When it counts as charging", "Wann es als Laden zählt"), [96, 97, 98, 99], ["auto_aan_w", "auto_aan_s", "auto_uit_w", "auto_uit_min"], wanneer="autovermogen",
      reden_weg=T("Alleen als Pro naar het vermogen van de laadpaal kijkt.", "Only when Pro looks at the power of the charger.", "Nur wenn Pro auf die Leistung der Ladestation schaut.")),
    r("a_eigen", "auto", M, T("Eigen laadpaalsensor, voor als EMS wegvalt", "Own charger sensor, for when EMS drops out", "Eigener Ladestationssensor, falls EMS ausfällt"), [69], ["sensor_ev_eigen"], wanneer="terugval_auto", reden_weg=_EMS_WEG, acties=["A11"]),
    # ---- Sturen en regels
    # dit zijn de hoofdinstellingen: alles wat Pro mag doen staat meteen in beeld, alleen Uurgeschiedenis bewaren staat onder Meer
    r("p_modus", "mag", Z, T("Sturen of Schaduw", "Steer or Shadow", "Steuern oder Schatten"), [102], ["stuurmodus"], hint=_BALK, vorm="modus", zoek=T("regels regel wat pro mag doen", "rules rule what pro may do", "Regeln Regel was Pro tun darf")),
    r("p_laden", "mag", Z, T("Laden van het net", "Charge from the grid", "Laden aus dem Netz"), [103], ["regel_laden"], wanneer="dyn", reden_weg=_DYN_WEG, zoek=T("regels regel wat pro mag doen", "rules rule what pro may do", "Regeln Regel was Pro tun darf")),
    r("p_houd", "mag", Z, T("Vasthouden voor later", "Hold for later", "Für später halten"), [104], ["regel_vasthouden"], wanneer="dyn", reden_weg=_DYN_WEG, zoek=T("regels regel wat pro mag doen", "rules rule what pro may do", "Regeln Regel was Pro tun darf")),
    r("p_ontladen", "mag", Z, T("Ontladen volgens het plan", "Discharge according to the plan", "Entladen nach Plan"), [105], ["regel_ontladen"], wanneer="dyn", reden_weg=_DYN_WEG, zoek=T("regels regel wat pro mag doen", "rules rule what pro may do", "Regeln Regel was Pro tun darf")),
    r("p_terug", "mag", Z, T("Terugleveren uit de batterij", "Feed in from the battery", "Einspeisen aus der Batterie"), [106], ["regel_terugleveren"], wanneer="dyn", reden_weg=_DYN_WEG, zoek=T("verkopen regels regel wat pro mag doen", "sell rules rule what pro may do", "verkaufen Regeln Regel was Pro tun darf")),
    r("p_nom", "mag", Z, T("Nul op de Meter", "Zero Grid", "Null am Zähler"), [108], ["nom_aan"], zoek=T("nom regeling", "zero grid regulation", "Regelung")),
    r("p_doel", "mag", Z, T("Gewenst netvermogen", "Wanted grid power", "Gewünschte Netzleistung"), [109], ["nom_doel_w"]),
    r("p_weg", "mag", Z, T("Afwezig", "Away", "Abwesend"), [107], ["afwezig_van", "afwezig_tot"], vorm="afwezig", acties=["A12"], zoek=T("vakantie", "holiday", "Urlaub")),
    r("p_uur", "mag", M, T("Uurgeschiedenis bewaren", "Keep the hourly history", "Stundenhistorie aufbewahren"), [117], ["nom_uurgeschiedenis"],
      hint=T("Voor de tabel in het Rapport.", "For the table in the Report.", "Für die Tabelle im Bericht.")),
    r("p_verschil", "mag", P, T("Prijsverschil om te ontladen", "Price difference to discharge", "Preisunterschied zum Entladen"), [], [], vorm="verschil",
      zoek=T("drempel verlies slijtage 2 ct", "threshold loss wear 2 ct", "Schwelle Verlust Verschleiß 2 ct"),
      info=T("@uVerschil",
             "@uVerschil",
             "@uVerschil")),
    r("p_fijn", "mag", P, T("Fijnafstelling van Nul op de Meter", "Fine tuning of Zero Grid", "Feineinstellung von Null am Zähler"), [110, 111, 112, 113, 114, 115, 116],
      ["nom_hysterese_w", "nom_idle_s", "nom_kp", "nom_ki", "nom_kd", "nom_demping_fout", "nom_demping_uit"], vorm="fijn", waarden=["W6"], zoek=T("regelaar demping dode zone", "regulator damping dead zone", "Regler Dämpfung Totzone")),
    # ---- Aansluiting
    r("s_zekering", "aansluiting", Z, T("Hoofdzekering", "Main fuse", "Hauptsicherung"), [119, 120], ["hoofdzekering", "hoofdzekering_eigen"], grijs_weg=True, vorm="zekering", zoek=T("ampère meterkast", "ampere fuse box", "Ampere Zählerschrank")),
    r("s_bevestig", "aansluiting", Z, T("Ik ben zelf verantwoordelijk voor een veilige installatie", "I am responsible myself for a safe installation", "Ich bin selbst für eine sichere Installation verantwortlich"), [121], ["zekering_bevestigd"],
      wanneer="hoger", reden_weg=T("Alleen bij een hogere waarde dan 25 A.", "Only with a higher value than 25 A.", "Nur bei einem höheren Wert als 25 A.")),
    r("s_vl", "aansluiting", Z, T("Vlaanderen: capaciteitstarief en piekafvlakking", "Flanders: capacity tariff and peak shaving", "Flandern: Kapazitätstarif und Spitzenkappung"), [53, 54], ["vlaanderen", "regel_piekafvlakking"], wanneer="vlaanderen", als={"regel_piekafvlakking": ["vlaanderen", True]},
      reden_weg=_VL_WEG, waarden=["W5"], zoek=T("maandpiek regio wallonië", "monthly peak region wallonia", "Monatsspitze Region Wallonien")),
    r("s_fase", "aansluiting", M, T("Op welke fase zit elke batterij", "Which phase each battery is on", "An welcher Phase jede Batterie hängt"), [81], ["fase_mtX"], vorm="perbat", wanneer="fasen",
      reden_weg=T("Alleen bij een aansluiting met drie fasen.", "Only with a three-phase connection.", "Nur bei einem dreiphasigen Anschluss.")),
    r("s_tarief", "aansluiting", M, T("Vlaanderen: tarief per kW", "Flanders: tariff per kW", "Flandern: Tarif pro kW"), [55], ["capaciteitstarief"], wanneer="capaciteit", reden_weg=_VLA_WEG),
    r("s_grens", "aansluiting", M, T("Vlaanderen: eigen afnamegrens", "Flanders: own import limit", "Flandern: eigene Bezugsgrenze"), [56], ["eigen_grens"], wanneer="capaciteit", reden_weg=_VLA_WEG),
    r("s_piek", "aansluiting", M, T("Vlaanderen: sensor maandpiek", "Flanders: monthly peak sensor", "Flandern: Sensor Monatsspitze"), [57], ["sensor_maandpiek"], wanneer="capaciteit", reden_weg=_VLA_WEG, acties=["A11"]),
    r("s_fasen", "aansluiting", P, T("Aantal fasen", "Number of phases", "Anzahl Phasen"), [118], ["aansluiting_fasen"], waarden=["W4"], vorm="fasen"),
    # ---- Meldingen
    r("n_tel", "meldingen", Z, T("Welke telefoons", "Which phones", "Welche Telefone"), [122], [], vorm="telefoons", extra=["meld:toestellen"], acties=["A13"], zoek=T("toestellen testmelding", "devices test notification", "Geräte Testbenachrichtigung")),
    r("n_dag", "meldingen", Z, T("Dagelijkse update", "Daily update", "Tägliches Update"), [124, 125], [], vorm="dag", extra=["meld:dag_aan", "meld:dag_tijd"], zoek=T("tijdstip", "time", "Uhrzeit")),
    r("n_soort", "meldingen", M, T("Per type melding aan of uit", "On or off per type of notification", "Pro Benachrichtigungstyp an oder aus"), [123], [], vorm="soorten", extra=["meld:aan"], zoek=T("waarschuwing soort soorten meldingen", "warning kind kinds of notifications", "Warnung Art der Benachrichtigung Arten von Benachrichtigungen")),
    # ---- Systeem
    r("y_ems", "systeem", Z, T("Aansluiten op EMS", "Connect to EMS", "Mit dem EMS verbinden"), [126], ["ems_aansluiten"], vorm="ems", acties=["A14"], hint=_BALK, zoek=T("koppelen andere apps", "link other apps", "koppeln andere Apps")),
    r("y_backup", "systeem", Z, T("Back-up maken en terugzetten", "Make and restore a back-up", "Sicherung erstellen und wiederherstellen"), [127, 128], [], vorm="backup", extra=["knop:backup_maken", "knop:backup_terugzetten"], waarden=["W7"],
      zoek=T("bewaren herstellen", "save restore", "speichern wiederherstellen")),
    r("y_start", "systeem", M, T("Eerste start opnieuw doorlopen", "Run the first start again", "Ersten Start erneut durchlaufen"), [130], ["setup_done"], vorm="start"),
    r("y_std", "systeem", M, T("Afstelling terug naar standaard", "Tuning back to standard", "Feineinstellung zurück zum Standard"), [129], [], vorm="afstelling", extra=["knop:afstelling_standaard"]),
    r("y_kleur", "systeem", M, T("Volg de kleuren van Home Assistant", "Follow the colours of Home Assistant", "Den Farben von Home Assistant folgen"), [134], ["volg_ha_kleuren"],
      info=T("Gebruik je een donker thema, dan is Pro donkerblauw. Zet dit aan als je liever de kleuren van je eigen thema ziet. Bij een licht thema maakt het niets uit.",
             "With a dark theme, Pro is dark blue. Switch this on if you prefer the colours of your own theme. With a light theme it makes no difference.",
             "Mit einem dunklen Theme ist Pro dunkelblau. Schalte dies ein, wenn du lieber die Farben deines eigenen Themes siehst. Bei einem hellen Theme macht es keinen Unterschied."),
      zoek=T("donker blauw thema kleur achtergrond", "dark blue theme color background", "dunkel blau Theme Farbe Hintergrund")),
    # ---- Experimenten: elk experiment een eigen blok met blauwe rand, meteen zichtbaar. ``nodig``: wat er staat als het hier nog niet kan
    r("a_exp", "experimenten", Z, T("Auto uit thuisbatterij", "Car from home battery", "Auto aus Heimspeicher"), [100, 101], ["experiment_auto_thuisbatterij", "auto_nacht_van", "auto_nacht_tot"], vorm="autoexp", exp=True, wanneer="autobekend",
      hint=T("De auto laadt 's nachts uit de thuisbatterij als de zon dat de volgende dag weer aanvult.", "The car charges from the home battery at night if the sun fills it up again the next day.",
             "Das Auto lädt nachts aus dem Heimspeicher, wenn die Sonne ihn am nächsten Tag wieder auffüllt."),
      reden_weg=T("Alleen als Pro weet wanneer de auto laadt.", "Only when Pro knows when the car charges.", "Nur wenn Pro weiß, wann das Auto lädt."),
      nodig=T("Dit kan pas als Pro weet wanneer je auto laadt: met een laadpaalsensor of met EV-Control Pro.", "This is only possible when Pro knows when your car charges: with a charger sensor or with EV-Control Pro.",
              "Das geht erst, wenn Pro weiß, wann dein Auto lädt: mit einem Ladestationssensor oder mit EV-Control Pro."), nodig_naar="a_hoe",
      zoek=T("nachtvenster experiment", "night window experiment", "Nachtfenster Experiment")),
    r("b_wissel", "experimenten", Z, T("Batterijen afwisselen", "Alternate batteries", "Batterien abwechseln"), [90, 91, 92], ["experiment_slijtage", "slijtage_aan", "slijtage_wissel"], vorm="wissel", exp=True, wanneer="twee",
      hint=T("Om de beurt gaat een andere batterij voor, zodat ze even hard slijten.", "The batteries take turns to go first, so they wear equally.", "Abwechselnd geht eine andere Batterie vor, damit sie gleich stark verschleißen."),
      reden_weg=T("Alleen bij twee of meer batterijen.", "Only with two or more batteries.", "Nur bei zwei oder mehr Batterien."),
      nodig=T("Dit kan pas met twee of meer batterijen.", "This is only possible with two or more batteries.", "Das geht erst mit zwei oder mehr Batterien."),
      zoek=T("per half uur halfuur per dag per week slijtage verdelen volste leegste lading experiment", "per half hour per day per week spread wear fullest emptiest charge level experiment", "pro halbe Stunde halbstündlich pro Tag pro Woche Verschleiß verteilen vollste leerste Ladestand Experiment")),
]

ACTIES: dict[str, dict[str, Any]] = {  # de knoppen uit de bouwspec: de tegel, de regel waar ze staan, en welke actie van de code erbij hoort. De naam is om op te zoeken
    "A1": {"naam": T("Gevonden batterij bevestigen om te sturen", "Confirm a found battery to steer", "Gefundene Batterie zum Steuern bestätigen"), "tegel": "batterijen", "regel": "b_sturen", "code": ["veld:bevestigd_mtX"]},
    "A2": {"naam": T("Besturing aanzetten die in de integratie uit staat", "Switch on control that is off in the integration", "Steuerung einschalten, die in der Integration aus ist"), "tegel": "batterijen", "regel": "b_sturen", "code": ["app:aanzetten"]},
    "A3": {"naam": T("Voorstel van Pro voor een batterij overnemen", "Accept Pro's proposal for a battery", "Vorschlag von Pro für eine Batterie übernehmen"), "tegel": "batterijen", "regel": "b_sturen", "code": ["app:eigen_toevoegen"]},
    "A4": {"naam": T("Onbekende waarde invullen", "Fill in an unknown value", "Unbekannten Wert ausfüllen"), "tegel": "batterijen", "regel": "b_cap", "code": ["veld:mtX_capaciteit_kwh"]},
    "A5": {"naam": T("Versie en richting van het vermogen kiezen", "Choose the version and the direction of the power", "Version und Richtung der Leistung wählen"), "tegel": "batterijen", "regel": "b_model", "code": ["app:versie", "app:teken"]},
    "A6": {"naam": T("Batterij weghalen, en weer toevoegen", "Take a battery away, and add it again", "Batterie entfernen und wieder hinzufügen"), "tegel": "batterijen", "regel": "b_beheer", "code": ["app:weghalen", "app:terugzetten"]},
    "A7": {"naam": T("Zelf een onbekende batterij toevoegen of verwijderen", "Add or delete an unknown battery yourself", "Selbst eine unbekannte Batterie hinzufügen oder löschen"), "tegel": "batterijen", "regel": "b_beheer",
           "code": ["app:eigen_toevoegen", "app:eigen_verwijderen"]},
    "A8": {"naam": T("Nieuw apparaat melden", "Report a new device", "Neues Gerät melden"), "tegel": "batterijen", "regel": "b_sturen", "code": []},
    "A9": {"naam": T("Gelijke batterijen als groep tonen en instellen", "Show and set equal batteries as a group", "Gleiche Batterien als Gruppe zeigen und einstellen"), "tegel": "batterijen", "regel": "b_sturen", "code": []},
    "A10": {"naam": T("Leveranciersprofiel opnieuw toepassen", "Apply the supplier profile again", "Lieferantenprofil erneut anwenden"), "tegel": "contract", "regel": "c_lev", "code": ["veld:leverancier"]},
    "A11": {"naam": T("Opnieuw zoeken naar sensoren", "Search for sensors again", "Erneut nach Sensoren suchen"), "tegel": "meter", "regel": "m_net", "code": []},
    "A12": {"naam": T("Afwezig achteraf opgeven", "Enter away days afterwards", "Abwesenheit nachträglich angeben"), "tegel": "mag", "regel": "p_weg", "code": ["dienst:afwezig_achteraf", "dienst:afwezig", "dienst:afwezig_stop"]},
    "A13": {"naam": T("Testmelding sturen", "Send a test notification", "Testbenachrichtigung senden"), "tegel": "meldingen", "regel": "n_tel", "code": ["meld:test", "meld:instellen"]},
    "A14": {"naam": T("De vraag Aansluiten op EMS, met ja of nee", "The question Connect to EMS, with yes or no", "Die Frage Mit dem EMS verbinden, mit Ja oder Nein"), "tegel": "systeem", "regel": "y_ems", "code": ["veld:ems_gevraagd"]},
    "A15": {"naam": T("Terug naar standaard, per blok", "Back to standard, per block", "Zurück zum Standard, je Block"), "tegel": "contract", "regel": None, "code": ["knop:nom_leren_reset", "dienst:automatisch"]},
    "A16": {"naam": T("DSMR-versie aanzetten die in de integratie uit staat", "Switch on the DSMR version that is off in the integration", "DSMR-Version einschalten, die in der Integration aus ist"), "tegel": "meter", "regel": "m_net", "code": ["app:aanzetten"]},
}

WAARDEN: dict[str, dict[str, Any]] = {  # de meetwaarden uit de bouwspec en de sensoren van de code die erbij horen
    "W1": {"naam": T("Per batterij: wat hij nu doet, bruikbaar, slijtage in 30 dagen, grenzen, celtemperatuur", "Per battery: what it does now, usable, wear in 30 days, limits, cell temperature",
                     "Pro Batterie: was sie jetzt tut, nutzbar, Verschleiß in 30 Tagen, Grenzen, Zelltemperatur"), "tegel": "batterijen", "regel": "b_sturen", "sensoren": ["eenheid_mtX", "bruikbaar_mtX", "slijtage_mtX", "grenzen_mtX", "temperatuur_mtX"]},
    "W2": {"naam": T("Bruikbaar van alle batterijen samen", "Usable of all batteries together", "Nutzbar von allen Batterien zusammen"), "tegel": "batterijen", "regel": None, "sensoren": ["tot_bruikbaar", "tot_laden", "tot_ontladen"]},
    "W3": {"naam": T("Hoe Pro nu ziet dat de auto laadt", "How Pro now sees that the car charges", "Wie Pro jetzt sieht, dass das Auto lädt"), "tegel": "auto", "regel": "a_hoe", "sensoren": ["auto_bron"]},
    "W4": {"naam": T("Fasebewaking, en de gevonden fase per batterij", "Phase guard, and the phase found per battery", "Phasenüberwachung und die gefundene Phase je Batterie"), "tegel": "aansluiting", "regel": "s_fasen", "sensoren": ["fasebewaking", "fase_mtX"]},
    "W5": {"naam": T("Hoogste piek deze maand en de grens van nu", "Highest peak this month and the limit now", "Höchste Spitze diesen Monat und die Grenze jetzt"), "tegel": "aansluiting", "regel": "s_vl", "sensoren": ["maandpiek_nu", "piekgrens_nu"]},
    "W6": {"naam": T("Wat Nul op de Meter heeft geleerd", "What Zero Grid has learned", "Was Null am Zähler gelernt hat"), "tegel": "mag", "regel": "p_fijn", "sensoren": ["nom_leren"]},
    "W7": {"naam": T("Laatste back-up", "Last back-up", "Letzte Sicherung"), "tegel": "systeem", "regel": "y_backup", "sensoren": ["laatste_backup"]},
    "W8": {"naam": T("Alle bronnen met herkomst en of ze actueel zijn", "All sources with their origin and whether they are up to date", "Alle Quellen mit Herkunft und ob sie aktuell sind"), "tegel": "controle", "regel": None, "sensoren": ["bronnen"]},
    "W9": {"naam": T("De uitleg achter elke (i)", "The explanation behind every (i)", "Die Erklärung hinter jedem (i)"), "tegel": "contract", "regel": "c_lev", "sensoren": []},
}

# "Terug naar standaard" per blok (A15). Een blok blijft binnen een tegel. Niet erin: wat je zelf over je huis hebt ingevuld (sensoren, leverancier, ingangsdatum, piekvermogen van de panelen) en het
# prijsverschil (heeft geen effect meer).
BLOKKEN: list[dict[str, Any]] = [
    {"tegel": "contract", "naam": T("Contract", "Contract", "Vertrag"), "laag": Z, "persoonlijk": True, "velden": ["contract_soort", "vast_soort", "tarief", "prijs_vast", "prijs_dag", "prijs_nacht", "terugleverprijs_vast"]},
    {"tegel": "contract", "naam": T("Details van je contract", "Details of your contract", "Details deines Vertrags"), "laag": M, "persoonlijk": True, "velden": [
        "daluren_van", "daluren_tot", "opslag", "marktprijs_factor", "nettarief_aan", "nettarief_hoog", "nettarief_laag", "nettarief_van", "nettarief_tot", "teruglever_basis", "teruglever_volgt_beurs",
        "teruglever_toeslag", "teruglever_opslag_ct", "marktprijs_factor_terug", "teruglever_factor", "teruglever_opslag_pct", "toeslag_trap_kwh", "toeslag_boven", "teruglever_maandindex", "teruglever_vast", "bonus_aan",
        "teruglever_bonus", "bonus_auto", "bonus_van", "bonus_tot", "bonus_alleen_positief", "bonus_max_kwh", "bonus_jaar", "bonus_max_basis", "bonus_ook_batterij", "teruglever_beginstand_kwh", "teruglever_bodem_aan",
        "teruglever_bodem", "eeg_geen_bij_negatief", "invoedgrens_pct", "vaste_kosten_maand"]},
    {"tegel": "contract", "naam": T("Doet Pro zelf", "Pro does this itself", "Macht Pro selbst"), "laag": P, "persoonlijk": True, "velden": ["prijs_basis", "btw", "energiebelasting", "prijs_land"]},
    {"tegel": "batterijen", "naam": T("Per batterij", "Per battery", "Pro Batterie"), "laag": Z,
     "velden": ["mtX_soc_min", "mtX_soc_max", "mtX_max_laden_w", "mtX_max_ontladen_w", "mtX_capaciteit_kwh", "mtX_garantie_cycli", "mtX_garantie_jaren", "mtX_standby_w", "mtX_rendement"]},
    {"tegel": "batterijen", "naam": T("Reserve", "Reserve", "Reserve"), "laag": Z, "velden": ["minimale_reserve_kwh", "reserve_modus"]},
    {"tegel": "batterijen", "naam": T("Batterij en plan", "Battery and plan", "Batterie und Plan"), "laag": M, "velden": ["marge", "onderhoudslading", "slijtage_meerekenen", "slijtage_ct", "te_warm_vanaf", "rendement", "standaard_vermogen_w"]},
    {"tegel": "auto", "naam": T("Auto", "Car", "Auto"), "laag": Z, "velden": ["regel_auto", "bij_auto_laden"]},
    {"tegel": "auto", "naam": T("Wanneer telt het als laden", "When it counts as charging", "Wann es als Laden zählt"), "laag": M, "velden": ["auto_aan_w", "auto_aan_s", "auto_uit_w", "auto_uit_min"]},
    {"tegel": "mag", "naam": T("Regels", "Rules", "Regeln"), "laag": Z, "wanneer": "dyn", "velden": ["regel_laden", "regel_vasthouden", "regel_ontladen", "regel_terugleveren"]},
    {"tegel": "mag", "naam": T("Nul op de Meter", "Zero Grid", "Null am Zähler"), "laag": M, "knop": "nom_leren_reset",  # deze knop wist wat Pro leerde: hij staat daarom onderaan binnen Meer, rood, en vraagt altijd eerst
     "velden": ["nom_aan", "nom_doel_w", "nom_hysterese_w", "nom_idle_s", "nom_kp", "nom_ki", "nom_kd", "nom_demping_fout", "nom_demping_uit"]},
    {"tegel": "aansluiting", "naam": T("Aansluiting", "Grid connection", "Anschluss"), "laag": Z, "velden": ["aansluiting_fasen", "hoofdzekering", "hoofdzekering_eigen", "zekering_bevestigd", "fase_mtX"]},
    {"tegel": "aansluiting", "naam": T("Vlaanderen", "Flanders", "Flandern"), "laag": M, "wanneer": "vlaanderen", "velden": ["vlaanderen", "regel_piekafvlakking", "capaciteitstarief"]},
    {"tegel": "meldingen", "naam": T("Meldingen", "Notifications", "Benachrichtigungen"), "laag": Z, "velden": [], "meldingen": True},
    {"tegel": "experimenten", "naam": T("Auto uit thuisbatterij", "Car from home battery", "Auto aus Heimspeicher"), "laag": Z, "wanneer": "autobekend", "velden": ["experiment_auto_thuisbatterij", "auto_nacht_van", "auto_nacht_tot"]},
    {"tegel": "experimenten", "naam": T("Batterijen afwisselen", "Alternate batteries", "Batterien abwechseln"), "laag": Z, "wanneer": "twee", "velden": ["experiment_slijtage", "slijtage_aan", "slijtage_wissel"]},
]

# Wat bewust niet als regel op het scherm staat, met de reden. De test laat niets anders toe.
BEWUST: dict[str, str] = {
    "meld:antwoord": "Geen instelling: het antwoord op de vraag of Pro weer mag sturen. De vraag met de twee knoppen staat op het overzicht en op de telefoon.",
    "veld:prijsverschil": "Bewust vervangen: heeft sinds 29-11-2026 geen effect meer, want engine.spread_ct rekent met vaste 2 ct plus slijtage. De alleen-lezen regel Prijsverschil om te ontladen zegt wat er nu geldt. De entiteit blijft bestaan.",
    "veld:prijsverschil_auto": "Bewust vervangen: heeft sinds 29-11-2026 geen effect meer, zie prijsverschil. De entiteit blijft bestaan.",
    "veld:ems_gevraagd": "Geen instelling voor de gebruiker: het antwoord op de EMS-vraag. De vraag zelf staat er wel (A14).",
    "veld:alles_tonen": ": Toon alles geldt alleen zolang het venster open is en schrijft niets meer. De entiteit blijft bestaan voor dashboards met de tegels van vroeger; de nieuwe tegels luisteren er niet naar.",
    "std:alles_tonen": "Zie veld:alles_tonen: de nieuwe tegels luisteren er niet meer naar, dus is er niets om terug te zetten.",
    "optie:nom_regelaar": "Interne keuze van de regeling, heeft geen regel op het scherm.",
    "app:simulatie": "Bestaat alleen op het voorbeeldbord (nagemaakte batterijen), nooit op het echte scherm.",
    "sensor:plan": "Geen instelscherm: staat in de grafiek en het venster Plan.",
    "sensor:batterij": "Geen instelscherm: staat in de vensters Meters en Batterijen.",
    "sensor:verschil_vandaag": "Geen instelscherm: staat in het venster Opbrengst.",
    "sensor:verschil_totaal": "Geen instelscherm: staat in het venster Opbrengst.",
    "sensor:uitvoering": "Geen instelscherm: staat op de statuskaart en in het Rapport.",
    "sensor:piek_maand": "Geen instelscherm: staat in het venster Piek.",
    "sensor:kwartier": "Geen instelscherm: staat in het venster Piek.",
    "sensor:live": "Geen instelscherm: staat in het venster Meters.",
    "sensor:dag": "Geen instelscherm: staat in het venster Meters.",
    "sensor:tot_capaciteit": "Geen instelscherm: staat in het Rapport en het venster Batterijen.",
    "sensor:plan_health": "Technisch gezondheidsrecord, staat in het Rapport.",
    "sensor:verschil_vandaag_health": "Technisch gezondheidsrecord, staat in het Rapport.",
    "sensor:verschil_totaal_health": "Technisch gezondheidsrecord, staat in het Rapport.",
    "std:zon_kwp": "Piekvermogen van de panelen is iets van je huis, geen contract: Terug naar standaard laat het staan, net als de gekozen sensoren.",
    "std:prijsverschil": "Heeft geen effect meer, dus ook niets om terug te zetten.",
    "std:prijsverschil_auto": "Heeft geen effect meer, dus ook niets om terug te zetten.",
    "rij:cmkort": "De regel 'Je contract' was nodig omdat Contract over twee tegels verdeeld was. Nu staan leverancier en soort bovenaan dezelfde tegel.",
    "rij:contract_aanpassen": "De knop 'Contract aanpassen' opende de tweede contracttegel. Dat is nu de laag Klopt er iets niet?.",
    "voet:ha": "De link naar het instelscherm van Home Assistant is vervallen: alles staat in de app.",
}

# Korte namen van velden binnen een regel (de regel zelf heeft al een naam).
_VAN, _TOT = T("Van", "From", "Von"), T("Tot", "Until", "Bis")
_DYN, _VAST = T("Dynamisch contract", "Dynamic contract", "Dynamischer Vertrag"), T("Vast contract", "Fixed contract", "Fester Vertrag")
KORT: dict[str, T] = {
    "contract_soort": T("Soort contract", "Kind of contract", "Art des Vertrags"), "vast_soort": T("Vast of variabel", "Fixed or variable", "Fest oder variabel"),
    "prijs_vast": T("Prijs per kWh", "Price per kWh", "Preis je kWh"), "prijs_dag": T("Normaaltarief", "Normal rate", "Normaltarif"), "prijs_nacht": T("Daltarief", "Off-peak rate", "Niedertarif"), "daluren_van": _VAN, "daluren_tot": _TOT,
    "nettarief_aan": T("Mijn netbeheerder rekent dit", "My grid operator charges this", "Mein Netzbetreiber berechnet das"), "nettarief_hoog": T("Binnen de uren", "Inside the hours", "Innerhalb der Stunden"),
    "nettarief_laag": T("Buiten de uren", "Outside the hours", "Außerhalb der Stunden"), "nettarief_van": _VAN, "nettarief_tot": _TOT,
    "teruglever_basis": _DYN, "teruglever_volgt_beurs": T("Vast contract: volgt de beurs", "Fixed contract: follows the market", "Fester Vertrag: folgt der Börse"), "teruglever_toeslag": _DYN, "teruglever_opslag_ct": _VAST,
    "marktprijs_factor_terug": _DYN, "teruglever_factor": _VAST, "toeslag_trap_kwh": T("Toeslag geldt tot", "Add-on applies up to", "Zuschlag gilt bis"), "toeslag_boven": T("Daarboven", "Above that", "Darüber"),
    "bonus_aan": T("Bonus gebruiken", "Use the bonus", "Bonus verwenden"), "teruglever_bonus": T("Percentage", "Percentage", "Prozentsatz"), "bonus_auto": T("Wanneer", "When", "Wann"), "bonus_van": _VAN, "bonus_tot": _TOT,
    "bonus_alleen_positief": T("Alleen bij een positieve prijs", "Only at a positive price", "Nur bei positivem Preis"), "bonus_max_kwh": T("Tot zoveel per jaar", "Up to this much per year", "Bis zu so viel pro Jahr"),
    "bonus_jaar": T("Dat jaar is een", "That year is a", "Dieses Jahr ist ein"), "bonus_max_basis": T("Over hoogstens", "Over at most", "Auf höchstens"),
    "bonus_ook_batterij": T("Ook voor stroom uit de batterij", "Also for power from the battery", "Auch für Strom aus der Batterie"),
    "teruglever_bodem_aan": T("Er is een laagste prijs", "There is a lowest price", "Es gibt einen niedrigsten Preis"), "teruglever_bodem": T("Nooit lager dan", "Never below", "Nie niedriger als"),
    "eeg_geen_bij_negatief": T("Geen vergoeding bij een negatieve beursprijs", "No compensation at a negative market price", "Keine Vergütung bei negativem Börsenpreis"), "invoedgrens_pct": T("Invoedgrens", "Feed-in limit", "Einspeisegrenze"),
    "sensor_zon": T("Zonsensor", "Solar sensor", "Solarsensor"), "zon_kwp": T("Piekvermogen panelen", "Peak power of the panels", "Spitzenleistung der Module"),
    "eigen_prijs_inkoop": T("Inkoopprijs", "Purchase price", "Bezugspreis"), "eigen_prijs_teruglever": T("Terugleverprijs", "Feed-in price", "Einspeisepreis"),
    "mtX_max_laden_w": T("Laden", "Charge", "Laden"), "mtX_max_ontladen_w": T("Ontladen", "Discharge", "Entladen"), "mtX_garantie_cycli": T("Cycli", "Cycles", "Zyklen"), "mtX_garantie_jaren": T("Jaren", "Years", "Jahre"),
    "mtX_capaciteit_kwh": T("Capaciteit", "Capacity", "Kapazität"), "mtX_standby_w": T("Standby", "Standby", "Standby"), "mtX_rendement": T("Rendement", "Efficiency", "Wirkungsgrad"),
    "mtX_soc_min": T("Laagste lading", "Lowest charge", "Niedrigster Ladestand"), "mtX_soc_max": T("Hoogste lading", "Highest charge", "Höchster Ladestand"),
    "rendement": T("Algemeen getal, zolang er nog niet gemeten is", "General number, as long as nothing has been measured", "Allgemeine Zahl, solange noch nicht gemessen wurde"),
    "minimale_reserve_kwh": T("Hoeveel", "How much", "Wie viel"), "reserve_modus": T("Vast of dynamisch", "Fixed or dynamic", "Fest oder dynamisch"),
    "slijtage_meerekenen": T("Meerekenen", "Include", "Einrechnen"), "slijtage_ct": T("Bedrag per kWh", "Amount per kWh", "Betrag je kWh"),
    "slijtage_wissel": T("Welke batterij voorgaat, wisselt", "Which battery leads, changes", "Welche Batterie vorangeht, wechselt"),
    "sensor_zon_vandaag": T("Vandaag", "Today", "Heute"), "sensor_zon_morgen": T("Morgen", "Tomorrow", "Morgen"), "sensor_net_eigen": T("Meter", "Meter", "Zähler"), "sensor_net_terug": T("Sensor voor teruglevering", "Sensor for feed-in", "Sensor für Einspeisung"), "sensor_zon_eigen": T("Zon", "Solar", "Solar"),
    "sensor_ev": T("Vermogen van de laadpaal", "Power of the charger", "Leistung der Ladestation"), "sensor_ev_aan": T("Aan/uit-sensor of schakelaar", "On/off sensor or switch", "Ein/Aus-Sensor oder Schalter"), "ev_aan_gebruiken": T("Aan/uit-sensor gebruiken", "Use the on/off sensor", "Ein/Aus-Sensor verwenden"),
    "experiment_auto_thuisbatterij": T("Auto uit thuisbatterij", "Car from home battery", "Auto aus Heimspeicher"), "auto_nacht_van": T("Nachtvenster van", "Night window from", "Nachtfenster von"), "auto_nacht_tot": T("Nachtvenster tot", "Night window until", "Nachtfenster bis"),
    "auto_aan_w": T("Laadt vanaf", "Charges from", "Lädt ab"), "auto_aan_s": T("Als dat zo lang duurt", "When that lasts this long", "Wenn das so lange dauert"), "auto_uit_w": T("Klaar onder", "Finished below", "Fertig unter"),
    "auto_uit_min": T("Als dat zo lang duurt", "When that lasts this long", "Wenn das so lange dauert"),
    "nom_hysterese_w": T("Dode zone rond 0 W", "Dead zone around 0 W", "Totzone um 0 W"), "nom_idle_s": T("Rusttijd tussen aanpassingen", "Idle time between changes", "Ruhezeit zwischen Änderungen"),
    "nom_kp": T("Regelaar P", "Regulator P", "Regler P"), "nom_ki": T("Regelaar I", "Regulator I", "Regler I"), "nom_kd": T("Regelaar D", "Regulator D", "Regler D"),
    "nom_demping_fout": T("Demping van het foutsignaal", "Damping of the error signal", "Dämpfung des Fehlersignals"), "nom_demping_uit": T("Demping van de uitgang", "Damping of the output", "Dämpfung des Ausgangs"),
    "hoofdzekering": T("Per fase", "Per phase", "Je Phase"), "hoofdzekering_eigen": T("Eigen waarde", "Own value", "Eigener Wert"),
    "vlaanderen": T("Vlaams capaciteitstarief", "Flemish capacity tariff", "Flämischer Kapazitätstarif"), "regel_piekafvlakking": T("Piekafvlakking", "Peak shaving", "Spitzenkappung"),
}

# Uitleg die naar een plek verwijst die er niet meer is: het stukje tekst wordt vervangen, de rest blijft letterlijk (oud, nieuw).
UITLEG_ANDERS: list[tuple[T, T]] = [
    (T("Nul op de Meter, drempels van Auto laadt en prijsverschil.", "Zero Grid, thresholds of Car charges and price difference.", "Null am Zähler, Schwellen von Auto lädt und Preisunterschied."),
     T("Nul op de Meter en de drempels van Auto laadt.", "Zero Grid and the thresholds of Car charges.", "Null am Zähler und die Schwellen von Auto lädt.")),
    (T("(Nul op de Meter, drempels van Auto laadt, prijsverschil)", "(Zero Grid, thresholds of Car charges, price difference)", "(Null am Zähler, Schwellen von Auto lädt, Preisunterschied)"),
     T("(Nul op de Meter en de drempels van Auto laadt)", "(Zero Grid and the thresholds of Car charges)", "(Null am Zähler und die Schwellen von Auto lädt)")),
    (T("(of bij Alles tonen)", "(or with Show every block)", "(oder bei Jeden Teil zeigen)"), T("(of met Toon alles)", "(or with Show everything)", "(oder mit Alles zeigen)")),
]

# Uitleg van vroeger die bewust niet meegaat, met de reden. De plek (tabblad of tegel) is de sleutel; zie ``losse_uitleg``.
UITLEG_WEG: dict[str, str] = {
    "tab:basis": "Uitleg van het tabblad Basis, dat vervalt.",
    "tab:standaard:batterij": "Uitleg van het tabblad Standaard, dat vervalt.",
    "tab:expert": "Uitleg van het tabblad Expert, dat vervalt.",
    "tegel:experimenten": "Ging over het tonen van een experiment in het menu. De tegel Experimenten (23-12-2026) heeft een eigen zin bovenaan en elk experiment heeft zijn eigen uitleg.",
    "rij:cmkort": "Verwijst naar de tweede contracttegel, die er niet meer is.",
    "rij:contract_aanpassen": "De knop Contract aanpassen is nu de laag Klopt er iets niet?.",
    "rij:prijsverschil": "Het prijsverschil is niet meer in te stellen; de alleen-lezen regel heeft een eigen uitleg.",
}

# Instellingen waar de rijen van ``tegels.py`` geen eigen rij voor hebben (ze stonden in een samengestelde rij of in een venster met een eigen element): de kaart krijgt hier hun naam en keuzes.
ZONDER_RIJ = ("stuurmodus", "slijtage_aan", "slijtage_wissel", "te_warm_vanaf", "bonus_auto", "bonus_tot", "afwezig_tot", "ems_aansluiten", "ems_gevraagd", "nom_uurgeschiedenis", "sensor_warmtepomp", "volg_ha_kleuren")
# Wat een sensorveld zoekt, voor de velden zonder eigen rij (dezelfde soorten als in het venster Sensoren van vroeger).
KIES = {"sensor_warmtepomp": {"pick": True, "pick_kind": "warmtepomp"}}


def in_taal(o: Any, lang: str) -> Any:
    """``o`` met elke tekst (``T``) in een taal."""
    if isinstance(o, T):
        return o[LANGS.index(lang)]
    if isinstance(o, dict):
        return {k: in_taal(v, lang) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [in_taal(v, lang) for v in o]
    return o


def entiteit(key: str) -> str:
    """Entiteit-id van een instelling."""
    try:
        from . import settings as S
    except ImportError:
        import settings as S  # type: ignore[no-redef]
    return f"{S.BY_KEY[key].platform}.batterijplan_pro_{key}"


def sleutel(entity: str) -> str:
    """number.batterijplan_pro_mt1_soc_min -> mt1_soc_min."""
    return entity.partition(".")[2].removeprefix("batterijplan_pro_")


def per_eenheid(key: str, units: Any) -> list[str]:
    """mtX_soc_min -> mt1_soc_min, mt2_soc_min ..., alleen de batterijen die er zijn."""
    return [key.replace("mtX", str(u).lower()) for u in units] if "mtX" in key else [key]


def _heeft(it: dict[str, Any], key: str) -> bool:
    return any(isinstance(x, dict) and isinstance(x.get("entity"), str) and sleutel(x["entity"]) == key for x in it.get("rows") or [])


def _plek_tegel(it: dict[str, Any]) -> str | None:
    """Waar de uitleg van een tegel van vroeger heen gaat. Herkend aan wat erin staat, niet aan de naam: die verschilt per taal."""
    vast = {"ems": "y_ems", "meldingen": "tegel:meldingen", "check": "controle", "apparaten": "b_model", "wissel": "b_wissel"}.get(str(it.get("element")))
    if vast:
        return vast
    if it.get("som") in ("eenheden", "sensoren"):
        return "tegel:batterijen" if it["som"] == "eenheden" else "tegel:meter"
    if it.get("verborgen"):
        return "tegel:contract"
    return next((plek for key, plek in ((C.CONF_RULE_EV, "a_aan"), ("nom_aan", "p_nom"), ("experiment_slijtage", "tegel:experimenten")) if _heeft(it, key)), None)


def _plek_rij(r_: dict[str, Any], tegel: dict[str, Any]) -> str | None:
    """Waar de uitleg van een samengestelde rij heen gaat. De uitleg van een gewone instelling blijft bij die instelling (None)."""
    soort = str(r_.get("type") or "")
    if soort in ("cm", "regio", "bonus", "afwezig", "backupinfo", "cmkort", "prijsverschil"):
        return {"cm": "c_lev", "regio": "s_vl", "bonus": "c_bonus", "afwezig": "p_weg", "backupinfo": "y_backup", "cmkort": "rij:cmkort", "prijsverschil": "rij:prijsverschil"}[soort]
    if soort == "section" and r_.get("klap") and tegel.get("verborgen"):
        return "laag:contract:pro"
    if soort == "knop":
        doel = {sleutel(str((a.get("data") or {}).get("entity_id", ""))) for a in r_.get("acties") or []}
        return "y_backup" if doel & {"backup_maken", "backup_terugzetten"} else "y_std" if "afstelling_standaard" in doel else None
    return None


def standaarden() -> dict[str, Any]:
    """{sleutel: standaardwaarde zoals de entiteit hem toont}, uit ``const.DEFAULTS``; ``mtX`` = per batterij. Hiermee ziet de kaart of iets nog op automatisch staat, en zet "Weer automatisch" het terug."""
    try:
        from . import settings as S
    except ImportError:
        import settings as S  # type: ignore[no-redef]
    uit: dict[str, Any] = {}
    for d in S.SETTING_DEFS:
        std = C.DEFAULTS.get(d.opt)
        if d.platform == "number" and isinstance(std, (int, float)):
            std = round(std * d.scale, 6)
        uit.setdefault(re.sub(r"(^|_)mt[1-9](?=_|$)", r"\1mtX", d.key), std)
    return uit


def afstelling() -> list[str]:
    """De sleutels die de knop Afstelling terug naar standaard terugzet (``backup.TUNING``): de kaart vraagt eerst en laat zien wat er verandert."""
    try:
        from . import backup as B
    except ImportError:
        import backup as B  # type: ignore[no-redef]
    return list(B.TUNING)


def standaarden_land() -> dict[str, dict[str, Any]]:
    """{land: {sleutel: standaardwaarde}} van de instellingen waarvan de standaard per land verschilt (``settings.LAND_KEYS``), zoals een nieuwe installatie in dat land ze krijgt. De energiebelasting staat er
    niet bij: die is leeg en volgt de tabel per jaar (die heeft de kaart al)."""
    try:
        from . import settings as S
    except ImportError:
        import settings as S  # type: ignore[no-redef]
    return {land: {k: v for k, v in S.land_standaard(land).items() if v is not None and k != C.CONF_COUNTRY} for land in C.COUNTRIES}


def losse_uitleg(kaart: dict[str, Any]) -> list[tuple[str, str]]:
    """[(plek, tekst)] van elke uitleg van vroeger die niet bij een gewone instelling hoort: van een tabblad, een tegel of een samengestelde rij."""
    basis, standaard, expert = kaart["tabs"]
    uit: list[tuple[str, str]] = [("tab:basis", basis.get("info", "")), ("tab:expert", expert.get("info", ""))]
    alineas = standaard.get("info", "").split("\n\n")
    uit += [("tab:standaard:batterij", alineas[0]), *(("tegel:mag", a) for a in alineas[1:])]  # de tweede alinea gaat over de regels: die staan in de tegel Sturen en regels
    for tab in kaart["tabs"]:
        for it in tab["items"]:
            if it.get("info"):
                uit.append((_plek_tegel(it) or "?", it["info"]))
            for rij in it.get("rows") or []:
                if rij.get("info") and (not rij.get("entity") or rij.get("type")):
                    plek = _plek_rij(rij, it)
                    uit.append((plek or "?", rij["info"]))
    return [(plek, tekst) for plek, tekst in uit if tekst]


def alle_rijen(kaart: dict[str, Any]) -> list[dict[str, Any]]:
    """Elke rij van de tegels, ook die in de details van een batterij."""
    uit: list[dict[str, Any]] = []

    def lopen(rows: Any) -> None:
        for x in rows or []:
            if isinstance(x, dict):
                uit.append(x)
                for u in x.get("units") or []:
                    lopen(u.get("rows"))
    for tab in kaart["tabs"]:
        for it in tab["items"]:
            lopen(it.get("rows"))
    return uit


def _anders(tekst: str, lang: str) -> str:
    for oud, nieuw in UITLEG_ANDERS:
        tekst = tekst.replace(in_taal(oud, lang), in_taal(nieuw, lang))
    return tekst


def _bron_rijen(kaart: dict[str, Any]) -> dict[str, Any]:
    """De tegels van vroeger zoals de kaart ze nodig heeft: als bron van de rijen. Zonder de link onderaan, zonder de uitleg van een tabblad of tegel (die heeft al een plek, of vervalt: ``UITLEG_WEG``) en
    zonder de rijen die er niet meer zijn (de korte contractregel, de knop naar de tweede contracttegel, het oude prijsverschil)."""
    def weg(r_: Any) -> bool:
        return isinstance(r_, dict) and (r_.get("type") in ("cmkort", "prijsverschil") or (r_.get("type") == "knop" and bool(r_.get("tegel"))))
    return {**{k: v for k, v in kaart.items() if k not in ("foot", "tabs")}, "tabs": [
        {**{k: v for k, v in tab.items() if k not in ("info", "items")}, "items": [
            {**{k: v for k, v in it.items() if k not in ("info", "rows")}, **({"rows": [r_ for r_ in it["rows"] if not weg(r_)]} if it.get("rows") is not None else {})} for it in tab["items"]]}
        for tab in kaart["tabs"]]}


def maak(kaart: dict[str, Any], tr: dict[str, Any], lang: str = "nl", units: Any = ("MT1", "MT2")) -> dict[str, Any]:
    """De kaart Instellingen in de nieuwe indeling. ``kaart``: de kaart met de tegels van ``tegels.maak``, al in de taal ``lang``; die gaat mee als bron van de rijen (zie ``_bron_rijen``)."""
    try:
        from . import tegels as TG
    except ImportError:
        import tegels as TG  # type: ignore[no-redef]
    t = TT.vertaler(lang)
    namen = tr.get("entity") or {}
    velden: dict[str, dict[str, Any]] = {}
    for key in ZONDER_RIJ:
        e = entiteit(key)
        uit = (namen.get(e.partition(".")[0]) or {}).get(key) or {}
        velden[key] = {"entity": e, "name": uit.get("name", key), **({"labels": uit["state"]} if uit.get("state") else {}), **KIES.get(key, {})}
    for rij in alle_rijen(kaart):  # alleen wat naar een plek verwijst die er niet meer is krijgt een andere tekst
        e = rij.get("entity") or next((str((a.get("data") or {}).get("entity_id")) for a in rij.get("acties") or [] if not rij.get("standaard")), None)
        if not isinstance(e, str) or "batterijplan_pro_" not in e:
            continue
        for wat in ("info", "hint"):
            if isinstance(rij.get(wat), str) and _anders(rij[wat], lang) != rij[wat]:
                velden.setdefault(sleutel(e), {})[wat] = _anders(rij[wat], lang)
    regels = in_taal(REGELS, lang)
    tegels = in_taal(TEGELS, lang)
    op_id: dict[str, dict[str, Any]] = {**{x["id"]: x for x in regels}, **{f"tegel:{x['id']}": x for x in tegels}}
    lagen: dict[str, str] = {}
    controle = ""
    for plek, tekst in losse_uitleg(kaart):
        tekst = _anders(tekst, lang)
        if plek in UITLEG_WEG:
            continue
        if plek == "controle":
            controle = tekst
        elif plek.startswith("laag:"):
            lagen[plek[5:]] = tekst
        else:
            doel = op_id[plek]
            if tekst not in (doel.get("info") or ""):
                doel["info"] = "\n\n".join(x for x in (doel.get("info"), tekst) if x)
    for x in regels:  # wat alleen de test gebruikt gaat niet mee naar het scherm
        for k in ("nrs", "acties", "waarden", "extra"):
            x.pop(k, None)
    blokken = []
    for b in BLOKKEN:
        naam = in_taal(b["naam"], lang)
        bron = "Contract" if b.get("persoonlijk") else TG.NOM_NAAM if b.get("knop") else ""  # beslist over de extra zin bij je contract en over het vergeten van wat Nul op de Meter leerde
        rijen = [{"entity": entiteit(k)} for key in b["velden"] for k in per_eenheid(key, units)]
        knop = TG.standaard_knop(rijen, naam, t, bron) or {}
        blok = {"tegel": b["tegel"], "naam": naam, "laag": b["laag"], **{k: v for k, v in (knop or TG.standaard_teksten(naam, t, bron)).items() if k in ("hint", "vraag", "acties")}, **({"wanneer": b["wanneer"]} if b.get("wanneer") else {})}
        if b.get("meldingen"):
            blok["meldingen"] = next(it["standaard"]["meldingen"] for tab in kaart["tabs"] for it in tab["items"] if it.get("element") == "meldingen")
        blokken.append(blok)
    zoek = [{"id": k, "naam": in_taal(v["naam"], lang), "tegel": v["tegel"], "regel": v["regel"]} for k, v in {**ACTIES, **WAARDEN}.items()]
    return {"type": ELEMENT, "title": kaart["title"], "icon": kaart["icon"], "taal": kaart["taal"], "tegels": tegels, "regels": regels, "blokken": blokken, "zoek": zoek, "kort": in_taal(KORT, lang), "velden": velden,
            "laagnaam": in_taal(LAGEN, lang), "lagen": lagen, "std": standaarden(), "std_land": standaarden_land(), "afstelling": afstelling(), "controle": {"naam": t("Controleer mijn installatie"), "info": controle}, "vloer_ct": C.SPREAD_FLOOR_CT, "salderen_tot": C.SALDEREN_TOT,
            "zekering": {"standaard": FG.ZEKERING_A, "keuzes": {k: [str(a) for a in v] for k, v in FG.AMPS.items()}}, "rijen": _bron_rijen(kaart)}
