# Geen registry-detectie: de RingBus Tool-installatie is registry-vrij

Op de referentie-installatie (W11-VM, RingBusTool 1.4.1) staat **geen enkele**
registry-trace: geen Uninstall/ARP-entry onder HKLM of HKCU en geen
`SOFTWARE\EuroICC`-sleutel. Registry-detectie kan daar dus niets vinden en zou enkel
giswerk naar sleutels zijn die EuroICC in een volgende versie al dan niet schrijft.
De detectie gebruikt daarom vaste paden met een glob op
`EuroICC\RingBusTool*\ringbustool\modules`, het pad van een lopend `RingBusTool.exe` en
`PATH` — geen registry.

**Considered Options:** registry-uninstall-sleutels scannen (leeg op de enige ons
bekende installatie, en de sleutelnaam is niet gedocumenteerd); de registry als
"best effort" laten staan (kost underdocumented code zonder bewezen opbrengst).

**Consequences:** een installatie op een afwijkende locatie wordt niet automatisch
gevonden; de gebruiker wijst dan aan. Zodra een toekomstige installer wél registry
schrijft, wordt dat toegevoegd met bewijs en een nieuwe ADR — niet op voorhand.
