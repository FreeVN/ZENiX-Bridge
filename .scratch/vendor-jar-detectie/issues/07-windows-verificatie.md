# 07: Verificatie op de W11-VM

**What to build:** bewijs op een echte Windows-machine dat de detectie de vendor-originele vindt in de layout die EuroICC echt gebruikt, dat de app zonder registry-entry werkt, en dat een UNC-pad bruikbaar is of met de juiste foutcode faalt.

**Blocked by:** 03, 04, 05, 06

**Status:** ready-for-agent

- [ ] Een echte run op de W11-VM met RingBusTool 1.4.1: de app vindt `modules\ext\configuration.jar` zonder handmatige kopie.
- [ ] `--selftest` op die VM geeft JSON met het juiste pad, de bron en `valid: true`.
- [ ] Bevestigd dat er geen ARP- of `EuroICC`-registrysleutel bestaat en dat de detectie daar niet van afhangt.
- [ ] Een UNC-pad aanwijzen werkt of faalt met `VENDOR_JAR_MISSING`/`VENDOR_JAR_UNREADABLE`; het resultaat staat in de PR.
- [ ] Bewijs (screenshot van banner/footer + JSON) is als artifact in de PR geplakt, niet alleen beschreven.
