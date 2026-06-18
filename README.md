# Cherry-Pick Batch Tool

一款图形化的 Git Cherry-Pick 批量操作工具，帮助开发者将同一个分支的多个提交批量应用到其他多个分支。

## 简介

在日常开发中，我们经常需要将某个功能分支的提交同步到多个发布分支。手动逐个执行 cherry-pick 命令既繁琐又容易出错。本工具提供了直观的图形界面，让您可以：

- 可视化选择源分支和目标分支
- 批量选择要 cherry-pick 的提交
- 一键执行批量操作
- 实时查看进度和日志
- 方便地处理冲突

## 功能特性

- ✅ **可视化界面** - 直观的图形操作界面，无需记忆命令
- ✅ **批量操作** - 一次选择多个提交和多个目标分支
- ✅ **模糊搜索** - 支持分支名和提交信息的模糊搜索，快速定位
- ✅ **记忆选择** - 自动保存上次选择的分支和提交，下次启动自动加载
- ✅ **实时日志** - 详细的进度日志，彩色区分不同类型信息
- ✅ **冲突处理** - 检测冲突后暂停，支持在 IDE 中解决后继续
- ✅ **主题切换** - 支持暗色/亮色主题一键切换
- ✅ **可调整布局** - 支持拖动调整面板大小，适应不同需求

## 界面布局

```
┌──────────────────────────────────────────────────────────────┐
│  Cherry-Pick Batch Tool                              [☀️]   │
├──────────────────────────────────────────────────────────────┤
│  Repository: [仓库路径下拉框       ▼] [Browse] [Fetch]       │
├──────────────────────────────────────────────────────────────┤
│ ┌─────────────────────┬────────────────────────────────────┐ │
│ │ Source Branch       │ Target Branches                    │ │
│ │ [搜索下拉框       ] │ [搜索框...........] [All]          │ │
│ │                     │ ─────────────────────────────────── │ │
│ │ Commits:            │ Selected: 3           [Clear]      │ │
│ │ [搜索框.........]   │ [× xz200] [× lz] [× cz2]           │ │
│ │ ☑ abc123 fix: xxx   │ ─────────────────────────────────── │ │
│ │ ☐ def456 feat: yyy  │ Available Branches:                │ │
│ │ ...                 │ ☐ master-release-xz200             │ │
│ │                     │ ☐ master-release-lz                │ │
│ └─────────────────────┴────────────────────────────────────┘ │
├──────────────────────────────────────────────────────────────┤
│ [▶ Start] [■ Cancel]                    Status: Ready       │
├──────────────────────────────────────────────────────────────┤
│ Progress Log:                                      [Clear]   │
│ [时间] ℹ️  信息日志...                                       │
│ [时间] ✓  成功日志...                                       │
└──────────────────────────────────────────────────────────────┘
```

### 区域说明

| 区域 | 功能 |
|------|------|
| **顶部标题栏** | 显示软件名称，右侧为主题切换按钮 |
| **仓库选择区** | 选择/切换 Git 仓库，获取最新分支信息 |
| **左侧面板** | 选择源分支和要同步的提交 |
| **右侧面板** | 选择目标分支（支持多选） |
| **控制按钮区** | 开始、取消、冲突处理按钮 |
| **日志区域** | 实时显示操作进度和结果 |

## 安装说明

### 环境要求

- Python 3.8+
- Git
- Windows / macOS / Linux

### 安装依赖

```bash
cd E:\WareHouse\python\cherry_pick_tool
pip install -r requirements.txt
```

### 运行程序

```bash
python main.py
```

### 打包为 EXE（可选）

```bash
pyinstaller --noconfirm --onefile --windowed --name "CherryPickTool" main.py
```

## 使用方法

### 基本操作流程

1. **选择仓库**
   - 启动程序后，默认加载配置中的仓库
   - 点击 "Browse" 按钮可选择其他 Git 仓库

2. **获取最新分支信息**
   - 点击 "Fetch" 按钮更新远程分支列表

3. **选择源分支**
   - 在 "Source Branch" 下拉框中选择包含要同步提交的分支
   - 支持输入关键字搜索

4. **选择提交**
   - 在 "Commits" 列表中勾选要 cherry-pick 的提交
   - 支持搜索提交信息
   - 默认显示最近 20 条提交

5. **选择目标分支**
   - 在 "Target Branches" 区域搜索并勾选目标分支
   - 选中的分支会以标签形式显示
   - 支持 "All" 全选和 "Clear" 清空

6. **执行操作**
   - 点击 "Start" 按钮开始执行
   - 实时查看进度日志

### 冲突处理

当遇到冲突时：

1. 工具会暂停执行并显示冲突文件列表
2. 在 IntelliJ IDEA 或其他 IDE 中解决冲突
3. 点击 "Continue" 按钮继续执行
4. 或点击 "Skip" 跳过当前分支
5. 或点击 "Abort" 中止操作

### 主题切换

点击右上角的 ☀️/🌙 按钮切换暗色/亮色主题。

## 配置说明

配置文件位于 `config.json`，支持以下配置项：

| 配置项 | 类型 | 默认值 | 说明 |
|--------|------|--------|------|
| `default_repo` | string | "" | 默认 Git 仓库路径 |
| `recent_repos` | array | [] | 最近使用的仓库列表 |
| `favorite_branches` | array | [] | 常用分支列表 |
| `remote` | string | "origin" | 远程仓仓名称 |
| `commit_count` | int | 20 | 加载的提交数量 |
| `max_recent_repos` | int | 10 | 最近仓库最大数量 |
| `last_source_branch` | string | "" | 上次选择的源分支 |
| `last_target_branches` | array | [] | 上次选择的目标分支 |
| `last_selected_commits` | array | [] | 上次选择的提交 SHA |
| `theme` | string | "dark" | 主题（"dark" 或 "light"） |

### 示例配置

```json
{
  "default_repo": "E:\\WareHouse\\MOM\\branch1\\gotion-mom",
  "recent_repos": ["E:\\WareHouse\\MOM\\branch1\\gotion-mom"],
  "favorite_branches": [
    "master-release-xz200",
    "master-release-lz"
  ],
  "remote": "origin",
  "commit_count": 20,
  "theme": "dark"
}
```

## 常见问题

### Q: 如何解决 DLL 加载失败的问题？

A: 这是 PyQt6 在 Windows 上的常见问题，尝试以下解决方案：

```bash
pip uninstall PyQt6 PyQt6-Qt6 PyQt6-sip
pip install PyQt6
```

或安装 [Microsoft Visual C++ Redistributable](https://aka.ms/vs/17/release/vc_redist.x64.exe)。

### Q: Cherry-pick 后 IDEA 显示 "Cherry-picking" 状态？

A: 工具会自动检测并清理 Git 状态，如果仍有问题，可手动执行：

```bash
git cherry-pick --abort
```

### Q: 提交顺序是怎样的？

A: 工具按照提交时间先后顺序执行 cherry-pick，确保依赖关系正确。

### Q: 支持跨仓库 cherry-pick 吗？

A: 当前版本仅支持同一仓库内的分支间 cherry-pick。

### Q: 搜索框输入时卡顿怎么办？

A: 工具已内置 300ms 防抖机制，如果仍有卡顿，可能是分支/提交数量过多导致。

## 技术栈

- **GUI 框架**: PyQt6
- **Git 操作**: Git 命令行
- **配置管理**: JSON
- **主题**: QSS 样式表

## 项目结构

```
cherry_pick_tool/
├── main.py              # 程序入口
├── main_window.py       # 主窗口
├── config.py            # 配置管理
├── git_ops.py           # Git 操作封装
├── widgets/             # 自定义组件
│   ├── __init__.py
│   ├── searchable_combo.py   # 可搜索下拉框
│   ├── branch_selector.py    # 分支选择器
│   ├── commits_list.py       # 提交列表
│   └── log_viewer.py         # 日志查看器
├── styles/              # 主题样式
│   ├── __init__.py
│   ├── dark_theme.qss   # 暗色主题
│   └── light_theme.qss  # 亮色主题
├── requirements.txt     # 依赖
├── config.json          # 配置文件
└── README.md            # 说明文档
```

## 许可证

MIT License

Copyright (c) 2024

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
