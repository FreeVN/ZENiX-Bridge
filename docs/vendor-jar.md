# De RingBus Tool-bibliotheek (vendor-jar)

ZENiX Bridge leest en schrijft het projectformaat met de bibliotheek die bij de
**RingBus Tool** hoort: `configuration.jar` (of `configuration-<versie>.jar`) in
`ringbustool\modules`. Die bibliotheek zit **niet** in de app — ze is van EuroICC
en wordt niet meegeleverd of gekopieerd.

Zonder een geldige vendor-jar opent de app wel, maar kan ze niet converteren. De
banner boven het sleepvak zegt dan wat er ontbreekt.

## Waar de app zoekt

De app probeert deze bronnen in deze volgorde, en stopt bij de eerste geldige:

1. **`ZENIX_VENDOR_JAR`** — het volledige pad naar één jar (bedoeld voor uitrol en CI).
2. **Je bewaarde keuze** — de jar die je zelf hebt aangeduid.
3. **`RINGBUSTOOL_HOME`** — de installatiemap, de `ringbustool`-map of de `modules`-map.
4. **Vaste installatiepaden** — `Program Files\EuroICC\RingBusTool*\ringbustool\modules`.
5. **Een lopende RingBus Tool** — het pad van `RingBusTool.exe`.
6. **`PATH`** — als `RingBusTool.exe` daar bereikbaar is.
7. **`app\lib`** — enkel als ontwikkelroute.

Binnen een `modules`-map gaat `ext` vóór `lib`, en `configuration.jar` vóór
`configuration-<versie>.jar`. Zo wint de originele leveranciersbibliotheek van een
oude, hernoemde kopie.

!!! note "Geen registry"
    De RingBus Tool schrijft geen registry-sleutels. De app zoekt daar dus niet.
    Staat je installatie op een andere plaats of schijf, wijs ze dan zelf aan.

## Zelf aanwijzen

- **Jar aanwijzen…** — kies het bestand, bijvoorbeeld
  `C:\Program Files\EuroICC\RingBusTool 1.4.1\ringbustool\modules\ext\configuration.jar`.
- **Map kiezen…** — kies de RingBus Tool-map; de app toont de kandidaten die ze
  daar vindt en laat je kiezen.

De app controleert of het bestand echt een RingBus Tool-bibliotheek is (niet op de
naam, wel op de klassen die erin zitten). Daarna wordt je keuze per gebruiker
bewaard in `%APPDATA%\ZENiX Bridge\config.json`, zodat je dit maar één keer doet.

## Opnieuw zoeken en vergeten

- **Opnieuw zoeken** herhaalt de detectie zonder de app te herstarten. Staat er een
  ongeldige keuze bewaard, dan zegt de app dat en zoekt ze verder.
- **Vergeet keuze** wist enkel de bewaarde vendor-jar; de rest van je instellingen
  blijft staan.
- **Diepe scan…** doorzoekt je lokale vaste schijven, maximaal vijf mappen diep en
  hoogstens 90 seconden. Je kunt de scan altijd stoppen; achteraf zie je hoeveel
  mappen er bekeken zijn. Netwerkshares en USB-stations worden niet automatisch
  doorzocht — wijs die map zelf aan.

## Als het niet lukt

De banner toont één zin en een code. **Diagnose kopiëren** zet de code, het pad en
de geprobeerde bronnen op je klembord — handig voor de helpdesk.

| Code | Wat het betekent | Wat je doet |
|---|---|---|
| `VENDOR_JAR_MISSING` | Er is geen bibliotheek gevonden. | Wijs de jar aan, of installeer de RingBus Tool. |
| `VENDOR_JAR_INVALID` | Het bestand is geen RingBus Tool-bibliotheek. | Kies `configuration.jar` uit de RingBus Tool-installatie. |
| `VENDOR_JAR_UNREADABLE` | Het bestand kan niet gelezen worden. | Controleer rechten en of de RingBus Tool het bestand niet vergrendelt. |
| `JAVA_MISSING` | De meegeleverde Java ontbreekt. | Herinstalleer ZENiX Bridge. |
| `PROJECT_KEY_MISSING` | Er is geen projectsleutel voor dit project. | Voeg de sleutel toe of lees de dongle uit — zie [Je sleutel](sleutels.md). |

## Waarom de app de bibliotheek niet meelevert

De vendor-jar is eigendom van EuroICC. De app bewaart daarom enkel het **pad** en
kopieert het bestand nooit naar de app-map. Verplaats of verwijder je de RingBus
Tool, dan vraag de app opnieuw om de bibliotheek aan te wijzen — dat is zichtbaar
en eerlijk, en het voorkomt dat er met een verouderde kopie wordt geconverteerd.

De Bridge doet geen buscommunicatie en maakt geen elementen aan: na het
terugschrijven controleer je het project in de RingBus Tool, dat blijft de norm.
