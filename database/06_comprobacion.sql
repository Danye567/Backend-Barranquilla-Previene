-- Comprobación final: el número entre paréntesis es el que debe salir
SELECT 'Inmuebles (910)' AS comprobacion, COUNT(*) AS resultado FROM inmuebles
UNION ALL SELECT 'Hogares (1220)', COUNT(*) FROM hogares
UNION ALL SELECT 'Eventos (140)', COUNT(*) FROM eventos
UNION ALL SELECT 'Personas en inmuebles (4560)', SUM(num_personas) FROM inmuebles
UNION ALL SELECT 'Personas en hogares (4560)', SUM(num_personas) FROM hogares
UNION ALL SELECT 'Coordenadas invertidas (0)', COUNT(*) FROM inmuebles WHERE latitud < 0 OR longitud > 0
UNION ALL SELECT 'Barrios en mayúsculas (0)', COUNT(*) FROM inmuebles WHERE BINARY barrio = BINARY UPPER(barrio)
UNION ALL SELECT 'Sin material (15)', COUNT(*) FROM inmuebles WHERE material_predominante IS NULL
UNION ALL SELECT 'Sin estado estructural (22)', COUNT(*) FROM inmuebles WHERE estado_estructural IS NULL
UNION ALL SELECT 'Inmuebles que no cuadran con sus hogares (0)', COUNT(*)
FROM inmuebles i
LEFT JOIN (
  SELECT id_inmueble, COUNT(*) AS hogares, SUM(num_personas) AS personas
  FROM hogares GROUP BY id_inmueble
) h ON h.id_inmueble = i.id_inmueble
WHERE i.num_hogares <> COALESCE(h.hogares, 0)
   OR i.num_personas <> COALESCE(h.personas, 0)
UNION ALL SELECT 'Zonas (14)', COUNT(*) FROM zonas
UNION ALL SELECT 'Alertas de calidad (187; 226 después de calcular el riesgo)', COUNT(*) FROM alertas_calidad
UNION ALL SELECT 'Inmuebles con alertas (163; 195 después de calcular el riesgo)', COUNT(DISTINCT id_inmueble) FROM alertas_calidad;
