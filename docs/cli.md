# Command line (uit de bron)

De CLI zit in `app/zenix_cli.py`. Er is geen kant-en-klare Linux-binary of
Docker-image meer: de RingBus Tool draait enkel op Windows. Op een server of Pi
draai je de CLI met Python uit de bron.

## Commando's

```
python3 app/zenix_cli.py to-xlsx    <project.rbtproject> [out.xlsx]
python3 app/zenix_cli.py to-project <werkboek.xlsx>      [out.rbtproject]
python3 app/zenix_cli.py keys                  # geladen sleutels + key-ids
python3 app/zenix_cli.py read-key [project]    # sleutel(s) uit de dongle
python3 app/zenix_cli.py selftest              # JRE, vendor-jars en classes
```

Op Windows doet `ZENiXBridge.exe --selftest` hetzelfde.

Elk commando print JSON, zodat je het in scripts kan opvangen:

```json
{"project": "Duizendpoot", "elements": 23, "zones": 2, "rings": 1,
 "out": "/data/Duizendpoot - elementen.xlsx"}
```

## Voorbeeld: in bulk omzetten

```bash
for f in projecten/*.rbtproject; do
  python3 app/zenix_cli.py to-xlsx "$f" "${f%.rbtproject} - elementen.xlsx"
done
```

## De vendor-bibliotheek

De CLI heeft `configuration-*.jar` nodig. De zoekvolgorde is dezelfde als in de
app; `--vendor-jar` op elk commando wijst er één aan en wint van de bewaarde keuze
en van de automatische detectie:

```bash
python3 app/zenix_cli.py to-xlsx project.rbtproject \
  --vendor-jar "C:/Program Files/EuroICC/RingBusTool 1.4.1/ringbustool/modules/ext/configuration.jar"
```

`ZENIX_VENDOR_JAR` doet hetzelfde via de omgeving. Zie
[De RingBus-bibliotheek](vendor-jar.md) voor de volledige volgorde.

## In een cron of systemd-timer

```bash
ZENIX_KEY=$(cat /etc/zenix/key) /usr/local/bin/zenix to-xlsx /srv/project.rbtproject /srv/export/project.xlsx
```

De CLI geeft **exitcode 0** bij succes, **1** bij een conversiefout en **2** bij
een configuratiefout (vendor-jar ontbreekt of is ongeldig). `--selftest` print
JSON met `vendor_jar`, `source`, `valid` en `reason`, zodat een pipeline daarop
kan beslissen.
