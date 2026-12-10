from typing import Literal

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.core.dependencies import get_tables, require_roles
from app.database.connection import get_db
from app.schemas.common import success
from app.services.cargas import MAX_UPLOAD_BYTES, import_csv


router = APIRouter(prefix="/cargas", tags=["carga masiva"])
office_user = require_roles("oficina")


@router.post("")
async def upload_file(
    tipo_archivo: Literal["inmuebles", "hogares", "eventos"] = Form(...),
    archivo: UploadFile = File(...),
    confirmar: bool = Form(default=False),
    session: Session = Depends(get_db),
    tables: dict = Depends(get_tables),
    _: dict = Depends(office_user),
) -> dict:
    raw = await archivo.read(MAX_UPLOAD_BYTES + 1)
    try:
        report = import_csv(
            session,
            tables,
            file_name=archivo.filename,
            raw=raw,
            file_type=tipo_archivo,
            confirm=confirmar,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    finally:
        await archivo.close()

    if confirmar and report["errores"]:
        raise HTTPException(status_code=422, detail=report)
    return success(report)
