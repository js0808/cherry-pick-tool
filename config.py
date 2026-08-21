import json
import os
import sys
from typing import List, Optional


class Config:
    DEFAULT_CONFIG = {
        "default_repo": r"E:\WareHouse\MOM\branch1\gotion-mom",
        "recent_repos": [r"E:\WareHouse\MOM\branch1\gotion-mom"],
        "favorite_branches": [
            "master-release-ts5",
            "master-release-nj1",
            "master-release-yc2-jdk17",
            "master-release-yc3-jdk17",
            "master-release-lz",
            "master-release-lz3c6b",
            "master-release-lz3c7b",
            "master-release-xz1",
            "master-release-xz1u",
            "master-release-xz2",
            "master-release-xz200",
            "master-release-jz2",
            "master-release-jz3",
            "master-release-cz1",
            "master-release-cz2",
            "master-release-cz3",
            "master-release-tc2-N46-new",
            "master-release-tc2-L300",
            "master-release-tcu-17",
            "master-release-wh1"
        ],
        "remote": "origin",
        "commit_count": 20,
        "max_recent_repos": 10,
        "last_source_branch": "",
        "last_target_branches": [],
        "last_selected_commits": [],
        "panel_left_ratio": 0.5,
        "theme": "dark",
    }

    def __init__(self, config_path: Optional[str] = None):
        if config_path is None:
            self.config_path = self._get_default_config_path()
        else:
            self.config_path = config_path
        self.config = self._load_config()

    def _get_default_config_path(self) -> str:
        if getattr(sys, "frozen", False):
            # 打包成 onefile exe 时，__file__ 指向 PyInstaller 的临时解包目录
            # _MEIPASS（退出即删），写进去的配置会丢失。改用 %APPDATA%\CherryPickTool
            # 持久化；APPDATA 不存在时回退到用户主目录。
            appdata = os.environ.get("APPDATA") or os.path.expanduser("~")
            config_dir = os.path.join(appdata, "CherryPickTool")
        else:
            # 开发模式：配置文件放在项目根目录，紧挨本脚本。
            config_dir = os.path.dirname(os.path.abspath(__file__))
        return os.path.join(config_dir, "config.json")

    def _load_config(self) -> dict:
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                    merged = self.DEFAULT_CONFIG.copy()
                    merged.update(loaded)
                    return merged
            except Exception:
                return self.DEFAULT_CONFIG.copy()
        return self.DEFAULT_CONFIG.copy()

    def save(self):
        config_dir = os.path.dirname(self.config_path)
        if config_dir:
            os.makedirs(config_dir, exist_ok=True)
        with open(self.config_path, "w", encoding="utf-8") as f:
            json.dump(self.config, f, indent=2, ensure_ascii=False)

    def get(self, key: str, default=None):
        return self.config.get(key, default)

    def set(self, key: str, value):
        self.config[key] = value
        self.save()

    @property
    def default_repo(self) -> str:
        return self.config.get("default_repo", "")

    @default_repo.setter
    def default_repo(self, value: str):
        self.config["default_repo"] = value
        self._add_recent_repo(value)
        self.save()

    @property
    def recent_repos(self) -> List[str]:
        return self.config.get("recent_repos", [])

    def _add_recent_repo(self, repo_path: str):
        recent = self.config.get("recent_repos", [])
        if repo_path in recent:
            recent.remove(repo_path)
        recent.insert(0, repo_path)
        max_count = self.config.get("max_recent_repos", 10)
        self.config["recent_repos"] = recent[:max_count]

    @property
    def favorite_branches(self) -> List[str]:
        return self.config.get("favorite_branches", [])

    @favorite_branches.setter
    def favorite_branches(self, value: List[str]):
        self.config["favorite_branches"] = value
        self.save()

    @property
    def remote(self) -> str:
        return self.config.get("remote", "origin")

    @remote.setter
    def remote(self, value: str):
        self.config["remote"] = value
        self.save()

    @property
    def commit_count(self) -> int:
        return self.config.get("commit_count", 20)

    @commit_count.setter
    def commit_count(self, value: int):
        self.config["commit_count"] = value
        self.save()

    @property
    def last_source_branch(self) -> str:
        return self.config.get("last_source_branch", "")

    @last_source_branch.setter
    def last_source_branch(self, value: str):
        self.config["last_source_branch"] = value
        self.save()

    @property
    def last_target_branches(self) -> List[str]:
        return self.config.get("last_target_branches", [])

    @last_target_branches.setter
    def last_target_branches(self, value: List[str]):
        self.config["last_target_branches"] = value
        self.save()

    @property
    def last_selected_commits(self) -> List[str]:
        return self.config.get("last_selected_commits", [])

    @last_selected_commits.setter
    def last_selected_commits(self, value: List[str]):
        self.config["last_selected_commits"] = value
        self.save()

    @property
    def panel_left_ratio(self) -> float:
        return self.config.get("panel_left_ratio", 0.5)

    @panel_left_ratio.setter
    def panel_left_ratio(self, value: float):
        self.config["panel_left_ratio"] = value
        self.save()

    @property
    def theme(self) -> str:
        return self.config.get("theme", "dark")

    @theme.setter
    def theme(self, value: str):
        self.config["theme"] = value
        self.save()
