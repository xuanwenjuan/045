from sqlalchemy.orm import Session
from typing import Dict, Any, List

from app.repositories import CenterRepository, ModelRepository, TrainingRepository
from app.services.training_service import get_training_service


class DashboardService:
    def __init__(self, db: Session):
        self.db = db
        self.center_repo = CenterRepository(db)
        self.model_repo = ModelRepository(db)
        self.training_repo = TrainingRepository(db)
        self.training_service = get_training_service(db)

    def get_stats(self) -> Dict[str, Any]:
        total_centers = self.center_repo.count()
        online_centers = self.center_repo.count_online()
        total_samples = self.center_repo.get_total_samples()

        latest_model = self.model_repo.get_latest()
        global_accuracy = latest_model.accuracy if latest_model else 0.0

        training_status = self.training_service.get_training_status()
        current_round = training_status["current_round"]

        accuracy_history = self.model_repo.get_accuracy_history(30)

        centers = self.center_repo.get_all()
        center_statuses = []
        for center in centers:
            latest_upload = self.training_repo.get_uploads_by_center(center.id, 1)
            last_upload_round = latest_upload[0].round_number if latest_upload else None

            center_statuses.append({
                "id": str(center.id),
                "name": center.name,
                "hospital": center.hospital,
                "status": center.status,
                "current_round": last_upload_round or 0,
                "local_accuracy": center.local_accuracy or 0.0,
                "sample_count": center.sample_count,
                "last_heartbeat": center.last_heartbeat.isoformat() if center.last_heartbeat else None
            })

        return {
            "current_round": current_round,
            "total_centers": total_centers,
            "online_centers": online_centers,
            "global_accuracy": global_accuracy,
            "total_samples": total_samples,
            "accuracy_history": accuracy_history,
            "center_statuses": center_statuses
        }

    def get_center_status(self, center_id: str) -> Dict[str, Any]:
        from uuid import UUID
        center_uuid = UUID(center_id)
        center = self.center_repo.get_by_id(center_uuid)
        if not center:
            return {"error": "Center not found"}

        latest_uploads = self.training_repo.get_uploads_by_center(center_uuid, 10)
        upload_history = [
            {
                "round_number": u.round_number,
                "loss": u.local_loss,
                "accuracy": u.local_accuracy,
                "samples": u.sample_count,
                "uploaded_at": u.uploaded_at.isoformat()
            }
            for u in latest_uploads
        ]

        return {
            "id": str(center.id),
            "name": center.name,
            "hospital": center.hospital,
            "status": center.status,
            "local_accuracy": center.local_accuracy or 0.0,
            "sample_count": center.sample_count,
            "last_heartbeat": center.last_heartbeat.isoformat() if center.last_heartbeat else None,
            "upload_history": upload_history
        }

    def get_recent_rounds(self, limit: int = 20) -> List[Dict[str, Any]]:
        rounds = self.training_repo.get_recent_rounds(limit)
        return [
            {
                "id": str(r.id),
                "round_number": r.round_number,
                "status": r.status,
                "start_time": r.start_time.isoformat() if r.start_time else None,
                "end_time": r.end_time.isoformat() if r.end_time else None,
                "global_accuracy": r.global_accuracy,
                "participating_centers": r.participating_centers or [],
                "aggregation_weights": r.aggregation_weights or {}
            }
            for r in rounds
        ]
