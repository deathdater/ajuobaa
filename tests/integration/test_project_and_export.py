"""Integration tests for project persistence, exposure sheet, onion skin, and PNG/GIF/MP4 export."""

from __future__ import annotations

from pathlib import Path

from PIL import Image

from animation.exposure_sheet import ExposureSheet
from animation.frame_compositor import composite_drawing
from animation.onion_skin import OnionSkinSettings, resolve_onion_ghosts
from core.schemas import ExportFormat, ExportSettings, StrokeData, StrokePoint, ToolType
from rendering.export_manager import ExportManager
from storage.project_manager import ProjectManager


def _make_stroke(x_offset: float, color: str = "#1A1A1A", tool: ToolType = ToolType.PENCIL) -> StrokeData:
    return StrokeData(
        tool=tool,
        color=color,
        size=8.0,
        points=[
            StrokePoint(x=100 + x_offset, y=100, pressure=0.8),
            StrokePoint(x=140 + x_offset, y=140, pressure=1.0),
            StrokePoint(x=180 + x_offset, y=120, pressure=0.7),
        ],
    )


def test_full_phase1_storage_onion_and_export_workflow(tmp_path: Path) -> None:
    project_dir = tmp_path / "BoyAndBall"
    project = ProjectManager.create_project(
        project_dir=project_dir,
        name="Boy and Red Ball",
        fps=12,
        width=640,
        height=360,
    )

    assert (project_dir / "project.json").exists()
    assert (project_dir / "project.db").exists()

    sheet = ExposureSheet(project)
    assert sheet.frame_count == 1

    # Frame 1: draw a character stroke + a red ball stroke
    d0 = sheet.get_drawing_at(0)
    d0.layers[0].strokes.append(_make_stroke(0, "#1A1A1A", ToolType.PENCIL))
    d0.layers[0].strokes.append(_make_stroke(200, "#DC2626", ToolType.BRUSH))
    project.mark_drawing_dirty(d0.id)

    # Frame 2: duplicate frame 1 and shift/add stroke
    idx1, d1 = sheet.duplicate_frame(0)
    assert idx1 == 1
    assert d1.id != d0.id
    d1.layers[0].strokes.append(_make_stroke(60, "#1A1A1A", ToolType.PENCIL))
    d1.layers[0].strokes.append(_make_stroke(20, "#FFFFFF", ToolType.ERASER))
    project.mark_drawing_dirty(d1.id)

    # Frame 3: hold frame 2 (animating on 2s — shares drawing_id)
    idx2 = sheet.hold_frame(1)
    assert idx2 == 2
    assert sheet.get_exposure(2).drawing_id == d1.id
    assert not sheet.get_exposure(2).is_keyframe

    # Frame 4: new blank frame with a third pose
    idx3, d3 = sheet.add_blank_frame(after_index=2)
    assert idx3 == 3
    d3.layers[0].strokes.append(_make_stroke(120, "#2563EB", ToolType.BRUSH))
    project.mark_drawing_dirty(d3.id)

    # Verify onion skin on frame 2 skips duplicate held drawing and finds d0 (prev) and d3 (next)
    ghosts = resolve_onion_ghosts(sheet, current_frame=2, settings=OnionSkinSettings(enabled=True))
    ghost_ids = {g.drawing.id for g in ghosts}
    assert d0.id in ghost_ids
    assert d3.id in ghost_ids
    assert d1.id not in ghost_ids

    # Verify compositor produces non-blank RGBA image
    img0 = composite_drawing(d0)
    assert img0.size == (640, 360)
    assert img0.getbbox() is not None

    # Save, close, and reopen project
    ProjectManager.save_project(project)
    assert not project.is_dirty

    reopened = ProjectManager.open_project(project_dir)
    assert reopened.manifest.name == "Boy and Red Ball"
    assert reopened.active_scene.fps == 12
    assert len(reopened.active_scene.exposures) == 4
    assert len(reopened.drawings) == 3
    assert len(reopened.get_drawing(d0.id).layers[0].strokes) == 2

    # Save As
    copy_dir = tmp_path / "BoyAndBall_Copy"
    copied = ProjectManager.save_project_as(reopened, copy_dir, new_name="Boy Copy")
    assert copied.manifest.name == "Boy Copy"
    assert (copy_dir / "project.db").exists()

    # Export PNG sequence
    png_dir = tmp_path / "out_png"
    png_paths = ExportManager.export_png_sequence(
        reopened,
        ExportSettings(
            format=ExportFormat.PNG_SEQUENCE,
            output_path=str(png_dir),
            fps=12,
            width=640,
            height=360,
        ),
    )
    assert len(png_paths) == 4
    assert all(p.exists() and p.stat().st_size > 0 for p in png_paths)

    # Export GIF
    gif_path = tmp_path / "out.gif"
    ExportManager.export_gif(
        reopened,
        ExportSettings(
            format=ExportFormat.GIF,
            output_path=str(gif_path),
            fps=12,
            width=640,
            height=360,
        ),
    )
    assert gif_path.exists() and gif_path.stat().st_size > 0
    with Image.open(gif_path) as gif_img:
        n_frames = getattr(gif_img, "n_frames", 1)
        # Pillow merges consecutive identical held frames into a single frame with combined duration
        assert n_frames == 3
        total_duration = 0
        for i in range(n_frames):
            gif_img.seek(i)
            total_duration += gif_img.info.get("duration", 0)
        assert total_duration >= 300  # 4 frames at 12 FPS (~332ms)

    # Export MP4 via local FFmpeg
    mp4_path = tmp_path / "out.mp4"
    ExportManager.export_mp4(
        reopened,
        ExportSettings(
            format=ExportFormat.MP4,
            output_path=str(mp4_path),
            fps=12,
            width=640,
            height=360,
            crf=20,
        ),
    )
    assert mp4_path.exists() and mp4_path.stat().st_size > 0
    # Editable project remains untouched
    assert not reopened.is_dirty
