# Een ongeldige bewaarde keuze valt niet stil terug op een andere installatie

Bewaart de gebruiker een vendor-jar die later ongeldig wordt (Tool verwijderd, pad gewijzigd,
bestand van een andere versie), dan faalt de Bridge met uitleg in plaats van stilzwijgend een
andere RingBus Tool-installatie te kiezen. Auto-detectie kiest alleen wanneer er nog geen keuze
is. De status toont altijd welk pad en welke bron gebruikt wordt.

**Considered Options:** stil terugvallen op de eerstgevonden installatie (de app "werkt", maar
converteert met een Tool-versie die de gebruiker niet koos); blokkeren zonder uitleg (correct
maar onbruikbaar).

**Consequences:** de gebruiker moet soms één klik extra doen. In ruil is elke conversie
herleidbaar tot een concreet bestand, wat bij een vendor-formaat met versieverschillen zwaarder
weegt dan gemak.
