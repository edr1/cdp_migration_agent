# CDP → Trino Migration Agent

Agente de IA para migrar datos desde **Cloudera (origen: Hive / Impala)** hacia **Trino (destino: Iceberg)**,
pensado para ejecutarse en una **NVIDIA DGX Spark** usando **Nemotron 3.5 Lightning 30B-A3B** servido con **Ollama** en la DGX (NVIDIA NIM como alternativa).

> **Fase 1:** ambiente local de origen y destino en Docker + dataset sintético.
> **Fase 2:** motor agéntico de migración hacia VAST Database (ver [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)).

## Arquitectura

```
            red docker: cdp-migration-net
┌──────────── ORIGEN "Cloudera" ────────────┐     ┌──────────── DESTINO Trino ────────────┐
│ hms-postgres ── hive-metastore (9083)     │     │ trino (8080) ── catalogo "iceberg"    │
│                   │                       │     │    │                    │             │
│ hiveserver2 (10000)   impala* (21050)     │ ==> │ iceberg-postgres  seaweedfs S3 (8333) │
│   db_production / db_consulting (Parquet) │     │  (catalogo JDBC)     bucket warehouse │
└───────────────────────────────────────────┘     └───────────────────────────────────────┘
 * Impala es opcional (perfil "impala")
```

### ¿Por qué no la imagen oficial de Cloudera?
Cloudera no publica una imagen Docker gratuita de CDP; la antigua `cloudera/quickstart` (CDH 5) está
descontinuada y es **solo x86_64**, mientras que la DGX Spark es **ARM64 (Grace)**. Por eso el origen se
emula con los mismos motores open source que trae CDP Runtime:

| Componente CDP | Emulación local | Arquitecturas |
|---|---|---|
| Hive Metastore | `apache/hive` (metastore) + PostgreSQL | amd64 / arm64* |
| Hive (HiveServer2) | `apache/hive` (hiveserver2) | amd64 / arm64* |
| Impala | `apache/impala` (statestored, catalogd, impalad) | **solo amd64** |
| Hue | `gethue/hue` + PostgreSQL propio | ver nota** |

\*\* `gethue/hue` **solo se publica para amd64** (ningún tag, ni `4.11.0` ni `latest`, trae arm64). En ARM64
(DGX Spark) `make hue-up` detecta la arquitectura y compila Hue 4.11 desde el código fuente con
[`docker/cloudera/hue/Dockerfile.arm64`](docker/cloudera/hue/Dockerfile.arm64) (la primera vez tarda ~20-40 min;
después usa la caché). Alternativa rápida: la imagen amd64 bajo emulación QEMU
(`docker run --privileged --rm tonistiigi/binfmt --install amd64` y
`DOCKER_DEFAULT_PLATFORM=linux/amd64 make hue-up HUE_DOCKERFILE=Dockerfile`),
más lenta en ejecución.

### Almacenamiento S3 del destino: SeaweedFS (no MinIO)
MinIO retiró sus imágenes `minio/minio` y `minio/mc` de Docker Hub y Quay ya no permite descargas anónimas
(error `pull access denied for minio/minio`). El destino usa **SeaweedFS** (`chrislusf/seaweedfs`, Apache 2.0,
multi-arch) como almacenamiento compatible S3; el bucket lo crea `s3-init` con `aws-cli`.
Credenciales en `.env` (`S3_ACCESS_KEY` / `S3_SECRET_KEY`).

\* Verifica la disponibilidad arm64 de `apache/hive:${HIVE_VERSION}` en la DGX Spark (`docker manifest inspect apache/hive:4.0.1`).

Hive e Impala comparten el **mismo Hive Metastore** (igual que en CDP), así que las tablas de
`db_consulting` creadas vía HiveServer2 son visibles en Impala. En la DGX Spark puedes omitir Impala:
el agente leerá ambas bases por HiveServer2.

## Esquema de origen

DDL en [`sql/source/`](sql/source):

| Base | Tabla | Motor original | Filas (scale=1) |
|---|---|---|---|
| `db_production` | `cat_certificacion_valor_sensor` | Hive | 6 |
| `db_production` | `tbl_certificacion_logs` | Hive | 20,000 |
| `db_production` | `vw_certificacion_logs` | Hive | 20,000 |
| `db_consulting` | `tbl_sensores_equipos_cloud` | Impala | 30 |
| `db_consulting` | `tbl_equipos_cloud_certificacion` | Impala | 8,000 |
| `db_consulting` | `vw_equipos_cloud_certificacion` | Impala | 8,000 |

> ⚠️ **Ajuste a la definición original:** `db_consulting.vw_equipos_cloud_certificacion` venía definida dos veces
> con columnas distintas. Se mantuvo la versión resumida (17 columnas, con `os_tipo_norm`) con ese nombre y la versión
> detallada (40 columnas) se nombró **`tbl_equipos_cloud_certificacion`**, siguiendo la convención `tbl_`/`vw_`
> de `db_production`. También se convirtieron los comentarios `#------` a `--` (HiveQL válido).

## Dataset sintético

[`data_generator/generate.py`](data_generator/generate.py) genera un Parquet por tabla
(`data/source/<base>/<tabla>/part-00000.parquet`) más `data/source/manifest.json` con conteos y tipos,
útil para validar la migración. Características:

- **Coherencia referencial:** los `cve_estado_*` de los logs existen en el catálogo; las tablas `vw_*` se derivan
  1:1 de sus tablas `tbl_*`; empleados y equipos se comparten entre ambas bases.
- **Reglas de negocio:** sensores que no aplican al SO → `NO APLICA`; un equipo está `CERTIFICADO` sólo si todos sus
  sensores cumplen; `sumatoria` = sensores OK; `os_tipo` "sucio" (`Win10`, `Darwin`, `MAC`…) normalizado en `os_tipo_norm`.
- **Casos borde para la migración:** acentos y eñes (`es_MX`), NULLs, timestamps con microsegundos, tipos `INT`/`BIGINT`/`DATE`.
- Timestamps escritos como **INT96** (formato nativo Hive/Impala). Reproducible con `--seed`; volumen con `--scale`.

## Uso rápido (Linux / DGX Spark)

Requisitos: Docker + Compose v2, `make` y, opcionalmente, Python 3.10+ con `python3-venv`.
Si `python3-venv` no está instalado (Ubuntu sin `apt install python3.12-venv`), `make data` genera el
dataset automáticamente dentro de un contenedor `python:3.12-slim` (también disponible como `make data-docker`).

```bash
make env            # crea .env desde .env.example
make data           # genera el dataset (SCALE=5 make data para 5x)
make source-up      # Hive Metastore + HiveServer2  (make source-up-impala para incluir Impala)
make source-load    # crea bases/tablas y carga el dataset; muestra conteos
make target-up      # Trino + Iceberg + SeaweedFS (S3)
make target-init    # crea tablas del catálogo JDBC + iceberg.db_production y iceberg.db_consulting

make env && make data && make source-up && make source-load && make target-up && make target-init
```

### Hue (UI web del origen)

```bash
make hue-up   # levanta Hue (y el origen, si no estaba arriba)
```

Abre http://localhost:8888. **El primer usuario que inicies sesión se crea como administrador**
(elige usuario y contraseña en ese momento). Desde Hue puedes:
- **Tablas** (navegador del metastore): ver `db_production` y `db_consulting`, columnas, tipos y una muestra de filas.
- **Editor → Hive**: consultar con SQL, p. ej. `SELECT * FROM db_production.vw_certificacion_logs LIMIT 50`.
- **Editor → Impala**: solo si levantaste el perfil Impala (`make source-up-impala`).
- **Editor → Trino (destino)**: el mismo Hue consulta Trino (`trino://hue@trino:8080/iceberg`), útil para
  comparar origen y destino lado a lado. Hue 4.11 no trae conector nativo de Trino, así que la imagen
  `cdp-migration/hue` (ver `docker/cloudera/hue/Dockerfile`) agrega el driver `trino` para el conector SQLAlchemy.
  Requiere el destino arriba (`make target-up`). Si cambias `z-hue.ini`, reinicia Hue con `docker restart cdp-hue`.

Para detener solo Hue: `make hue-down`.

### Validar el destino (Trino)

- **Consola web de Trino** (http://localhost:8080, cualquier usuario): monitoreo de consultas y del cluster;
  no incluye navegador de tablas.
- **Hue → Editor Trino**: navegador de catálogos/esquemas/tablas y SQL.
- **CLI**: `make trino`, y dentro:

```sql
SHOW SCHEMAS FROM iceberg;
SHOW TABLES FROM iceberg.db_production;
DESCRIBE iceberg.db_production.tbl_certificacion_logs;
SELECT * FROM iceberg.db_production."tbl_certificacion_logs$files";   -- archivos Parquet en S3
```

- **SeaweedFS** (http://localhost:9333): estado del almacenamiento S3 donde Iceberg guarda los datos.

Consolas: `make beeline` (Hive) · `make trino` (Trino) · `make help` para todos los comandos.
`make clean` elimina contenedores, **volúmenes** y datos generados.

### Endpoints

| Servicio | URL / conexión |
|---|---|
| HiveServer2 | `jdbc:hive2://localhost:10000/` (usuario `hive`, sin password) · UI http://localhost:10002 |
| Hive Metastore | `thrift://localhost:9083` |
| Impala (opcional) | `localhost:21050` (HS2) · UI http://localhost:25000 |
| Hue (opcional) | http://localhost:8888 |
| Trino | http://localhost:8080 (usuario cualquiera) · catálogo `iceberg` |
| SeaweedFS (S3) | API S3 http://localhost:8333 · UI master http://localhost:9333 |

Credenciales locales de desarrollo en `.env` (no versionado).

## Estructura

```
docker/cloudera/   compose del origen (Hive, HMS, Impala y Hue opcionales)
docker/trino/      compose del destino + catálogo Iceberg
sql/source/        DDL, carga y validación del origen
sql/target/        esquemas destino
data_generator/    generador del dataset sintético
scripts/           carga del origen / inicialización del destino
```

## Motor agéntico de migración (CDP → VAST Database)

Diseño completo: **[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)**. Resumen:

- **7 fases** (P0 probe → P1 discover → P2 translate → P3 security → P4 synthetic → P5 validate → P6 package),
  cada una con su skill en [`skills/`](skills) y sus tools determinísticas en [`migration_agent/tools/`](migration_agent/tools).
- **Online/offline por lado**: si no hay acceso a CDP, interpreta un paquete de DDL/DML/DQL + políticas Ranger
  ([`examples/input_bundle/`](examples/input_bundle)); si no hay acceso a VAST, genera los scripts Trino-VAST
  con la [matriz de equivalencia](config/equivalence_matrix.yaml), datos sintéticos y validaciones para ejecución manual.
- **LLM local: Nemotron 3.5 Lightning 30B-A3B vía Ollama remoto en la DGX** (API nativa `/api/chat`; NIM/vLLM como alternativa `provider: openai`) para revisar lo no traducible, clasificar columnas y reparar SQL;
  el motor funciona sin LLM (`--no-llm`).

```bash
make ollama-check         # Ollama remoto responde y el modelo Nemotron esta descargado
make agent-probe          # conectividad CDP / Trino-VAST / LLM
make agent-run-offline    # paquete de entrada de ejemplo -> out/<run>/ (sin CDP ni VAST)
make agent-run            # auto online/offline con config/agent.yaml (VAST real)
make agent-run-local      # contra la emulación local (Hive docker -> Trino/Iceberg docker)
make agent-ask Q="traduce: SELECT nvl(a,'x') FROM db.t"   # modo agente interactivo
make agent-test           # pruebas (Ollama y NIM simulados)
```

Salida: `out/<run>/` con `RUNBOOK.md`, `00_report/report.md`, DDL/DML/DQL traducidos, plan de seguridad,
datos sintéticos (Parquet + INSERT) y paquete de validación.
