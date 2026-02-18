"""
Сервис запуска bildigo — внешней утилиты для визуализации Go-кода.

bildigo вызывается как CLI:
    bildigo -file <путь_к_файлу.go> -open-browser=false

Результатом является HTML-файл, который bildigo создаёт в текущей рабочей
директории (cwd). Поэтому мы запускаем процесс с cwd = output/.
"""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime

from app.config import BILDIGO_BIN, BILDIGO_TIMEOUT
from app.models.project import FileMeta, FileStatus
from app.storage.manager import StorageManager

logger = logging.getLogger(__name__)


async def run_bildigo(
    meta: FileMeta,
    storage: StorageManager,
) -> FileMeta:
    """
    Запускает bildigo для одного .go файла и обновляет метаданные.

    1. Берёт .go файл из source/.
    2. Запускает bildigo с cwd = output/ чтобы HTML оказался там.
    3. Обновляет статус.
    """
    source = storage.source_dir(meta.id)
    output = storage.output_dir(meta.id)
    logs   = storage.logs_dir(meta.id)

    go_file = source / meta.filename

    cmd = [
        BILDIGO_BIN,
        "-file", str(go_file),
        "-open-browser=false",
    ]

    logger.info("Запуск bildigo: %s", " ".join(cmd))

    # Обновляем статус → processing
    meta.status = FileStatus.PROCESSING
    meta.updated_at = datetime.utcnow()
    storage.save_metadata(meta)

    try:
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            cwd=str(output),
        )
        stdout, stderr = await asyncio.wait_for(
            proc.communicate(),
            timeout=BILDIGO_TIMEOUT,
        )

        # Сохраняем логи
        (logs / "stdout.log").write_bytes(stdout)
        (logs / "stderr.log").write_bytes(stderr)

        if proc.returncode != 0:
            error_msg = stderr.decode(errors="replace").strip()
            logger.error("bildigo завершился с кодом %d: %s", proc.returncode, error_msg)
            meta.status = FileStatus.FAILED
            meta.error_message = error_msg[:2000]
        else:
            html_files = list(output.glob("*.html"))
            if html_files:
                meta.output_html = html_files[0].name
                meta.status = FileStatus.COMPLETED
                logger.info("bildigo завершён успешно: %s", meta.output_html)
            else:
                meta.status = FileStatus.FAILED
                meta.error_message = "bildigo не создал HTML-файл."

    except asyncio.TimeoutError:
        logger.error("bildigo превысил таймаут %d сек.", BILDIGO_TIMEOUT)
        meta.status = FileStatus.FAILED
        meta.error_message = f"Превышен таймаут обработки ({BILDIGO_TIMEOUT} сек)."
    except FileNotFoundError:
        logger.error("Бинарник bildigo не найден: %s", BILDIGO_BIN)
        meta.status = FileStatus.FAILED
        meta.error_message = (
            f"Бинарник bildigo не найден по пути: {BILDIGO_BIN}. "
            "Убедитесь, что он скомпилирован и доступен."
        )
    except Exception as exc:
        logger.exception("Неизвестная ошибка при запуске bildigo.")
        meta.status = FileStatus.FAILED
        meta.error_message = str(exc)[:2000]

    meta.updated_at = datetime.utcnow()
    storage.save_metadata(meta)
    return meta
