"""PostToolUse hook: po urejanju datoteke zažene ruff (backend) ali eslint (frontend) samo na tej datoteki.

Napake izpiše na stderr in vrne kodo 2, da jih agent vidi in popravi.
"""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

KOREN = Path(os.environ.get("CLAUDE_PROJECT_DIR") or Path(__file__).resolve().parents[2])
BACKEND = KOREN / "backend"
FRONTEND = KOREN / "frontend"


def orodje(kandidati):
    """Prvo obstoječe orodje iz seznama poti ali imen na PATH."""
    for k in kandidati:
        if isinstance(k, Path):
            if k.exists():
                return str(k)
        elif shutil.which(k):
            return shutil.which(k)
    return None


def pozeni(ukaz, mapa):
    r = subprocess.run(ukaz, cwd=mapa, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, (r.stdout + r.stderr).strip()


def main():
    try:
        podatki = json.load(sys.stdin)
    except json.JSONDecodeError:
        return 0
    pot = (podatki.get("tool_input") or {}).get("file_path")
    if not pot:
        return 0
    datoteka = Path(pot).resolve()

    if datoteka.suffix == ".py" and BACKEND in datoteka.parents and "migrations" not in datoteka.parts:
        ruff = orodje([BACKEND / "venv" / "Scripts" / "ruff.exe", BACKEND / "venv" / "bin" / "ruff", "ruff"])
        if not ruff:
            return 0
        koda, izpis = pozeni([ruff, "check", "--fix", str(datoteka)], BACKEND)
    elif datoteka.suffix == ".js" and FRONTEND in datoteka.parents and not {"node_modules", "body-muscles"} & set(datoteka.parts):
        eslint = orodje([FRONTEND / "node_modules" / ".bin" / "eslint.cmd", FRONTEND / "node_modules" / ".bin" / "eslint"])
        if not eslint:
            return 0
        koda, izpis = pozeni([eslint, "--fix", str(datoteka)], FRONTEND)
    else:
        return 0

    if koda != 0:
        print(f"Lint napake v {datoteka.name}:\n{izpis}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
