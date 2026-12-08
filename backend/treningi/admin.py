from django.contrib import admin

from .models import Misica, Plan, PlaniranaVaja, PlaniraniTrening, Vaja, VajaMisica


class VajaMisicaInline(admin.TabularInline):
    model = VajaMisica
    extra = 1


class PlaniranaVajaInline(admin.TabularInline):
    model = PlaniranaVaja
    extra = 0


@admin.register(Plan)
class PlanAdmin(admin.ModelAdmin):
    list_display = ("sportnik", "teden_od")


@admin.register(PlaniraniTrening)
class PlaniraniTreningAdmin(admin.ModelAdmin):
    list_display = ("__str__", "plan", "status", "trening")
    list_filter = ("status",)
    inlines = [PlaniranaVajaInline]


@admin.register(Vaja)
class VajaAdmin(admin.ModelAdmin):
    inlines = [VajaMisicaInline]


@admin.register(Misica)
class MisicaAdmin(admin.ModelAdmin):
    list_display = ("ime", "pogled", "oznake")
