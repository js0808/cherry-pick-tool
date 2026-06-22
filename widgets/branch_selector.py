from typing import List, Set
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLineEdit,
    QListWidget, QListWidgetItem, QLabel, QPushButton,
    QFrame, QScrollArea, QSizePolicy, QLayout, QLayoutItem
)
from PyQt6.QtCore import Qt, pyqtSignal, QTimer, QRect, QSize, QPoint
from PyQt6.QtGui import QFont


class WrappingFlowLayout(QLayout):
    def __init__(self, parent=None, margin=0, spacing=4):
        super().__init__(parent)
        self._items: list[QLayoutItem] = []
        self._margin = margin
        self._spacing = spacing
        self.setContentsMargins(margin, margin, margin, margin)

    def addItem(self, item: QLayoutItem):
        self._items.append(item)
        self.invalidate()

    def count(self) -> int:
        return len(self._items)

    def itemAt(self, index: int) -> QLayoutItem | None:
        if 0 <= index < len(self._items):
            return self._items[index]
        return None

    def takeAt(self, index: int) -> QLayoutItem | None:
        if 0 <= index < len(self._items):
            item = self._items.pop(index)
            self.invalidate()
            return item
        return None

    def expandingDirections(self) -> Qt.Orientation:
        return Qt.Orientation(0)

    def hasHeightForWidth(self) -> bool:
        return True

    def heightForWidth(self, width: int) -> int:
        return self._do_layout(QRect(0, 0, width, 0), test_only=True)

    def setGeometry(self, rect: QRect):
        super().setGeometry(rect)
        self._do_layout(rect, test_only=False)

    def sizeHint(self) -> QSize:
        return self.minimumSize()

    def minimumSize(self) -> QSize:
        size = QSize()
        for item in self._items:
            size = size.expandedTo(item.minimumSize())
        margin = self.contentsMargins()
        size += QSize(2 * margin.left(), 2 * margin.top())
        return size

    def _do_layout(self, rect: QRect, test_only: bool = False) -> int:
        margin = self.contentsMargins()
        x = rect.x() + margin.left()
        y = rect.y() + margin.top()
        line_height = 0
        right_edge = rect.x() + rect.width() - margin.right()

        for item in self._items:
            widget = item.widget()
            if widget and not widget.isVisible():
                continue
            size = item.sizeHint()
            next_x = x + size.width() + self._spacing
            if next_x - self._spacing > right_edge and line_height > 0:
                x = rect.x() + margin.left()
                y = y + line_height + self._spacing
                next_x = x + size.width() + self._spacing
                line_height = 0

            if not test_only:
                item.setGeometry(QRect(QPoint(x, y), size))

            x = next_x
            line_height = max(line_height, size.height())

        return y + line_height - rect.y() + margin.bottom()


class FlowLayout(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._layout = WrappingFlowLayout(self, margin=0, spacing=4)
        self._tags: dict[str, QPushButton] = {}

    def add_tag(self, text: str, on_remove: callable):
        if text in self._tags:
            return

        btn = QPushButton(f"× {text}")
        btn.setProperty("buttonType", "small")
        btn.setStyleSheet("""
            QPushButton {
                background-color: #37474f;
                color: #4fc3f7;
                border: none;
                border-radius: 12px;
                padding: 4px 12px;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #455a64;
            }
        """)
        btn.clicked.connect(lambda: on_remove(text))

        self._tags[text] = btn
        self._layout.addWidget(btn)

    def remove_tag(self, text: str):
        if text in self._tags:
            btn = self._tags.pop(text)
            self._layout.removeWidget(btn)
            btn.deleteLater()

    def clear_tags(self):
        for btn in list(self._tags.values()):
            self._layout.removeWidget(btn)
            btn.deleteLater()
        self._tags.clear()

    def get_tags(self) -> List[str]:
        return list(self._tags.keys())

    def has_tag(self, text: str) -> bool:
        return text in self._tags


class FavoriteRow(QWidget):
    favoriteClicked = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._layout = WrappingFlowLayout(self, margin=0, spacing=4)
        self._buttons: dict[str, QPushButton] = {}

    def set_favorites(self, branches: List[str], all_branches: List[str]):
        for btn in self._buttons.values():
            self._layout.removeWidget(btn)
            btn.deleteLater()
        self._buttons.clear()

        existing = [b for b in branches if b in all_branches]
        for branch in existing:
            btn = QPushButton(branch)
            btn.setProperty("buttonType", "small")
            btn.setStyleSheet("""
                QPushButton {
                    background-color: transparent;
                    color: #4fc3f7;
                    border: 1px solid #4fc3f7;
                    border-radius: 12px;
                    padding: 3px 10px;
                    font-size: 11px;
                }
                QPushButton:hover {
                    background-color: rgba(79, 195, 247, 0.15);
                }
            """)
            btn.clicked.connect(lambda checked, b=branch: self.favoriteClicked.emit(b))
            self._buttons[branch] = btn
            self._layout.addWidget(btn)

        self.setVisible(len(existing) > 0)


class BranchSelector(QWidget):
    selectionChanged = pyqtSignal(list)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._all_branches: List[str] = []
        self._selected_branches: Set[str] = set()
        self._favorite_branches: List[str] = []
        self._checkbox_states: dict[str, bool] = {}
        self._search_timer = QTimer()
        self._search_timer.setSingleShot(True)
        self._search_timer.timeout.connect(self._do_search)
        self._search_delay = 300

        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        search_frame = QFrame()
        search_layout = QHBoxLayout(search_frame)
        search_layout.setContentsMargins(0, 0, 0, 0)
        search_layout.setSpacing(8)

        self._search_input = QLineEdit()
        self._search_input.setPlaceholderText("Search branches...")
        self._search_input.textChanged.connect(self._on_search_changed)
        search_layout.addWidget(self._search_input)

        self._fav_btn = QPushButton("Fav")
        self._fav_btn.setProperty("buttonType", "small")
        self._fav_btn.setFixedWidth(45)
        self._fav_btn.setToolTip("Select all favorite branches")
        self._fav_btn.clicked.connect(self._select_favorites)
        search_layout.addWidget(self._fav_btn)

        self._select_all_btn = QPushButton("All")
        self._select_all_btn.setProperty("buttonType", "small")
        self._select_all_btn.setFixedWidth(50)
        self._select_all_btn.clicked.connect(self._select_all_filtered)
        search_layout.addWidget(self._select_all_btn)

        layout.addWidget(search_frame)

        self._favorite_row = FavoriteRow()
        self._favorite_row.favoriteClicked.connect(self._on_favorite_clicked)
        self._favorite_row.setVisible(False)
        fav_scroll = QScrollArea()
        fav_scroll.setWidgetResizable(True)
        fav_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        fav_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        fav_scroll.setMaximumHeight(80)
        fav_scroll.setWidget(self._favorite_row)
        layout.addWidget(fav_scroll)

        selected_frame = QFrame()
        selected_frame.setObjectName("selectedFrame")
        selected_layout = QVBoxLayout(selected_frame)
        selected_layout.setContentsMargins(8, 8, 8, 8)
        selected_layout.setSpacing(8)

        header_layout = QHBoxLayout()
        header_layout.setContentsMargins(0, 0, 0, 0)

        self._selected_label = QLabel("Selected: 0")
        self._selected_label.setStyleSheet("color: #9e9e9e; font-size: 12px;")
        header_layout.addWidget(self._selected_label)

        self._clear_btn = QPushButton("Clear")
        self._clear_btn.setProperty("buttonType", "small")
        self._clear_btn.setFixedWidth(50)
        self._clear_btn.clicked.connect(self._clear_all)
        header_layout.addWidget(self._clear_btn)

        selected_layout.addLayout(header_layout)

        self._tags_container = FlowLayout()
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        scroll_area.setMaximumHeight(80)
        scroll_area.setWidget(self._tags_container)
        selected_layout.addWidget(scroll_area)

        layout.addWidget(selected_frame)

        available_label = QLabel("Available Branches:")
        available_label.setStyleSheet("color: #9e9e9e; font-size: 12px; margin-top: 8px;")
        layout.addWidget(available_label)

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
            filtered = self._all_branches
        else:
            filtered = [b for b in self._all_branches if keyword in b.lower()]

        for branch in filtered:
            item = QListWidgetItem(branch)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(
                Qt.CheckState.Checked if branch in self._selected_branches
                else Qt.CheckState.Unchecked
            )
            self._list_widget.addItem(item)

        self._list_widget.blockSignals(False)

    def _on_item_changed(self, item: QListWidgetItem):
        branch = item.text()
        if item.checkState() == Qt.CheckState.Checked:
            self._selected_branches.add(branch)
            self._tags_container.add_tag(branch, self._remove_tag)
        else:
            self._selected_branches.discard(branch)
            self._tags_container.remove_tag(branch)

        self._update_selected_label()
        self.selectionChanged.emit(list(self._selected_branches))

    def _remove_tag(self, branch: str):
        self._selected_branches.discard(branch)
        self._tags_container.remove_tag(branch)
        self._update_list_checkboxes()
        self._update_selected_label()
        self.selectionChanged.emit(list(self._selected_branches))

    def _update_list_checkboxes(self):
        self._list_widget.blockSignals(True)
        for i in range(self._list_widget.count()):
            item = self._list_widget.item(i)
            branch = item.text()
            item.setCheckState(
                Qt.CheckState.Checked if branch in self._selected_branches
                else Qt.CheckState.Unchecked
            )
        self._list_widget.blockSignals(False)

    def _update_selected_label(self):
        count = len(self._selected_branches)
        self._selected_label.setText(f"Selected: {count}")

    def _select_all_filtered(self):
        keyword = self._search_input.text().lower()
        if not keyword:
            filtered = self._all_branches
        else:
            filtered = [b for b in self._all_branches if keyword in b.lower()]

        for branch in filtered:
            self._selected_branches.add(branch)
            self._tags_container.add_tag(branch, self._remove_tag)

        self._update_list_checkboxes()
        self._update_selected_label()
        self.selectionChanged.emit(list(self._selected_branches))

    def _clear_all(self):
        self._selected_branches.clear()
        self._tags_container.clear_tags()
        self._update_list_checkboxes()
        self._update_selected_label()
        self.selectionChanged.emit([])

    def _select_favorites(self):
        for branch in self._favorite_branches:
            if branch in self._all_branches:
                self._selected_branches.add(branch)
                self._tags_container.add_tag(branch, self._remove_tag)

        self._update_list_checkboxes()
        self._update_selected_label()
        self.selectionChanged.emit(list(self._selected_branches))

    def _on_favorite_clicked(self, branch: str):
        if branch in self._selected_branches:
            self._selected_branches.discard(branch)
            self._tags_container.remove_tag(branch)
        else:
            self._selected_branches.add(branch)
            self._tags_container.add_tag(branch, self._remove_tag)

        self._update_list_checkboxes()
        self._update_selected_label()
        self.selectionChanged.emit(list(self._selected_branches))

    def set_favorites(self, branches: List[str]):
        self._favorite_branches = branches
        self._favorite_row.set_favorites(branches, self._all_branches)

    def set_branches(self, branches: List[str]):
        self._all_branches = branches
        self._favorite_row.set_favorites(self._favorite_branches, branches)
        self._render_list()

    def set_selected(self, branches: List[str]):
        self._selected_branches = set(branches)
        self._tags_container.clear_tags()
        for branch in branches:
            if branch in self._all_branches:
                self._tags_container.add_tag(branch, self._remove_tag)
        self._update_list_checkboxes()
        self._update_selected_label()

    def get_selected(self) -> List[str]:
        return list(self._selected_branches)
