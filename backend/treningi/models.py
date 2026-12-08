from django.conf import settings
from django.db import models
from django.utils import timezone


class Misica(models.Model):
    """Večja mišična skupina na zemljevidu mišic (docs/03). Seznam ureja administrator."""

    class Pogled(models.TextChoices):
        SPREDAJ = "SPREDAJ", "spredaj"
        ZADAJ = "ZADAJ", "zadaj"

    ime = models.CharField(max_length=50, unique=True)
    pogled = models.CharField(max_length=10, choices=Pogled)
    # Mišična skupina na sliki obsega več delov telesa iz knjižnice body-muscles.
    oznake = models.CharField(
        max_length=500, blank=True, help_text="Oznake mišic v knjižnici body-muscles, ločene z vejico."
    )

    class Meta:
        verbose_name = "mišica"
        verbose_name_plural = "mišice"
        ordering = ["ime"]

    def __str__(self):
        return self.ime


class Vaja(models.Model):
    """Vaja s seznama, ki ga ureja administrator (docs/03)."""

    ime = models.CharField(max_length=100, unique=True)
    opis = models.TextField(blank=True)
    misice = models.ManyToManyField(Misica, through="VajaMisica")

    class Meta:
        verbose_name = "vaja"
        verbose_name_plural = "vaje"
        ordering = ["ime"]

    def __str__(self):
        return self.ime


class VajaMisica(models.Model):
    """Katere mišice vaja obremeni. Glavna šteje 1, pomožna 0,5 (docs/03)."""

    class Tip(models.TextChoices):
        GLAVNA = "GLAVNA", "glavna"
        POMOZNA = "POMOZNA", "pomožna"

    vaja = models.ForeignKey(Vaja, on_delete=models.CASCADE)
    misica = models.ForeignKey(Misica, on_delete=models.CASCADE)
    tip = models.CharField(max_length=10, choices=Tip)

    class Meta:
        verbose_name = "mišica vaje"
        verbose_name_plural = "mišice vaje"
        constraints = [models.UniqueConstraint(fields=["vaja", "misica"], name="vaja_misica_enkrat")]

    def __str__(self):
        return f"{self.vaja} – {self.misica} ({self.get_tip_display()})"


class Trening(models.Model):
    """Dejansko opravljen trening (docs/03). Povezava na planirani trening se doda s plani (US-06)."""

    uporabnik = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="treningi")
    zacetek = models.DateTimeField(default=timezone.now)
    trajanje_min = models.PositiveIntegerField()
    porabljene_kcal = models.PositiveIntegerField()
    opomba = models.CharField(max_length=200, blank=True)

    def __str__(self):
        return f"trening {timezone.localtime(self.zacetek):%d. %m. %Y %H:%M}"


class Serija(models.Model):
    """Ena serija vaje na treningu (docs/03)."""

    trening = models.ForeignKey(Trening, on_delete=models.CASCADE, related_name="serije")
    vaja = models.ForeignKey(Vaja, on_delete=models.PROTECT)
    zaporedna_st = models.PositiveIntegerField()
    ponovitve = models.PositiveIntegerField()
    teza_kg = models.FloatField()

    class Meta:
        ordering = ["zaporedna_st"]

    def __str__(self):
        return f"{self.vaja}: {self.ponovitve} × {self.teza_kg:g} kg"


class Plan(models.Model):
    """Tedenski plan treningov športnika (spec 001, ADR 0010). Različice plana (US-06) še niso del modela."""

    sportnik = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="plani")
    teden_od = models.DateField(help_text="Ponedeljek tedna.")

    class Meta:
        verbose_name = "plan"
        verbose_name_plural = "plani"
        ordering = ["-teden_od"]
        # začasno: z različicami plana (US-06) bo lahko več planov na teden
        constraints = [models.UniqueConstraint(fields=["sportnik", "teden_od"], name="en_plan_na_teden")]

    def __str__(self):
        return f"plan od {self.teden_od.day}. {self.teden_od.month}. {self.teden_od.year}"


class PlaniraniTrening(models.Model):
    """En trening v planu na določen dan (docs/03). Opravljen se lahko poveže z zabeleženim treningom (ADR 0010)."""

    class Status(models.TextChoices):
        PLANIRAN = "PLANIRAN", "planiran"
        OPRAVLJEN = "OPRAVLJEN", "opravljen"
        IZPUSCEN = "IZPUSCEN", "izpuščen"

    plan = models.ForeignKey(Plan, on_delete=models.CASCADE, related_name="treningi")
    datum = models.DateField()
    naziv = models.CharField(max_length=50, blank=True)
    status = models.CharField(max_length=10, choices=Status, default=Status.PLANIRAN)
    trening = models.OneToOneField(
        Trening, on_delete=models.SET_NULL, null=True, blank=True, related_name="planirani_trening"
    )

    class Meta:
        verbose_name = "planirani trening"
        verbose_name_plural = "planirani treningi"
        ordering = ["datum", "id"]

    def __str__(self):
        opis = f"plan. trening {self.datum.day}. {self.datum.month}. {self.datum.year}"
        return f"{opis} – {self.naziv}" if self.naziv else opis


class PlaniranaVaja(models.Model):
    """Vaja na planiranem treningu s številom serij in ponovitev (docs/03). Ista vaja se lahko ponovi."""

    planirani_trening = models.ForeignKey(PlaniraniTrening, on_delete=models.CASCADE, related_name="vaje")
    vaja = models.ForeignKey(Vaja, on_delete=models.PROTECT)
    st_serij = models.PositiveSmallIntegerField()
    st_ponovitev = models.PositiveSmallIntegerField()

    class Meta:
        verbose_name = "planirana vaja"
        verbose_name_plural = "planirane vaje"
        ordering = ["id"]

    def __str__(self):
        return f"{self.vaja} {self.st_serij} × {self.st_ponovitev}"
