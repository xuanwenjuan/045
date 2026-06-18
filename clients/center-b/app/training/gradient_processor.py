import base64
from typing import Dict, Tuple
import numpy as np
import logging
import requests
import urllib3
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.training.encryption import encryption_manager
from app.training.differential_privacy import dp_manager
from app.config import settings

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
logger = logging.getLogger(__name__)


class GradientProcessor:
    def __init__(self):
        self.aggregator_url = settings.AGGREGATOR_URL
        self.center_id = settings.CENTER_ID
        self.api_key = settings.API_KEY

    def process_and_upload(
        self,
        gradients: Dict[str, np.ndarray],
        round_number: int,
        sample_count: int,
        local_loss: float,
        local_accuracy: float
    ) -> Tuple[bool, str]:
        logger.info(f"Processing gradients for round {round_number}")

        processed_grads, dp_params = dp_manager.process_gradients(
            gradients=gradients,
            sample_count=sample_count
        )

        logger.info(f"DP params: epsilon={dp_params['epsilon']}, noise_scale={dp_params['noise_scale']:.6f}")

        encrypted_grads = encryption_manager.encrypt_to_base64(processed_grads)

        upload_data = {
            "center_id": self.center_id,
            "round_number": round_number,
            "encrypted_gradients": encrypted_grads,
            "sample_count": sample_count,
            "local_loss": local_loss,
            "local_accuracy": local_accuracy,
            "epsilon": dp_params["epsilon"],
            "noise_scale": dp_params["noise_scale"]
        }

        try:
            cert_path = os.path.join(os.path.dirname(__file__), settings.TLS_CERT_PATH)
            key_path = os.path.join(os.path.dirname(__file__), settings.TLS_KEY_PATH)
            ca_path = os.path.join(os.path.dirname(__file__), settings.TLS_CA_CERT)

            use_client_cert = os.path.exists(cert_path) and os.path.exists(key_path)
            verify = ca_path if os.path.exists(ca_path) else False

            if use_client_cert:
                cert = (cert_path, key_path)
            else:
                cert = None

            response = requests.post(
                f"{self.aggregator_url}/api/gradients/upload",
                json=upload_data,
                cert=cert,
                verify=verify,
                timeout=30
            )

            if response.status_code == 200:
                result = response.json()
                if result.get("success"):
                    logger.info(f"Gradients uploaded successfully. Upload ID: {result.get('upload_id')}")
                    return True, result.get("message", "Success")
                else:
                    logger.warning(f"Upload failed: {result.get('message')}")
                    return False, result.get("message", "Unknown error")
            else:
                logger.error(f"HTTP error {response.status_code}: {response.text}")
                return False, f"HTTP error {response.status_code}"

        except Exception as e:
            logger.error(f"Failed to upload gradients: {e}")
            return False, str(e)

    def receive_global_model(
        self,
        encrypted_model: str,
        round_number: int,
        model_version: str
    ) -> bool:
        try:
            logger.info(f"Receiving global model v{model_version} for round {round_number}")

            state_dict = encryption_manager.decrypt_from_base64(encrypted_model)

            from app.training.trainer import local_trainer
            local_trainer.set_global_model(state_dict)

            logger.info("Global model received and loaded successfully")
            return True

        except Exception as e:
            logger.error(f"Failed to receive global model: {e}")
            return False

    def send_heartbeat(self) -> bool:
        try:
            center_id_uuid = self._get_center_uuid()
            if not center_id_uuid:
                return False

            response = requests.post(
                f"{self.aggregator_url}/api/centers/{center_id_uuid}/heartbeat",
                verify=False,
                timeout=10
            )
            return response.status_code == 200
        except Exception as e:
            logger.warning(f"Heartbeat failed: {e}")
            return False

    def _get_center_uuid(self) -> str:
        try:
            response = requests.get(
                f"{self.aggregator_url}/api/centers",
                verify=False,
                timeout=10
            )
            if response.status_code == 200:
                centers = response.json()
                for center in centers:
                    if center["name"] == self.center_id:
                        return center["id"]
        except Exception as e:
            logger.warning(f"Failed to get center UUID: {e}")
        return ""


gradient_processor = GradientProcessor()
