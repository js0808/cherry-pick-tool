import threading
import time
from datetime import datetime
from typing import List, Optional, Set, Callable

import customtkinter as ctk
from tkinter import filedialog

from config import Config
from git_ops import Commit, GitOps, GitResult


class SearchableDropdown:
    def __init__(
        self,
        parent: ctk.CTkFrame,
        placeholder: str = "Search...",
        on_select: Optional[Callable[[str], None]] = None,
    ):
        self.parent = parent
        self.placeholder = placeholder
        self.on_select = on_select
        self.all_options: List[str] = []
        self.filtered_options: List[str] = []
        self.selected_option: str = ""
        self.dropdown_window: Optional[ctk.CTkToplevel] = None
        self.is_dropdown_open = False
        self._search_after_id = None
        self._search_delay = 300

        self._create_widgets()

    def _create_widgets(self):
        self.container = ctk.CTkFrame(self.parent, fg_color="transparent")
        self.container.pack(fill="x", padx=5, pady=5)

        self.entry = ctk.CTkEntry(
            self.container,
            placeholder_text=self.placeholder,
        )
        self.entry.pack(side="left", fill="x", expand=True)
        self.entry.bind("<KeyRelease>", self._on_key_release)
        self.entry.bind("<FocusIn>", self._on_focus_in)
        self.entry.bind("<Down>", self._on_down_key)

        self.dropdown_btn = ctk.CTkButton(
            self.container,
            text="▼",
            width=30,
            command=self._toggle_dropdown,
        )
        self.dropdown_btn.pack(side="right", padx=(5, 0))

    def set_options(self, options: List[str]):
        self.all_options = options
        self.filtered_options = options
        if self.is_dropdown_open:
            self._update_dropdown_list()

    def set_selected(self, option: str):
        self.selected_option = option
        self.entry.delete(0, "end")
        self.entry.insert(0, option)

    def get_selected(self) -> str:
        return self.selected_option

    def _on_key_release(self, event):
        if self._search_after_id:
            self.parent.after_cancel(self._search_after_id)
        self._search_after_id = self.parent.after(
            self._search_delay, self._do_filter
        )

    def _do_filter(self):
        self._search_after_id = None
        keyword = self.entry.get()
        if keyword != self.selected_option:
            self._filter_options(keyword)
            if not self.is_dropdown_open:
                self._show_dropdown()

    def _on_focus_in(self, event):
        if not self.is_dropdown_open:
            self._show_dropdown()

    def _on_down_key(self, event):
        if not self.is_dropdown_open:
            self._show_dropdown()

    def _filter_options(self, keyword: str):
        if not keyword:
            self.filtered_options = self.all_options
        else:
            keyword_lower = keyword.lower()
            self.filtered_options = [
                opt for opt in self.all_options
                if keyword_lower in opt.lower()
            ]
        self._update_dropdown_list()

    def _toggle_dropdown(self):
        if self.is_dropdown_open:
            self._hide_dropdown()
        else:
            self._show_dropdown()

    def _show_dropdown(self):
        if self.dropdown_window is not None:
            return

        self.dropdown_window = ctk.CTkToplevel(self.parent)
        self.dropdown_window.overrideredirect(True)
        self.dropdown_window.attributes("-topmost", True)

        entry_x = self.entry.winfo_rootx()
        entry_y = self.entry.winfo_rooty()
        entry_width = self.entry.winfo_width()
        entry_height = self.entry.winfo_height()

        self.dropdown_window.geometry(f"{entry_width}x300+{entry_x}+{entry_y + entry_height}")

        self.scrollable_frame = ctk.CTkScrollableFrame(
            self.dropdown_window,
            label_text="",
        )
        self.scrollable_frame.pack(fill="both", expand=True)

        self._update_dropdown_list()

        self.dropdown_window.bind("<FocusOut>", self._on_dropdown_focus_out)
        self.dropdown_window.focus_set()
        self.is_dropdown_open = True

    def _hide_dropdown(self):
        if self.dropdown_window is not None:
            self.dropdown_window.destroy()
            self.dropdown_window = None
            self.is_dropdown_open = False

    def _update_dropdown_list(self):
        if self.dropdown_window is None or not hasattr(self, 'scrollable_frame'):
            return

        for widget in self.scrollable_frame.winfo_children():
            widget.destroy()

        for option in self.filtered_options:
            is_selected = option == self.selected_option
            btn = ctk.CTkButton(
                self.scrollable_frame,
                text=option,
                fg_color="gray" if is_selected else "transparent",
                text_color="white" if is_selected else ("black", "white"),
                hover_color="gray",
                anchor="w",
                command=lambda o=option: self._select_option(o),
            )
            btn.pack(fill="x", padx=2, pady=1)

    def _select_option(self, option: str):
        self.selected_option = option
        self.entry.delete(0, "end")
        self.entry.insert(0, option)
        self._hide_dropdown()
        if self.on_select:
            self.on_select(option)

    def _on_dropdown_focus_out(self, event):
        self.parent.after(100, self._check_hide_dropdown)

    def _check_hide_dropdown(self):
        if self.dropdown_window is not None:
            try:
                focus_widget = self.dropdown_window.focus_get()
                if focus_widget is None or focus_widget not in [self.dropdown_window, self.entry]:
                    self._hide_dropdown()
            except Exception:
                self._hide_dropdown()


class SelectedTagsFrame:
    def __init__(
        self,
        parent: ctk.CTkFrame,
        on_remove: Optional[Callable[[str], None]] = None,
    ):
        self.parent = parent
        self.on_remove = on_remove
        self.tags: Set[str] = set()
        self.tag_buttons: dict = {}

        self._create_widgets()

    def _create_widgets(self):
        self.container = ctk.CTkFrame(self.parent, fg_color="transparent")
        self.container.pack(fill="x", padx=5, pady=5)

        self.tags_frame = ctk.CTkFrame(self.container, fg_color="transparent")
        self.tags_frame.pack(fill="x")

    def add_tag(self, tag: str):
        if tag in self.tags:
            return
        self.tags.add(tag)
        self._render_tags()

    def remove_tag(self, tag: str):
        if tag not in self.tags:
            return
        self.tags.remove(tag)
        self._render_tags()
        if self.on_remove:
            self.on_remove(tag)

    def clear_all(self):
        self.tags.clear()
        self._render_tags()

    def set_tags(self, tags: List[str]):
        self.tags = set(tags)
        self._render_tags()

    def get_tags(self) -> List[str]:
        return list(self.tags)

    def has_tag(self, tag: str) -> bool:
        return tag in self.tags

    def _render_tags(self):
        for widget in self.tags_frame.winfo_children():
            widget.destroy()

        if not self.tags:
            empty_label = ctk.CTkLabel(
                self.tags_frame,
                text="No branches selected",
                text_color="gray",
            )
            empty_label.pack(side="left", padx=5)
            return

        sorted_tags = sorted(self.tags)
        for i, tag in enumerate(sorted_tags):
            tag_display = tag if len(tag) <= 20 else f"{tag[:17]}..."
            btn = ctk.CTkButton(
                self.tags_frame,
                text=f"× {tag_display}",
                width=len(tag_display) * 8 + 30,
                height=26,
                fg_color=("gray70", "gray30"),
                hover_color=("gray60", "gray40"),
                text_color=("black", "white"),
                font=ctk.CTkFont(size=12),
                command=lambda t=tag: self.remove_tag(t),
            )
            btn.pack(side="left", padx=2, pady=2)


class BranchSelector:
    def __init__(
        self,
        parent: ctk.CTkFrame,
        on_change: Optional[Callable[[List[str]], None]] = None,
    ):
        self.parent = parent
        self.on_change = on_change
        self.all_branches: List[str] = []
        self.selected_branches: Set[str] = set()
        self.checkbox_vars: dict = {}
        self._search_after_id = None
        self._search_delay = 300

        self._create_widgets()

    def _create_widgets(self):
        search_frame = ctk.CTkFrame(self.parent, fg_color="transparent")
        search_frame.pack(fill="x", padx=5, pady=5)

        self.search_entry = ctk.CTkEntry(
            search_frame,
            placeholder_text="Search branches...",
        )
        self.search_entry.pack(side="left", fill="x", expand=True)
        self.search_entry.bind("<KeyRelease>", self._on_search)

        select_all_btn = ctk.CTkButton(
            search_frame,
            text="All",
            width=50,
            command=self._select_all_filtered,
        )
        select_all_btn.pack(side="right", padx=(5, 0))

        selected_frame = ctk.CTkFrame(self.parent)
        selected_frame.pack(fill="x", padx=5, pady=5)

        selected_header = ctk.CTkFrame(selected_frame, fg_color="transparent")
        selected_header.pack(fill="x", padx=5, pady=5)

        self.selected_label = ctk.CTkLabel(
            selected_header,
            text="Selected: 0",
            font=ctk.CTkFont(size=12, weight="bold"),
        )
        self.selected_label.pack(side="left")

        clear_btn = ctk.CTkButton(
            selected_header,
            text="Clear",
            width=50,
            command=self._clear_all,
        )
        clear_btn.pack(side="right")

        self.selected_tags = SelectedTagsFrame(
            selected_frame,
            on_remove=self._on_tag_removed,
        )
        self.selected_tags.container.pack(fill="x")

        options_label = ctk.CTkLabel(
            self.parent,
            text="Available Branches:",
            font=ctk.CTkFont(size=12),
        )
        options_label.pack(anchor="w", padx=5, pady=(10, 5))

        self.options_frame = ctk.CTkScrollableFrame(self.parent, label_text="")
        self.options_frame.pack(fill="both", expand=True, padx=5, pady=5)

    def set_branches(self, branches: List[str]):
        self.all_branches = branches
        self._render_options(branches)

    def set_selected(self, branches: List[str]):
        self.selected_branches = set(branches)
        self.selected_tags.set_tags(branches)
        self._update_checkboxes()
        self._update_selected_label()

    def get_selected(self) -> List[str]:
        return list(self.selected_branches)

    def _on_search(self, event):
        if self._search_after_id:
            self.parent.after_cancel(self._search_after_id)
        self._search_after_id = self.parent.after(
            self._search_delay, self._do_search
        )

    def _do_search(self):
        self._search_after_id = None
        keyword = self.search_entry.get()
        if not keyword:
            filtered = self.all_branches
        else:
            keyword_lower = keyword.lower()
            filtered = [
                b for b in self.all_branches
                if keyword_lower in b.lower()
            ]
        self._render_options(filtered)

    def _render_options(self, branches: List[str]):
        for widget in self.options_frame.winfo_children():
            widget.destroy()
        self.checkbox_vars.clear()

        for branch in branches:
            var = ctk.BooleanVar(value=branch in self.selected_branches)
            cb = ctk.CTkCheckBox(
                self.options_frame,
                text=branch,
                variable=var,
                command=lambda b=branch, v=var: self._on_checkbox_toggle(b, v),
            )
            cb.pack(anchor="w", padx=5, pady=2)
            self.checkbox_vars[branch] = var

    def _on_checkbox_toggle(self, branch: str, var: ctk.BooleanVar):
        if var.get():
            self.selected_branches.add(branch)
            self.selected_tags.add_tag(branch)
        else:
            self.selected_branches.discard(branch)
            self.selected_tags.remove_tag(branch)
        self._update_selected_label()
        if self.on_change:
            self.on_change(list(self.selected_branches))

    def _on_tag_removed(self, branch: str):
        self.selected_branches.discard(branch)
        if branch in self.checkbox_vars:
            self.checkbox_vars[branch].set(False)
        self._update_selected_label()
        if self.on_change:
            self.on_change(list(self.selected_branches))

    def _update_checkboxes(self):
        for branch, var in self.checkbox_vars.items():
            var.set(branch in self.selected_branches)

    def _update_selected_label(self):
        count = len(self.selected_branches)
        self.selected_label.configure(text=f"Selected: {count}")

    def _select_all_filtered(self):
        keyword = self.search_entry.get()
        if not keyword:
            filtered = self.all_branches
        else:
            keyword_lower = keyword.lower()
            filtered = [
                b for b in self.all_branches
                if keyword_lower in b.lower()
            ]

        for branch in filtered:
            self.selected_branches.add(branch)
            if branch in self.checkbox_vars:
                self.checkbox_vars[branch].set(True)

        self.selected_tags.set_tags(list(self.selected_branches))
        self._update_selected_label()
        if self.on_change:
            self.on_change(list(self.selected_branches))

    def _clear_all(self):
        self.selected_branches.clear()
        self.selected_tags.clear_all()
        for var in self.checkbox_vars.values():
            var.set(False)
        self._update_selected_label()
        if self.on_change:
            self.on_change([])


class ResizablePanels:
    def __init__(
        self,
        parent: ctk.CTkFrame,
        left_ratio: float = 0.5,
        min_ratio: float = 0.2,
        max_ratio: float = 0.8,
    ):
        self.parent = parent
        self.left_ratio = left_ratio
        self.min_ratio = min_ratio
        self.max_ratio = max_ratio
        self.drag_start_x = 0
        self.drag_start_ratio = 0.5

        self._create_widgets()

    def _create_widgets(self):
        self.container = ctk.CTkFrame(self.parent, fg_color="transparent")
        self.container.pack(fill="both", expand=True)

        self.left_panel = ctk.CTkFrame(self.container)
        self.left_panel.pack(side="left", fill="both", expand=True)

        self.separator = ctk.CTkFrame(
            self.container,
            width=6,
            fg_color=("gray70", "gray30"),
            cursor="sb_h_double_arrow",
        )
        self.separator.pack(side="left", fill="y")
        self.separator.bind("<Button-1>", self._on_drag_start)
        self.separator.bind("<B1-Motion>", self._on_drag_motion)
        self.separator.bind("<ButtonRelease-1>", self._on_drag_end)

        self.right_panel = ctk.CTkFrame(self.container)
        self.right_panel.pack(side="right", fill="both", expand=True)

    def _on_drag_start(self, event):
        self.drag_start_x = event.x_root
        self.drag_start_ratio = self.left_ratio

    def _on_drag_motion(self, event):
        delta_x = event.x_root - self.drag_start_x
        total_width = self.container.winfo_width()
        if total_width > 0:
            delta_ratio = delta_x / total_width
            new_ratio = self.drag_start_ratio + delta_ratio
            new_ratio = max(self.min_ratio, min(self.max_ratio, new_ratio))
            self.left_ratio = new_ratio

    def _on_drag_end(self, event):
        pass


class CherryPickApp:
    def __init__(self):
        self.config = Config()
        self.git_ops: Optional[GitOps] = None
        self.is_running = False
        self.is_paused = False
        self.should_stop = False
        self.current_thread: Optional[threading.Thread] = None

        self._setup_window()
        self._setup_styles()
        self._create_widgets()
        self._load_initial_data()

    def _setup_window(self):
        self.app = ctk.CTk()
        self.app.title("Cherry-Pick Batch Tool")
        self.app.geometry("1300x850")
        self.app.minsize(1100, 700)

    def _setup_styles(self):
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

    def _create_widgets(self):
        self._create_header()
        self._create_repo_frame()
        self._create_main_frame()
        self._create_bottom_area()

    def _create_bottom_area(self):
        self.bottom_container = ctk.CTkFrame(self.app, fg_color="transparent")
        self.bottom_container.pack(fill="both", expand=True, padx=10, pady=5)

        self._create_control_frame()
        self._create_horizontal_separator()
        self._create_log_frame()

    def _create_horizontal_separator(self):
        self.h_separator = ctk.CTkFrame(
            self.bottom_container,
            height=6,
            fg_color=("gray70", "gray30"),
            cursor="sb_v_double_arrow",
        )
        self.h_separator.pack(fill="x", pady=2)
        self.h_separator.bind("<Button-1>", self._on_h_separator_click)
        self.h_separator.bind("<B1-Motion>", self._on_h_separator_drag)
        self.h_separator_drag_start_y = 0
        self.h_separator_drag_start_height = 200

    def _on_h_separator_click(self, event):
        self.h_separator_drag_start_y = event.y_root
        self.h_separator_drag_start_height = self.log_frame.winfo_height()

    def _on_h_separator_drag(self, event):
        delta_y = event.y_root - self.h_separator_drag_start_y
        new_height = self.h_separator_drag_start_height - delta_y
        new_height = max(100, min(500, new_height))
        self.log_frame.configure(height=new_height)

    def _create_header(self):
        header_frame = ctk.CTkFrame(self.app, height=50)
        header_frame.pack(fill="x", padx=10, pady=(10, 5))

        title = ctk.CTkLabel(
            header_frame,
            text="Cherry-Pick Batch Tool",
            font=ctk.CTkFont(size=20, weight="bold"),
        )
        title.pack(side="left", padx=10, pady=10)

    def _create_repo_frame(self):
        repo_frame = ctk.CTkFrame(self.app)
        repo_frame.pack(fill="x", padx=10, pady=5)

        repo_label = ctk.CTkLabel(repo_frame, text="Repository:", font=ctk.CTkFont(size=14))
        repo_label.pack(side="left", padx=(10, 5), pady=10)

        self.repo_combo = ctk.CTkComboBox(
            repo_frame,
            values=[self.config.default_repo],
            width=600,
            command=self._on_repo_selected,
        )
        self.repo_combo.set(self.config.default_repo or "Select repository...")
        self.repo_combo.pack(side="left", padx=5, pady=10, fill="x", expand=True)

        browse_btn = ctk.CTkButton(
            repo_frame, text="Browse", width=80, command=self._browse_repo
        )
        browse_btn.pack(side="left", padx=5, pady=10)

        self.fetch_btn = ctk.CTkButton(
            repo_frame, text="Fetch", width=80, command=self._fetch_branches
        )
        self.fetch_btn.pack(side="left", padx=5, pady=10)

    def _create_main_frame(self):
        main_frame = ctk.CTkFrame(self.app)
        main_frame.pack(fill="both", expand=True, padx=10, pady=5)

        self.resizable_panels = ResizablePanels(
            main_frame,
            left_ratio=self.config.panel_left_ratio,
        )

        self._create_source_frame(self.resizable_panels.left_panel)
        self._create_target_frame(self.resizable_panels.right_panel)

    def _create_source_frame(self, parent):
        source_frame = ctk.CTkFrame(parent)
        source_frame.pack(fill="both", expand=True, padx=5, pady=5)

        branch_label = ctk.CTkLabel(
            source_frame, text="Source Branch:", font=ctk.CTkFont(size=14, weight="bold")
        )
        branch_label.pack(anchor="w", padx=5, pady=(10, 5))

        self.source_branch_dropdown = SearchableDropdown(
            source_frame,
            placeholder="Search and select source branch...",
            on_select=self._on_source_branch_selected,
        )
        self.source_branch_dropdown.container.pack(fill="x", padx=5, pady=5)

        commits_header = ctk.CTkFrame(source_frame, fg_color="transparent")
        commits_header.pack(fill="x", padx=5, pady=(10, 5))

        commits_label = ctk.CTkLabel(
            commits_header, text="Commits:", font=ctk.CTkFont(size=14, weight="bold")
        )
        commits_label.pack(side="left")

        self.refresh_commits_btn = ctk.CTkButton(
            commits_header, text="Refresh", width=80, command=self._refresh_commits
        )
        self.refresh_commits_btn.pack(side="right")

        search_commits_frame = ctk.CTkFrame(source_frame, fg_color="transparent")
        search_commits_frame.pack(fill="x", padx=5, pady=5)

        self.commits_search_entry = ctk.CTkEntry(
            search_commits_frame,
            placeholder_text="Search commits...",
        )
        self.commits_search_entry.pack(side="left", fill="x", expand=True)
        self.commits_search_entry.bind("<KeyRelease>", self._on_commits_search)

        self.commits_frame = ctk.CTkScrollableFrame(source_frame, label_text="")
        self.commits_frame.pack(fill="both", expand=True, padx=5, pady=5)

        self.commit_checkboxes: List[tuple] = []
        self.all_commits: List[Commit] = []

    def _create_target_frame(self, parent):
        target_frame = ctk.CTkFrame(parent)
        target_frame.pack(fill="both", expand=True, padx=5, pady=5)

        branch_label = ctk.CTkLabel(
            target_frame, text="Target Branches:", font=ctk.CTkFont(size=14, weight="bold")
        )
        branch_label.pack(anchor="w", padx=5, pady=(10, 5))

        self.target_branch_selector = BranchSelector(
            target_frame,
            on_change=self._on_target_branches_change,
        )

    def _create_control_frame(self):
        control_frame = ctk.CTkFrame(self.bottom_container, height=40)
        control_frame.pack(fill="x", pady=(0, 0))
        control_frame.pack_propagate(False)

        self.start_btn = ctk.CTkButton(
            control_frame,
            text="Start",
            width=80,
            command=self._start_cherry_pick,
            fg_color="green",
            hover_color="darkgreen",
        )
        self.start_btn.pack(side="left", padx=10, pady=5)

        self.cancel_btn = ctk.CTkButton(
            control_frame,
            text="Cancel",
            width=70,
            command=self._cancel_operation,
            state="disabled",
        )
        self.cancel_btn.pack(side="left", padx=5, pady=5)

        self.continue_frame = ctk.CTkFrame(control_frame, fg_color="transparent")
        self.continue_frame.pack(side="left", padx=5, pady=5)

        self.continue_btn = ctk.CTkButton(
            self.continue_frame,
            text="Continue",
            width=80,
            command=self._continue_after_conflict,
            fg_color="orange",
            hover_color="darkorange",
        )

        self.skip_btn = ctk.CTkButton(
            self.continue_frame,
            text="Skip",
            width=60,
            command=self._skip_current_branch,
        )

        self.abort_btn = ctk.CTkButton(
            self.continue_frame,
            text="Abort",
            width=60,
            command=self._abort_cherry_pick,
            fg_color="red",
            hover_color="darkred",
        )

        status_frame = ctk.CTkFrame(control_frame, fg_color="transparent")
        status_frame.pack(side="right", padx=10, pady=5)

        self.status_label = ctk.CTkLabel(
            status_frame, text="Ready", font=ctk.CTkFont(size=13)
        )
        self.status_label.pack(side="right")

    def _create_log_frame(self):
        self.log_frame = ctk.CTkFrame(self.bottom_container)
        self.log_frame.pack(fill="both", expand=True)

        log_header = ctk.CTkFrame(self.log_frame, fg_color="transparent")
        log_header.pack(fill="x", padx=5, pady=5)

        log_label = ctk.CTkLabel(
            log_header, text="Progress Log:", font=ctk.CTkFont(size=13, weight="bold")
        )
        log_label.pack(side="left")

        clear_log_btn = ctk.CTkButton(
            log_header,
            text="Clear",
            width=50,
            command=self._clear_log,
        )
        clear_log_btn.pack(side="right")

        self.log_text = ctk.CTkTextbox(self.log_frame)
        self.log_text.pack(fill="both", expand=True, padx=5, pady=(0, 5))

    def _clear_log(self):
        self.log_text.configure(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.configure(state="disabled")

    def _load_initial_data(self):
        if self.config.default_repo:
            self._init_git_ops(self.config.default_repo)

    def _browse_repo(self):
        repo_path = filedialog.askdirectory(title="Select Git Repository")
        if repo_path:
            self._init_git_ops(repo_path)
            self._update_repo_combo(repo_path)

    def _update_repo_combo(self, repo_path: str):
        recent = self.config.recent_repos
        if repo_path not in recent:
            recent.insert(0, repo_path)
        self.repo_combo.configure(values=recent)
        self.repo_combo.set(repo_path)

    def _on_repo_selected(self, choice: str):
        if choice and choice != self.config.default_repo:
            self._init_git_ops(choice)

    def _init_git_ops(self, repo_path: str):
        try:
            self.git_ops = GitOps(repo_path)
            self.config.default_repo = repo_path
            self._load_branches()
            self._log_info(f"Repository loaded: {repo_path}")
        except ValueError as e:
            self._log_error(str(e))

    def _load_branches(self):
        if not self.git_ops:
            return

        branches = self.git_ops.get_remote_branches()
        self.source_branch_dropdown.set_options(branches)
        self.target_branch_selector.set_branches(branches)

        last_source = self.config.last_source_branch
        if last_source and last_source in branches:
            self.source_branch_dropdown.set_selected(last_source)
            self._refresh_commits()

        last_targets = self.config.last_target_branches
        valid_targets = [b for b in last_targets if b in branches]
        if valid_targets:
            self.target_branch_selector.set_selected(valid_targets)

    def _on_source_branch_selected(self, branch: str):
        self.config.last_source_branch = branch
        self._refresh_commits()

    def _on_target_branches_change(self, branches: List[str]):
        self.config.last_target_branches = branches

    def _fetch_branches(self):
        if not self.git_ops:
            return

        self._log_info("Fetching remote branches...")
        result = self.git_ops.fetch(self.config.remote)
        if result.success:
            self._log_success("Fetch completed")
            self._load_branches()
        else:
            self._log_error(f"Fetch failed: {result.message}")

    def _refresh_commits(self):
        if not self.git_ops:
            return

        branch = self.source_branch_dropdown.get_selected()
        if not branch:
            return

        commits = self.git_ops.get_commits(branch, self.config.commit_count)
        self.all_commits = commits
        self._display_commits(commits)
        self._log_debug(f"Loaded {len(commits)} commits from {branch}")

    def _display_commits(self, commits: List[Commit]):
        for widget in self.commits_frame.winfo_children():
            widget.destroy()
        self.commit_checkboxes.clear()

        last_selected = self.config.last_selected_commits

        for commit in commits:
            is_selected = commit.sha in last_selected
            var = ctk.BooleanVar(value=is_selected)
            cb = ctk.CTkCheckBox(
                self.commits_frame,
                text=f"{commit.sha[:8]} - {commit.message}",
                variable=var,
            )
            cb.pack(anchor="w", padx=5, pady=2)
            self.commit_checkboxes.append((commit, var, cb))

    def _on_commits_search(self, event):
        if hasattr(self, '_commits_search_after_id') and self._commits_search_after_id:
            self.app.after_cancel(self._commits_search_after_id)
        self._commits_search_after_id = self.app.after(
            300, self._do_commits_search
        )

    def _do_commits_search(self):
        self._commits_search_after_id = None
        keyword = self.commits_search_entry.get()
        if not keyword:
            filtered = self.all_commits
        else:
            keyword_lower = keyword.lower()
            filtered = [
                c for c in self.all_commits
                if keyword_lower in c.message.lower() or keyword_lower in c.sha.lower()
            ]
        self._display_commits(filtered)

    def _start_cherry_pick(self):
        commits = self._get_selected_commits()
        branches = self.target_branch_selector.get_selected()

        if not commits:
            self._log_error("No commits selected!")
            return

        if not branches:
            self._log_error("No target branches selected!")
            return

        self._save_selected_commits(commits)

        self.is_running = True
        self.is_paused = False
        self.should_stop = False

        self._update_ui_for_running()
        self._show_conflict_buttons(False)

        self._log_header("Starting Batch Cherry-Pick")
        self._log_info(f"Source branch: {self.source_branch_dropdown.get_selected()}")
        self._log_info(f"Selected commits: {len(commits)}")
        self._log_info(f"Target branches: {len(branches)}")
        self._log_separator()

        self.current_thread = threading.Thread(
            target=self._run_cherry_pick,
            args=(commits, branches),
            daemon=True,
        )
        self.current_thread.start()

    def _save_selected_commits(self, commits: List[Commit]):
        sha_list = [c.sha for c in commits]
        self.config.last_selected_commits = sha_list

    def _get_selected_commits(self) -> List[Commit]:
        selected = []
        for commit, var, _ in self.commit_checkboxes:
            if var.get():
                selected.append(commit)
        return selected

    def _run_cherry_pick(self, commits: List[Commit], branches: List[str]):
        success_count = 0
        fail_count = 0
        skip_count = 0
        start_time = time.time()

        for i, branch in enumerate(branches, 1):
            if self.should_stop:
                break

            self._log_info(f"[{i}/{len(branches)}] Processing branch: {branch}")
            branch_result = self._process_branch(branch, commits)

            if branch_result == "success":
                success_count += 1
                self._log_success(f"===== Branch {branch} completed =====")
            elif branch_result == "skip":
                skip_count += 1
                self._log_warning(f"===== Branch {branch} skipped =====")
            else:
                fail_count += 1
                self._log_error(f"===== Branch {branch} failed =====")

            self._log_separator()

        elapsed = time.time() - start_time
        self._log_header("Batch Cherry-Pick Completed")
        self._log_info("Statistics:")
        self._log_info(f"  Success: {success_count} branch(es)")
        self._log_info(f"  Failed: {fail_count} branch(es)")
        self._log_info(f"  Skipped: {skip_count} branch(es)")
        self._log_info(f"  Total time: {elapsed:.1f}s")

        self._update_ui_for_idle()

    def _process_branch(self, branch: str, commits: List[Commit]) -> str:
        if not self.git_ops:
            return "fail"

        self._log_debug(f"Executing: git checkout {branch}")
        result = self.git_ops.checkout(branch)
        if not result.success:
            self._log_error(f"Checkout failed: {result.message}")
            return "fail"
        self._log_success("Branch switched successfully")

        self._log_debug(f"Executing: git pull {self.config.remote} {branch}")
        result = self.git_ops.pull(self.config.remote, branch)
        if not result.success:
            self._log_warning(f"Pull warning: {result.message}")
        else:
            self._log_success("Pulled latest code")

        self._log_info(f"Starting cherry-pick {len(commits)} commit(s)")

        for j, commit in enumerate(commits, 1):
            if self.should_stop:
                return "skip"

            self._log_debug(f"[{j}/{len(commits)}] cherry-pick {commit.sha[:8]}")
            self._log_debug(f"    Executing: git cherry-pick {commit.sha[:8]}")

            result = self.git_ops.cherry_pick(commit.sha)

            if result.success:
                self._log_success(f"    cherry-pick success: {commit.message}")
            elif result.has_conflict:
                self._log_error(f"    Conflict detected!")
                self._log_warning("    Conflict files:")
                for f in result.conflict_files:
                    self._log_warning(f"      - {f}")
                self._log_info("    Please resolve conflicts in IntelliJ IDEA")
                self._log_info("    Click [Continue] after resolving")

                return self._handle_conflict(commit)
            else:
                self._log_error(f"    cherry-pick failed: {result.message}")
                self._clean_git_state()
                return "fail"

        is_clean, msg = self.git_ops.verify_clean_state()
        if not is_clean:
            self._log_warning(f"Git state not clean: {msg}")
            self._clean_git_state()

        self._log_debug(f"Executing: git push {self.config.remote} {branch}")
        result = self.git_ops.push(self.config.remote, branch)
        if not result.success:
            self._log_error(f"Push failed: {result.message}")
            return "fail"
        self._log_success("Pushed to remote successfully")

        return "success"

    def _clean_git_state(self):
        if not self.git_ops:
            return
        if self.git_ops.is_cherry_pick_in_progress():
            self._log_debug("Cleaning cherry-pick state...")
            self.git_ops.abort_cherry_pick()

    def _handle_conflict(self, commit: Commit) -> str:
        self.is_paused = True
        self._show_conflict_buttons(True)
        self._update_status("Waiting for conflict resolution...")

        while self.is_paused and not self.should_stop:
            time.sleep(0.1)

        self._show_conflict_buttons(False)

        if self.should_stop:
            self.git_ops.abort_cherry_pick()
            return "skip"

        return "continue"

    def _continue_after_conflict(self):
        if not self.git_ops:
            return

        self._log_info("Checking if conflicts are resolved...")
        has_conflict, _ = self.git_ops.check_conflict()

        if has_conflict:
            self._log_error("Conflicts still exist! Please resolve them first.")
            return

        self._log_debug("Executing: git cherry-pick --continue")
        result = self.git_ops.continue_cherry_pick()

        if result.success:
            self._log_success("Conflicts resolved, cherry-pick continued")
            self.is_paused = False
        else:
            self._log_error(f"Continue failed: {result.message}")

    def _skip_current_branch(self):
        if not self.git_ops:
            return

        self._log_info("Skipping current branch...")
        self.git_ops.abort_cherry_pick()
        self.is_paused = False
        self.should_stop = True

    def _abort_cherry_pick(self):
        if not self.git_ops:
            return

        self._log_warning("Aborting cherry-pick...")
        self.git_ops.abort_cherry_pick()
        self._log_info("Cherry-pick aborted")
        self.is_paused = False
        self.should_stop = True

    def _cancel_operation(self):
        self.should_stop = True
        self.is_paused = False
        self._log_warning("Operation cancelled by user")

    def _show_conflict_buttons(self, show: bool):
        if show:
            self.continue_btn.pack(side="left", padx=5)
            self.skip_btn.pack(side="left", padx=5)
            self.abort_btn.pack(side="left", padx=5)
        else:
            self.continue_btn.pack_forget()
            self.skip_btn.pack_forget()
            self.abort_btn.pack_forget()

    def _update_ui_for_running(self):
        self.start_btn.configure(state="disabled")
        self.cancel_btn.configure(state="normal")
        self._update_status("Running...")

    def _update_ui_for_idle(self):
        self.is_running = False
        self.start_btn.configure(state="normal")
        self.cancel_btn.configure(state="disabled")
        self._show_conflict_buttons(False)
        self._update_status("Ready")

    def _update_status(self, text: str):
        self.status_label.configure(text=text)

    def _log(self, message: str, tag: str = "info"):
        timestamp = datetime.now().strftime("%H:%M:%S")
        full_message = f"[{timestamp}] {message}\n"
        self.log_text.configure(state="normal")
        self.log_text.insert("end", full_message)
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

    def _log_info(self, message: str):
        self._log(f"\u2139\uFE0F  {message}")

    def _log_success(self, message: str):
        self._log(f"\u2713  {message}")

    def _log_error(self, message: str):
        self._log(f"\u2717  {message}")

    def _log_warning(self, message: str):
        self._log(f"\u26A0\uFE0F  {message}")

    def _log_debug(self, message: str):
        self._log(f"\U0001F50D  {message}")

    def _log_separator(self):
        self._log("\u2500" * 50)

    def _log_header(self, message: str):
        self._log(f"{'='*10} {message} {'='*10}")

    def run(self):
        self.app.mainloop()
