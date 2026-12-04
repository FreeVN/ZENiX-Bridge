# 06: Diepe scan met voortgang en annuleren

**What to build:** bij een installatie die de app niet automatisch vindt, kan de gebruiker een begrensde scan starten over de lokale schijven. Hij ziet de voortgang, kan stoppen, en krijgt achteraf een eerlijk rapport van wat er bekeken is.

**Blocked by:** 01, 04

**Status:** ready-for-agent

- [ ] De scan start op de achtergrond; de UI blijft responsief en toont voortgang.
- [ ] Alleen lokale vaste schijven, maximaal 5 niveaus diep, hard plafond van 90 seconden, altijd annuleerbaar.
- [ ] Het rapport noemt het aantal bekeken mappen en de gevonden kandidaten; "niets gevonden" komt nooit zonder cijfer.
- [ ] Netwerkshares en USB-stations worden niet betreden tenzij de gebruiker die map zelf aanwees.
- [ ] Tests met een tijdelijke mappenboom bewijzen het patroon, de dieptegrens en het plafond (klok injecteerbaar).
