"""Esquemas Arrow de las tablas del ORIGEN (Cloudera), alineados 1:1 con sql/source/*.sql.

Mapeo de tipos Hive -> Arrow/Parquet:
    STRING    -> pa.string()
    DATE      -> pa.date32()
    TIMESTAMP -> pa.timestamp("us")  (se escribe como INT96 para compatibilidad Hive/Impala)
    INT       -> pa.int32()
    BIGINT    -> pa.int64()
    BOOLEAN   -> pa.bool_()
"""
import pyarrow as pa

S, D, TS, I32, I64 = pa.string(), pa.date32(), pa.timestamp("us"), pa.int32(), pa.int64()


def _schema(cols):
    return pa.schema([pa.field(name, typ, nullable=True) for name, typ in cols])


CAT_CERTIFICACION_VALOR_SENSOR = _schema([
    ("cve_valor_sensor", S),
    ("valor_sensor", S),
    ("valor_sensor_descripcion", S),
])

TBL_CERTIFICACION_LOGS = _schema([
    ("fch_gs_registro", D),
    ("semana_gs_registro", S),
    ("mes_gs_registro", S),
    ("cve_empleado", S),
    ("nm_empleado", S),
    ("correo_electronico", S),
    ("usr_red", S),
    ("negocio", S),
    ("estatus_empleado", S),
    ("nm_posicion", S),
    ("nm_ceco", S),
    ("nm_jefe", S),
    ("num_log", S),
    ("prioridad", S),
    ("version", S),
    ("fch_recepcion", TS),
    ("nm_servidor", S),
    ("recurso", S),
    ("id_proceso", S),
    ("nm_computadora", S),
    ("nm_dominio_computadora", S),
    ("sistema_operativo", S),
    ("version_sistema_operativo", S),
    ("nm_usr", S),
    ("nm_ultimo_usr_ini_sesion", S),
    ("direccion_ipv4", S),
    ("cve_estado_crowd_strike", S),
    ("cve_estado_sep_antivirus", S),
    ("cve_estado_carbon_black", S),
    ("cve_estado_symantec_dlp_wdp", S),
    ("cve_estado_symantec_dlp_edpa", S),
    ("cve_estado_jamf_pro_mac", S),
    ("cve_estado_tanium", S),
    ("cve_estado_symantec_dlp_seha", S),
    ("estado_windows", S),
    ("estado_mac", S),
    ("etiquetas_personalizadas_descr", S),
    ("indicador_recertificacion", S),
    ("recertificacion_descripcion", S),
    ("tiempo", S),
    ("consola", S),
    ("audit_fch_carga", TS),
])

VW_CERTIFICACION_LOGS = _schema([
    ("fch_gs_registro", D),
    ("fch_recepcion", TS),
    ("nm_computadora", S),
    ("sistema_operativo", S),
    ("estado_windows", S),
    ("estado_mac", S),
    ("estado_certificacion", S),
    ("valor_crowd_strike", S),
    ("estado_crowd_strike", S),
    ("valor_sep_antivirus", S),
    ("estado_sep_antivirus", S),
    ("valor_carbon_black", S),
    ("estado_carbon_black", S),
    ("valor_symantec_dlp_wdp", S),
    ("estado_symantec_dlp_wdp", S),
    ("valor_symantec_dlp_seha", S),
    ("estado_symantec_dlp_seha", S),
    ("valor_symantec_dlp_edpa", S),
    ("estado_symantec_dlp_edpa", S),
    ("valor_jamf_pro_mac", S),
    ("estado_jamf_pro_mac", S),
    ("valor_tanium", S),
    ("estado_tanium", S),
])

TBL_SENSORES_EQUIPOS_CLOUD = _schema([
    ("sensor_key", S),
    ("sensor_value", S),
    ("sensor_status", S),
])

VW_EQUIPOS_CLOUD_CERTIFICACION = _schema([
    ("fch_peticion", TS),
    ("nm_equipo", S),
    ("os_tipo", S),
    ("os_tipo_norm", S),
    ("estado_de_certificacion", S),
    ("crowstrike", S),
    ("crowstrike_estado", S),
    ("sep_antivirus", S),
    ("sep_estado", S),
    ("carbonblack", S),
    ("carbonblack_estado", S),
    ("symantec_dlp", S),
    ("symantec_dlp_estado", S),
    ("jamf_pro", S),
    ("jamf_estado", S),
    ("tanium", S),
    ("tanium_estado", S),
])

TBL_EQUIPOS_CLOUD_CERTIFICACION = _schema([
    ("fch_peticion", TS),
    ("nm_equipo", S),
    ("dominio_equipo", S),
    ("os_version", S),
    ("os_tipo", S),
    ("usr_sensado_actual", S),
    ("usr_sensado_anterior", S),
    ("ip_address", S),
    ("tenant_mdr", S),
    ("contador", I32),
    ("age", I32),
    ("crowstrike", S),
    ("crowstrike_estado", S),
    ("sep_antivirus", S),
    ("sep_estado", S),
    ("carbonblack", S),
    ("carbonblack_estado", S),
    ("symantec_dlp", S),
    ("symantec_dlp_estado", S),
    ("jamf_pro", S),
    ("jamf_estado", S),
    ("tanium", S),
    ("tanium_estado", S),
    ("sumatoria", I64),
    ("estado_de_certificacion", S),
    ("cve_empleado", I32),
    ("dominio", S),
    ("nm_empleado", S),
    ("correo_electronico", S),
    ("estatus_empleado", S),
    ("cve_instancia", S),
    ("id_instancia", S),
    ("nm_ceco", S),
    ("nm_funcion", S),
    ("nm_jefe", S),
    ("nm_posicion", S),
    ("nm_departamento", S),
    ("audit_path", S),
    ("audit_usr", S),
    ("audit_fch_carga", TS),
])

# (base de datos, tabla) -> esquema
TABLES = {
    ("db_production", "cat_certificacion_valor_sensor"): CAT_CERTIFICACION_VALOR_SENSOR,
    ("db_production", "tbl_certificacion_logs"): TBL_CERTIFICACION_LOGS,
    ("db_production", "vw_certificacion_logs"): VW_CERTIFICACION_LOGS,
    ("db_consulting", "tbl_sensores_equipos_cloud"): TBL_SENSORES_EQUIPOS_CLOUD,
    ("db_consulting", "tbl_equipos_cloud_certificacion"): TBL_EQUIPOS_CLOUD_CERTIFICACION,
    ("db_consulting", "vw_equipos_cloud_certificacion"): VW_EQUIPOS_CLOUD_CERTIFICACION,
}


# ----------------------------------------------------------------------------
# CrowdStrike (CRWD) - tablas en db_consulting, alineadas con
# sql/source/04_db_consulting_crowdstrike.sql. Las genera generate_crwd.py.
# ----------------------------------------------------------------------------
B = pa.bool_()

TBL_CROWDSTRIKE_ALERTAS = _schema([
    ("fch_gs_evento", D), ("semana_gs_evento", S), ("mes_gs_evento", S),
    ("cve_empleado", I64), ("nm_empleado", S), ("correo_electronico", S), ("usr_red", S),
    ("negocio", S), ("estatus_empleado", S), ("nm_posicion", S), ("nm_ceco", S), ("nm_jefe", S),
    ("id_agente", S), ("id_agrupacion", S), ("tipo_archivo_presunto", S), ("id_dispositivo", S),
    ("nombre_cliente_asociado", S), ("indicador_nube", S), ("linea_comando", S),
    ("calificacion_confianza", I32), ("fch_contexto", TS), ("id_rastreo_vertice_sensor", S),
    ("fch_rastreo", TS), ("fch_creacion_alerta", TS), ("dato_dominio", S), ("descripcion", S),
    ("disp_grupo", S), ("nombre_mostrado", S), ("nombre_archivo", S), ("ruta_archivo", S),
    ("dpp_md5", S), ("dpa_md5", S), ("fch_deteccion", TS), ("nm_usuario", S), ("id_alerta", S),
    ("id_alerta_dispositivo", S), ("fch_creado_incidente", TS), ("fch_fin_incidente", TS),
    ("puntuacion_incidente", S), ("fch_inicio_incidente", TS), ("id_indicador", S),
    ("nombre_consulta_agregacion", S), ("descripcion_objetivo", S), ("dpp_linea_comando", S),
    ("dpp_nombre_archivo", S), ("dpp_ruta_archivo", S), ("desc_patron_disposicion", S),
    ("bloqueo_nosoportado_deshabi", B), ("inicio_salvaguarda_habilitado", B),
    ("proceso_crito_deshabilitado", B), ("detectado", B), ("operacion_archivos_bloqueada", B),
    ("manejo_de_operacion_caida", B), ("mascara_deteccion", B), ("indicador", B),
    ("termino_accion_fallida", B), ("termino_proceso_padre_disposic", B),
    ("termino_proceso_disposicion", B), ("termino_subproceso_disposicion", B),
    ("operacion_bloqueada_disposicio", B), ("politica_deshabilitada", B), ("procesos_bloqueados", B),
    ("archivo_cuarentena_disposicion", B), ("maquina_cuarentena_disposicion", B),
    ("registro_operacion_bloqueada", B), ("indicador_rooteo", B), ("sensor_solo", B),
    ("suspension_proceso_padre", B), ("suspension_proceso", B),
    ("fch_fin_proceso", TS), ("id_proceso", S), ("fch_inicio_proceso", TS),
    ("descripcion_escenario", S), ("nivel_severidad", S), ("descripcion_estatus", S),
    ("descripcion_tactica", S), ("id_tactica", S), ("descripcion_tecnica", S), ("id_tecnica", S),
    ("tipo", S), ("fch_actualizacion_alerta", TS), ("id_usuario", S),
    ("id_indicador_alertas_disposit", S), ("id_indicador_deteccion", S), ("id_incidente", S),
    ("id_deteccion_padre", S), ("audit_fch_carga", TS), ("audit_fch_ini_vigencia", TS),
])

TBL_CROWDSTRIKE_COMPORTAMIENTO = _schema([
    ("fch_gs_evento", D), ("semana_gs_evento", S), ("mes_gs_evento", S),
    ("id_comportamiento", S), ("nombre_cliente_asociado", S), ("id_alerta_dispositivo", S),
    ("id_incidente", S), ("fch_comportamiento", S), ("dominio", S),
    ("audit_fch_carga", TS), ("audit_fch_ini_vigencia", TS),
])

TBL_CROWDSTRIKE_DETECCIONES = _schema([
    ("fch_gs_evento", D), ("semana_gs_evento", S), ("mes_gs_evento", S),
    ("id_deteccion", S), ("nombre_cliente_asociado", S), ("fch_creacion_deteccion", S),
    ("disp_fch_ultimo_inicio_sesion", S), ("disp_nm_ultimo_usr_ini_sesion", S),
    ("id_dispositivo", S), ("id_comportamiento", S), ("correos_enviados", B),
    ("primer_comportamiento", TS), ("ultimo_comportamiento", S),
    ("grado_maximo_confianza", I32), ("grado_maximo_severidad", I32), ("descripcion_severidad", S),
    ("segundos_de_transicion", I64), ("segundos_a_resolver", I64), ("fch_actualizacion", S),
    ("audit_fch_carga", TS), ("audit_fch_ini_vigencia", TS),
])

TBL_CROWDSTRIKE_DISPOSITIVOS = _schema([
    ("fch_gs_evento", D), ("semana_gs_evento", S), ("mes_gs_evento", S),
    ("cve_empleado", I64), ("nm_empleado", S), ("correo_electronico", S), ("usr_red", S),
    ("negocio", S), ("estatus_empleado", S), ("nm_posicion", S), ("nm_ceco", S), ("nm_jefe", S),
    ("id_dispositivo", S), ("nombre_cliente_asociado", S), ("ban_carga_agente_cs", I32),
    ("hora_local_agente", TS), ("version_agente", S), ("fabricante_bios", S), ("version_bios", S),
    ("numero_construccion_dispositiv", S), ("firma_cpu", S), ("ip_externa", S), ("direccion_mac", S),
    ("nombre_host", S), ("fch_primera_deteccion_cs", TS), ("fch_ultimo_inicio_sesion", TS),
    ("nm_ultimo_usr_ini_sesion", S), ("fch_ultima_deteccion_cs", TS), ("ip_local", S),
    ("nm_dominio_directorio_activo", S), ("version_so", S), ("unidad_organizacion", S),
    ("id_plataforma", S), ("tipo_politica", S), ("id_politica", S),
    ("estado_de_aplicacion_politica", B), ("fch_asignacion_politica", TS),
    ("fch_aplicacion_politica", TS), ("grupo_regla_politica", S), ("modo_reduccion_funcionalidad", S),
    ("id_politica_prevencion", S), ("estado_de_politica_prevencion", B),
    ("fch_asignacion_prevencion", TS), ("fch_aplicacion_prevencion", TS),
    ("grupo_regla_politica_prevencio", S),
    ("id_politica_sensor", S), ("estado_de_politica_sensor", B), ("fch_asignacion_sensor", TS),
    ("fch_aplicacion_sensor", TS), ("desinstalacion_sensor", S),
    ("id_politica_control_disp", S), ("estado_de_politica_control_dis", B),
    ("fch_asignacion_control_disp", TS), ("fch_aplicacion_control_disp", TS),
    ("id_politica_config_global", S), ("estado_de_politica_conf_global", B),
    ("fch_asignacion_config_global", TS), ("fch_aplicacion_config_global", TS),
    ("id_politica_respuesta_remota", S), ("estado_de_politica_resp_remota", B),
    ("fch_asignacion_respuesta_remot", TS), ("fch_aplicacion_respuesta_remot", TS),
    ("id_politica_cortafuegos", S), ("estado_de_politica_cortafuegos", B),
    ("fch_asignacion_cortafuegos", TS), ("fch_aplicacion_cortafuegos", TS),
    ("id_conjunto_reglas_dispositivo", S),
    ("id_politica_bandeja_sistema", S), ("fch_asignacion_bandeja_sistema", TS),
    ("fch_aplicacion_bandeja_sistema", TS),
    ("id_politica_sca", S), ("estado_de_politica_sca", B), ("fch_asignacion_sca", TS),
    ("fch_aplicacion_sca", TS),
    ("grupo", S), ("tipo_producto", S), ("descripcion_tipo_producto", S),
    ("descripcion_estado_provision", S), ("numero_serie", S), ("service_pack_minor", S),
    ("tamanio_puntero", S), ("nm_sitio", S), ("descripcion_estatus", S), ("fabricante_sistema", S),
    ("nm_producto_sistema", S), ("etiqueta_asociada", S), ("fch_modificacion", TS),
    ("metadatos_asociados_version", S), ("metadatos_asociados_ver_cadena", S),
    ("version_kernel", S), ("nm_producto_so", S), ("tipo_chasis", S), ("descripcion_tipo_chasis", S),
    ("fch_ultimo_reinicio", TS), ("ip_conexion", S), ("ip_puerta_enlace_por_defecto", S),
    ("direccion_mac_conexion", S), ("audit_fch_carga", TS), ("audit_fch_ini_vigencia", TS),
])

TBL_CROWDSTRIKE_INCIDENTES = _schema([
    ("fch_gs_evento", D), ("semana_gs_evento", S), ("mes_gs_evento", S),
    ("id_incidente", S), ("tipo_incidente", I32), ("nombre_cliente_asociado", S),
    ("id_dispositivo", S), ("inci_equipos_disp_ip_externa", S), ("inci_equipos_disp_nm_host", S),
    ("disp_fch_primera_deteccion_cs", S), ("disp_fch_ultima_deteccion_cs", S),
    ("inci_equipos_disp_ip_local", S), ("inci_equipos_direccion_mac", S), ("version_os", S),
    ("fch_modificacion", S), ("descripcion_estado", S), ("estado_correo", S), ("estatus", S),
    ("descripcion_tactica", S), ("descripcion_tecnica", S), ("descripcion_objetivo", S),
    ("usuario", S), ("puntuacion_fina", I32),
    ("audit_fch_carga", TS), ("audit_fch_ini_vigencia", TS),
])

# (base de datos, tabla) -> esquema de las tablas CrowdStrike
CRWD_TABLES = {
    ("db_consulting", "tbl_crowdstrike_dispositivos"): TBL_CROWDSTRIKE_DISPOSITIVOS,
    ("db_consulting", "tbl_crowdstrike_incidentes"): TBL_CROWDSTRIKE_INCIDENTES,
    ("db_consulting", "tbl_crowdstrike_alertas"): TBL_CROWDSTRIKE_ALERTAS,
    ("db_consulting", "tbl_crowdstrike_detecciones"): TBL_CROWDSTRIKE_DETECCIONES,
    ("db_consulting", "tbl_crowdstrike_comportamiento"): TBL_CROWDSTRIKE_COMPORTAMIENTO,
}
