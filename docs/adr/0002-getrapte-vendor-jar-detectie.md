# Getrapte vendor-jar-detectie, geen full-disk scan bij het starten

De Bridge zoekt de vendor-jar in een vaste, begrensde volgorde: env-var, bewaarde
keuze, dan vaste installatiepaden (glob op `EuroICC\RingBusTool*\ringbustool\modules`),
het pad van een lopend `RingBusTool.exe` en `PATH`. Een diepe scan over alle lokale
vaste schijven start alleen op expliciete vraag, met voortgang en annuleren. Zo blijft
het starten snel en vermijdt de app de antivirus- en netwerkshare-kost van een
volledige scan; een installatie die de app niet automatisch vindt, wijst de gebruiker
zelf aan (jar-bestand, of map waarin de app de kandidaten toont). Registry-detectie
verviel: de referentie-installatie is registry-vrij (zie 0005).

**Considered Options:** full-disk scan bij elke start (traag, antivirus, onvoorspelbaar);
alleen vaste paden (faalt bij afwijkende installatiemap of andere schijf); alleen de
gebruiker laten aanwijzen (legt de last bij wie het niet weet).

**Consequences:** de automatische detectie is een gemakslaag, geen garantie. Elke
foutmelding moet daarom het gezochte pad én de knop "Jar aanwijzen" bevatten.
