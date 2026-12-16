# Projekat: EV punjači u Srbiji

Ovaj repozitorijum sadrži polaznu strukturu za projekat iz predmeta. Projekat se radi samostalno, na osnovu
zadatka opisanog u dokumentu [projekat.pdf](projekat.pdf), sa kojim je potrebno upoznati se pre početka
rada.

Zadatak je izrada web aplikacije koja na interaktivnoj mapi prikazuje punjače za električna vozila u Srbiji.
Podaci se preuzimaju sa javnog servisa [Open Charge Map](https://openchargemap.org) (OCM). Aplikacija se
sastoji iz tri dela:

1. Lambda funkcija koja se pokreće automatski, u redovnim vremenskim razmacima, preuzima podatke sa OCM-a i
   upisuje ih u DynamoDB tabelu;
2. Lambda funkcija, dostupna preko API Gateway-a, koja iz tabele vraća punjače u zadatom gradu;
3. web stranica, postavljena u S3 bucket, koja punjače prikazuje na mapi.

Aplikacija se pokreće lokalno, na emulatoru **[MiniStack](https://github.com/ministackorg/ministack)**, u
istom okruženju koje je korišćeno na vežbama. Pravi AWS nalog nije potreban.

![Arhitektura projekta](docs/architecture.png)

## Sadržaj repozitorijuma

```
├── bin/          pomoćne skripte: node, npm i sls se pokreću u Docker-u, pa Node ne morate da instalirate
├── docs/         šema arhitekture i primer odgovora OCM API-ja (ocm-primer.json)
├── functions/    kod Lambda funkcija (Python)
├── scripts/      skripta za postavljanje stranice u S3 bucket (npm run upload)
├── web/          web stranica (HTML, CSS, JavaScript)
├── serverless.yml       opis svega što se deployuje: Lambde, tabela, bucket, dozvole
├── docker-compose.yml   MiniStack (localhost:4566) i StackDeck (localhost:4577)
├── package.json         Serverless Framework i npm skripte
└── .env.example         šablon za .env sa vašim OCM API ključem
```

Okruženje (`bin/`, `docker-compose.yml`, `package.json`) je spremno. U `serverless.yml`, `functions/`,
`web/` i `scripts/` data je polazna osnova, a svako mesto koje treba dopuniti obeleženo je komentarom `TODO`.

## Šta vam treba

- **Docker** sa Compose v2 (`docker compose version` treba da radi)
  - macOS / Windows: [Docker Desktop](https://www.docker.com/products/docker-desktop/)
  - Linux: Docker Engine i paket `docker-compose-plugin`
- **Chrome ili Firefox**. Adrese tipa `*.localhost` (stranica i API) Safari ne otvara.
- **OCM API ključ** (besplatan, vidi dole)

Node.js, npm, Python, AWS CLI i AWS nalog **ne trebaju**: sve radi u kontejnerima.

## Prvo pokretanje

1. **Pokrenite MiniStack i StackDeck:**

   ```sh
   docker compose up -d
   ```

   StackDeck, web konzola koja liči na AWS Console, je na http://localhost:4577. Tu vidite tabele, Lambde,
   bucket-e i logove.

2. **Instalirajte npm pakete** (Serverless Framework i plugin za MiniStack). Na Windows-u pišite `bin\npm`
   umesto `./bin/npm`.

   ```sh
   ./bin/npm install
   ```

   Upozorenja `deprecated` i `vulnerabilities` su očekivana (Serverless v3 je star) i bezopasna. **Ne
   pokrećite** `npm audit fix --force`.

3. **Napravite OCM API ključ i upišite ga u `.env`:**

   1. Registrujte se na https://openchargemap.org (gore desno *Sign In*).
   2. *My Profile* → *My Apps* → *Register an application*, i kopirajte ključ.
   3. Napravite `.env` iz šablona i upišite ključ umesto `your-key-here`:

      ```sh
      cp .env.example .env
      ```

   `.env` je u `.gitignore`: **ključ nikad ne ide u git**, niti u kod.

4. **Proverite ključ**, tako što ćete pozvati OCM API iz terminala (zamenite `VAS_KLJUC`):

   ```sh
   curl "https://api.openchargemap.io/v3/poi?key=VAS_KLJUC&countrycode=RS&maxresults=2&compact=true&verbose=false"
   ```

   Treba da dobijete JSON sa 2 punjača, kao u `docs/ocm-primer.json`.

5. **Deploy:**

   ```sh
   ./bin/npm run deploy
   ```

   Dok je `serverless.yml` skoro prazan, ovo napravi samo prazan stack. Kako budete dodavali tabelu, Lambde
   i bucket, isti deploy ih pravi.

6. **Stranica:** dok `npm run upload` ne bude napravljen, otvorite `web/index.html` direktno iz foldera
   (dupli klik). Mapa i pretraga se vide, ali pretraga samo ispiše `TODO`.

## Komande

| Komanda | Šta radi |
|---|---|
| `docker compose up -d` / `docker compose down` | Pokreće / zaustavlja MiniStack i StackDeck |
| `./bin/npm run deploy` | Deployuje sve iz `serverless.yml` |
| `./bin/npm run invoke -- <funkcija>` | Ručno pokreće Lambdu, npr. `./bin/npm run invoke -- syncChargers` |
| `./bin/npm run logs -- <funkcija>` | Šta je Lambda ispisala (`print`) u poslednjih 10 minuta |
| `./bin/npm run url` | Adrese API-ja, u obliku koji radi sa MiniStack-om |
| `./bin/npm run upload` | Postavlja `web/` u S3 bucket (`scripts/upload-web.js`) |
| `./bin/npm run info` | Šta je deployovano |
| `docker compose down` pa `up -d` | Sve iz početka. (`npm run remove` sa MiniStack-om javlja `UnknownError`, pa ga ne koristite) |

Adrese u terminalu pišite pod navodnicima: u zsh-u (macOS) `?` bez navodnika pravi grešku.

```sh
curl "http://<id>.execute-api.localhost:4566/chargers?town=Beograd"
```

## `node`, `npm`, `npx` i `sls` bez instaliranja Node-a

Skripte u `bin/` pokreću komandu u `node` kontejneru. Možete ih aktivirati jednom po terminalu, **iz foldera
projekta**, pa onda kucati samo `npm ...`:

| Shell | Aktiviranje | Poništavanje |
|---|---|---|
| macOS / Linux (bash, zsh) | `source bin/activate` | `deactivate_node` |
| Windows PowerShell | `.\bin\activate.ps1` | zatvorite prozor |
| Windows cmd.exe | `bin\activate.cmd` | zatvorite prozor |

## Važno o MiniStack-u

- **Sve je u memoriji.** Posle `docker compose down` nema više tabele, Lambdi ni bucket-a. Posle
  `docker compose up -d` ponovo pokrenite `deploy` (i sve ostalo što je potrebno da aplikacija proradi).
- **API dobija novi ID** posle svakog restarta MiniStack-a (`http://<id>.execute-api.localhost:4566`). Novu
  adresu vidite sa `npm run url`.
- Na macOS-u Docker „spava" zajedno sa računarom, pa i zakazane Lambde tada ne rade.

## Rešavanje problema

| Problem | Rešenje |
|---|---|
| `Cannot connect to the Docker daemon` | Pokrenite Docker Desktop (Linux: `sudo systemctl start docker`) |
| `port is already allocated` (4566 ili 4577) | Nešto drugo koristi port (npr. MiniStack sa vežbi iz drugog foldera). Zaustavite ga |
| ``Inaccessible host: `ministack'`` | MiniStack ne radi: `docker compose up -d` |
| `Variables resolution errored ... env:OCM_API_KEY` | Nema `.env` fajla ili u njemu nema `OCM_API_KEY` |
| `HTTP Error 403: Forbidden` od OCM-a iz Lambde, a `curl` radi | OCM odbija Python-ov podrazumevani `User-Agent`. Pošaljite svoj, npr. `urllib.request.Request(url, headers={"User-Agent": "ev-chargers-matf/1.0"})` |
| `TypeError: Float types are not supported` | `boto3` traži `Decimal` umesto `float` za brojeve |
| `Task timed out after 6.00 seconds` | Podrazumevani timeout Lambde je 6 s. Povećajte ga (`timeout:` kod funkcije) |
| Pretraga za grad vraća 0, a punjači postoje | Ključ je tačan string: `"Beograd"` nije `"beograd"`, a ni `"Novi Sad "` (sa razmakom) nije `"Novi Sad"`. Normalizujte isto pri upisu i pri pretrazi |
| `Error: Failed to fetch`, a konzola kaže *blocked by CORS policy* | CORS nije podešen ili nije deployovan, ili adresa stranice nije baš ona iz `allowedOrigins` |
| `{"message":"Not Found"}` | Pogrešan API ID (MiniStack je restartovan) ili putanja. `npm run url` |
| `This site can't be reached` za `*.localhost` | Koristite Chrome ili Firefox |
| Browser preuzima `index.html` umesto da ga prikaže | Fajl je postavljen bez `ContentType: "text/html"` |
| Serverless ispisuje *deprecation* upozorenja | Očekivano za Serverless v3, bezopasno |
