from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.schemas import DashboardStats
from app.services.dashboard_service import DashboardService

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/stats", response_model=DashboardStats)
def get_dashboard_stats(db: Session = Depends(get_db)):
    dashboard_service = DashboardService(db)
    return dashboard_service.get_stats()


@router.get("/centers/{center_id}/status")
def get_center_status(center_id: str, db: Session = Depends(get_db)):
    dashboard_service = DashboardService(db)
    result = dashboard_service.get_center_status(center_id)
    if "error" in result:
        return {"error": result["error"]}
    return result


@router.get("/rounds")
def get_recent_rounds(limit: int = 20, db: Session = Depends(get_db)):
    dashboard_service = DashboardService(db)
    return dashboard_service.get_recent_rounds(limit)
