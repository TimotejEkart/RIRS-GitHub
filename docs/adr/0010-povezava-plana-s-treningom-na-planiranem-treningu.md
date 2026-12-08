---
status: accepted
date: 2026-12-08
---

# Povezava z zabeleženim treningom je na planiranem treningu

## Kontekst in problem

Opravljen planirani trening se poveže s treningom, ki ga je športnik zabeležil na strani Treningi (spec 001, AC4). Podatkovni model (`docs/03`) predvideva polje `planirani_trening_id` na modelu `Trening`, spec 001 pa prepoveduje spreminjanje obstoječih modelov in migracij. Odločiti je bilo treba, na kateri strani povezave je tuji ključ.

## Obravnavane možnosti

* Tuji ključ `planirani_trening` na obstoječem modelu `Trening` (kot v `docs/03`)
* `OneToOneField` `trening` na novem modelu `PlaniraniTrening`
* Vmesna tabela `PovezavaPlana` (planirani trening, trening)

## Odločitev

Izbrana možnost: »`OneToOneField` `trening` na novem modelu `PlaniraniTrening`« (`null=True`, `on_delete=SET_NULL`, `related_name="planirani_trening"`), ker ne spremeni obstoječega modela `Trening` in njegove tabele, `OneToOne` pa v bazi zagotovi, da je en zabeležen trening povezan z največ enim planiranim. Vmesna tabela bi za razmerje 1 : 0..1 dodala tabelo in poizvedbe brez koristi.

V istem koraku je `Plan` uveden okrnjeno (samo `sportnik` in `teden_od`) z omejitvijo `en_plan_na_teden` (en plan na športnika na teden). Polja za različice (`avtor`, `izvorni_plan`, `status`) iz `docs/03` niso del spec-a 001.

### Posledice

* Dobro, ker obstoječa tabela treningov, njeni testi in strani Treningi ostanejo nespremenjeni.
* Dobro, ker je z `trening.planirani_trening` povezava dosegljiva tudi s strani treninga, tako kot bi bila pri tujem ključu na `Trening`.
* Dobro, ker izbris zabeleženega treninga odstrani samo povezavo, planirani trening z vajami pa ostane.
* Slabo, ker se model razlikuje od `docs/03`; dokument je treba posodobiti (smer povezave, `datum` namesto `dan`).
* Slabo, ker bo nadgradnja z različicami plana (US-06, ADR 0005) morala z novo migracijo sprostiti omejitev `en_plan_na_teden` in dodati polja za različice.
