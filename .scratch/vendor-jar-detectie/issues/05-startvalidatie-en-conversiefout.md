# 05: Startvalidatie en conversiefout

**What to build:** de jar wordt bij het opstarten gevalideerd en de status daarvan bepaalt of converteren kan. Verdwijnt de jar daarna (netwerkshare, USB), dan faalt de conversie met dezelfde begrijpelijke fout in plaats van een traceback.

**Blocked by:** 01, 02, 04

**Status:** ready-for-agent

- [ ] De validatie loopt eenmalig bij het opstarten; het resultaat bepaalt banner en footer.
- [ ] Een jar die na de start verdwijnt of onleesbaar wordt, geeft bij de conversie dezelfde foutcode en boodschap, zonder traceback.
- [ ] Er is geen hervalidatie per conversie: een tweede conversie op een ongewijzigd bestand opent de zip niet opnieuw (aantoonbaar met een teller of monkeypatch).
- [ ] Een test verwijdert de jar tussen start en conversie en assert de foutcode.
