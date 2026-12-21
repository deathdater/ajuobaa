"""Export manager for PNG sequences, animated GIFs, and MP4 videos."""

from __future__ import annotations

import tempfile
import threading
from pathlib import Path
from typing import Callable

from PIL import Image

from animation.frame_compositor import FrameCompositorCache
from core.exceptions import ExportError, OperationCancelledError
from core.logging import get_logger
from core.schemas import ExportFormat, ExportSettings
from rendering.ffmpeg_backend import encode_png_sequence_to_mp4
from storage.project_manager import StudioProject

logger = get_logger("rendering.export_manager")

ProgressCallback = Callable[[int, int, str], None]


class ExportManager:
    """Exports an editable StudioProject to PNG sequence, GIF, or MP4 without mutating it."""

    @staticmethod
    def _resolve_frame_range(
        project: StudioProject,
        settings: ExportSettings,
    ) -> tuple[int, int]:
        exposures = project.active_scene.exposures
        if not exposures:
            raise ExportError("Active scene has no frames to export.")
        start = max(0, settings.start_frame)
        end = (
            len(exposures) - 1
            if settings.end_frame is None
            else min(len(exposures) - 1, settings.end_frame)
        )
        if start > end:
            raise ExportError(f"Invalid export frame range: {start}..{end}")
        return start, end

    @classmethod
    def _iter_rendered_frames(
        cls,
        project: StudioProject,
        settings: ExportSettings,
        progress_cb: ProgressCallback | None = None,
        cancel_event: threading.Event | None = None,
    ):
        """Stream rendered RGB frames one-by-one to keep export memory bounded O(1)."""
        start, end = cls._resolve_frame_range(project, settings)
        exposures = project.active_scene.exposures
        total = end - start + 1
        cache = FrameCompositorCache(max_entries=16)

        for step, frame_idx in enumerate(range(start, end + 1), start=1):
            if cancel_event is not None and cancel_event.is_set():
                raise OperationCancelledError("Export cancelled by user.")
            exp = exposures[frame_idx]
            drawing = project.get_drawing(exp.drawing_id)
            img = cache.get_composited(drawing, scale=1.0, include_background=True)
            if img.size != (settings.width, settings.height):
                img = img.resize(
                    (settings.width, settings.height), Image.Resampling.LANCZOS
                )
            if progress_cb is not None:
                progress_cb(step, total, f"Rendering frame {step}/{total}")
            yield step, img.convert("RGB")

    @classmethod
    def export_png_sequence(
        cls,
        project: StudioProject,
        settings: ExportSettings,
        progress_cb: ProgressCallback | None = None,
        cancel_event: threading.Event | None = None,
    ) -> list[Path]:
        out_dir = Path(settings.output_path).resolve()
        out_dir.mkdir(parents=True, exist_ok=True)
        written: list[Path] = []
        for idx, frame in cls._iter_rendered_frames(
            project, settings, progress_cb, cancel_event
        ):
            path = out_dir / f"frame_{idx:05d}.png"
            frame.save(path, format="PNG")
            if not path.exists() or path.stat().st_size == 0:
                raise ExportError(f"Failed to write PNG frame: {path}")
            written.append(path)
        logger.info(
            "Exported %d PNG frames to %s",
            len(written),
            out_dir,
            extra={"project_id": project.manifest.id, "status": "ok"},
        )
        return written

    @classmethod
    def export_gif(
        cls,
        project: StudioProject,
        settings: ExportSettings,
        progress_cb: ProgressCallback | None = None,
        cancel_event: threading.Event | None = None,
    ) -> Path:
        out_path = Path(settings.output_path).resolve()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        duration_ms = max(20, int(round(1000.0 / max(1, settings.fps))))
        paletted = [
            f.quantize(colors=256, method=Image.Quantize.MEDIANCUT)
            for _, f in cls._iter_rendered_frames(project, settings, progress_cb, cancel_event)
        ]
        paletted[0].save(
            out_path,
            format="GIF",
            save_all=True,
            append_images=paletted[1:],
            duration=duration_ms,
            loop=0,
            optimize=False,
        )
        if not out_path.exists() or out_path.stat().st_size == 0:
            raise ExportError(f"GIF export failed to write output file: {out_path}")
        logger.info(
            "Exported GIF to %s (%d bytes)",
            out_path,
            out_path.stat().st_size,
            extra={"project_id": project.manifest.id, "status": "ok"},
        )
        return out_path

    @classmethod
    def export_mp4(
        cls,
        project: StudioProject,
        settings: ExportSettings,
        ffmpeg_path: str | None = None,
        progress_cb: ProgressCallback | None = None,
        cancel_event: threading.Event | None = None,
    ) -> Path:
        out_path = Path(settings.output_path).resolve()
        with tempfile.TemporaryDirectory(prefix="oas_export_") as tmp_dir:
            tmp_path = Path(tmp_dir)
            png_settings = settings.model_copy(
                update={
                    "format": ExportFormat.PNG_SEQUENCE,
                    "output_path": str(tmp_path),
                }
            )
            cls.export_png_sequence(project, png_settings, progress_cb, cancel_event)
            if progress_cb is not None:
                progress_cb(1, 1, "Encoding MP4 with FFmpeg...")
            return encode_png_sequence_to_mp4(
                frames_dir=tmp_path,
                output_mp4=out_path,
                fps=settings.fps,
                crf=settings.crf,
                ffmpeg_path=ffmpeg_path,
                cancel_event=cancel_event,
            )

    @classmethod
    def export(
        cls,
        project: StudioProject,
        settings: ExportSettings,
        ffmpeg_path: str | None = None,
        progress_cb: ProgressCallback | None = None,
        cancel_event: threading.Event | None = None,
    ) -> Path | list[Path]:
        if settings.format == ExportFormat.PNG_SEQUENCE:
            return cls.export_png_sequence(project, settings, progress_cb, cancel_event)
        if settings.format == ExportFormat.GIF:
            return cls.export_gif(project, settings, progress_cb, cancel_event)
        if settings.format == ExportFormat.MP4:
            return cls.export_mp4(project, settings, ffmpeg_path, progress_cb, cancel_event)
        raise ExportError(f"Unsupported export format: {settings.format}")
