# VoltMap Srbija

Interaktivna mapa punjača za električna vozila u Srbiji. Projekat iz predmeta Razvoj aplikacija u oblaku, 2026/27. Aplikacija koristi [Open Charge Map](https://openchargemap.org) i podatke karte [OpenStreetMap](https://www.openstreetmap.org/copyright). Broj lokacija i verifikacija zavise od podataka izvora. Verifikacija ne označava trenutnu slobodnu utičnicu.

## Pokretanje na Ubuntu sistemu

Potrebni su Bash, aktivan Docker sa Compose v2 koji podržava opciju `--wait`, Chrome ili Firefox i pristup internetu. Portovi 4566 i 4577 treba da budu slobodni. Node i Serverless se pokreću kroz kontejnere. Koristi se lokalni emulator MiniStack sa probnim AWS pristupnim podacima. Pravi AWS nalog nije potreban.

1. Klonirati repozitorijum i ući u njegov korenski direktorijum.

   ```bash
   git clone https://github.com/Stanoje1903/matf-rivian-project-2026-27-cloud.git
   cd matf-rivian-project-2026-27-cloud
   ```

2. Registrovati aplikaciju u okviru My Profile → My Apps na [Open Charge Map](https://openchargemap.org/poi). Pripremiti lokalni fajl sa ličnim ključem.

   ```bash
   cp -n .env.example .env
   chmod 600 .env
   nano .env
   ```

   Zameniti vrednost `your-key-here` svojim ključem u promenljivoj `OCM_API_KEY`. Fajl .env se ne šalje u Git. Ključ se prosleđuje samo funkciji za sinhronizaciju.

3. Pokrenuti sistem.

   ```bash
   ./start.sh
   ```

   Skripta pokreće MiniStack i StackDeck, instalira zavisnosti, postavlja infrastrukturu, preuzima punjače i postavlja sadržaj direktorijuma web u S3. Otvoriti ceo link iz reda ispod **Application URL**, uključujući parametar `?api=`. Nakon ponovnog kreiranja okruženja adresa API-ja može da se promeni. [StackDeck](http://localhost:4577) služi za pregled lokalnih resursa.

4. Zaustaviti okruženje komandom `./stop.sh`. MiniStack čuva stanje u memoriji. Sledeće pokretanje skripte ponovo kreira resurse i učitava podatke.

## Arhitektura i pretraga

- EventBridge pokreće Python funkciju syncChargers na 24 sata dok okruženje radi. Funkcija čita podatke iz OCM-a i grupno upisuje zapise u DynamoDB po ključu chargerId. Prilikom upisa i pretrage koristi se ista normalizacija grada. Postojeći zapisi se ažuriraju, a lokacije nestale iz izvora još se ne brišu automatski.
- API Gateway prosleđuje zahteve funkciji getChargers. Za `GET /chargers?town=Beograd` koristi se Query nad indeksom TownIndex. Za `GET /chargers?all=1` koristi se Scan cele tabele sa paginacijom jer mapa Srbije uključuje sve lokacije, čak i one bez grada. Ovo odgovara malom skupu podataka za jednu zemlju. Bez oba parametra API vraća HTTP 400.
- S3 poslužuje HTML, CSS i JavaScript. Leaflet i Leaflet.markercluster se učitavaju sa unpkg. Lista gradova prikazuje broj lokacija pre primene filtera. Filteri u browseru menjaju kartice i markere zajedno. Neke opštine su u izvoru navedene kao samostalni gradovi.
- Osnovu projekta čine [materijali sa vežbi](https://github.com/filhebriv/matf26-materijali/tree/main/PROJEKAT). Specifikacija je u [projekat.pdf](projekat.pdf).

## Razvoj i provera

| Komanda | Rezultat |
| --- | --- |
| `./bin/npm run deploy` | Postavlja infrastrukturu i Lambda funkcije |
| `./bin/npm run invoke -- syncChargers` | Ručno preuzima najnovije podatke |
| `./bin/npm run upload` | Postavlja frontend i ispisuje link |
| `./bin/npm run logs -- syncChargers` | Prikazuje logove sinhronizacije |

Proveriti da se na početku prikazuje cela Srbija. Uporediti pretrage Beograd i БЕОГРАД. Izabrati grad, uključiti oba filtera i otvoriti karticu iz liste. Proveriti detalje i link za navigaciju. Poništavanjem filtera vraća se nacionalni prikaz.
