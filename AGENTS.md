# AGENTS.md

Navodila za kodirnega agenta v projektu KarRabimZaGym. Preberi jih pred vsako nalogo.

## O projektu

Spletna aplikacija za beleženje treningov, prehrane in počutja. Športnik lahko trenerju ali
prehranskemu svetovalcu da dostop do svojih podatkov. Django 6 + PostgreSQL, strežniško
upodobljene predloge (ni ločenega SPA frontenda). Jezik projekta je slovenščina.

## Struktura

| Pot | Vsebina |
|---|---|
| `backend/karrabimzagym/` | nastavitve (`settings.py`), glavni `urls.py` |
| `backend/uporabniki/` | model uporabnika, registracija, prijava |
| `backend/dostop/` | povabila trenerja/svetovalca, `pravice.py` (kdo vidi katere podatke) |
| `backend/treningi/` | vaje, mišice, treningi, serije, zemljevid mišic, `fixtures/zacetni_podatki.json` |
| `backend/vnosi/` | voda, obroki, cilji, počutje, teža, komentarji, časovnica |
| `backend/api/` | JSON API za MCP strežnik (`/api/...`, prijava prek seje) |
| `mcp-server/` | MCP strežnik `karrabim` za uporabo aplikacije (glej `mcp-server/README.md`) |
| `frontend/templates/<aplikacija>/` | Django predloge, vse dedujejo `base.html` |
| `frontend/static/css`, `frontend/static/js` | slogi in JS (`body-muscles/` je zunanja knjižnica) |
| `frontend/tests/` | Vitest testi za JS |
| `docs/` | zasnova, user stories, ADR-ji, wireframi, specifikacije |
| `deploy/` | zagon na Railwayu (`start.sh`, `railpack.json`) |
| `.github/workflows/ci-cd.yml` | CI/CD: lint, build, test, deploy |

## Dokumentacija: kdaj jo prebereš

- `docs/05-uporabniske-zgodbe.md`: pred vsako novo funkcionalnostjo (sprejemni kriteriji US-xx).
- `docs/03-podatkovni-model.md`: preden dodaš ali spremeniš model.
- `docs/adr/`: preden spremeniš arhitekturo; nova odločitev = nov ADR (skill `nov-adr`).
- `docs/02-funkcionalnosti-in-obseg.md`, `docs/wireframes/`: pri novih straneh.
- `docs/specs/NNN-<ime>/`: `spec.md`, `plan.md`, `tasks.md` za funkcionalnost, ki jo razvijaš.
  Delaj po vrsti: spec → plan → tasks → implementacija. Naloge v `tasks.md` sproti odkljukaj.

## Namestitev in zagon (Windows, cmd)

Baza teče v Dockerju (port 5433):

```
docker start karrabim-db
```

Backend (iz mape `backend`):

```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt -r requirements-dev.txt
copy .env.example .env
python manage.py migrate
python manage.py loaddata zacetni_podatki
python manage.py runserver
```

Frontend (iz mape `frontend`):

```
npm ci
```

## Lint in testi

| Kaj | Ukaz | Mapa |
|---|---|---|
| lint backend | `ruff check .` | `backend` |
| testi backend | `python manage.py test` | `backend` |
| pokritost backend | `coverage run manage.py test` in `coverage report` | `backend` |
| lint frontend | `npm run lint` | `frontend` |
| testi frontend | `npm test` | `frontend` |

**Pravilo:** preden rečeš, da je naloga končana, poženi vse štiri ukaze (ruff, Django testi,
ESLint, Vitest) in popravi napake. Isti ukazi tečejo v CI na vsakem PR-ju; PR mora biti zelen.
Po vsakem urejanju datoteke hook (`.claude/hooks/lint_datoteke.py`) sam zažene Ruff ali ESLint
na tej datoteki in ti vrne napake.

## Delo v terminalu

- Delovna mapa je že koren repozitorija: ukazov ne začenjaj s `cd` v koren. V PowerShellu
  delovna mapa ostane med ukazi (in `&&` v Windows PowerShell 5.1 ne obstaja), zato za ukaze
  v podmapi uporabi `Push-Location backend; <ukaz>; Pop-Location` (enako za `frontend`).
- Hook po urejanju zažene `ruff --fix`, ki odstrani neuporabljene uvoze. Zato najprej dodaj
  kodo, ki uvoz uporablja, in šele nato uvoz (ali oboje v istem urejanju).
- `zapiski.txt` in `zapiski-slike/` v korenu so osebni zapiski uporabnika: ne beri jih, ne spreminjaj in ne commitaj.

## Konvencije

- Imena modelov, polj, funkcij, URL-jev in predlog so slovenska, brez šumnikov v kodi
  (`trening`, `porabljene_kcal`, `prehrana_sportnika`). Besedila za uporabnika s šumniki.
- Python: snake_case za funkcije in spremenljivke, PascalCase za razrede. Dolžina vrstice 140.
- Pogledi so funkcije z `@login_required`; POST-only z `@require_POST`.
- Dostop do tujih podatkov vedno prek `dostop.pravice.vidni_podatki`; brez dostopa `Http404`.
- Vsak URL ima `name`; v predlogah samo `{% url '...' %}`, nikoli trdo kodirane poti.
- Predloge dedujejo `base.html` (bloki `naslov`, `meni`, `vsebina`). JS v `frontend/static/js`,
  ne v predlogah.
- Komentarji kratki, z malo začetnico, samo kjer koda ni očitna.
- Testi: nove teste piši po skillu `pisanje-testov`.
- Commiti: `tip: opis` v slovenščini (`feat:`, `fix:`, `test:`, `docs:`, `ci:`, `refactor:`).

## Česa ne spreminjaj brez izrecne potrditve uporabnika

- obstoječih migracij v `backend/*/migrations/` (nove ustvari z `makemigrations`, a jih pokaži),
- `.github/workflows/`, `deploy/`,
- `backend/karrabimzagym/settings.py`, `.env`, `.env.example`,
- `requirements*.txt`, `package.json`, `package-lock.json` (nove odvisnosti samo po dogovoru),
- `frontend/static/js/body-muscles/` (zunanja knjižnica),
- obstoječih ADR-jev in obstoječih testov (testov ne briši in ne oslabi, da bi šli skozi).

## Varnost (nastavljeno v `.claude/settings.json`)

- Agent ne sme brati ali urejati `.env` datotek, zasebnih ključev (`*.pem`, `*.key`) in `~/.ssh`.
- Prepovedano: `rm -rf`, `git push --force`, `git reset --hard`, `git clean`, brisanje v PowerShellu.
- Pred vsakim `git push` in pred urejanjem migracij, workflowa, `deploy/` ali `settings.py`
  agent vpraša uporabnika.
- Gesla in tokeni nikoli v kodo ali konfiguracijo, samo v okoljske spremenljivke.

## MCP

`.mcp.json` vsebuje strežnik `postgres` (DBHub) za lokalno bazo. Povezavo bere iz okoljske
spremenljivke `KARRABIM_DB_URL` (uporabnik `agent_ro`, samo branje). Uporabi ga za pregled
tabel in podatkov, npr. po migraciji. Podatkov prek MCP ne spreminjaj.

Strežnik `karrabim` (`mcp-server/`) uporablja aplikacijo prek `/api/` z ločenim računom za agenta
(`KARRABIM_AGENT_UPORABNIK`, `KARRABIM_AGENT_GESLO`, neobvezno `KARRABIM_URL`). Uporabi ga, ko moraš
aplikacijo preizkusiti kot uporabnik (plan tedna, vaje). Pri spremembi `backend/api/` posodobi tudi
`mcp-server/` in njegove teste (`python -m unittest discover -s tests -t .` v `mcp-server/`).
