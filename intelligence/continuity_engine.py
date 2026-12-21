"""Frame sequence continuity validation and selective regeneration diagnostics."""

from __future__ import annotations

import math

from pydantic import BaseModel, Field

from core.schemas import CharacterProfile, DrawingData
from intelligence.character_engine import CharacterConsistencyEngine


class FrameContinuityIssue(BaseModel):
    frame_index: int
    drawing_id: str
    severity: str = "error"
    message: str


class SequenceValidationReport(BaseModel):
    passed: bool
    total_frames: int
    failed_frame_indices: list[int] = Field(default_factory=list)
    issues: list[FrameContinuityIssue] = Field(default_factory=list)


class ContinuityEngine:
    """Validates character identity, motion smoothness, and object tracking across frames."""

    @staticmethod
    def validate_sequence(
        profile: CharacterProfile,
        drawings: list[DrawingData],
        max_joint_jump_px: float = 140.0,
        max_object_jump_px: float = 160.0,
    ) -> SequenceValidationReport:
        issues: list[FrameContinuityIssue] = []
        failed_set: set[int] = set()

        for idx, drw in enumerate(drawings):
            # 1. Per-frame character identity check (ignoring Background/Objects layers)
            char_only = drw.model_copy(
                update={
                    "layers": [
                        l
                        for l in drw.layers
                        if l.layer_type.value not in ("background", "objects")
                    ]
                }
            )
            cons = CharacterConsistencyEngine.validate_drawing(profile, char_only)
            if not cons.passed:
                failed_set.add(idx)
                for v in cons.violations:
                    issues.append(
                        FrameContinuityIssue(
                            frame_index=idx,
                            drawing_id=drw.id,
                            message=f"Character consistency: {v}",
                        )
                    )

            # 2. Adjacent-frame motion & object continuity check
            if idx > 0:
                prev = drawings[idx - 1]
                prev_joints = prev.pose_metadata.get("joints", {})
                curr_joints = drw.pose_metadata.get("joints", {})
                for j_name in ("head", "hip"):
                    if j_name in prev_joints and j_name in curr_joints:
                        px, py = prev_joints[j_name]
                        cx, cy = curr_joints[j_name]
                        dist = math.hypot(cx - px, cy - py)
                        if dist > max_joint_jump_px:
                            failed_set.add(idx)
                            issues.append(
                                FrameContinuityIssue(
                                    frame_index=idx,
                                    drawing_id=drw.id,
                                    message=(
                                        f"Motion discontinuity on '{j_name}': jumped {dist:.1f} px "
                                        f"(max {max_joint_jump_px:.0f} px)."
                                    ),
                                )
                            )

                prev_objs = prev.pose_metadata.get("tracked_objects", {})
                curr_objs = drw.pose_metadata.get("tracked_objects", {})
                for obj_id, (px, py) in prev_objs.items():
                    if obj_id in curr_objs:
                        cx, cy = curr_objs[obj_id]
                        dist = math.hypot(cx - px, cy - py)
                        if dist > max_object_jump_px:
                            failed_set.add(idx)
                            issues.append(
                                FrameContinuityIssue(
                                    frame_index=idx,
                                    drawing_id=drw.id,
                                    message=(
                                        f"Object '{obj_id}' jumped {dist:.1f} px between frames "
                                        f"{idx} and {idx + 1}."
                                    ),
                                )
                            )

        return SequenceValidationReport(
            passed=len(failed_set) == 0,
            total_frames=len(drawings),
            failed_frame_indices=sorted(failed_set),
            issues=issues,
        )
