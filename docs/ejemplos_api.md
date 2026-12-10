# Ejemplos de la API

Ejemplos para las rutas de la sección 11 de `PLAN.md`, usando los datos sintéticos
del proyecto. Las listas se pueden paginar con `page` y `page_size`. Las respuestas
de la API suelen envolver el resultado en `data`; las listas incluyen `meta`. Las
rutas de oficina requieren sesión de `oficina`; `mis-visitas` y la actualización
de una visita requieren la sesión de `campo`. Los IDs de visita y de usuario de
campo son ilustrativos: para ejecutar una solicitud de escritura deben existir y
pertenecer al usuario autenticado.

## Consulta pública

### `GET /api/publico/zonas`

Devuelve GeoJSON directamente, sin envoltura `data`. Las geometrías aquí se
simplifican solo para mostrar la estructura.

```json
{
  "type": "FeatureCollection",
  "features": [
    {
      "type": "Feature",
      "geometry": {
        "type": "Polygon",
        "coordinates": [[[-74.82, 10.97], [-74.81, 10.97], [-74.81, 10.98], [-74.82, 10.97]]]
      },
      "properties": {
        "id_zona": "ZI-01",
        "nombre_zona": "Inundación Rebolo - La Chinita",
        "tipo_amenaza": "inundacion",
        "localidad": "Suroriente",
        "barrios": "Rebolo, La Chinita",
        "nivel_amenaza": "alta",
        "elemento": "zona",
        "total_inmuebles": 95,
        "total_personas": 497,
        "total_criticos": 18,
        "total_altos": 37,
        "orden": 1,
        "medida": "reubicar"
      }
    },
    {
      "type": "Feature",
      "geometry": {"type": "LineString", "coordinates": [[-74.82, 10.97], [-74.81, 10.98]]},
      "properties": {"id_zona": "ZI-01", "elemento": "cauce"}
    }
  ],
  "meta": {"riesgo_calculado": true}
}
```

### `GET /api/publico/barrios`

```json
{
  "data": [
    {
      "barrio": "La Chinita",
      "localidad": "Suroriente",
      "zonas": ["ZI-01"],
      "total_inmuebles": 20,
      "total_alto_o_critico": 8,
      "pct_alto_o_critico": 40.0
    }
  ],
  "meta": {"riesgo_calculado": true, "minimo_publico": 5}
}
```

## Sesión y mapa privado

### `POST /api/login`

Solicitud:

```json
{"usuario": "demo_oficina", "contrasena": "contraseña-local"}
```

Respuesta JSON; la cookie HttpOnly `access_token` se envía en el encabezado
`Set-Cookie`:

```json
{
  "data": {
    "id_usuario": 8,
    "nombre": "Usuario de prueba",
    "usuario": "demo_oficina",
    "rol": "oficina"
  }
}
```

### `GET /api/inmuebles?q=INM-00002&page_size=1`

```json
{
  "data": [
    {
      "id_inmueble": "INM-00002",
      "id_zona": "ZI-01",
      "barrio": "La Chinita",
      "puntaje": 32.65,
      "nivel": "alto",
      "posicion": 233,
      "incompleto": false,
      "explicacion": "Amenaza 82.67/100; vulnerabilidad física 74.00/100; vulnerabilidad social 44.50/100."
    }
  ],
  "meta": {"page": 1, "page_size": 1, "total": 1, "riesgo_calculado": true}
}
```

### `GET /api/inmuebles/INM-00002`

La respuesta incluye los campos del inmueble y los resultados del modelo.

```json
{
  "data": {
    "id_inmueble": "INM-00002",
    "id_zona": "ZI-01",
    "tipo_amenaza": "inundacion",
    "amenaza": 82.67,
    "vulnerabilidad_fisica": 74.0,
    "vulnerabilidad_social": 44.5,
    "exposicion": 0.67,
    "puntaje": 32.65,
    "nivel": "alto",
    "posicion": 233,
    "incompleto": false,
    "explicacion": "Amenaza 82.67/100; vulnerabilidad física 74.00/100; vulnerabilidad social 44.50/100."
  }
}
```

## Plan e indicadores

### `GET /api/plan`

```json
{
  "data": [
    {
      "id_zona": "ZI-01",
      "nombre_zona": "Inundación Rebolo - La Chinita",
      "tipo_amenaza": "inundacion",
      "localidad": "Suroriente",
      "orden": 1,
      "medida": "reubicar",
      "justificacion": "Reubicar: 7 de 18 inmuebles críticos (59 personas) tienen amenaza alta y casa en mal estado, y la obra con mejoramiento no los saca de crítico.",
      "criticos_antes": 18,
      "criticos_despues": 11,
      "personas_antes": 167,
      "personas_despues": 108,
      "total_inmuebles": 95,
      "total_personas": 497
    }
  ],
  "meta": {"plan_generado": true, "reglas_aprobadas": true}
}
```

### `GET /api/plan/simulacion`

`zonas` contiene un elemento por zona; aquí se muestra uno como ejemplo.

```json
{
  "data": {
    "zonas": [
      {
        "id_zona": "ZI-01",
        "orden": 1,
        "medida": "reubicar",
        "criticos_antes": 18,
        "criticos_despues": 11,
        "personas_antes": 167,
        "personas_despues": 108
      }
    ],
    "totales": {
      "total_zonas": 14,
      "por_medida": {"mitigar": 8, "reubicar": 5, "vigilar": 1},
      "criticos_antes": 109,
      "criticos_despues": 48,
      "criticos_que_bajan": 61,
      "personas_antes": 880,
      "personas_despues": 403
    }
  }
}
```

### `GET /api/indicadores`

```json
{
  "data": {
    "por_nivel": [
      {
        "nivel": "critico",
        "total_inmuebles": 109,
        "total_personas": 880,
        "menores_5": 174,
        "adultos_mayores": 103,
        "personas_discapacidad": 18
      }
    ],
    "criticos": {
      "total_inmuebles": 109,
      "total_personas": 880,
      "menores_5": 174,
      "adultos_mayores": 103,
      "personas_discapacidad": 18
    },
    "riesgo_calculado": true,
    "nota": null
  }
}
```

### `GET /api/alertas?page=1&page_size=1`

```json
{
  "data": [
    {
      "id_alerta": 400,
      "id_inmueble": "INM-00633",
      "id_hogar": null,
      "tipo_alerta": "dato_faltante",
      "descripcion": "Datos faltantes para evaluar el riesgo: grupo SISBÉN",
      "accion": "Asignar visita de verificación",
      "estado_alerta": "pendiente",
      "creada_en": "2026-12-09T15:47:29",
      "resuelta_en": null,
      "puntaje": 1.8,
      "nivel": "bajo"
    }
  ],
  "meta": {"page": 1, "page_size": 1, "total": 226}
}
```

### `GET /api/resultados.csv`

Devuelve un archivo CSV, no JSON. La primera fila contiene los nombres de las
columnas; por ejemplo:

```csv
id_inmueble,amenaza,vulnerabilidad_fisica,vulnerabilidad_social,exposicion,puntaje,nivel,posicion,incompleto,explicacion,calculado_en
INM-00002,82.67,74.00,44.50,0.67,32.65,alto,233,0,"[explicacion del modelo]",2026-12-10 11:09:30
```

## Visitas

### `GET /api/visitas?page=1&page_size=1`

```json
{
  "data": [
    {
      "id_visita": 7,
      "id_inmueble": "INM-00020",
      "id_usuario": 3,
      "motivo": "Verificar estado estructural",
      "estado_visita": "asignada",
      "fecha_limite": "2026-12-11",
      "fecha_cierre": null
    }
  ],
  "meta": {"page": 1, "page_size": 1, "total": 1}
}
```

### `POST /api/visitas`

La cuenta asignada debe ser un usuario de campo activo.

Solicitud:

```json
{
  "id_inmueble": "INM-00002",
  "id_usuario": 3,
  "motivo": "Verificar estado estructural",
  "fecha_limite": "2026-12-11"
}
```

Respuesta `201 Created`:

```json
{"data": {"id_visita": 7}}
```

### `GET /api/mis-visitas?page=1&page_size=1`

Tiene la misma estructura paginada que `GET /api/visitas`, limitada a las visitas
del usuario de campo autenticado.

### `PUT /api/visitas/7`

Solicitud:

```json
{
  "estado_visita": "completada",
  "estado_estructural": "Regular",
  "hogares": [{"id_hogar": "HOG-00002", "num_personas": 4}]
}
```

Respuesta:

```json
{
  "data": {
    "id_visita": 7,
    "estado_visita": "completada",
    "riesgo_recalculado": true,
    "inmuebles_recalculados": 910,
    "detalle": "Los datos se guardaron y se recalcularon los riesgos."
  }
}
```

## Carga masiva

### `POST /api/cargas`

Es `multipart/form-data`, no JSON. En la primera solicitud se envían
`tipo_archivo=hogares`, `archivo=hogares.csv` y `confirmar=false`. La respuesta
JSON de vista previa no guarda filas:

```json
{
  "data": {
    "filas_leidas": 1,
    "filas_validas": 0,
    "errores": [
      {"fila": 2, "error": "id_inmueble no existe"}
    ],
    "guardado": false
  }
}
```

Después de corregir el archivo, se vuelve a enviar con `confirmar=true`. La
respuesta de éxito incluye `guardado: true`; los archivos con errores se rechazan
sin insertar filas.
