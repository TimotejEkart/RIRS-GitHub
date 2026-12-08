# 001 – Tedenski plan treningov: naloge

Naloge po [`plan.md`](plan.md), po vrsti. Vsako sproti odkljukaj. Kjer piše **⏸**, se ustavi in počakaj na potrditev uporabnika.

## 0. Priprava

- [x] T0.1 `spec.md`
- [x] T0.2 `plan.md`
- [x] T0.3 ADR 0010 (`docs/adr/0010-povezava-plana-s-treningom-na-planiranem-treningu.md`, `status: proposed`)
- [x] T0.4 Odgovori na odprta vprašanja iz `plan.md` (status nazaj v *planiran*, povezava za trenerja, sidro) **⏸**

## 1. Modeli in migracija

- [x] T1.1 `treningi/models.py`: `Plan` (`sportnik`, `teden_od`, `UniqueConstraint` `en_plan_na_teden`, `__str__`)
- [x] T1.2 `treningi/models.py`: `PlaniraniTrening` (`plan`, `datum`, `naziv`, `status` s `Status`, `trening` OneToOne `SET_NULL`, `__str__`)
- [x] T1.3 `treningi/models.py`: `PlaniranaVaja` (`planirani_trening`, `vaja` PROTECT, `st_serij`, `st_ponovitev`, `__str__` »Počep 4 × 8«)
- [x] T1.4 `python manage.py makemigrations treningi` → pokaži migracijo `0004_…` **⏸**
- [x] T1.5 `python manage.py migrate`; pregled novih tabel prek MCP `postgres` (samo branje)
- [x] T1.6 `treningi/admin.py`: registracija treh modelov
- [x] T1.7 Testi `__str__` vseh treh modelov v `treningi/test_plan.py`

## 2. Pomožne funkcije (`treningi/plan.py`)

- [x] T2.1 Testi (SimpleTestCase) `test_s001_ac1_…` za `zacetek_tedna`: sreda / nedelja → ponedeljek, neveljaven niz, `None` → tekoči ponedeljek
- [x] T2.2 `zacetek_tedna(niz)`, `dnevi_tedna(teden_od)`, `povzetek_tedna(planirani)`
- [x] T2.3 Test `povzetek_tedna` (AC5)

## 3. Obrazci (`treningi/forms.py`)

- [x] T3.1 `PlaniraniTreningForm(teden_od=…)`: `datum` kot izbira 7 dni tedna, `naziv`
- [x] T3.2 `PlaniranaVajaForm` (`vaja`, `st_serij` 1–20, `st_ponovitev` 1–100) in `PlaniranaVajaFormSet` (`extra=6`, `min_num=1`, `validate_min=True`)
- [x] T3.3 `StatusPlaniranegaForm`: status samo OPRAVLJEN / IZPUSCEN, `trening` samo lastni treningi na `datum`, pri IZPUSCEN počisti `trening`

## 4. Pogledi in URL-ji (skill `nova-stran`)

- [x] T4.1 `podatki_plana(sportnik, teden_od)` v `treningi/views.py`
- [x] T4.2 `plan_treningov` (GET + POST dodajanje, PRG, `transaction.atomic`, `get_or_create` plana)
- [x] T4.3 `plan_sportnika` (`@require_GET`, preusmeritev za lastnika, `vidni_podatki` ključ `plani` → sicer 404)
- [x] T4.4 `oznaci_planirani_trening` (`@require_POST`, lastništvo, ob napaki ponoven prikaz)
- [x] T4.5 `izbrisi_planirani_trening` (`@require_POST`, samo status PLANIRAN in lasten)
- [x] T4.6 `treningi/urls.py`: `plan_treningov`, `plan_sportnika`, `oznaci_planirani_trening`, `izbrisi_planirani_trening`

## 5. Predloge in meni

- [x] T5.1 `frontend/templates/treningi/plan_treningov.html`: glava s tednom in povezavama, povzetek, 7 dni, »Prost dan«, kartice z vajami in statusom
- [x] T5.2 Obrazci v predlogi samo pri `lahko_ureja`: status, »Izbriši« (samo *planiran*), »Dodaj planiran trening« s tabelo vaj
- [x] T5.3 Povezava na zabeležen trening (`{% url 'treningi' %}#trening-<pk>`), pri trenerju samo besedilo
- [x] T5.4 `treningi/treningi.html`: `id="trening-{{ t.pk }}"` na kartici treninga
- [x] T5.5 `base.html`: `<li data-meni="plani">` »Plan« za »Treningi«
- [x] T5.6 `dostop/moji_sportniki.html`: povezava »Plan« pri dostopu TRENER
- [x] T5.7 `static/css/style.css`: slogi za teden, dneve, značke statusa

## 6. Backend testi (`treningi/test_plan.py`, skill `pisanje-testov`)

- [x] T6.1 Neprijavljen uporabnik → `/prijava/?next=/plan/`
- [x] T6.2 AC1: 7 dni, povezavi prejšnji / naslednji teden, neveljaven `?teden` → tekoči teden
- [x] T6.3 AC2: uspešen vnos (plan, trening, vaje v bazi, redirect); neveljavni vnosi s `subTest` (0 vaj, meje serij in ponovitev, neobstoječa vaja, datum izven tedna) → nič shranjeno; ista vaja dvakrat se shrani
- [x] T6.4 AC3: »Počep 4 × 8«, status, »Prost dan«
- [x] T6.5 AC4: privzeto *planiran*; *opravljen* s povezavo na lasten trening istega dne; trening drugega dne / uporabnika zavrnjen; *izpuščen* počisti povezavo; menjava *opravljen* ↔ *izpuščen* uspe, vrnitev v *planiran* zavrnjena; povezava v izpisu
- [x] T6.6 AC5: »Opravljeno 1 od 3«, drug teden se ne šteje
- [x] T6.7 AC6: brisanje *planiranega* uspe (s CASCADE vaj); *opravljen* / *izpuščen* → 404, ostane
- [x] T6.8 AC7: trener 200 brez obrazcev (`name="status"`, `/status/`, `/izbrisi/`, »Dodaj planiran trening«); svetovalec, brez dostopa, preklican → 404; lasten id → redirect; POST → 405
- [x] T6.9 AC8: tuj planirani trening — status in brisanje 404, baza nespremenjena; tujih planov ni na `/plan/`
- [x] T6.10 Preveri, da ključni testi padejo, če zakomentiraš ključno vrstico kode (nato vrni)

## 7. JavaScript

- [x] T7.1 `frontend/tests/plan.test.js`: skrite prazne vrstice, »+ Dodaj vajo«, izginotje gumba, skrivanje izbire treninga pri *izpuščen*
- [x] T7.2 `frontend/static/js/plan.js` in `<script>` v predlogi

## 8. Dokumentacija

- [x] T8.1 `docs/03-podatkovni-model.md`: smer povezave PlaniraniTrening → Trening, `datum` namesto `dan`, okrnjen `Plan`, sklic na ADR 0010
- [x] T8.2 ADR 0010: status `accepted` po pregledu uporabnika **⏸**

## 9. Preverjanje in PR

- [x] T9.1 `backend`: `ruff check .`
- [x] T9.2 `backend`: `python manage.py test`, `coverage run manage.py test` + `coverage report`
- [x] T9.3 `frontend`: `npm run lint`, `npm test`
- [x] T9.4 Ročni pregled z `runserver`: tedni, dodajanje, status, brisanje, vpogled trenerja
  (agent: strežnik teče, `/plan/` → prijava, `plan.js` in `style.css` 200; uporabnik ročno preveril dodajanje,
  status, povzetek, brisanje samo pri planiranem in premikanje med tedni, npr. `?teden=2026-12-07`)
- [x] T9.5 Commiti `feat:` / `test:` / `docs:` v slovenščini; `git push` in PR samo po potrditvi **⏸** (PR #9 odprl uporabnik)
- [x] T9.6 CI na PR-ju zelen
