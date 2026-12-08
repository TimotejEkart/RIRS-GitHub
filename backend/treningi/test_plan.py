from datetime import date, datetime, timedelta
from unittest import mock

from django.db import IntegrityError
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils import timezone

from dostop.models import Dostop
from uporabniki.models import Uporabnik

from .models import Plan, PlaniranaVaja, PlaniraniTrening, Trening, Vaja
from .plan import dnevi_tedna, povzetek_tedna, zacetek_tedna

# sreda; tekoči teden se začne v ponedeljek 7. 12. 2026
DANES = date(2026, 12, 9)
TEDEN = date(2026, 12, 7)
URL = "/plan/?teden=2026-12-07"
S = PlaniraniTrening.Status


def uporabnik(ime):
    return Uporabnik.objects.create_user(ime, f"{ime}@primer.si", "Geslo-12345", ime=ime.capitalize())


def cas(dan, ura=18, minuta=0):
    """Lokalni čas v decembru 2026."""
    return timezone.make_aware(datetime(2026, 12, dan, ura, minuta))


@mock.patch("treningi.plan.timezone.localdate", return_value=DANES)
class TedenTest(SimpleTestCase):
    def test_s001_ac1_datum_se_zaokrozi_na_ponedeljek(self, _):
        for niz, ponedeljek in [
            ("2026-12-07", date(2026, 12, 7)),
            ("2026-12-09", date(2026, 12, 7)),
            ("2026-12-13", date(2026, 12, 7)),
            ("2026-12-14", date(2026, 12, 14)),
            ("2027-01-01", date(2026, 12, 28)),
        ]:
            with self.subTest(niz=niz):
                self.assertEqual(zacetek_tedna(niz), ponedeljek)

    def test_s001_ac1_neveljaven_teden_je_tekoci_teden(self, _):
        for niz in [None, "", "abc", "2026-13-40", "9. 12. 2026"]:
            with self.subTest(niz=niz):
                self.assertEqual(zacetek_tedna(niz), date(2026, 12, 7))

    def test_dnevi_tedna_od_ponedeljka_do_nedelje(self, _):
        dnevi = dnevi_tedna(date(2026, 12, 7))
        self.assertEqual(len(dnevi), 7)
        self.assertEqual((dnevi[0], dnevi[-1]), (date(2026, 12, 7), date(2026, 12, 13)))

    def test_s001_ac5_povzetek_steje_samo_opravljene(self, _):
        planirani = [PlaniraniTrening(status=st) for st in (S.OPRAVLJEN, S.IZPUSCEN, S.PLANIRAN, S.OPRAVLJEN)]
        self.assertEqual(povzetek_tedna(planirani), (2, 4))
        self.assertEqual(povzetek_tedna([]), (0, 0))


class ModeliPlanaTest(TestCase):
    fixtures = ["zacetni_podatki"]

    def setUp(self):
        self.ana = uporabnik("ana")
        self.plan = Plan.objects.create(sportnik=self.ana, teden_od=date(2026, 12, 7))

    def test_opisi_modelov_plana(self):
        noge = PlaniraniTrening.objects.create(plan=self.plan, datum=date(2026, 12, 8), naziv="noge")
        brez_naziva = PlaniraniTrening.objects.create(plan=self.plan, datum=date(2026, 12, 9))
        vaja = PlaniranaVaja.objects.create(
            planirani_trening=noge, vaja=Vaja.objects.get(ime="Počep"), st_serij=4, st_ponovitev=8
        )
        self.assertEqual(str(self.plan), "plan od 7. 12. 2026")
        self.assertEqual(str(noge), "plan. trening 8. 12. 2026 – noge")
        self.assertEqual(str(brez_naziva), "plan. trening 9. 12. 2026")
        self.assertEqual(str(vaja), "Počep 4 × 8")

    def test_nov_planirani_trening_ima_status_planiran(self):
        pt = PlaniraniTrening.objects.create(plan=self.plan, datum=date(2026, 12, 8))
        self.assertEqual(pt.status, PlaniraniTrening.Status.PLANIRAN)

    def test_en_plan_na_teden(self):
        with self.assertRaises(IntegrityError):
            Plan.objects.create(sportnik=self.ana, teden_od=date(2026, 12, 7))

    def test_izbris_treninga_odstrani_samo_povezavo(self):
        trening = Trening.objects.create(uporabnik=self.ana, trajanje_min=60, porabljene_kcal=400)
        pt = PlaniraniTrening.objects.create(
            plan=self.plan, datum=date(2026, 12, 8), status=PlaniraniTrening.Status.OPRAVLJEN, trening=trening
        )
        trening.delete()
        pt.refresh_from_db()
        self.assertIsNone(pt.trening)
        self.assertEqual(pt.status, PlaniraniTrening.Status.OPRAVLJEN)


class PlanTestCase(TestCase):
    """Skupna priprava: prijavljena Ana in pomožne funkcije za plan in vnos."""

    fixtures = ["zacetni_podatki"]

    def setUp(self):
        self.ana = uporabnik("ana")
        self.client.force_login(self.ana)

    def planiran(self, sportnik=None, datum=date(2026, 12, 8), status=S.PLANIRAN, naziv="noge", vaje=(("Počep", 4, 8),)):
        plan, _ = Plan.objects.get_or_create(sportnik=sportnik or self.ana, teden_od=datum - timedelta(days=datum.weekday()))
        pt = PlaniraniTrening.objects.create(plan=plan, datum=datum, naziv=naziv, status=status)
        for ime, serije, ponovitve in vaje:
            PlaniranaVaja.objects.create(
                planirani_trening=pt, vaja=Vaja.objects.get(ime=ime), st_serij=serije, st_ponovitev=ponovitve
            )
        return pt

    def trening(self, zacetek, sportnik=None):
        return Trening.objects.create(uporabnik=sportnik or self.ana, zacetek=zacetek, trajanje_min=60, porabljene_kcal=400)

    def vnos(self, datum="2026-12-08", naziv="noge", vaje=(("Počep", 4, 8),)):
        """POST podatki obrazca »Dodaj planiran trening« s formsetom vaj (7 vrstic kot v predlogi)."""
        podatki = {
            "datum": datum,
            "naziv": naziv,
            "vaje-TOTAL_FORMS": "7",
            "vaje-INITIAL_FORMS": "0",
            "vaje-MIN_NUM_FORMS": "1",
            "vaje-MAX_NUM_FORMS": "1000",
        }
        for i, (vaja, serije, ponovitve) in enumerate(vaje):
            podatki[f"vaje-{i}-vaja"] = vaja if isinstance(vaja, int) else Vaja.objects.get(ime=vaja).pk
            podatki[f"vaje-{i}-st_serij"] = serije
            podatki[f"vaje-{i}-st_ponovitev"] = ponovitve
        return podatki

    def status(self, pt, status, trening=None):
        return self.client.post(
            f"/plan/trening/{pt.pk}/status/", {"status": status, "trening": trening.pk if trening else ""}
        )


class StranPlanaTest(PlanTestCase):
    def test_neprijavljen_uporabnik_je_preusmerjen_na_prijavo(self):
        self.client.logout()
        self.assertRedirects(self.client.get("/plan/"), "/prijava/?next=/plan/")

    def test_s001_ac1_stran_prikaze_sedem_dni_tedna_in_povezavi(self):
        odgovor = self.client.get("/plan/?teden=2026-12-09")
        self.assertEqual(odgovor.context["teden_od"], TEDEN)
        self.assertEqual([d["datum"] for d in odgovor.context["dnevi"]], dnevi_tedna(TEDEN))
        self.assertContains(odgovor, 'href="/plan/?teden=2026-11-30"')
        self.assertContains(odgovor, 'href="/plan/?teden=2026-12-14"')
        self.assertContains(odgovor, 'class="dan-plana"', count=7)

    @mock.patch("treningi.plan.timezone.localdate", return_value=DANES)
    def test_s001_ac1_brez_ali_z_neveljavnim_tednom_je_prikazan_tekoci_teden(self, _):
        for url in ["/plan/", "/plan/?teden=abc", "/plan/?teden=2026-02-30"]:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).context["teden_od"], TEDEN)

    def test_s001_ac1_meni_vsebuje_plan(self):
        self.assertContains(self.client.get(URL), '<li data-meni="plani"><a href="/plan/">Plan</a></li>', html=True)

    def test_s001_ac3_dan_prikaze_vaje_in_status_prazen_dan_je_prost(self):
        self.planiran(vaje=(("Počep", 4, 8), ("Mrtvi dvig", 3, 5)))
        odgovor = self.client.get(URL)
        self.assertContains(odgovor, "Počep 4 × 8")
        self.assertContains(odgovor, "Mrtvi dvig 3 × 5")
        self.assertContains(odgovor, '<span class="znacka desno">planiran</span>', html=True)
        self.assertContains(odgovor, "Prost dan", count=6)

    def test_s001_ac3_planirani_trening_iz_drugega_tedna_ni_prikazan(self):
        self.planiran(naziv="naslednji teden", datum=date(2026, 12, 15))
        odgovor = self.client.get(URL)
        self.assertNotContains(odgovor, "naslednji teden</h3>")
        self.assertContains(odgovor, "Prost dan", count=7)

    def test_s001_ac5_povzetek_opravljeno_x_od_y(self):
        self.planiran(datum=date(2026, 12, 7), status=S.OPRAVLJEN)
        self.planiran(datum=date(2026, 12, 9), status=S.IZPUSCEN)
        self.planiran(datum=date(2026, 12, 11))
        self.planiran(datum=date(2026, 12, 14), status=S.OPRAVLJEN)  # naslednji teden se ne šteje
        self.assertContains(self.client.get(URL), "Opravljeno 1 od 3")


class DodajanjePlaniranegaTest(PlanTestCase):
    def test_s001_ac2_uspesen_vnos_shrani_trening_z_vajami(self):
        odgovor = self.client.post(URL, self.vnos(vaje=[("Počep", 4, 8), ("Mrtvi dvig", 3, 5)]))
        self.assertRedirects(odgovor, URL)
        pt = PlaniraniTrening.objects.get()
        self.assertEqual((pt.plan.sportnik, pt.plan.teden_od), (self.ana, TEDEN))
        self.assertEqual((pt.datum, pt.naziv, pt.status, pt.trening), (date(2026, 12, 8), "noge", S.PLANIRAN, None))
        self.assertEqual([str(v) for v in pt.vaje.all()], ["Počep 4 × 8", "Mrtvi dvig 3 × 5"])

    def test_s001_ac2_ista_vaja_se_lahko_ponovi_in_meje_so_dovoljene(self):
        self.client.post(URL, self.vnos(vaje=[("Počep", 1, 1), ("Počep", 20, 100)]))
        self.assertEqual([str(v) for v in PlaniranaVaja.objects.all()], ["Počep 1 × 1", "Počep 20 × 100"])

    def test_s001_ac2_drugi_vnos_v_istem_tednu_uporabi_isti_plan(self):
        self.client.post(URL, self.vnos(datum="2026-12-08"))
        self.client.post(URL, self.vnos(datum="2026-12-13"))
        self.client.post("/plan/?teden=2026-12-14", self.vnos(datum="2026-12-15"))
        self.assertEqual(PlaniraniTrening.objects.count(), 3)
        self.assertEqual(list(Plan.objects.order_by("teden_od").values_list("teden_od", flat=True)), [TEDEN, date(2026, 12, 14)])

    def test_s001_ac2_neveljaven_vnos_se_ne_shrani(self):
        primeri = {
            "brez vaj": self.vnos(vaje=[]),
            "0 serij": self.vnos(vaje=[("Počep", 0, 8)]),
            "21 serij": self.vnos(vaje=[("Počep", 21, 8)]),
            "0 ponovitev": self.vnos(vaje=[("Počep", 4, 0)]),
            "101 ponovitev": self.vnos(vaje=[("Počep", 4, 101)]),
            "vaja ni s seznama": self.vnos(vaje=[(99999, 4, 8)]),
            "datum izven tedna": self.vnos(datum="2026-12-14"),
            "brez dneva": self.vnos(datum=""),
            "predolg naziv": self.vnos(naziv="x" * 51),
        }
        for opis, podatki in primeri.items():
            with self.subTest(opis):
                odgovor = self.client.post(URL, podatki)
                self.assertEqual(odgovor.status_code, 200)
                napake = odgovor.context["dodaj_form"].errors or odgovor.context["vaje_formset"].total_error_count()
                self.assertTrue(napake)
                self.assertFalse(Plan.objects.exists())
                self.assertFalse(PlaniraniTrening.objects.exists())
                self.assertFalse(PlaniranaVaja.objects.exists())

    def test_s001_ac2_brez_vaj_obrazec_pokaze_napako(self):
        self.assertContains(self.client.post(URL, self.vnos(vaje=[])), "Dodaj vsaj eno vajo.")


class StatusPlaniranegaTest(PlanTestCase):
    def test_s001_ac4_opravljen_s_povezavo_na_trening_istega_dne(self):
        pt = self.planiran()
        trening = self.trening(cas(8))
        self.assertRedirects(self.status(pt, S.OPRAVLJEN, trening), URL)
        pt.refresh_from_db()
        self.assertEqual((pt.status, pt.trening), (S.OPRAVLJEN, trening))
        odgovor = self.client.get(URL)
        self.assertContains(odgovor, f'href="/treningi/#trening-{trening.pk}"')
        self.assertContains(self.client.get("/treningi/"), f'id="trening-{trening.pk}"')

    def test_s001_ac4_opravljen_brez_povezave(self):
        pt = self.planiran()
        self.status(pt, S.OPRAVLJEN)
        pt.refresh_from_db()
        self.assertEqual((pt.status, pt.trening), (S.OPRAVLJEN, None))

    def test_s001_ac4_izbira_samo_med_lastnimi_treningi_tistega_dne(self):
        bojan = uporabnik("bojan")
        pt = self.planiran()
        primeri = {
            "drug dan": self.trening(cas(9)),
            "drug uporabnik": self.trening(cas(8), sportnik=bojan),
            "tik po polnoči lokalnega časa": self.trening(cas(9, ura=0, minuta=30)),
        }
        for opis, trening in primeri.items():
            with self.subTest(opis):
                odgovor = self.status(pt, S.OPRAVLJEN, trening)
                self.assertEqual(odgovor.status_code, 200)
                self.assertTrue(odgovor.context["dnevi"][1]["planirani"][0].status_form.errors["trening"])
                pt.refresh_from_db()
                self.assertEqual((pt.status, pt.trening), (S.PLANIRAN, None))

    def test_s001_ac4_trening_tik_pred_polnocjo_je_istega_dne(self):
        pt = self.planiran()
        trening = self.trening(cas(8, ura=23, minuta=30))
        self.status(pt, S.OPRAVLJEN, trening)
        pt.refresh_from_db()
        self.assertEqual(pt.trening, trening)

    def test_s001_ac4_trening_je_lahko_povezan_samo_z_enim_planiranim(self):
        trening = self.trening(cas(8))
        prvi = self.planiran(status=S.OPRAVLJEN)
        prvi.trening = trening
        prvi.save()
        drugi = self.planiran(naziv="roke")
        izbira = self.client.get(URL).context["dnevi"][1]["planirani"][1].status_form.fields["trening"].queryset
        self.assertNotIn(trening, izbira)
        odgovor = self.status(drugi, S.OPRAVLJEN, trening)
        self.assertEqual(odgovor.status_code, 200)
        drugi.refresh_from_db()
        self.assertEqual((drugi.status, drugi.trening), (S.PLANIRAN, None))

    def test_s001_ac4_izpuscen_pocisti_povezavo(self):
        trening = self.trening(cas(8))
        pt = self.planiran(status=S.OPRAVLJEN)
        pt.trening = trening
        pt.save()
        self.status(pt, S.IZPUSCEN, trening)
        pt.refresh_from_db()
        self.assertEqual((pt.status, pt.trening), (S.IZPUSCEN, None))

    def test_s001_ac4_menjava_opravljen_izpuscen_vrnitev_v_planiran_ni_mogoca(self):
        pt = self.planiran()
        self.status(pt, S.IZPUSCEN)
        pt.refresh_from_db()
        self.assertEqual(pt.status, S.IZPUSCEN)
        self.status(pt, S.OPRAVLJEN)
        pt.refresh_from_db()
        self.assertEqual(pt.status, S.OPRAVLJEN)
        odgovor = self.status(pt, S.PLANIRAN)
        self.assertEqual(odgovor.status_code, 200)
        pt.refresh_from_db()
        self.assertEqual(pt.status, S.OPRAVLJEN)

    def test_s001_ac4_status_samo_s_post(self):
        pt = self.planiran()
        self.assertEqual(self.client.get(f"/plan/trening/{pt.pk}/status/").status_code, 405)


class BrisanjePlaniranegaTest(PlanTestCase):
    def test_s001_ac6_planiran_trening_se_izbrise_z_vajami(self):
        pt = self.planiran()
        self.assertRedirects(self.client.post(f"/plan/trening/{pt.pk}/izbrisi/"), URL)
        self.assertFalse(PlaniraniTrening.objects.exists())
        self.assertFalse(PlaniranaVaja.objects.exists())

    def test_s001_ac6_opravljenega_ali_izpuscenega_ni_mogoce_izbrisati(self):
        for status in (S.OPRAVLJEN, S.IZPUSCEN):
            with self.subTest(status):
                pt = self.planiran(status=status)
                self.assertEqual(self.client.post(f"/plan/trening/{pt.pk}/izbrisi/").status_code, 404)
                self.assertTrue(PlaniraniTrening.objects.filter(pk=pt.pk).exists())
                self.assertEqual(pt.vaje.count(), 1)

    def test_s001_ac6_gumb_izbrisi_samo_pri_planiranem(self):
        planiran = self.planiran(datum=date(2026, 12, 8))
        opravljen = self.planiran(datum=date(2026, 12, 9), status=S.OPRAVLJEN)
        odgovor = self.client.get(URL)
        self.assertContains(odgovor, f"/plan/trening/{planiran.pk}/izbrisi/")
        self.assertNotContains(odgovor, f"/plan/trening/{opravljen.pk}/izbrisi/")

    def test_s001_ac6_brisanje_samo_s_post(self):
        pt = self.planiran()
        self.assertEqual(self.client.get(f"/plan/trening/{pt.pk}/izbrisi/").status_code, 405)
        self.assertTrue(PlaniraniTrening.objects.filter(pk=pt.pk).exists())


class VpogledTrenerjaTest(PlanTestCase):
    def setUp(self):
        super().setUp()
        self.tomaz = uporabnik("tomaz")
        Dostop.objects.create(sportnik=self.ana, strokovnjak=self.tomaz, vrsta="TRENER", status="AKTIVEN")

    def test_s001_ac7_trener_z_aktivnim_dostopom_vidi_plan_samo_za_branje(self):
        trening = self.trening(cas(8))
        pt = self.planiran(status=S.OPRAVLJEN)
        pt.trening = trening
        pt.save()
        self.client.force_login(self.tomaz)
        odgovor = self.client.get(f"/plan/{self.ana.pk}/?teden=2026-12-07")
        self.assertEqual(odgovor.status_code, 200)
        self.assertFalse(odgovor.context["lahko_ureja"])
        self.assertContains(odgovor, "Počep 4 × 8")
        self.assertContains(odgovor, "Opravljeno 1 od 1")
        self.assertContains(odgovor, "Zabeležen trening:")
        for obrazec in ['name="status"', 'name="trening"', "/status/", "/izbrisi/", "Dodaj planiran trening", "#trening-"]:
            with self.subTest(obrazec):
                self.assertNotContains(odgovor, obrazec)

    def test_s001_ac7_povezavi_tednov_ostaneta_na_planu_sportnika(self):
        self.client.force_login(self.tomaz)
        odgovor = self.client.get(f"/plan/{self.ana.pk}/?teden=2026-12-07")
        self.assertContains(odgovor, f'href="/plan/{self.ana.pk}/?teden=2026-11-30"')
        self.assertContains(odgovor, f'href="/plan/{self.ana.pk}/?teden=2026-12-14"')

    def test_s001_ac7_brez_aktivnega_dostopa_trenerja_404(self):
        self.planiran()
        primeri = {
            "prehranski svetovalec": ("PREHRANSKI_SVETOVALEC", "AKTIVEN"),
            "preklican dostop": ("TRENER", "PREKLICAN"),
            "povabljen, še ne sprejet": ("TRENER", "POVABLJEN"),
            "brez dostopa": None,
        }
        for opis, dostop in primeri.items():
            with self.subTest(opis):
                strokovnjak = uporabnik(f"s{len(opis)}")
                if dostop:
                    Dostop.objects.create(sportnik=self.ana, strokovnjak=strokovnjak, vrsta=dostop[0], status=dostop[1])
                self.client.force_login(strokovnjak)
                self.assertEqual(self.client.get(f"/plan/{self.ana.pk}/").status_code, 404)

    def test_s001_ac7_neobstojec_sportnik_404(self):
        self.client.force_login(self.tomaz)
        self.assertEqual(self.client.get("/plan/99999/").status_code, 404)

    def test_s001_ac7_sportnik_na_svojem_id_je_preusmerjen(self):
        self.assertRedirects(self.client.get(f"/plan/{self.ana.pk}/"), "/plan/")
        self.assertRedirects(self.client.get(f"/plan/{self.ana.pk}/?teden=2026-12-09"), URL)

    def test_s001_ac7_trener_ne_more_dodajati_v_plan_sportnika(self):
        self.client.force_login(self.tomaz)
        odgovor = self.client.post(f"/plan/{self.ana.pk}/?teden=2026-12-07", self.vnos())
        self.assertEqual(odgovor.status_code, 405)
        self.assertFalse(PlaniraniTrening.objects.exists())

    def test_s001_ac7_moji_sportniki_imajo_povezavo_na_plan(self):
        self.client.force_login(self.tomaz)
        self.assertContains(self.client.get(reverse("moji_sportniki")), f'href="/plan/{self.ana.pk}/"')


class LastnistvoPlanaTest(PlanTestCase):
    def setUp(self):
        super().setUp()
        self.bojan = uporabnik("bojan")
        self.tuj = self.planiran(sportnik=self.bojan, naziv="bojanov trening")

    def test_s001_ac8_tujega_planiranega_treninga_ni_na_moji_strani(self):
        self.assertNotContains(self.client.get(URL), "bojanov trening")

    def test_s001_ac8_tujega_statusa_ni_mogoce_spremeniti(self):
        self.assertEqual(self.status(self.tuj, S.IZPUSCEN).status_code, 404)
        self.tuj.refresh_from_db()
        self.assertEqual(self.tuj.status, S.PLANIRAN)

    def test_s001_ac8_tujega_planiranega_treninga_ni_mogoce_izbrisati(self):
        self.assertEqual(self.client.post(f"/plan/trening/{self.tuj.pk}/izbrisi/").status_code, 404)
        self.assertTrue(PlaniraniTrening.objects.filter(pk=self.tuj.pk).exists())

    def test_s001_ac8_tudi_trener_ne_more_spreminjati_plana_sportnika(self):
        Dostop.objects.create(sportnik=self.bojan, strokovnjak=self.ana, vrsta="TRENER", status="AKTIVEN")
        self.assertEqual(self.status(self.tuj, S.IZPUSCEN).status_code, 404)
        self.assertEqual(self.client.post(f"/plan/trening/{self.tuj.pk}/izbrisi/").status_code, 404)
        self.tuj.refresh_from_db()
        self.assertEqual(self.tuj.status, S.PLANIRAN)
