-- Conteo acumulado de las tablas CrowdStrike (suma de los manifest.json de cada lote)
SELECT 'db_consulting.tbl_crowdstrike_dispositivos' AS tabla, COUNT(*) AS registros FROM db_consulting.tbl_crowdstrike_dispositivos
UNION ALL SELECT 'db_consulting.tbl_crowdstrike_incidentes', COUNT(*) FROM db_consulting.tbl_crowdstrike_incidentes
UNION ALL SELECT 'db_consulting.tbl_crowdstrike_alertas', COUNT(*) FROM db_consulting.tbl_crowdstrike_alertas
UNION ALL SELECT 'db_consulting.tbl_crowdstrike_detecciones', COUNT(*) FROM db_consulting.tbl_crowdstrike_detecciones
UNION ALL SELECT 'db_consulting.tbl_crowdstrike_comportamiento', COUNT(*) FROM db_consulting.tbl_crowdstrike_comportamiento;

-- Integridad referencial (todas deben ser 0)
SELECT 'alertas sin incidente' AS chequeo, COUNT(*) AS huerfanos
FROM db_consulting.tbl_crowdstrike_alertas a
LEFT JOIN db_consulting.tbl_crowdstrike_incidentes i ON a.id_incidente = i.id_incidente
WHERE a.id_incidente IS NOT NULL AND i.id_incidente IS NULL
UNION ALL
SELECT 'alertas sin deteccion', COUNT(*)
FROM db_consulting.tbl_crowdstrike_alertas a
LEFT JOIN db_consulting.tbl_crowdstrike_detecciones d ON a.id_alerta_dispositivo = d.id_deteccion
WHERE d.id_deteccion IS NULL
UNION ALL
SELECT 'comportamientos sin deteccion', COUNT(*)
FROM db_consulting.tbl_crowdstrike_comportamiento c
LEFT JOIN db_consulting.tbl_crowdstrike_detecciones d ON c.id_alerta_dispositivo = d.id_deteccion
WHERE d.id_deteccion IS NULL;

-- Volumen por lote cargado (archivo de origen)
SELECT regexp_extract(INPUT__FILE__NAME, 'part-([0-9]+)', 1) AS lote, COUNT(*) AS alertas
FROM db_consulting.tbl_crowdstrike_alertas
GROUP BY regexp_extract(INPUT__FILE__NAME, 'part-([0-9]+)', 1)
ORDER BY lote;
