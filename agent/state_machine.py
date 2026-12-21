"""Deterministic workflow state machine and mandatory approval gates."""

from __future__ import annotations

from core.exceptions import ApprovalError, WorkflowError
from core.logging import get_logger
from core.schemas import (
    ApprovalRecord,
    ApprovalStatus,
    WorkflowState,
    WorkflowTransition,
)

logger = get_logger("agent.state_machine")

# Allowed forward and revision transitions across the production lifecycle
ALLOWED_TRANSITIONS: dict[WorkflowState, set[WorkflowState]] = {
    WorkflowState.PROJECT_CREATED: {WorkflowState.STORY_INPUT},
    WorkflowState.STORY_INPUT: {WorkflowState.STORY_ANALYSIS},
    WorkflowState.STORY_ANALYSIS: {WorkflowState.STORY_APPROVAL, WorkflowState.STORY_INPUT},
    WorkflowState.STORY_APPROVAL: {WorkflowState.SCENE_BREAKDOWN, WorkflowState.STORY_INPUT},
    WorkflowState.SCENE_BREAKDOWN: {
        WorkflowState.STORYBOARD_GENERATION,
        WorkflowState.STORY_APPROVAL,
    },
    WorkflowState.STORYBOARD_GENERATION: {
        WorkflowState.STORYBOARD_APPROVAL,
        WorkflowState.SCENE_BREAKDOWN,
    },
    WorkflowState.STORYBOARD_APPROVAL: {
        WorkflowState.CHARACTER_DESIGN,
        WorkflowState.STORYBOARD_GENERATION,
    },
    WorkflowState.CHARACTER_DESIGN: {
        WorkflowState.CHARACTER_APPROVAL,
        WorkflowState.STORYBOARD_APPROVAL,
    },
    WorkflowState.CHARACTER_APPROVAL: {
        WorkflowState.BACKGROUND_DESIGN,
        WorkflowState.CHARACTER_DESIGN,
    },
    WorkflowState.BACKGROUND_DESIGN: {
        WorkflowState.BACKGROUND_APPROVAL,
        WorkflowState.CHARACTER_APPROVAL,
    },
    WorkflowState.BACKGROUND_APPROVAL: {
        WorkflowState.ANIMATION_PLANNING,
        WorkflowState.BACKGROUND_DESIGN,
    },
    WorkflowState.ANIMATION_PLANNING: {WorkflowState.KEYFRAME_GENERATION},
    WorkflowState.KEYFRAME_GENERATION: {
        WorkflowState.KEYFRAME_APPROVAL,
        WorkflowState.ANIMATION_PLANNING,
    },
    WorkflowState.KEYFRAME_APPROVAL: {
        WorkflowState.IN_BETWEEN_GENERATION,
        WorkflowState.KEYFRAME_GENERATION,
    },
    WorkflowState.IN_BETWEEN_GENERATION: {WorkflowState.FRAME_VALIDATION},
    WorkflowState.FRAME_VALIDATION: {
        WorkflowState.SCENE_PREVIEW,
        WorkflowState.IN_BETWEEN_GENERATION,
    },
    WorkflowState.SCENE_PREVIEW: {
        WorkflowState.SCENE_APPROVAL,
        WorkflowState.KEYFRAME_GENERATION,
    },
    WorkflowState.SCENE_APPROVAL: {
        WorkflowState.FINAL_RENDER,
        WorkflowState.SCENE_PREVIEW,
    },
    WorkflowState.FINAL_RENDER: {WorkflowState.PROJECT_COMPLETE, WorkflowState.SCENE_APPROVAL},
    WorkflowState.PROJECT_COMPLETE: {WorkflowState.STORY_INPUT},
}

MANDATORY_APPROVAL_STAGES = {
    "story",
    "storyboard",
    "character",
    "background",
    "keyframes",
    "scene_preview",
    "final_render",
}


class WorkflowStateMachine:
    """Enforces deterministic state transitions and approval gates for a project."""

    def __init__(
        self,
        project_id: str,
        initial_state: WorkflowState = WorkflowState.PROJECT_CREATED,
        transitions: list[WorkflowTransition] | None = None,
        approvals: list[ApprovalRecord] | None = None,
    ) -> None:
        self.project_id = project_id
        self.current_state = initial_state
        self.transitions: list[WorkflowTransition] = list(transitions or [])
        self.approvals: list[ApprovalRecord] = list(approvals or [])

    def is_stage_approved(self, stage: str) -> bool:
        matching = [a for a in self.approvals if a.stage == stage]
        return bool(matching) and matching[-1].status == ApprovalStatus.APPROVED

    def record_approval(
        self,
        stage: str,
        target_id: str,
        status: ApprovalStatus,
        notes: str = "",
    ) -> ApprovalRecord:
        record = ApprovalRecord(
            project_id=self.project_id,
            stage=stage,
            target_id=target_id,
            status=status,
            notes=notes,
        )
        self.approvals.append(record)
        logger.info(
            "Recorded %s for stage '%s' (target=%s)",
            status.value,
            stage,
            target_id,
            extra={"project_id": self.project_id, "status": status.value},
        )
        return record

    def transition(
        self,
        target_state: WorkflowState,
        input_summary: str = "",
        output_ref: str = "",
        validation_ok: bool = True,
        approval_status: ApprovalStatus = ApprovalStatus.PENDING,
        error_message: str = "",
    ) -> WorkflowTransition:
        if target_state == self.current_state:
            # Idempotent self-transition record
            rec = WorkflowTransition(
                project_id=self.project_id,
                previous_state=self.current_state,
                current_state=target_state,
                input_summary=input_summary,
                output_ref=output_ref,
                validation_ok=validation_ok,
                approval_status=approval_status,
                error_message=error_message,
            )
            self.transitions.append(rec)
            return rec

        allowed = ALLOWED_TRANSITIONS.get(self.current_state, set())
        if target_state not in allowed:
            raise WorkflowError(
                f"Invalid workflow transition: {self.current_state.value} -> {target_state.value}"
            )

        # Enforce mandatory approval gates before leaving approval states forward
        if (
            self.current_state == WorkflowState.STORY_APPROVAL
            and target_state == WorkflowState.SCENE_BREAKDOWN
            and not self.is_stage_approved("story")
        ):
            raise ApprovalError("Cannot proceed to scene breakdown before the story is approved.")

        if (
            self.current_state == WorkflowState.STORYBOARD_APPROVAL
            and target_state == WorkflowState.CHARACTER_DESIGN
            and not self.is_stage_approved("storyboard")
        ):
            raise ApprovalError(
                "Cannot proceed to character design before the storyboard is approved."
            )

        if (
            self.current_state == WorkflowState.CHARACTER_APPROVAL
            and target_state == WorkflowState.BACKGROUND_DESIGN
            and not self.is_stage_approved("character")
        ):
            raise ApprovalError(
                "Cannot proceed to background design before character design is approved."
            )

        rec = WorkflowTransition(
            project_id=self.project_id,
            previous_state=self.current_state,
            current_state=target_state,
            input_summary=input_summary,
            output_ref=output_ref,
            validation_ok=validation_ok,
            approval_status=approval_status,
            error_message=error_message,
        )
        self.current_state = target_state
        self.transitions.append(rec)
        logger.info(
            "Workflow transition: %s -> %s",
            rec.previous_state.value if rec.previous_state else "NONE",
            rec.current_state.value,
            extra={
                "project_id": self.project_id,
                "operation_id": rec.operation_id,
                "status": "ok" if validation_ok else "error",
            },
        )
        return rec
