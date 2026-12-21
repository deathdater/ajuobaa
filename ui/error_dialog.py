"""User-friendly error presentation dialog with recovery options and expandable technical details."""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from core.errors import ErrorCode, ErrorDescriptor, get_error_descriptor, new_diagnostic_id
from core.exceptions import StudioError
from core.logging import get_logger

logger = get_logger("ui.error_dialog")


def describe_exception(
    exc: BaseException,
    fallback_code: ErrorCode = ErrorCode.VALIDATION_FAILED,
) -> tuple[ErrorDescriptor, str, str]:
    """Return (ErrorDescriptor, diagnostic_id, technical_summary) for any exception."""
    diag_id = new_diagnostic_id()
    if isinstance(exc, StudioError):
        desc = get_error_descriptor(exc.error_code)
        op_info = f" | operation_id={exc.operation_id}" if exc.operation_id else ""
    else:
        desc = get_error_descriptor(fallback_code)
        op_info = ""

    tech = (
        f"Diagnostic ID: {diag_id}\n"
        f"Error Code: {desc.code.value}\n"
        f"Component: {desc.component}{op_info}\n"
        f"Exception: {type(exc).__name__}: {exc}"
    )
    logger.error(
        "%s (%s): %s",
        desc.title,
        desc.code.value,
        exc,
        extra={
            "event_type": desc.code.value,
            "error_code": desc.code.value,
            "exception_type": type(exc).__name__,
            "recovery_action": desc.recommended_action,
        },
    )
    return desc, diag_id, tech


class UserFriendlyErrorDialog(QDialog):
    """Presents structured error context without raw stack-trace intimidation."""

    open_help_requested = Signal(str)

    def __init__(
        self,
        exc: BaseException,
        affected_context: str = "Current operation",
        fallback_code: ErrorCode = ErrorCode.VALIDATION_FAILED,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        desc, diag_id, tech = describe_exception(exc, fallback_code=fallback_code)
        self.descriptor = desc
        self.diagnostic_id = diag_id
        self.technical_summary = tech

        self.setWindowTitle(desc.title)
        self.setMinimumWidth(480)
        self.setAccessibleName(f"Error Dialog: {desc.title}")

        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        badge_row = QHBoxLayout()
        title_lbl = QLabel(desc.title)
        title_lbl.setProperty("typoRole", "workspaceTitle")
        badge_row.addWidget(title_lbl)
        badge_row.addStretch(1)

        code_badge = QLabel(f"[{desc.severity}] {desc.code.value}")
        code_badge.setProperty(
            "badgeRole", "warning" if desc.severity == "WARNING" else "error"
        )
        badge_row.addWidget(code_badge)
        layout.addLayout(badge_row)

        body = QLabel(
            f"<b>What happened:</b> {desc.what_happened}<br><br>"
            f"<b>What this affects:</b> {affected_context}<br><br>"
            f"<b>Why it may have happened:</b> {desc.likely_cause}<br><br>"
            f"<b>Recommended action:</b> {desc.recommended_action}"
        )
        body.setWordWrap(True)
        layout.addWidget(body)

        # Collapsible technical details
        self.details_box = QPlainTextEdit()
        self.details_box.setPlainText(tech)
        self.details_box.setReadOnly(True)
        self.details_box.setMaximumHeight(110)
        self.details_box.setVisible(False)
        layout.addWidget(self.details_box)

        btn_row = QHBoxLayout()
        self.toggle_tech_btn = QPushButton("Show Technical Details")
        self.toggle_tech_btn.clicked.connect(self._toggle_details)
        btn_row.addWidget(self.toggle_tech_btn)

        self.copy_btn = QPushButton("Copy Diagnostic Info")
        self.copy_btn.clicked.connect(self._copy_tech)
        btn_row.addWidget(self.copy_btn)

        self.help_btn = QPushButton("Open Help Guide")
        self.help_btn.clicked.connect(self._open_help)
        btn_row.addWidget(self.help_btn)

        btn_row.addStretch(1)
        self.ok_btn = QPushButton("OK")
        self.ok_btn.setProperty("buttonRole", "primary")
        self.ok_btn.clicked.connect(self.accept)
        btn_row.addWidget(self.ok_btn)
        layout.addLayout(btn_row)

    def _toggle_details(self) -> None:
        vis = not self.details_box.isVisible()
        self.details_box.setVisible(vis)
        self.toggle_tech_btn.setText(
            "Hide Technical Details" if vis else "Show Technical Details"
        )

    def _copy_tech(self) -> None:
        cb = QApplication.clipboard()
        if cb is not None:
            cb.setText(self.technical_summary)

    def _open_help(self) -> None:
        self.open_help_requested.emit(self.descriptor.doc_topic)
        self.accept()
