from datetime import date, timedelta
from unittest import mock

from django.db import connection
from django.test import SimpleTestCase
from django.test.utils import CaptureQueriesContext

from dostop.models import Dostop

from .models import Plan
from .plan import ST_TEDNOV_PREGLEDA, izpolnjevanje_tednov, odstotek
from .test_plan import DANES, TEDEN, URL, PlanTestCase, S, cas, uporabnik


class OdstotekTest(SimpleTestCase):
    def test_s002_ac1_odstotek_je_zaokrozen_navzdol(self):
        for opravljeni, vsi, pricakovano in [(3, 4, 75), (2, 3, 66), (1, 3, 33), (4, 4, 100), (0, 2, 0)]:
            with self.subTest(f"{opravljeni} od {vsi}"):
                self.assertEqual(odstotek(opravljeni, vsi), pricakovano)

    def test_s002_ac4_brez_planiranih_treningov_ni_odstotka(self):
        self.assertIsNone(odstotek(0, 0))


@mock.patch("treningi.plan.timezone.localdate", return_value=DANES)
class IzpolnjevanjeTednovTest(PlanTestCase):
    def test_s002_ac5_osem_tednov_od_tekocega_proti_starejsim(self, _):
        tedni = izpolnjevanje_tednov(self.ana)
        self.assertEqual(ST_TEDNOV_PREGLEDA, 8)
        self.assertEqual([t["teden_od"] for t in tedni], [TEDEN - timedelta(weeks=i) for i in range(8)])
        self.assertTrue(all(t["teden_do"] == t["teden_od"] + timedelta(days=6) for t in tedni))

    def test_s002_ac5_zajetih_je_samo_zadnjih_osem_tednov(self, _):
        self.planiran(datum=TEDEN - timedelta(weeks=7), status=S.OPRAVLJEN)  # najstarejši v pregledu
        self.planiran(datum=TEDEN - timedelta(weeks=8), status=S.OPRAVLJEN)  # pred pregledom
        self.planiran(datum=TEDEN + timedelta(weeks=1), status=S.OPRAVLJEN)  # naslednji teden
        tedni = izpolnjevanje_tednov(self.ana)
        self.assertEqual([t["vsi"] for t in tedni], [0, 0, 0, 0, 0, 0, 0, 1])
        self.assertEqual(tedni[-1]["odstotek"], 100)

    def test_s002_ac5_ena_poizvedba_za_vse_tedne(self, _):
        for i in range(8):
            self.planiran(datum=TEDEN - timedelta(weeks=i), status=S.OPRAVLJEN if i % 2 else S.PLANIRAN)
        with self.assertNumQueries(1):
            tedni = izpolnjevanje_tednov(self.ana)
        self.assertEqual([t["odstotek"] for t in tedni], [0, 100] * 4)

    def test_s002_ac2_izpusceni_in_planirani_stejejo_kot_neopravljeni(self, _):
        for status in (S.OPRAVLJEN, S.IZPUSCEN, S.PLANIRAN):
            self.planiran(status=status)
        tekoci = izpolnjevanje_tednov(self.ana)[0]
        self.assertEqual((tekoci["opravljeni"], tekoci["vsi"], tekoci["odstotek"]), (1, 3, 33))

    def test_s002_ac3_trening_brez_plana_ne_vpliva_na_odstotek(self, _):
        self.planiran(status=S.OPRAVLJEN)
        self.planiran()
        self.trening(cas(9))  # tekoči teden, ni povezan s planiranim
        self.trening(cas(1))  # prejšnji teden, ki nima plana
        tedni = izpolnjevanje_tednov(self.ana)
        self.assertEqual((tedni[0]["opravljeni"], tedni[0]["vsi"], tedni[0]["odstotek"]), (1, 2, 50))
        self.assertEqual((tedni[1]["vsi"], tedni[1]["odstotek"]), (0, None))

    def test_s002_ac4_plan_brez_planiranih_treningov_je_ni_plana(self, _):
        Plan.objects.create(sportnik=self.ana, teden_od=TEDEN)
        self.planiran(datum=TEDEN - timedelta(weeks=1)).delete()
        tedni = izpolnjevanje_tednov(self.ana)
        self.assertEqual([(t["vsi"], t["odstotek"]) for t in tedni[:2]], [(0, None), (0, None)])

    def test_s002_tuj_plan_se_ne_steje(self, _):
        self.planiran(sportnik=uporabnik("bor"), status=S.OPRAVLJEN)
        self.assertTrue(all(t["vsi"] == 0 for t in izpolnjevanje_tednov(self.ana)))


def povzetek(besedilo):
    return f'<p class="povzetek">{besedilo}</p>'


@mock.patch("treningi.plan.timezone.localdate", return_value=DANES)
class StranIzpolnjevanjaTest(PlanTestCase):
    def test_s002_ac1_povzetek_prikaze_odstotek(self, _):
        for status in (S.OPRAVLJEN, S.OPRAVLJEN, S.OPRAVLJEN, S.PLANIRAN):
            self.planiran(datum=date(2026, 12, 8), status=status)
        for status in (S.OPRAVLJEN, S.OPRAVLJEN, S.IZPUSCEN):
            self.planiran(datum=date(2026, 12, 1), status=status)
        for url, besedilo in [(URL, "Opravljeno 3 od 4 (75 %)"), ("/plan/?teden=2026-11-30", "Opravljeno 2 od 3 (66 %)")]:
            with self.subTest(url):
                self.assertContains(self.client.get(url), povzetek(besedilo), html=True)

    def test_s002_ac2_izpusceni_in_planirani_so_neopravljeni(self, _):
        for status in (S.OPRAVLJEN, S.IZPUSCEN, S.PLANIRAN):
            self.planiran(status=status)
        odgovor = self.client.get(URL)
        self.assertContains(odgovor, povzetek("Opravljeno 1 od 3 (33 %)"), html=True)
        self.assertContains(odgovor, "<td>33 % (1 od 3)</td>", html=True)

    def test_s002_ac3_zabelezen_trening_brez_plana_se_ne_steje(self, _):
        self.planiran(status=S.OPRAVLJEN)
        self.planiran()
        self.trening(cas(9))
        self.trening(cas(1))  # prejšnji teden, brez plana
        self.assertContains(self.client.get(URL), povzetek("Opravljeno 1 od 2 (50 %)"), html=True)
        self.assertContains(self.client.get("/plan/?teden=2026-11-30"), povzetek("ni plana"), html=True)

    def test_s002_ac4_teden_brez_plana_je_ni_plana(self, _):
        Plan.objects.create(sportnik=self.ana, teden_od=TEDEN - timedelta(weeks=1))  # plan brez planiranih treningov
        for url in [URL, "/plan/?teden=2026-11-30"]:
            with self.subTest(url):
                odgovor = self.client.get(url)
                self.assertContains(odgovor, povzetek("ni plana"), html=True)
                self.assertContains(odgovor, "<td>ni plana</td>", count=8, html=True)
                self.assertNotContains(odgovor, "0 %")
                self.assertNotContains(odgovor, "Opravljeno 0 od 0")
                self.assertIsNone(odgovor.context["odstotek"])

    def test_s002_ac5_pregled_zadnjih_osem_tednov(self, _):
        for status in (S.OPRAVLJEN, S.OPRAVLJEN, S.OPRAVLJEN, S.PLANIRAN):
            self.planiran(datum=date(2026, 10, 20), status=status)
        odgovor = self.client.get(URL)
        self.assertContains(odgovor, '<h2 id="izpolnjevanje-naslov">Izpolnjevanje plana</h2>', html=True)
        self.assertContains(odgovor, '<a href="/plan/?teden=2026-10-19">19. 10. – 25. 10. 2026</a>', html=True)
        self.assertContains(odgovor, "<td>75 % (3 od 4)</td>", html=True)
        self.assertEqual(
            [t["teden_od"] for t in odgovor.context["izpolnjevanje"]], [TEDEN - timedelta(weeks=i) for i in range(8)]
        )

    def test_s002_ac5_pregled_je_vezan_na_tekoci_teden(self, _):
        tekoci = [t["teden_od"] for t in self.client.get(URL).context["izpolnjevanje"]]
        for url in ["/plan/?teden=2026-10-19", "/plan/?teden=2025-01-06", "/plan/?teden=2027-03-01"]:
            with self.subTest(url):
                self.assertEqual([t["teden_od"] for t in self.client.get(url).context["izpolnjevanje"]], tekoci)

    def test_s002_ac5_izbrani_teden_je_poudarjen(self, _):
        odgovor = self.client.get("/plan/?teden=2026-11-25")
        self.assertContains(odgovor, 'aria-current="true"', count=1)
        self.assertContains(
            odgovor,
            '<tr class="izbran" aria-current="true"><td><a href="/plan/?teden=2026-11-23">23. 11. – 29. 11. 2026</a></td>'
            "<td>ni plana</td></tr>",
            html=True,
        )
        for url in ["/plan/?teden=2026-10-12", "/plan/?teden=2026-12-14"]:  # izven pregleda
            with self.subTest(url):
                self.assertNotContains(self.client.get(url), 'aria-current="true"')

    def test_s002_ac5_stevilo_poizvedb_ni_odvisno_od_stevila_tednov(self, _):
        self.planiran()
        with CaptureQueriesContext(connection) as en_teden:
            self.client.get(URL)
        for i in range(1, 8):
            self.planiran(datum=date(2026, 12, 8) - timedelta(weeks=i), status=S.OPRAVLJEN)
        with CaptureQueriesContext(connection) as osem_tednov:
            self.client.get(URL)
        self.assertEqual(len(osem_tednov), len(en_teden))


@mock.patch("treningi.plan.timezone.localdate", return_value=DANES)
class VpogledTrenerjaIzpolnjevanjeTest(PlanTestCase):
    def setUp(self):
        super().setUp()
        self.tomaz = uporabnik("tomaz")
        Dostop.objects.create(sportnik=self.ana, strokovnjak=self.tomaz, vrsta="TRENER", status="AKTIVEN")
        self.planiran(status=S.OPRAVLJEN)
        self.planiran()
        self.planiran(datum=date(2026, 10, 20), status=S.IZPUSCEN)

    def test_s002_ac6_trener_vidi_enak_odstotek_in_pregled(self, _):
        lastnik = self.client.get(URL).context
        self.client.force_login(self.tomaz)
        odgovor = self.client.get(f"/plan/{self.ana.pk}/?teden=2026-12-07")
        self.assertEqual(odgovor.status_code, 200)
        self.assertEqual(odgovor.context["odstotek"], lastnik["odstotek"])
        self.assertEqual(odgovor.context["izpolnjevanje"], lastnik["izpolnjevanje"])
        self.assertContains(odgovor, povzetek("Opravljeno 1 od 2 (50 %)"), html=True)
        self.assertContains(odgovor, "<td>0 % (0 od 1)</td>", html=True)
        self.assertContains(odgovor, f'href="/plan/{self.ana.pk}/?teden=2026-10-19"')
        self.assertNotContains(odgovor, 'href="/plan/?teden=')

    def test_s002_ac6_brez_aktivnega_dostopa_trenerja_404(self, _):
        primeri = {
            "prehranski svetovalec": ("PREHRANSKI_SVETOVALEC", "AKTIVEN"),
            "preklican dostop": ("TRENER", "PREKLICAN"),
            "brez dostopa": None,
        }
        for opis, dostop in primeri.items():
            with self.subTest(opis):
                strokovnjak = uporabnik(f"s{len(opis)}")
                if dostop:
                    Dostop.objects.create(sportnik=self.ana, strokovnjak=strokovnjak, vrsta=dostop[0], status=dostop[1])
                self.client.force_login(strokovnjak)
                self.assertEqual(self.client.get(f"/plan/{self.ana.pk}/").status_code, 404)
