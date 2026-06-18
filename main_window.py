import os
import sys
import threading
import time
from typing import List, Optional

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QLineEdit, QComboBox, QSplitter,
    QFrame, QGroupBox, QMessageBox, QFileDialog, QMenuBar, QMenu
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QFont, QIcon, QAction, QActionGroup

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import Config
from git_ops import GitOps, GitResult, Commit as GitCommit
from widgets.searchable_combo import SearchableComboBox
from widgets.branch_selector import BranchSelector
from widgets.commits_list import CommitsListWidget, Commit
from widgets.log_viewer import LogViewer
from widgets.settings_dialog import SettingsDialog, THEMES


class CherryPickWorker(QThread):
    progress = pyqtSignal(str, str)
    finished = pyqtSignal(dict)

    def __init__(self, git_ops: GitOps, commits: List[GitCommit], branches: List[str], remote: str):
        super().__init__()
        self.git_ops = git_ops
        self.commits = commits
        self.branches = branches
        self.remote = remote
        self._is_paused = False
        self._should_stop = False
        self._waiting_for_continue = False

    def run(self):
        results = {"success": 0, "failed": 0, "skipped": 0}

        for i, branch in enumerate(self.branches, 1):
            if self._should_stop:
                break

            self.progress.emit("info", f"[{i}/{len(self.branches)}] Processing branch: {branch}")
            result = self._process_branch(branch)

            if result == "success":
                results["success"] += 1
                self.progress.emit("success", f"===== Branch {branch} completed =====")
            elif result == "skip":
                results["skipped"] += 1
                self.progress.emit("warning", f"===== Branch {branch} skipped =====")
            else:
                results["failed"] += 1
                self.progress.emit("error", f"===== Branch {branch} failed =====")

            self.progress.emit("separator", "")

        self.finished.emit(results)

    def _process_branch(self, branch: str) -> str:
        self.progress.emit("debug", f"Executing: git checkout {branch}")
        result = self.git_ops.checkout(branch)
        if not result.success:
            self.progress.emit("error", f"Checkout failed: {result.message}")
            return "fail"
        self.progress.emit("success", "Branch switched successfully")

        self.progress.emit("debug", f"Executing: git pull {self.remote} {branch}")
        result = self.git_ops.pull(self.remote, branch)
        if not result.success:
            self.progress.emit("warning", f"Pull warning: {result.message}")
        else:
            self.progress.emit("success", "Pulled latest code")

        self.progress.emit("info", f"Starting cherry-pick {len(self.commits)} commit(s)")

        for j, commit in enumerate(self.commits, 1):
            if self._should_stop:
                return "skip"

            self.progress.emit("debug", f"[{j}/{len(self.commits)}] cherry-pick {commit.sha[:8]}")
            self.progress.emit("debug", f"    Executing: git cherry-pick {commit.sha[:8]}")

            result = self.git_ops.cherry_pick(commit.sha)

            if result.success:
                self.progress.emit("success", f"    cherry-pick success: {commit.message}")
            elif result.has_conflict:
                self.progress.emit("error", f"    Conflict detected!")
                self.progress.emit("warning", "    Conflict files:")
                for f in result.conflict_files:
                    self.progress.emit("warning", f"      - {f}")
                self.progress.emit("info", "    Please resolve conflicts in IntelliJ IDEA")
                self.progress.emit("info", "    Click [Continue] after resolving")

                self._waiting_for_continue = True
                self._is_paused = True
                while self._is_paused and not self._should_stop:
                    time.sleep(0.1)
                self._waiting_for_continue = False

                if self._should_stop:
                    self.git_ops.abort_cherry_pick()
                    return "skip"
            else:
                self.progress.emit("error", f"    cherry-pick failed: {result.message}")
                self._clean_git_state()
                return "fail"

        is_clean, msg = self.git_ops.verify_clean_state()
        if not is_clean:
            self.progress.emit("warning", f"Git state not clean: {msg}")
            self._clean_git_state()

        self.progress.emit("debug", f"Executing: git push {self.remote} {branch}")
        result = self.git_ops.push(self.remote, branch)
        if not result.success:
            self.progress.emit("error", f"Push failed: {result.message}")
            return "fail"
        self.progress.emit("success", "Pushed to remote successfully")

        return "success"

    def _clean_git_state(self):
        if self.git_ops.is_cherry_pick_in_progress():
            self.progress.emit("debug", "Cleaning cherry-pick state...")
            self.git_ops.abort_cherry_pick()

    def pause(self):
        self._is_paused = True

    def resume(self):
        self._is_paused = False

    def stop(self):
        self._should_stop = True
        self._is_paused = False

    def is_waiting(self) -> bool:
        return self._waiting_for_continue


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.config = Config()
        self.git_ops: Optional[GitOps] = None
        self.worker: Optional[CherryPickWorker] = None

        self._setup_window()
        self._setup_menu_bar()
        self._setup_ui()
        self._load_stylesheet()
        self._connect_signals()
        self._load_initial_data()

    def _setup_window(self):
        self.setWindowTitle("Cherry-Pick Batch Tool")
        self.setMinimumSize(1200, 800)
        self.resize(1300, 850)

    def _setup_menu_bar(self):
        menubar = self.menuBar()
        
        settings_menu = menubar.addMenu("Settings")
        
        themes_menu = settings_menu.addMenu("Theme")
        theme_group = QActionGroup(self)
        theme_group.setExclusive(True)
        
        for theme_id, theme_name, _, _ in THEMES:
            action = QAction(theme_name, self)
            action.setCheckable(True)
            action.setChecked(theme_id == self.config.theme)
            action.triggered.connect(lambda checked, t=theme_id: self._change_theme(t))
            theme_group.addAction(action)
            themes_menu.addAction(action)
        
        self._theme_actions = list(theme_group.actions())
        
        settings_menu.addSeparator()
        
        preferences_action = QAction("Preferences...", self)
        preferences_action.triggered.connect(self._show_settings_dialog)
        settings_menu.addAction(preferences_action)
        
        help_menu = menubar.addMenu("Help")
        
        about_action = QAction("About", self)
        about_action.triggered.connect(self._show_about)
        help_menu.addAction(about_action)

    def _change_theme(self, theme_id: str):
        self.config.theme = theme_id
        self._apply_theme(theme_id)
        for i, action in enumerate(self._theme_actions):
            action.setChecked(THEMES[i][0] == theme_id)

    def _show_settings_dialog(self):
        dialog = SettingsDialog(
            self.config, 
            parent=self,
            on_theme_changed=self._change_theme
        )
        dialog.exec()
        
        for i, action in enumerate(self._theme_actions):
            action.setChecked(THEMES[i][0] == self.config.theme)
        
        self.branch_selector.set_favorites(self.config.favorite_branches)

    def _show_about(self):
        QMessageBox.about(
            self,
            "About Cherry-Pick Batch Tool",
            "<h3>Cherry-Pick Batch Tool</h3>"
            "<p>Version 1.0</p>"
            "<p>A tool for batch cherry-picking commits across multiple branches.</p>"
            "<p>Features:</p>"
            "<ul>"
            "<li>Multi-branch cherry-pick support</li>"
            "<li>Conflict detection and resolution</li>"
            "<li>Multiple theme support</li>"
            "<li>Auto-save last used settings</li>"
            "</ul>"
        )

    def _load_stylesheet(self):
        theme = self.config.theme
        self._apply_theme(theme)

    def _apply_theme(self, theme: str):
        style_file = f"{theme}_theme.qss"
        style_path = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            "styles", style_file
        )
        if os.path.exists(style_path):
            with open(style_path, "r", encoding="utf-8") as f:
                self.setStyleSheet(f.read())

    def _setup_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(16, 16, 16, 16)
        main_layout.setSpacing(12)

        header_layout = QHBoxLayout()
        header = QLabel("Cherry-Pick Batch Tool")
        header.setFont(QFont("Segoe UI", 20, QFont.Weight.Bold))
        header_layout.addWidget(header)

        header_layout.addStretch()

        main_layout.addLayout(header_layout)

        repo_frame = self._create_repo_frame()
        main_layout.addWidget(repo_frame)

        vertical_splitter = QSplitter(Qt.Orientation.Vertical)
        vertical_splitter.setHandleWidth(8)
        vertical_splitter.setChildrenCollapsible(False)

        content_splitter = QSplitter(Qt.Orientation.Horizontal)
        content_splitter.setHandleWidth(12)
        content_splitter.setChildrenCollapsible(False)

        left_panel = self._create_left_panel()
        left_panel.setMinimumWidth(250)
        content_splitter.addWidget(left_panel)

        right_panel = self._create_right_panel()
        right_panel.setMinimumWidth(300)
        content_splitter.addWidget(right_panel)

        content_splitter.setStretchFactor(0, 1)
        content_splitter.setStretchFactor(1, 1)

        vertical_splitter.addWidget(content_splitter)

        control_frame = self._create_control_frame()
        vertical_splitter.addWidget(control_frame)

        log_frame = self._create_log_frame()
        vertical_splitter.addWidget(log_frame)

        vertical_splitter.setSizes([450, 60, 250])

        main_layout.addWidget(vertical_splitter, stretch=1)

    def _create_repo_frame(self) -> QFrame:
        frame = QFrame()
        frame.setObjectName("repoFrame")
        layout = QHBoxLayout(frame)
        layout.setContentsMargins(8, 8, 8, 8)

        label = QLabel("Repository:")
        label.setStyleSheet("font-weight: bold;")
        layout.addWidget(label)

        self.repo_combo = QComboBox()
        self.repo_combo.setEditable(True)
        self.repo_combo.lineEdit().setPlaceholderText("Select repository...")
        self.repo_combo.currentTextChanged.connect(self._on_repo_changed)
        layout.addWidget(self.repo_combo, stretch=1)

        browse_btn = QPushButton("Browse")
        browse_btn.setProperty("buttonType", "small")
        browse_btn.clicked.connect(self._browse_repo)
        layout.addWidget(browse_btn)

        fetch_btn = QPushButton("Fetch")
        fetch_btn.setProperty("buttonType", "small")
        fetch_btn.clicked.connect(self._fetch_branches)
        layout.addWidget(fetch_btn)

        return frame

    def _create_left_panel(self) -> QWidget:
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        source_group = QGroupBox("Source Branch")
        source_layout = QVBoxLayout(source_group)
        source_layout.setContentsMargins(12, 16, 12, 12)
        source_layout.setSpacing(8)

        self.source_branch_combo = SearchableComboBox(placeholder="Search and select source branch...")
        self.source_branch_combo.selectionChanged.connect(self._on_source_branch_changed)
        source_layout.addWidget(self.source_branch_combo)

        layout.addWidget(source_group)

        commits_group = QGroupBox("Commits")
        commits_layout = QVBoxLayout(commits_group)
        commits_layout.setContentsMargins(12, 16, 12, 12)
        commits_layout.setSpacing(8)

        self.commits_list = CommitsListWidget()
        self.commits_list.selectionChanged.connect(self._on_commits_changed)
        commits_layout.addWidget(self.commits_list)

        layout.addWidget(commits_group, stretch=1)

        return panel

    def _create_right_panel(self) -> QWidget:
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        target_group = QGroupBox("Target Branches")
        target_layout = QVBoxLayout(target_group)
        target_layout.setContentsMargins(12, 16, 12, 12)
        target_layout.setSpacing(8)

        self.branch_selector = BranchSelector()
        self.branch_selector.selectionChanged.connect(self._on_target_branches_changed)
        target_layout.addWidget(self.branch_selector)

        layout.addWidget(target_group, stretch=1)

        return panel

    def _create_control_frame(self) -> QFrame:
        frame = QFrame()
        frame.setObjectName("controlFrame")
        layout = QHBoxLayout(frame)
        layout.setContentsMargins(12, 8, 12, 8)

        self.start_btn = QPushButton("▶ Start")
        self.start_btn.setProperty("buttonType", "success")
        self.start_btn.setMinimumWidth(100)
        self.start_btn.clicked.connect(self._start_cherry_pick)
        layout.addWidget(self.start_btn)

        self.cancel_btn = QPushButton("■ Cancel")
        self.cancel_btn.setEnabled(False)
        self.cancel_btn.setMinimumWidth(100)
        self.cancel_btn.clicked.connect(self._cancel_operation)
        layout.addWidget(self.cancel_btn)

        layout.addSpacing(20)

        self.continue_btn = QPushButton("▶ Continue")
        self.continue_btn.setProperty("buttonType", "warning")
        self.continue_btn.setVisible(False)
        self.continue_btn.clicked.connect(self._continue_after_conflict)
        layout.addWidget(self.continue_btn)

        self.skip_btn = QPushButton("⏭ Skip")
        self.skip_btn.setProperty("buttonType", "flat")
        self.skip_btn.setVisible(False)
        self.skip_btn.clicked.connect(self._skip_current_branch)
        layout.addWidget(self.skip_btn)

        self.abort_btn = QPushButton("✕ Abort")
        self.abort_btn.setProperty("buttonType", "danger")
        self.abort_btn.setVisible(False)
        self.abort_btn.clicked.connect(self._abort_operation)
        layout.addWidget(self.abort_btn)

        layout.addStretch()

        self.status_label = QLabel("Ready")
        self.status_label.setStyleSheet("color: #9e9e9e; font-size: 13px;")
        layout.addWidget(self.status_label)

        return frame

    def _create_log_frame(self) -> QFrame:
        frame = QFrame()
        frame.setObjectName("logFrame")
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(0, 0, 0, 0)

        self.log_viewer = LogViewer()
        layout.addWidget(self.log_viewer)

        return frame

    def _connect_signals(self):
        pass

    def _load_initial_data(self):
        if self.config.default_repo:
            self._init_git_ops(self.config.default_repo)

    def _browse_repo(self):
        repo_path = QFileDialog.getExistingDirectory(
            self, "Select Git Repository"
        )
        if repo_path:
            self._init_git_ops(repo_path)
            self._update_repo_combo(repo_path)

    def _update_repo_combo(self, repo_path: str):
        current_items = [self.repo_combo.itemText(i) for i in range(self.repo_combo.count())]
        if repo_path not in current_items:
            self.repo_combo.insertItem(0, repo_path)
        self.repo_combo.setCurrentText(repo_path)

    def _on_repo_changed(self, text: str):
        if text and text != self.config.default_repo:
            self._init_git_ops(text)

    def _init_git_ops(self, repo_path: str):
        try:
            self.git_ops = GitOps(repo_path)
            self.config.default_repo = repo_path
            self._load_branches()
            self.log_viewer.info(f"Repository loaded: {repo_path}")
        except ValueError as e:
            self.log_viewer.error(str(e))

    def _load_branches(self):
        if not self.git_ops:
            return

        branches = self.git_ops.get_remote_branches()
        self.source_branch_combo.set_options(branches)
        self.branch_selector.set_branches(branches)
        self.branch_selector.set_favorites(self.config.favorite_branches)

        last_source = self.config.last_source_branch
        if last_source and last_source in branches:
            self.source_branch_combo.set_selected(last_source)
            self._refresh_commits()

        last_targets = self.config.last_target_branches
        valid_targets = [b for b in last_targets if b in branches]
        if valid_targets:
            self.branch_selector.set_selected(valid_targets)

    def _on_source_branch_changed(self, branch: str):
        self.config.last_source_branch = branch
        self._refresh_commits()

    def _on_target_branches_changed(self, branches: List[str]):
        self.config.last_target_branches = branches

    def _on_commits_changed(self, commits: List[Commit]):
        shas = [c.sha for c in commits]
        self.config.last_selected_commits = shas

    def _fetch_branches(self):
        if not self.git_ops:
            return

        self.log_viewer.info("Fetching remote branches...")
        result = self.git_ops.fetch(self.config.remote)
        if result.success:
            self.log_viewer.success("Fetch completed")
            self._load_branches()
        else:
            self.log_viewer.error(f"Fetch failed: {result.message}")

    def _refresh_commits(self):
        if not self.git_ops:
            return

        branch = self.source_branch_combo.get_selected()
        if not branch:
            return

        commits = self.git_ops.get_commits(branch, self.config.commit_count)
        widget_commits = [Commit(sha=c.sha, message=c.message) for c in commits]
        self.commits_list.set_commits(widget_commits)
        self.log_viewer.debug(f"Loaded {len(commits)} commits from {branch}")

    def _start_cherry_pick(self):
        if not self.git_ops:
            return

        commits = self.commits_list.get_selected()
        branches = self.branch_selector.get_selected()

        if not commits:
            self.log_viewer.error("No commits selected!")
            return

        if not branches:
            self.log_viewer.error("No target branches selected!")
            return

        git_commits = [GitCommit(sha=c.sha, message=c.message) for c in commits]

        self._set_ui_running(True)
        self._show_conflict_buttons(False)

        self.log_viewer.header("Starting Batch Cherry-Pick")
        self.log_viewer.info(f"Source branch: {self.source_branch_combo.get_selected()}")
        self.log_viewer.info(f"Selected commits: {len(commits)}")
        self.log_viewer.info(f"Target branches: {len(branches)}")
        self.log_viewer.separator()

        self.worker = CherryPickWorker(
            self.git_ops, git_commits, branches, self.config.remote
        )
        self.worker.progress.connect(self._on_worker_progress)
        self.worker.finished.connect(self._on_worker_finished)
        self.worker.start()

    def _on_worker_progress(self, level: str, message: str):
        if level == "info":
            self.log_viewer.info(message)
        elif level == "success":
            self.log_viewer.success(message)
        elif level == "error":
            self.log_viewer.error(message)
        elif level == "warning":
            self.log_viewer.warning(message)
        elif level == "debug":
            self.log_viewer.debug(message)
        elif level == "separator":
            self.log_viewer.separator()
        elif level == "header":
            self.log_viewer.header(message)

        if self.worker and self.worker.is_waiting():
            self._show_conflict_buttons(True)
            self.status_label.setText("Waiting for conflict resolution...")
        else:
            self._show_conflict_buttons(False)

    def _on_worker_finished(self, results: dict):
        self.log_viewer.header("Batch Cherry-Pick Completed")
        self.log_viewer.info("Statistics:")
        self.log_viewer.info(f"  Success: {results['success']} branch(es)")
        self.log_viewer.info(f"  Failed: {results['failed']} branch(es)")
        self.log_viewer.info(f"  Skipped: {results['skipped']} branch(es)")

        self._set_ui_running(False)
        self.worker = None

    def _continue_after_conflict(self):
        if not self.git_ops:
            return

        self.log_viewer.info("Checking if conflicts are resolved...")
        has_conflict, _ = self.git_ops.check_conflict()

        if has_conflict:
            self.log_viewer.error("Conflicts still exist! Please resolve them first.")
            return

        self.log_viewer.debug("Executing: git cherry-pick --continue")
        result = self.git_ops.continue_cherry_pick()

        if result.success:
            self.log_viewer.success("Conflicts resolved, cherry-pick continued")
            if self.worker:
                self.worker.resume()
        else:
            self.log_viewer.error(f"Continue failed: {result.message}")

    def _skip_current_branch(self):
        if self.worker:
            self.worker.stop()
        self.log_viewer.info("Skipping current branch...")

    def _abort_operation(self):
        if self.worker:
            self.worker.stop()
        if self.git_ops:
            self.git_ops.abort_cherry_pick()
        self.log_viewer.warning("Operation aborted")

    def _cancel_operation(self):
        if self.worker:
            self.worker.stop()
        self.log_viewer.warning("Operation cancelled by user")

    def _show_conflict_buttons(self, show: bool):
        self.continue_btn.setVisible(show)
        self.skip_btn.setVisible(show)
        self.abort_btn.setVisible(show)

    def _set_ui_running(self, running: bool):
        self.start_btn.setEnabled(not running)
        self.cancel_btn.setEnabled(running)
        if not running:
            self._show_conflict_buttons(False)
            self.status_label.setText("Ready")
