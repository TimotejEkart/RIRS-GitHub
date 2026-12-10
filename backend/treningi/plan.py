"""Pomožne funkcije za tedenski plan treningov (spec 001) in izpolnjevanje plana (spec 002)."""

from datetime import date, timedelta

from django.db.models import Count, Q
from django.utils import timezone

from .models import PlaniraniTrening

# število tednov v pregledu »Izpolnjevanje plana« (spec 002)
ST_TEDNOV_PREGLEDA = 8


def zacetek_tedna(niz=None):
    """Ponedeljek tedna, v katerem je datum `niz` (LLLL-MM-DD). Prazen ali neveljaven niz pomeni tekoči teden."""
    try:
        dan = date.fromisoformat(niz)
    except (TypeError, ValueError):
        dan = timezone.localdate()
    return dan - timedelta(days=dan.weekday())


def dnevi_tedna(teden_od):
    """Sedem datumov od ponedeljka do nedelje."""
    return [teden_od + timedelta(days=i) for i in range(7)]


def povzetek_tedna(planirani):
    """(opravljeni, vsi) planirani treningi tedna za »Opravljeno X od Y«."""
    planirani = list(planirani)
    opravljeni = sum(1 for p in planirani if p.status == PlaniraniTrening.Status.OPRAVLJEN)
    return opravljeni, len(planirani)


def odstotek(opravljeni, vsi):
    """Celi odstotek opravljenih, zaokrožen navzdol (spec 002, AC1); None, če v tednu ni planiranih (»ni plana«)."""
    return opravljeni * 100 // vsi if vsi else None


def izpolnjevanje_tednov(sportnik, do_tedna=None, st_tednov=ST_TEDNOV_PREGLEDA):
    """Izpolnjenost plana za zadnjih `st_tednov` tednov do vključno `do_tedna` (privzeto tekoči), od najnovejšega.

    Vse tedne prešteje ena poizvedba; teden brez planiranih treningov ima vsi = 0 in odstotek None.
    """
    do_tedna = do_tedna or zacetek_tedna()
    tedni = [do_tedna - timedelta(weeks=i) for i in range(st_tednov)]
    stetje = {
        v["plan__teden_od"]: v
        for v in PlaniraniTrening.objects.filter(plan__sportnik=sportnik, plan__teden_od__range=(tedni[-1], do_tedna))
        .order_by()
        .values("plan__teden_od")
        .annotate(vsi=Count("id"), opravljeni=Count("id", filter=Q(status=PlaniraniTrening.Status.OPRAVLJEN)))
    }
    rezultat = []
    for teden_od in tedni:
        v = stetje.get(teden_od, {"opravljeni": 0, "vsi": 0})
        rezultat.append({
            "teden_od": teden_od,
            "teden_do": teden_od + timedelta(days=6),
            "opravljeni": v["opravljeni"],
            "vsi": v["vsi"],
            "odstotek": odstotek(v["opravljeni"], v["vsi"]),
        })
    return rezultat
