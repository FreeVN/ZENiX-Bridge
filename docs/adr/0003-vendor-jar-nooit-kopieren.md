# De vendor-jar wordt nooit gekopieerd of meegebundeld

De Bridge bewaart enkel het **pad** naar de vendor-jar en kopieert het bestand nooit naar
`%APPDATA%`, `app/lib` of de exe. Het is een commerciële bibliotheek van EuroICC: herverdelen
mag niet, en de publieke repo en CI weren vendor-jars al bewust. Een kopie zou de app ook laten
werken met een verouderde Tool-versie zonder dat iemand het merkt.

**Considered Options:** de jar bij de eerste keuze naar appdata kopiëren (zelfstandiger, maar
herverdeling en een verborgen tweede waarheid); de jar in de exe bundelen (zelfde probleem,
plus een grotere download).

**Consequences:** verdwijnt of verhuist de RingBus Tool, dan werkt de Bridge niet meer tot de
gebruiker opnieuw aanwijst. Dat is zichtbaar en eerlijk; de foutmelding moet het pad en de knop
"Jar aanwijzen" tonen.
