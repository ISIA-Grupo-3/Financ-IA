# 2. Resumen del Sistema y Prototipo

## 2.1 Qué es FinancIA

1. Copiloto de trazabilidad de fondos para entidades sin ánimo de lucro (ESAL) colombianas.
2. Registra cada gasto contra el convenio y el rubro del donante que lo financia.
3. Bloquea la sobre-ejecución y los gastos fuera de vigencia o sobre el límite administrativo (INV-CON-02, INV-CON-03 e INV-CON-04).
4. La IA, detrás de un puerto `LLMProvider`, propone la extracción de un soporte y su imputación; solo una persona confirma el gasto (constitución, principio III).
5. Responde consultas normativas con citas verificables y declara «Sin fundamento» si ningún fragmento supera 0,75 (INV-NOR-01).
6. Genera el informe de ejecución por convenio en PDF y expone cinco herramientas MCP con los mismos permisos e invariantes que la API.

## 2.2 Qué funciona hoy

Cada punto tiene una comprobación repetible. Las cifras proceden de `evidence/e2/`.

- **Donantes y convenios.** NIT de 9 dígitos con dígito de verificación módulo 11, único por organización (RF-01); convenios con rubros y topes (RF-02). Prueba: `tests/unit/test_rf01_nit.py`.
- **Confirmación con bloqueo.** Rechazo con `SOBRE_EJECUCION`, `FUERA_DE_VIGENCIA` y `LIMITE_ADMINISTRATIVO` (RF-07, RF-15). Con 50 confirmaciones simultáneas sobre un rubro con saldo para 10: 10 aceptadas, 40 `SOBRE_EJECUCION` y saldo final 0,00 (NFR-11). Prueba: `tests/integration/test_c5_invariantes.py`; medición: `evidence/e2/nfr11-concurrencia.md`.
- **Soporte y propuesta.** Un soporte PDF, JPG o PNG de hasta 10 MB crea un gasto Propuesto y una propuesta con Confianza por campo (RF-03, RF-04). La propuesta real de Gemini se registró en PL-08 y PL-09 (`evidence/e2/pl-09-c9-salida-donante.md`).
- **Consulta normativa.** En la corrida de PL-07: 9 de 9 respuestas Fundamentadas con cita y 4 de 4 SinFundamento fuera del corpus (RF-08, RF-09). Ficheros: `evidence/e2/pl-07-consultas.json` y `evidence/e2/pl-07-fuera-corpus.json`.
- **Servidor MCP.** `tools/list` devuelve exactamente cinco herramientas. Si el agente pide `confirmar=true`, recibe 403 `SIN_PERMISO` y no llama a la API (RF-12). Prueba: `tests/contract/test_c8_mcp_tools.py`.
- **Informe para el donante.** PDF por convenio y fecha de corte, con hash y total igual a la suma de líneas (RF-11). Artefacto: `evidence/e2/c9-informe-donante.pdf`.
- **Bitácora.** Registro de solo anexado con usuario, actor, acción y propuesta del agente (RF-13). Prueba: `tests/unit/test_rf13_auditoria.py`.
- **Resiliencia del LLM.** Esperas reales de 1,009 s, 2,015 s y 4,007 s entre reintentos, y circuito abierto tras el quinto fallo (NFR-06). Evidencia: `evidence/e2/nfr06-resiliencia.json`.
- **Latencia de la API.** 20,00 RPS sostenidos durante 600 s, P95 32,38 ms, P99 79,61 ms y 0 % de errores 5xx (NFR-01). Evidencia: `evidence/e2/load-nfr01-10min.md`.
- **Interfaz.** Cuatro pantallas React con errores en formato Problem Details, según PL-09 (`npm test`: 3 pruebas en verde). Esta sesión no volvió a ejecutar `npm test` porque Node.js no está instalado en el equipo.

## 2.3 Cómo se levanta en tres comandos

Desde la raíz del repositorio, en PowerShell:

```powershell
Copy-Item .env.example .env                  # solo la primera vez; luego completar GEMINI_API_KEY o usar LLM_MODE=simulated
docker compose up -d --build                 # levanta db, api, mcp y web
.venv\Scripts\python.exe scripts\seed.py     # siembra la organización de demostración
```

Verificado en esta sesión con el `.env` ya existente: `docker compose up -d --build` terminó con código 0 y los cuatro servicios quedaron `healthy`; `GET /health` devolvió `{"estado":"ok"}`; `GET /ready` devolvió `{"estado":"listo","baseDatos":"ok","pgvector":"ok"}`; el seed se ejecutó con código 0 desde el host; la web respondió 200 en `http://localhost:8080`. El seed debe lanzarse desde el host porque `scripts/seed.py` reemplaza el host `db` por `localhost` (límite L-05 en `06-limitaciones.md`).

## 2.4 Rama y repositorio

El código del Entregable 2 está en la rama `entregable-2` del repositorio `ISIA-Grupo-3/Financ-IA`: <https://github.com/ISIA-Grupo-3/Financ-IA/tree/entregable-2>. El último commit anterior a la sesión C13 es `841753d`. Esta entrega no incluye ningún `push`.
