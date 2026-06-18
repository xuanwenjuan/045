from fastapi import APIRouter, Depends, File, UploadFile, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime
from uuid import uuid4
import numpy as np
import torch
from torchvision import transforms
from PIL import Image
import io
import pydicom
import logging

from app.database import get_db
from app.models.schemas import DicomUploadResponse, DiagnosisRequest, DiagnosisResponse
from app.services.model_service import ModelService
from app.repositories import UserRepository
from app.clients.es_client import es_client

router = APIRouter(prefix="", tags=["Upload & Inference"])
logger = logging.getLogger(__name__)


@router.post("/upload/dicom", response_model=DicomUploadResponse)
async def upload_dicom(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    if not file.filename.lower().endswith(('.dcm', '.dicom')):
        raise HTTPException(status_code=400, detail="Only DICOM files are allowed")

    try:
        contents = await file.read()
        dicom_data = pydicom.dcmread(io.BytesIO(contents))

        file_id = str(uuid4())
        patient_id = getattr(dicom_data, 'PatientID', None)
        study_date = getattr(dicom_data, 'StudyDate', None)

        if hasattr(dicom_data, 'pixel_array'):
            slice_count = dicom_data.pixel_array.shape[0] if len(dicom_data.pixel_array.shape) > 2 else 1
        else:
            slice_count = 1

        upload_dir = "uploads"
        import os
        os.makedirs(upload_dir, exist_ok=True)

        file_path = os.path.join(upload_dir, f"{file_id}.dcm")
        with open(file_path, "wb") as f:
            f.write(contents)

        es_client.log_training_event(
            level="info",
            source="upload",
            message=f"DICOM file uploaded: {file.filename}",
            details={
                "file_id": file_id,
                "patient_id": patient_id,
                "slice_count": slice_count
            }
        )

        return DicomUploadResponse(
            file_id=file_id,
            patient_id=patient_id,
            study_date=study_date,
            slice_count=slice_count,
            upload_time=datetime.utcnow()
        )

    except Exception as e:
        logger.error(f"Error processing DICOM file: {e}")
        raise HTTPException(status_code=500, detail=f"Error processing DICOM file: {str(e)}")


@router.post("/inference", response_model=DiagnosisResponse)
def run_inference(
    request: DiagnosisRequest,
    db: Session = Depends(get_db)
):
    try:
        import os
        file_path = os.path.join("uploads", f"{request.file_id}.dcm")
        if not os.path.exists(file_path):
            raise HTTPException(status_code=404, detail="DICOM file not found")

        dicom_data = pydicom.dcmread(file_path)

        if hasattr(dicom_data, 'pixel_array'):
            pixel_array = dicom_data.pixel_array
            if len(pixel_array.shape) > 2:
                middle_slice = pixel_array.shape[0] // 2
                image_data = pixel_array[middle_slice]
            else:
                image_data = pixel_array

            image_data = image_data.astype(np.float32)
            image_data = (image_data - image_data.min()) / (image_data.max() - image_data.min() + 1e-8)
            image_data = (image_data * 255).astype(np.uint8)

            image = Image.fromarray(image_data).convert('RGB')

            transform = transforms.Compose([
                transforms.Resize((224, 224)),
                transforms.ToTensor(),
                transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
            ])

            image_tensor = transform(image).unsqueeze(0)

            model_service = ModelService(db)
            result = model_service.run_inference(image_tensor)

            from app.models.database import DiagnosisRecord
            from app.repositories import ModelRepository
            model_repo = ModelRepository(db)
            latest_model = model_repo.get_latest()

            diagnosis = DiagnosisRecord(
                user_id=None,
                model_id=latest_model.id if latest_model else None,
                file_id=request.file_id,
                patient_id=None,
                has_nodule=result["has_nodule"],
                nodule_probability=result["nodule_probability"],
                confidence=result["confidence"]
            )
            db.add(diagnosis)
            db.commit()

            es_client.log_training_event(
                level="info",
                source="inference",
                message=f"Inference completed for file {request.file_id}",
                details={
                    "has_nodule": result["has_nodule"],
                    "probability": result["nodule_probability"],
                    "confidence": result["confidence"]
                }
            )

            return DiagnosisResponse(
                file_id=request.file_id,
                has_nodule=result["has_nodule"],
                nodule_probability=result["nodule_probability"],
                confidence=result["confidence"],
                model_version=result["model_version"],
                inference_time=result["inference_time"]
            )

        else:
            raise HTTPException(status_code=400, detail="DICOM file has no pixel data")

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error during inference: {e}")
        raise HTTPException(status_code=500, detail=f"Error during inference: {str(e)}")
