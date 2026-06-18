from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from typing import List, Optional
from uuid import UUID
import io

from app.database import get_db
from app.models.schemas import ModelResponse, ModelVersionResponse
from app.services.model_service import ModelService

router = APIRouter(prefix="/models", tags=["Models"])


@router.get("/current", response_model=Optional[ModelResponse])
def get_current_model(db: Session = Depends(get_db)):
    model_service = ModelService(db)
    return model_service.get_current_model()


@router.get("/versions", response_model=List[ModelResponse])
def get_model_versions(limit: int = 50, db: Session = Depends(get_db)):
    model_service = ModelService(db)
    return model_service.get_model_versions(limit)


@router.get("/accuracy-history")
def get_accuracy_history(limit: int = 30, db: Session = Depends(get_db)):
    model_service = ModelService(db)
    return model_service.get_accuracy_history(limit)


@router.get("/{version}/download")
def download_model(version: Optional[str] = None, round_number: Optional[int] = None, db: Session = Depends(get_db)):
    model_service = ModelService(db)
    model_bytes = model_service.download_model(version=version, round_number=round_number)

    if not model_bytes:
        raise HTTPException(status_code=404, detail="Model not found")

    return StreamingResponse(
        io.BytesIO(model_bytes),
        media_type="application/octet-stream",
        headers={"Content-Disposition": f"attachment; filename=global_model_{version or 'latest'}.bin"}
    )


@router.post("/{model_id}/tag")
def create_version_tag(
    model_id: str,
    version_tag: str,
    description: Optional[str] = None,
    db: Session = Depends(get_db)
):
    model_service = ModelService(db)
    result = model_service.create_version_tag(
        model_id=UUID(model_id),
        version_tag=version_tag,
        description=description
    )
    if not result["success"]:
        raise HTTPException(status_code=404, detail=result["message"])
    return result


@router.get("/tags", response_model=List[ModelVersionResponse])
def get_version_tags(model_id: Optional[str] = None, db: Session = Depends(get_db)):
    model_service = ModelService(db)
    model_uuid = UUID(model_id) if model_id else None
    return model_service.get_version_tags(model_uuid)
