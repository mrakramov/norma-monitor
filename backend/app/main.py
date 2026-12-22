import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import admin, auth, documents
from app.config import get_settings

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

settings = get_settings()
if settings.environment == "production" and (
    settings.jwt_secret == "change-me-in-production" or len(settings.jwt_secret) < 32
):
    raise RuntimeError("JWT_SECRET kamida 32 belgili tasodifiy qator bo'lishi kerak")

app = FastAPI(
    title="NormaMonitor API",
    version="0.1.0",
    description="Норматив-ҳуқуқий ҳужжатлар ва лойиҳалар мониторинги",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api")
app.include_router(documents.router, prefix="/api")
app.include_router(admin.router, prefix="/api")


@app.get("/api/health")
def health():
    return {"status": "ok", "ai_configured": bool(settings.anthropic_api_key)}
