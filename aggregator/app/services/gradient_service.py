from sqlalchemy.orm import Session
from typing import Optional
from uuid import UUID
import base64
import logging

from app.repositories import TrainingRepository, CenterRepository
from app.clients.es_client import es_client

logger = logging.getLogger(__name__)


class GradientService:
    def __init__(self, db: Session):
        self.db = db
        self.training_repo = TrainingRepository(db)
        self.center_repo = CenterRepository(db)

    def upload_gradient(
        self,
        center_id: str,
        round_number: int,
        encrypted_gradients: str,
        sample_count: int,
        local_loss: float,
        local_accuracy: float,
        epsilon: float = 0.1,
        noise_scale: Optional[float] = None
    ) -> dict:
        center = self.center_repo.get_by_name(center_id)
        if not center:
            return {
                "success": False,
                "message": f"Center {center_id} not found",
                "upload_id": None
            }

        if self.training_repo.has_center_uploaded(center.id, round_number):
            return {
                "success": False,
                "message": f"Center {center_id} already uploaded gradients for round {round_number}",
                "upload_id": None
            }

        try:
            gradient_bytes = base64.b64decode(encrypted_gradients)
        except Exception as e:
            logger.error(f"Failed to decode gradients: {e}")
            return {
                "success": False,
                "message": "Invalid gradient data format",
                "upload_id": None
            }

        round_obj = self.training_repo.get_round_by_number(round_number)
        if not round_obj:
            round_obj = self.training_repo.create_round(round_number)

        upload = self.training_repo.add_gradient_upload(
            center_id=center.id,
            training_round_id=round_obj.id,
            round_number=round_number,
            encrypted_gradients=gradient_bytes,
            sample_count=sample_count,
            local_loss=local_loss,
            local_accuracy=local_accuracy,
            epsilon=epsilon,
            noise_scale=noise_scale
        )

        self.center_repo.update_training_info(
            center_id=center.id,
            local_accuracy=local_accuracy,
            sample_count=sample_count,
            status="training"
        )

        es_client.log_training_event(
            level="info",
            source="aggregator",
            message=f"Received gradients from {center_id} for round {round_number}",
            round_number=round_number,
            center_id=center_id,
            details={
                "sample_count": sample_count,
                "local_loss": local_loss,
                "local_accuracy": local_accuracy,
                "epsilon": epsilon
            }
        )

        return {
            "success": True,
            "message": "Gradient uploaded successfully",
            "upload_id": upload.id
        }

    def get_gradients_for_round(self, round_number: int) -> list:
        uploads = self.training_repo.get_gradients_for_round(round_number)
        return [
            {
                "id": u.id,
                "center_id": u.center_id,
                "round_number": u.round_number,
                "sample_count": u.sample_count,
                "local_loss": u.local_loss,
                "local_accuracy": u.local_accuracy,
                "epsilon": u.epsilon,
                "noise_scale": u.noise_scale,
                "uploaded_at": u.uploaded_at
            }
            for u in uploads
        ]
