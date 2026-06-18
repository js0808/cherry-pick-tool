from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLineEdit, 
    QListWidget, QListWidgetItem, QComboBox, QFrame
)
from PyQt6.QtCore import Qt, pyqtSignal, QTimer
from PyQt6.QtGui import QFocusEvent


class SearchableComboBox(QWidget):
    selectionChanged = pyqtSignal(str)

    def __init__(self, parent=None, placeholder: str = "Search..."):
        super().__init__(parent)
        self._options: list[str] = []
        self._filtered_options: list[str] = []
        self._selected: str = ""
        self._placeholder = placeholder
        self._search_timer = QTimer()
        self._search_timer.setSingleShot(True)
        self._search_timer.timeout.connect(self._do_search)
        self._search_delay = 300

        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        input_frame = QFrame()
        input_frame.setObjectName("comboInputFrame")
        input_layout = QHBoxLayout(input_frame)
        input_layout.setContentsMargins(0, 0, 0, 0)
        input_layout.setSpacing(0)

        self._line_edit = QLineEdit()
        self._line_edit.setPlaceholderText(self._placeholder)
        self._line_edit.textChanged.connect(self._on_text_changed)
        input_layout.addWidget(self._line_edit)

        self._dropdown_btn = QPushButton("▼")
        self._dropdown_btn.setFixedWidth(30)
        self._dropdown_btn.clicked.connect(self._toggle_dropdown)
        input_layout.addWidget(self._dropdown_btn)

        layout.addWidget(input_frame)

        self._dropdown = QListWidget()
        self._dropdown.setVisible(False)
        self._dropdown.itemClicked.connect(self._on_item_clicked)
        self._dropdown.setMaximumHeight(250)
        layout.addWidget(self._dropdown)

        self._line_edit.focusInEvent = self._on_focus_in

    def _on_focus_in(self, event: QFocusEvent):
        self._show_dropdown()
        QLineEdit.focusInEvent(self._line_edit, event)

    def _on_text_changed(self, text: str):
        self._search_timer.start(self._search_delay)

    def _do_search(self):
        text = self._line_edit.text().lower()
        self._filter_options(text)
        self._show_dropdown()

    def _filter_options(self, keyword: str):
        self._dropdown.clear()
        if not keyword:
            filtered = self._options
        else:
            filtered = [opt for opt in self._options if keyword in opt.lower()]

        for opt in filtered:
            item = QListWidgetItem(opt)
            if opt == self._selected:
                item.setBackground(Qt.GlobalColor.darkBlue)
            self._dropdown.addItem(item)

        self._filtered_options = filtered

    def _show_dropdown(self):
        if not self._dropdown.isVisible():
            self._filter_options(self._line_edit.text().lower())
            self._dropdown.setVisible(True)

    def _hide_dropdown(self):
        self._dropdown.setVisible(False)

    def _toggle_dropdown(self):
        if self._dropdown.isVisible():
            self._hide_dropdown()
        else:
            self._show_dropdown()

    def _on_item_clicked(self, item: QListWidgetItem):
        self._selected = item.text()
        self._line_edit.setText(self._selected)
        self._hide_dropdown()
        self.selectionChanged.emit(self._selected)

    def set_options(self, options: list[str]):
        self._options = options
        self._filtered_options = options
        if self._dropdown.isVisible():
            self._filter_options(self._line_edit.text().lower())

    def set_selected(self, value: str):
        self._selected = value
        self._line_edit.setText(value)

    def get_selected(self) -> str:
        return self._selected

    def focusOutEvent(self, event):
        super().focusOutEvent(event)
        QTimer.singleShot(150, self._hide_dropdown)


from PyQt6.QtWidgets import QPushButton
