# 001 – Tedenski plan treningov: tehnični načrt

Načrt izvedbe za [`spec.md`](spec.md). Naslednji korak je `tasks.md`.

## Povzetek odločitev

| Odločitev | Izbira | Zakaj |
|---|---|---|
| Aplikacija | obstoječa `treningi` | `Vaja` in `Trening` sta tam; nova aplikacija bi zahtevala spremembo `settings.py` (`INSTALLED_APPS`). |
| Modeli | `Plan`, `PlaniraniTrening`, `PlaniranaVaja` po `docs/03`, okrnjeni na obseg spec-a | kasnejša nadgradnja US-06 (različice, trenerjev predlog) samo doda polja z novo migracijo. |
| Povezava z dejanskim treningom | `PlaniraniTrening.trening` (OneToOne, lahko prazno) | `docs/03` predvideva `Trening.planirani_trening_id`, a spec prepoveduje spreminjanje obstoječih modelov. Nova ADR 0010. |
| Dan treninga | `datum` (DateField) namesto `dan` (niz) | spec govori o datumu znotraj tedna; z datumom je enostavno iskanje treningov istega dne. |
| Izbira tedna | parameter `?teden=LLLL-MM-DD` | `/plan/` ostane brez dodatnih poti; neveljavna vrednost → tekoči teden (AC1). |
| Pogledi | funkcijski, po vzoru `prehrana` / `prehrana_sportnika` | skupna pomožna funkcija `podatki_plana(sportnik, teden_od)` za oba pogleda. |

## Modeli (`backend/treningi/models.py`, dodano na konec)

Obstoječi modeli (`Vaja`, `Trening`, `Serija` …) ostanejo nespremenjeni.

```
Plan
  sportnik     FK Uporabnik, CASCADE, related_name="plani"
  teden_od     DateField                       # vedno ponedeljek
  Meta: UniqueConstraint(sportnik, teden_od, name="en_plan_na_teden"), ordering ["-teden_od"]
  __str__: "plan od 7. 12. 2026"

PlaniraniTrening
  plan         FK Plan, CASCADE, related_name="treningi"
  datum        DateField                       # znotraj tedna plana
  naziv        CharField(max_length=50, blank=True)   # npr. »noge«, neobvezno
  status       CharField(choices=Status, default=PLANIRAN)
               Status(TextChoices): PLANIRAN "planiran", OPRAVLJEN "opravljen", IZPUSCEN "izpuščen"
  trening      OneToOneField(Trening, null=True, blank=True, SET_NULL, related_name="planirani_trening")
  Meta: ordering ["datum", "id"]
  __str__: "plan. trening 8. 12. 2026 – noge"

PlaniranaVaja
  planirani_trening  FK PlaniraniTrening, CASCADE, related_name="vaje"
  vaja               FK Vaja, PROTECT
  st_serij           PositiveSmallIntegerField     # 1–20, preverja obrazec
  st_ponovitev       PositiveSmallIntegerField     # 1–100, preverja obrazec
  Meta: ordering ["id"]                            # ista vaja se lahko ponovi, ni unique
  __str__: "Počep 4 × 8"                           # oblika iz AC3, uporabi jo tudi predloga
```

Opombe:

- `Plan` nima polj `avtor`, `izvorni_plan`, `status` iz `docs/03`: so del različic (izven obsega).
  Omejitev `en_plan_na_teden` bo nadgradnja z različicami morala sprostiti (zapisano v ADR).
- `Plan` se ustvari ob prvem dodanem planiranem treningu tedna (`get_or_create`); prazen plan
  po brisanju ostane (ne moti prikaza).
- `OneToOneField` zagotovi, da je en zabeležen trening povezan z največ enim planiranim.
- Če športnik zabeleženi trening izbriše, `SET_NULL` povezavo odstrani, status ostane *opravljen*.
- Migracija: `python manage.py makemigrations treningi` → `treningi/migrations/0004_plan…py`
  (pokažem jo pred nadaljevanjem; obstoječih migracij ne spreminjam).
- Registracija vseh treh modelov v `treningi/admin.py` (po vzoru obstoječih).

## Pomožne funkcije (`backend/treningi/plan.py`, nova datoteka)

Po vzoru `zemljevid.py`, čiste funkcije, ki jih testira `SimpleTestCase`:

- `zacetek_tedna(niz)` – `date.fromisoformat(niz)` zaokroženo na ponedeljek; `None`, prazen ali
  neveljaven niz → ponedeljek tekočega tedna (`timezone.localdate()`).
- `dnevi_tedna(teden_od)` – seznam 7 datumov pon–ned.
- `povzetek_tedna(planirani)` – `(opravljeni, vsi)` za AC5.

## Obrazci (`backend/treningi/forms.py`)

| Obrazec | Polja | Preverjanje |
|---|---|---|
| `PlaniraniTreningForm(ModelForm, teden_od=…)` | `datum`, `naziv` | `datum` je `TypedChoiceField` s 7 dnevi prikazanega tedna (oznake »pon 7. 12.«) → datum izven tedna ni mogoč (pravilo iz spec-a). |
| `PlaniranaVajaForm(Form)` | `vaja` (`ModelChoiceField`, `Vaja.objects.all()`), `st_serij` (1–20), `st_ponovitev` (1–100) | `min_value` / `max_value` v obrazcu (AC2); vaja samo s seznama. |
| `PlaniranaVajaFormSet` | `formset_factory(PlaniranaVajaForm, extra=6, min_num=1, validate_min=True)` | prazne vrstice se ne shranijo, vsaj ena vaja obvezna (AC2). |
| `StatusPlaniranegaForm(ModelForm)` | `status`, `trening` | `status` samo OPRAVLJEN / IZPUSCEN; `trening.queryset` = treningi lastnika z `zacetek__date == planirani.datum` (AC4); pri IZPUSCEN se `trening` počisti; trening, ki je že povezan z drugim planiranim, ni na izbiro (unikatnost v bazi ostane kot varovalka). |

## URL-ji (`backend/treningi/urls.py`)

| Pot | Pogled | `name` | Metoda |
|---|---|---|---|
| `plan/` | `plan_treningov` | `plan_treningov` | GET (prikaz), POST (dodaj planiran trening) |
| `plan/<int:sportnik_id>/` | `plan_sportnika` | `plan_sportnika` | GET, samo branje (AC7) |
| `plan/trening/<int:pk>/status/` | `oznaci_planirani_trening` | `oznaci_planirani_trening` | POST |
| `plan/trening/<int:pk>/izbrisi/` | `izbrisi_planirani_trening` | `izbrisi_planirani_trening` | POST |

Teden se prenaša s `?teden=`; povezave v predlogi: `{% url 'plan_treningov' %}?teden={{ prejsnji|date:'Y-m-d' }}`.
POST akcije po uspehu preusmerijo na `plan_treningov?teden=<ponedeljek tedna planiranega treninga>`.

## Pogledi (`backend/treningi/views.py`)

- `podatki_plana(sportnik, teden_od)` – kontekst: `teden_od`, `teden_do`, `prejsnji`, `naslednji`,
  `dnevi` (seznam `{datum, planirani}` za 7 dni, `prefetch_related("vaje__vaja")`, `select_related("trening")`),
  `opravljeni`, `vsi`.
- `plan_treningov(request)` – `@login_required`. Teden iz `zacetek_tedna(request.GET.get("teden"))`.
  POST: `PlaniraniTreningForm` + `PlaniranaVajaFormSet`; ob uspehu v `transaction.atomic()`
  `Plan.objects.get_or_create(sportnik=request.user, teden_od=…)`, nato planirani trening in vaje
  → redirect (PRG). Ob napaki ponoven prikaz z napakami, nič se ne shrani. Kontekst še `lahko_ureja=True`
  in za vsak planirani trening s statusom PLANIRAN / OPRAVLJEN svoj `StatusPlaniranegaForm`.
- `plan_sportnika(request, sportnik_id)` – `@login_required`, `@require_GET`.
  `sportnik == request.user` → redirect na `plan_treningov` (ohrani `?teden`);
  `"plani" not in vidni_podatki(request.user, sportnik)` → `Http404`. Prikaz z `lahko_ureja=False`, brez obrazcev.
- `oznaci_planirani_trening(request, pk)` – `@login_required`, `@require_POST`.
  `get_object_or_404(PlaniraniTrening, pk=pk, plan__sportnik=request.user)` (AC8). Veljaven obrazec → shrani,
  redirect. Neveljaven → ponovno izriše stran tedna z napako pri tem treningu (status 200).
- `izbrisi_planirani_trening(request, pk)` – `@login_required`, `@require_POST`.
  `get_object_or_404(..., plan__sportnik=request.user, status=PLANIRAN)` → opravljenega / izpuščenega
  ali tujega ni mogoče izbrisati (404, AC6, AC8); `PlaniranaVaja` se izbrišejo s CASCADE.

## Predloge

- **Nova** `frontend/templates/treningi/plan_treningov.html` (deduje `base.html`):
  - `naslov` »Plan treningov« (pri trenerju »Plan – {{ sportnik.ime }}«), `meni` = `plani`
    (pri trenerju `sportniki`; CSS za `plani` v `style.css` že obstaja),
  - glava: razpon tedna, povezavi »← prejšnji teden« / »naslednji teden →«,
  - povzetek »Opravljeno X od Y« (AC5),
  - 7 razdelkov `section.dan`: datum, kartice planiranih treningov (naziv, vaje kot `{{ v }}` →
    »Počep 4 × 8«, značka statusa); prazen dan → »Prost dan« (AC3),
  - pri opravljenem s povezanim treningom: lastnik dobi povezavo `{% url 'treningi' %}#trening-<pk>`,
    trener vidi samo besedilo (datum, trajanje),
  - `{% if lahko_ureja %}`: obrazec za status (izbira statusa + izbira treninga tistega dne),
    gumb »Izbriši« samo pri statusu *planiran*, spodaj obrazec »Dodaj planiran trening«
    (dan, naziv, tabela vaj iz formseta po vzoru `treningi.html`, gumb »+ Dodaj vajo«).
- Za obrazec uporabim obstoječi `_polje.html`.

## JavaScript

- **Nova** `frontend/static/js/plan.js` – kot `treningi.js`: skrije prazne vrstice vaj (vidne izpolnjene + ena
  prazna, najmanj 2) in jih odkriva z »+ Dodaj vajo«. Skrije izbiro treninga, ko je izbran status *izpuščen*.
  Brez JS stran deluje (vse vrstice vidne).

## Testi

Imena po spec-u: `test_s001_acN_…` (spec ima prednost pred primerom `test_usNN_` iz skilla `pisanje-testov`).

**Nova** `backend/treningi/test_plan.py` (`fixtures = ["zacetni_podatki"]`, pomožna `uporabnik(ime)`):

| AC | Testi |
|---|---|
| splošno | neprijavljen uporabnik na `/plan/` → preusmeritev na `/prijava/?next=/plan/` |
| AC1 | `zacetek_tedna` (SimpleTestCase): sreda → ponedeljek, nedelja → ponedeljek, `"abc"` / `"2026-13-40"` / `None` → tekoči ponedeljek; stran prikaže 7 dni in pravilni povezavi prejšnji / naslednji teden |
| AC2 | uspešen vnos → `Plan`, `PlaniraniTrening` in `PlaniranaVaja` v bazi, redirect; neveljavno (0 vaj, `st_serij` 0 in 21, `st_ponovitev` 0 in 101, neobstoječa vaja, datum izven tedna) → nič shranjeno, napaka v obrazcu (`subTest`); ista vaja dvakrat v istem treningu se shrani |
| AC3 | prikaz »Počep 4 × 8« in statusa; dan brez plana prikaže »Prost dan« |
| AC4 | nov trening ima status *planiran*; označitev *opravljen* s povezavo na lasten trening istega dne; trening drugega dne ali drugega uporabnika se ne sprejme; *izpuščen* počisti povezavo; povezava na seznam treningov v izpisu |
| AC5 | 3 planirani, 1 opravljen, 1 izpuščen → »Opravljeno 1 od 3«; trening iz drugega tedna se ne šteje |
| AC6 | brisanje *planiranega* uspe (tudi vaje izginejo); *opravljenega* in *izpuščenega* ne (404, ostane v bazi) |
| AC7 | trener z aktivnim dostopom vidi plan (200) in v odgovoru ni obrazcev za dodajanje / status / brisanje; svetovalec, brez dostopa in preklican dostop → 404; lasten `/plan/<svoj id>/` → redirect na `/plan/`; POST na `/plan/<id>/` → 405 |
| AC8 | tuj planirani trening: status in brisanje → 404, v bazi nespremenjen; tujih planov ni na `/plan/` |
| model | `__str__` vseh treh modelov |

Opomba pri AC7: `base.html` vedno vsebuje POST obrazec za odjavo, zato test preverja odsotnost
konkretnih elementov (`name="status"`, URL-jev `/status/` in `/izbrisi/`, gumba »Dodaj planiran trening«).

**Nova** `frontend/tests/plan.test.js` (Vitest, jsdom): skrite prazne vrstice vaj, »+ Dodaj vajo« odkrije
naslednjo, gumb izgine, ko ni več skritih vrstic; skrivanje izbire treninga pri *izpuščen*.

## Datoteke

**Nove**

| Datoteka | Vsebina |
|---|---|
| `backend/treningi/plan.py` | pomožne funkcije za teden in povzetek |
| `backend/treningi/migrations/0004_…py` | ustvari `makemigrations` (pokažem pred nadaljevanjem) |
| `backend/treningi/test_plan.py` | backend testi |
| `frontend/templates/treningi/plan_treningov.html` | predloga |
| `frontend/static/js/plan.js` | odkrivanje vrstic vaj, skrivanje izbire treninga |
| `frontend/tests/plan.test.js` | frontend testi |
| `docs/adr/0010-povezava-plana-s-treningom-na-planiranem-treningu.md` | ADR (skill `nov-adr`, `status: proposed`) |
| `docs/specs/001-tedenski-plan/tasks.md` | naslednji korak |

**Spremenjene**

| Datoteka | Sprememba |
|---|---|
| `backend/treningi/models.py` | trije novi modeli na koncu; obstoječi nespremenjeni |
| `backend/treningi/forms.py` | štirje novi obrazci / formset |
| `backend/treningi/views.py` | `podatki_plana` in štirje pogledi |
| `backend/treningi/urls.py` | štiri poti |
| `backend/treningi/admin.py` | registracija novih modelov |
| `frontend/templates/base.html` | `<li data-meni="plani">` »Plan« za »Treningi« |
| `frontend/templates/dostop/moji_sportniki.html` | pri dostopu TRENER povezava »Plan« (`plan_sportnika`) |
| `frontend/templates/treningi/treningi.html` | `id="trening-{{ t.pk }}"` na kartici treninga (cilj povezave iz plana) |
| `frontend/static/css/style.css` | slogi za teden, dneve in značke statusa |
| `docs/03-podatkovni-model.md` | smer povezave PlaniraniTrening → Trening, `datum` namesto `dan`, sklic na ADR 0010 |

**Ne spreminjam:** obstoječih migracij, `settings.py`, `dostop/pravice.py` (ključ `plani` že obstaja),
`requirements*.txt`, `package*.json`, workflowa, `deploy/`, obstoječih ADR-jev in testov.

## ADR

- [ADR 0010 – Povezava s treningom na planiranem treningu](../../adr/0010-povezava-plana-s-treningom-na-planiranem-treningu.md)
  (`status: accepted`): `PlaniraniTrening.trening` namesto `Trening.planirani_trening`; možnosti: FK na `Trening`
  (sprememba obstoječega modela) / OneToOne na `PlaniraniTrening` / vmesna tabela. Zapiše tudi začasno omejitev
  en plan na teden.

## Preverjanje

Iz `backend`: `ruff check .`, `python manage.py test`, `coverage run manage.py test` + `coverage report`;
iz `frontend`: `npm run lint`, `npm test`. Po migraciji pregled tabel prek MCP `postgres` (samo branje).
Ročno: `/plan/`, prejšnji / naslednji teden, dodajanje, status, brisanje, vpogled trenerja.

## Odprta vprašanja (odgovorjeno, 2026-12-08)

1. Ali se lahko *opravljen* / *izpuščen* trening vrne v *planiran*?
   **Odgovor: ne.** Dovoljena je samo menjava med *opravljen* in *izpuščen* (popravek napake).
2. Trener nima strani s seznamom športnikovih treningov. Kaj vidi pri povezanem treningu?
   **Odgovor: samo besedilo** (datum, trajanje), brez povezave.
3. Sidro `#trening-<pk>` na strani Treningi ne pokaže treninga, ki ga skrije »Naloži starejše …«.
   **Odgovor: sprejemljivo**, ostane tako.
