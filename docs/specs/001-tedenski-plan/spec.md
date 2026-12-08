# 001 – Tedenski plan treningov

Specifikacija funkcionalnosti. Je manjši del zgodbe US-06 iz `docs/05-uporabniske-zgodbe.md`:
športnik si sam pripravi tedenski plan in spremlja, koliko ga je izpolnil. Trenerjevi predlogi
in različice plana niso del te specifikacije.

## Uporabniška zgodba

Kot športnik želim za izbrani teden pripraviti plan treningov po dnevih in planirane treninge
označiti kot opravljene ali izpuščene, da vidim, koliko plana sem izpolnil.

## V obsegu

- nova stran **Plan** v glavnem meniju,
- planirani treningi z vajami (število serij in ponovitev) za dneve izbranega tedna,
- status planiranega treninga in povezava z zabeleženim treningom,
- povzetek tedna,
- vpogled trenerja z aktivnim dostopom (samo branje).

## Izven obsega

- trener športniku ne predlaga plana in ga ne ureja,
- ni različic plana in primerjave predloga s prilagoditvijo,
- ni teže pri planiranih vajah (teža se beleži pri dejanskem treningu),
- ni ponavljajočih se planov (kopiranje tedna).

## Sprejemni kriteriji

**AC1 – Izbira tedna.** Stran `/plan/` prijavljenemu uporabniku prikaže tekoči teden
(ponedeljek–nedelja) s sedmimi dnevi. S povezavama »prejšnji teden« in »naslednji teden« se
premika med tedni. Neveljaven teden v naslovu se prikaže kot tekoči teden.

**AC2 – Dodajanje planiranega treninga.** Športnik za dan izbranega tedna doda planiran
trening z vsaj eno vajo. Pri vsaki vaji vpiše število serij (1–20) in ponovitev (1–100).
Vaje izbira samo s seznama vaj v aplikaciji. Neveljaven vnos se ne shrani in obrazec pokaže
napako.

**AC3 – Prikaz po dnevih.** Vsak dan prikaže svoje planirane treninge in pri vsakem vaje v obliki
»Počep 4 × 8« ter status. Dan brez plana je prikazan kot prost dan.

**AC4 – Status.** Nov planiran trening ima status *planiran*. Športnik ga lahko označi kot
*opravljen* ali *izpuščen*. Pri *opravljen* ga lahko poveže s treningom, ki ga je ta dan že
zabeležil na strani Treningi (izbira samo med svojimi treningi tistega dne). Povezan trening je
prikazan s povezavo na seznam treningov.

**AC5 – Povzetek tedna.** Nad dnevi je povzetek »Opravljeno X od Y«, kjer je Y število vseh
planiranih treningov v tednu in X število opravljenih.

**AC6 – Brisanje.** Planiran trening s statusom *planiran* lahko športnik izbriše. Opravljenega
ali izpuščenega ne more izbrisati.

**AC7 – Vpogled trenerja.** Trener z aktivnim dostopom vidi plan športnika na `/plan/<id športnika>/`
samo za branje (brez obrazcev in gumbov). Prehranski svetovalec, uporabnik brez dostopa ali s
preklicanim dostopom dobi 404. Športnik, ki odpre svoj `/plan/<svoj id>/`, je preusmerjen na `/plan/`.

**AC8 – Lastništvo.** Športnik ne more videti, spremeniti ali izbrisati planiranega treninga
drugega uporabnika (404).

## Pravila in robni primeri

- Teden se vedno začne v ponedeljek; datum iz naslova se zaokroži na ponedeljek tistega tedna.
- Planiran trening mora imeti datum znotraj prikazanega tedna.
- Ista vaja se v istem planiranem treningu lahko ponovi (npr. dve skupini serij).
- Vidnost za trenerja določa obstoječi ključ `plani` v `dostop/pravice.py`.

## Zahteve za izvedbo

- Konvencije iz `AGENTS.md` (slovenska imena, funkcijski pogledi, `{% url %}`, predloga deduje `base.html`).
- Nova stran po skillu `nova-stran`, testi po skillu `pisanje-testov`; vsak AC ima vsaj en test
  (`test_s001_acN_...`).
- Nova migracija samo za nove modele; obstoječih modelov in migracij ne spreminjaj.
- `ruff check .`, `python manage.py test`, `npm run lint` in `npm test` morajo biti uspešni;
  CI na PR-ju zelen.
