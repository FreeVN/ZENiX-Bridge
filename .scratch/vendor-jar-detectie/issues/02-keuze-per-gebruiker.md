# 02: Bewaarde keuze per gebruiker

**What to build:** de gebruiker wijst één keer een vendor-jar aan en de app onthoudt dat per gebruiker, over een herstart en over een app-update heen. Een keuze die ongeldig is geworden faalt zichtbaar en valt niet terug op een andere installatie.

**Blocked by:** 01

**Status:** ready-for-agent

- [ ] De keuze wordt bewaard in `%APPDATA%\ZENiX Bridge\config.json`; het pad is injecteerbaar zodat tests in een tijdelijke map schrijven.
- [ ] Een bewaarde keuze wint van `RINGBUSTOOL_HOME` en van automatische detectie.
- [ ] Een ongeldige bewaarde keuze geeft `valid: false` met een reden en er wordt geen andere installatie gekozen.
- [ ] "Vergeet keuze" verwijdert enkel de vendor-jar-sleutel en laat de rest van de configuratie staan.
- [ ] Tests dekken: geen config, geldige keuze, ongeldige keuze, corrupt JSON-bestand.
