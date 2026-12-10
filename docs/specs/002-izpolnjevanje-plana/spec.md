# 002 – Izpolnjevanje plana

Specifikacija funkcionalnosti. Pokriva zgodbo US-09 iz `docs/05-uporabniske-zgodbe.md` in se
nadgrajuje na tedenski plan iz `docs/specs/001-tedenski-plan/`: športnik vidi, kolikšen del
planiranih treningov je opravil v vsakem tednu.

## Uporabniška zgodba

Kot športnik želim videti, kolikšen del planiranih treningov sem opravil v vsakem tednu, da vem,
kako dosledno sledim planu.

## V obsegu

- odstotek izpolnjenosti v povzetku izbranega tedna na strani **Plan**,
- pregled izpolnjenosti za zadnjih 8 tednov na strani **Plan**,
- enak prikaz za trenerja z aktivnim dostopom.

## Izven obsega

- ni novih modelov in migracij (vse se izračuna iz obstoječih planiranih treningov),
- ni grafov in izvoza,
- ni nastavljivega števila tednov v pregledu.

## Sprejemni kriteriji

**AC1 – Odstotek tedna.** Povzetek izbranega tedna na `/plan/` se glasi »Opravljeno X od Y (Z %)«,
kjer je Z = X / Y × 100, zaokroženo navzdol na celo število (3 od 4 = 75 %, 2 od 3 = 66 %).

**AC2 – Neopravljeni.** Planirani treningi s statusom *izpuščen* ali *planiran* štejejo v Y,
v X pa ne.

**AC3 – Treningi brez plana.** Zabeležen trening, ki ni povezan s planiranim treningom, ne vpliva
na odstotek (ne šteje ne v X ne v Y).

**AC4 – Teden brez plana.** Teden brez planiranih treningov je prikazan z oznako »ni plana«,
ne z »0 %« ali »Opravljeno 0 od 0«. To velja za povzetek izbranega tedna in za pregled (AC5).

**AC5 – Pregled zadnjih 8 tednov.** Pod planom je razdelek »Izpolnjevanje plana« s tabelo zadnjih
8 tednov do vključno tekočega, od najnovejšega proti starejšim. Vsaka vrstica ima obdobje tedna
(npr. »7. 12. – 13. 12. 2026«) s povezavo na ta teden v planu in odstotek ali »ni plana«.

**AC6 – Vpogled trenerja.** Trener z aktivnim dostopom na `/plan/<id športnika>/` vidi enak
odstotek in enak pregled za športnika. Pravila dostopa ostanejo kot v specifikaciji 001
(prehranski svetovalec, uporabnik brez dostopa ali s preklicanim dostopom dobi 404).

## Pravila in robni primeri

- Tedni se začnejo v ponedeljek, kot v specifikaciji 001 (`zacetek_tedna`).
- Pregled je vedno vezan na tekoči teden, ne na teden, ki je izbran v planu.
- Teden, ki ima `Plan`, a nima nobenega planiranega treninga (npr. vsi izbrisani), je »ni plana«.
- Pregled ne sme izvajati ločene poizvedbe za vsak teden (največ nekaj poizvedb za vseh 8 tednov).

## Zahteve za izvedbo

- Konvencije iz `AGENTS.md`; izračun v `backend/treningi/plan.py` ob obstoječem `povzetek_tedna`.
- Testi po skillu `pisanje-testov`; vsak AC ima vsaj en test (`test_s002_acN_...`).
- Obstoječi testi iz 001 se lahko spremenijo samo, če se spremeni besedilo povzetka (AC1, AC4),
  in to mora biti v planu izrecno navedeno.
- `ruff check .`, `python manage.py test`, `npm run lint` in `npm test` morajo biti uspešni;
  CI na PR-ju zelen.
