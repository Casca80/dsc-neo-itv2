# DSC PowerSeries Neo (ITv2) för Home Assistant, reviderad version

> **Det här är en vibecodad, reviderad form av LawPauls integration.** Ändringarna är skrivna med hjälp av AI (Claude) och bygger på [LawPaul/HA_DSC_Neo_ITv2](https://github.com/LawPaul/HA_DSC_Neo_ITv2) **v1.0.0** (commit `776b170`, publicerad 2026-07-31). LawPaul har inte granskat eller godkänt den här versionen. Rapportera fel i den till den du fick den av, inte till LawPaul.

Licens: GPL-3.0-or-later, samma som originalet. Den som sprider paketet vidare ska skicka med licensfilen (`LICENSE`), källkoden och uppgiften om att filerna är ändrade. Displaykortet och notismallen i paketet har samma licens.

**Använd aldrig integrationen som enda larmövervakning.** Behåll larmcentral och fysiska manöverpaneler.

## Paketets innehåll

| Fil eller mapp | Vad det är |
|---|---|
| `custom_components/dsc_neo_itv2/` | Integrationen |
| `custom_components/dsc_neo_itv2/www/dsc-lcd-card.js` | Inbyggt displaykort, registreras automatiskt |
| `blueprints/automation/dsc_neo_itv2/larmnotis.yaml` | Mall för notiser till mobilen (valfri) |
| `LICENSE` | GPL-3.0 |

Paketet innehåller inga koder, nycklar, integrations-ID eller namn från någon anläggning. Allt sådant anges eller läses från panelen vid installationen.

## Vad som är testat

| | |
|---|---|
| Provad på | En HS2016 med TL280, firmware 5.62, två områden, Home Assistant 2026.12.3 |
| Enligt LawPaul | HS2016, HS2032, HS2064 och HS2128 med TL280(R)(E), TL2803G, 3G2080 eller LE2080 |
| Fungerar inte | Äldre PowerSeries (PC1616, PC1832, PC1864) |
| Home Assistant | 2024.11 eller senare enligt LawPaul |

Ändringarna är bara provade på den första raden. Räkna med att andra anläggningar kan bete sig annorlunda.

- **Provat på riktigt:** anslutning, sektioner, områden samt till- och frånkoppling med kod.
- **Bara provat i simulering:** texten vid sektionslarm.
- **Rev4:** grafisk panel, fellista och tillkoppling utan kod testade i simulering. Inte ännu verifierat på en riktig installation.
- **Rev5:** rättningarna av omläsning och omladdning är testade i simulering. Inte ännu verifierade på en riktig installation.
- **Inte provat:** förstagångsinstallation av just det här paketet i en tom Home Assistant, och notismallen.

## 1. Förberedelser

Du behöver:

- Installatörskod och tillgång till en fysisk manöverpanel.
- Fast IP-adress, eller DHCP-reservation, för Home Assistant.
- Kommunikatorn på samma nätverk som Home Assistant. Den ringer själv upp Home Assistant på TCP-port 3072. Öppna inte porten mot internet.
- Kommunikator med firmware 5.0 eller senare. Sektionsnumren nedan gäller inte för 4.1 och äldre.
- Besked från larmcentralen eller installatören om vilken integrationsgrupp de använder.

Meddela larmcentralen innan du börjar. Skriv upp alla ursprungsvärden innan du ändrar något.

## 2. Välj en ledig integrationsgrupp

Panelen har fyra oberoende integrationsgrupper. Alla sektioner ligger under `[851]`.

| Inställning | Grupp 1 | Grupp 2 | Grupp 3 | Grupp 4 |
|---|---|---|---|---|
| Åtkomstkod typ 1 | `423` | `450` | `477` | `504` |
| Integrationsalternativ | `425` | `452` | `479` | `506` |
| Avfrågning och aviseringar | `426` | `453` | `480` | `507` |
| Serverns IP-adress | `428` | `455` | `482` | `509` |
| Serverns port | `429` | `456` | `483` | `510` |
| Krypteringsnyckel typ 2 | `700` | `701` | `702` | `703` |

Källa: LawPauls [docs/installation.md](https://github.com/LawPaul/HA_DSC_Neo_ITv2/blob/776b170f23bad76428bbe141bccb2d92e04eceec/docs/installation.md).

> **Varning: skriv aldrig över en grupp som används.** Grupp 1 kan redan användas av en övervakningstjänst, till exempel ConnectAlarm, och då slutar tjänsten att fungera. LawPauls egna anvisningar beskriver bara grupp 1.

Kontrollera varje grupp innan du skriver något:

1. Läs serverns IP-adress. Är den något annat än noll används gruppen.
2. Läs även integrationsalternativen. Är något påslaget, behandla gruppen som upptagen även om IP-adressen är noll.
3. Är du osäker, fråga installatören eller larmcentralen.

## 3. Programmera panelen

Gå till installatörsprogrammeringen med `[*][8]` och installatörskoden. Öppna `[851]` och sedan sektionerna för din valda grupp.

| Ordning | Inställning | Värde |
|---|---|---|
| 1 | `[422]` Integrations-ID | Bara läsning, 12 siffror, gemensamt för alla grupper. Bläddra åt höger för de sista sex. Skriv upp det |
| 2 | Krypteringsnyckel typ 2 | 32 hexadecimala tecken, matas in 8 åt gången. Välj en egen slumpad nyckel. Fabriksnyckeln är allmänt känd |
| 3 | Integrationsalternativ | Bit 3, 4 och 5 på, resten av: `--345---` |
| 4 | Avfrågning och aviseringar | Bara bit 3 på: `--3-----` |
| 5 | Serverns port | Hexadecimalt. `0C00` är 3072 |
| 6 | Serverns IP-adress | Home Assistants adress, tre siffror per del: `192` `168` `001` `100` |

Typ 2 rekommenderas. Typ 1 behövs bara om panelen är inställd för det, och använder integrations-ID:t och åtkomstkoden.

Lämna installatörsprogrammeringen enligt panelens manual. LawPauls uppgifter går isär: hans anvisning anger `[*][9][9]`, medan hans guide i Home Assistant anger `# #`.

## 4. Installera integrationen

Installera inte från LawPauls förråd i HACS. Då får du originalet utan ändringarna, och en uppdatering därifrån skriver över den här versionen. Finns originalet redan i HACS, ta bort det där först. Säkerhetskopiera också mappen `/config/custom_components/dsc_neo_itv2/` om den finns.

1. [Öppna integrationsrepot i Marketplace](https://my.home-assistant.io/redirect/marketplace_repository/?owner=Casca80&repository=dsc-neo-itv2&category=integration), eller lägg till `https://github.com/Casca80/dsc-neo-itv2` som ett anpassat repository av typen Integration. Välj Installera. Dashboardkortet följer med och registreras automatiskt när en panel har konfigurerats och integrationen laddats.
2. Vid manuell installation: packa upp zipfilen och kopiera mappen `custom_components/dsc_neo_itv2/` till `/config/custom_components/dsc_neo_itv2/`. Kontrollera att manifest.json ligger på rätt nivå.
3. Undanta tjänsteanrop från historiken, eftersom de kan innehålla larmkoder. Lägg till i `configuration.yaml`, eller slå ihop med befintlig `recorder:`:

```yaml
recorder:
  exclude:
    event_types:
      - call_service
```

4. Kontrollera konfigurationen och starta om Home Assistant.

## 5. Lägg till panelen

Gå till **Inställningar > Enheter och tjänster > Lägg till integration > DSC PowerSeries Neo (ITv2)**.

1. Läs installationsinformationen och välj rätt, ledig integrationsgrupp. Ingen anslutningstimer har startat. Klicka på Skicka för att gå vidare.
2. Lämna lyssnaradressen `0.0.0.0` och porten `3072`, om du inte valde en annan port i panelen. På panelen ska Home Assistants faktiskt tilldelade IP-adress användas, inte `0.0.0.0`.
3. När du skickat lyssnarinställningarna börjar anslutningssökningen (högst två minuter). Slutför panelens inställningar enligt avsnitt 2 och 3 och lämna installatörsprogrammeringen enligt manualen. Klicka på Skicka för att kontrollera anslutningen.
4. Kontrollera att integrations-ID:t stämmer med `[851][422]`.
5. Fyll i koderna:

| Fält | Fyll i |
|---|---|
| Krypteringsnyckel typ 2 | Nyckeln från din grupp |
| Åtkomstkod typ 1 | Tomt, om du inte använder typ 1 |
| User PIN | **Lämna tomt** |
| Installatörskod | Panelens egen. Fältet är förifyllt med fabrikskoden `5555` |

En sparad PIN används aldrig för till- och frånkoppling i den här versionen, bara av "Command output" och sensoråterställning.

Installatörskoden behövs för att läsa sektionstyper och vilka sektioner som hör till vilket område. Panelen går då kort in i programmeringsläge. Se till att larmet är frånkopplat.

Koderna sparas i Home Assistants interna lagring och följer med i säkerhetskopior. Skydda dem.

### Efter ändringar i panelens programmering

Integrationen läser sektionstyper och områden vid första anslutningen och använder sedan en sparad kopia. Ändrar du programmeringen, till exempel med DLS, märker integrationen det inte själv.

1. Avsluta DLS-anslutningen och se till att larmet är frånkopplat. Panelen går kort in i programmeringsläge.
2. Tryck på knappen **Reload panel config** på panelens enhet i Home Assistant.
3. Kontrollera sektionerna. Sektioner med typ `000` tas bort och nya läggs till.

Misslyckas läsningen behålls den förra listan. Försök igen när panelen är ansluten. I Rev4 och äldre behöver integrationen också laddas om för att nya sektioner ska synas.

### Ge anläggningen ett namn

Byt namn på integrationens post, till exempel till "Sommarhuset": **Enheter och tjänster > DSC PowerSeries Neo (ITv2) > menyn vid posten > Byt namn**. Namnet inleder alla texter i textsensorerna, så att notiser från flera anläggningar går att skilja åt. Så länge namnet börjar med "DSC Neo" används Home Assistants eget platsnamn.

## 6. Installera displaykort och knappsats (valfritt)

Displaykortet är inte en del av LawPauls ursprungliga integration. Välj Minimal för status och bläddring eller Full för status och HS2LCD-inspirerad knappsats.

1. Installera eller uppdatera integrationen till Rev4 eller senare. När minst en panel är konfigurerad och integrationen är laddad registreras det medföljande DSC LCD v1.4.0 automatiskt. Vid uppdatering av en befintlig integration behöver Home Assistant startas om.
2. Uppdatera webbläsaren (Ctrl+F5). Om kortet redan installerats via det separata DSC LCD-repot, avinstallera endast den separata **Dashboard**-installationen när Rev4 eller senare är laddad. Har du en gammal manuellt registrerad JavaScript-resurs för kortet, ta bort just den resursen, inte själva korten i kontrollpanelen. Ladda inte båda versionerna samtidigt.
3. Redigera kontrollpanelen och välj **Lägg till kort > DSC LCD**. Välj larmområde i redigeraren, eller lämna tomt för samtliga områden på en panel. Vill du välja en panel med flera områden kan du slå på **Visa alla områden på vald panel**. Alternativt anger du:

```yaml
type: custom:dsc-lcd-card
```

4. Vill du använda Home Assistants vanliga larmpanel i stället, lägg till en per område. Byt till dina egna entiteter:

```yaml
type: alarm-panel
entity: alarm_control_panel.mitt_omrade
name: Huset
states:
  - arm_home
  - arm_away
```

Displaykortet hittar områden och sektioner själv. Väljer du ett område visas dess egna sektioner och gemensamma sektioner som är tilldelade området. Sektioner från andra områden påverkar inte rotationen. YAML-exempel:

```yaml
type: custom:dsc-lcd-card
entity: alarm_control_panel.mitt_omrade
all_areas: false
```

Välj **Layout: Full – LCD och knappsats** för att få knappsatsen. Du kan även ange `layout: full` i YAML. Minimal (`layout: minimal`) är standard. Den fulla knappsatsens alla till- och frånkopplingsåtgärder gäller de valda områdena; bläddring ändrar inte tillhörigheten. Kod sparas inte i kortets konfiguration eller webbläsarlagring, men tjänsteanrop kan förekomma i HA:s historik. Brand-, hjälp-, överfalls- och övriga ej implementerade knappar är inaktiva. Inga automatiska omförsök görs. Vid global styrning måste koden vara behörig för alla berörda områden; kontrollera varje område efter en begäran.

| Knapp | Vad som händer |
|---|---|
| Kod | Larmar på om området är av, annars av |
| Övre höger (hus med person), sedan kod | Hemmatillkoppling |
| Hus utan person, sedan kod | Bortatillkoppling |
| Klocka | Visar om dörrsignalen är på, kan inte ändra den |
| Nedre höger (dörr) | Kräver `trial_keypad`. Av: larmar på utan kod efter ett andra tryck. På: snabbutgång |
| `*` och sedan `2` | Visar aktuella fel, pilarna bläddrar |
| `#` | Raderar eller avslutar |

Som standard slår du en kod med 4 eller 6 siffror och bekräftar med `*`. Enbart kod larmar då på i bortaläge.

**Experimentellt:** med `trial_keypad: true` i YAML skickas en fyrsiffrig kod direkt, utan bekräftelse, och panelen får själv välja hemma eller borta. Det kräver integrationen Rev4 eller senare. Att larma på utan kod kräver också att snabbtillkoppling är tillåten i panelen ([015] alternativ 4). Funktionen tar emot högst 128 kommandon, sedan måste integrationen startas om.

Vid blandat läge, där några områden är på och andra av, tar knappsatsen inte emot någon kod. Använd då ett kort per område.

Alla paneler lämnar inte en fellista via ITv2. Då visas "Orsak okänd", och indikeringen för nätspänning kan visa OK utan att panelen har rapporterat det. Lita på den fysiska panelen.

Version 1.4.0 är testad i simulering, ännu inte mot en riktig panel.

Sätt `all_areas: true` för att visa alla områden på den valda panelen. Utan `entity` visas alla områden om installationen har en enda panel. Det [separata kort-repot](https://github.com/Casca80/dsc-lcd-card) finns kvar för äldre integrationsversioner; det behövs inte tillsammans med Rev3 eller senare.

Klar och Tillkopplat gäller området som visas. Fel och nätspänning gäller hela larmet. En sektion som öppnas visas direkt. I viloläge växlar displayen mellan första området och alla öppna sektioner, och ett område som larmar visas alltid först. Bläddring avslutas efter 60 sekunder.

Larmpanelen har inget separat bekräftelsesteg. Kommandot skickas direkt när du har slagit koden och tryckt på en funktion.

## 7. Textsensorer och notiser (valfritt)

Två sensorer beskriver den senaste händelsen i klartext:

| Sensor | Exempel |
|---|---|
| `sensor.dsc_senaste_till_frankoppling` | `Sommarhuset: Huset frånkopplat av Anna (användare 3) via Home Assistant kl. 15:28` |
| `sensor.dsc_senaste_sektionslarm` | `Sommarhuset: INBROTT Huset: Källardörr (sektion 10) kl. 02:14` |

- Finns flera DSC-larm i samma Home Assistant får nästa larms sensorer `_2` sist i namnet.
- Texten är "Ingen händelse ännu" tills något har hänt. Den finns kvar efter omstart.
- Tillkoppling rapporteras först när utpasseringstiden är slut.
- Användarnamn visas om panelen lämnar ut dem, annars bara numret. Vid tillkoppling har testanläggningen aldrig angett användare.
- Attributen innehåller delarna var för sig: `instans`, `omrade`, `omrade_nummer` och `tid` på båda, samt `handelse`, `lage`, `anvandare`, `anvandarnummer` och `via_home_assistant` eller `typ`, `sektioner` och `pagar`.

Så här skickar du dem till en telefon med Home Assistant-appen:

1. [Importera notismallen med ett klick](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FCasca80%2Fdsc-neo-itv2%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fdsc_neo_itv2%2Flarmnotis.yaml). Den är valfri och skapar inga aktiva automationer förrän du själv konfigurerar dem.
2. Gå till **Inställningar > Automationer och scener > Mallar** (Blueprints). Syns inte mallen, ladda om sidan.
3. Skapa en automation från **DSC Neo: skicka larmhändelse till mobilen**. Välj sensor och telefon.
4. Skapa en till för den andra sensorn om du vill ha båda. Lämna personfältet tomt för sektionslarm, så skickas de även när någon är hemma.

Notiserna är ett komplement. De kräver att Home Assistant, nätverket och telefonen fungerar.

## 8. Kontrollera

Meddela larmcentralen före skarpa prov, och när du är klar. Prova aldrig brand, överfall, panik eller tvångskod.

1. Befintlig larmövervakning fungerar fortfarande. Be larmcentralen eller appen bekräfta det.
2. `connection_state` visar `connected`.
3. Alla områden och sektioner finns och har rätt namn. Namnen kan dröja någon minut första gången.
4. Öppna en dörr. Rätt sektion ska ändras, i rätt område.
5. Starta om Home Assistant. Alla områden ska komma tillbaka. På testanläggningen tog det från några sekunder till cirka fyra minuter.
6. Till- och frånkoppla varje område med din egen kod och jämför med den fysiska panelen.
7. Textsensorn för till- och frånkoppling visar rätt område, tid och namn på anläggningen.
8. Vill du lita på notiser om sektionslarm: utlös en inbrottssektion, med larmcentralen i provläge, och kontrollera att notisen kommer.

## Koder

- Varje till- och frånkoppling kräver en inmatad kod med 4 eller 6 siffror. Panelen avgör om koden är giltig och har behörighet till området.
- Home Assistant visar inte om panelen avvisar en kod. Kontrollera alltid att läget ändras.
- Varje område måste vara klart för att kunna tillkopplas. Panelen avgör det för varje område för sig, så öppna sektioner i ett område hindrar inte ett annat.
- **Detta kräver ingen kod i Home Assistant:** förbikoppling av sektioner, "Command output", sensoråterställning, snabbutgång, panelens klocka samt tjänsten `activate_fap`, som utlöser riktigt brand-, hjälp- eller paniklarm. Begränsa vilka som har konto i Home Assistant.

## Felsökning

| Problem | Kontrollera |
|---|---|
| Panelen ansluter inte | IP-adress, hexadecimal port och `--345---` i rätt grupp. I Docker eller virtuell maskin: att port 3072 når Home Assistant |
| `handshaking`, sedan `failed` | Krypteringsnyckeln. Den har 32 hexadecimala tecken |
| Tappar kontakten med några minuters mellanrum | Att ingen annan tjänst använder samma grupp |
| Alla sektioner visas, även oanvända | Installatörskoden saknas. Lägg till den och tryck på "Reload panel config" |
| Sektioner stämmer inte efter ändring i DLS | Tryck på "Reload panel config" med larmet frånkopplat |
| Till- eller frånkoppling händer inte | Koden och dess behörighet till området |

Dela aldrig integrations-ID, nycklar eller koder när du ber om hjälp.

## Uppdatera och ta bort

**Uppdatera:** säkerhetskopiera installationen och uppdatera från integrationsrepot i Marketplace. Starta om Home Assistant vid begäran och uppdatera webbläsaren för det inbyggda kortet. En ny version från LawPaul innehåller inte ändringarna nedan.

**Ta bort:** ta bort integrationen under Enheter och tjänster, radera mappen och starta om. Återställ sedan de ursprungliga värdena i **din valda grupp** i panelen.

## Ändringar jämfört med LawPauls v1.0.0

Jämfört med commit `776b170f23bad76428bbe141bccb2d92e04eceec`. Tabellerna nedan beskriver ändringarna från 2026-12-24. Rev5 beskrivs först. Övriga senare ändringar finns i repots historik.

### Rev5, 2026-12-31

| Fil | Ändring | Tidigare |
|---|---|---|
| `coordinator.py` | Nya sektioner får entiteter direkt efter "Reload panel config" | Krävde omladdning av integrationen |
| `coordinator.py` | Misslyckad omläsning behåller den förra konfigurationen | Alla sektioner kunde visas |
| `dsc_itv2/server.py` | Öppna anslutningar stängs innan servern väntas in, med tidsgräns | Omladdning kunde låsa sig tills panelen släppte anslutningen |

### `coordinator.py`

| Ändring | I originalet |
|---|---|
| Aktiva områden läses från en gemensam bitmask i `[200][001]` | Läste ett värde per område, så områden kunde tolkas fel |
| Sektionernas områdestillhörighet läses med lägsta biten först | Läste i omvänd ordning, så sektioner hamnade i fel område |
| Nya områden meddelas direkt när panelen rapporterar dem | Område 2 kunde saknas efter omstart |
| Listan över öppna sektioner uppdateras när en sektion ändras | Uppdaterades först vid nästa områdesstatus |
| Namn som saknas hämtas vid anslutning och sparas efter 5 sekunder | Sparades innan alla namn kommit, och hämtades sedan aldrig |
| Bekräftad frånkoppling nollställer in- och utpasseringstid | Området kunde ligga kvar i nedräkning |
| Full status hämtas en gång i minuten och direkt vid tecken på larm eller frånkoppling. Frågorna läser bara | Hämtades bara vid anslutning, så larm kunde missas på testanläggningen |
| Användarnamn läses från panelen och hålls bara i minnet. Koder läses aldrig | Lästes inte |

### `storage.py`

| Ändring | I originalet |
|---|---|
| Äldre sparade sektionslistor rättas automatiskt när de läses in | Sparade listor hade den omvända ordningen |

### `alarm_control_panel.py`

| Ändring | I originalet |
|---|---|
| Kod med 4 eller 6 siffror krävs alltid | Kod krävdes inte om en PIN var sparad |
| Sparad PIN används aldrig för till- eller frånkoppling | Användes automatiskt när ingen kod angavs |
| Alla områden läggs till även om panelen ansluter innan larmdelen har startat | Område 2 kunde saknas |
| Attributet `zones` listar områdets alla sektioner, vilket displaykortet använder | Bara öppna och förbikopplade sektioner fanns |

### `activity.py` (ny) och `sensor.py`

| Ändring | I originalet |
|---|---|
| Textsensorerna i avsnitt 7 | Fanns inte |

### `strings.json`, `translations/en.json` och `manifest.json`

| Ändring | I originalet |
|---|---|
| Guiden visar alla fyra integrationsgrupperna och varnar för upptagna grupper | Visade bara grupp 1 |
| Hjälptexterna säger att en sparad PIN inte används för till- och frånkoppling | Sa att den användes |
| Versionen har tillägget `+rev`, nu `1.0.0+rev5`. LawPauls ärendelänk och kontaktuppgift är borttagna, så att fel i den här versionen inte rapporteras till LawPaul | `1.0.0` |

### Kända begränsningar som inte är åtgärdade

- Panelens avslag visas inte i Home Assistant.
- Reglagen för förbikoppling skickar alltid område 1. De är inte provade för sektioner i andra områden.
- Anslutningen till panelen stängs inte alltid korrekt när Home Assistant stoppas, vilket kan fördröja återanslutningen.
- Guiden och hjälptexterna finns bara på engelska. Textsensorerna och displaykortet finns bara på svenska.
- Se även LawPauls [kända begränsningar](https://github.com/LawPaul/HA_DSC_Neo_ITv2/blob/776b170f23bad76428bbe141bccb2d92e04eceec/docs/known-limitations.md).

## Tack

Integrationen är gjord av LawPaul. Protokolldelen bygger enligt LawPaul delvis på Brian Humliceks [NeoHub](https://github.com/BrianHumlicek/NeoHub) och [DSC-TLink](https://github.com/BrianHumlicek/DSC-TLink), båda GPL-3.0. DSC, PowerSeries och Neo är varumärken som tillhör sina ägare. Projektet har ingen koppling till dem.
