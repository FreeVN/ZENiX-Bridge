# 08: Handleiding — vendor-jar-pagina

**What to build:** de gebruiker vindt op één plek hoe de app de vendor-jar vindt, hoe hij er zelf een aanwijst, wat de diagnose betekent en waarom de jar nooit meegeleverd wordt. De bestaande installatie- en probleempagina's linken daarheen in plaats van het verhaal te herhalen.

**Blocked by:** 04, 05

**Status:** ready-for-agent

- [ ] `docs/vendor-jar.md` beschrijft de detectievolgorde, het aanwijzen (bestand en map), "Opnieuw zoeken", "Vergeet keuze" en de vijf foutcodes.
- [ ] De pagina legt uit waarom de vendor-jar nooit gekopieerd of meegeleverd wordt, met verwijzing naar de licentie.
- [ ] `installatie.md`, `problemen.md` en de MkDocs-nav linken naar de nieuwe pagina; `problemen.md` houdt enkel de symptomen.
- [ ] De docs-build slaagt (MkDocs without broken links).
