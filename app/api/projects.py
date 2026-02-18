"""
REST API эндпоинты для работы с Go-файлами.

POST   /api/files             — загрузка .go файла
GET    /api/files             — список файлов
GET    /api/files/{id}        — метаданные файла
GET    /api/files/{id}/view   — HTML-визуализация
DELETE /api/files/{id}        — удалить файл
"""

from __future__ import annotations

import logging
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, File, HTTPException, UploadFile
from fastapi.responses import HTMLResponse

from app.config import MAX_UPLOAD_SIZE
from app.models.project import FileListOut, FileOut, FileStatus
from app.services.bildigo import run_bildigo
from app.storage.manager import storage

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/files", tags=["files"])


# ─── Утилиты ────────────────────────────────────────────────────────


def _meta_to_out(meta) -> FileOut:
    return FileOut(
        id=meta.id,
        filename=meta.filename,
        status=meta.status,
        created_at=meta.created_at,
        updated_at=meta.updated_at,
        error_message=meta.error_message,
    )


def _get_file_or_404(file_id: str):
    meta = storage.load_metadata(file_id)
    if meta is None:
        raise HTTPException(status_code=404, detail="Файл не найден.")
    return meta


# ─── POST /api/files ─────────────────────────────────────────────────


@router.post("", response_model=FileOut, status_code=201)
async def upload_file(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
):
    """
    Загрузка одного .go файла для визуализации.

    После загрузки файл ставится в очередь на обработку bildigo.
    """
    # Проверка расширения
    suffix = Path(file.filename or "").suffix.lower()
    if suffix != ".go":
        raise HTTPException(
            status_code=400,
            detail="Допускается загрузка только .go файлов.",
        )

    # Чтение файла с ограничением размера
    content = await file.read()
    if len(content) > MAX_UPLOAD_SIZE:
        raise HTTPException(
            status_code=413,
            detail=f"Размер файла превышает {MAX_UPLOAD_SIZE // (1024 * 1024)} МБ.",
        )

    try:
        meta = await storage.create_from_go(
            file_content=content,
            original_filename=file.filename or "upload.go",
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    # Запускаем обработку в фоне
    background_tasks.add_task(_process_file, meta.id)

    return _meta_to_out(meta)


async def _process_file(file_id: str) -> None:
    """Фоновая задача — запуск bildigo."""
    meta = storage.load_metadata(file_id)
    if meta is None:
        logger.error("Файл %s не найден для обработки.", file_id)
        return
    await run_bildigo(meta, storage)


# ─── GET /api/files ──────────────────────────────────────────────────


@router.get("", response_model=FileListOut)
async def list_files():
    """Список всех загруженных файлов."""
    files = storage.list_files()
    return FileListOut(
        files=[_meta_to_out(f) for f in files],
        total=len(files),
    )


# ─── GET /api/files/{id} ─────────────────────────────────────────────


@router.get("/{file_id}", response_model=FileOut)
async def get_file(file_id: str):
    """Метаданные файла."""
    meta = _get_file_or_404(file_id)
    return _meta_to_out(meta)


# ─── GET /api/files/{id}/view ────────────────────────────────────────


@router.get("/{file_id}/view", response_class=HTMLResponse)
async def view_file(file_id: str):
    """
    Возвращает HTML-визуализацию Go-файла.
    """
    meta = _get_file_or_404(file_id)

    if meta.status == FileStatus.PROCESSING:
        raise HTTPException(status_code=202, detail="Файл ещё обрабатывается.")
    if meta.status == FileStatus.FAILED:
        raise HTTPException(
            status_code=422,
            detail=f"Обработка завершилась ошибкой: {meta.error_message}",
        )
    if meta.status != FileStatus.COMPLETED:
        raise HTTPException(status_code=409, detail="Файл ещё не обработан.")

    html_path = storage.get_output_html_path(file_id)
    if html_path is None or not html_path.exists():
        raise HTTPException(status_code=404, detail="HTML-файл визуализации не найден.")

    html_content = html_path.read_text(encoding="utf-8", errors="replace")
    return HTMLResponse(content=html_content)


# ─── DELETE /api/files/{id} ──────────────────────────────────────────


@router.delete("/{file_id}", status_code=204)
async def delete_file(file_id: str):
    """Удалить файл и все связанные данные."""
    if not storage.delete_file(file_id):
        raise HTTPException(status_code=404, detail="Файл не найден.")
