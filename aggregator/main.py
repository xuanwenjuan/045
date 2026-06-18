from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
import logging
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.config import settings
from app.database import init_db
from app.api.routes import api_router

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Federated Learning Medical Imaging Platform",
    description="Multi-center medical image aided diagnosis platform based on federated learning",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)


@app.on_event("startup")
async def startup_event():
    logger.info("Starting aggregator server...")
    try:
        init_db()
        logger.info("Database initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")

    from app.clients.es_client import es_client
    if es_client.client:
        logger.info("Elasticsearch client initialized")
    else:
        logger.warning("Elasticsearch is not available, logging will be limited")

    logger.info(f"Aggregator server started on {settings.AGGREGATOR_HOST}:{settings.AGGREGATOR_PORT}")


@app.on_event("shutdown")
async def shutdown_event():
    logger.info("Shutting down aggregator server...")


@app.get("/")
async def root():
    return {
        "message": "Federated Learning Medical Imaging Platform",
        "version": "1.0.0",
        "status": "running"
    }


@app.get("/health")
async def health_check():
    return {"status": "healthy"}


if __name__ == "__main__":
    cert_path = os.path.join(os.path.dirname(__file__), settings.TLS_CERT_PATH)
    key_path = os.path.join(os.path.dirname(__file__), settings.TLS_KEY_PATH)

    use_ssl = os.path.exists(cert_path) and os.path.exists(key_path)

    if use_ssl:
        logger.info("Starting with TLS enabled")
        uvicorn.run(
            "main:app",
            host=settings.AGGREGATOR_HOST,
            port=settings.AGGREGATOR_PORT,
            ssl_certfile=cert_path,
            ssl_keyfile=key_path,
            reload=True
        )
    else:
        logger.warning("Starting without TLS - certificates not found")
        uvicorn.run(
            "main:app",
            host=settings.AGGREGATOR_HOST,
            port=settings.AGGREGATOR_PORT,
            reload=True
        )
