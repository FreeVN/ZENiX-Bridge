# GLOSSARY — ZENiX Bridge

De taal van dit product. Enkel termen, geen implementatie.

## Vendor-jar
De door EuroICC meegeleverde `configuration-*.jar` uit de RingBus Tool. Bevat het
projectformaat (Configuration, Element, Ring, Zone, Gateway, …). Zonder vendor-jar kan
de Bridge geen project lezen of schrijven.

## RingBus Tool-installatie
De door EuroICC geïnstalleerde RingBus Tool. Levert de vendor-jar en blijft de
referentie waarmee een bewerkt project visueel gecontroleerd wordt.

## Modules-map
De map `ringbustool\modules` van de RingBus Tool-installatie, met daarin `lib\` en
`ext\`. De vendor-jar hoort daar te staan; de layout is van de leverancier en kan
wijzigen.

## Aangewezen vendor-jar
De vendor-jar die de gebruiker in de Bridge zelf heeft aangeduid. Die keuze hoort bij
die gebruiker en gaat vóór elke automatische detectie.

## Detectiebron
De plek waar de Bridge een vendor-jar vond of hoopt te vinden: de env-var, de bewaarde
keuze, de registry, een vast installatiepad, `PATH` of het pad van een lopend
`RingBusTool.exe`. Bij een fout toont de Bridge de geprobeerde bronnen, zodat duidelijk
is waarom de detectie faalde.

## Projectbestand (`.rbtproject`)
De versleutelde container met het project: de geserialiseerde Configuration,
`project.properties` en de `fb/`-map.

## Werkboek
Het Excel-bestand dat de Bridge maakt en terugleest. Het is een weergave van het
project, niet het project zelf.

## Projectsleutel
De 32-byte sleutel (hex) die het projectbestand ontsluit. Zonder sleutel opent niets.

## Round-trip
Een projectbestand naar werkboek en terug. De belofte: enkel de bewerkte velden
veranderen; de rest blijft wat het was.

## Bron van waarheid
De RingBus Tool. De Bridge bewerkt het projectbestand, doet geen buscommunicatie en
maakt geen elementen aan.
