from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.router import api_router
from app.core.config import get_settings

settings = get_settings()

app = FastAPI(title="Manga Auto Translator API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix=settings.api_prefix)

app.mount(
    "/storage",
    StaticFiles(directory=settings.storage_dir, html=False),
    name="storage",
)


@app.get("/", summary="Root")
async def root() -> dict[str, str]:
    return {"message": "Manga Auto Translator backend"}
