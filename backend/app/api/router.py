from fastapi import APIRouter

from app.api.v1.alertas import router as alertas_router
from app.api.v1.auth import router as auth_router
from app.api.v1.cargas import router as cargas_router
from app.api.v1.dashboard import router as dashboard_router
from app.api.v1.eventos import router as eventos_router
from app.api.v1.historial import router as historial_router
from app.api.v1.hogares import router as hogares_router
from app.api.v1.inmuebles import router as inmuebles_router
from app.api.v1.mapa import router as mapa_router
from app.api.v1.planes import router as planes_router
from app.api.v1.riesgos import router as riesgos_router
from app.api.v1.usuarios import router as usuarios_router
from app.api.v1.visitas import router as visitas_router
from app.api.v1.zonas import router as zonas_router


api_router = APIRouter(prefix="/api")
api_router.include_router(auth_router)
api_router.include_router(cargas_router)
api_router.include_router(usuarios_router)
api_router.include_router(inmuebles_router)
api_router.include_router(hogares_router)
api_router.include_router(zonas_router)
api_router.include_router(eventos_router)
api_router.include_router(riesgos_router)
api_router.include_router(alertas_router)
api_router.include_router(planes_router)
api_router.include_router(visitas_router)
api_router.include_router(historial_router)
api_router.include_router(dashboard_router)
api_router.include_router(mapa_router)