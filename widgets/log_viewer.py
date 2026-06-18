from datetime import datetime
from typing import Optional
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTextEdit,
    QLabel, QPushButton, QFrame
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QTextCursor, QColor, QTextCharFormat


class LogViewer(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        header_layout = QHBoxLayout()
        header_layout.setContentsMargins(0, 0, 0, 0)

        header_label = QLabel("Progress Log:")
        header_label.setStyleSheet("font-weight: bold; color: #4fc3f7;")
        header_layout.addWidget(header_label)

        header_layout.addStretch()

        clear_btn = QPushButton("Clear")
        clear_btn.setProperty("buttonType", "small")
        clear_btn.setFixedWidth(50)
        clear_btn.clicked.connect(self.clear)
        header_layout.addWidget(clear_btn)

        layout.addLayout(header_layout)

        self._text_edit = QTextEdit()
        self._text_edit.setReadOnly(True)
        self._text_edit.setStyleSheet("""
            QTextEdit {
                background-color: #1e1e1e;
                border: 1px solid #3d3d3d;
                border-radius: 4px;
                padding: 8px;
                color: #e0e0e0;
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 12px;
            }
        """)
        layout.addWidget(self._text_edit)

    def clear(self):
        self._text_edit.clear()

    def _append(self, text: str, color: Optional[str] = None):
        cursor = self._text_edit.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        
        if color:
            format = QTextCharFormat()
            format.setForeground(QColor(color))
            cursor.insertText(text + "\n", format)
        else:
            cursor.insertText(text + "\n")
        
        self._text_edit.setTextCursor(cursor)
        self._text_edit.ensureCursorVisible()

    def info(self, message: str):
        timestamp = datetime.now().strftime("%H:%M:%S")
        self._append(f"[{timestamp}] ℹ️  {message}", "#4fc3f7")

    def success(self, message: str):
        timestamp = datetime.now().strftime("%H:%M:%S")
        self._append(f"[{timestamp}] ✓  {message}", "#4caf50")

    def error(self, message: str):
        timestamp = datetime.now().strftime("%H:%M:%S")
        self._append(f"[{timestamp}] ✗  {message}", "#ef5350")

    def warning(self, message: str):
        timestamp = datetime.now().strftime("%H:%M:%S")
        self._append(f"[{timestamp}] ⚠️  {message}", "#ff9800")

    def debug(self, message: str):
        timestamp = datetime.now().strftime("%H:%M:%S")
        self._append(f"[{timestamp}] 🔍  {message}", "#9e9e9e")

    def separator(self):
        self._append("─" * 50, "#555555")

    def header(self, message: str):
        self._append(f"{'='*10} {message} {'='*10}", "#4fc3f7")
