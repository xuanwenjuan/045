import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader
from typing import Dict, Tuple
import numpy as np
import logging

from app.models.resnet18 import create_resnet18, get_parameters, compute_gradients
from app.data.dataset import create_data_loaders
from app.config import settings

logger = logging.getLogger(__name__)


class LocalTrainer:
    def __init__(
        self,
        model: nn.Module = None,
        train_loader: DataLoader = None,
        test_loader: DataLoader = None,
        seed: int = None
    ):
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.model = model or create_resnet18(num_classes=2)
        self.model.to(self.device)

        if train_loader is None or test_loader is None:
            self.train_loader, self.test_loader = create_data_loaders(
                dataset_size=settings.DATASET_SIZE,
                batch_size=settings.BATCH_SIZE,
                seed=seed
            )
        else:
            self.train_loader = train_loader
            self.test_loader = test_loader

        self.criterion = nn.CrossEntropyLoss()
        self.optimizer = optim.Adam(
            self.model.parameters(),
            lr=settings.LEARNING_RATE
        )
        self.is_training = False
        self.current_round = 0
        self.training_history = []

    def set_global_model(self, state_dict: Dict[str, torch.Tensor]):
        filtered_state = {}
        for k, v in state_dict.items():
            if k in self.model.state_dict():
                filtered_state[k] = v.to(self.device)
        self.model.load_state_dict(filtered_state, strict=False)
        logger.info("Global model loaded successfully")

    def get_model_parameters(self) -> Dict[str, torch.Tensor]:
        return get_parameters(self.model)

    def train(
        self,
        round_number: int,
        local_epochs: int = None
    ) -> Tuple[Dict[str, np.ndarray], float, float, int]:
        self.is_training = True
        self.current_round = round_number
        local_epochs = local_epochs or settings.LOCAL_EPOCHS

        old_params = get_parameters(self.model)
        old_params_numpy = {k: v.cpu().numpy() for k, v in old_params.items()}

        self.model.train()
        total_loss = 0.0
        total_samples = 0

        for epoch in range(local_epochs):
            epoch_loss = 0.0
            epoch_samples = 0

            for batch_idx, (data, labels) in enumerate(self.train_loader):
                data, labels = data.to(self.device), labels.to(self.device)

                self.optimizer.zero_grad()
                outputs = self.model(data)
                loss = self.criterion(outputs, labels)
                loss.backward()
                self.optimizer.step()

                epoch_loss += loss.item() * data.size(0)
                epoch_samples += data.size(0)

            total_loss += epoch_loss
            total_samples += epoch_samples

            avg_loss = epoch_loss / epoch_samples if epoch_samples > 0 else 0
            logger.info(f"Epoch {epoch+1}/{local_epochs} - Loss: {avg_loss:.6f}")

        new_params = get_parameters(self.model)
        new_params_numpy = {k: v.cpu().numpy() for k, v in new_params.items()}

        gradients = compute_gradients(old_params_numpy, new_params_numpy)

        avg_loss = total_loss / total_samples if total_samples > 0 else 0
        accuracy = self.evaluate()

        self.training_history.append({
            "round": round_number,
            "loss": avg_loss,
            "accuracy": accuracy,
            "samples": total_samples
        })

        self.is_training = False
        logger.info(f"Round {round_number} training completed. Loss: {avg_loss:.6f}, Accuracy: {accuracy:.4f}")

        return gradients, avg_loss, accuracy, total_samples

    def evaluate(self) -> float:
        self.model.eval()
        correct = 0
        total = 0

        with torch.no_grad():
            for data, labels in self.test_loader:
                data, labels = data.to(self.device), labels.to(self.device)
                outputs = self.model(data)
                _, predicted = torch.max(outputs.data, 1)
                total += labels.size(0)
                correct += (predicted == labels).sum().item()

        accuracy = correct / total if total > 0 else 0.0
        return accuracy

    def get_training_status(self) -> Dict:
        return {
            "is_training": self.is_training,
            "current_round": self.current_round,
            "dataset_size": len(self.train_loader.dataset) if self.train_loader else 0,
            "history": self.training_history[-10:],
            "device": str(self.device)
        }


local_trainer = LocalTrainer(seed=42 + hash(settings.CENTER_ID) % 1000)
