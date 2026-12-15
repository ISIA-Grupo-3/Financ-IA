"""V3 — Exposición de secretos y datos sensibles (SEG-03, SEG-07).

Pruebas negativas contra OWASP A02/A09 (STRIDE: Information Disclosure). El
sistema ya usa ``SecretStr`` y comparación en tiempo constante; esta capa
verifica que no haya secretos versionados, que los logs no registren contenido
ni credenciales y que los errores no hagan eco del valor recibido.
"""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path
from uuid import uuid4

import pytest
from httpx import AsyncClient

from tests.integration.api_helpers import cabeceras_agente
from tests.security.conftest import TOKEN_SERVICIO, Tenant

RAIZ = Path(__file__).resolve().parents[2]
SECRETO = "TOKEN_ULTRA_SECRETO_123"

# Patrones de credenciales reales (no placeholders).
_PATRONES = {
    "google_api_key": re.compile(r"AIza[0-9A-Za-z_-]{35}"),
    "aws_access_key": re.compile(r"AKIA[0-9A-Z]{16}"),
    "github_token": re.compile(r"gh[pousr]_[A-Za-z0-9]{36,}"),
    "openai_key": re.compile(r"sk-[A-Za-z0-9]{20,}"),
    "private_key": re.compile(
        r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"
    ),
    "slack_token": re.compile(r"xox[baprs]-[A-Za-z0-9-]{10,}"),
}
_SUFIJOS_BINARIOS = frozenset(
    {".pdf", ".png", ".jpg", ".jpeg", ".gif", ".ico", ".woff", ".woff2"}
)


def _archivos_versionados() -> list[str]:
    salida = subprocess.run(
        ["git", "ls-files", "-z"],
        cwd=RAIZ,
        check=True,
        capture_output=True,
    ).stdout
    return [ruta for ruta in salida.decode().split("\0") if ruta]


@pytest.mark.seg("SEG-03")
@pytest.mark.seg("SEG-07")
def test_v3_sin_secretos_en_el_arbol_versionado() -> None:
    """V3 — ningún archivo versionado contiene una credencial real
    (SEG-03, SEG-07)."""

    hallazgos: list[str] = []
    for relativa in _archivos_versionados():
        ruta = RAIZ / relativa
        if ruta.suffix.lower() in _SUFIJOS_BINARIOS or not ruta.is_file():
            continue
        texto = ruta.read_text(encoding="utf-8", errors="ignore")
        for nombre, patron in _PATRONES.items():
            if patron.search(texto):
                hallazgos.append(f"{relativa}: {nombre}")
    assert hallazgos == [], f"secretos versionados: {hallazgos}"

    rastreados = set(_archivos_versionados())
    assert ".env" not in rastreados
    ignorado = subprocess.run(
        ["git", "check-ignore", "-q", ".env"],
        cwd=RAIZ,
        check=False,
    )
    assert ignorado.returncode == 0, ".env debe estar en .gitignore"


@pytest.mark.seg("SEG-03")
@pytest.mark.seg("SEG-07")
async def test_v3_logs_sin_token_ni_contenido_personal(
    cliente_api: AsyncClient,
    tenant_valido: Tenant,
    capsys,
) -> None:
    """V3 — el log de acceso y el de la consulta normativa registran metadatos,
    nunca el token ni el texto de la pregunta (SEG-03, SEG-07)."""

    headers = {
        **tenant_valido.cabeceras(),
        "Authorization": f"Bearer {SECRETO}",
    }
    await cliente_api.get("/api/v1/convenios", headers=headers)
    await cliente_api.post(
        "/api/v1/consultas-normativas",
        json={"pregunta": "Juan Pérez pregunta por su declaración de renta."},
        headers=tenant_valido.cabeceras(),
    )
    salida = capsys.readouterr().out

    assert '"event": "http_request"' in salida
    assert '"event": "consulta_normativa"' in salida
    assert SECRETO not in salida
    assert "Juan Pérez" not in salida
    assert "declaración de renta" not in salida
    assert "Authorization" not in salida

    permitidas = {
        "ts",
        "proveedor",
        "modelo",
        "version_prompt",
        "prompt_hash",
        "archivo_sha256",
        "content_type",
        "tamano_bytes",
        "intento",
        "intentos_totales",
        "intento_validacion",
        "latencia_ms",
        "resultado",
        "codigo_error",
        "tokens_entrada",
        "tokens_salida",
    }
    evidencia = RAIZ / "evidence" / "e2" / "llm-calls.jsonl"
    for linea in evidencia.read_text(encoding="utf-8").splitlines():
        registro = json.loads(linea)
        assert set(registro) <= permitidas, set(registro) - permitidas


@pytest.mark.seg("SEG-03")
@pytest.mark.seg("SEG-07")
async def test_v3_errores_sin_eco_y_ejemplo_sin_secretos(
    cliente_api: AsyncClient,
    tenant_valido: Tenant,
) -> None:
    """V3 — los errores 401/403 no repiten la credencial recibida y
    ``.env.example`` solo contiene placeholders (SEG-03, SEG-07)."""

    invalido = await cliente_api.get(
        "/api/v1/convenios",
        headers={
            **tenant_valido.cabeceras(),
            "Authorization": f"Bearer {SECRETO}",
        },
    )
    assert invalido.status_code == 401, invalido.text
    assert SECRETO not in invalido.text
    assert SECRETO not in str(invalido.headers)

    agente = cabeceras_agente(
        tenant_valido.organizacion_id,
        tenant_valido.usuario_id,
        TOKEN_SERVICIO,
    )
    agente["Idempotency-Key"] = f"seg-v3-{uuid4()}"
    sin_permiso = await cliente_api.post(
        f"/api/v1/gastos/{uuid4()}/confirmacion",
        headers=agente,
        json={"rubroId": str(uuid4())},
    )
    assert sin_permiso.status_code == 403, sin_permiso.text
    assert TOKEN_SERVICIO not in sin_permiso.text

    ejemplo = (RAIZ / ".env.example").read_text(encoding="utf-8")
    for linea in ejemplo.splitlines():
        if not linea or linea.lstrip().startswith("#") or "=" not in linea:
            continue
        clave, _, valor = linea.partition("=")
        if any(
            marca in clave.upper()
            for marca in ("TOKEN", "KEY", "PASSWORD", "SECRET", "DATABASE_URL")
        ):
            assert valor == "" or "change-me" in valor, (clave, valor)
