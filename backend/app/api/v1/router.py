from fastapi import APIRouter

from app.api.v1.appointments import router as appointments_router
from app.api.v1.auth import router as auth_router
from app.api.v1.analytics import router as analytics_router
from app.api.v1.business import router as business_router
from app.api.v1.customers import router as customers_router
from app.api.v1.knowledge import router as knowledge_router
from app.api.v1.handoffs import router as handoffs_router
from app.api.v1.voice import router as voice_router
from app.api.v1.usage import router as usage_router

router = APIRouter(prefix='/api/v1')
router.include_router(auth_router)
router.include_router(analytics_router)
router.include_router(business_router)
router.include_router(customers_router)
router.include_router(appointments_router)
router.include_router(knowledge_router)
router.include_router(handoffs_router)
router.include_router(voice_router)
router.include_router(usage_router)


@router.get('/health')
def health_check() -> dict[str, str]:
    return {'status': 'ok', 'service': 'voicedesk-ai'}
