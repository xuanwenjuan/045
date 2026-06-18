from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import base64
import os
from typing import Dict, Any
import pickle
import numpy as np
import torch

from app.config import settings


class EncryptionManager:
    def __init__(self, key: str = None):
        self.key = key or settings.ENCRYPTION_KEY
        self._fernet = Fernet(self._derive_key(self.key))

    @staticmethod
    def _derive_key(password: str) -> bytes:
        salt = b"fed_medical_2024_salt"
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
        )
        return base64.urlsafe_b64encode(kdf.derive(password.encode()))

    @staticmethod
    def generate_key() -> str:
        return Fernet.generate_key().decode()

    def encrypt_gradients(self, gradients: Dict[str, np.ndarray]) -> bytes:
        serialized = pickle.dumps(gradients)
        return self._fernet.encrypt(serialized)

    def decrypt_gradients(self, encrypted_data: bytes) -> Dict[str, np.ndarray]:
        decrypted = self._fernet.decrypt(encrypted_data)
        return pickle.loads(decrypted)

    def encrypt_model_state(self, state_dict: Dict[str, torch.Tensor]) -> bytes:
        cpu_state = {k: v.cpu().numpy() for k, v in state_dict.items()}
        return self.encrypt_gradients(cpu_state)

    def decrypt_model_state(self, encrypted_data: bytes) -> Dict[str, torch.Tensor]:
        numpy_state = self.decrypt_gradients(encrypted_data)
        return {k: torch.from_numpy(v) for k, v in numpy_state.items()}

    def encrypt_string(self, data: str) -> str:
        return self._fernet.encrypt(data.encode()).decode()

    def decrypt_string(self, encrypted_data: str) -> str:
        return self._fernet.decrypt(encrypted_data.encode()).decode()


encryption_manager = EncryptionManager()
