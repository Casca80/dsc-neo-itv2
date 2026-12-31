# DSC PowerSeries Neo – ITv2 för Home Assistant

En lokal integration för DSC PowerSeries Neo via ITv2 och TL280-familjens kommunikatorer, utan molntjänst för Home Assistants anslutning.

Den här AI-assisterade revisionen (`1.0.0+rev6`) bygger på [LawPauls HA_DSC_Neo_ITv2 v1.0.0](https://github.com/LawPaul/HA_DSC_Neo_ITv2/tree/776b170f23bad76428bbe141bccb2d92e04eceec), men är inte granskad eller godkänd av originalets utvecklare.

## Funktioner

- Lokal, krypterad kommunikation med larmcentralen.
- Stöd för flera larmområden och korrekt koppling mellan områden och sektioner.
- Till- och frånkoppling per område med individuell användarkod (4 eller 6 siffror).
- Visning av status, öppna sektioner, fel, larm och in-/utpasseringsfördröjning.
- Förbättrad statusuppdatering, återanslutning och hantering av områdes- och sektionsnamn.
- Inbyggt svenskt LCD-kort v1.4.1 med bläddring, områdesval, gemensamma sektioner, fellista samt valbar grafisk panel med knappsats. Registreras automatiskt av integrationen.
- Textsensorer för senaste till-/frånkoppling och sektionslarm, med anläggningsnamn, område och tid samt användaruppgift när panelen rapporterar den.
- Valfri [importerbar blueprint för mobilnotiser](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FCasca80%2Fdsc-neo-itv2%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fdsc_neo_itv2%2Flarmnotis.yaml).

En separat, ledig ITv2-session gör det möjligt att använda integrationen parallellt med befintlig ConnectAlarm/PowerManage-anslutning.

## Kompatibilitet och installation

Tidigare revision är provad med DSC HS2016, TL280 firmware 5.62, två områden och Home Assistant 2026.12.3. Rev4:s nya grafiska panel, fellista och tillkoppling utan kod är testade i simulering, inte ännu på en riktig installation. Detsamma gäller rättningarna i Rev5.

**Rev6:** sektionsnamn som börjar med Z och nummer, till exempel `Z2            PIR Garage`, visas utan nummer och utfyllnad i displaykortet (v1.4.1).

**Rev5:** nya sektioner syns direkt efter **Reload panel config**, den förra sektionslistan behålls om läsningen misslyckas, och omladdning av integrationen låser sig inte medan panelen är ansluten. Tryck på **Reload panel config** efter varje ändring av panelens programmering, se [installationsguiden](INSTALLATION.md#efter-ändringar-i-panelens-programmering).

[![Installera DSC Neo ITv2 via Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=Casca80&repository=dsc-neo-itv2&category=integration)

Installera eller uppdatera integrationsrepot. När integrationen laddats, uppdatera webbläsaren och välj **Lägg till kort > DSC LCD**. Ingen separat kortinstallation eller manuell JavaScript-resurs behövs. Har du redan installerat kortet separat, avinstallera den separata kortinstallationen efter att integrationen är laddad så att inte två versioner registreras. Befintliga dashboardkort kan behållas.

Se [installationsguiden](INSTALLATION.md) för installation, konfiguration, displaykort, notiser, ändringar och kända begränsningar.

**Viktigt:** Full layout stöder till-/frånkoppling med kod och bekräftelse. Det experimentella läget `trial_keypad` skickar utan bekräftelse. Kortet är inte en fullständig fysisk knappsats. Panelens avvisade kommandon visas inte alltid korrekt. Behåll fysisk manöverpanel och ordinarie larmövervakning. Använd aldrig integrationen som enda övervakning.

## Licens och tack

[GPL-3.0-or-later](LICENSE). Originalintegration av LawPaul, med protokollarbete från Brian Humliceks NeoHub och DSC-TLink enligt originalprojektet. Fel i den här revisionen rapporteras till detta projekt, inte till LawPaul.
