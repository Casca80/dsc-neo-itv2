# DSC PowerSeries Neo – ITv2 för Home Assistant

En lokal integration för DSC PowerSeries Neo via ITv2 och TL280-familjens kommunikatorer, utan molntjänst för Home Assistants anslutning.

Den här AI-assisterade revisionen (`1.0.0+rev1`) bygger på [LawPauls HA_DSC_Neo_ITv2 v1.0.0](https://github.com/LawPaul/HA_DSC_Neo_ITv2/tree/776b170f23bad76428bbe141bccb2d92e04eceec), men är inte granskad eller godkänd av originalets utvecklare.

## Funktioner

- Lokal, krypterad kommunikation med larmcentralen.
- Stöd för flera larmområden och korrekt koppling mellan områden och sektioner.
- Till- och frånkoppling per område med individuell användarkod (4 eller 6 siffror).
- Visning av status, öppna sektioner, fel, larm och in-/utpasseringsfördröjning.
- Förbättrad statusuppdatering, återanslutning och hantering av områdes- och sektionsnamn.
- Svenskt LCD-inspirerat Lovelace-kort för statusvisning och bläddring, [kan installeras separat via Marketplace](https://github.com/Casca80/dsc-lcd-card).
- Textsensorer för senaste till-/frånkoppling och sektionslarm, med anläggningsnamn, område och tid samt användaruppgift när panelen rapporterar den.
- Valfri blueprint för mobilnotiser via Home Assistant.

En separat, ledig ITv2-session gör det möjligt att använda integrationen parallellt med befintlig ConnectAlarm/PowerManage-anslutning.

## Kompatibilitet och installation

Revisionen är provad med DSC HS2016, TL280 firmware 5.62, två områden och Home Assistant 2026.12.3. Andra Neo-modeller är inte verifierade med just denna revision.

Se [installationsguiden](INSTALLATION.md) för installation, konfiguration, displaykort, notiser, ändringar och kända begränsningar.

**Viktigt:** Displaykortet är inte en fullständig virtuell knappsats; styrning sker via Home Assistants larmpanel. Panelens avvisade kommandon visas inte alltid korrekt. Behåll fysisk manöverpanel och ordinarie larmövervakning. Använd aldrig integrationen som enda övervakning.

## Licens och tack

[GPL-3.0-or-later](LICENSE). Originalintegration av LawPaul, med protokollarbete från Brian Humliceks NeoHub och DSC-TLink enligt originalprojektet. Fel i den här revisionen rapporteras till detta projekt, inte till LawPaul.
