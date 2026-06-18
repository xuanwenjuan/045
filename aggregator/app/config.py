from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql://postgres:password@localhost:5432/fed_medical"
    ELASTICSEARCH_URL: str = "http://localhost:9200"
    SECRET_KEY: str = "your-secret-key-here-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    ENCRYPTION_KEY: str = "gAAAAABlZmVuZXRrZXlmb3JncmFkaWVudGVuY3J5cHRpb24="
    TLS_CERT_PATH: str = "../certs/server.crt"
    TLS_KEY_PATH: str = "../certs/server.key"
    AGGREGATOR_HOST: str = "0.0.0.0"
    AGGREGATOR_PORT: int = 8000
    EPSILON: float = 0.1
    MAX_ROUNDS: int = 50
    MIN_CLIENTS: int = 2

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
