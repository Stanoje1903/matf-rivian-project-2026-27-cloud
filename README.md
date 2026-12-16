# VoltMap Srbija

Interaktivna mapa punjača za električna vozila u Srbiji. Projekat iz predmeta Razvoj aplikacija u oblaku, 2026/27. Aplikacija koristi [Open Charge Map](https://openchargemap.org) i podatke karte [OpenStreetMap](https://www.openstreetmap.org/copyright). Broj lokacija i verifikacija zavise od podataka izvora. Verifikacija ne označava trenutnu slobodnu utičnicu.

## Pokretanje na Ubuntu sistemu

Potrebni su Git, Bash, aktivan Docker sa Compose v2 koji podržava opciju `--wait`, Chrome ili Firefox i pristup internetu. Portovi 4566 i 4577 na 127.0.0.1 treba da budu slobodni. Projekat koristi isto Compose ime hello-lambda kao vežbe, pa ne treba istovremeno pokretati oba okruženja. Node i Serverless se pokreću kroz kontejnere. Koristi se lokalni emulator MiniStack sa probnim AWS pristupnim podacima. Pravi AWS nalog nije potreban.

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

## Tok podataka

1. Pri pokretanju skripta poziva Lambda funkciju `syncChargers`. EventBridge zatim pokreće istu funkciju na 24 sata dok MiniStack radi. Funkcija čita OCM lokacije u Srbiji i grupno ih upisuje u DynamoDB po ključu `chargerId`.
2. S3 poslužuje HTML, CSS i JavaScript. Skripta za otpremanje pronalazi adresu API Gateway-a i dodaje je u link stranice. Leaflet i Leaflet.markercluster se učitavaju sa unpkg. OpenStreetMap obezbeđuje kartografsku podlogu.
3. API Gateway prosleđuje GET zahteve funkciji `getChargers`. Ona vraća JSON sa poljima `town`, `count` i `chargers`. Oba načina čitanja prate `LastEvaluatedKey` sve do poslednje strane.

| Zahtev | Očekivano ponašanje |
| --- | --- |
| `GET /chargers?town=Beograd` | Query nad indeksom TownIndex nakon normalizacije naziva |
| `GET /chargers?town=Zemun` | Upit za ključ zemun i izdvajanje Zemuna iz rezultata za beograd |
| `GET /chargers?all=1` | Scan male nacionalne tabele, uključujući lokacije bez grada |
| `GET /chargers` | HTTP 400 jer nije izabran način pretrage |
| `GET /chargers?town=NepostojeciGrad` | HTTP 200 sa praznom listom |

Podaci na mapi predstavljaju lokacije. Broj priključaka preuzet je iz OCM polja `NumberOfPoints`. Oznaka verifikacije koristi `IsRecentlyVerified`. Nepoznate vrednosti u prozoru imaju oznaku N/A. Kod boje markera „Ostali” uključuje i lokacije bez podatka o verifikaciji.

### Gradovi i ograničenja podataka

- Ista normalizacija pri upisu i čitanju obrađuje ćirilicu, latinicu, razmake i alternativne nazive. Prepoznate beogradske opštine sa poštanskim brojem 11xxx ulaze i u rezultate grada i u rezultate svoje opštine. Te brojeve ne treba sabirati.
- Ako nedostaje grad, koristi se poznat naziv iza Stop Shop ili poštanski broj 11xxx. Preostale lokacije bez grada dostupne su preko opcije Bez grada. Ova pravila ne određuju administrativne granice iz koordinata.
- Padajuća lista i vreme sinhronizacije se obnavljaju pri učitavanju cele zemlje. Brojevi pored gradova prethode lokalnom filtriranju. Filteri menjaju listu i markere zajedno.
- Ako lokacija nedostaje pri prihvaćenim proverama udaljenim najmanje 24 sata, skriva se iz rezultata. Povratak u izvor ponovo je aktivira. Prazan odgovor, dostignut limit, preskočeni zapisi, dupli ID ili izostanak preko 10% aktivnih lokacija sprečavaju označavanje nestalih lokacija. Ovo je procena jer izvor ne potvrđuje potpunost skupa. Gašenje MiniStack-a briše i ovu lokalnu istoriju.

## Provera i održavanje

| Komanda | Rezultat |
| --- | --- |
| `./bin/npm run deploy` | Postavlja infrastrukturu i Lambda funkcije |
| `./bin/npm run invoke -- syncChargers` | Ručno preuzima najnovije podatke |
| `./bin/npm run upload` | Postavlja frontend i ispisuje link |
| `./bin/npm run logs -- syncChargers` | Prikazuje logove sinhronizacije |

Proveriti da se na početku prikazuje cela Srbija. Uporediti pretrage Beograd i БЕОГРАД. Izabrati grad, uključiti oba filtera i otvoriti karticu iz liste. Proveriti detalje i link za navigaciju. Poništavanjem filtera vraća se nacionalni prikaz.

### Automatizovani testovi

Za opcione testove potreban je Python 3.11 ili 3.12 sa modulom venv. Iz korena repozitorijuma pokrenuti sledeće komande.

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r tests/requirements.txt
.venv/bin/python -m unittest discover -s tests -v
```

Testovi koriste Moto, šemu tabele iz serverless.yml i probne podatke. Ne zahtevaju ključ, Docker ili pravi AWS nalog. Proveravaju obradu gradova, duplikate pri ponovnom upisu, paginaciju, pogrešne koordinate i postupanje sa nestalim lokacijama.

### Česti problemi

- Ako je API adresa zastarela, koristiti najnoviji Application URL iz ispisa komande za upload. Izbegavati direktno otvaranje index.html preko file protokola.
- Ako sinhronizacija ne uspe, proveriti internet, lokalni ključ i logove. Ne objavljivati sadržaj .env, .serverless ili konfiguraciju okruženja Lambda funkcije.
- Za proveru servisa koristiti `docker compose ps`. Ako su podaci prazni nakon restarta MiniStack-a, pokrenuti `./start.sh`.

Okruženje je namenjeno lokalnim vežbama. CORS je otvoren, a statičkom sadržaju dozvoljen je javni pristup čitanjem u emulatoru. Serverless Framework v3 i njegove razvojne zavisnosti imaju poznate prijave iz npm audit. Pre eventualnog produkcionog postavljanja treba ažurirati alatke, proveriti dozvole i ograničiti porekla zahteva.

[Materijali sa vežbi](https://github.com/filhebriv/matf26-materijali/tree/main/PROJEKAT) · [Specifikacija projekta](projekat.pdf)
