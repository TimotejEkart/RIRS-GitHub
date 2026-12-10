"""JSON API za MCP strežnik (mcp-server/).

Prijava gre prek obstoječe seje (/prijava/), zato velja enaka lastnina podatkov kot na straneh.
"""

import json
from functools import wraps

from django.db import transaction
from django.http import Http404, JsonResponse
from django.views.decorators.http import require_GET, require_POST

from treningi.forms import PlaniranaVajaFormSet, PlaniraniTreningForm, StatusPlaniranegaForm
from treningi.models import Plan, PlaniranaVaja, PlaniraniTrening, Vaja
from treningi.plan import povzetek_tedna, zacetek_tedna

NAJVEC_VAJ = 20


def prijava_zahtevana(pogled):
    """Namesto preusmeritve na /prijava/ vrne 401, ker odjemalec ni brskalnik."""

    @wraps(pogled)
    def ovoj(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return JsonResponse({"napaka": "prijava je obvezna"}, status=401)
        try:
            return pogled(request, *args, **kwargs)
        except Http404:
            return JsonResponse({"napaka": "ne obstaja"}, status=404)

    return ovoj


def _json(request):
    try:
        podatki = json.loads(request.body or b"{}")
    except (json.JSONDecodeError, UnicodeDecodeError):
        return None
    return podatki if isinstance(podatki, dict) else None


def _napake_formseta(formset):
    napake = [dict(f.errors) for f in formset.forms if f.errors]
    if formset.non_form_errors():
        napake.append({"__all__": list(formset.non_form_errors())})
    return napake


def _planirani_v_json(p):
    return {
        "id": p.pk,
        "datum": p.datum.isoformat(),
        "naziv": p.naziv,
        "status": p.status,
        "trening_id": p.trening_id,
        "vaje": [
            {"vaja_id": v.vaja_id, "vaja": v.vaja.ime, "st_serij": v.st_serij, "st_ponovitev": v.st_ponovitev}
            for v in p.vaje.all()
        ],
    }


@require_GET
@prijava_zahtevana
def vaje(request):
    """Seznam vseh vaj z mišicami (glavne in pomožne)."""
    seznam = Vaja.objects.prefetch_related("vajamisica_set__misica").order_by("ime")
    return JsonResponse(
        {
            "vaje": [
                {
                    "id": v.pk,
                    "ime": v.ime,
                    "misice": [{"ime": vm.misica.ime, "tip": vm.tip} for vm in v.vajamisica_set.all()],
                }
                for v in seznam
            ]
        }
    )


@require_GET
@prijava_zahtevana
def plan(request):
    """Plan prijavljenega uporabnika za teden (?teden=LLLL-MM-DD, privzeto tekoči teden)."""
    teden_od = zacetek_tedna(request.GET.get("teden"))
    planirani = list(
        PlaniraniTrening.objects.filter(plan__sportnik=request.user, plan__teden_od=teden_od).prefetch_related("vaje__vaja")
    )
    opravljeni, vsi = povzetek_tedna(planirani)
    return JsonResponse(
        {
            "teden_od": teden_od.isoformat(),
            "opravljeni": opravljeni,
            "vsi": vsi,
            "treningi": [_planirani_v_json(p) for p in planirani],
        }
    )


@require_POST
@prijava_zahtevana
def dodaj_planirani_trening(request):
    """Doda planiran trening; validacija je ista kot v obrazcu na strani Plan (spec 001, AC2)."""
    podatki = _json(request)
    if podatki is None:
        return JsonResponse({"napaka": "telo mora biti JSON objekt"}, status=400)
    seznam_vaj = podatki.get("vaje")
    if not isinstance(seznam_vaj, list) or not 1 <= len(seznam_vaj) <= NAJVEC_VAJ:
        return JsonResponse({"napaka": f"vaje mora biti seznam z 1 do {NAJVEC_VAJ} vajami"}, status=400)
    if not all(isinstance(v, dict) for v in seznam_vaj):
        return JsonResponse({"napaka": "vsaka vaja mora biti objekt"}, status=400)

    teden_od = zacetek_tedna(str(podatki.get("datum", "")))
    form = PlaniraniTreningForm({"datum": podatki.get("datum"), "naziv": podatki.get("naziv", "")}, teden_od=teden_od)
    polja = {"vaje-TOTAL_FORMS": len(seznam_vaj), "vaje-INITIAL_FORMS": 0}
    for i, v in enumerate(seznam_vaj):
        polja |= {
            f"vaje-{i}-vaja": v.get("vaja_id"),
            f"vaje-{i}-st_serij": v.get("st_serij"),
            f"vaje-{i}-st_ponovitev": v.get("st_ponovitev"),
        }
    formset = PlaniranaVajaFormSet(polja, prefix="vaje")
    if not all([form.is_valid(), formset.is_valid()]):
        return JsonResponse({"napaka": "neveljaven vnos", "trening": dict(form.errors), "vaje": _napake_formseta(formset)}, status=400)

    with transaction.atomic():
        plan_tedna, _ = Plan.objects.get_or_create(sportnik=request.user, teden_od=teden_od)
        planirani = form.save(commit=False)
        planirani.plan = plan_tedna
        planirani.save()
        PlaniranaVaja.objects.bulk_create(
            [PlaniranaVaja(planirani_trening=planirani, **f.cleaned_data) for f in formset if f.cleaned_data]
        )
    return JsonResponse(_planirani_v_json(planirani), status=201)


@require_POST
@prijava_zahtevana
def status_planiranega(request, pk):
    """Označi lasten planiran trening kot OPRAVLJEN ali IZPUSCEN (spec 001, AC4)."""
    podatki = _json(request)
    if podatki is None:
        return JsonResponse({"napaka": "telo mora biti JSON objekt"}, status=400)
    try:
        planirani = PlaniraniTrening.objects.select_related("plan__sportnik").get(pk=pk, plan__sportnik=request.user)
    except PlaniraniTrening.DoesNotExist as e:
        raise Http404 from e
    form = StatusPlaniranegaForm({"status": podatki.get("status"), "trening": podatki.get("trening_id")}, instance=planirani)
    if not form.is_valid():
        return JsonResponse({"napaka": "neveljaven vnos", "status": dict(form.errors)}, status=400)
    form.save()
    return JsonResponse(_planirani_v_json(planirani))
