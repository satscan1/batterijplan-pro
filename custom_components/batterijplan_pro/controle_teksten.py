"""The texts of "Check my installation". One source: the card gets them written into its code (``js_blok``, a test keeps the two equal) and
what Pro shares (``ems.controle``) reads them here. Pure: no Home Assistant."""
from __future__ import annotations

try:
    from . import indeling
except ImportError:  # the tests load the module on its own
    import indeling  # type: ignore[no-redef]

LANGS = ("nl", "en", "de")

NAAM = {
    "p1": ("P1-meter", "P1 meter", "P1-Zähler"),
    "prijs": ("Prijsbron en contract", "Price source and contract", "Preisquelle und Vertrag"),
    "zon": ("Zonvoorspelling", "Solar forecast", "Solarprognose"),
    "batterij": ("Batterij", "Battery", "Batterie"),
    "fase": ("Fase", "Phase", "Phase"),
    "meldingen": ("Meldingen", "Notifications", "Benachrichtigungen"),
    "ems": ("EMS-koppeling", "EMS connection", "EMS-Verbindung"),
}

# what Pro says about a part, and the row of the settings where it is put right ('' = nothing to do); the first letter of the row is its tile
TEKST: dict[str, tuple[tuple[str, str, str] | None, str]] = {
    "p1:ok": (("De netmeting komt binnen.", "The grid reading is coming in.", "Die Netzmessung kommt an."), ""),
    "p1:geen_sensor": (("Er is geen sensor voor de netmeter.", "There is no sensor for the grid meter.", "Es gibt keinen Sensor für den Netzzähler."), "m_net"),
    "p1:geen_meting": (("De netmeter geeft nu geen waarde.", "The grid meter gives no value now.", "Der Netzzähler liefert gerade keinen Wert."), "m_net"),
    "prijs:ok": (("De prijzen en het contract zijn compleet.", "Prices and contract are complete.", "Preise und Vertrag sind vollständig."), ""),
    "prijs:geen_prijzen": (("Pro heeft geen prijzen.", "Pro has no prices.", "Pro hat keine Preise."), "c_bron"),
    "prijs:contract_onvolledig": (("Het contract is niet compleet: de prijs die je betaalt klopt dan niet.", "The contract is incomplete: the price you pay is then not right.",
                                   "Der Vertrag ist unvollständig: der Preis, den du zahlst, stimmt dann nicht."), "c_opslag"),
    "zon:niet_ingesteld": (("Geen zonnepanelen ingesteld: Pro rekent zonder.", "No solar panels set up: Pro calculates without them.", "Keine Solaranlage eingerichtet: Pro rechnet ohne."), ""),
    "zon:ok": (("Er is een zonvoorspelling.", "There is a solar forecast.", "Es gibt eine Solarprognose."), ""),
    "zon:geen_voorspelling": (("Geen zonvoorspelling: Pro rekent zonder.", "No solar forecast: Pro calculates without it.", "Keine Solarprognose: Pro rechnet ohne."), "m_voorspel"),
    "batterij:ok": (("Uitlezen en sturen kan.", "Reading and steering are possible.", "Auslesen und Steuern sind möglich."), ""),
    "batterij:geen_batterij": (("Pro vindt geen batterij.", "Pro finds no battery.", "Pro findet keine Batterie."), "b_beheer"),
    "batterij:niet_leesbaar": (("De laadstand of het vermogen is niet te lezen.", "The level or the power cannot be read.", "Ladestand oder Leistung sind nicht lesbar."), "b_sturen"),
    "batterij:zelfcontrole": (("Pro controleert deze batterij nog.", "Pro is still checking this battery.", "Pro prüft diese Batterie noch."), "b_sturen"),
    "batterij:zelfcontrole_fout": (("Uitlezen kan. Pro stuurt deze batterij niet, want de controle ging niet goed.", "Reading works. Pro does not steer this battery, because the check failed.",
                                    "Auslesen geht. Pro steuert diese Batterie nicht, denn die Prüfung ist fehlgeschlagen."), "b_sturen"),
    "batterij:niet_stuurbaar": (("Uitlezen kan, sturen niet.", "Reading works, steering does not.", "Auslesen geht, Steuern nicht."), "b_sturen"),
    "batterij:op_pauze": (("Op pauze.", "Paused.", "Pausiert."), ""),  # the screens put the date in its place (the line carries ``sinds``)
    "batterij:zelf_toegevoegd": (None, "b_sturen"),  # the sentence of HERKEN: the card shows it with a button in more places
    "batterij:entiteiten_uit": (("Er staan benodigde entiteiten uit in de integratie.", "Required entities are switched off in the integration.",
                                 "Benötigte Entitäten sind in der Integration deaktiviert."), "b_sturen"),
    "fase:ok": (("De fase is bekend.", "The phase is known.", "Die Phase ist bekannt."), ""),
    "fase:fase_onbekend": (("De fase van deze batterij is niet bekend.", "The phase of this battery is not known.", "Die Phase dieser Batterie ist nicht bekannt."), "s_fase"),
    "meldingen:ok": (("Er is een toestel gekozen voor meldingen.", "A device is chosen for notifications.", "Ein Gerät für Benachrichtigungen ist gewählt."), ""),
    "meldingen:geen_toestel": (("Geen toestel gekozen: Pro kan je niet waarschuwen.", "No device chosen: Pro cannot warn you.", "Kein Gerät gewählt: Pro kann dich nicht warnen."), "n_tel"),
    "ems:aan": (("De koppeling staat aan.", "The connection is on.", "Die Verbindung ist an."), ""),
    "ems:uit": (("De koppeling staat uit. Dat mag.", "The connection is off. That is fine.", "Die Verbindung ist aus. Das ist in Ordnung."), ""),
}

# the same sentence as ``herkenTekst`` in the card (a test keeps them equal)
HERKEN = ("Pro herkent deze batterij zelf en kan hem dan sturen. Je hebt hem zelf toegevoegd, daarom leest Pro hem nu alleen uit.",
          "Pro recognises this battery itself and can then steer it. You added it yourself, so Pro only reads it now.",
          "Pro erkennt diese Batterie selbst und kann sie dann steuern. Du hast sie selbst hinzugefügt, deshalb liest Pro sie jetzt nur aus.")

TEGEL_VAN = {"c": "contract", "b": "batterijen", "m": "meter", "a": "auto", "p": "mag", "s": "aansluiting", "n": "meldingen", "y": "systeem"}  # the first letter of a row
OPLOSSEN = ("Oplossen in Instellingen, bij de tegel {tegel}.", "Fix it in Settings, under the {tegel} tile.", "Beheben in den Einstellungen unter der Kachel {tegel}.")


def naam(onderdeel: str) -> dict[str, str]:
    return dict(zip(LANGS, NAAM.get(onderdeel, (onderdeel,) * 3)))


def tekst(onderdeel: str, code: str) -> dict[str, str]:
    entry = TEKST.get(f"{onderdeel}:{code}")
    return dict(zip(LANGS, (entry[0] or HERKEN) if entry else (code,) * 3))


def oplossen(onderdeel: str, code: str) -> dict[str, str] | None:
    """Where it is put right, in the words of the card; None when there is nothing to put right."""
    rij = TEKST.get(f"{onderdeel}:{code}", (None, ""))[1]
    tegel = next((t for t in indeling.TEGELS if t["id"] == TEGEL_VAN.get(rij[:1])), None)
    return {lg: OPLOSSEN[i].format(tegel=tegel["naam"][i]) for i, lg in enumerate(LANGS)} if tegel else None


def _js(s: str) -> str:
    return "'" + s.replace("\\", "\\\\").replace("'", "\\'") + "'"


def _l(drie: tuple[str, str, str]) -> str:
    return "L(" + ", ".join(_js(s) for s in drie) + ")"


def js_blok() -> str:
    """The function ``checkTekst`` and ``oplosTekst`` as they stand in the card."""
    regels = ["  function checkTekst(L) {  // made from controle_teksten.py: change the texts there",
              "      var NAAM = { " + ", ".join(f"{k}: {_l(v)}" for k, v in NAAM.items()) + " };",
              "      var KLEUR = { groen: ['var(--bp-groen,#66bb6a)', L('In orde', 'OK', 'In Ordnung')], oranje: ['var(--bp-oranje,#ff9800)', L('Aandacht', 'Attention', 'Achtung')], rood: ['var(--bpp-rood,var(--error-color,#db4437))', L('Werkt niet', 'Not working', 'Funktioniert nicht')], grijs: ['var(--bpp-gedempt,var(--secondary-text-color,#9b9b9b))', L('Niet ingesteld (keuze)', 'Not set up (your choice)', 'Nicht eingerichtet (deine Wahl)')] };",
              "      var TEKST = {"]
    regels += [f"        {_js(k)}: [{_l(t) if t else 'herkenTekst(L)'}, {_js(rij)}]," for k, (t, rij) in TEKST.items()]
    regels[-1] = regels[-1].rstrip(",")
    regels += ["      };",
               "      return { naam: NAAM, kleur: KLEUR, tekst: TEKST };",
               "  }",
               "  function oplosTekst(rij, L) {  // where a line of the check is put right, as a sentence with the tile",
               "    return " + _l(tuple(o.replace("{tegel}", "\x00") for o in OPLOSSEN)).replace("\x00", "' + inTegel(rij, L) + '") + ";",  # type: ignore[arg-type]
               "  }"]
    return "\n".join(regels) + "\n"
