# MCP strežnik za KarRabimZaGym

MCP strežnik, prek katerega kodirni agent (npr. Claude Code) uporablja aplikacijo: bere vaje in tedenski
plan treningov ter dodaja in označuje planirane treninge. Napisan je v Pythonu z uradnim SDK
([modelcontextprotocol/python-sdk](https://github.com/modelcontextprotocol/python-sdk), paket `mcp`)
in teče lokalno prek stdio.

Strežnik kliče JSON API backenda (`backend/api/`, poti `/api/...`). Prijavi se z **ločenim računom za agenta**
prek obstoječe prijave (`/prijava/`), zato agent vidi in spreminja samo podatke tega računa.

```
agent (Claude Code) ──stdio──> mcp-server/streznik.py ──HTTP + seja──> backend /api/...
```

## Datoteke

| Datoteka | Namen |
|---|---|
| `streznik.py` | MCP strežnik: orodja, viri, validacija vhoda |
| `odjemalec.py` | HTTP odjemalec za `/api/` (prijava, CSRF, napake backenda) |
| `tests/test_streznik.py` | testi brez backenda (`httpx.MockTransport`) |
| `requirements.txt` | `mcp`, `httpx` |

## Zagon

1. Backend mora teči (lokalno `python manage.py runserver` v `backend/`).
2. V aplikaciji ustvari ločen račun za agenta (Registracija), npr. `agent@karrabim.si`.
3. Namesti odvisnosti v venv backenda (iz korena repozitorija):
   ```
   backend\venv\Scripts\activate
   pip install -r mcp-server\requirements.txt
   ```
4. Poverilnice nastavi kot okoljske spremenljivke (ne v repozitorij) in odpri nov terminal:
   ```
   setx KARRABIM_AGENT_UPORABNIK "agent@karrabim.si"
   setx KARRABIM_AGENT_GESLO "<geslo>"
   setx KARRABIM_URL "http://127.0.0.1:8000"
   ```
   `KARRABIM_URL` je neobvezen (privzeto `http://127.0.0.1:8000`); za oblak nastavi URL na Railwayu.
5. Strežnik zažene agent sam iz `.mcp.json` (strežnik `karrabim`). Ročno: `python mcp-server/streznik.py`.

V Claude Code preveri povezavo z `/mcp` (strežnik `karrabim` mora biti *connected*).

## Orodja

| Orodje | Vrsta | Argumenti | Validacija |
|---|---|---|---|
| `seznam_vaj` | branje | `isci` (neobvezno, do 50 znakov) | dolžina niza |
| `plan_tedna` | branje | `teden` (datum LLLL-MM-DD, neobvezno) | veljaven datum |
| `dodaj_planiran_trening` | pisanje | `datum`, `vaje` (1–20 × `vaja_id`, `st_serij` 1–20, `st_ponovitev` 1–100), `naziv` (do 50 znakov) | shema v strežniku + obrazci backenda (obstoječa vaja, dan v tednu) |
| `oznaci_planiran_trening` | pisanje | `planirani_trening_id` (≥ 1), `status` (`OPRAVLJEN` ali `IZPUSCEN`) | shema + backend (samo lasten trening, 404 za tujega) |

Neveljaven vnos strežnik zavrne, še preden pokliče backend. Napako backenda (npr. neznana vaja) vrne agentu
kot napako orodja z razlogom, da lahko vnos popravi.

## Viri

| URI | Vsebina |
|---|---|
| `karrabim://podatkovni-model` | podatkovni model aplikacije (`docs/03-podatkovni-model.md`) |
| `karrabim://pravila-plana` | pravila tedenskega plana (`docs/specs/001-tedenski-plan/spec.md`) |

## API backenda, ki ga strežnik kliče

| Metoda | Pot | Opis |
|---|---|---|
| GET | `/api/vaje/` | vaje z mišicami |
| GET | `/api/plan/?teden=LLLL-MM-DD` | plan tedna prijavljenega uporabnika |
| POST | `/api/plan/treningi/` | nov planiran trening (JSON) |
| POST | `/api/plan/treningi/<id>/status/` | status `OPRAVLJEN` / `IZPUSCEN` |

Neprijavljen klic dobi 401, tuj planiran trening 404, neveljaven vnos 400 z napakami.

## Primer uporabe z agentom

Poziv v Claude Code:

```
Prek MCP strežnika karrabim poglej moj plan za ta teden. Če v petek še ni treninga, dodaj trening »noge«
s počepom 4 × 8 in izpadnimi koraki 3 × 10, nato znova izpiši plan tedna.
```

Agent pri tem pokliče več orodij zaporedoma:

1. `plan_tedna` → vidi, kateri dnevi so že zasedeni,
2. `seznam_vaj` (`isci: "počep"`, `"izpad"`) → poišče id vaj,
3. `dodaj_planiran_trening` (`datum`, `naziv: "noge"`, `vaje: [...]`) → ustvari trening,
4. `plan_tedna` → potrdi, da je trening v planu.

## Testi in lint

```
cd mcp-server
python -m unittest discover -s tests -t .
ruff check .
```

Oboje teče tudi v CI (job `lint` in `test`). Teste API-ja backenda poganja `python manage.py test` (`backend/api/tests.py`).
