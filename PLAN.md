# Barranquilla Previene: plan del equipo

Este archivo tiene las reglas, los requerimientos y el orden de trabajo del proyecto. Es igual para los cuatro integrantes. Si algo se decidió por WhatsApp pero no está aquí, todavía no es una decisión oficial.

**Entrega:** jueves 10 de diciembre de 2026, 3:00 p. m., en DoraHacks. Nuestra meta es tener la versión final subida a las 2:00 p. m.

## Índice

1. [Qué construimos](#1-qué-construimos)
2. [Requerimientos](#2-requerimientos)
3. [Equipo y responsables](#3-equipo-y-responsables)
4. [Tecnologías y carpetas](#4-tecnologías-y-carpetas)
5. [Orden de trabajo](#5-orden-de-trabajo)
6. [Cómo trabajamos con Git](#6-cómo-trabajamos-con-git)
7. [Contraseñas y archivo .env](#7-contraseñas-y-archivo-env)
8. [Reglas del código y uso de IA](#8-reglas-del-código-y-uso-de-ia)
9. [Cálculo del riesgo](#9-cálculo-del-riesgo)
10. [Nombres de los campos](#10-nombres-de-los-campos)
11. [Rutas de la API](#11-rutas-de-la-api)
12. [Decisiones pendientes](#12-decisiones-pendientes)

## 1. Qué construimos

Una página web que muestra qué casas de Barranquilla están en riesgo, explica por qué y propone qué hacer primero en cada zona.

La ciudad no puede atender todo al mismo tiempo. El sistema le ayuda a decidir **dónde intervenir, con qué medida y en qué orden**, antes del desastre. Cubre tres amenazas: inundación, deslizamiento e incendio de cobertura vegetal.

El sistema hace cuatro cosas:

1. Recibe los datos de inmuebles, hogares y zonas, y los limpia.
2. Calcula el riesgo de cada inmueble, de 0 a 100, y explica el resultado.
3. Arma un plan por zona, con una medida y un orden de intervención.
4. Simula el plan y estima cuántos inmuebles críticos bajarían de nivel.

**Nuestro diferencial:** detectamos datos que faltan o que no cuadran, incluso los que el reto no menciona, y los convertimos en visitas para un funcionario. El sistema nunca inventa un dato.

## 2. Requerimientos

### Obligatorios

| # | Requerimiento | Qué debe cumplir |
|---|---|---|
| R1 | Cargar y limpiar datos | Corrige duplicados, coordenadas invertidas y barrios inconsistentes. Los vacíos se marcan |
| R2 | Mapa interactivo | Muestra zonas de amenaza, cauces e inmuebles coloreados por nivel de riesgo |
| R3 | Modelo de riesgo | Da un puntaje de 0 a 100 y un nivel por inmueble: crítico, alto, medio o bajo |
| R4 | Lista priorizada | Se filtra por localidad, barrio, zona y tipo de amenaza |
| R5 | Explicación por inmueble | Dice qué variables subieron el puntaje |
| R6 | Plan por zona | Muestra medida, inmuebles y personas que cubre, orden y regla que lo justifica |
| R7 | Indicadores y metas | Inmuebles y personas por nivel; menores de 5 años, adultos mayores y personas con discapacidad en riesgo crítico; críticos que bajarían de nivel con el plan |
| R8 | Privacidad y roles | La vista pública solo muestra totales por zona o barrio, nunca datos de hogares |

Un mensaje dirigido a un hogar solo se envía si ese hogar tiene `acepta_notificaciones` en verdadero.

### Adicionales que queremos

- Gestión de visitas: la oficina asigna y el funcionario de campo actualiza los datos desde su celular.
- Carga masiva de archivos, con revisión de errores antes de guardar.
- Bonus: ficha imprimible para la familia.

### Fuera de alcance

Imágenes satelitales o de drones, integración real con sistemas de la Alcaldía, y datos personales o teléfonos reales.

### Perfiles

| Perfil | Valor de `rol` | Qué puede hacer |
|---|---|---|
| Consulta pública | No ingresa | Ver totales por zona |
| Oficina de Gestión del Riesgo | `oficina` | Ver todo, cargar datos y asignar visitas |
| Funcionario de campo | `campo` | Ver y actualizar solo las visitas que tiene asignadas |

### Cómo nos califican

| Criterio | Peso |
|---|---|
| Impacto en la prevención y en poblaciones vulnerables | 25 % |
| Uso de datos y calidad técnica | 25 % |
| Calidad del plan de prevención | 15 % |
| Viabilidad para la administración | 15 % |
| Interoperabilidad y escalabilidad | 10 % |
| Privacidad y protección de datos | 10 % |
| Bonus | Hasta 5 puntos |

### Qué entregamos

| Entregable | Responsable |
|---|---|
| Prototipo funcional, con instrucciones para ejecutarlo en el `README.md` | Todos; el README, quien tome la parte B del servidor |
| Modelo de riesgo y archivo de resultados | Anthony |
| Plan por zona | Anthony |
| Documento de integración, máximo 3 páginas | Anthony, con aportes de Isaac y José |
| Video de la demo, para subir con los repositorios | José |
| Pitch de 5 minutos con demo, más 2 minutos de preguntas | Anthony presenta, Danielis maneja la demo |
| Proyecto en DoraHacks, con los cuatro registrados | Danielis |

## 3. Equipo y responsables

Cada área tiene un responsable. Los demás pueden ayudar, pero esa persona responde por que quede terminada.

| Responsable | Área | Repositorio y carpetas |
|---|---|---|
| Anthony | Base de datos, cálculo del riesgo, plan y simulación | Backend: `database/` y los archivos de cálculo en `backend/` |
| Danielis (líder) | Diseño y pantallas | Frontend: todo el repositorio |
| Isaac o José | Servidor, parte A: mapa, ficha, plan, indicadores y alertas | Backend: `backend/` |
| Isaac o José | Servidor, parte B: ingreso, perfiles, visitas, carga masiva y pruebas con Postman | Backend: `backend/` |

**Antes de modificar un archivo de otra área, avisa a su responsable.**

## 4. Tecnologías y carpetas

| Parte | Tecnología |
|---|---|
| Pantallas | React con TypeScript, Vite y React Router |
| Mapa | Leaflet con OpenStreetMap |
| Servidor | Python con FastAPI |
| Base de datos | MySQL/MariaDB con XAMPP |
| Pruebas de la API | Postman |

El proyecto está en **dos repositorios** de GitHub:

- Backend: `https://github.com/Danye567/Backend-Barranquilla-Previene`
- Frontend: `https://github.com/Danye567/Frontend-Barranquilla-Previene`

Cada uno los clona **uno al lado del otro**, dentro de una misma carpeta y con los nombres `backend` y `frontend` (ver [sección 6](#6-cómo-trabajamos-con-git)). La carpeta de afuera no es un repositorio.

```text
barranquilla-previene/            Carpeta de cada uno; no se sube
├── backend/                      Repositorio del backend
│   ├── PLAN.md                   Este archivo; vale para los dos repositorios
│   ├── CLAUDE.md                 Instrucciones para Claude Code
│   ├── README.md                 Cómo instalar y ejecutar el servidor
│   ├── .gitignore                Lo que Git no debe subir
│   ├── .env.example              Plantilla de configuración; sí se sube
│   ├── .env                      Configuración de cada uno; no se sube
│   ├── database/                 Archivos SQL y datos del reto
│   ├── backend/                  Código del servidor: app/ y requirements.txt
│   └── docs/                     Fundamentos, modelo e integración
└── frontend/                     Repositorio del frontend
    ├── CLAUDE.md                 Pide leer ../backend/PLAN.md
    ├── .gitignore
    └── BARRANQUILLA-PREVIENE/
        └── frontend/             Proyecto de React con Vite
```

El `.env` va en la raíz del repositorio backend, aunque el código esté en `backend/backend/`. Por eso `config.py` debe buscarlo en esa raíz.

El proyecto de pantallas lo creó Danielis con Vite. Cada repositorio tendrá su `README.md` cuando el servidor y las pantallas ya se puedan ejecutar.

La demo se prepara en local. Publicarla en internet queda para el final, si sobra tiempo.

## 5. Orden de trabajo

Una tarea se puede empezar cuando ya está listo lo que aparece en "Necesita". Está terminada solo cuando cumple "Listo cuando". "Ya casi" no cuenta.

Marca la casilla con `[x]` en el mismo pull request que termina la tarea.

### Etapa 1. Preparar (martes 8)

- [x] **1. Repositorios** · Danielis crea los dos e invita al equipo; Anthony sube el plan y la configuración al backend
  - Necesita: nada
  - Listo cuando: los cuatro clonaron los dos repositorios y cada uno subió una rama de prueba
- [x] **2. Base de datos en el repositorio backend** · Anthony
  - Necesita: 1
  - Listo cuando: otro integrante crea la base y los 13 totales de `06_comprobacion.sql` le coinciden
- [x] **3. Cerrar el modelo de riesgo** · Anthony propone, todos aprueban
  - Necesita: nada
  - Listo cuando: cada valor y cada peso está escrito con su razón, y se puede calcular una casa a mano
- [x] **4. Servidor encendido** · Isaac y José
  - Necesita: 1, 2 y la decisión del lenguaje
  - Listo cuando: una ruta de prueba responde con un dato leído de MySQL
- [x] **5. Proyecto de pantallas** · Danielis
  - Necesita: 1
  - Listo cuando: los demás lo descargan y lo abren en su computador
- [x] **6. Acordar los ejemplos de la API** · Isaac, José y Danielis
  - Necesita: las secciones 10 y 11 de este plan
  - Listo cuando: hay un JSON de ejemplo por ruta y las pantallas pueden avanzar con datos de prueba

### Etapa 2. Conectar (miércoles, primera meta del día)

- [x] **7. Una casa de punta a punta** · Todos
  - Necesita: 2, 4 y 5
  - Listo cuando: la casa INM-00002 sale de MySQL, pasa por el servidor y se ve en la pantalla

### Etapa 3. Construir lo central (miércoles)

- [x] **8. Calcular el riesgo** · Anthony
  - Necesita: 2, 3 y la decisión del lenguaje
  - Listo cuando: tres casas dan lo mismo que a mano, y los 910 inmuebles tienen puntaje, nivel, posición y explicación
- [x] **9. Mapa, lista y ficha** · Danielis y servidor parte A
  - Necesita: 6 para empezar, 8 para terminar
  - Listo cuando: se filtra, se abre una casa y se entiende su puntaje
- [x] **10. Plan y simulación** · Anthony y servidor parte A
  - Necesita: 8
  - Listo cuando: las 14 zonas tienen medida, orden y justificación, y se sabe cuántos críticos bajan de nivel
- [x] **11. Ingreso, roles y vista pública** · Servidor parte B y Danielis
  - Necesita: 4 para empezar, 8 para los totales
  - Listo cuando: sin ingresar no se obtiene ningún dato de hogares, ni siquiera llamando a la API directamente
- [x] **12. Indicadores** · Servidor parte A y Danielis
  - Necesita: 8 y 10
  - Listo cuando: los totales coinciden con los de la base de datos

### Etapa 4. Completar (miércoles en la noche)

- [x] **13. Calidad de datos y visitas** · Servidor parte B y Danielis
  - Necesita: 8 y 11
  - Listo cuando: se asigna una visita, se guarda el dato y cambia el puntaje
- [x] **14. Carga masiva** · Servidor parte B y Danielis
  - Necesita: 11
  - Listo cuando: muestra los errores del archivo antes de guardar
- [x] **15. Bonus: ficha para la familia** · Danielis
  - Necesita: 9
  - Listo cuando: funciona en la demo

### Etapa 5. Entregar (jueves)

- [ ] **16. Documentos, video y pitch** · Según la tabla de entregables
  - Se empieza el miércoles
  - Listo cuando: todo está en DoraHacks y el pitch se ensayó completo
  - [ ] Documento de integración · Anthony
  - [ ] Video de la demo · José
  - [ ] Guion y presentación del pitch · Anthony
  - [ ] Proyecto en DoraHacks con los dos repositorios, el documento y el video · Danielis

### Metas por hora

| Momento | Debe estar funcionando |
|---|---|
| Miércoles 1:00 p. m. | Datos en MySQL y riesgo calculado |
| Miércoles 5:00 p. m. | Mapa con datos reales y ficha |
| Miércoles 9:00 p. m. | Plan por zona y simulación |
| Miércoles en la noche | Roles, indicadores y calidad de datos |
| Jueves 10:00 a. m. | **No entra nada nuevo:** solo errores y documentos |
| Jueves 12:00 m. | Primera entrega completa en DoraHacks |
| Jueves 2:00 p. m. | Versión final subida y pitch ensayado |

### Si nos atrasamos

Se recorta en este orden: publicar en internet, bonus, gráficos, filtros secundarios y gestión de visitas.

**No se recorta:** mapa, explicación del puntaje, plan, simulación ni separación de roles.

### Estado al jueves 10, 3:30 p. m.: código cerrado

**Si eres un agente o un integrante que acaba de hacer `git pull`, empieza aquí.**

El código está terminado en `main` de los dos repositorios. **Ya no entra código nuevo.** Solo se corrige lo que rompa la demo. Lo que falta son entregables, no funciones:

| Falta | Responsable |
|---|---|
| Documento de integración, máximo 3 páginas | Anthony, con el aporte de Isaac en [`docs/aporte_integracion_backend.md`](docs/aporte_integracion_backend.md) |
| Video de la demo, para subir con los repositorios | José |
| Presentación y guion del pitch | Anthony |
| Subir todo a DoraHacks, con los cuatro registrados | Danielis |

**Dónde se cumple cada requerimiento.** Sirve para el documento de integración y para la demo.

| # | Dónde está | Cómo se comprueba |
|---|---|---|
| R1 | `database/03_limpieza.sql` y `05_alertas.sql` | Quita 5 duplicados, corrige 3 coordenadas invertidas, unifica 6 barrios y deja vacíos los 37 datos que faltan. Pantalla "Modelo y calidad" |
| R2 | Pantalla "Inicio" del panel de oficina (mapa y detalle) y "Mapa de zonas" de la vista pública | Zonas, cauces e inmuebles coloreados por `nivel` |
| R3 | `backend/app/services/risk.py`, con los valores en el archivo de configuración | Las pruebas comparan INM-00829, INM-00002 e INM-00504 con el cálculo a mano |
| R4 | Pantalla "Lista priorizada", paginada | Filtros por localidad, barrio, zona y tipo de amenaza |
| R5 | Ficha del inmueble, dentro del mapa y de la lista | Campo `explicacion` |
| R6 | Pantalla "Plan por zona" | 14 zonas con medida, orden, justificación y simulación |
| R7 | Pantalla "Indicadores y metas" | 109 críticos, 880 personas en crítico; con el plan bajan 61 críticos y quedan 403 personas |
| R8 | Rutas `/api/publico/*`. Pruebas en `tests/test_api_integration.py` y `tests/test_security.py` | Sin sesión, las rutas de oficina responden 401; un funcionario de campo no ve visitas ajenas ni la lista de usuarios. Los barrios con menos de 5 casos no publican la cifra |

**Adicionales, también terminados:**
- Visitas: la oficina las asigna en "Centro comunitario" y el funcionario de campo las completa en "Mis visitas", desde el celular. Al guardar, el puntaje se recalcula.
- Carga masiva: en "Modelo y calidad". Muestra los errores del archivo y solo guarda al confirmar.
- Bonus: ficha imprimible para la familia.
- La regla de `acepta_notificaciones` se cumple en "Centro comunitario": la simulación de avisos solo cuenta los hogares que aceptaron, y el servidor solo entrega el total por zona.

**Lo que hay que decir con honestidad en el documento y en el pitch:**
- Los datos son sintéticos (ver la [sección 9](#datos-de-referencia)).
- No hay datos de lluvia. En la vista pública, "Alertas" lo avisa y no inventa cifras. En "Centro comunitario", la lluvia y los avisos son simulaciones locales y no envían mensajes reales.
- Los costos de "Centro comunitario" son valores que escribe el usuario para comparar. No son presupuestos oficiales y el modelo no los calcula.
- El 30 % que quita el muro y la exposición de 0,4 de los locales siguen sin validar con Gestión del Riesgo (ver la [sección 12](#12-decisiones-pendientes)).
- La geografía de Campo Alegre se ajustó dentro del límite oficial del POT (`07_corregir_geografia_campo_alegre.sql`). Sus 70 inmuebles pasaron de la localidad Metropolitana a Norte-Centro Histórico. Los puntajes no cambian, porque el modelo no usa la localidad.

**Detalles conocidos que no afectan la demo:**
- `tests/test_geospatial_fixture.py` busca el frontend en una carpeta llamada `Frontend-Barranquilla-Previene`. Con la carpeta `frontend` de la [sección 6](#6-cómo-trabajamos-con-git) esa prueba falla. Las otras 26 pruebas pasan, y las dos copias de `zonas_amenaza.geojson` tienen el mismo contenido.
- El `README.md` del frontend todavía dice que la carga masiva no tiene pantalla, y lista "Barrios" y "¿Qué hacer?" como ventanas. Hoy "Barrios" se abre como ventana emergente desde el mapa y "¿Qué hacer?" está dentro de "Alertas".
- `frontend/PLAN.md` es una copia vieja del martes. El plan que vale es este.

**Cómo arrancar en cada computador:**
1. En `backend` y en `frontend`: `git switch main` y `git pull`.
2. Encender MySQL en XAMPP.
3. Servidor, desde `backend/backend`: `python -m uvicorn app.main:app --port 8000 --reload`.
4. Pantallas, desde `frontend/BARRANQUILLA-PREVIENE/frontend`: `npm install` (solo la primera vez) y `npm run dev`.
5. Solo la primera vez: un `JWT_SECRET` de al menos 32 caracteres en el `.env`, `python -m app.utils.create_admin`, `07_corregir_geografia_campo_alegre.sql` si la base se creó antes del jueves, y después `POST /api/riesgos/calcular` y `POST /api/plan/generar`.
6. Para la demo del rol `campo` hace falta un usuario de campo, creado con `POST /api/usuarios`, y una visita asignada desde "Centro comunitario".

**Quién hizo cada parte.** Sirve para responder preguntas del jurado. Las rutas son dentro de `BARRANQUILLA-PREVIENE/frontend/src/`.

| Quién | Qué hizo |
|---|---|
| Anthony | Base de datos y limpieza, modelo de riesgo, plan y simulación. Pantallas "Plan por zona", "Indicadores y metas", "Modelo y calidad" (con la carga masiva), "Alertas" y la conexión con el servidor (`services/api.ts`) |
| Isaac | Servidor completo (partes A y B), pruebas y ejemplos de la API, ajuste geográfico de Campo Alegre. Pantallas "Mapa y detalle", ficha imprimible, "Lista priorizada", "Centro comunitario" y "Mis visitas" |
| Danielis | Diseño, proyecto de pantallas, vista pública (Inicio, Mapa de zonas, Barrios), ingreso, encabezado y menú |
| José | Video de la demo |

**Ciclo de Git hasta la entrega.** Se trabaja directo en `main`, sin pull request:

```bash
git pull
npm run build          # en BARRANQUILLA-PREVIENE/frontend: debe terminar sin errores
git add BARRANQUILLA-PREVIENE
git commit -m "Qué cambió"
git pull
git push
```

Si `git pull` muestra un conflicto, no se borra el código del otro: se llama al dueño del archivo. Nadie usa `git push --force`.

**Cómo se reporta un detalle:** por WhatsApp, con el formato `[Ventana] – qué pasa – a quién le toca`. Por ejemplo: `[Lista priorizada] – la columna "Principal causa" se corta – Isaac`.

**Abierta:** solo la tarea 16 (documentos, video y pitch).

## 6. Cómo trabajamos con Git

Cada uno usa su propia cuenta de GitHub. Nadie comparte su contraseña.

### Los dos repositorios

Se clonan una sola vez, uno al lado del otro. En Git Bash:

```bash
mkdir barranquilla-previene
cd barranquilla-previene
git clone https://github.com/Danye567/Backend-Barranquilla-Previene backend
git clone https://github.com/Danye567/Frontend-Barranquilla-Previene frontend
```

Los nombres `backend` y `frontend` al final son importantes: el `CLAUDE.md` del frontend busca el plan en `../backend/PLAN.md`.

Cada repositorio tiene su propio `main`, sus ramas y sus pull requests. Los comandos de Git se ejecutan **dentro** de la carpeta del repositorio de la tarea. Si una tarea cambia los dos, se usa el mismo nombre de rama en ambos y se abren dos pull requests que se mencionan entre sí.

### Reglas

Valen igual para los dos repositorios.

1. `main` es la versión oficial y siempre debe funcionar.
2. Después de la configuración inicial, nadie sube cambios directamente a `main`.
3. Cada tarea se hace en una rama propia.
4. Los cambios entran a `main` por pull request, y otra persona los revisa.
5. Se unen cambios cada 3 o 4 horas, aunque sean pequeños.
6. Nadie usa `git push --force`.

### Nombres de las ramas

Se escribe el área, una barra y la tarea: `datos/alertas`, `backend/login`, `frontend/mapa`, `docs/integracion`.

### El ciclo de cada tarea

```bash
# 0. Entrar al repositorio de la tarea (backend o frontend)
cd frontend

# 1. Descargar la versión oficial
git switch main
git pull

# 2. Crear la rama de la tarea
git switch -c frontend/mapa

# 3. Trabajar y guardar avances
git status
git add BARRANQUILLA-PREVIENE
git commit -m "Agrega el mapa con las zonas"

# 4. Subir la rama
git push -u origin frontend/mapa
```

Después se abre el pull request en GitHub, se avisa por WhatsApp y otra persona lo revisa y lo une. Al final, todos vuelven a hacer `git switch main` y `git pull`.

### Si `main` cambió mientras trabajabas

Guarda tus cambios con un commit y, desde tu rama, ejecuta:

```bash
git fetch origin
git merge origin/main
```

Si aparece un conflicto, no borres el código del otro. Llama a quien escribió esa parte y lo resuelven juntos.

### Qué revisa la otra persona

- El proyecto sigue abriendo.
- La tarea cumple su "Listo cuando".
- No se subió ningún `.env` ni contraseña.
- No se cambiaron archivos que no tienen que ver con la tarea.

## 7. Contraseñas y archivo .env

El archivo `.env` guarda la configuración de **cada computador**: usuario, contraseña y claves. Git lo ignora y nunca se sube.

El archivo `.env.example` es la plantilla. Sí se sube y solo lleva valores de ejemplo.

```bash
# Desde la raíz del repositorio backend, en Git Bash
cp .env.example .env
```

Luego cada uno abre ese `.env` y pone sus datos. Ambos archivos van en la raíz del repositorio backend, no dentro de `backend/backend/`.

Si el frontend llega a necesitar un `.env`, va en `BARRANQUILLA-PREVIENE/frontend/` y nunca lleva claves.

- Si agregas una variable a tu `.env`, agrégala también a `.env.example` sin el valor real, y avisa.
- Las claves van solo en el servidor. Todo lo que está en `frontend/` lo puede ver cualquiera desde el navegador, incluidas las variables que empiezan por `VITE_`.
- Si una clave se sube por error, hay que cambiarla. Borrarla en otro commit no basta, porque queda en el historial.

## 8. Reglas del código y uso de IA

- Los nombres de los campos salen de la [sección 10](#10-nombres-de-los-campos). Nadie inventa un nombre distinto.
- El cálculo del riesgo vive en un solo archivo. La simulación usa esas mismas funciones.
- Los valores y pesos van en un archivo de configuración, separados de la lógica.
- Las consultas SQL usan parámetros. Nunca se arman pegando texto que escribió el usuario.
- Las contraseñas se guardan con hash (Argon2 o bcrypt).
- La sesión usa un JWT que vence, en una cookie HttpOnly.
- El servidor revisa el perfil en cada petición. Ocultar un dato en la pantalla no lo protege.
- Los cambios a las tablas se hacen con un archivo SQL nuevo y numerado en `database/`, no solo en phpMyAdmin.

### Uso de IA

- Se puede usar, pero quien sube un código debe poder explicárselo al jurado.
- La IA debe leer este archivo antes de empezar. Claude Code lo carga por medio de `CLAUDE.md`. En el frontend, su `CLAUDE.md` lo lee desde `../backend/PLAN.md`, así que este archivo existe una sola vez. En otra herramienta, adjunta `PLAN.md`.
- Pide una tarea a la vez y revisa qué archivos cambió antes del commit.
- No le pases tu archivo `.env`.

### Cómo se cambia este plan

1. Se propone el cambio en el grupo.
2. Si el equipo lo aprueba, alguien edita `PLAN.md` en una rama del repositorio backend y abre un pull request.
3. Cuando se une, avisa para que todos hagan `git pull`.

## 9. Cálculo del riesgo

La explicación completa, con la razón de cada valor y ejemplos a mano, está en [docs/modelo_riesgo.pdf](docs/modelo_riesgo.pdf) ("Modelo de riesgo explicado paso a paso"). Esta sección resume lo que debe programarse. Los valores van en el archivo de configuración, no dentro de la lógica.

```text
Riesgo = (Amenaza ÷ 100) × (w1 × Vulnerabilidad física + w2 × Vulnerabilidad social) × Exposición
w1 = 0,5   w2 = 0,5
```

La amenaza y las vulnerabilidades van de 0 a 100. La exposición va de 0 a 1. El resultado queda entre 0 y 100.

| Componente | Pregunta | Datos |
|---|---|---|
| Amenaza | ¿Qué tan peligroso es el lugar? | Tipo y nivel, distancia al cauce o a la vegetación, pendiente, muro de contención |
| Vulnerabilidad física | ¿Qué tan frágil es la casa? | Estado, material, eventos previos, alcantarillado, ocupación |
| Vulnerabilidad social | ¿Qué tan frágil es la familia? | Menores de 5, adultos mayores, discapacidad, SISBÉN, tenencia |
| Exposición | ¿Cuántas personas hay? | Número de personas y uso del inmueble |

### Amenaza

| Nivel | Rango | Distancia al cauce (m) | Distancia a la vegetación (m) | Pendiente (%) |
|---|---|---|---|---|
| `alta` | 70 a 100 | 0 a 90 | 0 a 68 | 18,8 a 54,6 |
| `media` | 40 a 70 | 91 a 220 | 42 a 213 | 4 a 49,1 |
| `baja` | 10 a 40 | 221 a 388 | 133 a 241 | 4 a 38,7 |

- Inundación e incendio: máximo del rango − 30 × (distancia − límite menor) ÷ (límite mayor − límite menor).
- Deslizamiento: mínimo del rango + 30 × (pendiente − límite menor) ÷ (límite mayor − límite menor).
- Deslizamiento con `tiene_muro_contencion` verdadero: la amenaza se multiplica por 0,7.
- Los límites quedan fijos. Si un valor cae fuera, toma el extremo de su nivel.

### Vulnerabilidad física

| Dato | Valores | Peso |
|---|---|---|
| `estado_estructural` | Bueno 20, Regular 60, Malo 100 | 35 % |
| `material_predominante` | Bloque/concreto 20, Mixto 50, Bahareque 80, Madera 80, Materiales recuperados 100 | 30 % |
| `eventos_previos` | 0 = 20, 1 = 40, 2 = 60, 3 = 80, 4 o más = 100 | 20 % |
| `tiene_alcantarillado` | Sí 20, No 100. No aplica en incendio | 10 % |
| `tipo_ocupacion` | Formal 20, Informal 100 | 5 % |

El año de construcción no entra en el puntaje. Se usa para detectar construcciones nuevas e inconsistencias.

### Vulnerabilidad social

Se calcula para cada hogar, y el inmueble toma **el hogar más frágil**.

| Dato | Valores | Peso |
|---|---|---|
| Personas que necesitan ayuda | 20 + 80 × (`menores_5` + `adultos_mayores` + `personas_discapacidad`) ÷ `num_personas`, máximo 100 | 50 % |
| `grupo_sisben` | A 100, B 75, C 50, D 20. "Sin encuesta" es un dato faltante | 30 % |
| `tenencia` | Propia 20, Arriendo 60, Familiar/cedida 60, Posesión sin título 100 | 20 % |

Si el inmueble no tiene hogares, la vulnerabilidad social no aplica y la vulnerabilidad es solo la física.

### Exposición

- `Residencial` y `Mixto`: 0,5 + 0,5 × (`num_personas` − 1) ÷ 9, con un máximo de 1.
- `Comercial`: 0,4 fijo.

### Niveles y posición

| `nivel` | Puntaje |
|---|---|
| `critico` | 40 o más |
| `alto` | De 25 a menos de 40 |
| `medio` | De 15 a menos de 25 |
| `bajo` | Menos de 15 |

`posicion` ordena de mayor a menor puntaje. Si hay empate, va primero el inmueble con más personas.

### Explicación del puntaje

Dice qué subió el puntaje: la amenaza, si es alta; los datos de la casa y de la familia con valor de 80 o más, del de mayor peso al de menor; y, si es incompleto, qué dato falta.

### Reglas ya acordadas

- **No se inventan datos.** Lo que falta queda vacío y genera una alerta para pedir visita.
- Si falta un dato, su peso se reparte entre los que sí existen y el puntaje se marca como `incompleto`. Nunca se cuenta como cero.
- Es `incompleto` si falta el material, el estado o el SISBÉN de algún hogar. Que el alcantarillado no aplique en incendio no lo vuelve incompleto.
- Los locales comerciales sin residentes también tienen riesgo, con menor exposición que una vivienda habitada. Su vulnerabilidad social no aplica.
- Las inconsistencias se marcan, no se borran.

### Resultados de referencia

Si el programa no da estos resultados, algo está mal.

| Inmueble | Amenaza | Física | Social | Exposición | Puntaje | `nivel` |
|---|---|---|---|---|---|---|
| INM-00829 | 100 | 64,4 | 62,5 | 0,67 | 42,3 | `critico` |
| INM-00002 | 82,7 | 74 | 44,5 | 0,67 | 32,7 | `alto` |
| INM-00504 | 68,7 | 20 | 38 | 0,67 | 13,3 | `bajo` |

Con los 910 inmuebles: 109 críticos, 297 altos, 292 medios, 212 bajos y 76 incompletos.

### Medidas del plan

Aprobadas por el equipo el 9 de diciembre. Los valores están en `backend/app/core/parametros_plan.py` y la lógica en `backend/app/services/plan.py`. La simulación no tiene fórmulas propias: cambia los datos que la medida mejoraría y recalcula con las mismas funciones de `risk.py`. El plan atiende los inmuebles `critico`.

| Medida | A qué inmueble crítico se aplica | Qué cambia al simularla |
|---|---|---|
| `mitigar` | Al que deja de ser crítico con la obra | Obra según la amenaza: muro de contención en deslizamiento y alcantarillado en inundación; en incendio no hay dato de obra. Además, `estado_estructural` mejora un paso: Malo pasa a Regular y Regular a Bueno. Si el estado falta, sigue faltando |
| `reubicar` | Al que tiene amenaza alta y casa en estado Malo, y mitigar no lo saca de crítico | La exposición pasa a 0 |
| `vigilar` | Medida de la zona cuando ni mitigar ni reubicar bajan sus críticos | Nada en el puntaje: vigilar no cambia amenaza, vulnerabilidad ni exposición |
| `comunicar` | Apoyo en la justificación de todas las zonas, solo para hogares con `acepta_notificaciones`. Es la medida de una zona sin críticos | Nada en el puntaje, por la misma razón |

- **Una medida por zona:** la que saca más personas de crítico. Si mitigar y reubicar empatan, gana mitigar, que es más barata y menos traumática. Solo se simula esa medida.
- **Orden de las zonas:** de más a menos personas en inmuebles críticos. Si empatan, por menores de 5, adultos mayores y personas con discapacidad en esos inmuebles; después, por la suma de sus puntajes.
- **Campos:** `total_inmuebles` y `total_personas` son los totales de la zona y se calculan al consultar. Lo que cubre la medida es `criticos_antes` − `criticos_despues` y `personas_antes` − `personas_despues`; la `justificacion` lo dice en palabras.
- `POST /api/plan/generar` guarda el plan en `plan_zonas`. `GET /api/plan/simulacion` lo calcula con los datos de hoy, sin guardar.

**Resultado de referencia:** 8 zonas con `mitigar`, 5 con `reubicar` y 1 con `vigilar`. De 109 críticos bajan de nivel 61; las personas en riesgo crítico pasan de 880 a 403.

### Datos de referencia

Si a alguien no le dan estos totales, su base de datos no está bien creada.

| Dato | Total |
|---|---|
| Zonas | 14 |
| Inmuebles, sin duplicados | 910 |
| Hogares | 1.220 |
| Personas | 4.560 |
| Eventos | 140 |
| Alertas de calidad | 187 al crear la base; 226 después de calcular el riesgo |

Al calcular el riesgo, cada inmueble incompleto recibe una alerta `dato_faltante` si no la tenía. Se agregan 39, de hogares con SISBÉN "Sin encuesta", y las alertas quedan en 195 inmuebles. Si se recalcula, no se repiten.

Los datos son sintéticos: los barrios existen, pero los inmuebles, hogares, zonas y eventos son inventados. Las ubicaciones de Campo Alegre son aproximadas y se ajustaron dentro del límite oficial del POT; no representan direcciones ni inmuebles reales. La zona de amenaza ZD-01 también es simulada.

## 10. Nombres de los campos

Las pantallas, el servidor y la base de datos usan los mismos nombres: en minúscula, sin tildes y con guion bajo. En la pantalla se puede mostrar un texto más claro, como "Estado de la casa".

Si necesitas un campo nuevo, primero se agrega aquí.

### Campos por pantalla

| Pantalla | Campos |
|---|---|
| Consulta pública: zonas | `id_zona`, `nombre_zona`, `tipo_amenaza`, `localidad`, `barrios`, `nivel_amenaza`, `total_inmuebles`, `total_personas`, `total_criticos`, `total_altos`, `orden`, `medida` |
| Consulta pública: barrios | `barrio`, `localidad`, `zonas`, `total_inmuebles`, `total_alto_o_critico`, `pct_alto_o_critico`. Si `total_alto_o_critico` es menor que 5, llega vacío y la pantalla muestra "menos de 5" |
| Ingreso | `usuario`, `contrasena`, `rol`. La base solo guarda `contrasena_hash` |
| Mapa y ficha: ubicación | `id_inmueble`, `direccion_aprox`, `barrio`, `localidad`, `latitud`, `longitud`, `id_zona` |
| Mapa y ficha: amenaza | `tipo_amenaza`, `nivel_amenaza`, `distancia_cauce_m`, `distancia_vegetacion_m`, `pendiente_terreno_pct` |
| Mapa y ficha: casa | `uso`, `tipo_ocupacion`, `material_predominante`, `estado_estructural`, `tiene_alcantarillado`, `tiene_muro_contencion` |
| Mapa y ficha: personas | `num_personas`, `menores_5`, `adultos_mayores`, `personas_discapacidad` |
| Mapa y ficha: resultado | `amenaza`, `vulnerabilidad_fisica`, `vulnerabilidad_social`, `exposicion`, `puntaje`, `nivel`, `posicion`, `incompleto`, `explicacion` |
| Plan por zona | `orden`, `medida`, `justificacion`, `total_inmuebles`, `total_personas`, `criticos_antes`, `criticos_despues`, `personas_antes`, `personas_despues` |
| Indicadores | `nivel`, `total_inmuebles`, `total_personas`, `menores_5`, `adultos_mayores`, `personas_discapacidad`, `criticos_antes`, `criticos_despues` |
| Calidad de datos | `id_alerta`, `id_inmueble`, `id_hogar`, `tipo_alerta`, `descripcion`, `accion`, `estado_alerta`, `puntaje`, `nivel` |
| Visitas: tarea | `id_visita`, `id_inmueble`, `id_usuario`, `motivo`, `fecha_limite`, `estado_visita`, `fecha_cierre` |
| Visitas: datos de la casa | `material_predominante`, `estado_estructural`, `tiene_alcantarillado` |
| Visitas: datos de cada hogar | `num_personas`, `menores_5`, `adultos_mayores`, `personas_discapacidad`, `acepta_notificaciones` |
| Carga masiva | `tipo_archivo`, `filas_leidas`, `filas_validas`, `errores` |
| Centro comunitario: avisos | `id_zona`, `hogares_consentidos`. Solo el total por zona de hogares con `acepta_notificaciones` en verdadero |

En una visita, las personas se registran por hogar. El sistema suma los hogares y actualiza los totales del inmueble.

### Opciones permitidas

Se escriben exactamente así en la base de datos.

| Campo | Opciones |
|---|---|
| `tipo_amenaza` | `inundacion`, `deslizamiento`, `incendio_forestal` |
| `nivel_amenaza` | `alta`, `media`, `baja` |
| `uso` | `Residencial`, `Mixto`, `Comercial` |
| `tipo_ocupacion` | `Formal`, `Informal` |
| `material_predominante` | `Bloque/concreto`, `Bahareque`, `Madera`, `Materiales recuperados`, `Mixto`, o vacío |
| `estado_estructural` | `Bueno`, `Regular`, `Malo`, o vacío |
| `nivel` | `critico`, `alto`, `medio`, `bajo` |
| `medida` | `mitigar`, `reubicar`, `vigilar`, `comunicar` |
| `estado_visita` | `asignada`, `en_proceso`, `completada` |
| `estado_alerta` | `pendiente`, `resuelta` |
| `rol` | `oficina`, `campo` |

No confundir `nivel_amenaza`, que describe el lugar y viene en los datos, con `nivel`, que es el riesgo que calcula el sistema.

### Tablas

`zonas`, `inmuebles`, `hogares`, `eventos`, `usuarios`, `resultados_riesgo`, `plan_zonas`, `alertas_calidad`, `visitas` e `historial_cambios`.

Los polígonos de las zonas y los cauces no están en la base. Se leen de `zonas_amenaza.geojson`, que está en `database/datos/` del backend. El frontend tiene una copia en `src/modules/dashboard/pages/data/`; si una cambia, hay que actualizar la otra.

## 11. Rutas de la API

| Ruta | Quién puede usarla | Qué hace |
|---|---|---|
| `GET /api/publico/zonas` | Cualquiera | Zonas y cauces en GeoJSON, con totales y la medida del plan |
| `GET /api/publico/barrios` | Cualquiera | Totales por barrio; oculta las cifras menores que 5 |
| `POST /api/login` | Cualquiera | Inicia la sesión |
| `GET /api/inmuebles` | `oficina` | Lista priorizada, con filtros |
| `GET /api/inmuebles/{id}` | `oficina` | Ficha y explicación del puntaje |
| `GET /api/plan` | `oficina` | Plan por zona |
| `GET /api/plan/simulacion` | `oficina` | Críticos y personas, antes y después |
| `GET /api/indicadores` | `oficina` | Totales por nivel y población vulnerable |
| `GET /api/alertas` | `oficina` | Inconsistencias y datos faltantes |
| `GET /api/resultados.csv` | `oficina` | Archivo de resultados que pide el reto |
| `GET /api/visitas` | `oficina` | Lista de visitas |
| `POST /api/visitas` | `oficina` | Crea y asigna una visita |
| `GET /api/mis-visitas` | `campo` | Solo las visitas de ese funcionario |
| `GET /api/mis-visitas/{id}` | `campo`, si la tiene asignada | La visita, los datos de la casa y sus hogares, para llenar el formulario |
| `GET /api/hogares/consentimiento-por-zona` | `oficina` | Total por zona de hogares que aceptaron notificaciones |
| `PUT /api/visitas/{id}` | `campo`, si la tiene asignada | Guarda la visita y devuelve el puntaje nuevo |
| `POST /api/cargas` | `oficina` | Revisa el archivo y guarda solo al confirmar |

## 12. Decisiones pendientes

Cuando se resuelva una, se marca y se actualiza la sección correspondiente.

- [x] **Lenguaje del servidor.** Python con FastAPI, confirmado por el equipo.
- [x] **Reparto del servidor.** Isaac hizo las partes A y B. José prepara el video de la demo.
- [x] **Valores del modelo.** Definidos en la [sección 9](#9-cálculo-del-riesgo) y usados por el equipo en la entrega.
- [x] **Muro de contención.** Cuenta en la amenaza y la multiplica por 0,7. No se cuenta en la vulnerabilidad física.
- [ ] **Validar dos supuestos con Gestión del Riesgo:** el 30 % que quita el muro y la exposición de 0,4 de los locales. No se alcanza antes de la entrega: se declara como limitación en el documento de integración y se propone como primer paso con la Alcaldía.
- [x] **Reglas finales de las medidas** y orden de las zonas. Definidas en la [sección 9](#medidas-del-plan).
- [ ] **Código previo de Danielis.** Si se reutiliza algo de su aplicación, confirmar que se permite y declarar qué parte ya existía.
