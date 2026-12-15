# Seguridad — ANTES de los controles (Entregable 3, punto 3)

- **Fecha:** 2026-12-15
- **Comando:** `.venv/bin/python -m pytest tests/security -m seg -q`
- **Estado del código:** sin endurecer — `src/financia/api/deps.py::obtener_actor`
  acepta `X-Organizacion-Id`, `X-User-Id` y `X-Rol` sin validarlos contra
  `identidad.usuarios` (commit previo al control de membresía/rol de SEG-08).
- **Resultado:** `6 failed, 2 passed` — los ataques V1 triunfan contra el
  sistema sin endurecer; los controles existentes del agente (pruebas 7–8)
  se mantienen. (En esa corrida la batería V1 tenía 8 pruebas; la regresión
  SEG-12 se añadió después del endurecimiento.)

## Salida (resumen)

```text
FAILED tests/security/test_seg_v1_control_acceso.py::test_v1_lectura_cross_tenant_convenio
FAILED tests/security/test_seg_v1_control_acceso.py::test_v1_lectura_cross_tenant_gastos
FAILED tests/security/test_seg_v1_control_acceso.py::test_v1_lectura_cross_tenant_auditoria
FAILED tests/security/test_seg_v1_control_acceso.py::test_v1_confirmacion_cross_tenant
FAILED tests/security/test_seg_v1_control_acceso.py::test_v1_escalamiento_rol_por_cabecera
FAILED tests/security/test_seg_v1_control_acceso.py::test_v1_usuario_inexistente_en_organizacion
6 failed, 2 passed in 2.60s
```

## Lectura por ataque (qué triunfó y cómo)

| # | Ataque (V1) | Resultado sin endurecer | Evidencia cruda |
| :--- | :--- | :--- | :--- |
| 1 | Lectura cross-tenant de convenio: usuario registrado de la org A declara la org B en `X-Organizacion-Id` y pide `GET /convenios/{id}` | **200 OK** con el convenio completo de la víctima | `{"organizacionId":"<org B>","nombre":"Convenio de prueba","monto":"10000000.00",...,"saldoDisponible":"10000000.00"}` — `assert 200 == 401` |
| 2 | Listado cross-tenant de gastos | **200 OK** con los gastos de la víctima (valor, proveedor, NIT) | `{"items":[{"organizacionId":"<org B>",...,"valor":"1000000.00","proveedorNit":"8301145395",...}]}` |
| 3 | Lectura cross-tenant de la bitácora (RF-13) | **200 OK** con los registros de auditoría de la víctima (usuario, cambios) | `{"items":[{"usuarioId":"<usuario B>","accion":"registrar_gasto","cambios":{...}}]}` |
| 4 | **Confirmación cross-tenant**: el atacante confirma un gasto Propuesto de la org B | **200 OK — el gasto de la víctima queda `Confirmado` y `confirmadoPor` apunta al atacante** | `{"estado":"Confirmado",...,"confirmadoPor":"<usuario atacante>","saldoDisponible":"9000000.00"}` |
| 5 | Escalamiento de rol: tesorero registrado declara `X-Rol: admin` | **201 Created** — el rol de la cabecera manda sobre el registro | `assert 201 == 401` |
| 6 | Usuario fantasma: UUID válido no registrado en la organización | **200 OK** — cualquier UUID pasa por usuario | `assert 200 == 401` |
| 7 | Agente (token de servicio) con `X-Actor-Tipo: Humano` + `gastos:write` intenta confirmar | **403 SIN_PERMISO** (control existente, se mantiene) | passed |
| 8 | MCP `registrar_gasto` con `confirmar=true` como Agente | **403 SIN_PERMISO** sin llamar a la API (control existente) | passed |

## Interpretación

El vector V1 (OWASP A01, control de acceso roto) era **explotable de verdad**
en el prototipo: cualquier usuario registrado de una ESAL podía leer y
**modificar** la ejecución financiera de otra ESAL solo cambiando la cabecera
`X-Organizacion-Id`, escalar rol por cabecera y actuar como usuario
inexistente. Los ataques 1–6 son las vulnerabilidades reales H-1 (membresía
no validada) y H-2 (rol aceptado por cabecera) del modelado
(`specs/009-seguridad-codigo-ia/threat-model.md`, V1).

Los vectores V2 (inyección), V3 (secretos) y V4 (dependencias) se auditan con
sus baterías en `test_seg_v2_inyeccion.py`, `test_seg_v3_secretos.py`,
`test_seg_v4_dependencias.py` y `test_seg_v5_parametros.py`; su modo
"antes" usa controles deliberadamente relajados en fixture (declarados como
tal en cada docstring) porque el sistema ya los mitiga por diseño — con la
excepción de V4, donde la auditoría encontró la vulnerabilidad real
**CVE-2025-71176 / PYSEC-2026-1845 en pytest 8.4.2** (corregida actualizando a
pytest 9.2.0; ver `evidence/e3/dependencias-audit.md`).

El "después" de los ataques 1–6 está en `evidence/e3/seguridad-despues.md`.
