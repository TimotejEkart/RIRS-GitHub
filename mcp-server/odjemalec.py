"""HTTP odjemalec za JSON API backenda (/api/). Prijavi se z ločenim računom za agenta prek obstoječe prijave (/prijava/)."""

import os
import re

import httpx


class NapakaApija(Exception):
    """Napaka, ki jo vrne backend (status in sporočilo iz JSON odgovora)."""

    def __init__(self, status, podatki):
        self.status = status
        self.podatki = podatki
        super().__init__(f"{status}: {podatki}")


class Odjemalec:
    def __init__(self, url, uporabnik, geslo, transport=None):
        if not uporabnik or not geslo:
            raise RuntimeError("nastavi KARRABIM_AGENT_UPORABNIK in KARRABIM_AGENT_GESLO")
        self.url = url.rstrip("/")
        self.uporabnik = uporabnik
        self.geslo = geslo
        self.http = httpx.Client(base_url=self.url, timeout=15, transport=transport)
        self.prijavljen = False

    @classmethod
    def iz_okolja(cls):
        """Poverilnice samo iz okoljskih spremenljivk, nikoli iz repozitorija."""
        return cls(
            os.environ.get("KARRABIM_URL", "http://127.0.0.1:8000"),
            os.environ.get("KARRABIM_AGENT_UPORABNIK"),
            os.environ.get("KARRABIM_AGENT_GESLO"),
        )

    def _glave(self):
        # piškotke (seja, csrf) pošljemo sami, ker jih httpx ne doda vedno samodejno;
        # csrf žeton iz piškotka gre v glavo, referer je obvezen pri https
        piskotki = "; ".join(f"{k}={v}" for k, v in self.http.cookies.items())
        return {"Cookie": piskotki, "X-CSRFToken": self.http.cookies.get("csrftoken", ""), "Referer": f"{self.url}/prijava/"}

    def prijava(self):
        stran = self.http.get("/prijava/").text
        zeton = re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', stran)
        podatki = {"username": self.uporabnik, "password": self.geslo, "csrfmiddlewaretoken": zeton.group(1) if zeton else ""}
        odgovor = self.http.post("/prijava/", data=podatki, headers=self._glave())
        # uspešna prijava preusmeri, neuspešna znova izriše obrazec
        if odgovor.status_code != 302 or "sessionid" not in self.http.cookies:
            raise RuntimeError("prijava agenta ni uspela, preveri uporabniško ime in geslo")
        self.prijavljen = True

    def _zahteva(self, metoda, pot, **kwargs):
        if not self.prijavljen:
            self.prijava()
        odgovor = self.http.request(metoda, pot, headers=self._glave(), **kwargs)
        if odgovor.status_code == 401:
            # seja je potekla: ena ponovna prijava
            self.prijava()
            odgovor = self.http.request(metoda, pot, headers=self._glave(), **kwargs)
        try:
            podatki = odgovor.json()
        except ValueError:
            podatki = {"napaka": odgovor.text[:200]}
        if odgovor.status_code >= 400:
            raise NapakaApija(odgovor.status_code, podatki)
        return podatki

    def vaje(self):
        return self._zahteva("GET", "/api/vaje/")["vaje"]

    def plan(self, teden=None):
        return self._zahteva("GET", "/api/plan/", params={"teden": teden} if teden else None)

    def dodaj_planirani_trening(self, datum, naziv, vaje):
        return self._zahteva("POST", "/api/plan/treningi/", json={"datum": datum, "naziv": naziv, "vaje": vaje})

    def oznaci_planirani_trening(self, pk, status):
        return self._zahteva("POST", f"/api/plan/treningi/{pk}/status/", json={"status": status})
