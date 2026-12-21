"""Deterministic error analysis subsystem grouping failures and generating improvement reports."""

from __future__ import annotations

import json
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from core.constants import APP_VERSION
from core.errors import ERROR_CATALOG, ErrorCode, get_error_descriptor


@dataclass(frozen=True)
class ResolutionRecord:
    """Structured engineering/diagnostic resolution entry with explicit root-cause confidence."""

    problem: str
    error_code: str
    frequency: int
    is_recurring: bool
    affected_versions: tuple[str, ...]
    affected_modules: tuple[str, ...]
    root_cause_confidence: str  # "confirmed", "probable", "unverified_hypothesis"
    suspected_cause: str
    evidence: tuple[str, ...]
    recommended_correction: str
    risk_of_correction: str
    verification_steps: str
    doc_topic: str
    resolution_status: str = "open"


class ErrorAnalysisEngine:
    """Collects structured JSONL diagnostic events and groups recurring failure patterns."""

    @staticmethod
    def load_jsonl_events(log_path: Path, max_records: int = 1000) -> list[dict[str, Any]]:
        if not log_path.exists():
            return []
        events: list[dict[str, Any]] = []
        try:
            lines = log_path.read_text(encoding="utf-8", errors="replace").splitlines()
            for line in lines[-max_records:]:
                line = line.strip()
                if not line:
                    continue
                try:
                    events.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
        except OSError:
            return []
        return events

    @classmethod
    def analyze_events(cls, events: list[dict[str, Any]]) -> list[ResolutionRecord]:
        """Deterministically group warning/error events by error_code and classify evidence."""
        grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for ev in events:
            lvl = str(ev.get("level", "INFO")).upper()
            code = ev.get("error_code")
            if lvl in ("WARNING", "ERROR", "CRITICAL") or code:
                key = str(code or "VALIDATION_FAILED")
                grouped[key].append(ev)

        records: list[ResolutionRecord] = []
        for code_str, items in sorted(grouped.items(), key=lambda kv: len(kv[1]), reverse=True):
            desc = get_error_descriptor(code_str)
            modules = tuple(sorted({str(it.get("component", desc.component)) for it in items}))
            sample_msgs = tuple(
                dict.fromkeys(str(it.get("message", ""))[:140] for it in items[-3:] if it.get("message"))
            )

            # Determine root-cause confidence strictly from recorded evidence
            confidence = "unverified_hypothesis"
            if code_str in (
                ErrorCode.MODEL_NOT_INSTALLED.value,
                ErrorCode.WORKFLOW_GATE_BLOCKED.value,
                ErrorCode.ASSET_NOT_FOUND.value,
            ) and sample_msgs:
                confidence = "confirmed"
            elif any(it.get("exception_type") for it in items):
                confidence = "probable"

            records.append(
                ResolutionRecord(
                    problem=desc.title,
                    error_code=desc.code.value,
                    frequency=len(items),
                    is_recurring=len(items) >= 3,
                    affected_versions=(APP_VERSION,),
                    affected_modules=modules,
                    root_cause_confidence=confidence,
                    suspected_cause=desc.likely_cause,
                    evidence=sample_msgs or ("Log record captured without detailed message.",),
                    recommended_correction=desc.recommended_action,
                    risk_of_correction="Low (configuration or user workflow adjustment)",
                    verification_steps=f"Follow guide '{desc.doc_topic}' and re-run the affected operation.",
                    doc_topic=desc.doc_topic,
                )
            )
        return records

    @classmethod
    def generate_improvement_markdown(
        cls,
        events: list[dict[str, Any]],
        memory_rss_mb: float = 0.0,
        cache_entries: int = 0,
    ) -> str:
        """Produce a structured SYSTEM_IMPROVEMENT_REPORT.md without modifying code."""
        records = cls.analyze_events(events)
        slow_ops = [
            ev
            for ev in events
            if isinstance(ev.get("duration_ms"), (int, float)) and float(ev["duration_ms"]) >= 500.0
        ]

        lines = [
            "# System Improvement Report — Ajuobaa",
            "",
            "> Generated deterministically from local structured diagnostics. Ajuobaa never autonomously modifies its own source code or user assets.",
            "",
            "## 1. Runtime & Memory Snapshot",
            f"- **Application Version**: `{APP_VERSION}`",
            f"- **Measured Process RSS**: `{memory_rss_mb:.1f} MB`",
            f"- **Active Render Cache Entries**: `{cache_entries}`",
            f"- **Analyzed Diagnostic Events**: `{len(events)}`",
            f"- **Distinct Error / Warning Patterns**: `{len(records)}`",
            "",
            "## 2. Analyzed Error & Warning Patterns",
        ]

        if not records:
            lines.append("- No warning or error patterns recorded in the analyzed diagnostic window.")
        else:
            for rec in records:
                scope = "Recurring / Systemic" if rec.is_recurring else "Isolated"
                lines.extend(
                    [
                        f"### `{rec.error_code}` — {rec.problem} ({rec.frequency}x, {scope})",
                        f"- **Root-Cause Confidence**: `{rec.root_cause_confidence}`",
                        f"- **Affected Modules**: `{', '.join(rec.affected_modules)}`",
                        f"- **Suspected Cause**: {rec.suspected_cause}",
                        f"- **Evidence**: {'; '.join(rec.evidence)}",
                        f"- **Recommended Correction**: {rec.recommended_correction}",
                        f"- **Verification**: {rec.verification_steps}",
                        "",
                    ]
                )

        lines.append("## 3. Long-Running Operations (>= 500 ms)")
        if not slow_ops:
            lines.append("- No operations exceeded 500 ms in the current log window.")
        else:
            for op in slow_ops[-10:]:
                lines.append(
                    f"- `{op.get('component', 'studio')}`: {op.get('message', '')} "
                    f"(`{op.get('duration_ms')} ms`)"
                )

        lines.extend(
            [
                "",
                "## 4. Standing Engineering Guardrails",
                "- Keep `QImage` and `FrameCompositorCache` bounded and responsive to memory pressure.",
                "- Keep local MLX models unloaded when idle on 16 GB unified memory hardware.",
                "- Always validate project integrity non-destructively before applying migrations or repairs.",
                "",
            ]
        )
        return "\n".join(lines)

    @staticmethod
    def catalog_summary() -> list[dict[str, str]]:
        return [
            {
                "code": d.code.value,
                "severity": d.severity,
                "component": d.component,
                "title": d.title,
                "doc_topic": d.doc_topic,
            }
            for d in ERROR_CATALOG.values()
        ]
