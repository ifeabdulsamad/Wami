"""Version 1 router composition.

Add new endpoint modules here as tasks land (auth, deliveries, verification,
riders, admin, voice). Do not register routes directly on the application.
"""

from fastapi import APIRouter

from app.api.v1.endpoints import (
    addresses,
    admin,
    auth,
    customers,
    deliveries,
    health,
    notifications,
    profiles,
    public_verify,
    riders,
    vendors,
    verification,
)

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(profiles.router)
api_router.include_router(vendors.router)
api_router.include_router(customers.router)
api_router.include_router(addresses.router)
api_router.include_router(deliveries.router)
api_router.include_router(verification.router)
api_router.include_router(verification.session_router)
api_router.include_router(public_verify.router)
api_router.include_router(riders.router)
api_router.include_router(notifications.router)
api_router.include_router(admin.router)
