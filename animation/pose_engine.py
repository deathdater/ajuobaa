"""Geometric 2D pose representation for traditional character animation planning."""

from __future__ import annotations

from pydantic import BaseModel, Field

from core.schemas import CharacterProfile


class Joint2D(BaseModel):
    x: float
    y: float


class CharacterPose(BaseModel):
    """Structured 14-joint 2D character pose used as a hand-drawn construction guide."""

    pose_name: str = "standing"
    character_id: str
    root_x: float
    ground_y: float
    head_height: float
    body_height: float
    facing: str = "right"  # "right", "left", "front"
    expression: str = "neutral"  # "neutral", "curious", "focused", "happy"
    squash_x: float = Field(default=1.0, ge=0.7, le=1.35)
    squash_y: float = Field(default=1.0, ge=0.7, le=1.35)
    holding_object_id: str | None = None
    joints: dict[str, Joint2D] = Field(default_factory=dict)

    def to_metadata(self) -> dict:
        return {
            "character_id": self.character_id,
            "pose": self.pose_name,
            "facing": self.facing,
            "expression": self.expression,
            "root_x": round(self.root_x, 2),
            "ground_y": round(self.ground_y, 2),
            "head_height": round(self.head_height, 2),
            "body_height": round(self.body_height, 2),
            "head_to_body_ratio": round(self.body_height / max(1.0, self.head_height), 3),
            "squash_x": round(self.squash_x, 3),
            "squash_y": round(self.squash_y, 3),
            "holding_object_id": self.holding_object_id,
            "joints": {k: [round(v.x, 1), round(v.y, 1)] for k, v in self.joints.items()},
        }


class PoseEngine:
    """Constructs proportion-accurate 14-joint poses for a CharacterProfile."""

    @staticmethod
    def build_pose(
        profile: CharacterProfile,
        pose_name: str,
        root_x: float,
        ground_y: float,
        body_height: float = 340.0,
        facing: str = "right",
        expression: str = "neutral",
        holding_object_id: str | None = None,
    ) -> CharacterPose:
        h = body_height / profile.proportions.head_to_body_ratio
        dir_sign = -1.0 if facing == "left" else 1.0

        # Base proportions in head units
        leg_h = h * 2.05
        torso_h = h * 1.45
        arm_u = h * 0.78
        arm_f = h * 0.72

        # Pose-specific offsets
        hip_dx, hip_dy = 0.0, 0.0
        torso_lean_x = 0.0
        torso_drop_y = 0.0
        squash_x, squash_y = 1.0, 1.0

        # Limb targets relative to hip/shoulder
        l_foot_dx, l_foot_dy = -0.22 * h, 0.0
        r_foot_dx, r_foot_dy = 0.22 * h, 0.0
        l_knee_bend = 0.12 * h * dir_sign
        r_knee_bend = 0.12 * h * dir_sign

        l_hand_dx, l_hand_dy = -0.35 * h * dir_sign, 1.25 * h
        r_hand_dx, r_hand_dy = 0.35 * h * dir_sign, 1.25 * h

        if pose_name == "walking_contact_a":
            torso_lean_x = 0.18 * h * dir_sign
            l_foot_dx, l_foot_dy = -0.58 * h * dir_sign, 0.0
            r_foot_dx, r_foot_dy = 0.58 * h * dir_sign, -0.06 * h
            l_hand_dx, l_hand_dy = 0.52 * h * dir_sign, 1.05 * h
            r_hand_dx, r_hand_dy = -0.45 * h * dir_sign, 1.1 * h
        elif pose_name == "walking_passing":
            hip_dy = -0.1 * h
            torso_lean_x = 0.14 * h * dir_sign
            l_foot_dx, l_foot_dy = -0.05 * h * dir_sign, 0.0
            r_foot_dx, r_foot_dy = 0.15 * h * dir_sign, -0.32 * h
            l_hand_dx, l_hand_dy = 0.1 * h * dir_sign, 1.22 * h
            r_hand_dx, r_hand_dy = -0.1 * h * dir_sign, 1.22 * h
        elif pose_name == "walking_contact_b":
            torso_lean_x = 0.18 * h * dir_sign
            l_foot_dx, l_foot_dy = 0.55 * h * dir_sign, -0.05 * h
            r_foot_dx, r_foot_dy = -0.55 * h * dir_sign, 0.0
            l_hand_dx, l_hand_dy = -0.45 * h * dir_sign, 1.1 * h
            r_hand_dx, r_hand_dy = 0.52 * h * dir_sign, 1.05 * h
        elif pose_name == "anticipation_notice":
            torso_lean_x = -0.1 * h * dir_sign
            hip_dy = 0.08 * h
            squash_x, squash_y = 1.04, 0.96
            l_hand_dx, l_hand_dy = -0.35 * h * dir_sign, 1.05 * h
            r_hand_dx, r_hand_dy = 0.45 * h * dir_sign, 0.95 * h
        elif pose_name == "bending_reach":
            hip_dx = -0.2 * h * dir_sign
            hip_dy = 0.55 * h
            torso_lean_x = 0.95 * h * dir_sign
            torso_drop_y = 0.72 * h
            squash_x, squash_y = 1.06, 0.94
            l_foot_dx, l_foot_dy = -0.32 * h * dir_sign, 0.0
            r_foot_dx, r_foot_dy = 0.28 * h * dir_sign, 0.0
            l_knee_bend = 0.35 * h * dir_sign
            r_knee_bend = 0.38 * h * dir_sign
            l_hand_dx, l_hand_dy = 0.25 * h * dir_sign, 1.35 * h
            r_hand_dx, r_hand_dy = 0.75 * h * dir_sign, 1.55 * h
        elif pose_name == "pickup_contact":
            hip_dx = -0.22 * h * dir_sign
            hip_dy = 0.68 * h
            torso_lean_x = 1.05 * h * dir_sign
            torso_drop_y = 0.85 * h
            squash_x, squash_y = 1.07, 0.93
            l_foot_dx, l_foot_dy = -0.35 * h * dir_sign, 0.0
            r_foot_dx, r_foot_dy = 0.25 * h * dir_sign, 0.0
            l_knee_bend = 0.42 * h * dir_sign
            r_knee_bend = 0.45 * h * dir_sign
            l_hand_dx, l_hand_dy = 0.55 * h * dir_sign, 1.58 * h
            r_hand_dx, r_hand_dy = 0.78 * h * dir_sign, 1.62 * h
        elif pose_name == "standing_holding":
            squash_x, squash_y = 0.97, 1.03
            l_hand_dx, l_hand_dy = 0.32 * h * dir_sign, 0.82 * h
            r_hand_dx, r_hand_dy = 0.58 * h * dir_sign, 0.78 * h
        elif pose_name == "smiling_celebrate":
            hip_dy = -0.04 * h
            squash_x, squash_y = 0.98, 1.02
            l_hand_dx, l_hand_dy = 0.28 * h * dir_sign, 0.52 * h
            r_hand_dx, r_hand_dy = 0.55 * h * dir_sign, 0.46 * h

        hip_x = root_x + hip_dx
        hip_y = ground_y - leg_h + hip_dy

        shoulder_x = hip_x + torso_lean_x
        shoulder_y = hip_y - torso_h + torso_drop_y

        torso_x = 0.5 * (hip_x + shoulder_x)
        torso_y = 0.5 * (hip_y + shoulder_y)

        neck_x = shoulder_x + torso_lean_x * 0.1
        neck_y = shoulder_y - 0.18 * h

        head_x = neck_x + torso_lean_x * 0.12
        head_y = neck_y - 0.52 * h

        sh_spread = 0.36 * h if facing == "front" else 0.16 * h
        sh_l = Joint2D(x=shoulder_x - sh_spread, y=shoulder_y)
        sh_r = Joint2D(x=shoulder_x + sh_spread, y=shoulder_y)

        hand_l = Joint2D(x=sh_l.x + l_hand_dx, y=min(ground_y - 6.0, sh_l.y + l_hand_dy))
        hand_r = Joint2D(x=sh_r.x + r_hand_dx, y=min(ground_y - 6.0, sh_r.y + r_hand_dy))

        elbow_l = Joint2D(
            x=0.5 * (sh_l.x + hand_l.x) - 0.12 * h * dir_sign,
            y=0.5 * (sh_l.y + hand_l.y) + 0.08 * h,
        )
        elbow_r = Joint2D(
            x=0.5 * (sh_r.x + hand_r.x) - 0.1 * h * dir_sign,
            y=0.5 * (sh_r.y + hand_r.y) + 0.08 * h,
        )

        foot_l = Joint2D(x=root_x + l_foot_dx, y=ground_y + l_foot_dy)
        foot_r = Joint2D(x=root_x + r_foot_dx, y=ground_y + r_foot_dy)

        knee_l = Joint2D(
            x=0.5 * (hip_x + foot_l.x) + l_knee_bend,
            y=0.5 * (hip_y + foot_l.y),
        )
        knee_r = Joint2D(
            x=0.5 * (hip_x + foot_r.x) + r_knee_bend,
            y=0.5 * (hip_y + foot_r.y),
        )

        # Keep limb metadata sane
        _ = (arm_u, arm_f)

        return CharacterPose(
            pose_name=pose_name,
            character_id=profile.id,
            root_x=root_x,
            ground_y=ground_y,
            head_height=h,
            body_height=body_height,
            facing=facing,
            expression=expression,
            squash_x=squash_x,
            squash_y=squash_y,
            holding_object_id=holding_object_id,
            joints={
                "head": Joint2D(x=head_x, y=head_y),
                "neck": Joint2D(x=neck_x, y=neck_y),
                "torso": Joint2D(x=torso_x, y=torso_y),
                "shoulder_l": sh_l,
                "elbow_l": elbow_l,
                "hand_l": hand_l,
                "shoulder_r": sh_r,
                "elbow_r": elbow_r,
                "hand_r": hand_r,
                "hip": Joint2D(x=hip_x, y=hip_y),
                "knee_l": knee_l,
                "foot_l": foot_l,
                "knee_r": knee_r,
                "foot_r": foot_r,
            },
        )
