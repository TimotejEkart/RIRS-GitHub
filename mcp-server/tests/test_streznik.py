"""Testi MCP strežnika brez backenda: http promet ponaredi httpx.MockTransport."""

import asyncio
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from mcp.server.mcpserver.exceptions import ToolError  # noqa: E402

import streznik  # noqa: E402
from odjemalec import NapakaApija, Odjemalec  # noqa: E402

PRIJAVA = '<input type="hidden" name="csrfmiddlewaretoken" value="zeton">'


def backend(zahteve, odgovori):
    """Ponaredek backenda: prijava uspe, odgovori za /api/ so v slovarju (metoda, pot) -> (status, json)."""

    def obdelaj(request):
        zahteve.append(request)
        pot = request.url.path
        if pot == "/prijava/" and request.method == "GET":
            return httpx.Response(200, text=PRIJAVA, headers={"set-cookie": "csrftoken=abc; Path=/"})
        if pot == "/prijava/":
            return httpx.Response(302, headers={"location": "/", "set-cookie": "sessionid=seja; Path=/"})
        status, telo = odgovori[(request.method, pot)]
        return httpx.Response(status, json=telo)

    return httpx.MockTransport(obdelaj)


class OdjemalecTest(unittest.TestCase):
    def test_brez_poverilnic_ne_zazene(self):
        with self.assertRaises(RuntimeError):
            Odjemalec("http://x", None, None)

    def test_prijava_poslje_csrf_in_sejo(self):
        zahteve = []
        o = Odjemalec("http://x", "agent", "geslo", backend(zahteve, {("GET", "/api/vaje/"): (200, {"vaje": []})}))
        self.assertEqual(o.vaje(), [])
        prijava, klic = zahteve[1], zahteve[2]
        self.assertIn(b"csrfmiddlewaretoken=zeton", prijava.content)
        self.assertIn("sessionid=seja", klic.headers["cookie"])
        self.assertEqual(klic.headers["x-csrftoken"], "abc")

    def test_neuspesna_prijava(self):
        def obdelaj(request):
            return httpx.Response(200, text=PRIJAVA)

        with self.assertRaises(RuntimeError):
            Odjemalec("http://x", "agent", "napacno", httpx.MockTransport(obdelaj)).vaje()

    def test_napaka_backenda(self):
        o = Odjemalec("http://x", "a", "g", backend([], {("POST", "/api/plan/treningi/"): (400, {"napaka": "neveljaven vnos"})}))
        with self.assertRaises(NapakaApija) as e:
            o.dodaj_planirani_trening("2026-12-11", "", [{"vaja_id": 1, "st_serij": 4, "st_ponovitev": 8}])
        self.assertEqual(e.exception.status, 400)


class OrodjaTest(unittest.TestCase):
    def setUp(self):
        self.zahteve = []
        odgovori = {
            ("GET", "/api/vaje/"): (200, {"vaje": [
                {"id": 1, "ime": "Počep", "misice": [{"ime": "kvadriceps", "tip": "GLAVNA"}]},
                {"id": 2, "ime": "Potisk s prsi", "misice": [{"ime": "prsne", "tip": "GLAVNA"}]},
            ]}),
            ("POST", "/api/plan/treningi/"): (201, {"id": 5, "status": "PLANIRAN"}),
        }
        o = Odjemalec("http://x", "a", "g", backend(self.zahteve, odgovori))
        zamenjava = mock.patch.object(streznik, "odjemalec", return_value=o)
        zamenjava.start()
        self.addCleanup(zamenjava.stop)

    def klic(self, orodje, argumenti):
        return asyncio.run(streznik.streznik.call_tool(orodje, argumenti))

    def test_orodja_in_viri_so_registrirani(self):
        orodja = {t.name for t in asyncio.run(streznik.streznik.list_tools())}
        self.assertEqual(orodja, {"seznam_vaj", "plan_tedna", "dodaj_planiran_trening", "oznaci_planiran_trening"})
        viri = {str(r.uri) for r in asyncio.run(streznik.streznik.list_resources())}
        self.assertIn("karrabim://podatkovni-model", viri)

    def test_seznam_vaj_isce_po_imenu_in_misici(self):
        self.assertIn('"Počep"', str(self.klic("seznam_vaj", {"isci": "kvadri"})))
        self.assertNotIn('"Počep"', str(self.klic("seznam_vaj", {"isci": "prsi"})))

    def test_dodaj_poslje_json(self):
        self.klic("dodaj_planiran_trening", {"datum": "2026-12-11", "vaje": [{"vaja_id": 1, "st_serij": 4, "st_ponovitev": 8}]})
        telo = json.loads(self.zahteve[-1].content)
        self.assertEqual(telo, {"datum": "2026-12-11", "naziv": "", "vaje": [{"vaja_id": 1, "st_serij": 4, "st_ponovitev": 8}]})

    def test_validacija_vhoda_pred_klicem_backenda(self):
        dobra = {"vaja_id": 1, "st_serij": 4, "st_ponovitev": 8}
        primeri = [
            ("dodaj_planiran_trening", {"datum": "2026-12-11", "vaje": []}),
            ("dodaj_planiran_trening", {"datum": "11. 12.", "vaje": [dobra]}),
            ("dodaj_planiran_trening", {"datum": "2026-12-11", "vaje": [dobra | {"st_serij": 21}]}),
            ("dodaj_planiran_trening", {"datum": "2026-12-11", "vaje": [dobra | {"st_ponovitev": 0}]}),
            ("oznaci_planiran_trening", {"planirani_trening_id": 1, "status": "PLANIRAN"}),
            ("oznaci_planiran_trening", {"planirani_trening_id": 0, "status": "OPRAVLJEN"}),
            ("plan_tedna", {"teden": "naslednji"}),
        ]
        for orodje, argumenti in primeri:
            with self.subTest(orodje=orodje, argumenti=argumenti), self.assertRaises(ToolError):
                self.klic(orodje, argumenti)
        self.assertEqual(self.zahteve, [])

    def test_vir_podatkovni_model(self):
        vsebina = asyncio.run(streznik.streznik.read_resource("karrabim://podatkovni-model"))
        self.assertIn("Podatkovni model", str(vsebina))



if __name__ == "__main__":
    unittest.main()
