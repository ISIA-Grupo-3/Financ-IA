#!/usr/bin/env python3
"""
ddd-bdd-impact — Análisis de impacto de cambios de dominio DDD → BDD.

Dado un agregado, término, contexto o renombre, lista invariantes,
requisitos y escenarios afectados. Con --rename --apply propaga el
renombre por domain-model.yaml, requirements.yaml y *.feature.

Uso:
    ddd_bdd_impact.py --agregado Convenio
    ddd_bdd_impact.py --termino "Gastos administrativos"
    ddd_bdd_impact.py --contexto GestionFondos
    ddd_bdd_impact.py --renombrar Donante=Benefactor [--apply]

Las coincidencias "por texto" son candidatos que requieren revisión
manual (lección D4: la búsqueda léxica produce falsos positivos).
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import yaml

REQUISITO_TAG = re.compile(r"^@(RF|NFR)-\d{2}$")
AGG_TAG = re.compile(r"^@agg:(\S+)$")
BC_TAG = re.compile(r"^@bc:(\S+)$")


def parse_feature(path: Path):
    escenarios = []
    tags_pendientes: list[str] = []
    escenario = None
    for num, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        linea = raw.strip()
        if not linea or linea.startswith("#"):
            continue
        if linea.startswith("@"):
            tags_pendientes.extend(t for t in linea.split() if t.startswith("@"))
            escenario = None
            continue
        if linea.startswith("Funcionalidad:"):
            continue
        if linea.startswith("Escenario:"):
            escenario = {
                "archivo": path.name,
                "linea": num,
                "titulo": linea.split(":", 1)[1].strip(),
                "tags": list(tags_pendientes),
                "texto": [],
            }
            escenarios.append(escenario)
            tags_pendientes = []
            continue
        if escenario is not None:
            escenario["texto"].append(linea)
    return escenarios


def cargar(root: Path):
    specs = root / "docs" / "specs"
    dominio = yaml.safe_load((specs / "sdd" / "domain-model.yaml").read_text("utf-8"))
    reqs_doc = yaml.safe_load((specs / "sdd" / "requirements.yaml").read_text("utf-8"))
    escenarios = []
    for path in sorted((specs / "features").glob("*.feature")):
        escenarios.extend(parse_feature(path))
    return specs, dominio, reqs_doc, escenarios


def impacto_agregado(agg_id, dominio, reqs, escenarios):
    agg = next((a for a in dominio["agregados"] if a["id"] == agg_id), None)
    if agg is None:
        print(f"ERROR: agregado inexistente: {agg_id}")
        return 1

    print(f"== Impacto del agregado {agg_id} (contexto {agg['contexto']}) ==")
    print("\nInvariantes afectadas:")
    for inv in agg.get("invariantes", []):
        reqs_txt = ", ".join(inv.get("requisitos", [])) or "sin requisitos"
        print(f"  - {inv['id']}: {inv['enunciado'].strip()}  [{reqs_txt}]")

    print("\nRequisitos que declaran el agregado:")
    for rid, req in reqs.items():
        if agg_id in req.get("agregados", []):
            print(f"  - {rid}: {(req.get('requisito') or req.get('atributo', '')).strip()}")

    print("\nEscenarios etiquetados @agg:%s:" % agg_id)
    for esc in escenarios:
        if any(AGG_TAG.match(t) and AGG_TAG.match(t).group(1) == agg_id
               for t in esc["tags"]):
            print(f"  - {esc['archivo']}:{esc['linea']} {esc['titulo']}")

    patron = re.compile(rf"\b{re.escape(agg_id)}\b")
    print("\nCoincidencias por texto (candidatos, requieren revisión manual):")
    for esc in escenarios:
        if patron.search(" ".join(esc["texto"])):
            print(f"  - {esc['archivo']}:{esc['linea']} {esc['titulo']}")
    return 0


def impacto_termino(termino, dominio, reqs, escenarios):
    entrada = next((g for g in dominio["glosario"] if g["termino"] == termino), None)
    if entrada is None:
        print(f"ERROR: término fuera del lenguaje ubicuo: {termino}")
        return 1

    print(f"== Impacto del término '{termino}' ==")
    print(f"Definición: {' '.join(entrada['definicion'].split())}")

    print("\nRequisitos que declaran el término:")
    for rid, req in reqs.items():
        if termino in req.get("terminos", []):
            print(f"  - {rid}: {(req.get('requisito') or req.get('atributo', '')).strip()}")

    patron = re.compile(rf"\b{re.escape(termino)}\b", re.IGNORECASE)
    print("\nEscenarios que lo mencionan (por texto, revisión manual):")
    for esc in escenarios:
        if patron.search(" ".join(esc["texto"])):
            print(f"  - {esc['archivo']}:{esc['linea']} {esc['titulo']}")
    return 0


def impacto_contexto(ctx_id, dominio, reqs, escenarios):
    ctx = next((c for c in dominio["contextos"] if c["id"] == ctx_id), None)
    if ctx is None:
        print(f"ERROR: contexto inexistente: {ctx_id}")
        return 1

    print(f"== Impacto del contexto {ctx_id} ({ctx['nombre']}, {ctx['tipo']}) ==")
    print("\nAgregados del contexto:")
    for a in dominio["agregados"]:
        if a["contexto"] == ctx_id:
            print(f"  - {a['id']}")

    print("\nRequisitos que declaran el contexto:")
    for rid, req in reqs.items():
        if ctx_id in req.get("contexto", []):
            print(f"  - {rid}: {(req.get('requisito') or req.get('atributo', '')).strip()}")

    print("\nEscenarios etiquetados @bc:%s:" % ctx_id)
    for esc in escenarios:
        if any(BC_TAG.match(t) and BC_TAG.match(t).group(1) == ctx_id
               for t in esc["tags"]):
            print(f"  - {esc['archivo']}:{esc['linea']} {esc['titulo']}")
    return 0


def renombrar(viejo, nuevo, specs, dominio, escenarios, apply):
    """Renombra un agregado, contexto o término en toda la especificación."""
    es_agregado = any(a["id"] == viejo for a in dominio["agregados"])
    es_contexto = any(c["id"] == viejo for c in dominio["contextos"])
    es_termino = any(g["termino"] == viejo for g in dominio["glosario"])
    if not (es_agregado or es_contexto or es_termino):
        print(f"ERROR: '{viejo}' no es agregado, contexto ni término del glosario")
        return 1

    modo = "APLICANDO" if apply else "PLAN DE"
    print(f"{modo} renombre: {viejo} -> {nuevo}\n")
    print("Impacto antes del renombre:")
    if es_agregado:
        agg = next(a for a in dominio["agregados"] if a["id"] == viejo)
        print(f"  - Agregado {viejo} (contexto {agg['contexto']})")
        for inv in agg.get("invariantes", []):
            print(f"    - invariante {inv['id']}")
    elif es_contexto:
        print(f"  - Contexto {viejo}")
    else:
        print(f"  - Término del glosario: {viejo}")

    patron = re.compile(rf"\b{re.escape(viejo)}\b")
    archivos = [
        specs / "sdd" / "domain-model.yaml",
        specs / "sdd" / "requirements.yaml",
        *sorted((specs / "features").glob("*.feature")),
    ]
    print("\nArchivos con coincidencias:")
    total = 0
    for path in archivos:
        texto = path.read_text(encoding="utf-8")
        n = len(patron.findall(texto))
        if n:
            print(f"  - {path.relative_to(path.parents[3])}: {n} coincidencia(s)")
            total += n
            if apply:
                path.write_text(patron.sub(nuevo, texto), encoding="utf-8")
    print(f"\nTotal: {total} coincidencia(s)" + (" (aplicadas)" if apply else
                                                  " (dry-run; usar --apply)"))
    if apply:
        print("Ejecutar rtm-audit --write para regenerar la RTM y auditar.")
    return 0


def main():
    parser = argparse.ArgumentParser(description="Impacto DDD → BDD de FinancIA")
    parser.add_argument("--root", default=".", help="raíz del repositorio")
    parser.add_argument("--agregado", help="agregado a analizar")
    parser.add_argument("--termino", help="término del glosario a analizar")
    parser.add_argument("--contexto", help="bounded context a analizar")
    parser.add_argument("--renombrar", metavar="VIEJO=NUEVO",
                        help="renombre (con --apply lo aplica)")
    parser.add_argument("--apply", action="store_true",
                        help="aplica el renombre en los archivos")
    args = parser.parse_args()

    opciones = sum(bool(x) for x in (args.agregado, args.termino,
                                     args.contexto, args.renombrar))
    if opciones != 1:
        parser.error("indicar exactamente una de --agregado, --termino, "
                     "--contexto o --renombrar")

    root = Path(args.root).resolve()
    specs, dominio, reqs_doc, escenarios = cargar(root)
    reqs = {r["id"]: r for r in
            reqs_doc["requisitos_funcionales"] + reqs_doc["requisitos_no_funcionales"]}

    if args.agregado:
        sys.exit(impacto_agregado(args.agregado, dominio, reqs, escenarios))
    if args.termino:
        sys.exit(impacto_termino(args.termino, dominio, reqs, escenarios))
    if args.contexto:
        sys.exit(impacto_contexto(args.contexto, dominio, reqs, escenarios))
    if args.renombrar:
        viejo, _, nuevo = args.renombrar.partition("=")
        if not nuevo:
            parser.error("formato de renombre: VIEJO=NUEVO")
        sys.exit(renombrar(viejo, nuevo, specs, dominio, escenarios, args.apply))


if __name__ == "__main__":
    main()
