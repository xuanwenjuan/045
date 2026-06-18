import numpy as np
import torch
import torch.nn as nn
from torchvision import models
from typing import Dict, List, Tuple, Optional
import logging

from app.config import settings
from app.fl.encryption import encryption_manager
from app.fl.gradient_quality import gradient_quality_assessor

logger = logging.getLogger(__name__)


def create_resnet18_model(num_classes: int = 2) -> nn.Module:
    model = models.resnet18(pretrained=False)
    num_ftrs = model.fc.in_features
    model.fc = nn.Linear(num_ftrs, num_classes)
    return model


class FedAvgAggregator:
    def __init__(self, num_classes: int = 2, enable_quality_assessment: bool = True):
        self.num_classes = num_classes
        self.global_model = create_resnet18_model(num_classes)
        self.current_round = 0
        self.enable_quality_assessment = enable_quality_assessment
        self.last_assessment: Optional[Dict] = None

    def initialize_model(self) -> Dict[str, np.ndarray]:
        state_dict = self.global_model.state_dict()
        return {k: v.cpu().numpy() for k, v in state_dict.items()}

    def get_global_model_state(self) -> Dict[str, np.ndarray]:
        state_dict = self.global_model.state_dict()
        return {k: v.cpu().numpy() for k, v in state_dict.items()}

    def set_global_model_state(self, state_dict: Dict[str, np.ndarray]):
        torch_state = {k: torch.from_numpy(v) for k, v in state_dict.items()}
        self.global_model.load_state_dict(torch_state)

    def aggregate(
        self,
        client_gradients: List[Tuple[str, Dict[str, np.ndarray], int]],
        enable_quality_check: bool = True,
    ) -> Tuple[Dict[str, np.ndarray], Dict[str, float], Optional[Dict]]:
        if not client_gradients:
            raise ValueError("No client gradients provided for aggregation")

        assessment_result = None

        if self.enable_quality_assessment and enable_quality_check and len(client_gradients) > 1:
            client_gradients, assessment_result = gradient_quality_assessor.assess_gradients(
                client_gradients
            )
            self.last_assessment = assessment_result

            if not client_gradients:
                raise ValueError("All client gradients were rejected by quality assessment")

            logger.info(
                f"Quality assessment: {assessment_result['accepted_clients']}/{assessment_result['total_clients']} accepted"
            )

        total_samples = sum(samples for _, _, samples in client_gradients)

        if total_samples == 0:
            raise ValueError("Total sample count is zero")

        weights = {
            client_id: samples / total_samples
            for client_id, _, samples in client_gradients
        }

        logger.info(f"Aggregating gradients from {len(client_gradients)} clients")
        logger.info(f"Aggregation weights: {weights}")

        aggregated_grads = {}
        first_grads = client_gradients[0][1]

        for key in first_grads.keys():
            aggregated_grads[key] = np.zeros_like(first_grads[key])

        for client_id, gradients, samples in client_gradients:
            weight = weights[client_id]
            for key, grad in gradients.items():
                aggregated_grads[key] += weight * grad.astype(np.float64)

        for key in aggregated_grads.keys():
            aggregated_grads[key] = aggregated_grads[key].astype(first_grads[key].dtype)

        self._apply_gradients(aggregated_grads)
        self.current_round += 1

        return aggregated_grads, weights, assessment_result

    def _apply_gradients(self, gradients: Dict[str, np.ndarray]):
        current_state = self.get_global_model_state()

        for key, grad in gradients.items():
            if key in current_state:
                current_state[key] = current_state[key] + grad

        self.set_global_model_state(current_state)

    def evaluate_model(self, test_loader) -> float:
        self.global_model.eval()
        correct = 0
        total = 0

        with torch.no_grad():
            for data, labels in test_loader:
                outputs = self.global_model(data)
                _, predicted = torch.max(outputs.data, 1)
                total += labels.size(0)
                correct += (predicted == labels).sum().item()

        accuracy = correct / total if total > 0 else 0.0
        logger.info(f"Global model accuracy: {accuracy:.4f}")
        return accuracy

    def save_model(self, path: str):
        torch.save(self.global_model.state_dict(), path)
        logger.info(f"Global model saved to {path}")

    def load_model(self, path: str):
        state_dict = torch.load(path)
        self.global_model.load_state_dict(state_dict)
        logger.info(f"Global model loaded from {path}")

    def get_encrypted_model(self) -> bytes:
        state_dict = self.global_model.state_dict()
        return encryption_manager.encrypt_model_state(state_dict)

    def decrypt_and_set_model(self, encrypted_data: bytes):
        state_dict = encryption_manager.decrypt_model_state(encrypted_data)
        self.global_model.load_state_dict(state_dict)

    def get_last_assessment(self) -> Optional[Dict]:
        return self.last_assessment


fedavg_aggregator = FedAvgAggregator(num_classes=2)
