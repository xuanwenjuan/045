from fastapi import APIRouter, Depends, Query
from datetime import datetime
from typing import Optional

from app.models.schemas import LogSearchResponse
from app.clients.es_client import es_client

router = APIRouter(prefix="/logs", tags=["Logs"])


@router.get("/search", response_model=LogSearchResponse)
def search_logs(
    query: Optional[str] = None,
    level: Optional[str] = None,
    source: Optional[str] = None,
    center_id: Optional[str] = None,
    round_number: Optional[int] = None,
    start_time: Optional[datetime] = None,
    end_time: Optional[datetime] = None,
    page: int = Query(0, ge=0),
    size: int = Query(50, ge=1, le=200)
):
    result = es_client.search_logs(
        query=query,
        level=level,
        source=source,
        center_id=center_id,
        round_number=round_number,
        start_time=start_time,
        end_time=end_time,
        page=page,
        size=size
    )
    return result


@router.get("/aggregation-records")
def get_aggregation_records(
    round_number: Optional[int] = None,
    page: int = Query(0, ge=0),
    size: int = Query(50, ge=1, le=200)
):
    result = es_client.search_aggregation_records(
        round_number=round_number,
        page=page,
        size=size
    )
    return result
