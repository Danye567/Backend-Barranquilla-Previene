# Backend Barranquilla Previene

API REST de FastAPI conectada a la base existente `barranquilla_previene` en MySQL/MariaDB (XAMPP). El backend refleja y valida las 13 tablas al iniciar; no ejecuta `CREATE`, `ALTER`, `DROP` ni migraciones automáticas.

## Requisitos

- Python 3.11 o posterior.
- XAMPP con MySQL iniciado y la base creada siguiendo [`database/README.md`](database/README.md).
- Una cuenta MariaDB con permisos de lectura y escritura sobre `barranquilla_previene`.

## Instalación en Windows

Desde la raíz del repositorio:

```powershell
py -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r backend\requirements.txt
Copy-Item .env.example .env
```

Edita `.env` localmente: configura `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD` y `DB_NAME`. Reemplaza `JWT_SECRET` por una clave aleatoria:

```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

No compartas ni subas `.env`.

## Crear el primer usuario de oficina

No existe registro público. Con XAMPP iniciado y `.env` configurado:

```powershell
Set-Location backend
python -m app.utils.create_admin
```

El comando crea una única cuenta inicial `oficina` si `usuarios` todavía está vacía. Las cuentas adicionales se administran autenticándose y usando `POST /api/usuarios`.

## Ejecutar

Desde `backend\`:

```powershell
python -m uvicorn app.main:app --reload
```

- API: <http://127.0.0.1:8000>
- Swagger: <http://127.0.0.1:8000/docs>
- Estado del proceso: <http://127.0.0.1:8000/health>

La API valida la conexión y refleja el esquema durante el inicio. Si faltan tablas/campos o MariaDB no está disponible, el proceso falla explícitamente.

## Autenticación y permisos

`POST /api/login` recibe `{"usuario":"...","contrasena":"..."}` y devuelve una cookie `access_token` HttpOnly. También acepta JWT como `Authorization: Bearer ...` para clientes que no usan cookies. `POST /api/logout` elimina la cookie.

- Sin sesión: mapa agregado público únicamente; no se exponen hogares.
- `oficina`: administración de cuentas, inmuebles, hogares, zonas, eventos, alertas, visitas e indicadores.
- `campo`: solo sus visitas asignadas, su historial y la actualización de esas visitas.

Las cuentas nuevas se crean con `POST /api/usuarios`; no se puede borrar una cuenta ni desactivar/demover al último usuario de oficina activo. El esquema no ofrece borrado lógico y la API evita borrar registros de negocio relacionados.

## Rutas principales

| Rutas | Acceso |
|---|---|
| `GET /api/publico/zonas`, `GET /api/publico/estadisticas` | Público; solo geometría y agregados |
| `POST /api/login`, `POST /api/logout`, `GET /api/sesion` | Login/logout público; sesión autenticada |
| `/api/usuarios`, `/api/inmuebles`, `/api/hogares`, `/api/zonas`, `/api/eventos` | Oficina |
| `GET /api/hogares/consentimiento-por-zona` | Oficina; solo totales de hogares que aceptaron notificaciones |
| `/api/alertas`, `/api/resultados.csv`, `/api/dashboard`, `/api/indicadores` | Oficina |
| `GET /api/mapa` | Oficina; inmuebles, eventos y geografía |
| `/api/visitas`, `GET /api/mis-visitas`, `GET /api/mis-visitas/{id}`, `PUT /api/visitas/{id}` | Oficina asigna; campo consulta y actualiza solo sus visitas |
| `/api/historial` | Oficina o funcionario para sus propias visitas |
| `GET /api/riesgos`, `POST /api/riesgos/calcular` | Oficina; consulta y recalcula resultados persistidos |
| `/api/plan` | Oficina; planes ya almacenados |
| `POST /api/cargas` | Oficina; valida CSV y guarda solo tras confirmar |

Las respuestas exitosas usan `{"data": ...}` y las listas incluyen `meta` con paginación. Los errores se devuelven bajo `{"error": ...}`.

Hay ejemplos de solicitudes y respuestas para las rutas de `PLAN.md` en
[`docs/ejemplos_api.md`](docs/ejemplos_api.md). El aporte técnico del backend al
documento de integración está en [`docs/aporte_integracion_backend.md`](docs/aporte_integracion_backend.md).

Para una carga masiva, `POST /api/cargas` recibe `tipo_archivo`, `archivo` y `confirmar` como `multipart/form-data`. Primero envía `confirmar=false` para revisar filas y errores; luego vuelve a enviar el archivo con `confirmar=true`. La segunda solicitud valida de nuevo el archivo y solo inserta si todas las filas y relaciones son válidas. Las filas existentes no se sobrescriben.

## Modelo de riesgo y limitaciones

El equipo aprobó los valores y reglas del modelo descritos en el [`PLAN.md`](PLAN.md) y en el documento `modelo_riesgo.pdf`. `POST /api/riesgos/calcular` calcula los inmuebles y hace un upsert transaccional en `resultados_riesgo`; una nueva ejecución actualiza los resultados sin alterar el esquema. Los datos incompletos conservan su bandera y explicación, y crean una alerta de calidad pendiente si todavía no existe una alerta pendiente para ese inmueble.

- La asignación de visitas sigue siendo manual mediante `POST /api/visitas`, que requiere un usuario de campo activo. El cálculo informa cuántas visitas quedan por asignar, pero no asigna funcionarios ni crea visitas ficticias.
- Después de calcular los riesgos, ejecuta `POST /api/plan/generar` para guardar el plan aprobado por zona. `GET /api/plan/simulacion` calcula el escenario con los datos actuales sin guardarlo.
- Al completar una visita se guardan los cambios y el historial, y el backend recalcula los resultados de riesgo en la misma operación.
- Los indicadores y el mapa indican si hay resultados reales almacenados; no tratan la ausencia de resultados como una evaluación de riesgo cero.
- `historial_cambios` solo puede registrar cambios ligados a una visita porque así exige la FK existente. El esquema no permite una bitácora general de CRUD sin una migración aprobada.
- Los totales derivados del inmueble se recalculan desde las filas de hogares al crear/editar hogares y al guardar una visita.
- No se añadió borrado permanente ni se modificó el esquema. Las tablas `tmp_*` se reflejan y validan, pero no se exponen como datos de la API.

## Pruebas

Desde la raíz:

```powershell
.\venv\Scripts\python.exe -m pytest
```

Las pruebas unitarias no escriben datos en MariaDB. Las pruebas de integración requieren que XAMPP esté activo y que `.env` apunte a la base auditada.
