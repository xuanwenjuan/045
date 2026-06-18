from fastapi import APIRouter, Depends, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List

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
