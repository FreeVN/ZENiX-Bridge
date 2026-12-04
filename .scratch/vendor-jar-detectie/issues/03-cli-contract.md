# 03: CLI-contract

**What to build:** de CLI gebruikt exact dezelfde detectie als de GUI, met een expliciete `--vendor-jar`, een onderscheiden exitcode voor een configuratiefout en een `--selftest` die vertelt welk bestand gebruikt wordt en waar het vandaan kwam.

**Blocked by:** 01, 02

**Status:** ready-for-agent

- [ ] `--vendor-jar PATH` werkt op `to-xlsx`, `to-project`, `keys` en `selftest`.
- [ ] Een ontbrekende of ongeldige jar geeft exitcode 2 met de foutcode op stderr; een conversiefout blijft exitcode 1.
- [ ] `--selftest` geeft JSON met `vendor_jar`, `source` en `valid`, en exitcode 0 alleen bij een geldige jar.
- [ ] Subproces-tests dekken de exitcodes 0, 1 en 2 en de JSON-vorm.
- [ ] `ZENIX_VENDOR_JAR` wint van de bewaarde keuze, ook in de CLI.
