"""Character-aware traditional hand-drawn stroke generator for keyframes and in-betweens."""

from __future__ import annotations

import math
from dataclasses import dataclass

from animation.pose_engine import CharacterPose
from core.constants import DEFAULT_CANVAS_HEIGHT, DEFAULT_CANVAS_WIDTH
from core.schemas import (
    CharacterProfile,
    DrawingData,
    LayerData,
    LayerType,
    StrokeData,
    StrokePoint,
    ToolType,
)
from intelligence.character_engine import _arc_points, _circle_points, _line_points


@dataclass
class TrackedSceneObject:
    """Reusable prop/interactive object whose position is tracked across frames."""

    id: str
    name: str
    color: str
    x: float
    y: float
    radius: float = 26.0


def build_room_background_layer(width: int, height: int, ground_y: float) -> LayerData:
    """Build a reusable hand-drawn room background layer (floor, walls, doorway, window)."""
    bg = LayerData(name="Background", layer_type=LayerType.BACKGROUND, opacity=0.85)
    wall_ink = "#64748B"

    # Floor horizon line
    bg.strokes.append(
        StrokeData(
            tool=ToolType.PENCIL,
            color=wall_ink,
            size=3.0,
            points=_line_points(0, ground_y - 40, width, ground_y - 40, steps=6),
        )
    )
    # Left doorway frame
    door_x = width * 0.06
    door_w = width * 0.14
    door_top = ground_y - 360
    bg.strokes.append(
        StrokeData(
            tool=ToolType.PENCIL,
            color=wall_ink,
            size=3.5,
            points=[
                StrokePoint(x=door_x, y=ground_y - 40),
                StrokePoint(x=door_x, y=door_top),
                StrokePoint(x=door_x + door_w, y=door_top),
                StrokePoint(x=door_x + door_w, y=ground_y - 40),
            ],
        )
    )
    # Back window
    win_x = width * 0.58
    win_y = height * 0.14
    win_w = width * 0.24
    win_h = height * 0.28
    bg.strokes.append(
        StrokeData(
            tool=ToolType.PENCIL,
            color=wall_ink,
            size=2.5,
            points=[
                StrokePoint(x=win_x, y=win_y),
                StrokePoint(x=win_x + win_w, y=win_y),
                StrokePoint(x=win_x + win_w, y=win_y + win_h),
                StrokePoint(x=win_x, y=win_y + win_h),
                StrokePoint(x=win_x, y=win_y),
            ],
        )
    )
    bg.strokes.append(
        StrokeData(
            tool=ToolType.PENCIL,
            color=wall_ink,
            size=2.0,
            points=_line_points(win_x + win_w / 2, win_y, win_x + win_w / 2, win_y + win_h, steps=3),
        )
    )
    bg.strokes.append(
        StrokeData(
            tool=ToolType.PENCIL,
            color=wall_ink,
            size=2.0,
            points=_line_points(win_x, win_y + win_h / 2, win_x + win_w, win_y + win_h / 2, steps=3),
        )
    )
    return bg


class DrawingEngine:
    """Converts a CharacterProfile + CharacterPose + tracked objects into an editable DrawingData."""

    @staticmethod
    def render_pose_to_drawing(
        profile: CharacterProfile,
        pose: CharacterPose,
        scene_id: str = "scene_001",
        frame_name: str = "Keyframe",
        width: int = DEFAULT_CANVAS_WIDTH,
        height: int = DEFAULT_CANVAS_HEIGHT,
        background_layer: LayerData | None = None,
        tracked_objects: list[TrackedSceneObject] | None = None,
    ) -> DrawingData:
        j = pose.joints
        head = j["head"]
        neck = j["neck"]
        sh_l, sh_r = j["shoulder_l"], j["shoulder_r"]
        el_l, el_r = j["elbow_l"], j["elbow_r"]
        ha_l, ha_r = j["hand_l"], j["hand_r"]
        hip = j["hip"]
        kn_l, kn_r = j["knee_l"], j["knee_r"]
        ft_l, ft_r = j["foot_l"], j["foot_r"]

        hr = pose.head_height * 0.5
        rx = hr * 0.94 * pose.squash_x
        ry = hr * pose.squash_y

        ink = profile.palette.ink_color
        hair_col = profile.palette.hair_color
        shirt_col = profile.palette.primary_clothing_color
        pants_col = profile.palette.secondary_clothing_color

        face_layer = LayerData(name="Face", layer_type=LayerType.FACE)
        hair_layer = LayerData(name="Hair", layer_type=LayerType.HAIR)
        clothing_layer = LayerData(name="Clothing", layer_type=LayerType.CLOTHING)
        outline_layer = LayerData(name="Character Outline", layer_type=LayerType.OUTLINE)
        objects_layer = LayerData(name="Objects", layer_type=LayerType.OBJECTS)

        # 1. Head & Neck
        outline_layer.strokes.append(
            StrokeData(
                tool=ToolType.PENCIL,
                color=ink,
                size=4.2,
                points=_circle_points(head.x, head.y, rx, ry, segments=22),
            )
        )
        outline_layer.strokes.append(
            StrokeData(
                tool=ToolType.PENCIL,
                color=ink,
                size=3.5,
                points=_line_points(neck.x, neck.y, 0.5 * (sh_l.x + sh_r.x), 0.5 * (sh_l.y + sh_r.y)),
            )
        )

        # 2. Hair silhouette
        hair_layer.strokes.append(
            StrokeData(
                tool=ToolType.BRUSH,
                color=hair_col,
                size=6.5,
                points=_arc_points(head.x, head.y - ry * 0.08, rx * 1.06, ry * 1.02, 195, 345),
            )
        )

        # 3. Face expression (facing-aware)
        dir_sign = -1.0 if pose.facing == "left" else (0.0 if pose.facing == "front" else 1.0)
        eye_shift = rx * 0.24 * dir_sign
        eye_y = head.y - ry * 0.05
        if pose.facing == "front":
            for sx in (-1, 1):
                face_layer.strokes.append(
                    StrokeData(
                        tool=ToolType.PENCIL,
                        color=ink,
                        size=4.5,
                        points=_circle_points(head.x + sx * rx * 0.32, eye_y, 3.8, 4.8, 10),
                    )
                )
        else:
            face_layer.strokes.append(
                StrokeData(
                    tool=ToolType.PENCIL,
                    color=ink,
                    size=4.5,
                    points=_circle_points(head.x + eye_shift - rx * 0.14 * dir_sign, eye_y, 3.6, 4.6, 10),
                )
            )
            face_layer.strokes.append(
                StrokeData(
                    tool=ToolType.PENCIL,
                    color=ink,
                    size=4.5,
                    points=_circle_points(head.x + eye_shift + rx * 0.22 * dir_sign, eye_y, 3.6, 4.6, 10),
                )
            )

        mouth_x = head.x + eye_shift * 0.9
        mouth_y = head.y + ry * 0.35
        if pose.expression == "happy":
            m_pts = _arc_points(mouth_x, mouth_y - 4, rx * 0.32, ry * 0.22, 15, 165)
        elif pose.expression == "curious":
            m_pts = _circle_points(mouth_x, mouth_y, rx * 0.1, ry * 0.11, 12)
        elif pose.expression == "focused":
            m_pts = _line_points(mouth_x - rx * 0.16, mouth_y, mouth_x + rx * 0.16, mouth_y)
        else:
            m_pts = _arc_points(mouth_x, mouth_y - 1, rx * 0.2, ry * 0.08, 20, 160)
        face_layer.strokes.append(
            StrokeData(tool=ToolType.PENCIL, color=ink, size=3.4, points=m_pts)
        )

        # 4. Clothing (Shirt Torso + Shorts/Legs)
        torso_w = hr * 0.62 * pose.squash_x
        sh_cx, sh_cy = 0.5 * (sh_l.x + sh_r.x), 0.5 * (sh_l.y + sh_r.y)
        shirt_pts = [
            StrokePoint(x=sh_cx - torso_w, y=sh_cy),
            StrokePoint(x=sh_cx + torso_w, y=sh_cy),
            StrokePoint(x=hip.x + torso_w * 0.9, y=hip.y),
            StrokePoint(x=hip.x - torso_w * 0.9, y=hip.y),
            StrokePoint(x=sh_cx - torso_w, y=sh_cy),
        ]
        clothing_layer.strokes.append(
            StrokeData(tool=ToolType.BRUSH, color=shirt_col, size=5.5, points=shirt_pts)
        )

        # Legs (hip -> knee -> foot)
        for kn, ft in ((kn_l, ft_l), (kn_r, ft_r)):
            clothing_layer.strokes.append(
                StrokeData(
                    tool=ToolType.BRUSH,
                    color=pants_col,
                    size=6.0,
                    points=[
                        StrokePoint(x=hip.x, y=hip.y),
                        StrokePoint(x=kn.x, y=kn.y),
                        StrokePoint(x=ft.x, y=ft.y),
                    ],
                )
            )
            # Hand-drawn shoe stroke
            shoe_dir = -1.0 if pose.facing == "left" else 1.0
            outline_layer.strokes.append(
                StrokeData(
                    tool=ToolType.PENCIL,
                    color=ink,
                    size=4.5,
                    points=_line_points(ft.x - 4 * shoe_dir, ft.y, ft.x + 18 * shoe_dir, ft.y, steps=2),
                )
            )

        # 5. Arms (shoulder -> elbow -> hand)
        for sh, el, ha in ((sh_l, el_l, ha_l), (sh_r, el_r, ha_r)):
            outline_layer.strokes.append(
                StrokeData(
                    tool=ToolType.PENCIL,
                    color=ink,
                    size=4.5,
                    points=[
                        StrokePoint(x=sh.x, y=sh.y),
                        StrokePoint(x=el.x, y=el.y),
                        StrokePoint(x=ha.x, y=ha.y),
                    ],
                )
            )
            outline_layer.strokes.append(
                StrokeData(
                    tool=ToolType.PENCIL,
                    color=ink,
                    size=3.5,
                    points=_circle_points(ha.x, ha.y, 5.5, 5.5, 10),
                )
            )

        # 6. Tracked Interactive Objects (e.g., Red Ball)
        obj_positions: dict[str, list[float]] = {}
        for obj in tracked_objects or []:
            if pose.holding_object_id == obj.id:
                ox, oy = ha_r.x, ha_r.y - obj.radius * 0.25
            else:
                ox, oy = obj.x, obj.y
            obj_positions[obj.id] = [round(ox, 1), round(oy, 1)]
            # Concentric brush fill + outline for vibrant hand-drawn ball
            for r_scale, sz in ((1.0, 5.0), (0.65, 10.0), (0.3, 12.0)):
                objects_layer.strokes.append(
                    StrokeData(
                        tool=ToolType.BRUSH,
                        color=obj.color,
                        size=sz,
                        points=_circle_points(ox, oy, obj.radius * r_scale, obj.radius * r_scale, 18),
                    )
                )
            objects_layer.strokes.append(
                StrokeData(
                    tool=ToolType.PENCIL,
                    color=ink,
                    size=3.2,
                    points=_circle_points(ox, oy, obj.radius, obj.radius, 20),
                )
            )

        layers = [face_layer, hair_layer, clothing_layer, outline_layer, objects_layer]
        if background_layer is not None:
            layers.append(background_layer.model_copy(deep=True))

        meta = pose.to_metadata()
        meta["tracked_objects"] = obj_positions

        return DrawingData(
            scene_id=scene_id,
            name=frame_name,
            width=width,
            height=height,
            layers=layers,
            pose_metadata=meta,
            character_refs=[profile.id],
        )
