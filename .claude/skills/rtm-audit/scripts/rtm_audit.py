#!/usr/bin/env python3
"""
rtm-audit — Auditor determinista de la especificación SDD/BDD de FinancIA.

Reglas A1–A9 (ver SKILL.md). Genera la RTM (rtm.csv y rtm.md) desde las
etiquetas de los escenarios Gherkin: la RTM nunca se escribe a mano.

Uso:
    rtm_audit.py [--root DIR] [--write] [--json]

Código de salida: 0 si no hay errores, 1 si hay al menos uno.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import re
import sys
from pathlib import Path

import yaml

REQUISITO_TAG = re.compile(r"^@(RF|NFR)-\d{2}$")
AGG_TAG = re.compile(r"^@agg:(\S+)$")
BC_TAG = re.compile(r"^@bc:(\S+)$")
STEP_KEYWORDS = ("Dado", "Cuando", "Entonces", "Y", "E", "Pero")
# Números que no están pegados a una letra (excluye tokens como "k6",
# pero mantiene "5xx" o "AES-256").
NUMBER_TOKEN = re.compile(r"(?<![A-Za-zÁÉÍÓÚáéíóúÑñ])\d+(?:[.,]\d+)*")


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------

def error(regla: str, detalle: str, archivo: str = "-"):
    return {"regla": regla, "archivo": archivo, "detalle": detalle}


def extract_numbers(text: str) -> set[str]:
    """Extrae y normaliza números de un texto (métricas y escenarios).

    - Quita los tokens P95/P99 (no son valores).
    - Normaliza separadores de miles (1.000 -> 1000) y decimales (0,5 -> 0.5).
    """
    limpio = re.sub(r"[pP]9[59]", " ", text)
    out: set[str] = set()
    for tok in NUMBER_TOKEN.findall(limpio):
        if re.fullmatch(r"\d{1,3}(?:\.\d{3})+", tok):
            tok = tok.replace(".", "")
        out.add(tok.replace(",", "."))
    return out


# ---------------------------------------------------------------------------
# Parseo de archivos .feature
# ---------------------------------------------------------------------------

def parse_feature(path: Path):
    """Parser ligero de Gherkin en español. Devuelve (metadata, escenarios)."""
    meta = {"archivo": path.name, "language": None, "funcionalidad": None}
    escenarios = []
    tags_pendientes: list[str] = []
    escenario = None
    en_funcionalidad = False

    for num, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        linea = raw.strip()
        if not linea:
            continue
        if linea.startswith("#"):
            if re.match(r"#\s*language:\s*es\b", linea):
                meta["language"] = "es"
            continue
        if linea.startswith("@"):
            tags_pendientes.extend(t for t in linea.split() if t.startswith("@"))
            escenario = None
            continue
        if linea.startswith("Funcionalidad:"):
            meta["funcionalidad"] = linea.split(":", 1)[1].strip()
            en_funcionalidad = True
            continue
        if linea.startswith("Escenario:"):
            escenario = {
                "archivo": path.name,
                "linea": num,
                "titulo": linea.split(":", 1)[1].strip(),
                "tags": list(tags_pendientes),
                "pasos": [],
            }
            escenarios.append(escenario)
            tags_pendientes = []
            en_funcionalidad = False
            continue
        if escenario is not None:
            if any(linea.startswith(k + " ") for k in STEP_KEYWORDS):
                escenario["pasos"].append(linea)
            else:
                escenario["pasos"].append(("ERROR_SINTAXIS", linea))
        # Las líneas de descripción de la Funcionalidad (Como/Quiero/Para)
        # se permiten como texto libre antes del primer escenario.
        _ = en_funcionalidad

    return meta, escenarios


def load_features(features_dir: Path):
    metas, escenarios = [], []
    for path in sorted(features_dir.glob("*.feature")):
        meta, escs = parse_feature(path)
        metas.append(meta)
        escenarios.extend(escs)
    return metas, escenarios


# ---------------------------------------------------------------------------
# Reglas A1–A9
# ---------------------------------------------------------------------------

def regla_a1(metas, errores):
    for meta in metas:
        if meta["language"] != "es":
            errores.append(error("A1", "falta '# language: es'", meta["archivo"]))
        if not meta["funcionalidad"]:
            errores.append(error("A1", "falta encabezado 'Funcionalidad:'", meta["archivo"]))


def regla_a1_pasos(escenarios, errores):
    for esc in escenarios:
        if not esc["pasos"]:
            errores.append(error("A1", f"escenario '{esc['titulo']}' sin pasos", esc["archivo"]))
            continue
        for paso in esc["pasos"]:
            if isinstance(paso, tuple):
                errores.append(error(
                    "A1",
                    f"paso sin palabra clave Gherkin: '{paso[1]}'",
                    esc["archivo"],
                ))


def regla_a2(requisitos, cobertura, errores):
    for rid in requisitos:
        if not cobertura.get(rid):
            errores.append(error("A2", f"requisito {rid} sin escenarios"))


def regla_a3(escenarios, requisitos, errores):
    for esc in escenarios:
        reqs = [t[1:] for t in esc["tags"] if REQUISITO_TAG.match(t)]
        if not reqs:
            errores.append(error(
                "A3", f"escenario '{esc['titulo']}' sin etiqueta de requisito", esc["archivo"]))
            continue
        for rid in reqs:
            if rid not in requisitos:
                errores.append(error(
                    "A3", f"id de requisito inexistente @{rid}", esc["archivo"]))


def regla_a4(escenarios, agregados, contextos, errores):
    for esc in escenarios:
        for tag in esc["tags"]:
            m = AGG_TAG.match(tag)
            if m and m.group(1) not in agregados:
                errores.append(error(
                    "A4", f"agregado inexistente @agg:{m.group(1)}", esc["archivo"]))
            m = BC_TAG.match(tag)
            if m and m.group(1) not in contextos:
                errores.append(error(
                    "A4", f"contexto inexistente @bc:{m.group(1)}", esc["archivo"]))


def regla_a5(escenarios, rf, errores):
    for esc in escenarios:
        reqs = [rf[t[1:]] for t in esc["tags"]
                if REQUISITO_TAG.match(t) and t[1:] in rf]
        if not reqs:
            continue
        aggs_permitidos = {a for r in reqs for a in r.get("agregados", [])}
        bcs_permitidos = {c for r in reqs for c in r.get("contexto", [])}
        for tag in esc["tags"]:
            m = AGG_TAG.match(tag)
            if m and m.group(1) not in aggs_permitidos:
                errores.append(error(
                    "A5",
                    f"@agg:{m.group(1)} no está en los agregados de {esc['titulo']}",
                    esc["archivo"]))
            m = BC_TAG.match(tag)
            if m and m.group(1) not in bcs_permitidos:
                errores.append(error(
                    "A5",
                    f"@bc:{m.group(1)} no está en los contextos de {esc['titulo']}",
                    esc["archivo"]))


def regla_a6_requisitos(rf, contexto_de_agregado, errores):
    for rid, req in rf.items():
        for agg in req.get("agregados", []):
            ctx = contexto_de_agregado.get(agg)
            if ctx and ctx not in req.get("contexto", []):
                errores.append(error(
                    "A6",
                    f"{rid} usa el agregado {agg} (contexto {ctx}) sin declarar el contexto",
                ))


def regla_a6_escenarios(escenarios, rf, contexto_de_agregado, errores):
    for esc in escenarios:
        reqs = [rf[t[1:]] for t in esc["tags"]
                if REQUISITO_TAG.match(t) and t[1:] in rf]
        bcs = {BC_TAG.match(t).group(1) for t in esc["tags"] if BC_TAG.match(t)}
        bcs_declarados = bcs | {c for r in reqs for c in r.get("contexto", [])}
        for tag in esc["tags"]:
            m = AGG_TAG.match(tag)
            if not m:
                continue
            ctx = contexto_de_agregado.get(m.group(1))
            if ctx and ctx not in bcs_declarados:
                errores.append(error(
                    "A6",
                    f"{esc['titulo']}: @agg:{m.group(1)} (contexto {ctx}) sin @bc:{ctx}",
                    esc["archivo"],
                ))


def regla_a7(rf, glosario, errores):
    for rid, req in rf.items():
        for termino in req.get("terminos", []):
            if termino not in glosario:
                errores.append(error(
                    "A7", f"{rid}: término '{termino}' fuera del lenguaje ubicuo"))


def regla_a8(nfr, escenarios, cobertura, errores):
    texto_por_nfr: dict[str, str] = {}
    for esc in escenarios:
        for tag in esc["tags"]:
            m = REQUISITO_TAG.match(tag)
            if m and m.group(0)[1:] in nfr:
                rid = m.group(0)[1:]
                texto = " ".join(
                    p if isinstance(p, str) else p[1] for p in esc["pasos"])
                texto_por_nfr[rid] = texto_por_nfr.get(rid, "") + " " + texto

    for rid, req in nfr.items():
        metrica = req.get("metrica", "")
        condicion = req.get("condicion_medicion", "")
        if not any(ch.isdigit() for ch in metrica):
            errores.append(error("A8", f"{rid} sin números en su métrica"))
            continue
        if "atencia" in req.get("atributo", ""):
            if "P95" not in metrica or "P99" not in metrica:
                errores.append(error(
                    "A8", f"{rid} ({req.get('atributo')}) sin P95/P99 en la métrica"))
        esperados = extract_numbers(metrica) | extract_numbers(condicion)
        presentes = extract_numbers(texto_por_nfr.get(rid, ""))
        faltantes = esperados - presentes
        if faltantes:
            errores.append(error(
                "A8",
                f"{rid}: umbral(es) no verificado(s) en escenarios: "
                + ", ".join(sorted(faltantes)),
            ))


def generar_rtm(escenarios, rf, nfr):
    """Genera las filas de la RTM desde las etiquetas. Nunca a mano."""
    filas = []
    for esc in escenarios:
        aggs = [AGG_TAG.match(t).group(1) for t in esc["tags"] if AGG_TAG.match(t)]
        bcs = [BC_TAG.match(t).group(1) for t in esc["tags"] if BC_TAG.match(t)]
        reqs = [t[1:] for t in esc["tags"] if REQUISITO_TAG.match(t)]
        for rid in reqs:
            filas.append({
                "requisito": rid,
                "escenario": esc["titulo"],
                "archivo": esc["archivo"],
                "agregados": "; ".join(aggs) if aggs else "—",
                "contextos": "; ".join(bcs) if bcs else "—",
            })
    orden = {**{k: i for i, k in enumerate(rf)}, **{k: i for i, k in enumerate(nfr)}}
    filas.sort(key=lambda f: (orden.get(f["requisito"], 999), f["archivo"], f["escenario"]))
    return filas


def rtm_csv_text(filas) -> str:
    buf = io.StringIO()
    writer = csv.DictWriter(
        buf, fieldnames=["requisito", "escenario", "archivo", "agregados",
                         "contextos"], lineterminator="\n")
    writer.writeheader()
    writer.writerows(filas)
    return buf.getvalue()


def rtm_md_text(filas, rf, nfr, cobertura) -> str:
    lineas = [
        "# Matriz de trazabilidad (RTM) — FinancIA",
        "",
        "> Generada automáticamente por `.claude/skills/rtm-audit` (`--write`)",
        "> desde las etiquetas de `docs/specs/features/*.feature`.",
        "> **No editar a mano** (regla A9).",
        "",
        "## Resumen por archivo",
        "",
        "| Archivo .feature | Requisitos | Escenarios |",
        "| :--- | :--- | :--- |",
    ]
    por_archivo: dict[str, dict] = {}
    for fila in filas:
        info = por_archivo.setdefault(fila["archivo"], {"reqs": set(), "n": 0})
        info["reqs"].add(fila["requisito"])
        info["n"] += 1
    for archivo in sorted(por_archivo):
        info = por_archivo[archivo]
        reqs = sorted(info["reqs"], key=lambda r: (r.startswith("NFR"), r))
        lineas.append(
            f"| {archivo.replace('.feature', '')} | {', '.join(reqs)} | {info['n']} |")

    lineas += [
        "",
        "## Cobertura por requisito",
        "",
        "| Requisito | Descripción | Prioridad/Métrica | Escenarios |",
        "| :--- | :--- | :--- | :--- |",
    ]
    for rid, req in {**rf, **nfr}.items():
        desc = " ".join(str(req.get("requisito") or req.get("atributo", "")).split())
        extra = " ".join(str(req.get("prioridad") or req.get("metrica", "")).split())
        lineas.append(f"| {rid} | {desc} | {extra} | {len(cobertura.get(rid, []))} |")

    lineas += [
        "",
        "## Detalle (requisito → escenario)",
        "",
        "| Requisito | Escenario | Archivo | Agregados | Contextos |",
        "| :--- | :--- | :--- | :--- | :--- |",
    ]
    for fila in filas:
        lineas.append(
            f"| {fila['requisito']} | {fila['escenario']} | {fila['archivo']} "
            f"| {fila['agregados']} | {fila['contextos']} |")
    lineas.append("")
    return "\n".join(lineas)


def regla_a9(specs_dir, filas, write, errores):
    csv_path = specs_dir / "rtm.csv"
    nuevo = rtm_csv_text(filas)
    if write:
        csv_path.write_text(nuevo, encoding="utf-8")
        return
    if not csv_path.exists():
        errores.append(error("A9", "rtm.csv no existe; ejecutar con --write"))
        return
    actual = csv_path.read_text(encoding="utf-8").replace("\r\n", "\n")
    if actual != nuevo:
        errores.append(error(
            "A9", "rtm.csv desactualizada respecto a las etiquetas; regenerar con --write"))


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def audit(root: Path, write: bool):
    specs_dir = root / "docs" / "specs"
    dominio = yaml.safe_load((specs_dir / "sdd" / "domain-model.yaml").read_text("utf-8"))
    reqs_doc = yaml.safe_load((specs_dir / "sdd" / "requirements.yaml").read_text("utf-8"))

    contextos = {c["id"] for c in dominio["contextos"]}
    agregados = {a["id"]: a for a in dominio["agregados"]}
    contexto_de_agregado = {aid: a["contexto"] for aid, a in agregados.items()}
    glosario = {g["termino"] for g in dominio["glosario"]}

    rf = {r["id"]: r for r in reqs_doc["requisitos_funcionales"]}
    nfr = {r["id"]: r for r in reqs_doc["requisitos_no_funcionales"]}
    requisitos = {**rf, **nfr}

    metas, escenarios = load_features(specs_dir / "features")

    cobertura: dict[str, list] = {}
    for esc in escenarios:
        for tag in esc["tags"]:
            m = REQUISITO_TAG.match(tag)
            if m:
                cobertura.setdefault(m.group(0)[1:], []).append(esc)

    errores: list[dict] = []
    regla_a1(metas, errores)
    regla_a1_pasos(escenarios, errores)
    regla_a2(requisitos, cobertura, errores)
    regla_a3(escenarios, requisitos, errores)
    regla_a4(escenarios, agregados, contextos, errores)
    regla_a5(escenarios, rf, errores)
    regla_a6_requisitos(rf, contexto_de_agregado, errores)
    regla_a6_escenarios(escenarios, rf, contexto_de_agregado, errores)
    regla_a7(rf, glosario, errores)
    regla_a8(nfr, escenarios, cobertura, errores)

    filas = generar_rtm(escenarios, rf, nfr)
    regla_a9(specs_dir, filas, write, errores)

    if write:
        (specs_dir / "rtm.md").write_text(
            rtm_md_text(filas, rf, nfr, cobertura), encoding="utf-8")

    return errores, {
        "requisitos": len(requisitos),
        "rf": len(rf),
        "nfr": len(nfr),
        "escenarios": len(escenarios),
        "archivos": len(metas),
        "cobertura": sum(1 for r in requisitos if cobertura.get(r)) / len(requisitos),
        "filas_rtm": len(filas),
    }


def main():
    parser = argparse.ArgumentParser(description="Auditor SDD/BDD de FinancIA (A1–A9)")
    parser.add_argument("--root", default=".", help="raíz del repositorio")
    parser.add_argument("--write", action="store_true",
                        help="regenerar rtm.csv y rtm.md (resuelve A9)")
    parser.add_argument("--json", action="store_true", help="salida JSON")
    args = parser.parse_args()

    errores, stats = audit(Path(args.root).resolve(), args.write)

    if args.json:
        print(json.dumps({"errores": errores, "estadisticas": stats},
                         ensure_ascii=False, indent=2))
    else:
        for e in errores:
            print(f"[{e['regla']}] {e['archivo']}: {e['detalle']}")
        print(f"\nRequisitos: {stats['rf']} RF + {stats['nfr']} NFR "
              f"| Escenarios: {stats['escenarios']} en {stats['archivos']} archivos "
              f"| Cobertura: {stats['cobertura']:.0%} | Filas RTM: {stats['filas_rtm']}")
        print(f"Errores: {len(errores)}")
        if args.write:
            print("RTM regenerada: docs/specs/rtm.csv y docs/specs/rtm.md")

    sys.exit(1 if errores else 0)


if __name__ == "__main__":
    main()
