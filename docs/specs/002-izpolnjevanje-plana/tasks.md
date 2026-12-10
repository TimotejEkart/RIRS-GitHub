# 002 – Izpolnjevanje plana: naloge

Naloge po [`plan.md`](plan.md), po vrsti. Vsako sproti odkljukaj. Kjer piše **⏸**, se ustavi in počakaj na potrditev uporabnika.

## 0. Priprava

- [x] T0.1 `spec.md`
- [x] T0.2 `plan.md`
- [x] T0.3 Odgovori na odprta vprašanja iz `plan.md` (»ni plana«, »75 % (3 od 4)«, krepko izbran teden, novo leto, presledek) **⏸**

## 1. Pomožne funkcije (`treningi/plan.py`)

- [x] T1.1 Testi (SimpleTestCase) `test_s002_ac1_…` za `odstotek` (`subTest`): 3/4 → 75, 2/3 → 66, 1/3 → 33, 4/4 → 100, 0/2 → 0; `test_s002_ac4_…`: 0/0 → `None`
- [x] T1.2 `ST_TEDNOV_PREGLEDA = 8`, `odstotek(opravljeni, vsi)` (`opravljeni * 100 // vsi`, `None` pri `vsi == 0`)
- [x] T1.3 Testi (TestCase) `test_s002_ac5_…` za `izpolnjevanje_tednov`: 8 tednov od tekočega padajoče, plan 8 tednov nazaj in plan naslednji teden nista zajeta, `assertNumQueries(1)` pri več tednih s planom
- [x] T1.4 `izpolnjevanje_tednov(sportnik, do_tedna=None, st_tednov=…)`: ena poizvedba `values("plan__teden_od").annotate(Count …, Count(filter=Q(status=OPRAVLJEN)))`, tedni brez vrstic → `vsi = 0`, `odstotek = None`
- [x] T1.5 Testi `test_s002_ac2_…` (izpuščen in planiran v `vsi`, ne v `opravljeni`), `test_s002_ac3_…` (zabeležen trening brez povezave ne vpliva), `test_s002_ac4_…` (`Plan` brez planiranih treningov → `None`), tuj plan se ne šteje

## 2. Pogled (`treningi/views.py`)

- [x] T2.1 `podatki_plana`: ključa `odstotek` (izbrani teden) in `izpolnjevanje` (vezano na tekoči teden, ne na `?teden=`), vsakemu tednu `izbran = teden_od == izbrani teden`
- [x] T2.2 `plan_treningov`, `plan_sportnika` in `_stran_plana` ostanejo nespremenjeni (preveri)

## 3. Predloga in slogi

- [x] T3.1 `plan_treningov.html`: povzetek »Opravljeno X od Y (Z %)« oz. »ni plana« (AC1, AC4)
- [x] T3.2 `plan_treningov.html`: razdelek »Izpolnjevanje plana« za `div.teden` in pred »Dodaj planiran trening«, viden tudi trenerju; `table.tabela`, obdobje »7. 12. – 13. 12. 2026« s povezavo `{{ osnova }}?teden=…`, »75 % (3 od 4)« oz. »ni plana« (AC5)
- [x] T3.3 Vrstica izbranega tedna: `class="izbran" aria-current="true"`, brez JS
- [x] T3.4 `static/css/style.css`: razmik `.izpolnjevanje`, `.izpolnjevanje tr.izbran { font-weight: 600; }`

## 4. Backend testi strani (`treningi/test_izpolnjevanje.py`, skill `pisanje-testov`)

Uvoz `PlanTestCase`, `uporabnik`, `DANES`, `TEDEN`, `S` iz `treningi.test_plan`; testi, odvisni od tekočega tedna, mockajo `treningi.plan.timezone.localdate`.

- [x] T4.1 AC1: stran prikaže »Opravljeno 3 od 4 (75 %)« in »Opravljeno 2 od 3 (66 %)«
- [x] T4.2 AC2: 1 opravljen, 1 izpuščen, 1 planiran → »Opravljeno 1 od 3 (33 %)«, enako v prvi vrstici pregleda
- [x] T4.3 AC3: zabeležen trening brez povezave v tednu s planom → odstotek nespremenjen; v tednu brez plana → »ni plana«
- [x] T4.4 AC4: teden brez plana → »ni plana«, brez »0 %« in »Opravljeno 0 od 0«; `Plan` brez planiranih treningov → »ni plana« (povzetek in pregled)
- [x] T4.5 AC5: naslov »Izpolnjevanje plana«; povezava `href="/plan/?teden=2026-10-19"` in obdobje »19. 10. – 25. 10. 2026«; vrstica »75 % (3 od 4)«; pregled enak pri `?teden=` v preteklosti; `aria-current="true"` natanko na izbranem tednu, pri tednu izven pregleda na nobenem; število poizvedb strani se ne poveča z več tedni s planom
- [x] T4.6 AC6: trener z aktivnim dostopom: enak `odstotek` in `izpolnjevanje` kot lastnik, povezave pregleda na `/plan/<id>/?teden=…`; svetovalec, brez dostopa, preklican → 404 (`subTest`)
- [x] T4.7 Obstoječi testi v `test_plan.py` gredo skozi brez sprememb (če ne, ustavi se in vprašaj) **⏸**
- [x] T4.8 Preveri, da ključni testi padejo, če zakomentiraš ključno vrstico kode (npr. `filter=Q(...)`, `// vsi`, pogoj `{% if vsi %}`; nato vrni)

## 5. Preverjanje in PR

- [x] T5.1 `backend`: `ruff check .`
- [x] T5.2 `backend`: `python manage.py test`, `coverage run manage.py test` + `coverage report` (nove funkcije v `plan.py` 100 %)
- [x] T5.3 `frontend`: `npm run lint`, `npm test`
- [ ] T5.4 Ročni pregled z `runserver`: `/plan/` s planom in brez, povezava na starejši teden iz pregleda, krepko označen izbrani teden, vpogled trenerja
  (agent: strežnik teče, `/plan/` in `/plan/<id>/` → prijava, `style.css` 200 z `.izpolnjevanje`; vizualni pregled po prijavi čaka na uporabnika)
- [x] T5.5 Commiti `feat:` / `test:` / `docs:` v slovenščini — pred commitom pokaži spremembe in počakaj na potrditev **⏸**
- [ ] T5.6 `git push` in PR samo po potrditvi **⏸**
- [ ] T5.7 CI na PR-ju zelen
