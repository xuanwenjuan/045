from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from uuid import UUID


class CenterBase(BaseModel):
    name: str
    hospital: str
    api_key: str


class CenterCreate(CenterBase):
    pass


class CenterResponse(BaseModel):
    id: UUID
    name: str
    hospital: str
    status: str
    current_round: Optional[int] = None
    local_accuracy: Optional[float] = None
    sample_count: int
    last_heartbeat: Optional[datetime] = None
    created_at: datetime

    class Config:
        from_attributes = True


class GradientUploadRequest(BaseModel):
    center_id: str
    round_number: int
    encrypted_gradients: str
    sample_count: int
    local_loss: float
    local_accuracy: float
    epsilon: float = 0.1
    noise_scale: Optional[float] = None


class GradientUploadResponse(BaseModel):
    success: bool
    message: str
    upload_id: Optional[UUID] = None


class ModelResponse(BaseModel):
    id: UUID
    version: str
    round_number: int
    accuracy: Optional[float] = None
    created_at: datetime
    size: Optional[int] = None

    class Config:
        from_attributes = True


class ModelVersionResponse(BaseModel):
    id: UUID
    version_tag: str
    accuracy: Optional[float] = None
    description: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class TrainingRoundResponse(BaseModel):
    id: UUID
    round_number: int
    status: str
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    global_accuracy: Optional[float] = None
    participating_centers: Optional[List[str]] = None
    aggregation_weights: Optional[Dict[str, float]] = None

    class Config:
        from_attributes = True


class TrainingStartRequest(BaseModel):
    max_rounds: Optional[int] = 50
    target_accuracy: Optional[float] = 0.95


class TrainingControlResponse(BaseModel):
    success: bool
    message: str
    round_number: Optional[int] = None


class DashboardStats(BaseModel):
    current_round: int
    total_centers: int
    online_centers: int
    global_accuracy: float
    total_samples: int
    accuracy_history: List[Dict[str, Any]]
    center_statuses: List[Dict[str, Any]]


class LoginRequest(BaseModel):
    username: str
    password: str


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str


class DicomUploadResponse(BaseModel):
    file_id: str
    patient_id: Optional[str] = None
    study_date: Optional[str] = None
    slice_count: int
    upload_time: datetime


class DiagnosisRequest(BaseModel):
    file_id: str


class DiagnosisResponse(BaseModel):
    file_id: str
    has_nodule: bool
    nodule_probability: float
    confidence: float
    model_version: str
    inference_time: float


class LogEntry(BaseModel):
    timestamp: datetime
    level: str
    source: str
    message: str
    round_number: Optional[int] = None
    center_id: Optional[str] = None
    details: Optional[Dict[str, Any]] = None


class LogSearchResponse(BaseModel):
    total: int
    logs: List[LogEntry]
