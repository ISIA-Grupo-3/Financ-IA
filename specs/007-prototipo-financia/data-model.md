# Data Model: Prototipo funcional de FinancIA (Entregable 2)

**Feature**: `007-prototipo-financia` | **Date**: 2026-12-06

**Fuente**: `docs/specs/sdd/domain-model.yaml` (agregados, objetos de valor e
invariantes) y `docs/specs/sdd/requirements.yaml` (RF/NFR). Este documento es
el modelo físico de realización; no crea agregados ni términos nuevos.

## 1. Convenciones

- **Motor**: PostgreSQL 16 con `CREATE EXTENSION IF NOT EXISTS vector;`.
- **Esquemas por contexto**: `identidad`, `fondos`, `ejecucion`, `asistencia`,
  `normativa`, `rendicion` y `shared` (técnico).
- **Identificadores**: `uuid` generados con `gen_random_uuid()`.
- **Tenant**: `organizacion_id` obligatorio en toda tabla de negocio y tomado
  del token, nunca del cuerpo. RLS se activa en las tablas de negocio.
- **Dinero**: `numeric(14,2)` no negativo; se serializa como string decimal.
- **Fechas de negocio**: `date`; marcas técnicas: `timestamptz` en UTC.
- **Fronteras**: las FK existen solo dentro del mismo contexto. Las referencias
  entre contextos son por ID, sin FK, y se validan en la capa de aplicación
  (E2-03). La tabla `§11` lista esas referencias lógicas.
- **Inmutabilidad**: se implementa con triggers `BEFORE UPDATE OR DELETE` que
  lanzan excepción y con permisos de base que solo permiten `INSERT`/`SELECT`
  donde aplica.
- **Auditoría**: los triggers de inmutabilidad no impiden el anexado; la
  bitácora se escribe en la misma transacción del caso de uso.

**Nota de entidades**: `organizaciones` y `usuarios` materializan el tenant y
el shared kernel `OrganizacionId`/`UsuarioId` que el domain-model declara en
IdentidadAuditoria; no son agregados de negocio nuevos. `idempotency_keys`,
`outbox_eventos` y `eventos_consumidos` son tablas técnicas de soporte
(idempotencia, outbox y deduplicación), no agregados. `SaldoInforme` es un DTO
de lectura del Informe de ejecución, no una entidad persistida.

**Consistencia del tenant en tablas hijas**: las tablas hijas que llevan
`organizacion_id` denormalizado (`rubros`, `soportes`, `propuesta_campos`,
`citas`, `lineas_informe`) validan con un trigger `BEFORE INSERT/UPDATE` que el
valor coincide con el `organizacion_id` del padre. Así RLS puede filtrar por
una sola columna sin permitir cruces entre organizaciones.

**Objeto de valor no materializado**: `CondicionElegibilidad` del agregado
`Convenio` en `domain-model.yaml` no se materializa en este prototipo porque
ningún RF-01..RF-15 lo ejercita. No se crea una regla nueva; si una iteración
futura lo requiere, se agrega una columna `jsonb` y su contrato.

## 2. Mapa de esquemas y tablas

| Esquema | Contexto | Tablas |
| :--- | :--- | :--- |
| `identidad` | IdentidadAuditoria | `organizaciones`, `usuarios`, `registros_auditoria` |
| `fondos` | GestionFondos | `donantes`, `convenios`, `rubros` |
| `ejecucion` | EjecucionGastos | `gastos`, `soportes` |
| `asistencia` | AsistenciaIA | `propuestas_extraccion`, `propuesta_campos` |
| `normativa` | AsesoriaNormativa | `documentos_fuente`, `fragmentos`, `consultas_normativas`, `citas` |
| `rendicion` | RendicionCuentas | `informes_ejecucion`, `lineas_informe` |
| `shared` | Transversal (técnico) | `idempotency_keys`, `outbox_eventos`, `eventos_consumidos` |

## 3. Diagrama ER (Mermaid)

Las relaciones con línea continua son FK dentro del mismo contexto; las
relaciones punteadas son referencias lógicas entre contextos (sin FK).

```mermaid
erDiagram
    ORGANIZACIONES ||--o{ USUARIOS : "tiene"
    ORGANIZACIONES ||--o{ DONANTES : "posee"
    ORGANIZACIONES ||--o{ CONVENIOS : "agrupa"
    ORGANIZACIONES ||--o{ GASTOS : "agrupa"
    ORGANIZACIONES ||--o{ REGISTROS_AUDITORIA : "audita"
    ORGANIZACIONES ||--o{ CONSULTAS_NORMATIVAS : "consulta"
    DONANTES ||--o{ CONVENIOS : "financia"
    CONVENIOS ||--o{ RUBROS : "contiene"
    CONVENIOS ||..o{ GASTOS : "ejecuta (lógico)"
    RUBROS ||..o{ GASTOS : "imputa (lógico)"
    GASTOS ||--|| SOPORTES : "respalda"
    GASTOS ||..o| PROPUESTAS_EXTRACCION : "origina (lógico)"
    PROPUESTAS_EXTRACCION ||--o{ PROPUESTA_CAMPOS : "detalla"
    CONVENIOS ||..o{ INFORMES_EJECUCION : "rinde (lógico)"
    INFORMES_EJECUCION ||--o{ LINEAS_INFORME : "compone"
    DOCUMENTOS_FUENTE ||--o{ FRAGMENTOS : "versiona"
    CONSULTAS_NORMATIVAS ||--o{ CITAS : "cita"
    FRAGMENTOS ||--o{ CITAS : "fundamenta"

    ORGANIZACIONES {
        uuid id PK
        varchar nombre
        timestamptz created_at
    }
    USUARIOS {
        uuid id PK
        uuid organizacion_id FK
        varchar email
        varchar rol
        boolean activo
    }
    DONANTES {
        uuid id PK
        uuid organizacion_id
        char nit UK
        varchar tipo_donante
        varchar razon_social
    }
    CONVENIOS {
        uuid id PK
        uuid organizacion_id
        uuid donante_id FK
        numeric monto
        date vigencia_inicio
        date vigencia_fin
        numeric porcentaje_administrativo
        numeric ejecutado_administrativo
        integer version
    }
    RUBROS {
        uuid id PK
        uuid organizacion_id
        uuid convenio_id FK
        varchar codigo
        numeric tope
        numeric ejecutado
    }
    GASTOS {
        uuid id PK
        uuid organizacion_id
        uuid convenio_id
        uuid rubro_id
        numeric valor
        date fecha_soporte
        varchar estado
        text motivo_anulacion
    }
    SOPORTES {
        uuid id PK
        uuid organizacion_id
        uuid gasto_id FK
        varchar content_type
        bigint tamano_bytes
        char hash_sha256
    }
    PROPUESTAS_EXTRACCION {
        uuid id PK
        uuid organizacion_id
        uuid gasto_id
        varchar modelo
        varchar version_prompt
        numeric saldo_resultante
    }
    PROPUESTA_CAMPOS {
        uuid id PK
        uuid organizacion_id
        uuid propuesta_id FK
        varchar campo
        numeric confianza
    }
    DOCUMENTOS_FUENTE {
        uuid id PK
        varchar titulo
        integer version
        date vigente_desde
    }
    FRAGMENTOS {
        uuid id PK
        uuid documento_fuente_id FK
        varchar articulo
        text contenido
        vector embedding
    }
    CONSULTAS_NORMATIVAS {
        uuid id PK
        uuid organizacion_id
        text pregunta
        varchar estado_respuesta
        numeric umbral_relevancia
        numeric mejor_puntaje
    }
    CITAS {
        uuid id PK
        uuid organizacion_id
        uuid consulta_id FK
        uuid fragmento_id FK
        integer version_documento
        numeric puntaje
    }
    INFORMES_EJECUCION {
        uuid id PK
        uuid organizacion_id
        uuid convenio_id
        date fecha_corte
        numeric total
        char hash_pdf
    }
    LINEAS_INFORME {
        uuid id PK
        uuid organizacion_id
        uuid informe_id FK
        uuid gasto_id
        numeric valor
    }
    REGISTROS_AUDITORIA {
        uuid id PK
        uuid organizacion_id
        uuid usuario_id
        varchar actor_tipo
        varchar accion
        jsonb cambios
    }
```

## 4. IdentidadAuditoria (`identidad`)

### 4.1 `identidad.organizaciones`

| Columna | Tipo | Nulo | Clave/Índice | Restricción |
| :--- | :--- | :---: | :--- | :--- |
| `id` | `uuid` | No | PK | `DEFAULT gen_random_uuid()` |
| `nombre` | `varchar(200)` | No | — | `CHECK (length(btrim(nombre)) > 0)` |
| `created_at` | `timestamptz` | No | — | `DEFAULT now()` |

RLS: un usuario solo ve la organización de su claim `org`; el rol de sistema
(seed/migraciones) puede omitir la política.

### 4.2 `identidad.usuarios`

| Columna | Tipo | Nulo | Clave/Índice | Restricción |
| :--- | :--- | :---: | :--- | :--- |
| `id` | `uuid` | No | PK | `DEFAULT gen_random_uuid()` |
| `organizacion_id` | `uuid` | No | FK `organizaciones(id)`, IX | `ON DELETE RESTRICT` |
| `nombre` | `varchar(200)` | No | — | `CHECK (length(btrim(nombre)) > 0)` |
| `email` | `varchar(320)` | No | UK `(organizacion_id, email)` | Formato validado en aplicación |
| `rol` | `varchar(20)` | No | IX | `CHECK (rol IN ('tesorero', 'director', 'admin'))` |
| `activo` | `boolean` | No | — | `DEFAULT true` |
| `created_at` | `timestamptz` | No | — | `DEFAULT now()` |

Índices: `ix_usuarios_organizacion (organizacion_id)`,
`ux_usuarios_org_email (organizacion_id, email)`.

### 4.3 `identidad.registros_auditoria`

| Columna | Tipo | Nulo | Clave/Índice | Restricción |
| :--- | :--- | :---: | :--- | :--- |
| `id` | `uuid` | No | PK | `DEFAULT gen_random_uuid()` |
| `organizacion_id` | `uuid` | No | IX | Tenant; `ON DELETE RESTRICT` lógico |
| `usuario_id` | `uuid` | Sí | IX | Humano que actuó; nulo para `Agente`/`Sistema` |
| `actor_tipo` | `varchar(10)` | No | — | `CHECK (actor_tipo IN ('Humano', 'Agente', 'Sistema'))` |
| `accion` | `varchar(50)` | No | IX | `CHECK (length(btrim(accion)) > 0)` |
| `entidad` | `varchar(50)` | No | IX | Nombre del agregado o recurso |
| `entidad_id` | `uuid` | No | IX | ID del agregado afectado |
| `cambios` | `jsonb` | No | GIN | `DEFAULT '{}'`; solo IDs, campos y valores permitidos |
| `request_id` | `varchar(64)` | No | IX | Correlación de la petición |
| `trace_id` | `varchar(64)` | No | IX | Correlación de traza |
| `ocurrido_at` | `timestamptz` | No | IX | `DEFAULT now()` |

Índices: `ix_auditoria_org_fecha (organizacion_id, ocurrido_at DESC)`,
`ix_auditoria_entidad (entidad, entidad_id)`,
`ix_auditoria_accion (accion)`, `gin_auditoria_cambios (cambios)`.

**INV-AUD-01**: trigger `trg_auditoria_solo_anexado` rechaza `UPDATE` y
`DELETE`. Los permisos de la aplicación son `INSERT`/`SELECT`. `cambios` no
almacena contenido de documentos ni datos personales; para Donante guarda
`nit` y `razon_social` como datos de negocio, no como PII de logs.

## 5. GestionFondos (`fondos`)

### 5.1 `fondos.donantes`

| Columna | Tipo | Nulo | Clave/Índice | Restricción |
| :--- | :--- | :---: | :--- | :--- |
| `id` | `uuid` | No | PK | `DEFAULT gen_random_uuid()` |
| `organizacion_id` | `uuid` | No | IX | Tenant |
| `nit` | `char(10)` | No | UK `(organizacion_id, nit)` | `CHECK (nit ~ '^[0-9]{10}$')`; DV módulo 11 en dominio |
| `razon_social` | `varchar(200)` | No | — | `CHECK (length(btrim(razon_social)) > 0)` |
| `tipo_donante` | `varchar(50)` | No | — | `CHECK (length(btrim(tipo_donante)) > 0)`; el SDD no enumera valores |
| `created_at` | `timestamptz` | No | — | `DEFAULT now()` |
| `created_by` | `uuid` | No | — | Usuario que registra |

**INV-DON-01**: NIT único por organización y DV válido. El NIT se normaliza a
10 dígitos antes de persistir; el objeto de valor `NIT` valida el DV.

### 5.2 `fondos.convenios`

| Columna | Tipo | Nulo | Clave/Índice | Restricción |
| :--- | :--- | :---: | :--- | :--- |
| `id` | `uuid` | No | PK | `DEFAULT gen_random_uuid()` |
| `organizacion_id` | `uuid` | No | IX | Tenant |
| `donante_id` | `uuid` | No | FK `donantes(id)`, IX | `ON DELETE RESTRICT` |
| `nombre` | `varchar(200)` | No | — | `CHECK (length(btrim(nombre)) > 0)` |
| `monto` | `numeric(14,2)` | No | — | `CHECK (monto >= 0)` |
| `vigencia_inicio` | `date` | No | IX | — |
| `vigencia_fin` | `date` | No | IX | `CHECK (vigencia_inicio <= vigencia_fin)` |
| `porcentaje_administrativo` | `numeric(5,4)` | No | — | `DEFAULT 0.1000`; `CHECK (0 <= porcentaje_administrativo AND porcentaje_administrativo <= 1)` |
| `ejecutado_administrativo` | `numeric(14,2)` | No | — | `DEFAULT 0`; `CHECK (ejecutado_administrativo >= 0)` |
| `version` | `integer` | No | — | `DEFAULT 0`; `CHECK (version >= 0)`; bloqueo optimista (AD-06) |
| `created_at` | `timestamptz` | No | — | `DEFAULT now()` |
| `created_by` | `uuid` | No | — | Usuario que registra |

Restricción adicional:
`CHECK (ejecutado_administrativo <= round(monto * porcentaje_administrativo, 2))`
(INV-CON-04 en la base).

Índices: `ix_convenios_org (organizacion_id)`,
`ix_convenios_donante (organizacion_id, donante_id)`,
`ix_convenios_vigencia (vigencia_inicio, vigencia_fin)`.

### 5.3 `fondos.rubros`

| Columna | Tipo | Nulo | Clave/Índice | Restricción |
| :--- | :--- | :---: | :--- | :--- |
| `id` | `uuid` | No | PK | `DEFAULT gen_random_uuid()` |
| `organizacion_id` | `uuid` | No | IX | Tenant (denormalizado para RLS) |
| `convenio_id` | `uuid` | No | FK `convenios(id)`, IX | `ON DELETE RESTRICT` |
| `codigo` | `varchar(30)` | No | UK `(convenio_id, codigo)` | `CHECK (length(btrim(codigo)) > 0)` |
| `nombre` | `varchar(200)` | No | — | `CHECK (length(btrim(nombre)) > 0)` |
| `tope` | `numeric(14,2)` | No | — | `CHECK (tope >= 0)` |
| `ejecutado` | `numeric(14,2)` | No | — | `DEFAULT 0`; `CHECK (ejecutado >= 0)`; `CHECK (ejecutado <= tope)` |

**INV-CON-02**: `ejecutado <= tope` en la base y validación en el agregado.
**INV-CON-01**: la suma de topes ≤ `convenios.monto` se valida en el dominio y
en un trigger diferido `trg_verificar_suma_topes` que se ejecuta al final de la
transacción de alta/edición del Convenio.

Índices: `ix_rubros_convenio (convenio_id)`,
`ix_rubros_org (organizacion_id)`, `ux_rubros_codigo (convenio_id, codigo)`.

## 6. EjecucionGastos (`ejecucion`)

### 6.1 `ejecucion.gastos`

| Columna | Tipo | Nulo | Clave/Índice | Restricción |
| :--- | :--- | :---: | :--- | :--- |
| `id` | `uuid` | No | PK | `DEFAULT gen_random_uuid()` |
| `organizacion_id` | `uuid` | No | IX | Tenant |
| `convenio_id` | `uuid` | No | IX | Referencia lógica a `fondos.convenios` |
| `rubro_id` | `uuid` | Sí | IX | Referencia lógica a `fondos.rubros`; obligatorio al confirmar |
| `propuesta_id` | `uuid` | Sí | IX | Referencia lógica a `asistencia.propuestas_extraccion` |
| `valor` | `numeric(14,2)` | No | — | `CHECK (valor >= 0)` |
| `fecha_soporte` | `date` | No | IX | Fecha del Soporte; se compara con la vigencia |
| `proveedor_nombre` | `varchar(200)` | No | — | `CHECK (length(btrim(proveedor_nombre)) > 0)` |
| `proveedor_nit` | `char(10)` | No | IX | `CHECK (proveedor_nit ~ '^[0-9]{10}$')` |
| `es_administrativo` | `boolean` | No | — | `DEFAULT false` |
| `estado` | `varchar(20)` | No | IX | `DEFAULT 'Propuesto'`; `CHECK (estado IN ('Propuesto', 'Confirmado', 'Anulado'))` |
| `motivo_anulacion` | `text` | Sí | — | Obligatorio si `estado = 'Anulado'` |
| `confirmado_at` | `timestamptz` | Sí | — | Obligatorio si `estado <> 'Propuesto'` |
| `confirmado_por` | `uuid` | Sí | — | Humano que confirma |
| `anulado_at` | `timestamptz` | Sí | — | Obligatorio si `estado = 'Anulado'` |
| `anulado_por` | `uuid` | Sí | — | Humano que anula |
| `created_at` | `timestamptz` | No | — | `DEFAULT now()` |
| `created_by` | `uuid` | No | — | Usuario que registra |

Restricciones de coherencia:

```sql
CHECK (
  (estado = 'Propuesto' AND motivo_anulacion IS NULL
   AND confirmado_at IS NULL AND confirmado_por IS NULL
   AND anulado_at IS NULL AND anulado_por IS NULL)
  OR
  (estado = 'Confirmado' AND rubro_id IS NOT NULL
   AND confirmado_at IS NOT NULL AND confirmado_por IS NOT NULL
   AND motivo_anulacion IS NULL
   AND anulado_at IS NULL AND anulado_por IS NULL)
  OR
  (estado = 'Anulado' AND rubro_id IS NOT NULL
   AND confirmado_at IS NOT NULL AND confirmado_por IS NOT NULL
   AND motivo_anulacion IS NOT NULL AND length(btrim(motivo_anulacion)) > 0
   AND anulado_at IS NOT NULL AND anulado_por IS NOT NULL)
)
```

**INV-GAS-01**: un Gasto Confirmado exige Soporte, Imputación y fecha dentro de
la vigencia. La fecha y la vigencia se validan en el dominio contra
`fondos.convenios` (referencia lógica). **INV-GAS-02**: trigger
`trg_proteger_gasto` impide cambiar `valor`, `fecha_soporte`, `proveedor_*`,
`convenio_id`, `rubro_id` o `es_administrativo` cuando el estado es
`Confirmado`; solo permite pasar a `Anulado` con motivo. Un Gasto `Anulado` es
terminal.

Índices: `ix_gastos_org_estado (organizacion_id, estado)`,
`ix_gastos_convenio_rubro (convenio_id, rubro_id)`,
`ix_gastos_fecha_soporte (fecha_soporte)`,
`ix_gastos_propuesta (propuesta_id)`.

### 6.2 `ejecucion.soportes`

| Columna | Tipo | Nulo | Clave/Índice | Restricción |
| :--- | :--- | :---: | :--- | :--- |
| `id` | `uuid` | No | PK | `DEFAULT gen_random_uuid()` |
| `organizacion_id` | `uuid` | No | IX | Tenant |
| `gasto_id` | `uuid` | No | FK `gastos(id)`, UK | `ON DELETE RESTRICT`; un Soporte por Gasto |
| `nombre_archivo` | `varchar(255)` | No | — | `CHECK (length(btrim(nombre_archivo)) > 0)` |
| `content_type` | `varchar(50)` | No | — | `CHECK (content_type IN ('application/pdf', 'image/jpeg', 'image/png'))` |
| `tamano_bytes` | `bigint` | No | — | `CHECK (tamano_bytes > 0 AND tamano_bytes <= 10485760)` |
| `hash_sha256` | `char(64)` | No | IX | `CHECK (hash_sha256 ~ '^[0-9a-f]{64}$')` |
| `contenido` | `bytea` | No | — | PDF/JPG/PNG; nunca se registra en logs |
| `created_at` | `timestamptz` | No | — | `DEFAULT now()` |

**RF-03**: el límite es 10.485.760 bytes (10 MB) y los formatos son PDF, JPG y
PNG. Un archivo mayor o de otro formato produce `SOPORTE_INVALIDO` antes de
crear el Gasto.

Índices: `ux_soportes_gasto (gasto_id)`, `ix_soportes_hash (hash_sha256)`.

## 7. AsistenciaIA (`asistencia`)

### 7.1 `asistencia.propuestas_extraccion`

| Columna | Tipo | Nulo | Clave/Índice | Restricción |
| :--- | :--- | :---: | :--- | :--- |
| `id` | `uuid` | No | PK | `DEFAULT gen_random_uuid()` |
| `organizacion_id` | `uuid` | No | IX | Tenant |
| `gasto_id` | `uuid` | No | IX | Referencia lógica a `ejecucion.gastos` |
| `modelo` | `varchar(100)` | No | — | Modelo usado (p. ej. `gemini-3.5-flash-lite`) |
| `version_prompt` | `varchar(50)` | No | — | p. ej. `extraccion@1.0.0` |
| `convenio_propuesto_id` | `uuid` | Sí | IX | Referencia lógica a `fondos.convenios` |
| `rubro_propuesto_id` | `uuid` | Sí | IX | Referencia lógica a `fondos.rubros` |
| `saldo_resultante` | `numeric(14,2)` | Sí | — | `CHECK (saldo_resultante IS NULL OR saldo_resultante >= 0)` |
| `emitida_at` | `timestamptz` | No | IX | `DEFAULT now()` |

**INV-PRO-01**: trigger `trg_propuesta_inmutable` rechaza `UPDATE` y `DELETE`.
La propuesta guarda `modelo` y `version_prompt`; no tiene efecto hasta la
Confirmación humana. `saldo_resultante` es informativo y no descuenta nada.

Índices: `ix_propuestas_gasto (gasto_id)`,
`ix_propuestas_org_fecha (organizacion_id, emitida_at DESC)`.

### 7.2 `asistencia.propuesta_campos`

| Columna | Tipo | Nulo | Clave/Índice | Restricción |
| :--- | :--- | :---: | :--- | :--- |
| `id` | `uuid` | No | PK | `DEFAULT gen_random_uuid()` |
| `organizacion_id` | `uuid` | No | IX | Tenant |
| `propuesta_id` | `uuid` | No | FK `propuestas_extraccion(id)`, IX | `ON DELETE RESTRICT` |
| `campo` | `varchar(20)` | No | UK `(propuesta_id, campo)` | `CHECK (campo IN ('proveedor', 'nit', 'fecha', 'valor', 'items'))` |
| `valor` | `jsonb` | No | — | Valor extraído; `items` puede ser arreglo |
| `confianza` | `numeric(4,3)` | No | — | `CHECK (confianza >= 0 AND confianza <= 1)` |

**RF-04**: cada campo extraído tiene su Confianza entre 0 y 1. Trigger
`trg_propuesta_campo_inmutable` rechaza `UPDATE`/`DELETE` (INV-PRO-01).

Índices: `ix_propuesta_campos_propuesta (propuesta_id)`,
`ux_propuesta_campo (propuesta_id, campo)`.

## 8. AsesoriaNormativa (`normativa`)

### 8.1 `normativa.documentos_fuente`

| Columna | Tipo | Nulo | Clave/Índice | Restricción |
| :--- | :--- | :---: | :--- | :--- |
| `id` | `uuid` | No | PK | `DEFAULT gen_random_uuid()` |
| `titulo` | `varchar(300)` | No | UK `(titulo, version)` | `CHECK (length(btrim(titulo)) > 0)` |
| `tipo_fuente` | `varchar(50)` | No | IX | El SDD no enumera valores; se documenta el catálogo en el seed |
| `version` | `integer` | No | UK `(titulo, version)` | `CHECK (version >= 1)` |
| `vigente_desde` | `date` | No | IX | — |
| `hash_sha256` | `char(64)` | No | — | `CHECK (hash_sha256 ~ '^[0-9a-f]{64}$')` |
| `created_at` | `timestamptz` | No | — | `DEFAULT now()` |

**INV-DOC-01**: cada versión es una fila nueva e inmutable; trigger
`trg_documento_inmutable` rechaza `UPDATE`/`DELETE`. Los Fragmentos pertenecen
a una sola versión.

### 8.2 `normativa.fragmentos`

| Columna | Tipo | Nulo | Clave/Índice | Restricción |
| :--- | :--- | :---: | :--- | :--- |
| `id` | `uuid` | No | PK | `DEFAULT gen_random_uuid()` |
| `documento_fuente_id` | `uuid` | No | FK `documentos_fuente(id)`, IX | `ON DELETE RESTRICT` |
| `articulo` | `varchar(100)` | Sí | — | Artículo o numeral citado |
| `seccion` | `varchar(200)` | Sí | — | Sección o página |
| `contenido` | `text` | No | — | `CHECK (length(btrim(contenido)) > 0)` |
| `embedding` | `vector(768)` | No | HNSW | `vector_cosine_ops` |
| `orden` | `integer` | No | UK `(documento_fuente_id, orden)` | `CHECK (orden >= 1)` |
| `created_at` | `timestamptz` | No | — | `DEFAULT now()` |

Índices: `ix_fragmentos_documento (documento_fuente_id)`,
`ix_fragmentos_embedding USING hnsw (embedding vector_cosine_ops)`.
El corpus es global y de solo lectura para los usuarios; no lleva
`organizacion_id`.

### 8.3 `normativa.consultas_normativas`

| Columna | Tipo | Nulo | Clave/Índice | Restricción |
| :--- | :--- | :---: | :--- | :--- |
| `id` | `uuid` | No | PK | `DEFAULT gen_random_uuid()` |
| `organizacion_id` | `uuid` | No | IX | Tenant |
| `usuario_id` | `uuid` | Sí | IX | Autor de la consulta |
| `pregunta` | `text` | No | — | `CHECK (length(btrim(pregunta)) > 0)` |
| `respuesta` | `text` | Sí | — | Nula o mensaje sin conclusión si `SinFundamento` |
| `estado_respuesta` | `varchar(20)` | No | IX | `CHECK (estado_respuesta IN ('Fundamentada', 'SinFundamento'))` |
| `umbral_relevancia` | `numeric(4,3)` | No | — | `DEFAULT 0.750`; `CHECK (umbral_relevancia = 0.750)` |
| `mejor_puntaje` | `numeric(5,4)` | Sí | — | `CHECK (mejor_puntaje IS NULL OR (mejor_puntaje >= 0 AND mejor_puntaje <= 1))` |
| `modelo` | `varchar(100)` | No | — | Modelo usado |
| `created_at` | `timestamptz` | No | — | `DEFAULT now()` |

**INV-NOR-01** en la base:

```sql
CHECK (
  (estado_respuesta = 'Fundamentada'
   AND mejor_puntaje IS NOT NULL AND mejor_puntaje > 0.750)
  OR
  (estado_respuesta = 'SinFundamento'
   AND (mejor_puntaje IS NULL OR mejor_puntaje <= 0.750))
)
```

Además, el dominio exige al menos una Cita cuando el estado es `Fundamentada`;
un trigger diferido `trg_verificar_cita_fundamentada` lo comprueba al final de
la transacción.

Índices: `ix_consultas_org_fecha (organizacion_id, created_at DESC)`,
`ix_consultas_estado (estado_respuesta)`.

### 8.4 `normativa.citas`

| Columna | Tipo | Nulo | Clave/Índice | Restricción |
| :--- | :--- | :---: | :--- | :--- |
| `id` | `uuid` | No | PK | `DEFAULT gen_random_uuid()` |
| `organizacion_id` | `uuid` | No | IX | Tenant (denormalizado para RLS) |
| `consulta_id` | `uuid` | No | FK `consultas_normativas(id)`, IX | `ON DELETE RESTRICT` |
| `fragmento_id` | `uuid` | No | FK `fragmentos(id)`, IX | `ON DELETE RESTRICT` |
| `documento_fuente_id` | `uuid` | No | IX | Documento citado |
| `version_documento` | `integer` | No | — | `CHECK (version_documento >= 1)`; copia de la versión que originó la Cita |
| `articulo` | `varchar(100)` | Sí | — | Copia del Fragmento |
| `seccion` | `varchar(200)` | Sí | — | Copia del Fragmento |
| `fragmento_texto` | `text` | No | — | Snapshot del texto citado |
| `puntaje` | `numeric(5,4)` | No | — | `CHECK (puntaje > 0.750 AND puntaje <= 1)` |
| `created_at` | `timestamptz` | No | — | `DEFAULT now()` |

**INV-DOC-01**: `version_documento` conserva la versión del DocumentoFuente que
originó la Cita aunque se publique una versión nueva. `fragmento_texto` es un
snapshot para que la Cita sea verificable aunque el corpus evolucione.

Índices: `ix_citas_consulta (consulta_id)`,
`ix_citas_fragmento (fragmento_id)`,
`ux_citas_consulta_fragmento (consulta_id, fragmento_id)`.

## 9. RendicionCuentas (`rendicion`)

### 9.1 `rendicion.informes_ejecucion`

| Columna | Tipo | Nulo | Clave/Índice | Restricción |
| :--- | :--- | :---: | :--- | :--- |
| `id` | `uuid` | No | PK | `DEFAULT gen_random_uuid()` |
| `organizacion_id` | `uuid` | No | IX | Tenant |
| `convenio_id` | `uuid` | No | IX | Referencia lógica a `fondos.convenios` |
| `fecha_corte` | `date` | No | UK `(organizacion_id, convenio_id, fecha_corte)` | Fecha de corte del informe |
| `total` | `numeric(14,2)` | No | — | `CHECK (total >= 0)`; igual a la suma de líneas |
| `estado` | `varchar(20)` | No | — | `DEFAULT 'Emitido'`; `CHECK (estado = 'Emitido')` |
| `hash_pdf` | `char(64)` | No | IX | `CHECK (hash_pdf ~ '^[0-9a-f]{64}$')` |
| `pdf` | `bytea` | No | — | PDF generado; no se registra en logs |
| `emitido_at` | `timestamptz` | No | IX | `DEFAULT now()` |
| `created_by` | `uuid` | No | — | Usuario que genera |

**INV-INF-01**: trigger `trg_informe_inmutable` rechaza `UPDATE`/`DELETE`.
El total se calcula en el dominio al emitir y un trigger diferido
`trg_verificar_total_informe` comprueba `total = SUM(lineas_informe.valor)` al
final de la transacción.

Índices: `ix_informes_org_convenio (organizacion_id, convenio_id)`,
`ix_informes_fecha_corte (fecha_corte)`.

### 9.2 `rendicion.lineas_informe`

| Columna | Tipo | Nulo | Clave/Índice | Restricción |
| :--- | :--- | :---: | :--- | :--- |
| `id` | `uuid` | No | PK | `DEFAULT gen_random_uuid()` |
| `organizacion_id` | `uuid` | No | IX | Tenant |
| `informe_id` | `uuid` | No | FK `informes_ejecucion(id)`, IX | `ON DELETE RESTRICT` |
| `gasto_id` | `uuid` | No | IX | Referencia lógica a `ejecucion.gastos` |
| `rubro_id` | `uuid` | No | IX | Referencia lógica a `fondos.rubros` |
| `fecha_soporte` | `date` | No | — | — |
| `valor` | `numeric(14,2)` | No | — | `CHECK (valor >= 0)` |
| `proveedor_nombre` | `varchar(200)` | No | — | Snapshot para el PDF |
| `proveedor_nit` | `char(10)` | No | — | Snapshot para el PDF |
| `soporte_id` | `uuid` | No | — | Referencia lógica a `ejecucion.soportes` |
| `soporte_nombre_archivo` | `varchar(255)` | No | — | Snapshot del nombre del Soporte para el PDF |
| `soporte_hash_sha256` | `char(64)` | No | — | `CHECK (soporte_hash_sha256 ~ '^[0-9a-f]{64}$')`; snapshot de integridad |

**Regla de inclusión**: se incluyen Gastos con `estado = 'Confirmado'` y
`fecha_soporte <= fecha_corte`; se excluyen los `Anulado`. Los Saldos
disponibles del informe se calculan como `tope - SUM(valor de líneas del rubro
hasta la fecha de corte)`, no leyendo el `ejecutado` actual.

Índices: `ix_lineas_informe (informe_id)`,
`ux_lineas_informe_gasto (informe_id, gasto_id)`,
`ix_lineas_rubro (rubro_id)`.

## 10. Tablas técnicas (`shared`)

### 10.1 `shared.idempotency_keys`

| Columna | Tipo | Nulo | Clave/Índice | Restricción |
| :--- | :--- | :---: | :--- | :--- |
| `id` | `uuid` | No | PK | `DEFAULT gen_random_uuid()` |
| `organizacion_id` | `uuid` | No | UK `(organizacion_id, clave)` | Tenant |
| `usuario_id` | `uuid` | No | — | Autor |
| `clave` | `varchar(100)` | No | UK | `CHECK (length(btrim(clave)) > 0)` |
| `endpoint` | `varchar(200)` | No | — | Ruta lógica |
| `request_hash` | `char(64)` | No | — | SHA-256 del cuerpo normalizado |
| `response_status` | `integer` | No | — | `CHECK (response_status BETWEEN 100 AND 599)` |
| `response_body` | `jsonb` | No | — | Respuesta original |
| `created_at` | `timestamptz` | No | — | `DEFAULT now()` |
| `expires_at` | `timestamptz` | No | IX | `DEFAULT now() + interval '24 hours'` |

Índices: `ux_idempotency_org_clave (organizacion_id, clave)`,
`ix_idempotency_expira (expires_at)`.

### 10.2 `shared.outbox_eventos`

| Columna | Tipo | Nulo | Clave/Índice | Restricción |
| :--- | :--- | :---: | :--- | :--- |
| `id` | `uuid` | No | PK | `DEFAULT gen_random_uuid()` |
| `event_id` | `uuid` | No | UK | Identificador del evento |
| `event_type` | `varchar(50)` | No | IX | `CHECK (event_type IN ('GastoConfirmado', 'PropuestaEmitida'))` |
| `event_version` | `integer` | No | — | `DEFAULT 1`; `CHECK (event_version >= 1)` |
| `aggregate_type` | `varchar(50)` | No | — | `Gasto` o `PropuestaExtraccion` |
| `aggregate_id` | `uuid` | No | IX | ID del agregado |
| `organizacion_id` | `uuid` | No | IX | Tenant |
| `payload` | `jsonb` | No | — | Cuerpo del evento |
| `occurred_at` | `timestamptz` | No | IX | `DEFAULT now()` |
| `published_at` | `timestamptz` | Sí | IX | Nulo mientras no se publique |
| `attempts` | `integer` | No | — | `DEFAULT 0`; `CHECK (attempts >= 0)` |
| `last_error` | `text` | Sí | — | Último error de publicación |

Índices: `ux_outbox_event_id (event_id)`,
`ix_outbox_pendientes (published_at, occurred_at)`.

### 10.3 `shared.eventos_consumidos`

| Columna | Tipo | Nulo | Clave/Índice | Restricción |
| :--- | :--- | :---: | :--- | :--- |
| `consumer` | `varchar(50)` | No | PK compuesta | Nombre del consumidor |
| `event_id` | `uuid` | No | PK compuesta | Evento consumido |
| `organizacion_id` | `uuid` | No | IX | Tenant |
| `consumed_at` | `timestamptz` | No | — | `DEFAULT now()` |

**PK** `(consumer, event_id)` garantiza idempotencia de consumo (AD-03).

## 11. Referencias lógicas entre contextos (sin FK)

| Origen | Destino | Validación |
| :--- | :--- | :--- |
| `ejecucion.gastos.convenio_id` | `fondos.convenios.id` | Aplicación: existencia, tenant y vigencia. |
| `ejecucion.gastos.rubro_id` | `fondos.rubros.id` | Aplicación: pertenece al Convenio y tenant. |
| `ejecucion.gastos.propuesta_id` | `asistencia.propuestas_extraccion.id` | Aplicación: pertenece al Gasto y tenant. |
| `asistencia.propuestas_extraccion.gasto_id` | `ejecucion.gastos.id` | Aplicación: Gasto existente y tenant. |
| `asistencia.propuestas_extraccion.convenio_propuesto_id` | `fondos.convenios.id` | Aplicación: Convenio del tenant. |
| `asistencia.propuestas_extraccion.rubro_propuesto_id` | `fondos.rubros.id` | Aplicación: Rubro del Convenio. |
| `rendicion.informes_ejecucion.convenio_id` | `fondos.convenios.id` | Aplicación: Convenio del tenant. |
| `rendicion.lineas_informe.gasto_id` | `ejecucion.gastos.id` | Aplicación: Gasto Confirmado del Convenio y tenant. |
| `rendicion.lineas_informe.rubro_id` | `fondos.rubros.id` | Aplicación: Rubro del Convenio. |
| `rendicion.lineas_informe.soporte_id` | `ejecucion.soportes.id` | Aplicación: Soporte del Gasto. |
| `identidad.registros_auditoria.entidad_id` | Cualquier agregado | Aplicación: el campo `entidad` indica el tipo. |

## 12. Transiciones de estado

### Gasto

```text
(nuevo) --POST /gastos--> Propuesto
Propuesto --confirmación con invariantes OK--> Confirmado
Propuesto --confirmación con SOBRE_EJECUCION/FUERA_DE_VIGENCIA/LIMITE_ADMINISTRATIVO--> Propuesto
Confirmado --POST /gastos/{id}/anulacion con motivo--> Anulado
Confirmado --edición de valor/imputación--> rechazo GASTO_CONFIRMADO_INMUTABLE
Anulado --cualquier cambio--> rechazo (terminal)
```

### Informe de ejecución

```text
(nuevo) --POST /informes--> Emitido (inmutable)
```

### Consulta normativa

```text
(nuevo) --POST /consultas-normativas--> Fundamentada | SinFundamento (inmutable)
```

### Propuesta de extracción

```text
(nuevo) --extracción--> Emitida (inmutable; no tiene efecto hasta confirmación humana)
```

## 13. Invariantes y su realización

| Invariante | Realización en el modelo |
| :--- | :--- |
| INV-DON-01 | `donantes.nit` con `CHECK` de 10 dígitos, UK `(organizacion_id, nit)` y validación de DV en el objeto de valor `NIT`. |
| INV-CON-01 | Dominio + trigger diferido `trg_verificar_suma_topes` (`SUM(rubros.tope) <= convenios.monto`). |
| INV-CON-02 | `CHECK (rubros.ejecutado <= rubros.tope)` + validación en `Convenio.registrar_ejecucion`. |
| INV-CON-03 | Dominio compara `gastos.fecha_soporte` con `convenios.vigencia_inicio/fin`; prueba de borde exacto. |
| INV-CON-04 | `CHECK (convenios.ejecutado_administrativo <= round(monto * porcentaje_administrativo, 2))` + dominio. |
| INV-GAS-01 | `CHECK` de `gastos` exige `rubro_id`, `confirmado_at`, `confirmado_por` cuando `estado <> 'Propuesto'`; dominio valida Soporte y vigencia. |
| INV-GAS-02 | Trigger `trg_proteger_gasto` + estado terminal `Anulado`. |
| INV-PRO-01 | Triggers de inmutabilidad en `propuestas_extraccion` y `propuesta_campos`. |
| INV-NOR-01 | `CHECK` de coherencia en `consultas_normativas`, `citas.puntaje > 0.750`, trigger de al menos una Cita para `Fundamentada`. |
| INV-DOC-01 | `documentos_fuente` y `fragmentos` inmutables; `citas.version_documento` copia la versión. |
| INV-INF-01 | `informes_ejecucion` y `lineas_informe` inmutables; trigger diferido de total. |
| INV-AUD-01 | Trigger de solo anexado y permisos `INSERT`/`SELECT` en `registros_auditoria`. |

## 14. Campos restringidos canónicos

Esta tabla es la referencia para las citas de `tasks.md`. Cada campo con
restricción debe citarse como `data-model.md: <tabla>.<columna>`.

| Campo canónico | Tipo | Restricción canónica | Requisito/invariante |
| :--- | :--- | :--- | :--- |
| `donantes.nit` | `char(10)` | 10 dígitos; DV módulo 11; UK por organización | RF-01, INV-DON-01 |
| `donantes.tipo_donante` | `varchar(50)` | No vacío; catálogo no enumerado por el SDD | RF-01 |
| `convenios.monto` | `numeric(14,2)` | ≥ 0; suma de topes ≤ monto | RF-02, INV-CON-01 |
| `convenios.vigencia_inicio` | `date` | ≤ `vigencia_fin` | RF-07, INV-CON-03 |
| `convenios.vigencia_fin` | `date` | ≥ `vigencia_inicio` | RF-07, INV-CON-03 |
| `convenios.porcentaje_administrativo` | `numeric(5,4)` | 0..1; 0.1000 por defecto | RF-15, INV-CON-04 |
| `convenios.ejecutado_administrativo` | `numeric(14,2)` | ≥ 0; ≤ monto × porcentaje | RF-15, INV-CON-04 |
| `convenios.version` | `integer` | ≥ 0; bloqueo optimista | NFR-11, AD-06 |
| `rubros.tope` | `numeric(14,2)` | ≥ 0 | RF-02 |
| `rubros.ejecutado` | `numeric(14,2)` | ≥ 0; ≤ tope | RF-07, INV-CON-02, NFR-11 |
| `gastos.valor` | `numeric(14,2)` | ≥ 0 | RF-06, RF-15 |
| `gastos.fecha_soporte` | `date` | Dentro de la vigencia | RF-07, INV-CON-03 |
| `gastos.estado` | `varchar(20)` | Propuesto, Confirmado, Anulado | RF-06, RF-14, INV-GAS-02 |
| `gastos.motivo_anulacion` | `text` | No vacío si Anulado; nulo en otros estados | RF-14 |
| `soportes.content_type` | `varchar(50)` | PDF, JPEG o PNG | RF-03 |
| `soportes.tamano_bytes` | `bigint` | 1..10.485.760 | RF-03 |
| `propuesta_campos.confianza` | `numeric(4,3)` | 0..1 | RF-04 |
| `consultas_normativas.umbral_relevancia` | `numeric(4,3)` | Exactamente 0.750 | RF-09, INV-NOR-01 |
| `consultas_normativas.estado_respuesta` | `varchar(20)` | Fundamentada o SinFundamento | RF-08, RF-09 |
| `consultas_normativas.mejor_puntaje` | `numeric(5,4)` | 0..1; coherencia con estado | RF-09, INV-NOR-01 |
| `citas.puntaje` | `numeric(5,4)` | > 0.750 y ≤ 1 | RF-08, INV-NOR-01 |
| `citas.version_documento` | `integer` | ≥ 1; versión que originó la Cita | RF-10, INV-DOC-01 |
| `informes_ejecucion.fecha_corte` | `date` | Fecha del informe; UK por convenio | RF-11 |
| `informes_ejecucion.total` | `numeric(14,2)` | ≥ 0; igual a la suma de líneas | RF-11, INV-INF-01 |
| `lineas_informe.valor` | `numeric(14,2)` | ≥ 0 | RF-11, INV-INF-01 |
| `registros_auditoria.accion` | `varchar(50)` | No vacía | RF-13, INV-AUD-01 |
| `idempotency_keys.clave` | `varchar(100)` | No vacía; UK por organización | NFR-06, NFR-11 |
| `outbox_eventos.event_type` | `varchar(50)` | GastoConfirmado o PropuestaEmitida | RF-13, RF-11 |

## 15. Índices y capacidad

- **Índices de consulta**: gastos por organización/estado, por convenio/rubro y
  por fecha de soporte; auditoría por organización/fecha; informes por
  organización/convenio; consultas por organización/fecha.
- **Índice vectorial**: HNSW sobre `normativa.fragmentos.embedding` con
  `vector_cosine_ops`.
- **Capacidad estimada del piloto**: 50 ESAL × 200 gastos/año = 10.000
  gastos/año; soporte promedio 1 MB → ~10 GB/año; corpus de 500 documentos ×
  100 fragmentos × 768 dimensiones × 4 bytes ≈ 150 MB. El límite de 10 MB por
  soporte acota el peor caso.
- **Retención**: soportes y PDF se conservan mientras el Convenio esté activo y
  el tiempo que exija la ESAL; la bitácora es permanente. La política de
  respaldo se mide en NFR-07 (RPO ≤ 24 h, RTO ≤ 4 h).

## 16. Verificación del modelo

- El modelo se valida con migraciones Alembic aplicadas sobre PostgreSQL 16 con
  pgvector.
- Las restricciones `CHECK` y los triggers se prueban con SQL directo además de
  la API, para demostrar que la base también bloquea la sobre-ejecución y la
  edición de agregados inmutables.
- La tabla de campos restringidos de §14 se usa para verificar que cada campo
  tiene una tarea de implementación y una prueba.
