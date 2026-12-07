# PL-09 — Salida para el donante y pantallas mínimas (C9)

- **Fecha:** 2026-12-07
- **Rama:** `entregable-2`
- **Misión:** C9 — PDF por convenio y fecha de corte, inmutabilidad
  (INV-INF-01), endpoints `POST /convenios/{id}/informes` y
  `GET /informes/{id}/pdf`, herramienta MCP `generar_informe`, y cuatro
  pantallas React con cliente Problem Details.
- **Fuente de verdad aplicada:** constitución v1.1.0, `domain-model.yaml`,
  `requirements.yaml`, `plan.md`, `data-model.md`, `contracts/` y
  `docs/e2/DECISIONES.md` (AD-01..AD-07).

## 1. Cambios de contrato (E2-02, antes del código)

- `contracts/openapi.yaml`: se añadió
  `POST /convenios/{convenioId}/informes` (`operationId:
  generarInformeDeConvenio`, permiso `informes:generate`) con el esquema
  `InformeConvenioCreate` (`fechaCorte`). Se conserva `POST /informes`
  (`convenioId` en el cuerpo) por compatibilidad con C8.
- `contracts/mcp-tools.md`: `generar_informe` ahora mapea a
  `POST /convenios/{convenioId}/informes` y `GET /informes/{informeId}/pdf`.
- `quickstart.md` paso 9.2: el comando usa el recurso anidado.

## 2. Parte A — Informe de ejecución

### Implementación

- `rendicion_cuentas/infrastructure/pdf.py`: encabezado con ESAL, convenio,
  donante y NIT, fecha de corte y fecha de emisión; líneas con fecha,
  proveedor, soporte (nombre + prefijo SHA-256), rubro (código + nombre) y
  valor; total; totales por rubro; tope, ejecutado y saldo por rubro;
  porcentaje administrativo pactado y ejecutado a la fecha de corte; huella
  SHA-256 del contenido de negocio y paginación.
- `rendicion_cuentas/application/generar_informe.py`: calcula la huella del
  contenido antes de generar el PDF, usa un único `emitido_at` para el PDF y
  para el agregado, y persiste el PDF inmutable con su `hash_pdf`.
- `api/composition.py`: `FuenteInformeAdapter` incorpora ESAL, donante, monto,
  porcentaje administrativo y ejecutado administrativo calculado con las
  líneas confirmadas hasta el corte (no con el `ejecutado` actual).
- `api/routers/informes.py`: `POST /convenios/{convenioId}/informes` además de
  `POST /informes`; `GET /informes/{informeId}/pdf` devuelve el mismo `bytea`
  persistido y la cabecera `X-Informe-Hash-Sha256`.
- `financia_mcp/tools/generar_informe.py`: apunta al endpoint anidado.

### Pruebas

- `tests/unit/test_c9_pdf_informe.py`: el PDF abre con `pypdf`, tiene al menos
  una página y contiene ESAL, convenio, donante, rubro, total, saldos,
  porcentaje administrativo y huella.
- `tests/integration/test_c9_informe_donante.py`: dos rubros, dos gastos
  confirmados dentro del corte y uno posterior; verifica total = suma de
  líneas, saldo por rubro, exclusión del gasto posterior, hash del PDF,
  páginas > 0, texto del PDF y repetición idempotente con el mismo archivo.
- Se actualizó `tests/contract/test_c8_mcp_tools.py` al nuevo endpoint del
  contrato MCP.

## 3. Parte B — SPA React

Pantallas:

1. `/convenios`: convenios y saldos por rubro, con barras de ejecución.
2. `/convenios/:convenioId`: detalle del convenio y gastos con su estado.
3. `/convenios/:convenioId/soportes/nuevo`: carga de soporte, propuesta de la
   IA con confianza por campo, corrección de rubro/valor y confirmación
   humana con saldo resultante.
4. `/normativa`: asistente normativo con estado, respuesta y citas
   verificables.

Cliente HTTP (`web/src/api/client.js`) con `ProblemaApi`, lectura de
`application/problem+json`, cabeceras de identidad del prototipo y traducción
de los códigos de negocio a español (`web/src/api/errores.js`). Para
`SOBRE_EJECUCION` la pantalla consulta el saldo real y lo muestra junto al
mensaje. CSS propio, sin librería de UI, con estados de carga y error en cada
pantalla. Prueba de humo: `web/src/tests/confirmacion.test.jsx`.

## 4. Verificación real

### 4.1 Stack

```text
$ docker compose up -d --build
 Image financia-web Built
 Image financia-api Built
 Image financia-mcp Built
 Container financia-db-1 Healthy
 Container financia-api-1 Healthy
 Container financia-web-1 Started
 Container financia-mcp-1 Started

$ curl http://localhost:8000/health
{"estado":"ok"}

$ curl http://localhost:8000/ready
{"estado":"listo","baseDatos":"ok","pgvector":"ok"}

$ curl -o NUL -w "%{http_code}" http://localhost:8080/
200
```

### 4.2 Pruebas backend

```text
$ .venv\Scripts\python.exe -m pytest -q
112 passed, 1 skipped, 1 warning in 27.01s
```

El skip es `tests/integration/test_c6_llm_real.py` (requiere
`RUN_LLM_TESTS=1`); no es una prueba de C9.

### 4.3 Pruebas frontend

```text
$ npm test
 ✓ src/tests/confirmacion.test.jsx (3 tests) 288ms
 Test Files  1 passed (1)
      Tests  3 passed (3)

$ npm run build
 ✓ 93 modules transformed.
 dist/assets/index-S866Sbw4.js  236.66 kB │ gzip: 74.06 kB
 ✓ built in 2.12s
```

### 4.4 Auditoría determinista

```text
$ .venv\Scripts\python.exe .claude\skills\rtm-audit\scripts\rtm_audit.py
Requisitos: 15 RF + 11 NFR | Escenarios: 42 en 10 archivos | Cobertura: 100% | Filas RTM: 42
Errores: 0
```

### 4.5 Recorrido real de 10 pasos (API, sin simular)

Se ejecutó con identidad de demostración por cabeceras
(`X-Organizacion-Id: 1111...`, `X-User-Id: 2222...`, `X-Rol: tesorero`),
porque el prototipo usa cabeceras y no JWT. Salida real:

```text
Paso 1: {'estado': 'ok'}
Paso 1 listo: {'estado': 'listo', 'baseDatos': 'ok', 'pgvector': 'ok'}
Paso 2: HTTP 201 {'id': '25895e63-363a-4081-837d-262fdbc10885', 'nit': '9012345686', 'razonSocial': 'Donante C9 Recorrido'}
Paso 3: HTTP 201 {'id': '6095fcc6-8e4a-4a35-a356-c1b4f723aacd', 'nombre': 'Convenio C9 Donante 123317', 'monto': '100000000.00', 'limiteAdministrativo': '10000000.00'}
Paso 3 rubros: {'MAT': ('9bb98f12-006b-43ad-b575-f58975ec837b', '60000000.00'), 'TRA': ('0893905c-6e2e-4945-a2a6-40da1bad2da9', '40000000.00')}
Paso 4 saldo inicial: {'tope': '60000000.00', 'ejecutado': '0.00', 'saldoDisponible': '60000000.00', 'limiteAdministrativo': '10000000.00'}
Paso 5: HTTP 201 {'id': '7a4c5cfe-eea0-4ed6-a136-be435ce37e5b', 'estado': 'Propuesto', 'valor': '500000.00', 'fechaSoporte': '2026-11-15'}
Paso 5 saldo sin cambio: 60000000.00
Paso 6 propuesta IA: {'modelo': 'gemini-3.5-flash-lite', 'versionPrompt': 'extraccion@1.0.0', 'campos': [('proveedor', 1.0), ('nit', 1.0), ('fecha', 1.0), ('valor', 1.0), ('items', 1.0)], 'rubroPropuesto': 'MAT', 'saldoResultante': '59500000.00'}
Paso 7: HTTP 200 {'estado': 'Confirmado', 'rubroId': '0893905c-6e2e-4945-a2a6-40da1bad2da9', 'valor': '500000.00', 'registroAuditoriaId': 'f29a0ec5-bb9e-4a6c-887c-79f0d3b8d07c'}
Paso 7 saldo resultante: 39500000.00 rubro: Transporte
Paso 8.1 sobre-ejecución: HTTP 409 {'codigo': 'SOBRE_EJECUCION', 'status': 409, 'detail': 'El Rubro UNI solo tiene 1000000.00 disponible; se intentó ejecutar 2500000.00'}
Paso 8.2 fuera de vigencia: HTTP 422 {'codigo': 'FUERA_DE_VIGENCIA', 'status': 422, 'detail': 'La fecha 2025-12-31 está fuera de la vigencia 2026-01-01–2026-12-31'}
Paso 8.3 límite administrativo: HTTP 422 {'codigo': 'LIMITE_ADMINISTRATIVO', 'status': 422, 'detail': 'El gasto administrativo deja 100000.01 sobre un límite de 100000.00 (10.00% del monto)'}
Paso 8.4 inmutable: HTTP 409 {'codigo': 'GASTO_CONFIRMADO_INMUTABLE', 'status': 409, 'detail': 'Un Gasto Confirmado o Anulado no se puede editar (INV-GAS-02)'}
Paso 9.1 auditoría: [('confirmar_gasto', 'Humano'), ('cargar_soporte', 'Humano')]
Paso 9.2 informe: {'id': '16e9b62d-fa9c-4130-9d2a-1a45d4cc3f72', 'total': '500000.00', 'sumaLineas': '500000.00', 'lineas': 1, 'hashPdf': '7293353cebbea55bd5d6fced6fddfa8847b892001c6c08075e1a336e13839a8c', 'saldos': [('MAT', '60000000.00', '0.00', '60000000.00'), ('TRA', '40000000.00', '500000.00', '39500000.00')]}
Paso 9.3 PDF: {'bytes': 4216, 'sha256': '7293353cebbea55bd5d6fced6fddfa8847b892001c6c08075e1a336e13839a8c', 'hashHeader': '7293353cebbea55bd5d6fced6fddfa8847b892001c6c08075e1a336e13839a8c', 'paginas': 1, 'contieneTotal': True, 'archivo': 'evidence/e2/c9-informe-donante.pdf'}
Paso 9.4 inmutabilidad: {'statusRepetido': 200, 'mismoId': True, 'mismoPdf': True}
```

### 4.6 PDF abierto y total contra la base

El PDF se abrió con el visor del sistema (Chrome) y se volvió a leer con
`pypdf`. Texto extraído (extracto real):

```text
Informe de ejecución para el donante
ESAL
Fundación Semilla Digital
Convenio
Convenio C9 Donante 123317 (ID 6095fcc6-8e4a-4a35-a356-c1b4f723aacd)
Donante
Donante C9 Recorrido - NIT 901234568-6
Monto del convenio
COP 100.000.000,00
Fecha de corte
2026-11-30
...
2026-11-15  Proveedor C9  factura-c9.pdf  TRA - Transporte  500.000,00
TOTAL 500.000,00
...
Tope, ejecutado y saldo disponible por rubro
MAT  Materiales  60.000.000,00  0,00  60.000.000,00
TRA  Transporte  40.000.000,00  500.000,00  39.500.000,00
Gastos administrativos
Porcentaje administrativo pactado: 10,00 % del monto del convenio (límite COP 10.000.000,00).
Gastos administrativos ejecutados a la fecha de corte: COP 0,00 ...
```

Consulta directa a PostgreSQL:

```text
$ docker compose exec -T db psql -U financia -d financia -c "SELECT i.id, i.total, COALESCE(SUM(l.valor),0) AS suma_lineas, COUNT(l.id) AS lineas FROM rendicion.informes_ejecucion i LEFT JOIN rendicion.lineas_informe l ON l.informe_id = i.id WHERE i.id = '16e9b62d-fa9c-4130-9d2a-1a45d4cc3f72' GROUP BY i.id, i.total;"

                  id                  |   total   | suma_lineas | lineas
--------------------------------------+-----------+-------------+--------
 16e9b62d-fa9c-4130-9d2a-1a45d4cc3f72 | 500000.00 |   500000.00 |      1
```

El total del PDF (`500.000,00`), el `total` del informe y la suma de líneas de
la base coinciden.

### 4.7 MCP

```text
$ python -m financia_mcp.cli list-tools
['registrar_gasto', 'consultar_saldo_rubro', 'listar_gastos', 'generar_informe', 'buscar_normativa']

$ call consultar_saldo_rubro
{'codigo': 'TRA', 'saldoDisponible': '39500000.00', 'version': 1, ...}

$ call generar_informe
{'informeId': '16e9b62d-fa9c-4130-9d2a-1a45d4cc3f72', 'total': '500000.00',
 'hashPdf': '7293353cebbea55bd5d6fced6fddfa8847b892001c6c08075e1a336e13839a8c',
 'pdfBase64 bytes': 4216}
```

### 4.8 Recorrido de la SPA

En el navegador integrado, con la identidad del seed:

1. `/convenios` mostró los convenios y los saldos por rubro sin errores de
   consola.
2. El detalle mostró gastos, estados y soportes.
3. `/convenios/{id}/soportes/nuevo` cargó un PDF, mostró la propuesta de la IA
   (campos y confianza), el saldo resultante y el botón de confirmar.
4. La confirmación de `125.000,00` en Transporte mostró
   `saldo disponible resultante: $ 39.375.000,00`.
5. `/normativa` con la pregunta
   "¿Qué entidades sin ánimo de lucro pueden solicitar la calificación al
   régimen tributario especial?" devolvió `Fundamentada`, mejor puntaje `0,79`
   y 2 citas verificables.

## 5. Ambigüedades y riesgos

- **Endpoint del informe:** la misión fija
  `POST /convenios/{id}/informes`, mientras el contrato de C8 solo tenía
  `POST /informes`. Se añadió el recurso anidado al contrato primero, se
  conservó `POST /informes` y se migró la herramienta MCP y el quickstart.
- **Autenticación:** el quickstart habla de JWT y `scripts/seed/seed_demo.py`,
  pero el prototipo usa cabeceras y `scripts/seed.py`. La SPA incluye una
  identidad de demostración editable (UUID de organización y usuario).
- **Pregunta del quickstart:** "¿Qué gastos admite el régimen tributario
  especial?" obtiene `SinFundamento` (mejor puntaje 0,68) con el corpus
  actual; es un comportamiento válido de INV-NOR-01, pero no ilustra una
  respuesta con citas. Para la demostración se usó una pregunta del corpus
  etiquetado, que devolvió `Fundamentada` con 2 citas.
- **Corpus:** la base local tenía un solo documento; se ejecutó
  `scripts/ingest_corpus.py` para restaurar los tres documentos y siete
  fragmentos del corpus versionado.
- **`items` de la propuesta:** el modelo devuelve objetos; la SPA los muestra
  como pares `clave: valor` en lugar de `[object Object]` (corregido durante
  la revisión visual).
