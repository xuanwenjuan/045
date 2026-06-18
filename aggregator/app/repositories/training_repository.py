from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List, Optional, Dict, Any
from datetime import datetime
from uuid import UUID

from app.models.database import TrainingRound, GradientUpload


class TrainingRepository:
    def __init__(self, db: Session):
        self.db = db

    def create_round(self, round_number: int) -> TrainingRound:
        round_obj = TrainingRound(
            round_number=round_number,
            status="in_progress",
            start_time=datetime.utcnow()
        )
        self.db.add(round_obj)
        self.db.commit()
        self.db.refresh(round_obj)
        return round_obj

    def get_round(self, round_id: UUID) -> Optional[TrainingRound]:
        return self.db.query(TrainingRound).filter(TrainingRound.id == round_id).first()

    def get_round_by_number(self, round_number: int) -> Optional[TrainingRound]:
        return self.db.query(TrainingRound).filter(TrainingRound.round_number == round_number).first()

    def get_latest_round(self) -> Optional[TrainingRound]:
        return self.db.query(TrainingRound).order_by(TrainingRound.round_number.desc()).first()

    def get_current_round_number(self) -> int:
        result = self.db.query(func.max(TrainingRound.round_number)).scalar()
        return result or 0

    def update_round(
        self,
        round_id: UUID,
        status: Optional[str] = None,
        global_accuracy: Optional[float] = None,
        participating_centers: Optional[List[str]] = None,
        aggregation_weights: Optional[Dict[str, float]] = None,
        global_model_id: Optional[UUID] = None
    ) -> Optional[TrainingRound]:
        round_obj = self.get_round(round_id)
        if round_obj:
            if status:
                round_obj.status = status
            if global_accuracy is not None:
                round_obj.global_accuracy = global_accuracy
            if participating_centers is not None:
                round_obj.participating_centers = participating_centers
            if aggregation_weights is not None:
                round_obj.aggregation_weights = aggregation_weights
            if global_model_id is not None:
                round_obj.global_model_id = global_model_id
            if status == "completed":
                round_obj.end_time = datetime.utcnow()
            self.db.commit()
            self.db.refresh(round_obj)
        return round_obj

    def complete_round(
        self,
        round_id: UUID,
        global_accuracy: float,
        participating_centers: List[str],
        aggregation_weights: Dict[str, float],
        global_model_id: UUID
    ) -> Optional[TrainingRound]:
        return self.update_round(
            round_id=round_id,
            status="completed",
            global_accuracy=global_accuracy,
            participating_centers=participating_centers,
            aggregation_weights=aggregation_weights,
            global_model_id=global_model_id
        )

    def add_gradient_upload(
        self,
        center_id: UUID,
        training_round_id: UUID,
        round_number: int,
        encrypted_gradients: bytes,
        sample_count: int,
        local_loss: Optional[float] = None,
        local_accuracy: Optional[float] = None,
        epsilon: float = 0.1,
        noise_scale: Optional[float] = None
    ) -> GradientUpload:
        upload = GradientUpload(
            center_id=center_id,
            training_round_id=training_round_id,
            round_number=round_number,
            encrypted_gradients=encrypted_gradients,
            sample_count=sample_count,
            local_loss=local_loss,
            local_accuracy=local_accuracy,
            epsilon=epsilon,
            noise_scale=noise_scale
        )
        self.db.add(upload)
        self.db.commit()
        self.db.refresh(upload)
        return upload

    def get_gradients_for_round(self, round_number: int) -> List[GradientUpload]:
        return self.db.query(GradientUpload).filter(GradientUpload.round_number == round_number).all()

    def get_uploads_by_center(self, center_id: UUID, limit: int = 50) -> List[GradientUpload]:
        return self.db.query(GradientUpload)\
            .filter(GradientUpload.center_id == center_id)\
            .order_by(GradientUpload.uploaded_at.desc())\
            .limit(limit)\
            .all()

    def get_recent_rounds(self, limit: int = 20) -> List[TrainingRound]:
        return self.db.query(TrainingRound)\
            .order_by(TrainingRound.round_number.desc())\
            .limit(limit)\
            .all()

    def has_center_uploaded(self, center_id: UUID, round_number: int) -> bool:
        return self.db.query(GradientUpload)\
            .filter(GradientUpload.center_id == center_id)\
            .filter(GradientUpload.round_number == round_number)\
            .first() is not None

    def count_uploads_for_round(self, round_number: int) -> int:
        return self.db.query(GradientUpload).filter(GradientUpload.round_number == round_number).count()
