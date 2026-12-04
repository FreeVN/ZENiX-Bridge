# Vendor-jar-configuratie hoort per gebruiker in `%APPDATA%`

De Bridge moet de door de gebruiker aangewezen vendor-jar onthouden. We bewaren die
keuze in `%APPDATA%\ZENiX Bridge\config.json` en niet naast de exe, omdat de exe bij
elke release vervangen wordt, `Program Files` niet schrijfbaar is zonder admin en de
app op een netwerkshare of USB-stick anders stilletjes zijn eigen keuze verliest.
Een env-var (`ZENIX_VENDOR_JAR`) gaat vóór de config, voor CI en de CLI.

**Considered Options:** portable ini naast de exe (verliest keuze bij update, schrijft
in een mogelijk alleen-lezen map); alleen sessiegeheugen (gebruiker wijst elk start
opnieuw aan); centraal machinebreed bestand (vereist admin, botst tussen gebruikers).

**Consequences:** de keuze is per gebruiker en reist niet mee met de exe. Wie de app
portable wil gebruiken, zet de env-var of wijst per sessie aan.
