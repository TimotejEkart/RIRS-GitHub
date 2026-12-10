from datetime import timedelta

from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST

from dostop.pravice import vidni_podatki
from uporabniki.models import Uporabnik

from .forms import (
    ObdobjeForm,
    PlaniranaVajaFormSet,
    PlaniraniTreningForm,
    SerijaFormSet,
    StatusPlaniranegaForm,
    TreningForm,
)
from .models import Plan, PlaniranaVaja, PlaniraniTrening, Serija, Trening
from .plan import dnevi_tedna, izpolnjevanje_tednov, odstotek, povzetek_tedna, zacetek_tedna
from .zemljevid import obremenitev_misic


@login_required
def treningi(request, kopiraj=None):
    """Vnos novega treninga z vajami in serijami ter seznam preteklih treningov.

    Pri »Kopiraj trening« (kopiraj = id treninga) je obrazec izpolnjen s podatki tega treninga.
    """
    trening_zacetno, serije_zacetno = None, None
    if kopiraj is not None:
        vzor = get_object_or_404(Trening, pk=kopiraj, uporabnik=request.user)
        trening_zacetno = {"trajanje_min": vzor.trajanje_min, "porabljene_kcal": vzor.porabljene_kcal}
        serije_zacetno = [
            {"vaja": s.vaja_id, "ponovitve": s.ponovitve, "teza_kg": s.teza_kg} for s in vzor.serije.all()
        ]
    trening_form = TreningForm(request.POST or None, initial=trening_zacetno)
    serije_formset = SerijaFormSet(request.POST or None, prefix="serije", initial=serije_zacetno)
    if request.method == "POST" and trening_form.is_valid() and serije_formset.is_valid():
        with transaction.atomic():
            trening = trening_form.save(commit=False)
            trening.uporabnik = request.user
            trening.save()
            vrstice = [f.cleaned_data for f in serije_formset if f.cleaned_data and not f.cleaned_data["DELETE"]]
            for st, v in enumerate(vrstice, start=1):
                Serija.objects.create(
                    trening=trening, zaporedna_st=st, vaja=v["vaja"], ponovitve=v["ponovitve"], teza_kg=v["teza_kg"]
                )
        return redirect("treningi")
    pretekli = request.user.treningi.order_by("-zacetek", "-id").prefetch_related("serije__vaja")
    return render(
        request,
        "treningi/treningi.html",
        {"trening_form": trening_form, "serije_formset": serije_formset, "pretekli": pretekli},
    )


@login_required
def zemljevid_misic(request, sportnik_id=None):
    """Zemljevid obremenitve mišic za zadnjih 7 dni (privzeto), zadnjih 30 dni ali poljubno obdobje.

    Brez sportnik_id za lastne treninge; s sportnik_id za trenerja športnika (statistika treningov, US-05 AC4).
    """
    sportnik = request.user
    if sportnik_id is not None:
        sportnik = get_object_or_404(Uporabnik, pk=sportnik_id)
        if "treningi" not in vidni_podatki(request.user, sportnik):
            raise Http404
    danes = timezone.localdate()
    dni = 30 if request.GET.get("dni") == "30" else 7
    od, do = danes - timedelta(days=dni - 1), danes
    obdobje_form = ObdobjeForm(request.GET if "od" in request.GET else None)
    if obdobje_form.is_valid():
        od, do = obdobje_form.cleaned_data["od"], obdobje_form.cleaned_data["do"]
    obremenitev = obremenitev_misic(sportnik, od, do)
    # Stanje za knjižnico body-muscles: vsaka oznaka trenirane mišice dobi vrednost mišice.
    stanje = {
        oznaka: {"intensity": vrednost, "selected": False}
        for misica, vrednost in obremenitev.items()
        if vrednost > 0
        for oznaka in (o.strip() for o in misica.oznake.split(","))
        if oznaka
    }
    trenirane = sorted(
        ((m, v) for m, v in obremenitev.items() if v > 0), key=lambda mv: (-mv[1], mv[0].ime)
    )
    return render(
        request,
        "treningi/zemljevid_misic.html",
        {
            "sportnik": sportnik,
            "od": od,
            "do": do,
            "obdobje_form": obdobje_form,
            "stanje": stanje,
            "najbolj_obremenjene": trenirane[:5],
            "netrenirane": [m for m, v in obremenitev.items() if v == 0],
            "ni_treningov": not sportnik.treningi.filter(
                zacetek__date__gte=od, zacetek__date__lte=do
            ).exists(),
        },
    )


def podatki_plana(sportnik, teden_od):
    """Planirani treningi športnika po dnevih tedna, povzetek »Opravljeno X od Y (Z %)« (spec 001, 002)
    in pregled izpolnjevanja zadnjih tednov, vezan na tekoči teden (spec 002)."""
    planirani = list(
        PlaniraniTrening.objects.filter(plan__sportnik=sportnik, plan__teden_od=teden_od)
        .select_related("plan__sportnik", "trening")
        .prefetch_related("vaje__vaja")
    )
    opravljeni, vsi = povzetek_tedna(planirani)
    izpolnjevanje = izpolnjevanje_tednov(sportnik)
    for t in izpolnjevanje:
        t["izbran"] = t["teden_od"] == teden_od
    return {
        "sportnik": sportnik,
        "teden_od": teden_od,
        "teden_do": teden_od + timedelta(days=6),
        "prejsnji": teden_od - timedelta(days=7),
        "naslednji": teden_od + timedelta(days=7),
        "dnevi": [{"datum": d, "planirani": [p for p in planirani if p.datum == d]} for d in dnevi_tedna(teden_od)],
        "opravljeni": opravljeni,
        "vsi": vsi,
        "odstotek": odstotek(opravljeni, vsi),
        "izpolnjevanje": izpolnjevanje,
    }


def _na_teden(teden_od):
    return redirect(f"{reverse('plan_treningov')}?teden={teden_od.isoformat()}")


def _stran_plana(request, sportnik, teden_od, lahko_ureja, dodaj_form=None, vaje_formset=None, napacen_status=None):
    """Izriše plan tedna; lastnik dobi obrazce, trener samo branje. Neveljaven obrazec ostane z napakami."""
    kontekst = {**podatki_plana(sportnik, teden_od), "lahko_ureja": lahko_ureja}
    if lahko_ureja:
        for dan in kontekst["dnevi"]:
            for p in dan["planirani"]:
                if napacen_status is not None and napacen_status.instance.pk == p.pk:
                    p.status_form = napacen_status
                else:
                    p.status_form = StatusPlaniranegaForm(instance=p, auto_id=f"id_pt{p.pk}_%s")
        kontekst["dodaj_form"] = dodaj_form if dodaj_form is not None else PlaniraniTreningForm(teden_od=teden_od)
        kontekst["vaje_formset"] = vaje_formset if vaje_formset is not None else PlaniranaVajaFormSet(prefix="vaje")
    return render(request, "treningi/plan_treningov.html", kontekst)


@login_required
def plan_treningov(request):
    """Tedenski plan treningov športnika: prikaz po dnevih in dodajanje planiranega treninga (spec 001)."""
    teden_od = zacetek_tedna(request.GET.get("teden"))
    dodaj_form = PlaniraniTreningForm(request.POST or None, teden_od=teden_od)
    vaje_formset = PlaniranaVajaFormSet(request.POST or None, prefix="vaje")
    # oba obrazca preverimo vedno, da se pokažejo vse napake hkrati
    if request.method == "POST" and all([dodaj_form.is_valid(), vaje_formset.is_valid()]):
        with transaction.atomic():
            plan, _ = Plan.objects.get_or_create(sportnik=request.user, teden_od=teden_od)
            planirani = dodaj_form.save(commit=False)
            planirani.plan = plan
            planirani.save()
            PlaniranaVaja.objects.bulk_create(
                [PlaniranaVaja(planirani_trening=planirani, **f.cleaned_data) for f in vaje_formset if f.cleaned_data]
            )
        return _na_teden(teden_od)
    return _stran_plana(request, request.user, teden_od, True, dodaj_form, vaje_formset)


@login_required
@require_GET
def plan_sportnika(request, sportnik_id):
    """Plan športnika za trenerja z aktivnim dostopom, samo branje (spec 001, AC7)."""
    sportnik = get_object_or_404(Uporabnik, pk=sportnik_id)
    teden_od = zacetek_tedna(request.GET.get("teden"))
    if sportnik == request.user:
        return _na_teden(teden_od) if "teden" in request.GET else redirect("plan_treningov")
    if "plani" not in vidni_podatki(request.user, sportnik):
        raise Http404
    return _stran_plana(request, sportnik, teden_od, False)


@login_required
@require_POST
def oznaci_planirani_trening(request, pk):
    """Označi lasten planiran trening kot opravljen (lahko s povezavo na trening) ali izpuščen (AC4)."""
    planirani = get_object_or_404(
        PlaniraniTrening.objects.select_related("plan__sportnik"), pk=pk, plan__sportnik=request.user
    )
    teden_od = planirani.plan.teden_od
    form = StatusPlaniranegaForm(request.POST, instance=planirani, auto_id=f"id_pt{pk}_%s")
    if form.is_valid():
        form.save()
        return _na_teden(teden_od)
    return _stran_plana(request, request.user, teden_od, True, napacen_status=form)


@login_required
@require_POST
def izbrisi_planirani_trening(request, pk):
    """Izbriše lasten planiran trening s statusom »planiran«; opravljenega ali izpuščenega ne (AC6)."""
    planirani = get_object_or_404(
        PlaniraniTrening.objects.select_related("plan"),
        pk=pk,
        plan__sportnik=request.user,
        status=PlaniraniTrening.Status.PLANIRAN,
    )
    teden_od = planirani.plan.teden_od
    planirani.delete()
    return _na_teden(teden_od)
