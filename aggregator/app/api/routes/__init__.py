from fastapi import APIRouter

from .auth import router as auth_router
from .dashboard import router as dashboard_router
from .centers import router as centers_router
from .gradients import router as gradients_router
from .models import router as models_router
from .training import router as training_router
from .logs import router as logs_router
from .upload import router as upload_router

api_router = APIRouter(prefix="/api")

api_router.include_router(auth_router)
api_router.include_router(dashboard_router)
api_router.include_router(centers_router)
api_router.include_router(gradients_router)
api_router.include_router(models_router)
api_router.include_router(training_router)
api_router.include_router(logs_router)
api_router.include_router(upload_router)
