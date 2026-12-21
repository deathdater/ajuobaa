"""FFmpeg subprocess backend for local MP4 video encoding."""

from __future__ import annotations

import shutil
import subprocess
import threading
from pathlib import Path

from core.exceptions import ExportError, OperationCancelledError
from core.logging import get_logger

logger = get_logger("rendering.ffmpeg_backend")


def find_ffmpeg(explicit_path: str | None = None) -> str:
    """Resolve a local FFmpeg binary path or raise ExportError."""
    if explicit_path and Path(explicit_path).exists():
        return explicit_path
    found = shutil.which("ffmpeg")
    if found:
        return found
    for candidate in ("/opt/homebrew/bin/ffmpeg", "/usr/local/bin/ffmpeg"):
        if Path(candidate).exists():
            return candidate
    raise ExportError(
        "FFmpeg was not found. Install FFmpeg locally (e.g. `brew install ffmpeg`)."
    )


def encode_png_sequence_to_mp4(
    frames_dir: Path,
    output_mp4: Path,
    fps: int,
    crf: int = 18,
    ffmpeg_path: str | None = None,
    cancel_event: threading.Event | None = None,
) -> Path:
    """Encode frame_%05d.png sequence in frames_dir into an H.264 MP4 file."""
    binary = find_ffmpeg(ffmpeg_path)
    output_mp4 = Path(output_mp4).resolve()
    output_mp4.parent.mkdir(parents=True, exist_ok=True)

    # Ensure even dimensions filter in case user chose odd canvas sizes
    cmd = [
        binary,
        "-y",
        "-framerate",
        str(fps),
        "-i",
        str(frames_dir / "frame_%05d.png"),
        "-vf",
        "pad=ceil(iw/2)*2:ceil(ih/2)*2",
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-crf",
        str(crf),
        "-movflags",
        "+faststart",
        str(output_mp4),
    ]

    logger.info("Running FFmpeg encode to %s (fps=%d)", output_mp4, fps)
    proc = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )

    try:
        while proc.poll() is None:
            if cancel_event is not None and cancel_event.is_set():
                proc.terminate()
                try:
                    proc.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    proc.kill()
                if output_mp4.exists():
                    output_mp4.unlink(missing_ok=True)
                raise OperationCancelledError("MP4 export cancelled by user.")
            try:
                proc.wait(timeout=0.1)
            except subprocess.TimeoutExpired:
                continue

        _, stderr_text = proc.communicate()
        if proc.returncode != 0:
            raise ExportError(
                f"FFmpeg exited with code {proc.returncode}: {stderr_text.strip()[-600:]}"
            )
    finally:
        if proc.poll() is None:
            proc.kill()

    if not output_mp4.exists() or output_mp4.stat().st_size == 0:
        raise ExportError(f"FFmpeg completed but output file is missing or empty: {output_mp4}")

    logger.info(
        "FFmpeg encode complete: %s (%d bytes)",
        output_mp4,
        output_mp4.stat().st_size,
        extra={"status": "ok"},
    )
    return output_mp4
