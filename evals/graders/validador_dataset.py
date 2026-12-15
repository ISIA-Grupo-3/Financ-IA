"""Validador del Golden Dataset (EV-05, EV-06).

Verifica las 6 reglas globales de ``specs/008-pruebas-evals-graders/data-model.md``
sobre ``evals/golden/**/*.yaml``:

- R1: ids únicos y bien formados; ``categoria`` y ``dificultad`` del enum.
- R2: ``contexto.requisitos`` e ``invariantes`` existen en el SDD versionado
  (``docs/specs/sdd/requirements.yaml`` y ``domain-model.yaml``).
- R3: todo criterio declara ``verificacion`` del enum y un ``comando``
  verificable (ruta de prueba o script existente).
- R4: dataset con >= 20 tareas y >= 1 por cada una de las 4 categorías.
- R5: existen ``T-CTRL-01`` (esperado Pass) y ``T-CTRL-02`` (esperado Fail).
- R6: ``entrada.artefacto_candidato`` existe en disco cuando se declara.

Exit 0 si todo cumple; exit 2 con archivo, campo y razón en caso contrario.

Uso:

    .venv/bin/python evals/graders/validador_dataset.py
"""

from __future__ import annotations

import re
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parents[2]
GOLDEN = RAIZ / "evals" / "golden"
SDD_REQUISITOS = RAIZ / "docs" / "specs" / "sdd" / "requirements.yaml"
SDD_DOMINIO = RAIZ / "docs" / "specs" / "sdd" / "domain-model.yaml"

CATEGORIAS = {"regla_negocio", "defecto", "casos_borde", "refactor"}
DIFICULTADES = {"baja", "media", "alta"}
VERIFICACIONES = {
    "pytest",
    "grader_determinista",
    "esquema",
    "contrato",
    "heuristica",
    "juez",
}
PATRON_ID = re.compile(r"^T-[A-Za-z0-9-]+$")
MINIMO_TAREAS = 20


class ErroresDataset(Exception):
    """Colección de errores de validación con archivo, campo y razón."""


def _ids_sdd() -> tuple[set[str], set[str]]:
    requisitos_doc = yaml.safe_load(SDD_REQUISITOS.read_text(encoding="utf-8"))
    dominio_doc = yaml.safe_load(SDD_DOMINIO.read_text(encoding="utf-8"))
    requisitos: set[str] = set()
    for grupo in ("requisitos_funcionales", "requisitos_no_funcionales"):
        for item in requisitos_doc.get(grupo, []) or []:
            if item.get("id"):
                requisitos.add(str(item["id"]))
    invariantes: set[str] = set()
    for agregado in dominio_doc.get("agregados", []) or []:
        for inv in agregado.get("invariantes", []) or []:
            if inv.get("id"):
                invariantes.add(str(inv["id"]))
    return requisitos, invariantes


def _cargar_tareas() -> list[tuple[Path, dict]]:
    tareas: list[tuple[Path, dict]] = []
    for archivo in sorted(GOLDEN.rglob("*.yaml")):
        if archivo.name.startswith("_"):
            continue
        documento = yaml.safe_load(archivo.read_text(encoding="utf-8"))
        if not isinstance(documento, dict):
            raise ErroresDataset(f"{archivo}: no es un mapa YAML")
        tareas.append((archivo, documento))
    return tareas


def _validar_comando(comando: str) -> str | None:
    """El comando debe ser verificable automáticamente.

    - Comandos ``pytest``: deben referenciar al menos una ruta de prueba
      ``.py``. La ruta puede no existir todavía porque el artefacto candidato
      la crea (la ejecutabilidad es *post*-artefacto, contrato §R3).
    - Comandos ``python <script>``: el script debe existir en el repo (la
      infraestructura de verificación no la crea el artefacto).
    """

    if not comando or not comando.strip():
        return "comando vacío"
    if "pytest" in comando:
        rutas = [
            token
            for token in comando.split()
            if token.endswith(".py") and ("tests/" in token or "evals/" in token)
        ]
        if not rutas:
            return "el comando pytest no referencia ninguna prueba .py"
        return None
    if comando.startswith("python ") or comando.startswith(".venv/"):
        for token in comando.split()[1:]:
            ruta = RAIZ / token.replace("\\", "/")
            if ruta.suffix == ".py" and ruta.exists():
                return None
        return "ningún script del comando existe"
    return None  # comandos del pipeline (grader_determinista, juez, etc.)


def validar() -> list[str]:
    errores: list[str] = []
    ids_sdd, inv_sdd = _ids_sdd()
    tareas = _cargar_tareas()

    vistos: set[str] = set()
    por_categoria: dict[str, int] = {categoria: 0 for categoria in CATEGORIAS}

    for archivo, tarea in tareas:
        relativo = archivo.relative_to(RAIZ)

        # R1: id y enums
        id_tarea = tarea.get("id")
        if not id_tarea or not PATRON_ID.match(str(id_tarea)):
            errores.append(f"{relativo}: id inválido o ausente ({id_tarea!r})")
            id_tarea = None
        elif id_tarea in vistos:
            errores.append(f"{relativo}: id duplicado ({id_tarea})")
        else:
            vistos.add(id_tarea)

        categoria = tarea.get("categoria")
        if categoria not in CATEGORIAS:
            errores.append(f"{relativo}: categoria inválida ({categoria!r})")
        else:
            por_categoria[categoria] += 1

        dificultad = tarea.get("dificultad", "media")
        if dificultad not in DIFICULTADES:
            errores.append(f"{relativo}: dificultad inválida ({dificultad!r})")

        for campo in ("titulo", "enunciado", "esperado"):
            if not str(tarea.get(campo, "")).strip():
                errores.append(f"{relativo}: campo '{campo}' vacío")

        # R2: trazabilidad contra el SDD versionado
        contexto = tarea.get("contexto") or {}
        for requisito in contexto.get("requisitos", []) or []:
            if str(requisito) not in ids_sdd:
                errores.append(
                    f"{relativo}: requisito {requisito} no existe en "
                    "docs/specs/sdd/requirements.yaml"
                )
        for invariante in contexto.get("invariantes", []) or []:
            if str(invariante) not in inv_sdd:
                errores.append(
                    f"{relativo}: invariante {invariante} no existe en "
                    "docs/specs/sdd/domain-model.yaml"
                )
        if not (contexto.get("requisitos") or contexto.get("invariantes")):
            errores.append(f"{relativo}: contexto sin requisito ni invariante")
        if not (contexto.get("modulos") or []):
            errores.append(f"{relativo}: contexto.modulos vacío")

        # R3: criterios verificables
        criterios = tarea.get("criterios") or []
        if not criterios:
            errores.append(f"{relativo}: sin criterios de aceptación")
        ids_criterio: set[str] = set()
        for criterio in criterios:
            id_criterio = criterio.get("id")
            if not id_criterio or id_criterio in ids_criterio:
                errores.append(
                    f"{relativo}: id de criterio inválido o duplicado "
                    f"({id_criterio!r})"
                )
            else:
                ids_criterio.add(id_criterio)
            if not str(criterio.get("enunciado", "")).strip():
                errores.append(f"{relativo}: criterio {id_criterio} sin enunciado")
            if criterio.get("verificacion") not in VERIFICACIONES:
                errores.append(
                    f"{relativo}: criterio {id_criterio} con verificacion "
                    f"inválida ({criterio.get('verificacion')!r})"
                )
            razon = _validar_comando(str(criterio.get("comando", "")))
            if razon:
                errores.append(
                    f"{relativo}: criterio {id_criterio}: {razon}"
                )

        # R6: artefacto candidato existe
        entrada = tarea.get("entrada") or {}
        candidato = entrada.get("artefacto_candidato")
        if candidato:
            ruta = archivo.parent / candidato
            if not ruta.exists():
                errores.append(
                    f"{relativo}: artefacto_candidato no existe ({candidato})"
                )

    # R4: volumen y categorías
    if len(tareas) < MINIMO_TAREAS:
        errores.append(
            f"dataset: {len(tareas)} tareas (< {MINIMO_TAREAS} exigidas)"
        )
    for categoria, total in por_categoria.items():
        if total < 1:
            errores.append(f"dataset: categoría '{categoria}' sin tareas")

    # R5: tareas de control
    if "T-CTRL-01" not in vistos:
        errores.append("dataset: falta la tarea de control T-CTRL-01 (Pass)")
    if "T-CTRL-02" not in vistos:
        errores.append("dataset: falta la tarea de control T-CTRL-02 (Fail)")

    return errores


def main() -> int:
    try:
        tareas = _cargar_tareas()
    except ErroresDataset as exc:
        print(f"ERROR: {exc}")
        return 2
    errores = validar()
    categorias: dict[str, int] = {}
    for _, tarea in tareas:
        categorias[str(tarea.get("categoria"))] = (
            categorias.get(str(tarea.get("categoria")), 0) + 1
        )
    if errores:
        print(f"Dataset INVÁLIDO: {len(errores)} error(es)")
        for error in errores:
            print(f"  - {error}")
        return 2
    print(
        f"OK: dataset válido — tareas: {len(tareas)} (>= {MINIMO_TAREAS}), "
        f"categorías: {len(categorias)}/4 {categorias}, controles: 2"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
