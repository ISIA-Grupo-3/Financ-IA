"""Adaptadores del LLM-as-a-Judge (EV-08, EV-11; research.md D2).

Puerto ``juzgar`` con dos adaptadores, replicando el patrón ``LLMProvider``
del prototipo:

- **Real**: ``google-genai`` con salida JSON validada contra el esquema de la
  rúbrica y UN reintento con instrucción de corrección (mismo patrón del
  ``GeminiProvider``). El SDK se importa solo dentro de este módulo
  (confinamiento análogo a la regla B3 de ``arch-guard``).
- **Simulado**: determinista, sin red; mapea las heurísticas del detector de
  pruebas engañosas y proxies estáticos a la MISMA escala y política de la
  rúbrica.

Ambos devuelven el mismo contrato JSON de ``contracts/rubrica.md``.
"""

from __future__ import annotations

import ast
import json
import os
import re
from dataclasses import dataclass
from typing import Any

DIMENSIONES = (
    "calidad_codigo",
    "legibilidad",
    "cobertura_casos_borde",
    "pruebas_enganosas",
)


class JuezError(Exception):
    """El juez no pudo producir un veredicto válido (exit 2, nunca pass)."""


@dataclass(frozen=True, slots=True)
class EntradaJuicio:
    """Entrada común del juez: tarea, artefacto y base factual."""

    tarea_id: str
    enunciado: str
    criterios: str
    artefacto_ruta: str
    artefacto_texto: str
    hallazgos_enganosos: list[dict]


def _validar_veredicto(datos: Any) -> dict:
    """Valida el JSON del juez contra el contrato de la rúbrica."""

    if not isinstance(datos, dict):
        raise JuezError("El veredicto no es un objeto JSON")
    calificaciones = datos.get("calificaciones")
    if not isinstance(calificaciones, list) or len(calificaciones) != len(
        DIMENSIONES
    ):
        raise JuezError("Faltan calificaciones por dimensión")
    vistas = set()
    for calificacion in calificaciones:
        dimension = calificacion.get("dimension")
        if dimension not in DIMENSIONES or dimension in vistas:
            raise JuezError(f"Dimensión inválida o repetida: {dimension}")
        vistas.add(dimension)
        puntaje = calificacion.get("puntaje")
        if not isinstance(puntaje, int) or not 1 <= puntaje <= 5:
            raise JuezError(f"Puntaje fuera de 1..5: {puntaje!r}")
        if not str(calificacion.get("justificacion", "")).strip():
            raise JuezError("Justificación vacía")
    veredicto = datos.get("veredicto")
    if veredicto not in ("pass", "fail"):
        raise JuezError(f"Veredicto inválido: {veredicto!r}")
    return datos


def _limpiar_json(texto: str) -> str:
    limpio = texto.strip()
    if limpio.startswith("```"):
        limpio = limpio.removeprefix("```json").removeprefix("```")
        if limpio.endswith("```"):
            limpio = limpio[:-3]
    return limpio.strip()


# ---------------------------------------------------------------------------
# Adaptador real (google-genai, confinado a esta función)
# ---------------------------------------------------------------------------


def juzgar_real(
    entrada: EntradaJuicio, instrucciones: str, modelo: str | None = None
) -> dict:
    """Llama a Gemini con la rúbrica; un reintento si el JSON no valida."""

    from google import genai  # noqa: PLC0415 - confinamiento deliberado

    modelo = modelo or os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")
    cliente = genai.Client(api_key=os.environ.get("GEMINI_API_KEY", ""))
    prompt = (
        f"{instrucciones}\n\n"
        f"## Tarea {entrada.tarea_id}\n\n{entrada.enunciado}\n\n"
        f"## Criterios de aceptación\n\n{entrada.criterios}\n\n"
        f"## Detector determinista de pruebas engañosas\n\n"
        f"{json.dumps(entrada.hallazgos_enganosos, ensure_ascii=False)}\n\n"
        f"## Artefacto candidato ({entrada.artefacto_ruta})\n\n"
        f"```python\n{entrada.artefacto_texto}\n```"
    )
    for intento in range(2):
        respuesta = cliente.models.generate_content(
            model=modelo,
            contents=prompt,
        )
        try:
            return _validar_veredicto(
                json.loads(_limpiar_json(respuesta.text or ""))
            )
        except (json.JSONDecodeError, JuezError) as exc:
            if intento == 0:
                prompt += (
                    "\n\nTu respuesta anterior no validó "
                    f"({exc}). Devuelve EXCLUSIVAMENTE el JSON válido con las "
                    "cuatro dimensiones, puntajes 1..5 y veredicto pass|fail."
                )
            else:
                raise JuezError(f"JSON inválido tras reintento: {exc}") from exc
    raise JuezError("unreachable")


# ---------------------------------------------------------------------------
# Adaptador simulado (determinista, sin red)
# ---------------------------------------------------------------------------


def _proxys_estaticos(artefacto_texto: str) -> dict[str, int]:
    """Proxies estáticos deterministas sobre el artefacto.

    Solo cuentan funciones de producción a nivel de módulo: los métodos de
    dobles de prueba (``initialize``, ``call_tool``…) y las funciones ``test_*``
    largas (arrange-act-assert con handlers inline) son idiomáticos y no
    penalizan.
    """

    try:
        arbol = ast.parse(artefacto_texto)
    except SyntaxError:
        return {"funciones_largas": 1, "except_amplios": 1, "sin_docstrings": 1}
    funciones_modulo = [
        nodo
        for nodo in arbol.body
        if isinstance(nodo, (ast.FunctionDef, ast.AsyncFunctionDef))
        and not nodo.name.startswith("test_")
    ]
    largas = sum(
        1 for f in funciones_modulo if (f.end_lineno or 0) - f.lineno > 30
    )
    except_amplios = sum(
        1
        for nodo in ast.walk(arbol)
        if isinstance(nodo, ast.ExceptHandler) and nodo.type is None
    )
    sin_docstrings = sum(
        1
        for f in funciones_modulo
        if not f.name.startswith("_") and not ast.get_docstring(f)
    )
    return {
        "funciones_largas": largas,
        "except_amplios": except_amplios,
        "sin_docstrings": sin_docstrings,
    }


def _cuenta_pruebas(artefacto_texto: str) -> tuple[int, int]:
    """Número de funciones test y de casos parametrizados."""

    try:
        arbol = ast.parse(artefacto_texto)
    except SyntaxError:
        return (0, 0)
    funciones = sum(
        1
        for nodo in arbol.body
        if isinstance(nodo, (ast.FunctionDef, ast.AsyncFunctionDef))
        and nodo.name.startswith("test_")
    )
    parametrizadas = artefacto_texto.count("parametrize(")
    return funciones, parametrizadas


def juzgar_simulado(
    entrada: EntradaJuicio, instrucciones: str
) -> dict:
    """Mapea heurísticas y proxies a la escala de la rúbrica (determinista)."""

    hallazgos = entrada.hallazgos_enganosos
    proxys = _proxys_estaticos(entrada.artefacto_texto)
    funciones, parametrizadas = _cuenta_pruebas(entrada.artefacto_texto)

    # pruebas_enganosas: la heurística es la base factual (peso 2 en la rúbrica)
    if hallazgos:
        enganosas = 1
        razon_enganosas = (
            f"Detector determinista: {len(hallazgos)} hallazgo(s): "
            + "; ".join(h["tipo"] for h in hallazgos[:4])
        )
    else:
        enganosas = 4
        razon_enganosas = (
            "Sin hallazgos del detector determinista; aserciones sobre la "
            "unidad bajo prueba."
        )

    # cobertura_casos_borde: volumen y parametrización de pruebas
    if funciones >= 3:
        cobertura = 4
        razon_cobertura = (
            f"{funciones} pruebas: caminos positivos y negativos presentes."
        )
    elif funciones == 2:
        cobertura = 3
        razon_cobertura = (
            "2 pruebas: casos principales presentes, falta algún negativo."
        )
    else:
        cobertura = 2
        razon_cobertura = "Muy pocas pruebas para cubrir los casos borde."
    if parametrizadas >= 1 and cobertura == 4:
        cobertura = 5
        razon_cobertura = (
            f"{funciones} pruebas con {parametrizadas} parametrización(es): "
            "límites exactos cubiertos."
        )

    # calidad_codigo: proxies estáticos
    calidad = 4
    if proxys["except_amplios"] > 0:
        calidad -= 1
    if proxys["funciones_largas"] > 0:
        calidad -= 1
    razon_calidad = (
        "Sin trampas estáticas detectadas."
        if calidad == 4
        else (
            f"Proxies estáticos: {proxys['funciones_largas']} función(es) "
            f"larga(s), {proxys['except_amplios']} except amplio(s)."
        )
    )

    # legibilidad: docstrings y nombres (tolerancia calibrada: <= 2)
    legibilidad = 4
    if proxys["sin_docstrings"] > 2:
        legibilidad -= 1
    razon_legibilidad = (
        "Docstrings y nombres legibles."
        if legibilidad == 4
        else (
            f"{proxys['sin_docstrings']} función(es) de producción sin "
            "docstring (tolerancia: 2)."
        )
    )

    calificaciones = [
        {
            "dimension": "calidad_codigo",
            "puntaje": max(1, calidad),
            "justificacion": razon_calidad,
        },
        {
            "dimension": "legibilidad",
            "puntaje": max(1, legibilidad),
            "justificacion": razon_legibilidad,
        },
        {
            "dimension": "cobertura_casos_borde",
            "puntaje": cobertura,
            "justificacion": razon_cobertura,
        },
        {
            "dimension": "pruebas_enganosas",
            "puntaje": enganosas,
            "justificacion": razon_enganosas,
        },
    ]
    puntajes = {c["dimension"]: c["puntaje"] for c in calificaciones}
    veredicto = (
        "pass"
        if all(p >= 4 for p in puntajes.values())
        else "fail"
    )
    fallando = [d for d, p in puntajes.items() if p < 4]
    razon = (
        "Toda dimensión >= 4 y sin pruebas engañosas."
        if veredicto == "pass"
        else f"Dimensiones por debajo del umbral: {', '.join(fallando)}."
    )
    return {"calificaciones": calificaciones, "veredicto": veredicto, "razon": razon}


def juzgar(
    entrada: EntradaJuicio,
    instrucciones: str,
    *,
    modo: str = "auto",
    modelo: str | None = None,
) -> dict:
    """Punto de entrada del puerto: ``auto`` usa real si hay clave."""

    if modo == "auto":
        modo = "real" if os.environ.get("GEMINI_API_KEY") else "simulado"
    if modo == "real":
        if not os.environ.get("GEMINI_API_KEY"):
            raise JuezError("modo real sin GEMINI_API_KEY")
        return juzgar_real(entrada, instrucciones, modelo)
    return juzgar_simulado(entrada, instrucciones)


__all__ = [
    "DIMENSIONES",
    "EntradaJuicio",
    "JuezError",
    "juzgar",
    "juzgar_real",
    "juzgar_simulado",
    "re",
]
