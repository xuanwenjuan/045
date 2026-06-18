from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.schemas import GradientUploadRequest, GradientUploadResponse
from app.services.gradient_service import GradientService

router = APIRouter(prefix="/gradients", tags=["Gradients"])


@router.post("/upload", response_model=GradientUploadResponse)
def upload_gradient(request: GradientUploadRequest, db: Session = Depends(get_db)):
    gradient_service = GradientService(db)
    result = gradient_service.upload_gradient(
        center_id=request.center_id,
        round_number=request.round_number,
        encrypted_gradients=request.encrypted_gradients,
        sample_count=request.sample_count,
        local_loss=request.local_loss,
        local_accuracy=request.local_accuracy,
        epsilon=request.epsilon,
        noise_scale=request.noise_scale
    )
    return result


@router.get("/round/{round_number}")
def get_gradients_for_round(round_number: int, db: Session = Depends(get_db)):
    gradient_service = GradientService(db)
    return gradient_service.get_gradients_for_round(round_number)
