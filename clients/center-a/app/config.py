from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    CENTER_ID: str = "center-a"
    CENTER_NAME: str = "北京协和医院"
    API_KEY: str = "api-key-center-a-001"
    AGGREGATOR_URL: str = "https://localhost:8000"
    PORT: int = 5001
    EPSILON: float = 0.1
    DATASET_SIZE: int = 100
    BATCH_SIZE: int = 16
    LOCAL_EPOCHS: int = 2
    LEARNING_RATE: float = 0.001
    ENCRYPTION_KEY: str = "gAAAAABlZmVuZXRrZXlmb3JncmFkaWVudGVuY3J5cHRpb24="
    TLS_CERT_PATH: Optional[str] = "../../certs/client-a.crt"
    TLS_KEY_PATH: Optional[str] = "../../certs/client-a.key"
    TLS_CA_CERT: Optional[str] = "../../certs/ca.crt"

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
