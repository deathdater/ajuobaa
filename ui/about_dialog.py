"""About Ajuobaa dialog displaying brand mark, version, verified copyright, licence, and local models."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QDialog,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from core.constants import (
    APP_BUILD_NUMBER,
    APP_BUNDLE_ID,
    APP_COPYRIGHT,
    APP_DESCRIPTION,
    APP_LICENSE,
    APP_NAME,
    APP_REPOSITORY_URL,
    APP_SUBTITLE,
    APP_TAGLINE_PRIMARY,
    APP_VERSION,
    brand_assets_dir,
)
from inference.model_manager import ModelManager


class AboutDialog(QDialog):
    """Official About Ajuobaa product identity dialog."""

    open_docs_requested = Signal(str)

    def __init__(
        self,
        model_manager: ModelManager | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"About {APP_NAME}")
        self.setMinimumWidth(500)
        self.setAccessibleName(f"About {APP_NAME}")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(12)

        top_row = QHBoxLayout()
        top_row.setSpacing(16)

        icon_lbl = QLabel()
        icon_lbl.setFixedSize(96, 96)
        icon_path = brand_assets_dir() / "icons" / "app-icon-1024.png"
        if icon_path.exists():
            pix = QPixmap(str(icon_path))
            if not pix.isNull():
                icon_lbl.setPixmap(
                    pix.scaled(
                        96,
                        96,
                        Qt.AspectRatioMode.KeepAspectRatio,
                        Qt.TransformationMode.SmoothTransformation,
                    )
                )
        top_row.addWidget(icon_lbl, alignment=Qt.AlignmentFlag.AlignTop)

        title_col = QVBoxLayout()
        name_lbl = QLabel(APP_NAME)
        name_lbl.setProperty("typoRole", "workspaceTitle")
        sub_lbl = QLabel(f"<b>{APP_SUBTITLE}</b>")
        tag_lbl = QLabel(f"<i>{APP_TAGLINE_PRIMARY}</i>")
        ver_lbl = QLabel(
            f"Version {APP_VERSION} (Build {APP_BUILD_NUMBER})<br>"
            f"Bundle ID: <code>{APP_BUNDLE_ID}</code>"
        )
        ver_lbl.setProperty("typoRole", "muted")

        for w in (name_lbl, sub_lbl, tag_lbl, ver_lbl):
            title_col.addWidget(w)
        top_row.addLayout(title_col, stretch=1)
        layout.addLayout(top_row)

        desc_lbl = QLabel(APP_DESCRIPTION)
        desc_lbl.setWordWrap(True)
        layout.addWidget(desc_lbl)

        # Installed Local AI Models & Third-Party Model Attribution
        models_group = QGroupBox("Local AI Models & Attribution")
        mg_layout = QVBoxLayout(models_group)
        if model_manager is None:
            mg_layout.addWidget(QLabel("Model Manager unavailable."))
        else:
            lines: list[str] = []
            for st in model_manager.list_statuses():
                state = "Installed Locally" if st.installed else "Not Installed (Optional)"
                lines.append(
                    f"• <b>{st.entry.name}</b> [{state}] — Licence: {st.entry.license} "
                    f"({st.entry.attribution})"
                )
            models_lbl = QLabel("<br>".join(lines) if lines else "No models listed in manifest.")
            models_lbl.setWordWrap(True)
            mg_layout.addWidget(models_lbl)
        layout.addWidget(models_group)

        # Legal & Ownership (strictly verified from repository LICENSE)
        legal_lbl = QLabel(
            f"{APP_COPYRIGHT}  •  Released under the {APP_LICENSE}.<br>"
            f"Repository: <code>{APP_REPOSITORY_URL}</code><br>"
            "Third-party Python packages and optional local AI model weights retain their respective open-source licences."
        )
        legal_lbl.setWordWrap(True)
        legal_lbl.setProperty("typoRole", "muted")
        layout.addWidget(legal_lbl)

        btn_row = QHBoxLayout()
        docs_btn = QPushButton("Open Documentation")
        docs_btn.clicked.connect(self._open_docs)
        btn_row.addWidget(docs_btn)
        btn_row.addStretch(1)

        close_btn = QPushButton("Close")
        close_btn.setProperty("buttonRole", "primary")
        close_btn.clicked.connect(self.accept)
        btn_row.addWidget(close_btn)
        layout.addLayout(btn_row)

    def _open_docs(self) -> None:
        self.open_docs_requested.emit("getting_started")
        self.accept()
