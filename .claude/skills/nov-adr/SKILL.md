---
name: nov-adr
description: Zapiše novo arhitekturno odločitev (ADR) v docs/adr po predlogi projekta. Uporabi, ko plan uvede nov model ali aplikacijo, novo knjižnico, spremeni obstoječo odločitev ali izbere med več tehničnimi možnostmi.
---

# Nov ADR

1. Preberi `docs/adr/adr-template.md` in obstoječe ADR-je, da odločitev ni že zapisana.
2. Naslednja številka = največja v `docs/adr/` + 1, štirimestno (`0010`).
3. Ime datoteke: `docs/adr/NNNN-kratek-opis-z-vezaji.md` (slovensko, male črke, brez šumnikov).
4. Izpolni predlogo: `status: proposed` (uporabnik ga po pregledu spremeni v `accepted`),
   `date` današnji, kontekst v 2–3 stavkih, vsaj dve obravnavani možnosti, odločitev z
   utemeljitvijo, posledice (dobro in slabo).
5. Če nadomešča starejši ADR, dodaj vrstico »Nadomešča« in staremu ADR-ju spremeni status
   (to je sprememba obstoječega ADR-ja, zato vprašaj uporabnika).
6. Povezavo na ADR dodaj v `plan.md` funkcionalnosti, na katero se nanaša.
