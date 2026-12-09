-- Paso 4: limpiar los datos temporales y pasarlos a las tablas finales
-- Las tablas temporales no se modifican: conservan los datos originales
-- OJO: vacía inmuebles, hogares y eventos antes de llenarlas. No usar cuando ya haya visitas.

-- Modo estricto: si un dato no cabe o no es válido, muestra error en lugar de cambiarlo
SET SESSION sql_mode = 'STRICT_ALL_TABLES,NO_ZERO_DATE,NO_ZERO_IN_DATE';

START TRANSACTION;

DELETE FROM hogares;
DELETE FROM inmuebles;
DELETE FROM eventos;

-- Inmuebles: DISTINCT quita duplicados, los CASE corrigen coordenadas y barrios,
-- y NULLIF conserva los vacíos como vacíos
INSERT INTO inmuebles (
  id_inmueble, codigo_predial, direccion_aprox, barrio, localidad, latitud, longitud,
  id_zona, tipo_amenaza, fuente_amenaza, nivel_amenaza, distancia_cauce_m,
  distancia_vegetacion_m, pendiente_terreno_pct, uso, estrato, tipo_ocupacion,
  material_predominante, num_pisos, anio_construccion_aprox, estado_estructural,
  area_construida_m2, tiene_alcantarillado, tiene_muro_contencion, eventos_previos,
  fecha_ultimo_evento, num_hogares, num_personas, menores_5, adultos_mayores,
  personas_discapacidad, avaluo_catastral_cop, fecha_ultima_visita
)
SELECT DISTINCT
  id_inmueble,
  NULLIF(codigo_predial, ''),
  direccion_aprox,
  CASE barrio
    WHEN 'LA CHINITA'   THEN 'La Chinita'
    WHEN 'LA LUZ'       THEN 'La Luz'
    WHEN 'LAS MALVINAS' THEN 'Las Malvinas'
    WHEN 'CAMPO ALEGRE' THEN 'Campo Alegre'
    WHEN 'EL BOSQUE'    THEN 'El Bosque'
    ELSE barrio
  END,
  localidad,
  CASE WHEN latitud < 0 THEN longitud ELSE latitud END,
  CASE WHEN latitud < 0 THEN latitud ELSE longitud END,
  id_zona,
  tipo_amenaza,
  fuente_amenaza,
  nivel_amenaza,
  CAST(NULLIF(distancia_cauce_m, '') AS DECIMAL(15,2)),
  CAST(NULLIF(distancia_vegetacion_m, '') AS DECIMAL(15,2)),
  CAST(NULLIF(pendiente_terreno_pct, '') AS DECIMAL(15,2)),
  uso,
  estrato,
  tipo_ocupacion,
  NULLIF(material_predominante, ''),
  num_pisos,
  anio_construccion_aprox,
  NULLIF(estado_estructural, ''),
  area_construida_m2,
  CASE tiene_alcantarillado WHEN 'True' THEN 1 WHEN 'False' THEN 0 ELSE NULL END,
  CASE tiene_muro_contencion WHEN 'True' THEN 1 WHEN 'False' THEN 0 ELSE NULL END,
  eventos_previos,
  NULLIF(fecha_ultimo_evento, ''),
  num_hogares,
  num_personas,
  menores_5,
  adultos_mayores,
  personas_discapacidad,
  CAST(NULLIF(avaluo_catastral_cop, '') AS DECIMAL(15,2)),
  NULLIF(fecha_ultima_visita, '')
FROM tmp_inmuebles;

INSERT INTO hogares (
  id_hogar, id_inmueble, num_personas, menores_5, adultos_mayores, personas_discapacidad,
  jefe_hogar_sexo, jefe_hogar_rango_edad, grupo_sisben, tenencia,
  canal_contacto_preferido, telefono_enmascarado, acepta_notificaciones
)
SELECT
  id_hogar,
  id_inmueble,
  num_personas,
  menores_5,
  adultos_mayores,
  personas_discapacidad,
  jefe_hogar_sexo,
  jefe_hogar_rango_edad,
  grupo_sisben,
  tenencia,
  canal_contacto_preferido,
  telefono_enmascarado,
  CASE acepta_notificaciones WHEN 'True' THEN 1 WHEN 'False' THEN 0 ELSE NULL END
FROM tmp_hogares;

INSERT INTO eventos (
  id_evento, fecha, tipo_evento, id_zona, barrio, latitud, longitud, lluvia_mm_24h,
  viviendas_afectadas, viviendas_destruidas, personas_afectadas, personas_heridas,
  atendido_por
)
SELECT
  id_evento,
  fecha,
  tipo_evento,
  id_zona,
  barrio,
  latitud,
  longitud,
  lluvia_mm_24h,
  viviendas_afectadas,
  viviendas_destruidas,
  personas_afectadas,
  personas_heridas,
  atendido_por
FROM tmp_eventos;

COMMIT;
