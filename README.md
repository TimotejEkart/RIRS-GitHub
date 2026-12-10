# KarRabimZaGym

[![CI/CD](https://github.com/TimotejEkart/RIRS-GitHub/actions/workflows/ci-cd.yml/badge.svg)](https://github.com/TimotejEkart/RIRS-GitHub/actions/workflows/ci-cd.yml)

Aplikacija: https://web-production-5bf2eaf8.up.railway.app

Spletna aplikacija za beleženje napredka v fitnesu in za sodelovanje s trenerjem in prehranskim svetovalcem. Športnik beleži treninge (vaje, serije, porabljene kalorije), počutje ter vnos kalorij in vode. Trener in prehranski svetovalec imata, če jima športnik to dovoli, vpogled v njegove podatke in jih lahko komentirata. Trener lahko športniku predlaga plan treningov.

## Tehnologije

| Del | Tehnologije |
|---|---|
| Frontend | Django predloge (HTML, CSS), JavaScript knjižnici `body-muscles` (zemljevid mišic) in Chart.js (grafi) |
| Backend | Python, Django |
| Podatkovna baza | PostgreSQL (gonilnik `psycopg`) |
| Avtentikacija | vgrajen Django sistem za uporabnike |
| Lokalni razvoj | Python, lokalno nameščen PostgreSQL, Git in GitHub |
| Drugo | Django admin za administratorja |

## CI/CD

Pipeline je v `.github/workflows/ci-cd.yml` in teče ob vsakem pull requestu in pushu na `main`.

1. **lint**: Ruff za backend in ESLint za frontend. Ob napaki pipeline pade.
2. **build**: namestitev odvisnosti (s cachem), `manage.py check` in `collectstatic`. Aplikacija se zapakira in naloži kot artefakt `aplikacija`.
3. **test**: backend testi (Django s PostgreSQL) in frontend testi (Vitest) s pokritostjo. Poročilo o pokritosti je artefakt `pokritost-testov`. Če pade kateri koli test, pade pipeline.
4. **deploy**: samo ob pushu na `main`, ko so prvi trije uspešni. Artefakt iz builda se brez ponovnega builda naloži na Railway (environment `production`, token je v GitHub secrets).

Na `main` je nastavljen branch protection: merge je mogoč samo prek pull requesta, ko so `lint`, `build` in `test` uspešni.

Dodatni testi (Timotej Ekart): `backend/*/test_dodatni.py` (16 testov) in `frontend/tests/treningi.test.js` (8 testov). Frontend teste poženeš v mapi `frontend` z `npm install` in `npm test`.

## Agentno programiranje

Projekt je pripravljen za delo s kodirnim agentom **Claude Code**. Zaženeš ga v korenu repozitorija:

```
claude
```

Agent ob zagonu prebere `CLAUDE.md` (ta uvozi `AGENTS.md`), nastavitve v `.claude/settings.json` in MCP strežnike iz `.mcp.json`. Za MCP strežnik `postgres` mora biti nastavljena okoljska spremenljivka `KARRABIM_DB_URL` (povezava na lokalno bazo z uporabnikom samo za branje).

| Datoteka | Namen |
|---|---|
| `AGENTS.md` | navodila za agenta: ukazi, struktura, konvencije, prepovedane spremembe, varnost |
| `CLAUDE.md` | za Claude Code, uvozi `AGENTS.md` |
| `.claude/settings.json` | dovoljeni, vprašani in prepovedani ukazi in datoteke; hook za lint |
| `.claude/hooks/lint_datoteke.py` | po vsakem urejanju zažene Ruff ali ESLint na spremenjeni datoteki |
| `.claude/skills/nova-stran/` | skill: nova stran (pogled, URL, predloga, testi) |
| `.claude/skills/pisanje-testov/` | skill: backend in frontend testi po konvencijah projekta |
| `.claude/skills/nov-adr/` | skill: nov ADR po predlogi |
| `.mcp.json` | MCP strežnika `postgres` (DBHub, pregled lokalne baze) in `karrabim` (uporaba aplikacije) |
| `mcp-server/` | lasten MCP strežnik `karrabim` (orodja, viri, zagon: `mcp-server/README.md`) |
| `docs/specs/` | specifikacije funkcionalnosti (`spec.md`, `plan.md`, `tasks.md`) |

## Dokumentacija

- [Zasnova rešitve](docs/01-zasnova-resitve.md)
- [Funkcionalnosti in obseg](docs/02-funkcionalnosti-in-obseg.md)
- [Podatkovni model](docs/03-podatkovni-model.md)
- [Arhitektura in tehnološki sklad](docs/04-arhitektura-in-tehnoloski-sklad.md)
- [Uporabniške zgodbe](docs/05-uporabniske-zgodbe.md)
- [Wireframes](docs/06-wireframes.md)
- [Arhitekturne odločitve (ADR)](docs/adr/)

## Lokalni zagon

Potrebni so Python 3.12 ali novejši, PostgreSQL 15 ali novejši in Git. Ukazi so za Windows (cmd).

1. Prenesi repozitorij in pojdi v mapo `backend`:

   ```
   git clone https://github.com/foodiebuilds/RIRS-GitHub.git
   cd RIRS-GitHub\backend
   ```

2. Ustvari virtualno okolje in namesti pakete:

   ```
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. Ustvari bazo v PostgreSQL (pot do `psql.exe` je odvisna od nameščene različice):

   ```
   "C:\Program Files\PostgreSQL\18\bin\psql.exe" -U postgres -c "CREATE DATABASE karrabimzagym;"
   ```

4. Kopiraj `.env.example` v `.env` in v `.env` vpiši geslo uporabnika `postgres` (`DB_PASSWORD`):

   ```
   copy .env.example .env
   ```

5. Ustvari tabele, naloži začetne podatke (vaje in mišice) in ustvari račun administratorja:

   ```
   python manage.py migrate
   python manage.py loaddata zacetni_podatki
   python manage.py createsuperuser
   ```

6. Zaženi aplikacijo:

   ```
   python manage.py runserver
   ```

Aplikacija teče na `http://127.0.0.1:8000`, administracija na `http://127.0.0.1:8000/admin`.

Testi: `python manage.py test` (v mapi `backend`, z aktivnim virtualnim okoljem).
