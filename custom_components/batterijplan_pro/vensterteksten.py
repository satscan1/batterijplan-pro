"""The sentences of the windows Capacity and Advice that are also shared with an EMS. The windows (frontend/batterijplanpro-card.js) hold the same words;
They have to stay equal, so change both sides together."""
from __future__ import annotations

LANGS = ("nl", "en", "de")

# key -> the words per language; the key is the one of the window (TXCAP and TXA in the card)
CAPACITEIT = {
    "f4": ("Nu beschikbaar: {b} kWh. Ideaal nodig (gemiddeld): {o} kWh.", "Available now: {b} kWh. Ideal needed (average): {o} kWh.", "Jetzt verfügbar: {b} kWh. Ideal benötigt (Durchschnitt): {o} kWh."),
    "weinig": ("Nog te weinig dagen: {n} van minimaal {min}. Vanaf {min} dagen volgt een eerste schatting.", "Too few days yet: {n} of at least {min}. A first estimate follows from {min} days.",
               "Noch zu wenige Tage: {n} von mindestens {min}. Ab {min} Tagen folgt eine erste Schätzung."),
}
ADVIES = {
    "izSpreadNaam": ("Prijsverschil om te ontladen", "Price difference to discharge", "Preisunterschied zum Entladen"),
    "izSpreadSub": ("vast: omzettingsverlies plus 2 ct minimaal voordeel", "fixed: conversion loss plus 2 ct minimum gain", "fest: Umwandlungsverlust plus 2 ct Mindestvorteil"),
    "izGeen7": ("Nog te weinig dagen om te vergelijken.", "Too few days yet to compare.", "Noch zu wenige Tage zum Vergleichen."),
    "izMargeNaam": ("Veiligheidsmarge", "Safety margin", "Sicherheitsmarge"),
    "izMargeWhy": ("De voorspelling van je verbruik is {p} % betrouwbaar.", "Your use forecast is {p} % reliable.", "Deine Verbrauchsprognose ist zu {p} % zuverlässig."),
    "izNogLeren": ("Nog aan het leren: dag {x} van 3", "Still learning: day {x} of 3", "Lernt noch: Tag {x} von 3"),
    "izGrof": ("Grof geleerd: dag {x} van 7", "Roughly learned: day {x} of 7", "Grob gelernt: Tag {x} von 7"),
    "izKlaar": ("Continu leren", "Learning continuously", "Lernt laufend"),
}


def drie(t: tuple[str, str, str], **waarden: object) -> dict[str, str]:
    """``{"nl": ..., "en": ..., "de": ...}`` with the values filled in; a number gets a comma in Dutch and German."""
    uit = {}
    for taal, tekst in zip(LANGS, t):
        for k, v in waarden.items():
            tekst = tekst.replace("{%s}" % k, str(v) if taal == "en" or not isinstance(v, str) else v.replace(".", ","))
        uit[taal] = tekst
    return uit


def getal(v: float, decimalen: int) -> str:
    """A number for ``drie``: half up, as the windows round."""
    f = 10 ** decimalen
    return f"{int(v * f + 0.5 + 1e-9) / f:.{decimalen}f}"
