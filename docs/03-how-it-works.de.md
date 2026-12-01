# 03 · So funktioniert es

*[Zurück zur README](../README.de.md) · English: [03-how-it-works.md](03-how-it-works.md) · Nederlands: [03-how-it-works.nl.md](03-how-it-works.nl.md)*

## Der Plan

Pro macht je Viertelstunde einen Plan, so weit die Preise bekannt sind. Die Basis ist **Null am Zähler**: den Zähler so nah wie möglich bei null halten. Nur wenn etwas anderes mehr bringt, weicht Pro davon ab: aus dem Netz laden, für später halten, entladen oder einspeisen.

Handeln nach Preis lohnt sich erst, wenn der Preisunterschied größer ist als das, was beim Laden und Entladen verloren geht (der gemessene Wirkungsgrad deiner Speicher), plus 2 Cent je kWh.

## Verschleiß einrechnen

Standardmäßig aus: nur der Wirkungsgrad und die 2 Cent zählen. Mit eingeschaltetem Schalter (Einstellungen, Experte, Batterie und Plan) gibt es zwei Wege:

- **Mit Marstek Capacity Monitor und eingeschaltetem „Mit dem EMS verbinden“** nutzt Pro die gemessenen Werte dieser App: die Zyklen und das Alter jedes Speichers. Pro hält den Plan dann im Zyklenbudget der Garantie. Die kleinsten Gewinne fallen zuerst weg; Strom für dein Haus wird nie begrenzt. Trage in dieser App das Kaufdatum jedes Speichers ein.
- **Ohne diese Werte** trägst du **Verschleiß je kWh** selbst ein, in Cent. Standard 0. Pro zählt den Betrag zu den 2 Cent dazu.

Die Rechnung für diesen Betrag: Kaufpreis / Garantiezyklen / Kapazität in kWh. Beispiel: € 1500 / 6000 / 5,12 kWh = ungefähr 5 Cent. Pro rechnet das nicht selbst aus.

## Mehrere Speicher

Pro arbeitet mit einem bis neun Speichern.

- Bei wenig Bedarf arbeitet ein Speicher. Bei mehr Bedarf kommen Speicher dazu.
- Welcher Speicher vorangeht, wechselt je Tag oder je Woche (Einstellungen, Experte, Verschleiß verteilen).
- Kennt Pro die Zyklen aller Speicher und können sie gleich viel Leistung liefern, geht der Speicher mit den wenigsten Zyklen öfter voran.
- Jeder Speicher stoppt bei seinem eigenen niedrigsten und höchsten Ladestand; die anderen machen weiter.
- Je Speicher wählst du, ob Pro ihn steuern darf.
- In der Ansicht Messwerte zeigt die Zeichnung vier Speicher und zählt den Rest dazu.

## Warum steht Pro auf Schatten?

Pro beginnt immer im Schatten: er rechnet mit und zeigt, was er tun würde, steuert aber nichts. Soll Pro steuern, stelle den Schalter selbst auf **Steuern** und bestätige. Sorge dafür, dass nichts anderes gleichzeitig die Batterie steuert (eine andere Regelung oder die App des Herstellers). Pro steuert eine Batterie erst, nachdem du diese Batterie bestätigt hast.

Pro kann auch im Schatten stehen, nachdem etwas anderes übernommen hat: stelle den Schalter dann erneut auf Steuern.

## Was bedeutet „Lernend“?

Auf der Statuskarte lernen zwei Dinge:

- **Verbrauch lernen**: Pro lernt je Tagesstunde, wie viel dein Haus verbraucht. In den ersten sieben Tagen steht dort, dass er noch lernt, danach, dass er laufend lernt.
- **Null am Zähler**: Pro lernt, wie straff er das Netz bei null hält. Zuerst „misst noch“, dann „Lernend“ mit einem Urteil (ordentlich, gut, sehr gut) und später „Abgestimmt“. Lernen zählt nur in Stunden, in denen Null am Zähler wirklich möglich war.

Du musst nichts tun. Tippe auf das (i) für die Einzelheiten.

## Sicherheit

- Pro steuert nicht, solange etwas anderes den Speicher steuert, und tritt zurück, wenn etwas anderes übernimmt. Nach 30 ruhigen Minuten beginnt er von selbst wieder, höchstens einmal am Tag.
- Ein Speicher mit fehlendem oder unmöglichem Wert wird nach 10 Sekunden gestoppt; die anderen regeln weiter.
- Beim Stoppen von Home Assistant, beim Neuladen oder zurück im Schatten gibt Pro die Speicher zurück.
- Pro ist Software. Er ersetzt keine Absicherung deiner Anlage. Du bleibst für die richtigen Einstellungen und eine sichere Anlage verantwortlich.

Weiter: [04 · Wartung und Aktualisieren](04-maintenance.de.md)
