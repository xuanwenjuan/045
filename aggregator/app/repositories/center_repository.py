from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List, Optional
from datetime import datetime
from uuid import UUID

from app.models.database import Center


class CenterRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_all(self) -> List[Center]:
        return self.db.query(Center).all()

    def get_by_id(self, center_id: UUID) -> Optional[Center]:
        return self.db.query(Center).filter(Center.id == center_id).first()

    def get_by_api_key(self, api_key: str) -> Optional[Center]:
        return self.db.query(Center).filter(Center.api_key == api_key).first()

    def get_by_name(self, name: str) -> Optional[Center]:
        return self.db.query(Center).filter(Center.name == name).first()

    def create(self, name: str, hospital: str, api_key: str) -> Center:
        center = Center(name=name, hospital=hospital, api_key=api_key)
        self.db.add(center)
        self.db.commit()
        self.db.refresh(center)
        return center

    def update_status(self, center_id: UUID, status: str) -> Optional[Center]:
        center = self.get_by_id(center_id)
        if center:
            center.status = status
            center.last_heartbeat = datetime.utcnow()
            self.db.commit()
            self.db.refresh(center)
        return center

    def update_heartbeat(self, center_id: UUID) -> Optional[Center]:
        center = self.get_by_id(center_id)
        if center:
            center.last_heartbeat = datetime.utcnow()
            if center.status == "offline":
                center.status = "online"
            self.db.commit()
            self.db.refresh(center)
        return center

    def update_training_info(
        self,
        center_id: UUID,
        local_accuracy: float,
        sample_count: int,
        status: str = "training"
    ) -> Optional[Center]:
        center = self.get_by_id(center_id)
        if center:
            center.local_accuracy = local_accuracy
            center.sample_count = sample_count
            center.status = status
            center.last_heartbeat = datetime.utcnow()
            self.db.commit()
            self.db.refresh(center)
        return center

    def get_online_centers(self) -> List[Center]:
        return self.db.query(Center).filter(Center.status != "offline").all()

    def count(self) -> int:
        return self.db.query(Center).count()

    def count_online(self) -> int:
        return self.db.query(Center).filter(Center.status != "offline").count()

    def get_total_samples(self) -> int:
        result = self.db.query(func.sum(Center.sample_count)).scalar()
        return result or 0
