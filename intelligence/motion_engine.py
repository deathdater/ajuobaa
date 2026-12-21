"""Motion engine implementing traditional animation timing, easing, arcs, and pose in-betweening."""

from __future__ import annotations

import math

from animation.pose_engine import CharacterPose, Joint2D


def apply_easing(t: float, mode: str = "ease_in_out") -> float:
    """Map linear progress t in [0, 1] using traditional slow-in / slow-out curves."""
    t = max(0.0, min(1.0, t))
    if mode == "linear":
        return t
    if mode == "ease_in":
        return t * t * t
    if mode == "ease_out":
        inv = 1.0 - t
        return 1.0 - inv * inv * inv
    # Default: cubic slow-in / slow-out
    if t < 0.5:
        return 4.0 * t * t * t
    return 1.0 - pow(-2.0 * t + 2.0, 3) / 2.0


def interpolate_poses(
    pose_a: CharacterPose,
    pose_b: CharacterPose,
    t: float,
    easing: str = "ease_in_out",
    arc_lift: float = 0.0,
) -> CharacterPose:
    """Interpolate all 14 joints between pose_a and pose_b with easing and natural movement arcs."""
    e = apply_easing(t, mode=easing)
    arc = math.sin(math.pi * e) * arc_lift

    joints: dict[str, Joint2D] = {}
    for name, ja in pose_a.joints.items():
        jb = pose_b.joints.get(name, ja)
        jx = ja.x + (jb.x - ja.x) * e
        jy = ja.y + (jb.y - ja.y) * e
        # Apply subtle upward arc lift on extremities and head during motion
        if arc_lift != 0.0 and name in ("hand_l", "hand_r", "head", "torso"):
            jy -= arc
        elif arc_lift != 0.0 and name in ("foot_l", "foot_r") and abs(jb.x - ja.x) > 8.0:
            jy -= abs(arc) * 0.65
        joints[name] = Joint2D(x=jx, y=jy)

    # Subtle squash/stretch accent at midpoint of fast transitions
    squash_x = pose_a.squash_x + (pose_b.squash_x - pose_a.squash_x) * e
    squash_y = pose_a.squash_y + (pose_b.squash_y - pose_a.squash_y) * e

    return CharacterPose(
        pose_name=f"inbetween_{pose_a.pose_name}_to_{pose_b.pose_name}",
        character_id=pose_a.character_id,
        root_x=pose_a.root_x + (pose_b.root_x - pose_a.root_x) * e,
        ground_y=pose_a.ground_y + (pose_b.ground_y - pose_a.ground_y) * e,
        head_height=pose_a.head_height + (pose_b.head_height - pose_a.head_height) * e,
        body_height=pose_a.body_height + (pose_b.body_height - pose_a.body_height) * e,
        facing=pose_b.facing if e >= 0.5 else pose_a.facing,
        expression=pose_b.expression if e >= 0.6 else pose_a.expression,
        squash_x=max(0.7, min(1.35, squash_x)),
        squash_y=max(0.7, min(1.35, squash_y)),
        holding_object_id=(
            pose_b.holding_object_id
            if (pose_a.holding_object_id == pose_b.holding_object_id or e >= 0.5)
            else pose_a.holding_object_id
        ),
        joints=joints,
    )


def generate_inbetween_poses(
    pose_a: CharacterPose,
    pose_b: CharacterPose,
    inbetween_count: int,
    easing: str = "ease_in_out",
    arc_lift: float = 12.0,
) -> list[CharacterPose]:
    """Generate `inbetween_count` strictly intermediate poses between pose_a and pose_b."""
    if inbetween_count <= 0:
        return []
    result: list[CharacterPose] = []
    for step in range(1, inbetween_count + 1):
        t = step / (inbetween_count + 1)
        result.append(
            interpolate_poses(pose_a, pose_b, t=t, easing=easing, arc_lift=arc_lift)
        )
    return result
