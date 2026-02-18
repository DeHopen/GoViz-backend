"""
Точка входа FastAPI-приложения.

Запуск:
    uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.projects import router as files_router
from app.config import BILDIGO_BIN, UPLOADS_DIR

# ── Логирование ──────────────────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s — %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)


# ── Lifespan ─────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Действия при запуске и остановке приложения."""
    logger.info("Сервис визуализации запущен.")
    logger.info("  BILDIGO_BIN = %s", BILDIGO_BIN)
    logger.info("  UPLOADS_DIR = %s", UPLOADS_DIR)
    yield
    logger.info("Сервис визуализации остановлен.")


# ── Приложение ───────────────────────────────────────────────────────

app = FastAPI(
    title="Bildigo Visualization Service",
    description="Backend-сервис для визуализации Go-файлов с помощью инструмента bildigo.",
    version="1.0.0",
    lifespan=lifespan,
)

# ── CORS (разрешаем frontend) ────────────────────────────────────────

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Маршруты ─────────────────────────────────────────────────────────

app.include_router(files_router)


# ── Глобальный обработчик ошибок ─────────────────────────────────────

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.exception("Необработанное исключение: %s", exc)
    return JSONResponse(
        status_code=500,
        content={"detail": "Внутренняя ошибка сервера."},
    )


# ── Health-check ─────────────────────────────────────────────────────

@app.get("/health", tags=["system"])
async def health():
    """Проверка работоспособности сервиса."""
    return {"status": "ok"}
