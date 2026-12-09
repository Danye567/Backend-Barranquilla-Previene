-- Paso 7: generar las alertas de calidad
-- Se puede ejecutar varias veces: no repite una alerta que siga pendiente

-- 1. Falta el material o el estado estructural
INSERT INTO alertas_calidad (id_inmueble, id_hogar, tipo_alerta, descripcion, accion)
SELECT i.id_inmueble, NULL, 'dato_faltante',
       CASE WHEN i.material_predominante IS NULL AND i.estado_estructural IS NULL
              THEN 'Faltan el material y el estado estructural'
            WHEN i.material_predominante IS NULL THEN 'Falta el material predominante'
            ELSE 'Falta el estado estructural' END,
       'Visita técnica'
FROM inmuebles i
WHERE (i.material_predominante IS NULL OR i.estado_estructural IS NULL)
  AND NOT EXISTS (
    SELECT 1 FROM alertas_calidad a
    WHERE a.id_inmueble = i.id_inmueble AND a.tipo_alerta = 'dato_faltante'
      AND a.estado_alerta = 'pendiente'
  );

-- 2. Construcción de 2026 que nunca ha sido visitada
INSERT INTO alertas_calidad (id_inmueble, id_hogar, tipo_alerta, descripcion, accion)
SELECT i.id_inmueble, NULL, 'construccion_sin_visita',
       'Construcción de 2026 sin visita técnica',
       'Primera visita'
FROM inmuebles i
WHERE i.anio_construccion_aprox = 2026
  AND i.fecha_ultima_visita IS NULL
  AND NOT EXISTS (
    SELECT 1 FROM alertas_calidad a
    WHERE a.id_inmueble = i.id_inmueble AND a.tipo_alerta = 'construccion_sin_visita'
      AND a.estado_alerta = 'pendiente'
  );

-- 3. Hogar donde todas las personas son menores de 5 años
INSERT INTO alertas_calidad (id_inmueble, id_hogar, tipo_alerta, descripcion, accion)
SELECT h.id_inmueble, h.id_hogar, 'hogar_solo_menores',
       CONCAT('El hogar tiene ', h.num_personas, ' persona(s) y todas son menores de 5 años'),
       'Verificar la composición del hogar'
FROM hogares h
WHERE h.num_personas > 0
  AND h.menores_5 >= h.num_personas
  AND NOT EXISTS (
    SELECT 1 FROM alertas_calidad a
    WHERE a.id_inmueble = h.id_inmueble AND a.tipo_alerta = 'hogar_solo_menores'
      AND a.estado_alerta = 'pendiente' AND a.id_hogar = h.id_hogar
  );

-- 4. El último evento es anterior al año de construcción
INSERT INTO alertas_calidad (id_inmueble, id_hogar, tipo_alerta, descripcion, accion)
SELECT i.id_inmueble, NULL, 'evento_antes_construccion',
       CONCAT('Construcción en ', i.anio_construccion_aprox, ' y evento en ', YEAR(i.fecha_ultimo_evento)),
       'Revisar el año o el evento'
FROM inmuebles i
WHERE YEAR(i.fecha_ultimo_evento) < i.anio_construccion_aprox
  AND NOT EXISTS (
    SELECT 1 FROM alertas_calidad a
    WHERE a.id_inmueble = i.id_inmueble AND a.tipo_alerta = 'evento_antes_construccion'
      AND a.estado_alerta = 'pendiente'
  );

-- 5. La última visita es anterior al año de construcción
INSERT INTO alertas_calidad (id_inmueble, id_hogar, tipo_alerta, descripcion, accion)
SELECT i.id_inmueble, NULL, 'visita_antes_construccion',
       CONCAT('Construcción en ', i.anio_construccion_aprox, ' y visita en ', YEAR(i.fecha_ultima_visita)),
       'Revisar el año o la visita'
FROM inmuebles i
WHERE YEAR(i.fecha_ultima_visita) < i.anio_construccion_aprox
  AND NOT EXISTS (
    SELECT 1 FROM alertas_calidad a
    WHERE a.id_inmueble = i.id_inmueble AND a.tipo_alerta = 'visita_antes_construccion'
      AND a.estado_alerta = 'pendiente'
  );
