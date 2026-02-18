"""
Менеджер хранения загруженных Go-файлов.

Каждый файл хранится в отдельной директории:
  uploads/<uuid>/
    metadata.json   — метаданные
    source/         — исходный .go файл
    output/         — результат работы bildigo (HTML)
    logs/           — логи обработки
"""

from __future__ import annotations

import json
import logging
import shutil
import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional

from app.config import MAX_UPLOAD_SIZE, UPLOADS_DIR
from app.models.project import FileMeta, FileStatus

logger = logging.getLogger(__name__)


class StorageManager:
    """Файловый менеджер для хранения загрузок."""

    def __init__(self, base_dir: Path = UPLOADS_DIR) -> None:
        self.base_dir = base_dir
        self.base_dir.mkdir(parents=True, exist_ok=True)

    # ── Пути ─────────────────────────────────────────────────────────

    def file_dir(self, file_id: str) -> Path:
        return self.base_dir / file_id

    def source_dir(self, file_id: str) -> Path:
        return self.file_dir(file_id) / "source"

    def output_dir(self, file_id: str) -> Path:
        return self.file_dir(file_id) / "output"

    def logs_dir(self, file_id: str) -> Path:
        return self.file_dir(file_id) / "logs"

    def metadata_path(self, file_id: str) -> Path:
        return self.file_dir(file_id) / "metadata.json"

    # ── CRUD метаданных ──────────────────────────────────────────────

    def save_metadata(self, meta: FileMeta) -> None:
        meta.updated_at = datetime.utcnow()
        path = self.metadata_path(meta.id)
        path.write_text(meta.model_dump_json(indent=2), encoding="utf-8")

    def load_metadata(self, file_id: str) -> Optional[FileMeta]:
        path = self.metadata_path(file_id)
        if not path.exists():
            return None
        data = json.loads(path.read_text(encoding="utf-8"))
        return FileMeta(**data)

    def list_files(self) -> list[FileMeta]:
        files: list[FileMeta] = []
        if not self.base_dir.exists():
            return files
        for child in sorted(self.base_dir.iterdir()):
            if child.is_dir():
                meta = self.load_metadata(child.name)
                if meta is not None:
                    files.append(meta)
        return files

    def delete_file(self, file_id: str) -> bool:
        d = self.file_dir(file_id)
        if d.exists():
            shutil.rmtree(d)
            return True
        return False

    # ── Создание записи из загруженного .go файла ────────────────────

    async def create_from_go(
        self,
        file_content: bytes,
        original_filename: str,
    ) -> FileMeta:
        """
        Сохраняет .go файл и создаёт метаданные.

        Raises:
            ValueError: если превышен лимит размера.
        """
        if len(file_content) > MAX_UPLOAD_SIZE:
            raise ValueError(
                f"Размер файла ({len(file_content)} байт) превышает "
                f"допустимый лимит ({MAX_UPLOAD_SIZE} байт)."
            )

        file_id = uuid.uuid4().hex

        # Создаём директории
        src = self.source_dir(file_id)
        out = self.output_dir(file_id)
        logs = self.logs_dir(file_id)
        for d in (src, out, logs):
            d.mkdir(parents=True, exist_ok=True)

        # Сохраняем .go файл
        go_path = src / original_filename
        go_path.write_bytes(file_content)

        meta = FileMeta(
            id=file_id,
            filename=original_filename,
            status=FileStatus.UPLOADED,
        )
        self.save_metadata(meta)
        logger.info("Файл %s (%s) загружен.", file_id, original_filename)
        return meta

    # ── Получение HTML-результата ────────────────────────────────────

    def get_output_html_path(self, file_id: str) -> Optional[Path]:
        """Возвращает путь к сгенерированному HTML-файлу."""
        out = self.output_dir(file_id)
        if not out.exists():
            return None
        html_files = list(out.glob("*.html"))
        if not html_files:
            return None
        return html_files[0]


# Глобальный экземпляр
storage = StorageManager()
