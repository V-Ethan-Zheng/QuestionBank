# QuestionBank · 多学科本地复习题库

![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB?logo=python&logoColor=white)
![GUI](https://img.shields.io/badge/GUI-PySide6%20(Qt6)-41CD52?logo=qt&logoColor=white)
![Database](https://img.shields.io/badge/Database-SQLite-003B57?logo=sqlite&logoColor=white)
![Web](https://img.shields.io/badge/Web-Flask-000000?logo=flask&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green)

一个面向计算机专业课程复习的 **本地多学科刷题与题库管理系统**，基于 **Python + SQLite + PySide6 (Qt6)** 构建，同时提供 **Flask 多学科 Web 界面** 与 **CLI 命令行工具**。

目前已内置 **数据结构（DS）** 与 **计算机网络（CN）** 两大学科独立题库空间，支持自动编码、知识点自动打标、题干去重、本地配图展示、错题本复盘以及与 AI 助手联动的秒查答疑工作流。

---

## 界面预览

![QuestionBank 桌面端界面预览](docs/gui-preview.png)

---

## 目录

- [核心特性](#核心特性)
- [内置学科与章节说明](#内置学科与章节说明)
- [快速开始](#快速开始)
- [使用方式](#使用方式)
  - [1. 桌面端 GUI（推荐）](#1-桌面端-gui推荐)
  - [2. 命令行工具 CLI](#2-命令行工具-cli)
  - [3. 本地 Web 服务与 REST API](#3-本地-web-服务与-rest-api)
- [编码规则与数据库设计](#编码规则与数据库设计)
- [导入题目与二次扩展](#导入题目与二次扩展)
- [自动化测试](#自动化测试)
- [AI 联动答疑工作流](#ai-联动答疑工作流)
- [项目结构](#项目结构)
- [开源协议](#开源协议)

---

## 核心特性

- **多学科独立空间**：通过 `taxonomy.py` 管理多学科配置，每个学科拥有独立的 SQLite 数据库、章节目录、知识点规则与编码前缀（`DS` / `CN`），默认均以数据结构（`ds`）为起始空间，互不干扰且易于扩展新课程。
- **安全的桌面端启动脚本**：Windows 下双击 `start_gui.bat` 可自动探测虚拟环境或系统 Python 3.9+；若缺少 `PySide6`，会先通过交互确认再创建本地 `.venv` 并安装依赖，不静默污染全局环境。
- **多维组合筛选**：支持按 **复习状态**（未做 / 错题本 / 已掌握 / 收藏）、**章节**、**题型**、**细化知识点标签**、**关键词 / 题目编码** 快速检索。
- **沉浸式刷题与复盘**：
  - 桌面端与 Web 端均支持单选、判断、多选题互动自测与状态自动持久化；
  - 答案与解析支持折叠/展开，支持题目本地配图渲染；
  - 一键标记「已掌握 / 错题本（自动累计错题次数）/ 收藏」，并随时保存个人复盘笔记（保持已展开的解析不折叠）；
  - 内置多维统计面板，直观查看各章节、题型与掌握进度。
- **智能编码、去重与自动打标**：
  - 入库时自动生成唯一编码（`<学科>-<章节>-<题型>-<序号>`），**编码创建后保持不可变**；
  - 对题干与选项归一化后计算 SHA-256 哈希，批量导入自动跳过重复题；
  - 根据关键词规则自动推断所属章节与细化知识点标签。
- **一键联动 AI 答疑**：界面右上角提供 **「复制编码」** 与 **「复制问 AI」** 按钮，配合 `qb_cli.py show <CODE>` 让 AI 助手直接读取完整题干、选项、答案、解析与个人笔记。
- **插件化采集与示例数据**：内置完全脱敏的 DS / CN 示例题（`scrapers/sample_seed.py`、`samples/sample_ds.json`、`samples/sample_cn.json`）、标准 JSON 批量导入器以及可扩展的 `BaseScraper` 爬虫基类。

---

## 内置学科与章节说明

仓库默认不提交任何个人学习记录与本地数据库文件。首次初始化或点击界面「导入示例题」后，会在 `data/` 目录下生成对应学科的本地 SQLite 数据库：

| 学科空间 | 前缀 | 默认数据库文件 | 章节覆盖 | 示例题量 |
| :--- | :---: | :--- | :--- | :---: |
| **数据结构** (`ds`，默认) | `DS` | `data/question_bank.db` | 第 1~7、9~10 章 + 未分类（注：第 8 章「动态存储管理」未单列，共 9 章 + `"00"`） | 5 题（`samples/sample_ds.json`） |
| **计算机网络** (`cn`) | `CN` | `data/cn_question_bank.db` | 第 1~7 章（体系结构、物理层、数据链路层、网络层、传输层、应用层、网络安全）+ `"00"` | 5 题（`samples/sample_cn.json`） |

---

## 快速开始

### 环境要求

- **Python 3.9+**
- 依赖声明见 `requirements.txt`：
  - **桌面端 GUI（必需）**：`PySide6>=6.5`
  - **本地 Web 端（可选）**：`flask>=3.0`
  - **自定义网站爬虫（可选）**：`requests>=2.31`、`beautifulsoup4>=4.12`

### 安装依赖与初始化示例库

```bash
# 1. 创建并激活虚拟环境（推荐）
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate

# 2. 安装所需依赖
pip install -r requirements.txt

# 3. 初始化数据结构与计算机网络本地库并写入脱敏示例题
python qb_cli.py --subject ds init --seed
python qb_cli.py --subject cn init --seed
```

---

## 使用方式

### 1. 桌面端 GUI（推荐）

- **Windows 启动**：双击项目根目录的 **`start_gui.bat`**（支持透传命令行参数，如 `--subject cn`）。
- **命令行启动**：

```bash
# 默认打开数据结构（ds）
python gui.py

# 指定默认打开计算机网络（cn）
python gui.py --subject cn
```

桌面端内置功能一览：
- 顶部学科切换（数据结构 DS / 计算机网络 CN）
- 左侧多维筛选栏 + 中栏题目列表与进度条
- 右侧做题区（题干、配图、互动选项、答案与解析折叠、个人笔记、状态标记）
- 题库管理对话框（手动录题、编辑题目/标签/答案、删除题目、JSON 批量导入、双学科导入示例题、多维统计）

---

### 2. 命令行工具 CLI

`qb_cli.py` 默认使用 `ds` 空间；当传入带前缀的题目编码（如 `DS-06-FB-001` 或 `CN-04-FB-001`）时会自动识别所属学科，也可用 `--subject ds|cn` 或 `--db <path>` 显式指定。

```bash
# 初始化数据库（可附加 --seed 写入 5 道内置示例题）
python qb_cli.py --subject ds init --seed
python qb_cli.py --subject cn init --seed

# 按编码查看完整题干、选项、答案、解析与个人笔记（支持 --json 输出）
python qb_cli.py show DS-06-FB-001
python qb_cli.py show CN-04-FB-001 --json

# 多维条件检索题目
python qb_cli.py --subject ds search --chapter 06 --type FB --q 完全二叉树 --limit 20
python qb_cli.py --subject cn search --status wrong --tag TCP连接管理

# 查看学科题库统计（章节 / 题型 / 复习状态分布）
python qb_cli.py --subject ds stats
python qb_cli.py --subject cn stats

# 从 JSON 文件批量导入题目
python qb_cli.py --subject ds import samples/sample_ds.json
python qb_cli.py --subject cn import samples/sample_cn.json

# 更新复习状态（todo / mastered / wrong / starred）或记录笔记
python qb_cli.py mark DS-06-FB-001 --status wrong --note "注意完全二叉树叶子结点公式"

# 删除指定编码题目
python qb_cli.py delete DS-06-FB-001
```

---

### 3. 本地 Web 服务与 REST API

安装 `flask` 后即可启动本地多学科浏览器界面（默认监听 `http://127.0.0.1:5050`，默认学科 `ds`）：

```bash
python app.py --host 127.0.0.1 --port 5050 --subject ds
```

Web 界面支持：
- 顶部/侧边栏切换 **数据结构 (DS)** 与 **计算机网络 (CN)** 学科空间
- 分页浏览（每页 20 题）与多维组合筛选
- **编辑题目弹窗**（调用 `PATCH /api/questions/<code>/meta`）
- 单选 / 判断 / 多选题互动判分并自动同步复习状态（`POST /api/questions/<code>/study`）
- 空库一键「导入示例题」（`POST /api/seed`）

内置 REST API 接口（均支持 `?subject=ds|cn` 参数）：

| 方法 | 路径 | 说明 |
| :--- | :--- | :--- |
| `GET` | `/api/meta` | 获取学科列表、章节目录、题型、复习状态、标签与统计 |
| `GET` | `/api/questions` | 按 `chapter`、`q_type`、`tag`、`status`、`q`、`difficulty` 分页检索题目 |
| `POST` | `/api/questions` | 新增题目（自动去重并分配编码） |
| `POST` | `/api/seed` | 为当前学科导入内置示例题 |
| `GET` | `/api/questions/<code>` | 按编码获取单题详情（缺省 `subject` 时自动按前缀推断） |
| `PATCH` | `/api/questions/<code>/meta` | 修改题干、选项、答案、解析、章节、题型与标签 |
| `POST` | `/api/questions/<code>/study` | 更新复习状态、错题次数增量与个人笔记 |
| `DELETE` | `/api/questions/<code>` | 删除题目 |
| `GET` | `/media/images/<filename>` | 读取对应学科数据库目录的本地配图 |

---

## 编码规则与数据库设计

### 题目编码格式与不可变性

```text
<学科前缀>-<两位章节号>-<题型代码>-<三位递增序号>
示例：DS-06-SC-001、CN-04-FB-001
```

> **编码不可变约定**：题目创建后其 `code` 保持固定不变；后续通过编辑功能修改 `chapter` 或 `q_type` 时仅更新元数据字段，不会重命名 `code`，以确保笔记引用、AI 提问和 REST API 路径稳定。

支持的标准题型代码：

| 代码 | 题型 | 代码 | 题型 |
| :---: | :--- | :---: | :--- |
| `SC` | 单选题 | `COMP` | 分录 / 综合题 |
| `MC` | 多选题 | `SA` | 简答 / 应用题 |
| `TF` | 判断题 | `CODE` | 算法 / 编程题 |
| `FB` | 填空题 | | |

### SQLite 数据表结构

每个学科的 SQLite 数据库包含 4 张核心表（开启外键级联删除）：
- `questions`：存储题目编码、章节、题型、题干、选项 JSON、答案、解析、配图路径 JSON、难度、来源与 `content_hash`（唯一去重键）。
- `tags`：学科知识点标签字典。
- `question_tags`：题目与知识点的多对多关联表。
- `study_records`：每道题的复习状态（`todo` / `mastered` / `wrong` / `starred`）、错题次数、个人笔记与最近复习时间。

---

## 导入题目与二次扩展

### 1. JSON 批量导入格式

支持顶层为数组，或包含 `"questions"` 键的对象；`chapter` 与 `tags` 可省略，系统会自动根据关键词规则推断：

```json
[
  {
    "chapter": "06",
    "q_type": "SC",
    "content": "一棵具有 1025 个结点的二叉树的高 h 为（ ）。",
    "options": ["A. 11", "B. 10", "C. 11 至 1025 之间", "D. 10 至 1024 之间"],
    "answer": "C",
    "explanation": "深度最小为 floor(log2(1025))+1 = 11，最大为退化单支树 1025。",
    "tags": ["二叉树性质"],
    "difficulty": 2,
    "source_name": "自编示例"
  }
]
```

### 2. 扩展新学科

在 `taxonomy.py` 中补充新学科的章节字典与标签规则，并在 `SUBJECTS` 中注册新条目（指定 `key`、`name`、`prefix`、`db_filename`、`chapters`、`tag_rules`），GUI、Web 与 CLI 会自动识别该学科空间。

### 3. 编写自定义站点爬虫

继承 `scrapers/base.py` 中的 `BaseScraper` 并实现 `parse_url(url) -> list[ScrapedQuestion]`，即可复用内置的 HTTP 会话管理、图片下载本地化（`download_image`）、去重入库与统计汇总能力。

---

## 自动化测试

项目内置基于 Python 标准库 `unittest` 的自动化测试套件（位于 `tests/`），覆盖数据库校验与级联删除、分类推断、CLI 全流程及 Flask API 契约校验：

```bash
python -m unittest discover -s tests -v
```

---

## AI 联动答疑工作流

1. 在桌面端或 Web 端刷到疑难题时，点击 **「复制问 AI」**（自动复制如 `请帮我讲解这道题：DS-06-FB-001`）。
2. 将消息粘贴给本地 AI 编程助手 / Agent。
3. 助手调用 `python qb_cli.py show DS-06-FB-001` 直接读取完整题干、选项、本地配图路径、参考答案、原解析与你的个人笔记，实现零手动截图、精准上下文答疑。

---

## 项目结构

```text
QuestionBank/
├── .gitignore                   # 忽略本地数据库、配图、缓存与虚拟环境
├── LICENSE                      # MIT 开源协议
├── requirements.txt             # Python 依赖声明（必需 + 可选）
├── start_gui.bat                # Windows 启动脚本（优先使用 .venv，安装前确认）
├── gui.py                       # PySide6 (Qt6) 原生桌面客户端主程序
├── app.py                       # Flask 多学科 Web 服务与 REST API
├── qb_cli.py                    # 多学科命令行工具（查题/检索/导入/统计/标记）
├── db.py                        # SQLite 数据访问层、自动编码与哈希去重
├── taxonomy.py                  # 多学科章节目录、题型定义与知识点自动打标规则
├── docs/
│   └── gui-preview.png          # 脱敏桌面端界面截图
├── samples/
│   ├── sample_ds.json           # 数据结构示例题 JSON
│   └── sample_cn.json           # 计算机网络示例题 JSON
├── templates/
│   └── index.html               # Flask 多学科 Web 端前端页面
├── scrapers/
│   ├── base.py                  # 插件化爬虫基类（含图片本地化与去重入库）
│   ├── json_importer.py         # 标准 JSON 批量导入器
│   └── sample_seed.py           # DS / CN 内置示例题初始化脚本
├── tests/
│   ├── test_db.py               # 数据库 CRUD、校验、去重与级联删除测试
│   ├── test_taxonomy.py         # 学科前缀识别与章节标签推断测试
│   ├── test_cli.py              # CLI 子命令端到端测试
│   └── test_app.py              # Web 应用无导入副作用、模板与 API 契约测试
└── data/                        # 运行时生成的本地 SQLite 数据库与配图目录（Git 忽略）
```

---

## 开源协议

本项目采用 [MIT License](LICENSE) 开源。
