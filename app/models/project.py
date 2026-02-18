"""
Pydantic-модели для загруженных Go-файлов.
"""

from __future__ import annotations

import enum
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class FileStatus(str, enum.Enum):
    """Статус обработки файла."""
    UPLOADED = "uploaded"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class FileMeta(BaseModel):
    """Метаданные файла, сохраняемые на диск."""
    id: str
    filename: str
    status: FileStatus = FileStatus.UPLOADED
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    error_message: Optional[str] = None
    output_html: Optional[str] = None


class FileOut(BaseModel):
    """Ответ API — данные о загруженном файле."""
    id: str
    filename: str
    status: FileStatus
    created_at: datetime
    updated_at: datetime
    error_message: Optional[str] = None


class FileListOut(BaseModel):
    """Список файлов."""
    files: list[FileOut]
    total: int
