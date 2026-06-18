from typing import List
from dataclasses import dataclass
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLineEdit,
    QListWidget, QListWidgetItem, QLabel, QCheckBox
)
from PyQt6.QtCore import Qt, pyqtSignal, QTimer


@dataclass
class Commit:
    sha: str
    message: str


class CommitsListWidget(QWidget):
    selectionChanged = pyqtSignal(list)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._all_commits: List[Commit] = []
        self._selected_shas: set = set()
        self._search_timer = QTimer()
        self._search_timer.setSingleShot(True)
        self._search_timer.timeout.connect(self._do_search)
        self._search_delay = 300

        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        header_layout = QHBoxLayout()
        header_layout.setContentsMargins(0, 0, 0, 0)

        header_label = QLabel("Commits:")
        header_label.setStyleSheet("font-weight: bold; color: #4fc3f7;")
        header_layout.addWidget(header_label)

        refresh_btn = QLabel("")
        header_layout.addStretch()
        header_layout.addWidget(refresh_btn)

        layout.addLayout(header_layout)

        self._search_input = QLineEdit()
        self._search_input.setPlaceholderText("Search commits...")
        self._search_input.textChanged.connect(self._on_search_changed)
        layout.addWidget(self._search_input)

        self._list_widget = QListWidget()
        self._list_widget.itemChanged.connect(self._on_item_changed)
        layout.addWidget(self._list_widget)

    def _on_search_changed(self, text: str):
        self._search_timer.start(self._search_delay)

    def _do_search(self):
        keyword = self._search_input.text().lower()
        self._render_list(keyword)

    def _render_list(self, keyword: str = ""):
        self._list_widget.blockSignals(True)
        self._list_widget.clear()

        if not keyword:
            filtered = self._all_commits
        else:
            filtered = [
                c for c in self._all_commits
                if keyword in c.message.lower() or keyword in c.sha.lower()
            ]

        for commit in filtered:
            display_text = f"{commit.sha[:8]} - {commit.message}"
            item = QListWidgetItem(display_text)
            item.setData(Qt.ItemDataRole.UserRole, commit.sha)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(
                Qt.CheckState.Checked if commit.sha in self._selected_shas
                else Qt.CheckState.Unchecked
            )
            self._list_widget.addItem(item)

        self._list_widget.blockSignals(False)

    def _on_item_changed(self, item: QListWidgetItem):
        sha = item.data(Qt.ItemDataRole.UserRole)
        if item.checkState() == Qt.CheckState.Checked:
            self._selected_shas.add(sha)
        else:
            self._selected_shas.discard(sha)

        commits = [c for c in self._all_commits if c.sha in self._selected_shas]
        self.selectionChanged.emit(commits)

    def set_commits(self, commits: List[Commit]):
        self._all_commits = commits
        self._selected_shas.clear()
        self._render_list()
        QTimer.singleShot(0, self._scroll_to_bottom)

    def set_selected(self, shas: List[str]):
        self._selected_shas = set(shas)
        self._update_checkboxes()

    def _update_checkboxes(self):
        self._list_widget.blockSignals(True)
        for i in range(self._list_widget.count()):
            item = self._list_widget.item(i)
            sha = item.data(Qt.ItemDataRole.UserRole)
            item.setCheckState(
                Qt.CheckState.Checked if sha in self._selected_shas
                else Qt.CheckState.Unchecked
            )
        self._list_widget.blockSignals(False)

    def get_selected(self) -> List[Commit]:
        return [c for c in self._all_commits if c.sha in self._selected_shas]

    def get_selected_shas(self) -> List[str]:
        return list(self._selected_shas)

    def _scroll_to_bottom(self):
        count = self._list_widget.count()
        if count > 0:
            self._list_widget.scrollToBottom()
