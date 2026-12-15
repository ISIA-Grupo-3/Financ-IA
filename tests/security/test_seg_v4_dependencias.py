"""V4 — Dependencias alucinadas o vulnerables (SEG-10).

Las pruebas invocan la lógica de ``scripts/auditar_dependencias.py`` (no la
reimplementan): anti-alucinación contra ``importlib.metadata`` y CVEs contra el
snapshot versionado en modo determinista (sin red).
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest
from scripts.auditar_dependencias import auditar

RAIZ = Path(__file__).resolve().parents[2]
SCRIPT = RAIZ / "scripts" / "auditar_dependencias.py"


@pytest.mark.seg("SEG-10")
def test_v4_requirements_resuelven_a_distribuciones_reales() -> None:
    """V4 — todo requirement declarado existe en el entorno y cumple su
    rango; un paquete inventado sería un hallazgo (SEG-10)."""

    informe = auditar(offline=True)
    assert informe["modo"] == "snapshot"
    assert informe["no_medido"] is False
    assert informe["paquetes_verificados"] >= 20
    tipos = {hallazgo["tipo"] for hallazgo in informe["hallazgos"]}
    assert "paquete_no_instalado" not in tipos
    assert "version_fuera_de_rango" not in tipos


@pytest.mark.seg("SEG-10")
def test_v4_sin_cves_conocidos_en_el_modo_disponible() -> None:
    """V4 — el modo offline (snapshot con fecha de corte) no reporta CVEs;
    el comando sale 0 y declara el modo usado (SEG-10)."""

    corrida = subprocess.run(  # noqa: S603
        [sys.executable, str(SCRIPT), "--offline", "--json"],
        cwd=RAIZ,
        capture_output=True,
        text=True,
        check=False,
    )
    assert corrida.returncode == 0, corrida.stderr
    informe = json.loads(corrida.stdout)
    assert informe["modo"] == "snapshot"
    assert informe["fecha_corte"]
    assert informe["no_medido"] is False
    assert not [
        hallazgo
        for hallazgo in informe["hallazgos"]
        if hallazgo["tipo"] in {"cve", "cve_snapshot"}
    ]
