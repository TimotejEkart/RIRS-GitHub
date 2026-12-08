---
name: pisanje-testov
description: Piše backend (Django TestCase) in frontend (Vitest + jsdom) teste po konvencijah projekta. Uporabi, ko dodajaš ali spreminjaš funkcionalnost, popravljaš napako ali ko naloga zahteva teste ali pokritost.
---

# Pisanje testov

Vsaka sprememba vedenja dobi test. Test mora pasti, če je koda pokvarjena: ne testiraj samo,
da stran vrne 200.

## Backend (Django)

- **Kje:** `backend/<aplikacija>/tests.py` za obstoječe zgodbe, nova datoteka
  `backend/<aplikacija>/test_<tema>.py` za novo funkcionalnost. Datoteke `test_*.py` se v CI
  build paket ne vključijo.
- **Osnova:** `django.test.TestCase`; za čiste funkcije brez baze `SimpleTestCase`.
- **Uporabnik:** pomožna funkcija na vrhu datoteke:
  ```python
  def uporabnik(ime):
      return Uporabnik.objects.create_user(ime, f"{ime}@primer.si", "Geslo-12345", ime=ime.capitalize())
  ```
  Prijava v testu: `self.client.force_login(ana)`.
- **Vaje in mišice:** razred z `fixtures = ["zacetni_podatki"]`, vaje po imenu (`Vaja.objects.get(ime="Počep")`).
- **Dostop strokovnjaka:** `Dostop.objects.create(sportnik=ana, strokovnjak=tomaz, vrsta="TRENER", status="AKTIVEN")`.
- **Imena testov:** slovensko, opisno, kaj se zgodi: `test_tujega_plana_ni_mogoce_odpreti`.
  Ko test pokriva sprejemni kriterij zgodbe, ime začni z `test_usNN_acN_` (npr. `test_us06_ac2_prilagoditev_ustvari_novo_razlicico`).
  Če `docs/specs/NNN-*/spec.md` določa drugačno poimenovanje (npr. `test_s001_acN_`), ima spec prednost pred tem primerom.
- **Kaj vedno pokriti pri novi strani:**
  1. neprijavljen uporabnik → `assertRedirects(..., "/prijava/?next=<url>")`,
  2. uspešen vnos → objekt v bazi z ustreznimi polji + preusmeritev,
  3. neveljaven vnos → nič se ne shrani,
  4. tuj uporabnik ali brez dostopa → 404,
  5. robni primeri iz sprejemnih kriterijev.
- Za več podobnih primerov v enem testu uporabi `with self.subTest(...)`.

## Frontend (Vitest)

- **Kje:** `frontend/tests/<ime>.test.js`, okolje jsdom (`vitest.config.js`).
- Skripte v `static/js` so navadne (ne ES moduli) in se izvedejo ob uvozu. Vzorec:
  ```js
  import { beforeEach, describe, expect, it, vi } from "vitest";

  async function zazeni() {
    vi.resetModules();
    await import("../static/js/treningi.js");
  }

  beforeEach(() => (document.body.innerHTML = ""));

  it("pokaže tri vrstice", async () => {
    document.body.innerHTML = `...minimalen HTML, kot ga izriše predloga...`;
    await zazeni();
    expect(document.querySelectorAll("tr:not([hidden])").length).toBe(3);
  });
  ```
- HTML v testu naj posnema izpis predloge (iste `id` in razrede).

## Zagon

| Kaj | Ukaz | Mapa |
|---|---|---|
| en modul | `python manage.py test treningi.test_plan` | `backend` |
| vsi + pokritost | `coverage run manage.py test` in `coverage report` | `backend` |
| frontend | `npm test` ali `npm run test:coverage` | `frontend` |

Preden končaš, preveri, da novi test pade, če zakomentiraš ključno vrstico kode, nato jo vrni.
