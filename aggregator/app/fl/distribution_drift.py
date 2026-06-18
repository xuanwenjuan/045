import numpy as np
from typing import Dict, List, Tuple, Optional
from scipy.stats import wasserstein_distance
import logging

logger = logging.getLogger(__name__)


class DistributionDriftDetector:
    def __init__(self, reference_distributions: Optional[Dict[str, np.ndarray]] = None):
        self.reference_distributions = reference_distributions or {}
        self.drift_history: List[Dict] = []

    def set_reference_distribution(self, center_id: str, distribution: np.ndarray):
        self.reference_distributions[center_id] = distribution.copy()
        logger.info(f"Reference distribution set for {center_id}, shape: {distribution.shape}")

    def compute_wasserstein_distance_1d(
        self,
        dist_a: np.ndarray,
        dist_b: np.ndarray,
    ) -> float:
        if len(dist_a) == 0 or len(dist_b) == 0:
            return 0.0
        return float(wasserstein_distance(dist_a.flatten(), dist_b.flatten()))

    def compute_wasserstein_distance_multidim(
        self,
        dist_a: np.ndarray,
        dist_b: np.ndarray,
    ) -> float:
        if dist_a.ndim == 1:
            return self.compute_wasserstein_distance_1d(dist_a, dist_b)
        n_features = dist_a.shape[1] if dist_a.ndim > 1 else 1
        total_distance = 0.0
        for i in range(n_features):
            if dist_a.ndim > 1 and dist_b.ndim > 1:
                total_distance += wasserstein_distance(dist_a[:, i], dist_b[:, i])
            else:
                total_distance += wasserstein_distance(dist_a, dist_b)
        return total_distance / n_features

    def compute_gradient_distribution(
        self,
        gradients: Dict[str, np.ndarray],
    ) -> np.ndarray:
        all_grads = []
        for name, grad in gradients.items():
            flat = grad.flatten().astype(np.float64)
            if len(flat) > 500:
                indices = np.random.choice(len(flat), 500, replace=False)
                flat = flat[indices]
            all_grads.append(flat)
        if all_grads:
            return np.concatenate(all_grads)
        return np.array([])

    def compute_feature_statistics(
        self,
        data: np.ndarray,
    ) -> Dict[str, float]:
        if len(data) == 0:
            return {"mean": 0.0, "std": 0.0, "min": 0.0, "max": 0.0, "median": 0.0, "skewness": 0.0}
        flat = data.flatten()
        mean = float(np.mean(flat))
        std = float(np.std(flat))
        if std < 1e-10:
            skewness = 0.0
        else:
            skewness = float(np.mean(((flat - mean) / std) ** 3))
        return {
            "mean": mean,
            "std": std,
            "min": float(np.min(flat)),
            "max": float(np.max(flat)),
            "median": float(np.median(flat)),
            "skewness": skewness,
        }

    def detect_drift(
        self,
        center_id: str,
        current_distribution: np.ndarray,
        round_number: int,
    ) -> Dict[str, any]:
        if center_id not in self.reference_distributions:
            self.set_reference_distribution(center_id, current_distribution)
            return {
                "center_id": center_id,
                "round_number": round_number,
                "wasserstein_distance": 0.0,
                "drift_level": "none",
                "is_drifted": False,
                "statistics_current": self.compute_feature_statistics(current_distribution),
                "statistics_reference": self.compute_feature_statistics(current_distribution),
            }

        reference = self.reference_distributions[center_id]
        distance = self.compute_wasserstein_distance_1d(reference, current_distribution)

        if distance < 0.1:
            drift_level = "none"
        elif distance < 0.3:
            drift_level = "mild"
        elif distance < 0.6:
            drift_level = "moderate"
        else:
            drift_level = "severe"

        is_drifted = drift_level in ("moderate", "severe")

        result = {
            "center_id": center_id,
            "round_number": round_number,
            "wasserstein_distance": round(distance, 6),
            "drift_level": drift_level,
            "is_drifted": is_drifted,
            "statistics_current": self.compute_feature_statistics(current_distribution),
            "statistics_reference": self.compute_feature_statistics(reference),
        }

        self.drift_history.append(result)

        if is_drifted:
            logger.warning(
                f"Data drift detected for {center_id}: Wasserstein={distance:.4f}, level={drift_level}"
            )

        return result

    def compute_inter_center_distances(
        self,
        center_distributions: Dict[str, np.ndarray],
    ) -> Dict[str, Dict[str, float]]:
        distances = {}
        center_ids = list(center_distributions.keys())

        for i, id_a in enumerate(center_ids):
            distances[id_a] = {}
            for j, id_b in enumerate(center_ids):
                if i == j:
                    distances[id_a][id_b] = 0.0
                elif id_b in distances and id_a in distances[id_b]:
                    distances[id_a][id_b] = distances[id_b][id_a]
                else:
                    dist = self.compute_wasserstein_distance_1d(
                        center_distributions[id_a],
                        center_distributions[id_b],
                    )
                    distances[id_a][id_b] = round(dist, 6)

        return distances

    def get_drift_trend(
        self,
        center_id: Optional[str] = None,
        last_n: int = 20,
    ) -> List[Dict]:
        history = self.drift_history
        if center_id:
            history = [h for h in history if h["center_id"] == center_id]
        return history[-last_n:]

    def compute_convergence_metrics(
        self,
        accuracy_history: List[float],
        loss_history: Optional[List[float]] = None,
    ) -> Dict[str, any]:
        if len(accuracy_history) < 2:
            return {
                "is_converged": False,
                "convergence_rate": 0.0,
                "accuracy_variance": 0.0,
                "last_improvement": 0,
            }

        recent = accuracy_history[-10:] if len(accuracy_history) >= 10 else accuracy_history
        accuracy_variance = float(np.var(recent))

        deltas = [accuracy_history[i] - accuracy_history[i - 1] for i in range(1, len(accuracy_history))]
        convergence_rate = float(np.mean(deltas[-5:])) if len(deltas) >= 5 else float(np.mean(deltas))

        last_improvement = 0
        for i in range(len(accuracy_history) - 1, 0, -1):
            if accuracy_history[i] > accuracy_history[i - 1]:
                last_improvement = len(accuracy_history) - i
                break

        is_converged = accuracy_variance < 1e-4 and abs(convergence_rate) < 1e-4

        result = {
            "is_converged": is_converged,
            "convergence_rate": round(convergence_rate, 6),
            "accuracy_variance": round(accuracy_variance, 6),
            "last_improvement": last_improvement,
        }

        if loss_history and len(loss_history) >= 2:
            recent_loss = loss_history[-10:] if len(loss_history) >= 10 else loss_history
            result["loss_variance"] = round(float(np.var(recent_loss)), 6)
            result["loss_trend"] = round(float(np.mean(np.diff(recent_loss))), 6)

        return result


drift_detector = DistributionDriftDetector()
