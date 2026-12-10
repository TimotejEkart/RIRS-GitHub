import json
from datetime import date
from unittest import mock

from django.test import Client, TestCase

from treningi.models import Plan, PlaniranaVaja, PlaniraniTrening, Vaja
from uporabniki.models import Uporabnik

DANES = date(2026, 12, 9)
S = PlaniraniTrening.Status


def uporabnik(ime):
    return Uporabnik.objects.create_user(ime, f"{ime}@primer.si", "Geslo-12345", ime=ime.capitalize())


@mock.patch("treningi.plan.timezone.localdate", return_value=DANES)
class ApiTest(TestCase):
    def setUp(self):
        self.ana = uporabnik("ana")
        self.client.force_login(self.ana)
        self.pocep = Vaja.objects.create(ime="Počep")
        self.potisk = Vaja.objects.create(ime="Potisk s prsi")

    def post(self, url, podatki):
        return self.client.post(url, json.dumps(podatki), content_type="application/json")

    def planiran(self, sportnik, datum=date(2026, 12, 8), status=S.PLANIRAN):
        plan, _ = Plan.objects.get_or_create(sportnik=sportnik, teden_od=date(2026, 12, 7))
        p = PlaniraniTrening.objects.create(plan=plan, datum=datum, naziv="noge", status=status)
        PlaniranaVaja.objects.create(planirani_trening=p, vaja=self.pocep, st_serij=4, st_ponovitev=8)
        return p

    def test_neprijavljen_dobi_401(self, _):
        anonimen = Client()
        for url in ["/api/vaje/", "/api/plan/"]:
            with self.subTest(url=url):
                self.assertEqual(anonimen.get(url).status_code, 401)
        self.assertEqual(anonimen.post("/api/plan/treningi/", "{}", content_type="application/json").status_code, 401)

    def test_seznam_vaj(self, _):
        odgovor = self.client.get("/api/vaje/")
        self.assertEqual(odgovor.status_code, 200)
        self.assertCountEqual([v["ime"] for v in odgovor.json()["vaje"]], ["Počep", "Potisk s prsi"])

    def test_plan_tedna_vrne_samo_svoje_treninge(self, _):
        self.planiran(self.ana, status=S.OPRAVLJEN)
        self.planiran(uporabnik("bor"))
        podatki = self.client.get("/api/plan/?teden=2026-12-09").json()
        self.assertEqual(podatki["teden_od"], "2026-12-07")
        self.assertEqual((podatki["opravljeni"], podatki["vsi"]), (1, 1))
        self.assertEqual(podatki["treningi"][0]["vaje"][0], {"vaja_id": self.pocep.pk, "vaja": "Počep", "st_serij": 4, "st_ponovitev": 8})

    def test_plan_brez_tedna_je_tekoci_teden(self, _):
        self.assertEqual(self.client.get("/api/plan/").json()["teden_od"], "2026-12-07")

    def test_dodaj_planiran_trening(self, _):
        odgovor = self.post(
            "/api/plan/treningi/",
            {"datum": "2026-12-11", "naziv": "prsa", "vaje": [{"vaja_id": self.potisk.pk, "st_serij": 3, "st_ponovitev": 10}]},
        )
        self.assertEqual(odgovor.status_code, 201)
        p = PlaniraniTrening.objects.get(pk=odgovor.json()["id"])
        self.assertEqual(
            (p.plan.sportnik, p.plan.teden_od, p.datum, p.status), (self.ana, date(2026, 12, 7), date(2026, 12, 11), S.PLANIRAN)
        )
        self.assertEqual(str(p.vaje.get()), "Potisk s prsi 3 × 10")

    def test_dodaj_zavrne_neveljaven_vnos(self, _):
        dobra = {"vaja_id": self.pocep.pk, "st_serij": 4, "st_ponovitev": 8}
        primeri = {
            "brez vaj": {"datum": "2026-12-11", "vaje": []},
            "vaje niso seznam": {"datum": "2026-12-11", "vaje": "pocep"},
            "preveč serij": {"datum": "2026-12-11", "vaje": [dobra | {"st_serij": 21}]},
            "0 ponovitev": {"datum": "2026-12-11", "vaje": [dobra | {"st_ponovitev": 0}]},
            "neznana vaja": {"datum": "2026-12-11", "vaje": [dobra | {"vaja_id": 9999}]},
            "neveljaven datum": {"datum": "11. 12.", "vaje": [dobra]},
            "brez datuma": {"vaje": [dobra]},
        }
        for opis, podatki in primeri.items():
            with self.subTest(opis):
                self.assertEqual(self.post("/api/plan/treningi/", podatki).status_code, 400)
        self.assertEqual(self.client.post("/api/plan/treningi/", "ni json", content_type="application/json").status_code, 400)
        self.assertFalse(PlaniraniTrening.objects.exists())

    def test_status_opravljen_in_izpuscen(self, _):
        p = self.planiran(self.ana)
        odgovor = self.post(f"/api/plan/treningi/{p.pk}/status/", {"status": "OPRAVLJEN"})
        self.assertEqual(odgovor.status_code, 200)
        self.assertEqual(odgovor.json()["status"], "OPRAVLJEN")
        self.post(f"/api/plan/treningi/{p.pk}/status/", {"status": "IZPUSCEN"})
        p.refresh_from_db()
        self.assertEqual(p.status, S.IZPUSCEN)

    def test_status_planiran_ni_dovoljen(self, _):
        p = self.planiran(self.ana, status=S.OPRAVLJEN)
        for status in ["PLANIRAN", "neki", None]:
            with self.subTest(status=status):
                self.assertEqual(self.post(f"/api/plan/treningi/{p.pk}/status/", {"status": status}).status_code, 400)

    def test_tujega_planiranega_ni_mogoce_spremeniti(self, _):
        p = self.planiran(uporabnik("bor"))
        self.assertEqual(self.post(f"/api/plan/treningi/{p.pk}/status/", {"status": "OPRAVLJEN"}).status_code, 404)
        p.refresh_from_db()
        self.assertEqual(p.status, S.PLANIRAN)

    def test_napacna_metoda(self, _):
        self.assertEqual(self.client.post("/api/vaje/").status_code, 405)
        self.assertEqual(self.client.get("/api/plan/treningi/").status_code, 405)
