"""Structured rotating local logging with correlation IDs and temp-file hygiene."""

from __future__ import annotations

import json
import logging
import shutil
import sys
import tempfile
import time
from datetime import datetime, timezone
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Any


class StructuredJsonFormatter(logging.Formatter):
    """Formats log records as single-line JSON objects matching Section 10.1 diagnostic schema."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "event_type": getattr(record, "event_type", record.levelname),
            "component": record.name,
            "message": record.getMessage(),
        }
        for key in (
            "operation_id",
            "correlation_id",
            "project_id",
            "scene_id",
            "frame_id",
            "drawing_id",
            "model_id",
            "duration_ms",
            "error_code",
            "exception_type",
            "recovery_action",
            "status",
        ):
            val = getattr(record, key, None)
            if val is not None:
                payload[key] = val
        if record.exc_info and record.exc_info[0] is not None:
            payload.setdefault("exception_type", record.exc_info[0].__name__)
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=False)


def cleanup_expired_temp_files(max_age_seconds: int = 86400) -> int:
    """Remove stale temporary export directories (`oas_export_*`) older than max_age_seconds."""
    removed = 0
    tmp_root = Path(tempfile.gettempdir())
    now = time.time()
    try:
        for entry in tmp_root.glob("oas_export_*"):
            if entry.is_dir() and (now - entry.stat().st_mtime) > max_age_seconds:
                shutil.rmtree(entry, ignore_errors=True)
                removed += 1
    except OSError:
        pass
    return removed


def configure_logging(
    log_dir: Path | None = None,
    level: int = logging.INFO,
    max_bytes: int = 5 * 1024 * 1024,
    backup_count: int = 5,
) -> logging.Logger:
    """Configure root studio logger with console and bounded rotating JSONL files."""
    logger = logging.getLogger("studio")
    logger.setLevel(level)
    logger.propagate = False

    has_console = any(
        isinstance(h, logging.StreamHandler) and not isinstance(h, logging.FileHandler)
        for h in logger.handlers
    )
    if not has_console:
        console = logging.StreamHandler(sys.stderr)
        console.setLevel(level)
        console.setFormatter(
            logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")
        )
        logger.addHandler(console)

    if log_dir is not None:
        has_file = any(isinstance(h, RotatingFileHandler) for h in logger.handlers)
        if not has_file:
            try:
                log_dir.mkdir(parents=True, exist_ok=True)
                app_handler = RotatingFileHandler(
                    log_dir / "studio.jsonl",
                    maxBytes=max_bytes,
                    backupCount=backup_count,
                    encoding="utf-8",
                )
                app_handler.setLevel(level)
                app_handler.setFormatter(StructuredJsonFormatter())
                logger.addHandler(app_handler)

                diag_handler = RotatingFileHandler(
                    log_dir / "diagnostics.jsonl",
                    maxBytes=max_bytes,
                    backupCount=backup_count,
                    encoding="utf-8",
                )
                diag_handler.setLevel(logging.WARNING)
                diag_handler.setFormatter(StructuredJsonFormatter())
                logger.addHandler(diag_handler)
            except OSError as exc:
                logger.warning("Could not initialize rotating file logs in %s: %s", log_dir, exc)

    cleanup_expired_temp_files()
    return logger


def get_logger(name: str) -> logging.Logger:
    """Return a child logger under the studio namespace."""
    return logging.getLogger(f"studio.{name}")
