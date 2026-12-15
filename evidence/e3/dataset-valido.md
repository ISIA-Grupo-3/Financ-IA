# Golden Dataset válido (T023)

**Fecha**: 2026-12-15
**Comando**:

```bash
.venv/bin/python evals/graders/validador_dataset.py
```

**Salida** (exit 0):

```text
OK: dataset válido — tareas: 20 (>= 20), categorías: 4/4
{'casos_borde': 5, 'defecto': 6, 'refactor': 3, 'regla_negocio': 6},
controles: 2
```

## Lectura

- **EV-05**: 20 tareas de ingeniería sobre el propio sistema, cada una con
  identificador, categoría, enunciado, contexto (módulos + requisitos RF/NFR +
  invariantes INV existentes en el SDD versionado), criterios de aceptación
  exactos, entrada y artefacto esperado.
- **EV-06**: todos los criterios son verificables automáticamente (pytest,
  heurística o juez) con comando ejecutable; el validador fallaría con
  archivo, campo y razón ante cualquier criterio ambiguo o trazabilidad rota.
- Las 4 categorías exigidas por el curso: agregar regla de negocio (6),
  corregir defecto (4 + 2 controles), generar pruebas de casos borde (5),
  refactorizar un módulo (3).
- Controles: `T-CTRL-01` (esperado Pass) y `T-CTRL-02` (esperado Fail, prueba
  engañosa) validan el pipeline mismo.
