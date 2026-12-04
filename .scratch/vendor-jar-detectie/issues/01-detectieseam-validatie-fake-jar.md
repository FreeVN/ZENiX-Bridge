# 01: Detectieseam, validatie en fake jar

**What to build:** één kernfunctie die de vendor-jar vindt in de vaste orde en valideert, met een resultaat dat pad, detectiebron, geldigheid, kandidaten en reden bevat. Wie de functie aanroept krijgt altijd hetzelfde antwoord, ongeacht of dat vanuit de GUI, de CLI of de zelftest gebeurt.

**Blocked by:** None (can start immediately)

**Status:** ready-for-agent

- [ ] De volgorde is: `ZENIX_VENDOR_JAR` → bewaarde keuze → `RINGBUSTOOL_HOME` → vaste paden (glob op `EuroICC\RingBusTool*\ringbustool\modules`) → pad van een lopend `RingBusTool.exe` → `PATH` → `app/lib`.
- [ ] Binnen een modules-map gaat `ext` vóór `lib` en `configuration.jar` vóór `configuration-*.jar`; alle kandidaten staan in het resultaat.
- [ ] Validatie eist `com/euroicc/ringbus/config/Configuration.class` in de zip; "geen vendor-jar" en "onleesbaar bestand" geven een verschillende reden.
- [ ] `tests/fixtures/fake-vendor.jar` bestaat en de tests dekken: lege map, één kandidaat, meerdere kandidaten, verkeerde jar, onleesbaar bestand.
- [ ] De CI-scan op vendor-jars allowlist precies dat fixturepad, en een test bewijst dat een `configuration-*.jar` elders nog steeds geweigerd wordt.
- [ ] Er is geen registry-code in de detectie.
