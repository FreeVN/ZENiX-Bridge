# 04: GUI-status, banner en aanwijzen

**What to build:** de app opent altijd en toont wat er ontbreekt. De gebruiker wijst een jar-bestand of een map aan, ziet het resultaat meteen in de banner en de footer, en kan opnieuw zoeken of de keuze vergeten — zonder de app te herstarten.

**Blocked by:** 01, 02

**Status:** ready-for-agent

- [ ] De app opent zonder vendor-jar, zonder traceback; de conversie is geblokkeerd tot de status groen is.
- [ ] Een banner boven de dropzone toont de fout en de acties "Jar aanwijzen…", "Opnieuw zoeken" en "Vergeet keuze"; hij verdwijnt bij een geldige jar.
- [ ] De footer toont altijd het gebruikte pad en de detectiebron.
- [ ] De bestandskiezer valideert via dezelfde seam; de mapkiezer toont de gevonden kandidaten en laat kiezen.
- [ ] De vijf foutboodschappen staan letterlijk zoals in de spec; "Diagnose kopiëren" bevat code, pad en bron.
- [ ] Een eenheidstest dekt de mapping van resultaat naar statusregel en bannerzichtbaarheid (geen pixel- of venstertests).
