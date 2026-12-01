-- =====================================================================
-- ORIGEN (Cloudera) - Carga INCREMENTAL de un lote CrowdStrike (CRWD)
-- Lo ejecuta scripts/source_load_crwd.sh con:
--   --hivevar crwd_dir=/opt/cdp/data/source/crwd/batch_NNNN
--   --hivevar load_mode="INTO" | "OVERWRITE INTO"  (RESET=1)
-- load_mode=INTO (por defecto) agrega los archivos del lote a los ya
-- existentes (cada lote trae nombres part-NNNN.parquet distintos); OVERWRITE reemplaza todo.
-- =====================================================================

LOAD DATA LOCAL INPATH '${hivevar:crwd_dir}/db_consulting/tbl_crowdstrike_dispositivos'
  ${hivevar:load_mode} TABLE db_consulting.tbl_crowdstrike_dispositivos;

LOAD DATA LOCAL INPATH '${hivevar:crwd_dir}/db_consulting/tbl_crowdstrike_incidentes'
  ${hivevar:load_mode} TABLE db_consulting.tbl_crowdstrike_incidentes;

LOAD DATA LOCAL INPATH '${hivevar:crwd_dir}/db_consulting/tbl_crowdstrike_alertas'
  ${hivevar:load_mode} TABLE db_consulting.tbl_crowdstrike_alertas;

LOAD DATA LOCAL INPATH '${hivevar:crwd_dir}/db_consulting/tbl_crowdstrike_detecciones'
  ${hivevar:load_mode} TABLE db_consulting.tbl_crowdstrike_detecciones;

LOAD DATA LOCAL INPATH '${hivevar:crwd_dir}/db_consulting/tbl_crowdstrike_comportamiento'
  ${hivevar:load_mode} TABLE db_consulting.tbl_crowdstrike_comportamiento;
