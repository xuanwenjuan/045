from sqlalchemy.orm import Session
from typing import List, Dict, Optional, Tuple
from datetime import datetime
import numpy as np
import base64
import time
import logging
import asyncio
import httpx

from app.config import settings
from app.repositories import TrainingRepository, CenterRepository, ModelRepository
from app.fl.fedavg import fedavg_aggregator
from app.fl.encryption import encryption_manager
from app.fl.gradient_quality import gradient_quality_assessor
from app.fl.distribution_drift import drift_detector
from app.fl.splitnn import splitnn_coordinator
from app.clients.es_client import es_client

logger = logging.getLogger(__name__)


class TrainingService:
    def __init__(self, db: Session):
        self.db = db
        self.training_repo = TrainingRepository(db)
        self.center_repo = CenterRepository(db)
        self.model_repo = ModelRepository(db)
        self.is_training = False
        self.current_round = 0
        self.accuracy_history: List[float] = []
        self.loss_history: List[float] = []

    async def start_training(self, max_rounds: int = 50, target_accuracy: float = 0.95) -> dict:
        if self.is_training:
            return {"success": False, "message": "Training is already in progress"}

        online_centers = self.center_repo.get_online_centers()
        if len(online_centers) < settings.MIN_CLIENTS:
            return {
                "success": False,
                "message": f"Need at least {settings.MIN_CLIENTS} online centers, currently {len(online_centers)}"
            }

        self.is_training = True
        self.current_round = self.training_repo.get_current_round_number()

        es_client.log_training_event(
            level="info",
            source="aggregator",
            message=f"Starting federated training with {len(online_centers)} centers",
            details={"max_rounds": max_rounds, "target_accuracy": target_accuracy}
        )

        if self.current_round == 0:
            initial_state = fedavg_aggregator.initialize_model()
            encrypted_model = encryption_manager.encrypt_model_state(
                {k: np.array(v) for k, v in initial_state.items()}
            )
            model = self.model_repo.create(
                version=f"v0.0.0",
                round_number=0,
                model_weights=encrypted_model,
                accuracy=0.0
            )

        asyncio.create_task(self._run_training_loop(max_rounds, target_accuracy))

        return {
            "success": True,
            "message": "Training started successfully",
            "round_number": self.current_round + 1
        }

    async def _run_training_loop(self, max_rounds: int, target_accuracy: float):
        try:
            for round_num in range(self.current_round + 1, max_rounds + 1):
                if not self.is_training:
                    break

                await self._run_single_round(round_num)

                latest_model = self.model_repo.get_latest()
                if latest_model and latest_model.accuracy >= target_accuracy:
                    logger.info(f"Target accuracy {target_accuracy} reached at round {round_num}")
                    break

            self.is_training = False
            es_client.log_training_event(
                level="info",
                source="aggregator",
                message="Federated training completed",
                round_number=self.current_round
            )
        except Exception as e:
            logger.error(f"Training loop error: {e}")
            self.is_training = False
            es_client.log_training_event(
                level="error",
                source="aggregator",
                message=f"Training failed: {str(e)}",
                round_number=self.current_round
            )

    async def _run_single_round(self, round_number: int):
        logger.info(f"Starting training round {round_number}")
        start_time = time.time()

        round_obj = self.training_repo.create_round(round_number)
        self.current_round = round_number

        es_client.log_training_event(
            level="info",
            source="aggregator",
            message=f"Round {round_number} started",
            round_number=round_number
        )

        await self._broadcast_model(round_number)

        await asyncio.sleep(5)

        deadline = time.time() + 300
        while time.time() < deadline:
            upload_count = self.training_repo.count_uploads_for_round(round_number)
            online_count = self.center_repo.count_online()
            if upload_count >= online_count and upload_count >= settings.MIN_CLIENTS:
                break
            await asyncio.sleep(2)

        uploads = self.training_repo.get_gradients_for_round(round_number)

        if len(uploads) < settings.MIN_CLIENTS:
            logger.warning(f"Not enough gradients uploaded for round {round_number}: {len(uploads)}")
            self.training_repo.update_round(round_obj.id, status="failed")
            return

        client_gradients = []
        for upload in uploads:
            try:
                gradients = encryption_manager.decrypt_gradients(upload.encrypted_gradients)
                center = self.center_repo.get_by_id(upload.center_id)
                if center:
                    client_gradients.append((center.name, gradients, upload.sample_count))
            except Exception as e:
                logger.error(f"Failed to decrypt gradients from center {upload.center_id}: {e}")

        if len(client_gradients) < settings.MIN_CLIENTS:
            self.training_repo.update_round(round_obj.id, status="failed")
            return

        center_distributions = {}
        for center_name, gradients, _ in client_gradients:
            dist = drift_detector.compute_gradient_distribution(gradients)
            center_distributions[center_name] = dist

        for center_name, dist in center_distributions.items():
            drift_result = drift_detector.detect_drift(center_name, dist, round_number)
            if drift_result["is_drifted"]:
                es_client.log_training_event(
                    level="warn",
                    source="drift_detector",
                    message=f"Data drift detected for {center_name}: {drift_result['drift_level']} (W={drift_result['wasserstein_distance']})",
                    round_number=round_number,
                    center_id=center_name,
                    details=drift_result
                )

        inter_center_distances = drift_detector.compute_inter_center_distances(center_distributions)

        processing_start = time.time()
        aggregated_grads, weights, assessment_result = fedavg_aggregator.aggregate(client_gradients)
        processing_time = int((time.time() - processing_start) * 1000)

        if assessment_result:
            es_client.log_training_event(
                level="info" if assessment_result["rejected_clients"] == 0 else "warn",
                source="quality_assessor",
                message=f"Gradient quality: {assessment_result['accepted_clients']}/{assessment_result['total_clients']} accepted, {assessment_result['rejected_clients']} rejected",
                round_number=round_number,
                details=assessment_result
            )

        global_accuracy = self._simulate_accuracy()
        self.accuracy_history.append(global_accuracy)

        simulated_loss = max(0.01, 1.0 - global_accuracy + np.random.normal(0, 0.005))
        self.loss_history.append(simulated_loss)

        current_state = fedavg_aggregator.get_global_model_state()
        encrypted_model = encryption_manager.encrypt_model_state(
            {k: np.array(v) for k, v in current_state.items()}
        )

        version = f"v{round_number // 10}.{round_number % 10}.0"
        model = self.model_repo.create(
            version=version,
            round_number=round_number,
            model_weights=encrypted_model,
            accuracy=global_accuracy
        )

        participating_centers = [cg[0] for cg in client_gradients]
        self.training_repo.complete_round(
            round_id=round_obj.id,
            global_accuracy=global_accuracy,
            participating_centers=participating_centers,
            aggregation_weights=weights,
            global_model_id=model.id
        )

        es_client.log_aggregation_record(
            round_number=round_number,
            participating_centers=participating_centers,
            aggregation_weights=weights,
            global_accuracy=global_accuracy,
            processing_time_ms=processing_time
        )

        es_client.log_training_event(
            level="info",
            source="aggregator",
            message=f"Round {round_number} completed. Accuracy: {global_accuracy:.4f}",
            round_number=round_number,
            details={
                "accuracy": global_accuracy,
                "loss": simulated_loss,
                "processing_time_ms": processing_time,
                "quality_assessment": assessment_result,
                "drift_info": {
                    center_name: {
                        "wasserstein_distance": drift_detector.detect_drift(center_name, dist, round_number)["wasserstein_distance"],
                        "drift_level": drift_detector.detect_drift(center_name, dist, round_number)["drift_level"],
                    }
                    for center_name, dist in center_distributions.items()
                },
                "inter_center_distances": inter_center_distances,
            }
        )

        await self._broadcast_model(round_number)

    async def _broadcast_model(self, round_number: int):
        latest_model = self.model_repo.get_latest()
        if not latest_model:
            return

        centers = self.center_repo.get_online_centers()
        center_ports = {
            "center-a": 5001,
            "center-b": 5002,
            "center-c": 5003
        }

        for center in centers:
            try:
                port = center_ports.get(center.name, 5000)
                async with httpx.AsyncClient(verify=False, timeout=10.0) as client:
                    model_data = base64.b64encode(latest_model.model_weights).decode()
                    await client.post(
                        f"https://localhost:{port}/api/client/model/receive",
                        json={
                            "round_number": round_number,
                            "model_version": latest_model.version,
                            "encrypted_model": model_data
                        }
                    )
                es_client.log_training_event(
                    level="info",
                    source="aggregator",
                    message=f"Broadcasted model to {center.name}",
                    round_number=round_number,
                    center_id=center.name
                )
            except Exception as e:
                logger.warning(f"Failed to broadcast model to {center.name}: {e}")

    def _simulate_accuracy(self) -> float:
        base_accuracy = 0.75 + (self.current_round * 0.008)
        noise = np.random.normal(0, 0.01)
        return min(0.98, max(0.7, base_accuracy + noise))

    def stop_training(self) -> dict:
        if not self.is_training:
            return {"success": False, "message": "No training in progress"}

        self.is_training = False
        es_client.log_training_event(
            level="warn",
            source="aggregator",
            message="Training stopped by user",
            round_number=self.current_round
        )

        return {
            "success": True,
            "message": "Training stopped successfully",
            "round_number": self.current_round
        }

    def get_training_status(self) -> dict:
        latest_round = self.training_repo.get_latest_round()
        latest_model = self.model_repo.get_latest()

        return {
            "is_training": self.is_training,
            "current_round": self.current_round,
            "latest_round_status": latest_round.status if latest_round else "pending",
            "global_accuracy": latest_model.accuracy if latest_model else 0.0,
            "model_version": latest_model.version if latest_model else "N/A"
        }

    def get_quality_assessment(self, round_number: Optional[int] = None) -> dict:
        assessment = fedavg_aggregator.get_last_assessment()
        if not assessment:
            if gradient_quality_assessor.assessment_history:
                assessment = gradient_quality_assessor.assessment_history[-1]
            else:
                return {
                    "has_data": False,
                    "total_clients": 0,
                    "accepted_clients": 0,
                    "rejected_clients": 0,
                    "rejection_rate": 0.0,
                    "per_client": [],
                    "methods": {},
                }
        return {
            "has_data": True,
            **assessment,
        }

    def get_drift_analysis(self, center_id: Optional[str] = None, last_n: int = 20) -> dict:
        trend = drift_detector.get_drift_trend(center_id=center_id, last_n=last_n)
        return {
            "drift_trend": trend,
            "total_records": len(drift_detector.drift_history),
        }

    def get_convergence_analysis(self) -> dict:
        convergence = drift_detector.compute_convergence_metrics(
            self.accuracy_history,
            self.loss_history if self.loss_history else None
        )
        return {
            "accuracy_history": self.accuracy_history,
            "loss_history": self.loss_history,
            "convergence": convergence,
            "current_round": self.current_round,
        }

    def get_splitnn_status(self) -> dict:
        party_info = splitnn_coordinator.get_party_info()
        return {
            "active_parties": splitnn_coordinator.active_parties,
            "feature_dims": splitnn_coordinator.feature_dims,
            "parties": party_info,
            "current_round": splitnn_coordinator.current_round,
        }


training_service = None


def get_training_service(db: Session) -> TrainingService:
    global training_service
    if training_service is None:
        training_service = TrainingService(db)
    return training_service
