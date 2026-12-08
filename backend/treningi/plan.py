"""Pomožne funkcije za tedenski plan treningov (spec 001)."""

from datetime import date, timedelta

from django.utils import timezone

from .models import PlaniraniTrening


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
