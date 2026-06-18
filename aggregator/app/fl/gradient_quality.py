import numpy as np
from typing import Dict, List, Tuple, Optional
import logging

logger = logging.getLogger(__name__)


class GradientQualityAssessor:
    def __init__(self, z_score_threshold: float = 2.5, min_gradient_norm: float = 1e-8, max_gradient_norm: float = 1e6):
        self.z_score_threshold = z_score_threshold
        self.min_gradient_norm = min_gradient_norm
        self.max_gradient_norm = max_gradient_norm
        self.assessment_history: List[Dict] = []

    def compute_gradient_norm(self, gradients: Dict[str, np.ndarray]) -> float:
        total_norm_sq = 0.0
        for grad in gradients.values():
            total_norm_sq += np.sum(grad.astype(np.float64) ** 2)
        return float(np.sqrt(total_norm_sq))

    def compute_layer_norms(self, gradients: Dict[str, np.ndarray]) -> Dict[str, float]:
        layer_norms = {}
        for name, grad in gradients.items():
            norm = float(np.sqrt(np.sum(grad.astype(np.float64) ** 2)))
            layer_norms[name] = norm
        return layer_norms

    def compute_cosine_similarity(
        self,
        gradients_a: Dict[str, np.ndarray],
        gradients_b: Dict[str, np.ndarray],
    ) -> float:
        dot_product = 0.0
        norm_a = 0.0
        norm_b = 0.0
        for key in gradients_a:
            if key in gradients_b:
                a = gradients_a[key].flatten().astype(np.float64)
                b = gradients_b[key].flatten().astype(np.float64)
                dot_product += np.dot(a, b)
                norm_a += np.dot(a, a)
                norm_b += np.dot(b, b)
        if norm_a < 1e-12 or norm_b < 1e-12:
            return 0.0
        return float(dot_product / (np.sqrt(norm_a) * np.sqrt(norm_b)))

    def detect_outliers_zscore(
        self,
        client_gradients: List[Tuple[str, Dict[str, np.ndarray], int]],
    ) -> Tuple[List[int], List[int], Dict[str, any]]:
        if len(client_gradients) <= 1:
            return list(range(len(client_gradients))), [], {
                "method": "z-score",
                "norms": [],
                "mean_norm": 0,
                "std_norm": 0,
                "z_scores": [],
                "threshold": self.z_score_threshold,
            }

        norms = []
        for _, gradients, _ in client_gradients:
            norms.append(self.compute_gradient_norm(gradients))

        norms_arr = np.array(norms)
        mean_norm = float(np.mean(norms_arr))
        std_norm = float(np.std(norms_arr))

        if std_norm < 1e-10:
            z_scores = [0.0] * len(norms)
        else:
            z_scores = [float(abs(n - mean_norm) / std_norm) for n in norms]

        accepted_indices = []
        rejected_indices = []
        for i, z_score in enumerate(z_scores):
            if z_score > self.z_score_threshold:
                rejected_indices.append(i)
                logger.warning(
                    f"Client {client_gradients[i][0]} rejected: z-score={z_score:.4f} > threshold={self.z_score_threshold}"
                )
            else:
                accepted_indices.append(i)

        assessment_detail = {
            "method": "z-score",
            "norms": norms,
            "mean_norm": mean_norm,
            "std_norm": std_norm,
            "z_scores": z_scores,
            "threshold": self.z_score_threshold,
        }

        return accepted_indices, rejected_indices, assessment_detail

    def detect_outliers_iqr(
        self,
        client_gradients: List[Tuple[str, Dict[str, np.ndarray], int]],
    ) -> Tuple[List[int], List[int], Dict[str, any]]:
        if len(client_gradients) <= 1:
            return list(range(len(client_gradients))), [], {
                "method": "iqr",
                "norms": [],
                "q1": 0,
                "q3": 0,
                "iqr": 0,
                "lower_bound": 0,
                "upper_bound": 0,
            }

        norms = []
        for _, gradients, _ in client_gradients:
            norms.append(self.compute_gradient_norm(gradients))

        norms_arr = np.array(norms)
        q1 = float(np.percentile(norms_arr, 25))
        q3 = float(np.percentile(norms_arr, 75))
        iqr = q3 - q1
        lower_bound = q1 - 1.5 * iqr
        upper_bound = q3 + 1.5 * iqr

        accepted_indices = []
        rejected_indices = []
        for i, norm in enumerate(norms):
            if norm < lower_bound or norm > upper_bound:
                rejected_indices.append(i)
                logger.warning(
                    f"Client {client_gradients[i][0]} rejected by IQR: norm={norm:.6f} outside [{lower_bound:.6f}, {upper_bound:.6f}]"
                )
            else:
                accepted_indices.append(i)

        assessment_detail = {
            "method": "iqr",
            "norms": norms,
            "q1": q1,
            "q3": q3,
            "iqr": iqr,
            "lower_bound": lower_bound,
            "upper_bound": upper_bound,
        }

        return accepted_indices, rejected_indices, assessment_detail

    def detect_malicious_updates(
        self,
        client_gradients: List[Tuple[str, Dict[str, np.ndarray], int]],
        reference_gradients: Optional[Dict[str, np.ndarray]] = None,
        cosine_threshold: float = -0.3,
    ) -> Tuple[List[int], List[int], Dict[str, any]]:
        if len(client_gradients) <= 1:
            return list(range(len(client_gradients))), [], {
                "method": "cosine",
                "cosine_similarities": [],
                "threshold": cosine_threshold,
            }

        if reference_gradients is None:
            mean_grads = {}
            first_grads = client_gradients[0][1]
            for key in first_grads:
                mean_grads[key] = np.zeros_like(first_grads[key], dtype=np.float64)
            for _, gradients, _ in client_gradients:
                for key, grad in gradients.items():
                    if key in mean_grads:
                        mean_grads[key] += grad.astype(np.float64) / len(client_gradients)
            reference_gradients = mean_grads

        cosine_similarities = []
        for _, gradients, _ in client_gradients:
            sim = self.compute_cosine_similarity(gradients, reference_gradients)
            cosine_similarities.append(sim)

        accepted_indices = []
        rejected_indices = []
        for i, sim in enumerate(cosine_similarities):
            if sim < cosine_threshold:
                rejected_indices.append(i)
                logger.warning(
                    f"Client {client_gradients[i][0]} flagged as malicious: cosine_similarity={sim:.4f} < threshold={cosine_threshold}"
                )
            else:
                accepted_indices.append(i)

        assessment_detail = {
            "method": "cosine",
            "cosine_similarities": cosine_similarities,
            "threshold": cosine_threshold,
        }

        return accepted_indices, rejected_indices, assessment_detail

    def assess_gradients(
        self,
        client_gradients: List[Tuple[str, Dict[str, np.ndarray], int]],
    ) -> Tuple[List[Tuple[str, Dict[str, np.ndarray], int]], Dict[str, any]]:
        if len(client_gradients) <= 1:
            return client_gradients, {
                "total_clients": len(client_gradients),
                "accepted_clients": len(client_gradients),
                "rejected_clients": 0,
                "rejection_rate": 0.0,
                "methods": {},
                "per_client": [],
            }

        z_accepted, z_rejected, z_detail = self.detect_outliers_zscore(client_gradients)
        iqr_accepted, iqr_rejected, iqr_detail = self.detect_outliers_iqr(client_gradients)
        cos_accepted, cos_rejected, cos_detail = self.detect_malicious_updates(client_gradients)

        z_rejected_set = set(z_rejected)
        iqr_rejected_set = set(iqr_rejected)
        cos_rejected_set = set(cos_rejected)

        all_rejected = z_rejected_set | iqr_rejected_set | cos_rejected_set
        all_accepted = [i for i in range(len(client_gradients)) if i not in all_rejected]

        if len(all_accepted) < 1:
            logger.warning("All clients rejected by quality assessment, falling back to Z-score only")
            all_accepted = z_accepted
            all_rejected = z_rejected_set - set(z_accepted)

        accepted_gradients = [client_gradients[i] for i in all_accepted]

        per_client_detail = []
        for i, (client_id, gradients, samples) in enumerate(client_gradients):
            norm = self.compute_gradient_norm(gradients)
            layer_norms = self.compute_layer_norms(gradients)
            z_score = z_detail["z_scores"][i] if i < len(z_detail["z_scores"]) else 0.0
            cos_sim = cos_detail["cosine_similarities"][i] if i < len(cos_detail["cosine_similarities"]) else 0.0

            reject_reasons = []
            if i in z_rejected_set:
                reject_reasons.append("z-score_outlier")
            if i in iqr_rejected_set:
                reject_reasons.append("iqr_outlier")
            if i in cos_rejected_set:
                reject_reasons.append("malicious_suspect")

            per_client_detail.append({
                "client_id": client_id,
                "gradient_norm": norm,
                "z_score": z_score,
                "cosine_similarity": cos_sim,
                "is_accepted": i not in all_rejected,
                "reject_reasons": reject_reasons,
                "layer_norms": {k: round(v, 6) for k, v in layer_norms.items()},
                "sample_count": samples,
            })

        total = len(client_gradients)
        accepted_count = len(all_accepted)
        rejected_count = total - accepted_count

        result = {
            "total_clients": total,
            "accepted_clients": accepted_count,
            "rejected_clients": rejected_count,
            "rejection_rate": rejected_count / total if total > 0 else 0.0,
            "methods": {
                "z_score": z_detail,
                "iqr": iqr_detail,
                "cosine_similarity": cos_detail,
            },
            "per_client": per_client_detail,
        }

        self.assessment_history.append(result)

        logger.info(
            f"Gradient quality assessment: {accepted_count}/{total} accepted, "
            f"{rejected_count} rejected ({result['rejection_rate']:.1%})"
        )

        return accepted_gradients, result


gradient_quality_assessor = GradientQualityAssessor()
