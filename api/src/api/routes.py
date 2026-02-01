"""API route aggregation."""

from fastapi import APIRouter

from src.api.predict_router import router as predict_router
from src.api.lsoa_router import router as lsoa_router
from src.api.map_router import router as map_router

api_router = APIRouter()

# Include sub-routers
api_router.include_router(predict_router)
api_router.include_router(lsoa_router)
api_router.include_router(map_router)


@api_router.get("/")
async def root() -> dict[str, str]:
    """Root endpoint."""
    return {"message": "Welcome to realtech2 API"}
