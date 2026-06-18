from sqlalchemy.orm import Session
from typing import List, Optional, Dict, Any
from uuid import UUID
import base64
import logging
import torch
import io

from app.repositories import ModelRepository, TrainingRepository
from app.fl.encryption import encryption_manager
from app.fl.fedavg import fedavg_aggregator

logger = logging.getLogger(__name__)


class ModelService:
    def __init__(self, db: Session):
        self.db = db
        self.model_repo = ModelRepository(db)
        self.training_repo = TrainingRepository(db)

    def get_current_model(self) -> Optional[Dict[str, Any]]:
        model = self.model_repo.get_latest()
        if not model:
            return None

        return {
            "id": model.id,
            "version": model.version,
            "round_number": model.round_number,
            "accuracy": model.accuracy,
            "created_at": model.created_at,
            "size": len(model.model_weights) if model.model_weights else 0
        }

    def get_model_versions(self, limit: int = 50) -> List[Dict[str, Any]]:
        models = self.model_repo.get_all_versions(limit)
        return [
            {
                "id": m.id,
                "version": m.version,
                "round_number": m.round_number,
                "accuracy": m.accuracy,
                "created_at": m.created_at,
                "size": len(m.model_weights) if m.model_weights else 0
            }
            for m in models
        ]

    def get_accuracy_history(self, limit: int = 30) -> List[Dict[str, Any]]:
        return self.model_repo.get_accuracy_history(limit)

    def download_model(self, version: Optional[str] = None, round_number: Optional[int] = None) -> Optional[bytes]:
        if round_number is not None:
            model = self.model_repo.get_by_round(round_number)
        else:
            model = self.model_repo.get_latest()

        if not model or not model.model_weights:
            return None

        return model.model_weights

    def download_model_as_state_dict(self, version: Optional[str] = None):
        model_bytes = self.download_model(version)
        if not model_bytes:
            return None

        try:
            state_dict = encryption_manager.decrypt_model_state(model_bytes)
            return state_dict
        except Exception as e:
            logger.error(f"Failed to decrypt model: {e}")
            return None

    def run_inference(self, image_tensor: torch.Tensor) -> Dict[str, Any]:
        import time
        start_time = time.time()

        latest_model = self.model_repo.get_latest()
        if latest_model and latest_model.model_weights:
            try:
                state_dict = encryption_manager.decrypt_model_state(latest_model.model_weights)
                fedavg_aggregator.global_model.load_state_dict(state_dict)
            except Exception as e:
                logger.warning(f"Failed to load stored model, using current: {e}")

        fedavg_aggregator.global_model.eval()

        with torch.no_grad():
            outputs = fedavg_aggregator.global_model(image_tensor)
            probabilities = torch.softmax(outputs, dim=1)
            nodule_prob = probabilities[0, 1].item()
            confidence = probabilities.max().item()

        inference_time = time.time() - start_time

        return {
            "has_nodule": nodule_prob > 0.5,
            "nodule_probability": nodule_prob,
            "confidence": confidence,
            "model_version": latest_model.version if latest_model else "N/A",
            "inference_time": inference_time
        }

    def create_version_tag(
        self,
        model_id: UUID,
        version_tag: str,
        description: Optional[str] = None
    ) -> Dict[str, Any]:
        model = self.model_repo.get_by_id(model_id)
        if not model:
            return {"success": False, "message": "Model not found"}

        version = self.model_repo.create_version_tag(
            model_id=model_id,
            version_tag=version_tag,
            accuracy=model.accuracy,
            description=description
        )

        return {
            "success": True,
            "version": {
                "id": version.id,
                "version_tag": version.version_tag,
                "accuracy": version.accuracy,
                "description": version.description,
                "created_at": version.created_at
            }
        }

    def get_version_tags(self, model_id: Optional[UUID] = None) -> List[Dict[str, Any]]:
        versions = self.model_repo.get_version_tags(model_id)
        return [
            {
                "id": v.id,
                "model_id": v.model_id,
                "version_tag": v.version_tag,
                "accuracy": v.accuracy,
                "description": v.description,
                "created_at": v.created_at
            }
            for v in versions
        ]
