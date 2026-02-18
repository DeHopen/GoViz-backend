"""
Конфигурация backend-сервиса визуализации Go-файлов.
"""

import os
from pathlib import Path

# ── Корневые директории ──────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent.parent          # …/Back
UPLOADS_DIR = BASE_DIR / "uploads"                         # хранилище загрузок
BILDIGO_DIR = BASE_DIR / "bildigo"                         # каталог с бинарником

# ── Путь к бинарнику bildigo ─────────────────────────────────────────
BILDIGO_BIN = os.environ.get(
    "BILDIGO_BIN",
    str(BILDIGO_DIR / "bildigo"),
)

# ── Ограничения ──────────────────────────────────────────────────────
MAX_UPLOAD_SIZE: int = 10 * 1024 * 1024   # 10 МБ

# ── Таймаут запуска bildigo (секунды) ────────────────────────────────
BILDIGO_TIMEOUT: int = int(os.environ.get("BILDIGO_TIMEOUT", "120"))

# ── Создаём директории при импорте ───────────────────────────────────
UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
