# Spec — vendor-jar-detectie en startgedrag

## Problem Statement

De technieker opent ZENiX Bridge op een machine waar de RingBus Tool netjes geïnstalleerd
staat, en krijgt geen werkende app: de vendor-jar wordt niet gevonden. De zoektocht dekt de
echte installatie niet (de Tool schrijft geen registry-sleutels en bewaart zijn
`configuration.jar` in `modules\ext`, terwijl de app vooral in `lib` en in de registry zoekt),
en als er niets gevonden wordt, is er geen weg vooruit: geen knop om het bestand zelf aan te
wijzen, geen lijst van waar er gezocht is, en in het slechtste geval een fout in plaats van
een bruikbaar venster. Wie de Tool verplaatst of herinstalleert, moet kunnen zien welk bestand
de app gebruikt en waarom een keuze ongeldig is.

## Solution

De Bridge start altijd. Zolang er geen geldige vendor-jar is, staat de conversie geblokkeerd en
toont een banner boven de dropzone wat er ontbreekt, met de acties **Jar aanwijzen…**,
**Opnieuw zoeken** en **Vergeet keuze**. De app zoekt in een vaste, begrensde orde, valideert
een gevonden of aangewezen bestand aan de klassen die erin zitten (niet aan de naam), bewaart
de keuze per gebruiker, en toont in de footer altijd welk pad en welke detectiebron gebruikt
wordt. Een ongeldige bewaarde keuze valt nooit stil terug op een andere installatie. De CLI
krijgt dezelfde semantiek via `--vendor-jar` en een onderscheiden exitcode, zodat CI en
helpdesk hetzelfde gedrag zien als de gebruiker.

## User Stories

1. Als technieker wil ik dat het venster opent ook zonder vendor-jar, zodat ik kan zien wat er
   mis is en het zelf kan oplossen.
2. Als technieker wil ik de vendor-jar zelf kunnen aanwijzen, zodat ik niet afhankelijk ben van
   een detectie die mijn installatie niet kent.
3. Als technieker wil ik een map kunnen aanwijzen waarin de app de kandidaten toont, zodat ik
   niet hoef te weten dat het bestand in `modules\ext` staat.
4. Als technieker wil ik dat de app mijn keuze onthoudt, zodat ik niet bij elke start opnieuw
   hoef aan te wijzen.
5. Als technieker wil ik altijd zien welk bestand de app gebruikt en waar het vandaan kwam,
   zodat ik weet dat ik met de juiste RingBus Tool werk.
6. Als technieker wil ik een duidelijke melding wanneer een bestand geen vendor-jar is, zodat
   ik niet met een kapot bestand probeer te converteren.
7. Als technieker wil ik de geprobeerde paden kunnen kopiëren voor de helpdesk, zodat ik niet
   hoef uit te leggen waar de app gezocht heeft.
8. Als technieker wil ik "Opnieuw zoeken" na een herinstallatie, zonder de app te herstarten.
9. Als technieker wil ik een ongeldige bewaarde keuze kunnen vergeten, zodat de app niet
   vastloopt op een pad dat niet meer bestaat.
10. Als IT'er wil ik `ZENIX_VENDOR_JAR` kunnen zetten voor een uitrol, zodat elke machine
    dezelfde jar gebruikt.
11. Als IT'er wil ik dat `RINGBUSTOOL_HOME` blijft werken, zodat bestaande scripts niet breken.
12. Als CI-gebruiker wil ik `--vendor-jar` op elk CLI-commando, zodat de pipeline geen GUI of
    configuratie nodig heeft.
13. Als CI-gebruiker wil ik exitcode 2 bij een configuratiefout en 1 bij een conversiefout,
    zodat een pipeline het verschil ziet.
14. Als CI-gebruiker wil ik dat `--selftest` het gebruikte pad, de bron en de geldigheid als
    JSON rapporteert, zodat een build kan falen op een verkeerde jar.
15. Als commissingenieur wil ik dat de app nooit stil een andere installatie kiest dan ik
    aanduidde, zodat een project niet met een andere Tool-versie geconverteerd wordt.
16. Als commissingenieur wil ik een waarschuwing wanneer de jar-identiteit afwijkt, zonder dat
    de conversie geblokkeerd wordt, zodat een ouder project nog werkt.
17. Als gebruiker met de Tool op een netwerkshare wil ik een UNC-pad kunnen aanwijzen, zodat
    een gedeelde installatie bruikbaar is.
18. Als gebruiker wil ik dat het starten snel blijft en niet wacht op een scan van alle
    schijven, zodat de app niet traag aanvoelt.
19. Als gebruiker wil ik een diepe scan kunnen starten, met voortgang en annuleren, zodat ik
    bij een afwijkende installatie toch iets vind.
20. Als gebruiker wil ik dat de app de vendor-jar nooit kopieert, zodat ik weet dat er maar
    één waarheid is en er geen licentiekwestie ontstaat.
21. Als ontwikkelaar wil ik de detectie kunnen testen zonder een echte vendor-jar, zodat de
    publieke repo en CI geen vendor-code bevatten.
22. Als ontwikkelaar wil ik dat de GUI, de CLI en de zelftest dezelfde detectie gebruiken,
    zodat er geen tweede, afwijkende zoeklogica ontstaat.

## Implementation Decisions

- **Eén seam.** De kern krijgt `resolve_vendor_jar(config, env, probes)` met een resultaat
  `{path, source, valid, candidates, reason}`; `validate_vendor_jar(path)` is de interne helper
  die de zip opent en `com/euroicc/ringbus/config/Configuration.class` eist. GUI, CLI en
  zelftest consumeren alleen dat resultaat — geen eigen detectielus.
- **Volgorde:** `ZENIX_VENDOR_JAR` (exacte jar) → bewaarde keuze → `RINGBUSTOOL_HOME`
  (installatiemap-hint) → vaste paden met glob `EuroICC\RingBusTool*\ringbustool\modules` →
  pad van een lopend `RingBusTool.exe` → `PATH` → `app/lib` als laatste redmiddel.
- **Binnen een modules-map: `ext` vóór `lib`; `configuration.jar` vóór `configuration-*.jar`.**
  Zo kan een oude hernoemde kopie de vendor-originele niet overschaduwen.
- **Geen registry-detectie** (ADR 0005): de referentie-installatie is registry-vrij.
- **Validatie bij het opstarten**, niet bij elke conversie. De conversie vangt een verdwenen of
  gewijzigde jar op en toont dezelfde fout, zonder traceback.
- **Nooit kopiëren** (ADR 0003): enkel het pad wordt bewaard.
- **Configuratie per gebruiker** in `%APPDATA%\ZENiX Bridge\config.json` (ADR 0001).
- **Geen stille fallback** (ADR 0004): een ongeldige bewaarde keuze faalt met uitleg; een
  expliciete "Opnieuw zoeken" mag ze negeren mét melding, en "Vergeet keuze" wist ze.
- **Vijf foutcodes** met één Nederlandse zin in de UI; code, pad en bron alleen in "Diagnose
  kopiëren": `VENDOR_JAR_MISSING`, `VENDOR_JAR_INVALID`, `VENDOR_JAR_UNREADABLE`,
  `JAVA_MISSING`, `PROJECT_KEY_MISSING`.
- **UI:** banner boven de dropzone zolang de status niet groen is (met de drie acties), plus
  een compacte footerregel met pad en detectiebron. De banner verdwijnt bij een geldige jar.
- **Diepe scan:** alleen lokale vaste schijven, maximaal 5 niveaus diep, hard plafond van 90
  seconden, altijd annuleerbaar, met een rapport "N mappen bekeken". Netwerkshares en USB
  worden alleen betreden wanneer de gebruiker die map zelf aanwijst.
- **CLI:** `--vendor-jar PATH` op elk commando, `ZENIX_VENDOR_JAR` als env, exitcode 2 bij een
  configuratiefout; `--selftest` geeft JSON met `vendor_jar`, `source` en `valid`.
- **Versie en identiteit:** de status toont pad, detectiebron en sha256; een versie uit de
  jar-manifest wordt getoond wanneer ze beschikbaar is, nooit geraden. Een afwijkende
  identiteit is een waarschuwing, geen blokkade.

## Testing Decisions

- Goede tests toetsen gedrag aan de rand van de seam: invoer (env, config, mappenstructuur,
  jar-inhoud) → resultaat (`path`, `source`, `valid`, `reason`), niet interne functieaanroepen.
- De seam wordt getest met tijdelijke mappen en een **fake vendor-jar in de repo**
  (`tests/fixtures/fake-vendor.jar`), plus gevallen "verkeerde jar", "onleesbaar bestand",
  "lege map" en "meerdere kandidaten".
- De CI-scan op vendor-jars krijgt een smalle allowlist voor precies dat fixturepad, met een
  test die bewijst dat een `configuration-*.jar` elders nog steeds geweigerd wordt.
- Prior art: de bestaande tests rond `vendor_jar()` in `tests/test_vendor_jar.py`.
- De CLI krijgt subproces-tests voor exitcodes 0/1/2 en voor de JSON van `--selftest`.
- De GUI krijgt geen pixel- of venstertests; enkel de pure mapping van resultaat → statusregel
  en bannerzichtbaarheid wordt getest.

## Out of Scope

- De vendor-jar meebundelen of kopiëren; een eigen serialisatie in Python.
- Automatisch wisselen tussen meerdere RingBus Tool-versies.
- Standaard scannen van netwerkshares of USB-stations.
- Registry-detectie (komt terug alleen met bewijs en een nieuwe ADR).
- macOS/Linux-GUI, auto-update, installer of signing.
- Wijzigingen aan het projectformaat of het werkboek.

## Further Notes

- Referentie voor de detectie is de W11-VM met RingBusTool 1.4.1: `modules\ext\configuration.jar`
  is de vendor-originele, `modules\lib\configuration-1.4.1.jar` is een oude handmatige kopie;
  er is geen registry-entry. Verifieer een release op die VM, niet enkel in unit tests.
- `jaxb-api.jar` blijft meegeleverd in `app/lib`; enkel de vendor-jar is van de leverancier.
- De beslissingen staan in `docs/adr/0001`–`0005`; termen komen uit `GLOSSARY.md`.
