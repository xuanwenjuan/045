from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from uuid import UUID

from app.database import get_db
from app.models.schemas import CenterResponse, CenterCreate
from app.repositories import CenterRepository

router = APIRouter(prefix="/centers", tags=["Centers"])


@router.get("", response_model=List[CenterResponse])
def get_centers(db: Session = Depends(get_db)):
    center_repo = CenterRepository(db)
    centers = center_repo.get_all()

    from app.repositories import TrainingRepository
    training_repo = TrainingRepository(db)

    result = []
    for center in centers:
        latest_upload = training_repo.get_uploads_by_center(center.id, 1)
        last_round = latest_upload[0].round_number if latest_upload else 0

        result.append({
            "id": center.id,
            "name": center.name,
            "hospital": center.hospital,
            "status": center.status,
            "current_round": last_round,
            "local_accuracy": center.local_accuracy,
            "sample_count": center.sample_count,
            "last_heartbeat": center.last_heartbeat,
            "created_at": center.created_at
        })
    return result


@router.get("/{center_id}", response_model=CenterResponse)
def get_center(center_id: str, db: Session = Depends(get_db)):
    center_repo = CenterRepository(db)
    center = center_repo.get_by_id(UUID(center_id))
    if not center:
        raise HTTPException(status_code=404, detail="Center not found")

    from app.repositories import TrainingRepository
    training_repo = TrainingRepository(db)
    latest_upload = training_repo.get_uploads_by_center(center.id, 1)
    last_round = latest_upload[0].round_number if latest_upload else 0

    return {
        "id": center.id,
        "name": center.name,
        "hospital": center.hospital,
        "status": center.status,
        "current_round": last_round,
        "local_accuracy": center.local_accuracy,
        "sample_count": center.sample_count,
        "last_heartbeat": center.last_heartbeat,
        "created_at": center.created_at
    }


@router.get("/{center_id}/status")
def get_center_training_status(center_id: str, db: Session = Depends(get_db)):
    from app.services.dashboard_service import DashboardService
    dashboard_service = DashboardService(db)
    result = dashboard_service.get_center_status(center_id)
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    return result


@router.post("/{center_id}/heartbeat")
def center_heartbeat(center_id: str, db: Session = Depends(get_db)):
    center_repo = CenterRepository(db)
    center = center_repo.update_heartbeat(UUID(center_id))
    if not center:
        raise HTTPException(status_code=404, detail="Center not found")
    return {"success": True, "message": "Heartbeat received"}
