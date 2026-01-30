from fastapi import APIRouter

from .routes import blocks, export, health, pages, regenerate, upload

api_router = APIRouter()
api_router.include_router(health.router, prefix="/health", tags=["health"])
api_router.include_router(upload.router, prefix="/upload", tags=["upload"])
api_router.include_router(pages.router, prefix="/pages", tags=["pages"])
api_router.include_router(regenerate.router, prefix="/regenerate", tags=["translation"])
api_router.include_router(blocks.router, prefix="/blocks", tags=["blocks"])
api_router.include_router(export.router, prefix="/export", tags=["export"])