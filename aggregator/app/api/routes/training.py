from fastapi import APIRouter, Depends, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List, Optional

from app.database import get_db
from app.models.schemas import (
    TrainingStartRequest,
    TrainingControlResponse,
    TrainingRoundResponse
)
from app.services.training_service import get_training_service

router = APIRouter(prefix="/training", tags=["Training"])


@router.post("/start", response_model=TrainingControlResponse)
async def start_training(
    request: TrainingStartRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    training_service = get_training_service(db)
    result = await training_service.start_training(
        max_rounds=request.max_rounds or 50,
        target_accuracy=request.target_accuracy or 0.95
    )
    return result


@router.post("/stop", response_model=TrainingControlResponse)
def stop_training(db: Session = Depends(get_db)):
    training_service = get_training_service(db)
    result = training_service.stop_training()
    return result


@router.get("/status")
def get_training_status(db: Session = Depends(get_db)):
    training_service = get_training_service(db)
    return training_service.get_training_status()


@router.get("/rounds", response_model=List[TrainingRoundResponse])
def get_training_rounds(limit: int = 20, db: Session = Depends(get_db)):
    from app.repositories import TrainingRepository
    training_repo = TrainingRepository(db)
    rounds = training_repo.get_recent_rounds(limit)
    return rounds


@router.get("/quality-assessment")
def get_quality_assessment(
    round_number: Optional[int] = None,
    db: Session = Depends(get_db)
):
    training_service = get_training_service(db)
    return training_service.get_quality_assessment(round_number)


@router.get("/drift-analysis")
def get_drift_analysis(
    center_id: Optional[str] = None,
    last_n: int = 20,
    db: Session = Depends(get_db)
):
    training_service = get_training_service(db)
    return training_service.get_drift_analysis(center_id, last_n)


@router.get("/convergence")
def get_convergence_analysis(db: Session = Depends(get_db)):
    training_service = get_training_service(db)
    return training_service.get_convergence_analysis()


@router.get("/splitnn/status")
def get_splitnn_status(db: Session = Depends(get_db)):
    training_service = get_training_service(db)
    return training_service.get_splitnn_status()


@router.post("/splitnn/activate-parties")
def activate_splitnn_parties(
    parties: List[str],
    db: Session = Depends(get_db)
):
    from app.fl.splitnn import splitnn_coordinator
    splitnn_coordinator.set_active_parties(parties)
    return {
        "success": True,
        "message": f"Active parties set to: {splitnn_coordinator.active_parties}",
        "active_parties": splitnn_coordinator.active_parties,
    }
