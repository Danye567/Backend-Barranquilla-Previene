-- Paso 6: tablas propias del sistema
-- Orden: usuarios, resultados_riesgo, plan_zonas, alertas_calidad, visitas, historial_cambios

CREATE TABLE usuarios (
  id_usuario      INT UNSIGNED NOT NULL AUTO_INCREMENT,
  nombre          VARCHAR(100) NOT NULL,
  usuario         VARCHAR(50)  NOT NULL,
  contrasena_hash VARCHAR(255) NOT NULL,
  rol             ENUM('oficina','campo') NOT NULL,
  activo          BOOLEAN      NOT NULL DEFAULT TRUE,
  creado_en       TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id_usuario),
  UNIQUE KEY uq_usuarios_usuario (usuario)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Una fila por inmueble. Los cuatro componentes se guardan de 0 a 100
CREATE TABLE resultados_riesgo (
  id_inmueble           VARCHAR(12)  NOT NULL,
  amenaza               DECIMAL(5,2) NOT NULL,
  vulnerabilidad_fisica DECIMAL(5,2) NULL,
  vulnerabilidad_social DECIMAL(5,2) NULL,
  exposicion            DECIMAL(5,2) NOT NULL,
  puntaje               DECIMAL(5,2) NOT NULL,
  nivel                 ENUM('critico','alto','medio','bajo') NOT NULL,
  posicion              SMALLINT UNSIGNED NOT NULL,
  incompleto            BOOLEAN      NOT NULL DEFAULT FALSE,
  explicacion           TEXT         NOT NULL,
  calculado_en          TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id_inmueble),
  CONSTRAINT fk_resultados_inmuebles
    FOREIGN KEY (id_inmueble) REFERENCES inmuebles (id_inmueble)
    ON DELETE RESTRICT
    ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Una fila por zona
CREATE TABLE plan_zonas (
  id_zona          VARCHAR(10)  NOT NULL,
  orden            TINYINT UNSIGNED NOT NULL,
  medida           ENUM('mitigar','reubicar','vigilar','comunicar') NOT NULL,
  justificacion    VARCHAR(500) NOT NULL,
  criticos_antes   SMALLINT UNSIGNED NOT NULL DEFAULT 0,
  criticos_despues SMALLINT UNSIGNED NOT NULL DEFAULT 0,
  personas_antes   SMALLINT UNSIGNED NOT NULL DEFAULT 0,
  personas_despues SMALLINT UNSIGNED NOT NULL DEFAULT 0,
  calculado_en     TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id_zona),
  CONSTRAINT fk_plan_zonas
    FOREIGN KEY (id_zona) REFERENCES zonas (id_zona)
    ON DELETE RESTRICT
    ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE alertas_calidad (
  id_alerta     INT UNSIGNED NOT NULL AUTO_INCREMENT,
  id_inmueble   VARCHAR(12)  NOT NULL,
  id_hogar      VARCHAR(12)  NULL,
  tipo_alerta   ENUM('dato_faltante','construccion_sin_visita','hogar_solo_menores',
                     'evento_antes_construccion','visita_antes_construccion') NOT NULL,
  descripcion   VARCHAR(255) NOT NULL,
  accion        VARCHAR(100) NOT NULL,
  estado_alerta ENUM('pendiente','resuelta') NOT NULL DEFAULT 'pendiente',
  creada_en     TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
  resuelta_en   DATETIME     NULL,
  PRIMARY KEY (id_alerta),
  CONSTRAINT fk_alertas_inmuebles
    FOREIGN KEY (id_inmueble) REFERENCES inmuebles (id_inmueble)
    ON DELETE RESTRICT
    ON UPDATE CASCADE,
  CONSTRAINT fk_alertas_hogares
    FOREIGN KEY (id_hogar) REFERENCES hogares (id_hogar)
    ON DELETE RESTRICT
    ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Cada fila es una tarea asignada a un funcionario de campo
CREATE TABLE visitas (
  id_visita     INT UNSIGNED NOT NULL AUTO_INCREMENT,
  id_inmueble   VARCHAR(12)  NOT NULL,
  id_usuario    INT UNSIGNED NOT NULL,
  id_alerta     INT UNSIGNED NULL,
  motivo        VARCHAR(255) NOT NULL,
  estado_visita ENUM('asignada','en_proceso','completada') NOT NULL DEFAULT 'asignada',
  fecha_limite  DATE         NULL,
  creada_en     TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
  fecha_cierre  DATETIME     NULL,
  PRIMARY KEY (id_visita),
  CONSTRAINT fk_visitas_inmuebles
    FOREIGN KEY (id_inmueble) REFERENCES inmuebles (id_inmueble)
    ON DELETE RESTRICT
    ON UPDATE CASCADE,
  CONSTRAINT fk_visitas_usuarios
    FOREIGN KEY (id_usuario) REFERENCES usuarios (id_usuario)
    ON DELETE RESTRICT
    ON UPDATE CASCADE,
  CONSTRAINT fk_visitas_alertas
    FOREIGN KEY (id_alerta) REFERENCES alertas_calidad (id_alerta)
    ON DELETE RESTRICT
    ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- Una fila por cada dato que cambia en una visita
CREATE TABLE historial_cambios (
  id_cambio      INT UNSIGNED NOT NULL AUTO_INCREMENT,
  id_visita      INT UNSIGNED NOT NULL,
  id_hogar       VARCHAR(12)  NULL,
  campo          VARCHAR(60)  NOT NULL,
  valor_anterior VARCHAR(255) NULL,
  valor_nuevo    VARCHAR(255) NULL,
  cambiado_en    TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id_cambio),
  CONSTRAINT fk_historial_visitas
    FOREIGN KEY (id_visita) REFERENCES visitas (id_visita)
    ON DELETE RESTRICT
    ON UPDATE CASCADE,
  CONSTRAINT fk_historial_hogares
    FOREIGN KEY (id_hogar) REFERENCES hogares (id_hogar)
    ON DELETE RESTRICT
    ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
