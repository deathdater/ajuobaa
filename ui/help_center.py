"""Searchable In-App Help Centre & Learning Workspace with interactive tutorial launchers."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QSplitter,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from core.help_articles import (
    HELP_ARTICLES,
    HelpArticle,
    get_help_article,
    search_help_articles,
)


class HelpCenterWorkspace(QWidget):
    """Built-in searchable documentation and interactive tutorial launcher."""

    tutorial_requested = Signal(str)
    shortcuts_requested = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setAccessibleName("Help and Learning Centre")
        self._visible_articles: list[HelpArticle] = list(HELP_ARTICLES)

        root = QVBoxLayout(self)
        root.setContentsMargins(14, 12, 14, 12)
        root.setSpacing(10)

        header = QHBoxLayout()
        title = QLabel("Learning & Help Centre")
        title.setProperty("typoRole", "workspaceTitle")
        header.addWidget(title)
        header.addStretch(1)

        self.tour_anim_btn = QPushButton("Tour: First Animation")
        self.tour_anim_btn.clicked.connect(lambda: self.tutorial_requested.emit("first_animation"))
        self.tour_story_btn = QPushButton("Tour: Story & Keyframes")
        self.tour_story_btn.clicked.connect(lambda: self.tutorial_requested.emit("generating_keyframes"))
        self.shortcuts_btn = QPushButton("Keyboard Shortcuts (Cmd+/)")
        self.shortcuts_btn.clicked.connect(self.shortcuts_requested.emit)

        header.addWidget(self.tour_anim_btn)
        header.addWidget(self.tour_story_btn)
        header.addWidget(self.shortcuts_btn)
        root.addLayout(header)

        search_row = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText(
            'Search guides (e.g., "How do I add an in-between?", "onion skin", "MP4", "memory")...'
        )
        self.search_input.setAccessibleName("Search Help Guides")
        self.search_input.textChanged.connect(self._on_search_changed)
        search_row.addWidget(self.search_input, stretch=1)

        clear_btn = QPushButton("Clear")
        clear_btn.clicked.connect(self.search_input.clear)
        search_row.addWidget(clear_btn)
        root.addLayout(search_row)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        self.topic_list = QListWidget()
        self.topic_list.setAccessibleName("Help Topics List")
        self.topic_list.currentRowChanged.connect(self._on_row_selected)
        splitter.addWidget(self.topic_list)

        self.article_browser = QTextBrowser()
        self.article_browser.setAccessibleName("Help Guide Reader")
        self.article_browser.setOpenExternalLinks(False)
        splitter.addWidget(self.article_browser)

        splitter.setSizes([300, 680])
        root.addWidget(splitter, stretch=1)

        self._populate_list(self._visible_articles)

    def open_topic(self, topic_id: str) -> None:
        self.search_input.blockSignals(True)
        self.search_input.clear()
        self.search_input.blockSignals(False)
        self._populate_list(list(HELP_ARTICLES))
        target = get_help_article(topic_id)
        for idx, art in enumerate(self._visible_articles):
            if art.topic_id == target.topic_id:
                self.topic_list.setCurrentRow(idx)
                return

    def focus_search(self, query: str = "") -> None:
        if query:
            self.search_input.setText(query)
        self.search_input.setFocus()

    def _on_search_changed(self, text: str) -> None:
        matches = search_help_articles(text)
        self._populate_list(matches)

    def _populate_list(self, articles: list[HelpArticle]) -> None:
        self._visible_articles = articles
        self.topic_list.clear()
        for art in articles:
            item = QListWidgetItem(f"[{art.category}]  {art.title}")
            item.setData(Qt.ItemDataRole.UserRole, art.topic_id)
            self.topic_list.addItem(item)
        if articles:
            self.topic_list.setCurrentRow(0)
        else:
            self.article_browser.setHtml(
                "<h3>No matching guides found</h3><p>Try searching for <i>keyframe</i>, <i>onion skin</i>, <i>export</i>, or <i>model</i>.</p>"
            )

    def _on_row_selected(self, row: int) -> None:
        if 0 <= row < len(self._visible_articles):
            self.article_browser.setHtml(self._visible_articles[row].to_html())
