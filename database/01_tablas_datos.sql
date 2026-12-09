-- Barranquilla Previene: tablas con los datos del reto
-- Orden: zonas, inmuebles, hogares, eventos
-- OJO: borra y vuelve a crear las cuatro tablas. Ejecutar solo antes de tener datos que conservar.

ALTER DATABASE barranquilla_previene CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

DROP TABLE IF EXISTS eventos;
DROP TABLE IF EXISTS hogares;
DROP TABLE IF EXISTS inmuebles;
DROP TABLE IF EXISTS zonas;

CREATE TABLE zonas (
  id_zona            VARCHAR(10)  NOT NULL,
  nombre_zona        VARCHAR(100) NOT NULL,
  tipo_amenaza       ENUM('inundacion','deslizamiento','incendio_forestal') NOT NULL,
  fuente             VARCHAR(60)  NOT NULL,
  localidad          VARCHAR(50)  NOT NULL,
  barrios            VARCHAR(150) NOT NULL,
  umbral_lluvia_mm_h SMALLINT     NULL,
  PRIMARY KEY (id_zona)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE inmuebles (
  id_inmueble             VARCHAR(12)  NOT NULL,
  codigo_predial          VARCHAR(30)  NULL,
  direccion_aprox         VARCHAR(100) NOT NULL,
  barrio                  VARCHAR(60)  NOT NULL,
  localidad               VARCHAR(50)  NOT NULL,
  latitud                 DECIMAL(9,6) NOT NULL,
  longitud                DECIMAL(9,6) NOT NULL,
  id_zona                 VARCHAR(10)  NOT NULL,
  tipo_amenaza            ENUM('inundacion','deslizamiento','incendio_forestal') NOT NULL,
  fuente_amenaza          VARCHAR(60)  NOT NULL,
  nivel_amenaza           ENUM('alta','media','baja') NOT NULL,
  distancia_cauce_m       SMALLINT     NULL,
  distancia_vegetacion_m  SMALLINT     NULL,
  pendiente_terreno_pct   DECIMAL(5,2) NULL,
  uso                     ENUM('Residencial','Mixto','Comercial') NOT NULL,
  estrato                 TINYINT      NULL,
  tipo_ocupacion          ENUM('Formal','Informal') NOT NULL,
  material_predominante   ENUM('Bloque/concreto','Bahareque','Madera','Materiales recuperados','Mixto') NULL,
  num_pisos               TINYINT      NULL,
  anio_construccion_aprox SMALLINT     NULL,
  estado_estructural      ENUM('Bueno','Regular','Malo') NULL,
  area_construida_m2      SMALLINT     NULL,
  tiene_alcantarillado    BOOLEAN      NULL,
  tiene_muro_contencion   BOOLEAN      NULL,
  eventos_previos         TINYINT      NOT NULL DEFAULT 0,
  fecha_ultimo_evento     DATE         NULL,
  num_hogares             TINYINT      NOT NULL DEFAULT 0,
  num_personas            SMALLINT     NOT NULL DEFAULT 0,
  menores_5               SMALLINT     NOT NULL DEFAULT 0,
  adultos_mayores         SMALLINT     NOT NULL DEFAULT 0,
  personas_discapacidad   SMALLINT     NOT NULL DEFAULT 0,
  avaluo_catastral_cop    BIGINT       NULL,
  fecha_ultima_visita     DATE         NULL,
  PRIMARY KEY (id_inmueble),
  CONSTRAINT fk_inmuebles_zonas
    FOREIGN KEY (id_zona) REFERENCES zonas (id_zona)
    ON DELETE RESTRICT
    ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE hogares (
  id_hogar                 VARCHAR(12) NOT NULL,
  id_inmueble              VARCHAR(12) NOT NULL,
  num_personas             TINYINT     NOT NULL,
  menores_5                TINYINT     NOT NULL DEFAULT 0,
  adultos_mayores          TINYINT     NOT NULL DEFAULT 0,
  personas_discapacidad    TINYINT     NOT NULL DEFAULT 0,
  jefe_hogar_sexo          ENUM('F','M') NULL,
  jefe_hogar_rango_edad    ENUM('18-28','29-45','46-60','60+') NULL,
  grupo_sisben             ENUM('A','B','C','D','Sin encuesta') NOT NULL DEFAULT 'Sin encuesta',
  tenencia                 ENUM('Propia','Arriendo','Posesión sin título','Familiar/cedida') NULL,
  canal_contacto_preferido ENUM('WhatsApp','Llamada','SMS','Visita presencial') NULL,
  telefono_enmascarado     VARCHAR(20) NULL,
  acepta_notificaciones    BOOLEAN     NOT NULL DEFAULT FALSE,
  PRIMARY KEY (id_hogar),
  CONSTRAINT fk_hogares_inmuebles
    FOREIGN KEY (id_inmueble) REFERENCES inmuebles (id_inmueble)
    ON DELETE RESTRICT
    ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE eventos (
  id_evento            VARCHAR(12)  NOT NULL,
  fecha                DATE         NOT NULL,
  tipo_evento          VARCHAR(60)  NOT NULL,
  id_zona              VARCHAR(10)  NOT NULL,
  barrio               VARCHAR(60)  NOT NULL,
  latitud              DECIMAL(9,6) NOT NULL,
  longitud             DECIMAL(9,6) NOT NULL,
  lluvia_mm_24h        DECIMAL(6,2) NULL,
  viviendas_afectadas  SMALLINT     NOT NULL DEFAULT 0,
  viviendas_destruidas SMALLINT     NOT NULL DEFAULT 0,
  personas_afectadas   SMALLINT     NOT NULL DEFAULT 0,
  personas_heridas     SMALLINT     NOT NULL DEFAULT 0,
  atendido_por         VARCHAR(60)  NULL,
  PRIMARY KEY (id_evento),
  CONSTRAINT fk_eventos_zonas
    FOREIGN KEY (id_zona) REFERENCES zonas (id_zona)
    ON DELETE RESTRICT
    ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
