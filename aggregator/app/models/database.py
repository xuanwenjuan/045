from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey, LargeBinary, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship, declarative_base
from datetime import datetime
import uuid

Base = declarative_base()


class Center(Base):
    __tablename__ = "centers"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(100), nullable=False)
    hospital = Column(String(200), nullable=False)
    api_key = Column(String(100), unique=True, nullable=False)
    status = Column(String(20), default="offline")
    sample_count = Column(Integer, default=0)
    local_accuracy = Column(Float)
    last_heartbeat = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)

    gradient_uploads = relationship("GradientUpload", back_populates="center")


class GlobalModel(Base):
    __tablename__ = "global_models"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    version = Column(String(50), nullable=False)
    round_number = Column(Integer, nullable=False)
    accuracy = Column(Float)
    model_weights = Column(LargeBinary)
    metadata = Column(JSON)
    created_at = Column(DateTime, default=datetime.utcnow)

    training_rounds = relationship("TrainingRound", back_populates="global_model")
    model_versions = relationship("ModelVersion", back_populates="global_model")
    diagnosis_records = relationship("DiagnosisRecord", back_populates="global_model")


class ModelVersion(Base):
    __tablename__ = "model_versions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    model_id = Column(UUID(as_uuid=True), ForeignKey("global_models.id"))
    version_tag = Column(String(50), nullable=False)
    accuracy = Column(Float)
    description = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)

    global_model = relationship("GlobalModel", back_populates="model_versions")


class TrainingRound(Base):
    __tablename__ = "training_rounds"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    round_number = Column(Integer, nullable=False)
    status = Column(String(20), default="pending")
    start_time = Column(DateTime)
    end_time = Column(DateTime)
    global_accuracy = Column(Float)
    participating_centers = Column(JSON)
    aggregation_weights = Column(JSON)
    global_model_id = Column(UUID(as_uuid=True), ForeignKey("global_models.id"))

    global_model = relationship("GlobalModel", back_populates="training_rounds")
    gradient_uploads = relationship("GradientUpload", back_populates="training_round")


class GradientUpload(Base):
    __tablename__ = "gradient_uploads"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    center_id = Column(UUID(as_uuid=True), ForeignKey("centers.id"))
    training_round_id = Column(UUID(as_uuid=True), ForeignKey("training_rounds.id"))
    round_number = Column(Integer, nullable=False)
    encrypted_gradients = Column(LargeBinary, nullable=False)
    sample_count = Column(Integer, nullable=False)
    local_loss = Column(Float)
    local_accuracy = Column(Float)
    epsilon = Column(Float, default=0.1)
    noise_scale = Column(Float)
    uploaded_at = Column(DateTime, default=datetime.utcnow)

    center = relationship("Center", back_populates="gradient_uploads")
    training_round = relationship("TrainingRound", back_populates="gradient_uploads")


class DiagnosisRecord(Base):
    __tablename__ = "diagnosis_records"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    model_id = Column(UUID(as_uuid=True), ForeignKey("global_models.id"))
    file_id = Column(String(100), nullable=False)
    patient_id = Column(String(100))
    has_nodule = Column(Boolean)
    nodule_probability = Column(Float)
    confidence = Column(Float)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="diagnosis_records")
    global_model = relationship("GlobalModel", back_populates="diagnosis_records")


class User(Base):
    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    username = Column(String(50), unique=True, nullable=False)
    role = Column(String(20), nullable=False)
    password_hash = Column(String(200), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    diagnosis_records = relationship("DiagnosisRecord", back_populates="user")
