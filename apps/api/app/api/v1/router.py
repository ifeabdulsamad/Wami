"""Version 1 router composition.

Add new endpoint modules here as tasks land (auth, deliveries, verification,
riders, admin, voice). Do not register routes directly on the application.
"""

from fastapi import APIRouter

from app.api.v1.endpoints import deliveries, health, public_verify, verification

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(deliveries.router)
api_router.include_router(verification.router)
api_router.include_router(public_verify.router)
