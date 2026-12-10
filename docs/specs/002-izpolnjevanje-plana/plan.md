# 002 – Izpolnjevanje plana: tehnični načrt

Načrt izvedbe za [`spec.md`](spec.md). Gradi na [`../001-tedenski-plan/plan.md`](../001-tedenski-plan/plan.md).
Naslednji korak je `tasks.md`.

## Povzetek odločitev

| Odločitev | Izbira | Zakaj |
|---|---|---|
| Modeli in migracije | brez sprememb | spec: vse se izračuna iz `PlaniraniTrening` (status, `plan.teden_od`). |
| Mesto izračuna | `backend/treningi/plan.py`, ob `povzetek_tedna` | zahteva spec-a; čiste funkcije, testabilne s `SimpleTestCase`. |
| Odstotek | celoštevilsko `opravljeni * 100 // vsi`; `None`, če `vsi == 0` | zaokroževanje navzdol brez napak plavajoče vejice (AC1); `None` = »ni plana« (AC4). Filter `widthratio` v predlogi ne pride v poštev, ker zaokroži navzgor (2 od 3 → 67). |
| `povzetek_tedna` | ostane nespremenjen (`(opravljeni, vsi)`) | obstoječi test `test_s001_ac5_povzetek_steje_samo_opravljene` ostane veljaven; odstotek je ločena funkcija. |
| Pregled 8 tednov | ena agregatna poizvedba (`values("plan__teden_od").annotate(Count …)`) | pravilo »brez ločene poizvedbe za vsak teden«; tedni brez vrstic v rezultatu so »ni plana«. |
| Ključ tedna v pregledu | `plan__teden_od` | planirani trening ima vedno datum znotraj tedna svojega plana (obrazec iz 001), zato je teden plana enak tednu treninga. |
| Tekoči teden za pregled | `zacetek_tedna(None)` | pregled je vezan na tekoči teden, ne na `?teden=` (pravilo iz spec-a); v testih se mocka isti `treningi.plan.timezone.localdate` kot v 001. |
| Pogledi in URL-ji | brez novih; razširitev `podatki_plana` | oba pogleda (`plan_treningov`, `plan_sportnika`) že uporabljata `podatki_plana` → trener dobi enak prikaz brez dodatne kode (AC6); pravila dostopa ostanejo. |
| ADR | ni potreben | ni nove arhitekturne odločitve (brez modelov, knjižnic, aplikacij). |

## Pomožne funkcije (`backend/treningi/plan.py`)

Dodano za `povzetek_tedna`, obstoječe funkcije ostanejo nespremenjene:

```
ST_TEDNOV_PREGLEDA = 8

odstotek(opravljeni, vsi)
    -> None, če vsi == 0, sicer opravljeni * 100 // vsi            # 3/4 → 75, 2/3 → 66 (AC1, AC4)

izpolnjevanje_tednov(sportnik, do_tedna=None, st_tednov=ST_TEDNOV_PREGLEDA)
    do_tedna = do_tedna or zacetek_tedna()                          # tekoči ponedeljek
    od_tedna = do_tedna - 7 * (st_tednov - 1) dni
    ena poizvedba:
      PlaniraniTrening.objects
        .filter(plan__sportnik=sportnik, plan__teden_od__range=(od_tedna, do_tedna))
        .values("plan__teden_od")
        .annotate(vsi=Count("id"), opravljeni=Count("id", filter=Q(status=OPRAVLJEN)))
    -> seznam st_tednov slovarjev, od do_tedna proti starejšim:
       {"teden_od", "teden_do", "opravljeni", "vsi", "odstotek"}
       teden brez vrstice v rezultatu: opravljeni = vsi = 0, odstotek = None
```

Opombe:

- Štetje gre prek `PlaniraniTrening`, zato `Plan` brez planiranih treningov (vsi izbrisani)
  sam po sebi ni v rezultatu → »ni plana« (robni primer iz spec-a).
- Zabeležen `Trening` brez povezave s planiranim se v poizvedbi sploh ne pojavi (AC3).
- *Izpuščen* in *planiran* štejeta v `vsi`, v `opravljeni` pa ne (AC2) – enako kot `povzetek_tedna`.
- Prihodnji tedni (plan za naslednji teden) niso v pregledu, ker se obseg konča s tekočim tednom.

## Pogledi (`backend/treningi/views.py`)

`podatki_plana(sportnik, teden_od)` dobi dva nova ključa v kontekstu; podpis in obstoječi ključi ostanejo:

- `odstotek` – `odstotek(opravljeni, vsi)` za izbrani teden (AC1, AC4),
- `izpolnjevanje` – `izpolnjevanje_tednov(sportnik)` (AC5, neodvisno od `teden_od`); vsakemu tednu
  doda `izbran = t["teden_od"] == teden_od` za poudarek izbranega tedna (odgovor 3).

`plan_treningov`, `plan_sportnika`, `_stran_plana` ostanejo nespremenjeni; `plan_sportnika` še naprej
preverja `"plani" in vidni_podatki(...)` pred izrisom (AC6).

## Predloga (`frontend/templates/treningi/plan_treningov.html`)

- **Povzetek** (vrstica 15) postane:

  ```
  <p class="povzetek">{% if vsi %}Opravljeno {{ opravljeni }} od {{ vsi }} ({{ odstotek }} %){% else %}ni plana{% endif %}</p>
  ```

  → »Opravljeno 3 od 4 (75 %)« oz. »ni plana« namesto dosedanjega »Opravljeno 0 od 0« (AC1, AC4).
- **Nov razdelek** za `div.teden` in pred »Dodaj planiran trening« (viden tudi trenerju):

  ```
  <section class="izpolnjevanje" aria-labelledby="izpolnjevanje-naslov">
    <h2 id="izpolnjevanje-naslov">Izpolnjevanje plana</h2>
    <table class="tabela">
      <thead><tr><th>Teden</th><th>Izpolnjenost</th></tr></thead>
      <tbody>
        {% for t in izpolnjevanje %}
        <tr{% if t.izbran %} class="izbran" aria-current="true"{% endif %}>
          <td><a href="{{ osnova }}?teden={{ t.teden_od|date:'Y-m-d' }}">{{ t.teden_od|date:"j. n." }} – {{ t.teden_do|date:"j. n. Y" }}</a></td>
          <td>{% if t.vsi %}{{ t.odstotek }} % <span class="pod">({{ t.opravljeni }} od {{ t.vsi }})</span>{% else %}ni plana{% endif %}</td>
        </tr>
        {% endfor %}
      </tbody>
    </table>
  </section>
  ```

  `osnova` je že nastavljena (`plan_treningov` ali `plan_sportnika`), zato povezave pri trenerju
  ostanejo na planu športnika. Oblika obdobja je enaka kot v glavi tedna (»7. 12. – 13. 12. 2026«).
- Uporabim obstoječi razred `tabela`; v `style.css` razmik nad razdelkom (`.izpolnjevanje { margin-top: … }`)
  in krepka vrstica izbranega tedna (`.izpolnjevanje tr.izbran { font-weight: 600; }`), brez JS.

## JavaScript

Brez sprememb (ni novega obnašanja na strani odjemalca), zato tudi brez novih Vitest testov.
`npm run lint` in `npm test` vseeno poženem.

## Testi

Imena po spec-u: `test_s002_acN_…`. Vsi testi, ki so odvisni od tekočega tedna, mockajo
`treningi.plan.timezone.localdate` na `DANES = 2026-12-09` (tekoči teden 7. 12. – 13. 12. 2026).

**Nova** `backend/treningi/test_izpolnjevanje.py`; uvozi `PlanTestCase`, `uporabnik`, `DANES`, `TEDEN`, `S`
iz `treningi.test_plan` (ponovna uporaba `planiran()` in `trening()`, brez podvajanja priprave).
`PlanTestCase` nima testnih metod, zato se v novem modulu ne izvede dvakrat.

| AC | Testi |
|---|---|
| AC1 | `odstotek` (SimpleTestCase, `subTest`): 3/4 → 75, 2/3 → 66, 1/3 → 33, 4/4 → 100, 0/2 → 0; stran z 3 opravljenimi od 4 prikaže »Opravljeno 3 od 4 (75 %)«, z 2 od 3 »Opravljeno 2 od 3 (66 %)« |
| AC2 | teden z 1 opravljenim, 1 izpuščenim, 1 planiranim → »Opravljeno 1 od 3 (33 %)«; enako v vrstici pregleda (`context["izpolnjevanje"][0]`) |
| AC3 | 2 planirana (1 opravljen) + zabeležen trening istega tedna brez povezave → še vedno 1 od 2 (50 %); zabeležen trening v tednu brez plana → teden ostane »ni plana« |
| AC4 | teden brez plana: povzetek »ni plana«, odgovor ne vsebuje »0 %« ne »Opravljeno 0 od 0«; teden s `Plan`, ki nima planiranih treningov → »ni plana« (povzetek in pregled) |
| AC5 | `izpolnjevanje_tednov`: 8 vrstic, prva je tekoči teden, zadnja 7 tednov nazaj, padajoče; plan 8 tednov nazaj in plan naslednji teden nista v pregledu; vrstica ima povezavo `href="/plan/?teden=2026-10-19"` in obdobje »19. 10. – 25. 10. 2026«; pregled je enak pri `?teden=` v preteklosti (vezan na tekoči teden); naslov »Izpolnjevanje plana«; `assertNumQueries(1)` za `izpolnjevanje_tednov` ne glede na število tednov s planom; vrstica »75 % (3 od 4)«; pri `?teden=` znotraj pregleda ima `aria-current="true"` natanko ta vrstica, pri tednu izven pregleda nobena |
| AC6 | trener z aktivnim dostopom na `/plan/<id>/`: enak `odstotek` in enak `izpolnjevanje` v kontekstu kot lastnik, v odgovoru »Opravljeno … (… %)«, »Izpolnjevanje plana«, povezave pregleda na `/plan/<id>/?teden=…`; svetovalec, brez dostopa in preklican dostop → 404 (`subTest`) |
| lastništvo | plan drugega športnika se ne šteje v pregled ali odstotek prijavljenega |

**Obstoječi testi iz 001 – brez sprememb.** Preveril sem, da nobeden ne preverja »Opravljeno 0 od 0«;
`test_s001_ac5_povzetek_opravljeno_x_od_y` (»Opravljeno 1 od 3«) in `test_s001_ac7_trener_…`
(»Opravljeno 1 od 1«) z `assertContains` še vedno najdeta podniz v novem besedilu »… (33 %)« oz.
»… (100 %)«. `povzetek_tedna` ostane enak. Če se pri implementaciji izkaže drugače, ustavim in vprašam.

## Datoteke

**Nove**

| Datoteka | Vsebina |
|---|---|
| `backend/treningi/test_izpolnjevanje.py` | backend testi za AC1–AC6 |
| `docs/specs/002-izpolnjevanje-plana/tasks.md` | naslednji korak |

**Spremenjene**

| Datoteka | Sprememba |
|---|---|
| `backend/treningi/plan.py` | `ST_TEDNOV_PREGLEDA`, `odstotek`, `izpolnjevanje_tednov` (uvoz `Count`, `Q`) |
| `backend/treningi/views.py` | `podatki_plana`: ključa `odstotek` in `izpolnjevanje` (z `izbran`); uvoz novih funkcij |
| `frontend/templates/treningi/plan_treningov.html` | besedilo povzetka (AC1, AC4), razdelek »Izpolnjevanje plana« s poudarjenim izbranim tednom (AC5) |
| `frontend/static/css/style.css` | razmik razdelka `.izpolnjevanje`, krepka vrstica `tr.izbran` |

**Ne spreminjam:** modelov in migracij, `urls.py`, `forms.py`, `dostop/pravice.py`, `settings.py`,
`requirements*.txt`, `package*.json`, workflowa, `deploy/`, ADR-jev, `docs/03-podatkovni-model.md`,
obstoječih testov (`test_plan.py`), JS.

## Preverjanje

Iz `backend`: `ruff check .`, `python manage.py test`, `coverage run manage.py test` + `coverage report`
(nove funkcije v `plan.py` 100 %); iz `frontend`: `npm run lint`, `npm test`.
Ročno: `/plan/` s planom in brez, starejši teden prek povezave v pregledu, vpogled trenerja.

## Odprta vprašanja (odgovorjeno, 2026-12-09)

1. **Besedilo povzetka za teden brez plana.** Samo »ni plana« ali »Ta teden ni plana.«?
   **Odgovor: samo »ni plana«** (enako kot v tabeli pregleda).
2. **Prikaz v vrstici pregleda.** »75 % (3 od 4)« ali samo »75 %«?
   **Odgovor: »75 % (3 od 4)«.**
3. **Označitev izbranega tedna v pregledu.** Ali naj bo vrstica tedna, ki je prikazan v planu, poudarjena?
   **Odgovor: da, samo krepko, brez JS.** Izvedba: `podatki_plana` doda vsakemu tednu `izbran`
   (`t.teden_od == teden_od`); vrstica dobi `class="izbran"` in `aria-current="true"`, v `style.css`
   `.izpolnjevanje tr.izbran { font-weight: 600; }`. Test: pri `?teden=` v pregledu ima natanko ta vrstica
   `aria-current`; teden izven pregleda (starejši od 8 tednov) → nobena vrstica ni označena.
4. **Teden čez novo leto.** Izpis »29. 12. – 4. 1. 2027« (enako kot glava tedna)?
   **Odgovor: da**, ostane tako.
5. **Presledek pred »%«.** Navaden ali nedeljiv?
   **Odgovor: navaden presledek** (»75 %«).
