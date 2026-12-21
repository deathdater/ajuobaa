"""Character design engine: editable reference sheets, poses, expressions, and consistency checks."""

from __future__ import annotations

import math

from core.constants import DEFAULT_CANVAS_HEIGHT, DEFAULT_CANVAS_WIDTH
from core.schemas import (
    CharacterPalette,
    CharacterProfile,
    CharacterProportions,
    CharacterReferenceSheet,
    CharacterSummary,
    ConsistencyReport,
    DrawingData,
    LayerData,
    LayerType,
    StrokeData,
    StrokePoint,
    ToolType,
)

TURNAROUND_VIEWS = ("front", "three_quarter", "side", "back")
EXPRESSION_VARIANTS = ("neutral", "happy", "sad", "angry", "surprised")
POSE_VARIANTS = ("standing", "walking", "bending", "sitting", "running", "interaction")


def _circle_points(cx: float, cy: float, rx: float, ry: float, segments: int = 24) -> list[StrokePoint]:
    pts: list[StrokePoint] = []
    for i in range(segments + 1):
        angle = (2.0 * math.pi * i) / segments
        pts.append(
            StrokePoint(
                x=cx + rx * math.cos(angle),
                y=cy + ry * math.sin(angle),
                pressure=0.85,
            )
        )
    return pts


def _arc_points(
    cx: float,
    cy: float,
    rx: float,
    ry: float,
    start_deg: float,
    end_deg: float,
    segments: int = 14,
) -> list[StrokePoint]:
    pts: list[StrokePoint] = []
    for i in range(segments + 1):
        deg = start_deg + (end_deg - start_deg) * (i / segments)
        rad = math.radians(deg)
        pts.append(
            StrokePoint(
                x=cx + rx * math.cos(rad),
                y=cy + ry * math.sin(rad),
                pressure=0.85,
            )
        )
    return pts


def _line_points(x1: float, y1: float, x2: float, y2: float, steps: int = 4) -> list[StrokePoint]:
    return [
        StrokePoint(
            x=x1 + (x2 - x1) * (i / steps),
            y=y1 + (y2 - y1) * (i / steps),
            pressure=0.9,
        )
        for i in range(steps + 1)
    ]


class CharacterEngine:
    """Creates persistent CharacterProfiles and editable hand-drawn reference sheets."""

    @staticmethod
    def create_profile_from_summary(summary: CharacterSummary) -> CharacterProfile:
        age = (summary.age_category or "child").lower()
        if age in ("child", "kid", "young"):
            props = CharacterProportions(
                head_to_body_ratio=4.5,
                shoulder_width_ratio=1.25,
                arm_length_ratio=1.6,
                leg_length_ratio=1.9,
            )
        elif age in ("teen", "adolescent"):
            props = CharacterProportions(
                head_to_body_ratio=6.0,
                shoulder_width_ratio=1.45,
                arm_length_ratio=2.1,
                leg_length_ratio=2.6,
            )
        else:
            props = CharacterProportions(
                head_to_body_ratio=7.0,
                shoulder_width_ratio=1.6,
                arm_length_ratio=2.4,
                leg_length_ratio=3.0,
            )

        return CharacterProfile(
            name=summary.name,
            age_category=summary.age_category or "child",
            proportions=props,
            hair=summary.appearance or "short messy hair",
            clothing=summary.clothing or "casual t-shirt and shorts",
            personality=summary.personality or "curious",
            emotional_characteristics=summary.emotional_arc or "expressive",
            palette=CharacterPalette(),
        )

    @classmethod
    def generate_turnaround_drawing(
        cls,
        profile: CharacterProfile,
        view: str = "front",
        width: int = DEFAULT_CANVAS_WIDTH,
        height: int = DEFAULT_CANVAS_HEIGHT,
    ) -> DrawingData:
        """Generate an editable hand-drawn turnaround reference drawing obeying profile proportions."""
        cx = width * 0.5
        total_h = height * 0.72
        head_h = total_h / profile.proportions.head_to_body_ratio
        head_r = head_h * 0.5
        top_y = height * 0.14
        head_cy = top_y + head_r

        neck_y = head_cy + head_r
        shoulder_y = neck_y + head_r * 0.28
        hip_y = shoulder_y + head_h * 1.45
        foot_y = top_y + total_h

        shoulder_half = head_r * profile.proportions.shoulder_width_ratio
        if view == "side":
            shoulder_half *= 0.45
        elif view == "three_quarter":
            shoulder_half *= 0.8

        ink = profile.palette.ink_color
        hair_col = profile.palette.hair_color
        cloth_col = profile.palette.primary_clothing_color
        pants_col = profile.palette.secondary_clothing_color

        construction = LayerData(name="Construction", layer_type=LayerType.CONSTRUCTION, opacity=0.35)
        outline = LayerData(name="Character Outline", layer_type=LayerType.OUTLINE)
        face = LayerData(name="Face", layer_type=LayerType.FACE)
        hair = LayerData(name="Hair", layer_type=LayerType.HAIR)
        clothing = LayerData(name="Clothing", layer_type=LayerType.CLOTHING)

        # Proportion guide lines on construction layer
        for i in range(int(round(profile.proportions.head_to_body_ratio)) + 1):
            gy = top_y + i * head_h
            construction.strokes.append(
                StrokeData(
                    tool=ToolType.PENCIL,
                    color="#3B82F6",
                    size=1.5,
                    opacity=0.6,
                    points=_line_points(cx - head_r * 3.0, gy, cx + head_r * 3.0, gy, steps=2),
                )
            )

        # Head outline
        rx = head_r * (0.85 if view == "side" else 0.95)
        outline.strokes.append(
            StrokeData(tool=ToolType.PENCIL, color=ink, size=4.0, points=_circle_points(cx, head_cy, rx, head_r))
        )

        # Neck & Torso
        outline.strokes.append(
            StrokeData(tool=ToolType.PENCIL, color=ink, size=3.5, points=_line_points(cx, neck_y, cx, shoulder_y))
        )
        torso_pts = [
            StrokePoint(x=cx - shoulder_half, y=shoulder_y),
            StrokePoint(x=cx + shoulder_half, y=shoulder_y),
            StrokePoint(x=cx + shoulder_half * 0.85, y=hip_y),
            StrokePoint(x=cx - shoulder_half * 0.85, y=hip_y),
            StrokePoint(x=cx - shoulder_half, y=shoulder_y),
        ]
        clothing.strokes.append(
            StrokeData(tool=ToolType.BRUSH, color=cloth_col, size=5.0, points=torso_pts)
        )

        # Arms
        arm_len = head_h * profile.proportions.arm_length_ratio * 0.72
        if view == "side":
            outline.strokes.append(
                StrokeData(
                    tool=ToolType.PENCIL,
                    color=ink,
                    size=4.0,
                    points=_line_points(cx, shoulder_y + 4, cx + head_r * 0.25, shoulder_y + arm_len),
                )
            )
        else:
            outline.strokes.append(
                StrokeData(
                    tool=ToolType.PENCIL,
                    color=ink,
                    size=4.0,
                    points=_line_points(cx - shoulder_half, shoulder_y + 4, cx - shoulder_half - head_r * 0.35, shoulder_y + arm_len),
                )
            )
            outline.strokes.append(
                StrokeData(
                    tool=ToolType.PENCIL,
                    color=ink,
                    size=4.0,
                    points=_line_points(cx + shoulder_half, shoulder_y + 4, cx + shoulder_half + head_r * 0.35, shoulder_y + arm_len),
                )
            )

        # Legs
        leg_offset = shoulder_half * 0.45 if view != "side" else 4.0
        clothing.strokes.append(
            StrokeData(
                tool=ToolType.BRUSH,
                color=pants_col,
                size=5.0,
                points=_line_points(cx - leg_offset, hip_y, cx - leg_offset, foot_y),
            )
        )
        if view != "side":
            clothing.strokes.append(
                StrokeData(
                    tool=ToolType.BRUSH,
                    color=pants_col,
                    size=5.0,
                    points=_line_points(cx + leg_offset, hip_y, cx + leg_offset, foot_y),
                )
            )

        # Hair silhouette
        hair.strokes.append(
            StrokeData(
                tool=ToolType.BRUSH,
                color=hair_col,
                size=6.0,
                points=_arc_points(cx, head_cy - head_r * 0.1, rx * 1.05, head_r * 1.02, 195, 345),
            )
        )

        # Face features (omitted on back view)
        if view != "back":
            eye_y = head_cy + (profile.proportions.eye_height_ratio - 0.5) * head_h * 0.3
            shift = rx * 0.35 if view == "side" else (rx * 0.18 if view == "three_quarter" else 0.0)
            if view == "side":
                face.strokes.append(
                    StrokeData(tool=ToolType.PENCIL, color=ink, size=4.5, points=_circle_points(cx + shift, eye_y, 3.5, 4.5, 10))
                )
            else:
                face.strokes.append(
                    StrokeData(tool=ToolType.PENCIL, color=ink, size=4.5, points=_circle_points(cx - rx * 0.32 + shift, eye_y, 3.5, 4.5, 10))
                )
                face.strokes.append(
                    StrokeData(tool=ToolType.PENCIL, color=ink, size=4.5, points=_circle_points(cx + rx * 0.32 + shift, eye_y, 3.5, 4.5, 10))
                )
            # Neutral gentle mouth
            face.strokes.append(
                StrokeData(
                    tool=ToolType.PENCIL,
                    color=ink,
                    size=3.0,
                    points=_arc_points(cx + shift * 0.8, head_cy + head_r * 0.32, head_r * 0.25, head_r * 0.1, 20, 160),
                )
            )

        pose_meta = {
            "character_id": profile.id,
            "view": view,
            "head_height": round(head_h, 2),
            "body_height": round(total_h, 2),
            "head_to_body_ratio": round(total_h / head_h, 3),
            "joints": {
                "head": [round(cx, 1), round(head_cy, 1)],
                "neck": [round(cx, 1), round(neck_y, 1)],
                "hip": [round(cx, 1), round(hip_y, 1)],
                "foot_left": [round(cx - leg_offset, 1), round(foot_y, 1)],
                "foot_right": [round(cx + leg_offset, 1), round(foot_y, 1)],
            },
        }

        return DrawingData(
            scene_id="character_sheets",
            name=f"{profile.name} — {view.replace('_', ' ').title()} View",
            width=width,
            height=height,
            layers=[face, hair, clothing, outline, construction],
            pose_metadata=pose_meta,
            character_refs=[profile.id],
        )

    @classmethod
    def generate_expression_drawing(
        cls,
        profile: CharacterProfile,
        expression: str = "neutral",
        width: int = DEFAULT_CANVAS_WIDTH,
        height: int = DEFAULT_CANVAS_HEIGHT,
    ) -> DrawingData:
        """Generate an editable close-up facial expression reference sheet."""
        cx, cy = width * 0.5, height * 0.5
        r = min(width, height) * 0.26
        ink = profile.palette.ink_color
        hair_col = profile.palette.hair_color

        outline = LayerData(name="Head Outline", layer_type=LayerType.OUTLINE)
        face = LayerData(name="Face", layer_type=LayerType.FACE)
        hair = LayerData(name="Hair", layer_type=LayerType.HAIR)

        outline.strokes.append(
            StrokeData(tool=ToolType.PENCIL, color=ink, size=5.0, points=_circle_points(cx, cy, r * 0.92, r))
        )
        hair.strokes.append(
            StrokeData(
                tool=ToolType.BRUSH,
                color=hair_col,
                size=8.0,
                points=_arc_points(cx, cy - r * 0.08, r * 0.98, r * 1.0, 190, 350),
            )
        )

        eye_y = cy - r * 0.08
        eye_dx = r * 0.34
        eye_ry = 14.0 if expression == "surprised" else 10.0

        # Eyes
        for sx in (-1, 1):
            face.strokes.append(
                StrokeData(
                    tool=ToolType.PENCIL,
                    color=ink,
                    size=5.0,
                    points=_circle_points(cx + sx * eye_dx, eye_y, 10.0, eye_ry, 14),
                )
            )

        # Eyebrows
        brow_y = eye_y - r * 0.22
        for sx in (-1, 1):
            bx1 = cx + sx * (eye_dx - r * 0.14)
            bx2 = cx + sx * (eye_dx + r * 0.14)
            if expression == "angry":
                by1, by2 = brow_y + 10, brow_y - 8
            elif expression == "sad":
                by1, by2 = brow_y - 8, brow_y + 10
            elif expression == "surprised":
                by1, by2 = brow_y - 14, brow_y - 14
            else:
                by1, by2 = brow_y, brow_y
            face.strokes.append(
                StrokeData(tool=ToolType.PENCIL, color=ink, size=4.5, points=_line_points(bx1, by1, bx2, by2))
            )

        # Mouth
        mouth_y = cy + r * 0.36
        if expression == "happy":
            m_pts = _arc_points(cx, mouth_y - 10, r * 0.34, r * 0.22, 15, 165)
        elif expression == "sad":
            m_pts = _arc_points(cx, mouth_y + 22, r * 0.28, r * 0.16, 200, 340)
        elif expression == "angry":
            m_pts = _line_points(cx - r * 0.26, mouth_y + 6, cx + r * 0.26, mouth_y - 4)
        elif expression == "surprised":
            m_pts = _circle_points(cx, mouth_y + 4, r * 0.14, r * 0.18, 16)
        else:
            m_pts = _line_points(cx - r * 0.24, mouth_y, cx + r * 0.24, mouth_y)

        face.strokes.append(StrokeData(tool=ToolType.PENCIL, color=ink, size=4.5, points=m_pts))

        return DrawingData(
            scene_id="character_sheets",
            name=f"{profile.name} — {expression.title()} Expression",
            width=width,
            height=height,
            layers=[face, hair, outline],
            pose_metadata={"character_id": profile.id, "expression": expression},
            character_refs=[profile.id],
        )

    @classmethod
    def generate_pose_drawing(
        cls,
        profile: CharacterProfile,
        pose_name: str = "standing",
        width: int = DEFAULT_CANVAS_WIDTH,
        height: int = DEFAULT_CANVAS_HEIGHT,
    ) -> DrawingData:
        """Generate an editable full-body pose reference drawing with skeleton joint metadata."""
        cx = width * 0.5
        total_h = height * 0.7
        head_h = total_h / profile.proportions.head_to_body_ratio
        head_r = head_h * 0.5
        ground_y = height * 0.85

        # Pose offsets (normalized to head_h)
        lean_x = 0.0
        crouch_y = 0.0
        leg_stride = 0.25
        arm_reach_x = 0.4
        arm_reach_y = 0.85

        if pose_name == "walking":
            lean_x = head_h * 0.15
            leg_stride = 0.65
            arm_reach_x = 0.65
            arm_reach_y = 0.7
        elif pose_name == "running":
            lean_x = head_h * 0.35
            crouch_y = head_h * 0.2
            leg_stride = 1.05
            arm_reach_x = 0.9
            arm_reach_y = 0.45
        elif pose_name == "bending":
            lean_x = head_h * 0.75
            crouch_y = head_h * 0.85
            leg_stride = 0.35
            arm_reach_x = 0.85
            arm_reach_y = 1.45
        elif pose_name == "sitting":
            crouch_y = head_h * 0.9
            leg_stride = 0.7
            arm_reach_x = 0.45
            arm_reach_y = 0.6
        elif pose_name == "interaction":
            lean_x = head_h * 0.25
            arm_reach_x = 1.05
            arm_reach_y = 0.35

        hip_y = ground_y - head_h * (profile.proportions.leg_length_ratio * 0.82) + crouch_y * 0.5
        shoulder_y = hip_y - head_h * 1.35 + crouch_y * 0.35
        head_cy = shoulder_y - head_r * 1.25
        head_cx = cx + lean_x
        shoulder_cx = cx + lean_x * 0.65

        ink = profile.palette.ink_color
        cloth_col = profile.palette.primary_clothing_color
        pants_col = profile.palette.secondary_clothing_color

        outline = LayerData(name="Character Outline", layer_type=LayerType.OUTLINE)
        clothing = LayerData(name="Clothing", layer_type=LayerType.CLOTHING)

        # Head
        outline.strokes.append(
            StrokeData(tool=ToolType.PENCIL, color=ink, size=4.0, points=_circle_points(head_cx, head_cy, head_r * 0.95, head_r))
        )
        # Torso spine
        clothing.strokes.append(
            StrokeData(tool=ToolType.BRUSH, color=cloth_col, size=10.0, points=_line_points(shoulder_cx, shoulder_y, cx, hip_y))
        )
        # Arms
        l_hand = (shoulder_cx - head_h * arm_reach_x * 0.5, shoulder_y + head_h * arm_reach_y)
        r_hand = (shoulder_cx + head_h * arm_reach_x, shoulder_y + head_h * arm_reach_y)
        outline.strokes.append(
            StrokeData(tool=ToolType.PENCIL, color=ink, size=4.5, points=_line_points(shoulder_cx, shoulder_y, l_hand[0], l_hand[1]))
        )
        outline.strokes.append(
            StrokeData(tool=ToolType.PENCIL, color=ink, size=4.5, points=_line_points(shoulder_cx, shoulder_y, r_hand[0], r_hand[1]))
        )
        # Legs
        l_foot = (cx - head_h * leg_stride, ground_y)
        r_foot = (cx + head_h * leg_stride, ground_y)
        clothing.strokes.append(
            StrokeData(tool=ToolType.BRUSH, color=pants_col, size=6.0, points=_line_points(cx, hip_y, l_foot[0], l_foot[1]))
        )
        clothing.strokes.append(
            StrokeData(tool=ToolType.BRUSH, color=pants_col, size=6.0, points=_line_points(cx, hip_y, r_foot[0], r_foot[1]))
        )

        pose_meta = {
            "character_id": profile.id,
            "pose": pose_name,
            "head_height": round(head_h, 2),
            "body_height": round(total_h, 2),
            "head_to_body_ratio": round(total_h / head_h, 3),
            "joints": {
                "head": [round(head_cx, 1), round(head_cy, 1)],
                "shoulder": [round(shoulder_cx, 1), round(shoulder_y, 1)],
                "hip": [round(cx, 1), round(hip_y, 1)],
                "hand_left": [round(l_hand[0], 1), round(l_hand[1], 1)],
                "hand_right": [round(r_hand[0], 1), round(r_hand[1], 1)],
                "foot_left": [round(l_foot[0], 1), round(l_foot[1], 1)],
                "foot_right": [round(r_foot[0], 1), round(r_foot[1], 1)],
            },
        }

        return DrawingData(
            scene_id="character_sheets",
            name=f"{profile.name} — {pose_name.title()} Pose",
            width=width,
            height=height,
            layers=[clothing, outline],
            pose_metadata=pose_meta,
            character_refs=[profile.id],
        )

    @classmethod
    def generate_standard_sheets(
        cls,
        profile: CharacterProfile,
        width: int = DEFAULT_CANVAS_WIDTH,
        height: int = DEFAULT_CANVAS_HEIGHT,
    ) -> list[tuple[CharacterReferenceSheet, DrawingData]]:
        """Generate a complete starter set of turnaround, expression, and pose sheets."""
        results: list[tuple[CharacterReferenceSheet, DrawingData]] = []

        for view in TURNAROUND_VIEWS:
            d = cls.generate_turnaround_drawing(profile, view=view, width=width, height=height)
            ref = CharacterReferenceSheet(
                character_id=profile.id,
                sheet_type="turnaround",
                variant=view,
                drawing_id=d.id,
            )
            results.append((ref, d))

        for expr in EXPRESSION_VARIANTS:
            d = cls.generate_expression_drawing(profile, expression=expr, width=width, height=height)
            ref = CharacterReferenceSheet(
                character_id=profile.id,
                sheet_type="expression",
                variant=expr,
                drawing_id=d.id,
            )
            results.append((ref, d))

        for pose in POSE_VARIANTS:
            d = cls.generate_pose_drawing(profile, pose_name=pose, width=width, height=height)
            ref = CharacterReferenceSheet(
                character_id=profile.id,
                sheet_type="pose",
                variant=pose,
                drawing_id=d.id,
            )
            results.append((ref, d))

        return results


class CharacterConsistencyEngine:
    """Compares drawings against a CharacterProfile's identity constraints."""

    @staticmethod
    def validate_drawing(
        profile: CharacterProfile,
        drawing: DrawingData,
        ratio_tolerance: float = 0.2,
    ) -> ConsistencyReport:
        violations: list[str] = []
        requires_new = False

        # 1. Character reference linkage
        if profile.id not in drawing.character_refs:
            violations.append(f"Drawing does not reference character '{profile.id}'.")

        # 2. Proportion constraint check (when pose metadata is present)
        actual_ratio = drawing.pose_metadata.get("head_to_body_ratio")
        if actual_ratio is not None:
            expected = profile.proportions.head_to_body_ratio
            rel_err = abs(float(actual_ratio) - expected) / max(0.1, expected)
            if rel_err > ratio_tolerance:
                violations.append(
                    f"Head-to-body ratio {actual_ratio:.2f} deviates from profile {expected:.2f} "
                    f"by {rel_err * 100:.1f}% (max {ratio_tolerance * 100:.0f}%)."
                )
                requires_new = True

        # 3. Palette adherence check (excluding construction layer & eraser strokes)
        allowed_colors = profile.palette.all_colors()
        off_palette: set[str] = set()
        for layer in drawing.layers:
            if not layer.visible or layer.layer_type in (LayerType.CONSTRUCTION, LayerType.SKETCH):
                continue
            for stroke in layer.strokes:
                if not stroke.visible or stroke.tool == ToolType.ERASER:
                    continue
                col = stroke.color.upper()
                if col not in allowed_colors:
                    off_palette.add(col)

        if off_palette:
            violations.append(
                f"Off-palette stroke colors detected: {', '.join(sorted(off_palette))}"
            )

        # 4. Non-empty drawing check
        total_strokes = sum(len(l.strokes) for l in drawing.layers if l.visible)
        if total_strokes == 0:
            violations.append("Drawing has no visible strokes.")
            requires_new = True

        score = max(0.0, round(1.0 - 0.3 * len(violations), 2))
        return ConsistencyReport(
            character_id=profile.id,
            drawing_id=drawing.id,
            passed=len(violations) == 0,
            score=score,
            violations=violations,
            requires_new_drawing=requires_new,
        )
