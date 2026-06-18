import numpy as np
from typing import Dict, Tuple
from opacus.accountants.rdp import RDPAccountant
from opacus.accountants.utils import get_noise_multiplier
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app.config import settings


class DifferentialPrivacyManager:
    def __init__(self, epsilon: float = None, delta: float = 1e-5):
        self.epsilon = epsilon or settings.EPSILON
        self.delta = delta
        self.accountant = RDPAccountant()
        self._noise_multiplier = None
        self._max_grad_norm = 1.0

    @property
    def noise_multiplier(self) -> float:
        if self._noise_multiplier is None:
            self._noise_multiplier = get_noise_multiplier(
                target_epsilon=self.epsilon,
                target_delta=self.delta,
                sample_rate=1.0,
                epochs=1,
            )
        return self._noise_multiplier

    def add_noise_to_gradients(
        self,
        gradients: Dict[str, np.ndarray],
        sample_count: int,
    ) -> Tuple[Dict[str, np.ndarray], float]:
        noise_scale = self.noise_multiplier * self._max_grad_norm / sample_count

        noisy_gradients = {}
        for name, grad in gradients.items():
            noise = np.random.normal(loc=0.0, scale=noise_scale, size=grad.shape)
            noisy_gradients[name] = grad + noise.astype(grad.dtype)

        return noisy_gradients, noise_scale

    def clip_gradients(
        self,
        gradients: Dict[str, np.ndarray],
        max_norm: float = None,
    ) -> Dict[str, np.ndarray]:
        max_norm = max_norm or self._max_grad_norm

        total_norm = 0.0
        for grad in gradients.values():
            total_norm += np.sum(grad ** 2)
        total_norm = np.sqrt(total_norm)

        clip_coef = max_norm / (total_norm + 1e-6)
        if clip_coef < 1:
            clipped_gradients = {
                name: grad * clip_coef for name, grad in gradients.items()
            }
        else:
            clipped_gradients = gradients.copy()

        return clipped_gradients

    def process_gradients(
        self,
        gradients: Dict[str, np.ndarray],
        sample_count: int,
    ) -> Tuple[Dict[str, np.ndarray], Dict[str, float]]:
        clipped = self.clip_gradients(gradients)
        noisy, noise_scale = self.add_noise_to_gradients(clipped, sample_count)

        self.accountant.step(
            noise_multiplier=self.noise_multiplier,
            sample_rate=1.0,
        )

        current_epsilon = self.accountant.get_epsilon(delta=self.delta)

        dp_params = {
            "epsilon": self.epsilon,
            "delta": self.delta,
            "noise_scale": noise_scale,
            "noise_multiplier": self.noise_multiplier,
            "current_epsilon_spent": current_epsilon,
            "clipping_norm": self._max_grad_norm,
        }

        return noisy, dp_params

    def get_privacy_spent(self) -> Tuple[float, float]:
        return self.accountant.get_epsilon(delta=self.delta), self.delta

    def reset_accountant(self):
        self.accountant = RDPAccountant()


dp_manager = DifferentialPrivacyManager()
