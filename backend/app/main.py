import logging
from contextlib import asynccontextmanager
from collections.abc import AsyncGenerator

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.encoders import jsonable_encoder
from starlette.exceptions import HTTPException as StarletteHTTPException
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from app.api.router import api_router
from app.core.config import settings
from app.database.connection import engine
from app.models import reflect_existing_schema


logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger("barranquilla_previene")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    try:
        settings.jwt_signing_key
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        app.state.tables = reflect_existing_schema(engine)
        logger.info("Conexión MariaDB verificada y esquema existente reflejado.")
    except SQLAlchemyError:
        logger.exception("No fue posible conectar con MariaDB.")
        raise
    except RuntimeError:
        logger.exception("El esquema existente no cumple los requisitos de la API.")
        raise
    yield
    engine.dispose()


app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description="API para la gestión de prevención del riesgo en Barranquilla.",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.middleware("http")
async def check_browser_origin(request: Request, call_next):
    if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
        origin = request.headers.get("origin")
        if origin is not None and origin not in settings.allowed_origins:
            return JSONResponse(
                status_code=403,
                content={
                    "error": {
                        "code": "origin_not_allowed",
                        "detail": "El origen de la petición no está permitido.",
                    }
                },
            )
    return await call_next(request)


@app.exception_handler(StarletteHTTPException)
async def http_error_handler(_request: Request, exc: StarletteHTTPException) -> JSONResponse:
    detail = exc.detail if isinstance(exc.detail, str) else jsonable_encoder(exc.detail)
    return JSONResponse(
        status_code=exc.status_code,
        headers=exc.headers,
        content={
            "error": {
                "code": f"http_{exc.status_code}",
                "detail": detail,
            }
        },
    )


@app.exception_handler(RequestValidationError)
async def validation_error_handler(
    _request: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    return JSONResponse(
        status_code=422,
        content={
            "error": {
                "code": "validation_error",
                "detail": jsonable_encoder(
                    [
                        {key: value for key, value in error.items() if key != "input"}
                        for error in exc.errors()
                    ]
                ),
            }
        },
    )


@app.exception_handler(IntegrityError)
async def integrity_error_handler(request: Request, _exc: IntegrityError) -> JSONResponse:
    logger.info("Restricción de integridad al procesar %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=409,
        content={
            "error": {
                "code": "integrity_conflict",
                "detail": "La operación viola una restricción de la base de datos.",
            }
        },
    )


@app.exception_handler(SQLAlchemyError)
async def database_error_handler(request: Request, _exc: SQLAlchemyError) -> JSONResponse:
    logger.error(
        "Error de base de datos al procesar %s %s (%s)",
        request.method,
        request.url.path,
        type(_exc).__name__,
    )
    return JSONResponse(
        status_code=503,
        content={
            "error": {
                "code": "database_error",
                "detail": "No fue posible completar la operación en la base de datos.",
            }
        },
    )


@app.get("/health", tags=["estado"])
def health() -> dict[str, str]:
    return {"status": "ok"}


app.include_router(api_router)