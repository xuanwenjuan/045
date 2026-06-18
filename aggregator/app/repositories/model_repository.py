from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
from uuid import UUID
import pickle

from app.models.database import GlobalModel, ModelVersion


class ModelRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(
        self,
        version: str,
        round_number: int,
        model_weights: bytes,
        accuracy: Optional[float] = None,
        metadata: Optional[dict] = None
    ) -> GlobalModel:
        model = GlobalModel(
            version=version,
            round_number=round_number,
            model_weights=model_weights,
            accuracy=accuracy,
            metadata=metadata
        )
        self.db.add(model)
        self.db.commit()
        self.db.refresh(model)
        return model

    def get_by_id(self, model_id: UUID) -> Optional[GlobalModel]:
        return self.db.query(GlobalModel).filter(GlobalModel.id == model_id).first()

    def get_latest(self) -> Optional[GlobalModel]:
        return self.db.query(GlobalModel).order_by(GlobalModel.round_number.desc()).first()

    def get_by_round(self, round_number: int) -> Optional[GlobalModel]:
        return self.db.query(GlobalModel).filter(GlobalModel.round_number == round_number).first()

    def get_all_versions(self, limit: int = 50) -> List[GlobalModel]:
        return self.db.query(GlobalModel).order_by(GlobalModel.round_number.desc()).limit(limit).all()

    def get_accuracy_history(self, limit: int = 30) -> List[dict]:
        models = self.db.query(GlobalModel)\
            .filter(GlobalModel.accuracy.isnot(None))\
            .order_by(GlobalModel.round_number.asc())\
            .limit(limit)\
            .all()
        return [
            {
                "round": m.round_number,
                "accuracy": m.accuracy,
                "timestamp": m.created_at.isoformat()
            }
            for m in models
        ]

    def update_accuracy(self, model_id: UUID, accuracy: float) -> Optional[GlobalModel]:
        model = self.get_by_id(model_id)
        if model:
            model.accuracy = accuracy
            self.db.commit()
            self.db.refresh(model)
        return model

    def create_version_tag(
        self,
        model_id: UUID,
        version_tag: str,
        accuracy: Optional[float] = None,
        description: Optional[str] = None
    ) -> ModelVersion:
        version = ModelVersion(
            model_id=model_id,
            version_tag=version_tag,
            accuracy=accuracy,
            description=description
        )
        self.db.add(version)
        self.db.commit()
        self.db.refresh(version)
        return version

    def get_version_tags(self, model_id: Optional[UUID] = None) -> List[ModelVersion]:
        query = self.db.query(ModelVersion)
        if model_id:
            query = query.filter(ModelVersion.model_id == model_id)
        return query.order_by(ModelVersion.created_at.desc()).all()
