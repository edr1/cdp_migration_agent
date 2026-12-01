# CLAUDE.md — cdp_migration_agent

Agente de IA que migra objetos y lógica SQL de **Cloudera CDP (Hive/Impala/Ranger)** a **VAST Database vía Trino**
(localmente: Trino + Iceberg). Corre en una **NVIDIA DGX Spark (ARM64)** con **Nemotron 3.5 Lightning 30B-A3B** servido por **Ollama**.
Idioma del proyecto: español (docs, commits, mensajes de la CLI).

Detalle completo: [README.md](README.md) (ambiente local, endpoints) y [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) (diseño del motor).
Léelos solo cuando la tarea lo requiera; este archivo es el resumen.

## Fases del proyecto
- **Fase 1 (hecha):** origen y destino emulados en Docker + dataset sintético.
- **Fase 2 (implementada, en ajuste):** motor agéntico `migration_agent/` con 7 fases.

## Ambiente local (Docker, red `cdp-migration-net`)
- **Origen** `docker/cloudera/`: hms-postgres + Hive Metastore (9083) + HiveServer2 (10000). Perfiles opcionales:
  `impala` (solo amd64) y `hue` (8888). Bases `db_production` (Hive) y `db_consulting` (Impala), Parquet.
- **Destino** `docker/trino/`: Trino 476 (8080), catálogo `iceberg` con **catálogo JDBC en PostgreSQL** y **SeaweedFS** como S3 (8333/9333).
- **LLM:** Ollama remoto en la DGX (`/api/chat`, `LLM_BASE_URL`); NIM/vLLM como alternativa (`provider: openai`, `docker/nim/`).

Secuencia: `make env data source-up source-load target-up target-init`. `make help` lista todo.
Tablas CrowdStrike (`db_consulting.tbl_crowdstrike_*`): `make data` genera el lote 1 y `make source-load` crea las tablas
y recarga **todos** los lotes de `data/source/crwd/` (idempotente). `make crwd [SCALE=n START=... END=...]` genera un lote
nuevo (`data_generator/generate_crwd.py`) y lo **agrega** en Hive (`scripts/source_load_crwd.sh`); `RESET=1` reemplaza.
Agente: `make agent-probe | agent-run-offline | agent-run-local | agent-run | agent-ask Q="..." | agent-test`.

## Motor agéntico (`migration_agent/`)
- `cli.py` (subcomandos `probe`, `run [--phases ...]`, `translate --sql`, `ask`; flags `--source-mode/--target-mode auto|online|offline`, `--no-llm`, `--naming vast|plain`).
- `agent/pipeline.py` (`MigrationPipeline`, `RunContext`, reportes/runbook), `agent/react.py` (modo `ask`), `agent/tools_registry.py`.
- `core/`: `config.py` (YAML con `${VAR:-default}`), `ir.py` (IR común online/offline), `llm.py` (Ollama/OpenAI), `matrix.py` (matriz de equivalencia), `skills.py`.
- `tools/`: `connectivity`, `source_online` (HS2 + Ranger REST), `source_offline` (paquete de entrada), `sql_parsing`, `translate` (sqlglot), `ranger`, `synth`, `target_online`, `validate`.
- Fases P0 probe → P1 discover → P2 translate → P3 security → P4 synthetic → P5 validate → P6 package; cada una con su `skills/0N-*/SKILL.md`.
- Config: `config/agent.yaml` (VAST real, catálogo `vast`, naming `vast."<bucket>/<schema>".<tabla>`), `config/agent.local.yaml` (emulación local, naming `plain`), `config/equivalence_matrix.yaml`.
- Entrada offline de ejemplo: `examples/input_bundle/` (DDL/DML/DQL + `ranger_policies_export.json`). Salida: `out/<run>/` (no versionado).

## Principios que no se deben romper
1. **Determinístico primero:** matriz YAML + sqlglot resuelven la traducción; el LLM solo revisa ítems `manual`, clasifica columnas ambiguas y repara SQL fallido. **Todo debe funcionar con `--no-llm`.**
2. Propuestas del LLM van a `review/`, validadas sintácticamente; nunca se mezclan solas con los scripts principales.
3. **La seguridad (Ranger → VAST) no se delega al LLM.**
4. Online y offline convergen en el mismo IR; cada decisión es un `Finding` trazable (`rule` | `llm` | `human`, `verified`).
5. Límite VAST: 5 MB por sentencia → `insert_batch_rows: 500`.

## Decisiones y trampas conocidas
- No hay imagen Docker gratuita de CDP: el origen se emula con `apache/hive` (4.0.1) e `apache/impala`.
- **MinIO fue reemplazado por SeaweedFS** (las imágenes de MinIO ya no se descargan anónimamente).
- `gethue/hue` solo existe para amd64: en ARM64 `make hue-up` compila Hue 4.11 con `docker/cloudera/hue/Dockerfile.arm64` (~20-40 min la 1ª vez). Hue consulta Trino vía driver SQLAlchemy `trino` añadido a la imagen.
- Si falta `python3-venv`, `make data` genera el dataset dentro de `python:3.12-slim`.
- Timestamps del dataset en INT96 (nativo Hive/Impala); `vw_equipos_cloud_certificacion` venía duplicada en la definición original → la versión de 40 columnas es `tbl_equipos_cloud_certificacion`.
- Reglas de la matriz con `verified: false` (VARCHAR(n), CHAR, `sorted_by` en `WITH`, TRUNCATE, MERGE): confirmar en el primer despliegue online contra VAST real.

## Entorno de trabajo
- Se edita en Windows (`D:\PROYS\VAST\cdp_migration_agent`), pero el Makefile/scripts son bash y se ejecutan en Linux/DGX.
- `.env` contiene credenciales locales y **no se versiona** (plantilla: `.env.example`). No leerlo ni commitearlo.
- Pruebas: `make agent-test` (unittest en contenedor, LLM simulado) o `python -m unittest discover -s tests -v`.

## Estado actual y pendientes
<!-- Mantener corto y actualizado al cerrar cada sesión de trabajo. -->
- Último trabajo: soporte de Hue en ARM64 y conexión Hue → Trino.
- Siguiente iteración prevista: migración de **datos reales** (federado `INSERT INTO vast... SELECT FROM hive...` o export Parquet + `vast.import_data`); catálogo de UDFs Hive frecuentes.
- _(Agregar aquí los pendientes acordados en conversaciones anteriores.)_
