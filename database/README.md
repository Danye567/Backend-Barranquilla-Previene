# Base de datos: guía paso a paso

Esta guía crea la base de datos desde cero en un computador con XAMPP. Son 8 pasos, se hacen en orden y cada uno dice qué debe salir. Todos los archivos están en la carpeta `database`.

## Antes de empezar

1. Abre el panel de XAMPP y presiona **Start** en **Apache** y en **MySQL**.
2. Entra a phpMyAdmin. Suele ser `http://localhost/phpmyadmin`; si Apache usa otro puerto, agrégalo, por ejemplo `http://localhost:8080/phpmyadmin`.
3. Usa los CSV preparados del proyecto. No los abras ni los guardes en Excel.

Para ejecutar un archivo `.sql` hay dos formas que dan el mismo resultado: importarlo en la pestaña **Importar**, o pegar todo su contenido en la pestaña **SQL** y presionar **Continuar**.

| Archivo | Para qué sirve | Paso |
| --- | --- | --- |
| `00_crear_base.sql` | Crea la base de datos vacía | 1 |
| `01_tablas_datos.sql` | Crea las tablas de los datos del reto | 2 |
| `02_temporales_y_zonas.sql` | Crea las tablas temporales y guarda las 14 zonas | 3 |
| `datos/` | Los tres CSV que se importan y el mapa de zonas | 3 |
| `03_limpieza.sql` | Corrige los datos y los pasa a las tablas finales | 4 |
| `06_comprobacion.sql` | Verifica los totales | 5 y 8 |
| `07_corregir_geografia_campo_alegre.sql` | Ajusta la geografía sintética de Campo Alegre | Después del paso 4 o de restaurar un respaldo |
| `datos/barrios_barranquilla_pot.geojson` | Límite oficial POT usado como referencia | Referencia, no se importa |
| `04_tablas_sistema.sql` | Crea las tablas propias del sistema | 6 |
| `05_alertas.sql` | Genera las alertas de calidad | 7 |
| `respaldo_completo.sql` | Copia de la base ya terminada | Plan B |
| `respaldo_xampp_completo.sql` | Exportación de XAMPP con las 13 tablas, incluidas las temporales | Respaldo completo |

## Paso 1. Crear la base de datos

**Archivo:** `00_crear_base.sql`

1. En la pantalla inicial de phpMyAdmin, abre la pestaña **SQL**.
2. Pega el contenido del archivo y presiona **Continuar**.

**Debe salir:** `barranquilla_previene` en la lista de la izquierda.

**Importante:** desde aquí, haz clic en `barranquilla_previene` antes de ejecutar cualquier archivo.

## Paso 2. Crear las tablas de los datos del reto

**Archivo:** `01_tablas_datos.sql`

1. Haz clic en `barranquilla_previene`.
2. Ejecuta el archivo.

**Debe salir:** cuatro tablas vacías: `zonas`, `inmuebles`, `hogares` y `eventos`.

**Prueba:** ejecuta esto en la pestaña SQL. Debe dar el **error 1452**, que confirma que las relaciones funcionan.

```sql
INSERT INTO hogares (id_hogar, id_inmueble, num_personas)
VALUES ('HOG-PRUEBA', 'INM-NOEXISTE', 1);
```

## Paso 3. Importar los datos originales

**Archivos:** `02_temporales_y_zonas.sql` y los tres CSV de la carpeta `datos`.

1. Haz clic en `barranquilla_previene` y ejecuta `02_temporales_y_zonas.sql`. Crea tres tablas temporales vacías y guarda las 14 zonas.
2. Haz clic en la tabla `tmp_inmuebles`, abre **Importar** y elige `inmuebles.csv`.
3. Usa estas opciones:
    - Juego de caracteres: `utf-8`
    - Omitir desde la primera fila: `1`
    - Formato: `CSV`
    - Columnas separadas por: `,`
    - Columnas encerradas entre: `"`
    - Caracter de escape: `"`
    - Líneas terminadas en: `auto`
4. Repite con `tmp_hogares` y `hogares.csv`.
5. Repite con `tmp_eventos` y `eventos_historicos.csv`.

**Debe salir:** 14 zonas, 915 filas en `tmp_inmuebles`, 1.220 en `tmp_hogares` y 140 en `tmp_eventos`.

```sql
SELECT 'zonas' AS tabla, COUNT(*) AS filas FROM zonas
UNION ALL SELECT 'tmp_inmuebles', COUNT(*) FROM tmp_inmuebles
UNION ALL SELECT 'tmp_hogares', COUNT(*) FROM tmp_hogares
UNION ALL SELECT 'tmp_eventos', COUNT(*) FROM tmp_eventos;
```

## Paso 4. Limpiar y pasar a las tablas finales

**Archivo:** `03_limpieza.sql`

1. Haz clic en `barranquilla_previene`.
2. Ejecuta el archivo **completo**, no por partes.

**Qué hace:** quita 5 duplicados, corrige 3 coordenadas invertidas, unifica 6 barrios en mayúsculas y conserva vacíos los 37 datos que faltan. Las tablas temporales no cambian.

Ejecuta también `07_corregir_geografia_campo_alegre.sql`. Es idempotente y actualiza las tablas finales (y las temporales si existen) para que los puntos y la zona sintéticos de Campo Alegre queden dentro del límite oficial POT.

## Paso 5. Comprobar los datos

**Archivo:** `06_comprobacion.sql`, pero solo después del paso 7. Por ahora usa esta versión corta:

```sql
SELECT 'Inmuebles (910)' AS comprobacion, COUNT(*) AS resultado FROM inmuebles
UNION ALL SELECT 'Hogares (1220)', COUNT(*) FROM hogares
UNION ALL SELECT 'Eventos (140)', COUNT(*) FROM eventos
UNION ALL SELECT 'Personas (4560)', SUM(num_personas) FROM inmuebles
UNION ALL SELECT 'Coordenadas invertidas (0)', COUNT(*) FROM inmuebles WHERE latitud < 0;
```

**Debe salir:** cada resultado igual al número entre paréntesis.

## Paso 6. Crear las tablas del sistema

**Archivo:** `04_tablas_sistema.sql`

1. Haz clic en `barranquilla_previene`.
2. Ejecuta el archivo.

**Debe salir:** seis tablas nuevas y vacías: `usuarios`, `resultados_riesgo`, `plan_zonas`, `alertas_calidad`, `visitas` e `historial_cambios`. En total se ven 13 tablas: 10 del sistema y 3 temporales.

## Paso 7. Generar las alertas de calidad

**Archivo:** `05_alertas.sql`

1. Haz clic en `barranquilla_previene`.
2. Ejecuta el archivo. Si lo ejecutas dos veces, no repite las alertas pendientes.

```sql
SELECT tipo_alerta, COUNT(*) AS casos
FROM alertas_calidad
GROUP BY tipo_alerta WITH ROLLUP;
```

**Debe salir:** 37, 39, 36, 57 y 18, con un total de 187.

Después de calcular el riesgo (`POST /api/riesgos/calcular`), `dato_faltante` sube de 37 a 76 y el total queda en 226: cada inmueble incompleto recibe su alerta, incluidos los 39 con un hogar sin encuesta del SISBÉN.

Después, genera el plan (`POST /api/plan/generar`). `plan_zonas` debe quedar con 14 filas: 8 zonas con `mitigar`, 5 con `reubicar` y 1 con `vigilar`, y en total 109 críticos antes y 48 después.

## Paso 8. Comprobar todo y subirlo al repositorio

**Archivo:** `06_comprobacion.sql`

1. Ejecuta el archivo. Los 13 resultados deben coincidir con el número entre paréntesis.
2. Copia la carpeta `database` completa en la raíz del repositorio backend.
3. Súbela en una rama, por ejemplo `base-datos`, y pide unirla a la versión oficial.
4. Pide a un compañero que siga esta guía en su computador. El paso termina cuando a él también le coinciden los números.

## Plan B: si algo falla o no hay tiempo

`respaldo_completo.sql` contiene las 10 tablas ya limpias y con las alertas. Haz el paso 1, haz clic en `barranquilla_previene` e importa ese archivo. Reemplaza los pasos 2 a 7. No trae las tablas temporales.
Después de importarlo, ejecuta `07_corregir_geografia_campo_alegre.sql` para aplicar el ajuste geográfico.

## Exportación completa de XAMPP

`respaldo_xampp_completo.sql` es la exportación de las 13 tablas de esta guía, con sus datos actuales e incluyendo las tres tablas temporales. Impórtala desde phpMyAdmin con **Importar** para restaurar la base completa. Al hacerlo se reemplazan las tablas del mismo nombre, incluidos usuarios, visitas y resultados; no la importes sobre una base que tenga cambios que quieras conservar.
Después de restaurarla, ejecuta `07_corregir_geografia_campo_alegre.sql`; el script también ajusta las tablas temporales cuando están presentes.

Las viviendas, eventos y zonas siguen siendo sintéticos. Sus coordenadas de Campo Alegre son aproximadas y se acomodaron de forma reproducible dentro del polígono oficial del POT; no representan direcciones ni inmuebles reales. El polígono de amenaza ZD-01 también es simulado. Fuente del límite: [Mapa de Barrios de Barranquilla según el POT](https://www.datos.gov.co/d/qui6-qeux), Alcaldía Distrital de Barranquilla, licencia CC BY-SA 4.0.

## Si sale un error

| Qué pasa | Por qué | Solución |
| --- | --- | --- |
| No database selected | No elegiste la base de datos | Haz clic en `barranquilla_previene` y repite |
| La tabla ya existe | Ya habías ejecutado ese archivo | Sigue con el próximo paso |
| Una temporal tiene una fila de más | Se importaron los títulos | Vacíala con `TRUNCATE TABLE` y omite 1 fila al importar |
| Una temporal tiene el doble de filas | Se importó dos veces | Vacíala con `TRUNCATE TABLE` e importa una sola vez |
| Error por número de columnas | Separador o tabla equivocada | Usa coma y revisa la tabla elegida |

Para empezar de cero, borra la base de datos y vuelve al paso 1. **Esto elimina todo, también las visitas y los resultados:**

```sql
DROP DATABASE barranquilla_previene;
```
