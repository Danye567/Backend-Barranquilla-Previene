-- Paso 3: tablas temporales para importar los CSV sin corregir nada, y las 14 zonas
-- Se puede ejecutar varias veces: las tablas temporales se vacían y se vuelven a crear

DROP TABLE IF EXISTS tmp_inmuebles;
DROP TABLE IF EXISTS tmp_hogares;
DROP TABLE IF EXISTS tmp_eventos;

CREATE TABLE tmp_inmuebles (
  id_inmueble              VARCHAR(255) NULL,
  codigo_predial           VARCHAR(255) NULL,
  direccion_aprox          VARCHAR(255) NULL,
  barrio                   VARCHAR(255) NULL,
  localidad                VARCHAR(255) NULL,
  latitud                  VARCHAR(255) NULL,
  longitud                 VARCHAR(255) NULL,
  id_zona                  VARCHAR(255) NULL,
  tipo_amenaza             VARCHAR(255) NULL,
  fuente_amenaza           VARCHAR(255) NULL,
  nivel_amenaza            VARCHAR(255) NULL,
  distancia_cauce_m        VARCHAR(255) NULL,
  distancia_vegetacion_m   VARCHAR(255) NULL,
  pendiente_terreno_pct    VARCHAR(255) NULL,
  uso                      VARCHAR(255) NULL,
  estrato                  VARCHAR(255) NULL,
  tipo_ocupacion           VARCHAR(255) NULL,
  material_predominante    VARCHAR(255) NULL,
  num_pisos                VARCHAR(255) NULL,
  anio_construccion_aprox  VARCHAR(255) NULL,
  estado_estructural       VARCHAR(255) NULL,
  area_construida_m2       VARCHAR(255) NULL,
  tiene_alcantarillado     VARCHAR(255) NULL,
  tiene_muro_contencion    VARCHAR(255) NULL,
  eventos_previos          VARCHAR(255) NULL,
  fecha_ultimo_evento      VARCHAR(255) NULL,
  num_hogares              VARCHAR(255) NULL,
  num_personas             VARCHAR(255) NULL,
  menores_5                VARCHAR(255) NULL,
  adultos_mayores          VARCHAR(255) NULL,
  personas_discapacidad    VARCHAR(255) NULL,
  avaluo_catastral_cop     VARCHAR(255) NULL,
  fecha_ultima_visita      VARCHAR(255) NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE tmp_hogares (
  id_hogar                 VARCHAR(255) NULL,
  id_inmueble              VARCHAR(255) NULL,
  num_personas             VARCHAR(255) NULL,
  menores_5                VARCHAR(255) NULL,
  adultos_mayores          VARCHAR(255) NULL,
  personas_discapacidad    VARCHAR(255) NULL,
  jefe_hogar_sexo          VARCHAR(255) NULL,
  jefe_hogar_rango_edad    VARCHAR(255) NULL,
  grupo_sisben             VARCHAR(255) NULL,
  tenencia                 VARCHAR(255) NULL,
  canal_contacto_preferido VARCHAR(255) NULL,
  telefono_enmascarado     VARCHAR(255) NULL,
  acepta_notificaciones    VARCHAR(255) NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE tmp_eventos (
  id_evento                VARCHAR(255) NULL,
  fecha                    VARCHAR(255) NULL,
  tipo_evento              VARCHAR(255) NULL,
  id_zona                  VARCHAR(255) NULL,
  barrio                   VARCHAR(255) NULL,
  latitud                  VARCHAR(255) NULL,
  longitud                 VARCHAR(255) NULL,
  lluvia_mm_24h            VARCHAR(255) NULL,
  viviendas_afectadas      VARCHAR(255) NULL,
  viviendas_destruidas     VARCHAR(255) NULL,
  personas_afectadas       VARCHAR(255) NULL,
  personas_heridas         VARCHAR(255) NULL,
  atendido_por             VARCHAR(255) NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Las zonas salen de zonas_amenaza.geojson (una fila por zona)
INSERT IGNORE INTO zonas
  (id_zona, nombre_zona, tipo_amenaza, fuente, localidad, barrios, umbral_lluvia_mm_h)
VALUES
  ('ZI-01', 'Inundación Rebolo - La Chinita', 'inundacion', 'Desbordamiento de cauce', 'Suroriente', 'Rebolo, La Chinita, La Luz', 25),
  ('ZI-02', 'Inundación Barrio Abajo - Centro', 'inundacion', 'Desbordamiento de cauce', 'Norte-Centro Histórico', 'Barrio Abajo, Centro', 30),
  ('ZI-03', 'Inundación Montes - San Roque', 'inundacion', 'Desbordamiento de cauce', 'Norte-Centro Histórico', 'Montes, San Roque', 30),
  ('ZI-04', 'Inundación Kennedy - Lipaya', 'inundacion', 'Desbordamiento de cauce', 'Suroccidente', 'Kennedy, Lipaya', 20),
  ('ZI-05', 'Inundación Las Malvinas - El Pueblo', 'inundacion', 'Desbordamiento de cauce', 'Suroccidente', 'Las Malvinas, El Pueblo', 20),
  ('ZI-06', 'Inundación La Playa', 'inundacion', 'Desbordamiento de cauce', 'Riomar', 'La Playa', 25),
  ('ZI-07', 'Inundación ribereña Las Flores', 'inundacion', 'Desbordamiento del río Magdalena', 'Riomar', 'Las Flores', 40),
  ('ZD-01', 'Ladera Campo Alegre', 'deslizamiento', 'Ladera Campo Alegre', 'Norte-Centro Histórico', 'Campo Alegre', 35),
  ('ZD-02', 'Ladera El Bosque', 'deslizamiento', 'Ladera suroccidental', 'Suroccidente', 'El Bosque', 35),
  ('ZD-03', 'Ladera Los Olivos - La Pradera', 'deslizamiento', 'Ladera suroccidental', 'Suroccidente', 'Los Olivos, La Pradera', 30),
  ('ZD-04', 'Ladera Nueva Colombia - Me Quejo', 'deslizamiento', 'Ladera suroccidental', 'Suroccidente', 'Nueva Colombia, Me Quejo', 30),
  ('ZD-05', 'Ladera Carrizal', 'deslizamiento', 'Ladera suroccidental', 'Suroccidente', 'Carrizal', 35),
  ('ZF-01', 'Cobertura vegetal Villa San Pedro', 'incendio_forestal', 'Incendio de cobertura vegetal', 'Suroccidente', 'Villa San Pedro', NULL),
  ('ZF-02', 'Cobertura vegetal Ciénaga de Mallorquín', 'incendio_forestal', 'Incendio de cobertura vegetal', 'Riomar', 'La Playa, Las Flores', NULL);
