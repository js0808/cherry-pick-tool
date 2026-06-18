from typing import Callable, Optional, List
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QComboBox,
    QPushButton, QSpinBox, QLineEdit, QGroupBox, QFormLayout,
    QFrame, QWidget, QTextEdit, QMessageBox
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont


THEMES = [
    ("light", "Light", "#f5f7fa", "#3498db"),
    ("dark", "Dark", "#1a1a2e", "#4fc3f7"),
    ("dracula", "Dracula", "#282a36", "#bd93f9"),
    ("nord", "Nord", "#2e3440", "#88c0d0"),
    ("solarized", "Solarized Dark", "#002b36", "#2aa198"),
    ("monokai", "Monokai", "#272822", "#a6e22e"),
    ("github_dark", "GitHub Dark", "#0d1117", "#58a6ff"),
    ("one_dark", "One Dark", "#282c34", "#61afef"),
    ("gruvbox", "Gruvbox", "#282828", "#fe8019"),
    ("catppuccin", "Catppuccin", "#1e1e2e", "#cba6f7"),
]


class ThemePreviewWidget(QWidget):
    def __init__(self, bg_color: str, accent_color: str, parent=None):
        super().__init__(parent)
        self.setFixedSize(40, 24)
        self._bg_color = bg_color
        self._accent_color = accent_color

    def paintEvent(self, event):
        from PyQt6.QtGui import QPainter, QColor, QPen, QBrush
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        painter.setBrush(QBrush(QColor(self._bg_color)))
        painter.setPen(QPen(QColor(self._accent_color), 2))
        painter.drawRoundedRect(1, 1, self.width() - 2, self.height() - 2, 4, 4)
        
        painter.setBrush(QBrush(QColor(self._accent_color)))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(6, 8, 10, 8, 2, 2)


class SettingsDialog(QDialog):
    def __init__(self, config, parent=None, on_theme_changed: Optional[Callable[[str], None]] = None):
        super().__init__(parent)
        self.config = config
        self._on_theme_changed = on_theme_changed
        self._original_theme = config.theme
        
        self.setWindowTitle("Settings")
        self.setMinimumWidth(450)
        self.setModal(True)
        
        self._setup_ui()
        self._load_settings()
    
    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(16)
        layout.setContentsMargins(20, 20, 20, 20)
        
        theme_group = QGroupBox("Appearance")
        theme_layout = QHBoxLayout(theme_group)
        theme_layout.setContentsMargins(16, 20, 16, 16)
        
        theme_label = QLabel("Theme:")
        theme_label.setMinimumWidth(80)
        theme_layout.addWidget(theme_label)
        
        self.theme_combo = QComboBox()
        for theme_id, theme_name, bg_color, accent_color in THEMES:
            self.theme_combo.addItem(theme_name, theme_id)
        self.theme_combo.currentIndexChanged.connect(self._on_theme_combo_changed)
        theme_layout.addWidget(self.theme_combo, stretch=1)
        
        self.theme_preview = ThemePreviewWidget("#ffffff", "#3498db")
        theme_layout.addWidget(self.theme_preview)
        
        layout.addWidget(theme_group)
        
        git_group = QGroupBox("Git Settings")
        git_layout = QFormLayout(git_group)
        git_layout.setContentsMargins(16, 20, 16, 16)
        git_layout.setSpacing(12)
        
        self.remote_input = QLineEdit()
        self.remote_input.setPlaceholderText("e.g., origin")
        git_layout.addRow("Remote Name:", self.remote_input)
        
        self.commit_count_spin = QSpinBox()
        self.commit_count_spin.setRange(5, 100)
        self.commit_count_spin.setValue(20)
        git_layout.addRow("Commit Count:", self.commit_count_spin)
        
        layout.addWidget(git_group)
        
        fav_group = QGroupBox("Favorite Branches")
        fav_layout = QVBoxLayout(fav_group)
        fav_layout.setContentsMargins(16, 20, 16, 16)
        fav_layout.setSpacing(8)
        
        fav_hint = QLabel("Enter one branch name per line.\nThese will appear as quick-select buttons in Target Branches.")
        fav_hint.setStyleSheet("color: #888; font-size: 11px;")
        fav_hint.setWordWrap(True)
        fav_layout.addWidget(fav_hint)
        
        self.fav_branches_edit = QTextEdit()
        self.fav_branches_edit.setPlaceholderText("master-release-xz200\nmaster-release-lz\nmaster-release-cz2")
        self.fav_branches_edit.setMaximumHeight(120)
        fav_layout.addWidget(self.fav_branches_edit)
        
        layout.addWidget(fav_group)
        
        layout.addStretch()
        
        separator = QFrame()
        separator.setFrameShape(QFrame.Shape.HLine)
        separator.setFrameShadow(QFrame.Shadow.Sunken)
        layout.addWidget(separator)
        
        button_layout = QHBoxLayout()
        button_layout.setSpacing(12)
        
        reset_btn = QPushButton("Reset to Defaults")
        reset_btn.setProperty("buttonType", "flat")
        reset_btn.clicked.connect(self._reset_to_defaults)
        button_layout.addWidget(reset_btn)
        
        button_layout.addStretch()
        
        cancel_btn = QPushButton("Cancel")
        cancel_btn.setProperty("buttonType", "flat")
        cancel_btn.clicked.connect(self.reject)
        button_layout.addWidget(cancel_btn)
        
        save_btn = QPushButton("Save")
        save_btn.setProperty("buttonType", "success")
        save_btn.clicked.connect(self._save_settings)
        save_btn.setDefault(True)
        button_layout.addWidget(save_btn)
        
        layout.addLayout(button_layout)
    
    def _load_settings(self):
        current_theme = self.config.theme
        for i, (theme_id, _, _, _) in enumerate(THEMES):
            if theme_id == current_theme:
                self.theme_combo.setCurrentIndex(i)
                break
        
        self.remote_input.setText(self.config.remote)
        self.commit_count_spin.setValue(self.config.commit_count)
        self.fav_branches_edit.setPlainText("\n".join(self.config.favorite_branches))
    
    def _on_theme_combo_changed(self, index):
        theme_id = self.theme_combo.currentData()
        for tid, _, bg_color, accent_color in THEMES:
            if tid == theme_id:
                self.theme_preview._bg_color = bg_color
                self.theme_preview._accent_color = accent_color
                self.theme_preview.update()
                break
    
    def _save_settings(self):
        new_theme = self.theme_combo.currentData()
        self.config.theme = new_theme
        self.config.remote = self.remote_input.text().strip() or "origin"
        self.config.commit_count = self.commit_count_spin.value()
        
        fav_text = self.fav_branches_edit.toPlainText().strip()
        fav_branches = [b.strip() for b in fav_text.split("\n") if b.strip()]
        self.config.favorite_branches = fav_branches
        
        if self._on_theme_changed and new_theme != self._original_theme:
            self._on_theme_changed(new_theme)
        
        self.accept()
    
    def _reset_to_defaults(self):
        for i, (theme_id, _, _, _) in enumerate(THEMES):
            if theme_id == "dark":
                self.theme_combo.setCurrentIndex(i)
                break
        
        self.remote_input.setText("origin")
        self.commit_count_spin.setValue(20)
        self.fav_branches_edit.clear()
