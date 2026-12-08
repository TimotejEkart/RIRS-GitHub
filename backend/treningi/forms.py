from datetime import date

from django import forms
from django.db.models import Q
from django.utils import dateformat, timezone

from .models import PlaniraniTrening, Trening, Vaja
from .plan import dnevi_tedna


class TreningForm(forms.ModelForm):
    class Meta:
        model = Trening
        fields = ["trajanje_min", "porabljene_kcal"]
        labels = {"trajanje_min": "Trajanje (min)", "porabljene_kcal": "Porabljene kcal"}


class SerijaForm(forms.Form):
    vaja = forms.ModelChoiceField(label="Vaja", queryset=Vaja.objects.all(), empty_label="– izberi vajo –")
    ponovitve = forms.IntegerField(label="Ponovitve", min_value=1, max_value=1000)
    teza_kg = forms.FloatField(label="Teža (kg)", min_value=0)


# Prazne vrstice se ne shranijo; vsaj ena serija je obvezna.
# Pri kopiranem treningu lahko serijo odstraniš s kljukico »Odstrani«.
SerijaFormSet = forms.formset_factory(SerijaForm, extra=8, min_num=1, validate_min=True, can_delete=True)


class ObdobjeForm(forms.Form):
    od = forms.DateField(label="Od", widget=forms.DateInput(attrs={"type": "date"}))
    do = forms.DateField(label="Do", widget=forms.DateInput(attrs={"type": "date"}))

    def clean(self):
        podatki = super().clean()
        if podatki.get("od") and podatki.get("do") and podatki["od"] > podatki["do"]:
            raise forms.ValidationError("Datum »od« mora biti pred datumom »do«.")
        return podatki


class PlaniraniTreningForm(forms.ModelForm):
    """Nov planiran trening; dan je lahko samo eden od sedmih dni prikazanega tedna (spec 001)."""

    datum = forms.TypedChoiceField(label="Dan", coerce=date.fromisoformat)

    class Meta:
        model = PlaniraniTrening
        fields = ["datum", "naziv"]
        labels = {"naziv": "Naziv (neobvezno)"}
        widgets = {"naziv": forms.TextInput(attrs={"placeholder": "npr. noge"})}

    def __init__(self, *args, teden_od, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["datum"].choices = [(d.isoformat(), dateformat.format(d, "D j. n.")) for d in dnevi_tedna(teden_od)]


class PlaniranaVajaForm(forms.Form):
    vaja = forms.ModelChoiceField(label="Vaja", queryset=Vaja.objects.all(), empty_label="– izberi vajo –")
    st_serij = forms.IntegerField(label="Serije", min_value=1, max_value=20)
    st_ponovitev = forms.IntegerField(label="Ponovitve", min_value=1, max_value=100)


# prazne vrstice se ne shranijo; vsaj ena vaja je obvezna
PlaniranaVajaFormSet = forms.formset_factory(PlaniranaVajaForm, extra=6, min_num=1, validate_min=True)


class TreningIzbira(forms.ModelChoiceField):
    def label_from_instance(self, trening):
        return f"{timezone.localtime(trening.zacetek):%H:%M} · {trening.trajanje_min} min · {trening.porabljene_kcal} kcal"


class StatusPlaniranegaForm(forms.ModelForm):
    """Označi planiran trening kot opravljen ali izpuščen; opravljen se lahko poveže s treningom istega dne."""

    trening = TreningIzbira(label="Zabeležen trening", queryset=Trening.objects.none(), required=False, empty_label="– brez povezave –")

    class Meta:
        model = PlaniraniTrening
        fields = ["status", "trening"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        s = PlaniraniTrening.Status
        # nazaj v »planiran« ni mogoče (odgovor 1 v plan.md)
        self.fields["status"].choices = [(st.value, st.label) for st in (s.OPRAVLJEN, s.IZPUSCEN)]
        # trening, ki je že povezan z drugim planiranim treningom, ni na izbiro
        self.fields["trening"].queryset = (
            Trening.objects.filter(uporabnik=self.instance.plan.sportnik, zacetek__date=self.instance.datum)
            .filter(Q(planirani_trening__isnull=True) | Q(planirani_trening=self.instance))
            .order_by("zacetek")
        )

    def clean(self):
        podatki = super().clean()
        if podatki.get("status") == PlaniraniTrening.Status.IZPUSCEN:
            podatki["trening"] = None
        return podatki
