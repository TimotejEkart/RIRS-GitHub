"""MCP strežnik za aplikacijo KarRabimZaGym: agent bere vaje in tedenski plan ter dodaja in označuje planirane treninge.

Zagon (stdio): python streznik.py
"""

from datetime import date
from functools import cache
from pathlib import Path
from typing import Annotated, Literal

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations
from pydantic import BaseModel, Field

from odjemalec import NapakaApija, Odjemalec

KOREN = Path(__file__).resolve().parent.parent

streznik = MCPServer(
    "karrabim",
    instructions=(
        "Dostop do aplikacije KarRabimZaGym kot športnik (ločen račun za agenta). "
        "Pred dodajanjem planiranega treninga s seznam_vaj poišči id vaj. "
        "Teden se vedno začne v ponedeljek. Statusa nazaj v PLANIRAN ni mogoče nastaviti."
    ),
)


@cache
def odjemalec():
    return Odjemalec.iz_okolja()


def _klic(funkcija, *args):
    """Napako backenda vrne agentu kot ToolError z razlogom, da lahko popravi vnos."""
    try:
        return funkcija(*args)
    except NapakaApija as e:
        raise ToolError(f"backend je zavrnil zahtevo ({e.status}): {e.podatki}") from e
    except RuntimeError as e:
        raise ToolError(str(e)) from e


class PlaniranaVaja(BaseModel):
    vaja_id: Annotated[int, Field(ge=1, description="id vaje iz orodja seznam_vaj")]
    st_serij: Annotated[int, Field(ge=1, le=20, description="število serij (1–20)")]
    st_ponovitev: Annotated[int, Field(ge=1, le=100, description="število ponovitev v seriji (1–100)")]


@streznik.tool(annotations=ToolAnnotations(read_only_hint=True))
def seznam_vaj(
    isci: Annotated[str | None, Field(max_length=50, description="del imena vaje ali mišice, npr. 'počep' ali 'prsi'")] = None,
) -> list[dict]:
    """Vrne vaje v aplikaciji (id, ime, mišice). Uporabi, ko potrebuješ id vaje za planiran trening."""
    vaje = _klic(odjemalec().vaje)
    if isci:
        isci = isci.lower()
        vaje = [v for v in vaje if isci in v["ime"].lower() or any(isci in m["ime"].lower() for m in v["misice"])]
    return vaje


@streznik.tool(annotations=ToolAnnotations(read_only_hint=True))
def plan_tedna(
    teden: Annotated[date | None, Field(description="poljuben dan v tednu (LLLL-MM-DD); brez vrednosti tekoči teden")] = None,
) -> dict:
    """Vrne plan treningov agentovega športnika za teden: planirani treningi z vajami, statusom in povzetkom opravljeno/vsi."""
    return _klic(odjemalec().plan, teden.isoformat() if teden else None)


@streznik.tool(annotations=ToolAnnotations(read_only_hint=False, destructive_hint=False, idempotent_hint=False))
def dodaj_planiran_trening(
    datum: Annotated[date, Field(description="dan treninga (LLLL-MM-DD)")],
    vaje: Annotated[list[PlaniranaVaja], Field(min_length=1, max_length=20, description="vsaj ena vaja s serijami in ponovitvami")],
    naziv: Annotated[str, Field(max_length=50, description="kratek naziv, npr. 'noge' (neobvezno)")] = "",
) -> dict:
    """Doda planiran trening na izbran dan; trening dobi status PLANIRAN. Vrne ustvarjen trening z id-jem."""
    return _klic(odjemalec().dodaj_planirani_trening, datum.isoformat(), naziv.strip(), [v.model_dump() for v in vaje])


@streznik.tool(annotations=ToolAnnotations(read_only_hint=False, destructive_hint=False, idempotent_hint=True))
def oznaci_planiran_trening(
    planirani_trening_id: Annotated[int, Field(ge=1, description="id planiranega treninga iz orodja plan_tedna")],
    status: Annotated[Literal["OPRAVLJEN", "IZPUSCEN"], Field(description="nov status")],
) -> dict:
    """Označi planiran trening kot OPRAVLJEN ali IZPUSCEN."""
    return _klic(odjemalec().oznaci_planirani_trening, planirani_trening_id, status)


@streznik.resource(
    "karrabim://podatkovni-model",
    name="podatkovni-model",
    description="Podatkovni model aplikacije (entitete, polja, povezave) iz docs/03-podatkovni-model.md",
    mime_type="text/markdown",
)
def podatkovni_model() -> str:
    return (KOREN / "docs" / "03-podatkovni-model.md").read_text(encoding="utf-8")


@streznik.resource(
    "karrabim://pravila-plana",
    name="pravila-plana",
    description="Pravila tedenskega plana treningov (iz specifikacije 001), ki jih backend preverja",
    mime_type="text/markdown",
)
def pravila_plana() -> str:
    return (KOREN / "docs" / "specs" / "001-tedenski-plan" / "spec.md").read_text(encoding="utf-8")


if __name__ == "__main__":
    streznik.run()
