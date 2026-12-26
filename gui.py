"""多学科复习题库 — 原生桌面 GUI 客户端（PySide6 / Qt6）。

涵盖全部题库功能：
- 按章节、题型、知识点标签、复习状态、关键词/编码多维检索
- 互动刷题（点击选项自测、折叠/展开答案与解析、查看本地配图）
- 一键「复制编码」与「复制问 AI」提问模板
- 错题本、已掌握、收藏状态管理与个人复盘笔记
- 手动录题、编辑题目/标签、删除题目
- JSON 批量导入、示例题导入、题库多维统计面板
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QSplitter,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

from db import DATA_DIR, QuestionBankDB
from scrapers.json_importer import import_from_json
from scrapers.sample_seed import seed_samples
from taxonomy import QUESTION_TYPES, STUDY_STATUSES, SUBJECTS

STATUS_COLORS = {
    "todo": "#64748b",
    "mastered": "#16a34a",
    "wrong": "#dc2626",
    "starred": "#d97706",
}

UI_FONT_FAMILY = "Microsoft YaHei"
UI_FONT_PT = 11
CODE_FONT_FAMILY = "Consolas"


def make_clean_font(family: str, point_size: int, bold: bool = False) -> QFont:
    font = QFont(family, point_size)
    font.setBold(bold)
    font.setHintingPreference(QFont.HintingPreference.PreferNoHinting)
    font.setStyleStrategy(
        QFont.StyleStrategy.PreferAntialias | QFont.StyleStrategy.PreferQuality
    )
    return font


def build_stylesheet(font_family: str = UI_FONT_FAMILY, base_pt: int = UI_FONT_PT) -> str:
    sec_pt = max(9, base_pt - 1)
    return f"""
QMainWindow, QDialog {{
    background-color: #f6f8fb;
    color: #1e293b;
    font-family: "{font_family}", sans-serif;
    font-size: {base_pt}pt;
    font-weight: normal;
}}
QLineEdit, QTextEdit, QComboBox, QSpinBox {{
    background-color: #ffffff;
    border: 1px solid #cbd5e1;
    border-radius: 6px;
    padding: 6px 9px;
    color: #0f172a;
    font-weight: normal;
}}
QLineEdit:focus, QTextEdit:focus, QComboBox:focus {{
    border-color: #2563eb;
}}
QPushButton {{
    background-color: #ffffff;
    border: 1px solid #cbd5e1;
    border-radius: 6px;
    padding: 6px 12px;
    color: #1e293b;
    font-weight: normal;
}}
QPushButton:hover {{
    background-color: #f1f5f9;
    border-color: #94a3b8;
}}
QPushButton[role="primary"] {{
    background-color: #2563eb;
    border-color: #2563eb;
    color: #ffffff;
}}
QPushButton[role="primary"]:hover {{
    background-color: #1d4ed8;
}}
QPushButton[role="tab"] {{
    background-color: #e2e8f0;
    border: 1px solid #cbd5e1;
    border-radius: 7px;
    padding: 6px 16px;
    color: #334155;
    font-weight: normal;
}}
QPushButton[role="tab"]:hover {{
    background-color: #cbd5e1;
}}
QPushButton[role="tab"][active="true"] {{
    background-color: #0f172a;
    border-color: #0f172a;
    color: #ffffff;
    font-weight: bold;
}}
QPushButton[role="danger"] {{
    color: #dc2626;
    border-color: #fecaca;
    background-color: #fff5f5;
}}
QPushButton[role="danger"]:hover {{
    background-color: #fee2e2;
}}
QPushButton[role="success"] {{
    color: #166534;
    border-color: #bbf7d0;
    background-color: #f0fdf4;
}}
QPushButton[role="warn"] {{
    color: #92400e;
    border-color: #fde68a;
    background-color: #fffbeb;
}}
QListWidget {{
    background-color: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 8px;
    padding: 4px;
    outline: none;
}}
QListWidget::item {{
    padding: 7px 9px;
    border-radius: 6px;
    margin: 1px 0;
    font-weight: normal;
}}
QListWidget::item:selected {{
    background-color: #eff6ff;
    color: #1d4ed8;
    font-weight: bold;
}}
QListWidget::item:hover:!selected {{
    background-color: #f8fafc;
}}
QFrame[card="true"] {{
    background-color: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 10px;
}}
QLabel[section="true"] {{
    color: #64748b;
    font-size: {sec_pt}pt;
    font-weight: bold;
    margin-top: 8px;
    margin-bottom: 2px;
}}
"""


STYLESHEET = build_stylesheet()


class QuestionEditorDialog(QDialog):
    """新增或编辑题目对话框。"""

    def __init__(
        self,
        parent: QWidget | None = None,
        question: dict[str, Any] | None = None,
        chapters: dict[str, str] | None = None,
    ) -> None:
        super().__init__(parent)
        self.question = question
        self.chapters = chapters or SUBJECTS["ds"]["chapters"]
        self.setWindowTitle("编辑题目" if question else "手动录入题目")
        self.resize(640, 600)

        layout = QVBoxLayout(self)
        form = QFormLayout()
        form.setSpacing(10)

        self.chapter_combo = QComboBox()
        self.chapter_combo.addItem("自动识别章节", "")
        for k, v in self.chapters.items():
            self.chapter_combo.addItem(f"{k} - {v}", k)

        self.type_combo = QComboBox()
        for k, v in QUESTION_TYPES.items():
            self.type_combo.addItem(f"{v} ({k})", k)

        self.difficulty_spin = QSpinBox()
        self.difficulty_spin.setRange(1, 3)
        self.difficulty_spin.setValue(2)
        self.difficulty_spin.setSuffix("  (1易 / 2中 / 3难)")

        self.content_edit = QTextEdit()
        self.content_edit.setPlaceholderText("输入题干内容...")
        self.content_edit.setMinimumHeight(90)

        self.options_edit = QTextEdit()
        self.options_edit.setPlaceholderText("选择题每行一个选项，如：\nA. ...\nB. ...\n非选择题可留空")
        self.options_edit.setMinimumHeight(85)

        self.answer_edit = QLineEdit()
        self.answer_edit.setPlaceholderText("如 B 或 513 或 简答要点")

        self.explanation_edit = QTextEdit()
        self.explanation_edit.setPlaceholderText("解析（可选）...")
        self.explanation_edit.setMinimumHeight(75)

        self.tags_edit = QLineEdit()
        self.tags_edit.setPlaceholderText("多个标签用逗号分隔，如：二叉树性质, 递归（留空自动识别）")

        self.source_edit = QLineEdit()
        self.source_edit.setPlaceholderText("来源名称（如：期末模拟卷 / 手动录入）")

        form.addRow("所属章节：", self.chapter_combo)
        form.addRow("题目类型：", self.type_combo)
        form.addRow("难度等级：", self.difficulty_spin)
        form.addRow("题干 *：", self.content_edit)
        form.addRow("选项：", self.options_edit)
        form.addRow("正确答案 *：", self.answer_edit)
        form.addRow("题目解析：", self.explanation_edit)
        form.addRow("知识点标签：", self.tags_edit)
        form.addRow("题目来源：", self.source_edit)
        layout.addLayout(form)

        if question:
            idx = self.chapter_combo.findData(question["chapter"])
            if idx >= 0:
                self.chapter_combo.setCurrentIndex(idx)
            tidx = self.type_combo.findData(question["q_type"])
            if tidx >= 0:
                self.type_combo.setCurrentIndex(tidx)
            self.content_edit.setPlainText(question["content"])
            opts_text = "\n".join(f"{o['key']}. {o['text']}" for o in question["options"])
            self.options_edit.setPlainText(opts_text)
            self.answer_edit.setText(question["answer"])
            self.explanation_edit.setPlainText(question["explanation"])
            self.tags_edit.setText(", ".join(question["tags"]))
            self.difficulty_spin.setValue(int(question["difficulty"]))
            self.source_edit.setText(question["source_name"])

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText("保存")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("取消")
        buttons.accepted.connect(self._on_accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _on_accept(self) -> None:
        if not self.content_edit.toPlainText().strip() or not self.answer_edit.text().strip():
            QMessageBox.warning(self, "提示", "题干和正确答案不能为空。")
            return
        self.accept()

    def get_payload(self) -> dict[str, Any]:
        raw_opts = self.options_edit.toPlainText().strip()
        options = [line.strip() for line in raw_opts.splitlines() if line.strip()] if raw_opts else []
        raw_tags = self.tags_edit.text().replace("，", ",")
        tags = [t.strip() for t in raw_tags.split(",") if t.strip()]
        source_text = self.source_edit.text().strip()
        return {
            "chapter": self.chapter_combo.currentData() or None,
            "q_type": self.type_combo.currentData(),
            "difficulty": self.difficulty_spin.value(),
            "content": self.content_edit.toPlainText().strip(),
            "options": options,
            "answer": self.answer_edit.text().strip(),
            "explanation": self.explanation_edit.toPlainText().strip(),
            "tags": tags,
            "source_name": source_text if self.question else (source_text or "手动录入"),
        }


class StatsDialog(QDialog):
    """题库统计面板（替代 CLI stats 命令）。"""

    def __init__(
        self,
        stats: dict[str, Any],
        chapters: dict[str, str],
        subject_name: str,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle(f"{subject_name} — 题库统计概览")
        self.resize(480, 500)
        layout = QVBoxLayout(self)

        lines = [f"【{subject_name}】题库总题数：{stats['total']} 题\n"]
        lines.append("【按复习状态分布】")
        for k, name in STUDY_STATUSES.items():
            lines.append(f"  · {name}：{stats['by_status'].get(k, 0)} 题")

        lines.append("\n【按题目类型分布】")
        for k, name in QUESTION_TYPES.items():
            lines.append(f"  · {name} ({k})：{stats['by_type'].get(k, 0)} 题")

        lines.append("\n【按章节分布】")
        for k, name in chapters.items():
            cnt = stats["by_chapter"].get(k, 0)
            lines.append(f"  · {name}：{cnt} 题")

        text = QTextEdit()
        text.setReadOnly(True)
        text.setPlainText("\n".join(lines))
        layout.addWidget(text)

        btn = QPushButton("关闭")
        btn.clicked.connect(self.accept)
        layout.addWidget(btn)


class QuestionBankWindow(QMainWindow):
    def __init__(
        self,
        initial_subject: str = "ds",
        db_paths: dict[str, Path | str] | None = None,
    ) -> None:
        super().__init__()
        self.dbs: dict[str, QuestionBankDB] = {}
        custom_paths = dict(db_paths or {})
        for key in SUBJECTS:
            sdb = QuestionBankDB(db_path=custom_paths.get(key), subject=key)
            sdb.init_db()
            self.dbs[key] = sdb

        self.subject = initial_subject if initial_subject in self.dbs else "ds"
        self.db = self.dbs[self.subject]

        self.setWindowTitle(f"复习题库 — {self.db.subject_name}")
        self.resize(1360, 840)

        self.current_question: dict[str, Any] | None = None
        self.current_items: list[dict[str, Any]] = []
        self._suppress_filter_signals = False
        self._option_buttons: list[QPushButton] = []
        self._subject_buttons: dict[str, QPushButton] = {}

        self._build_ui()
        self._update_subject_tabs()
        self.refresh_all()

    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(14, 12, 14, 10)
        root.setSpacing(10)

        # ---- 顶部工具栏（含学科空间切换） ----
        top_bar = QHBoxLayout()
        top_bar.setSpacing(8)

        ordered_subjects = [k for k in ("ds", "cn") if k in SUBJECTS] + [
            k for k in SUBJECTS if k not in ("ds", "cn")
        ]
        for key in ordered_subjects:
            cfg = SUBJECTS[key]
            tab_btn = QPushButton(f"{cfg['name']} ({cfg['prefix']})")
            tab_btn.setProperty("role", "tab")
            tab_btn.clicked.connect(lambda _=False, k=key: self.switch_subject(k))
            top_bar.addWidget(tab_btn)
            self._subject_buttons[key] = tab_btn

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("输入题目编码（如 DS-06-FB-001 / CN-04-SC-001）、题干关键词或笔记后按回车搜索...")
        self.search_input.returnPressed.connect(self.refresh_questions)
        top_bar.addWidget(self.search_input, stretch=1)

        btn_search = QPushButton("搜索")
        btn_search.clicked.connect(self.refresh_questions)
        top_bar.addWidget(btn_search)

        btn_add = QPushButton("+ 手动录题")
        btn_add.setProperty("role", "primary")
        btn_add.clicked.connect(self.on_add_question)
        top_bar.addWidget(btn_add)

        btn_import = QPushButton("导入 JSON")
        btn_import.clicked.connect(self.on_import_json)
        top_bar.addWidget(btn_import)

        self.btn_seed = QPushButton("导入示例题")
        self.btn_seed.clicked.connect(self.on_seed_samples)
        top_bar.addWidget(self.btn_seed)

        btn_stats = QPushButton("题库统计")
        btn_stats.clicked.connect(self.on_show_stats)
        top_bar.addWidget(btn_stats)

        root.addLayout(top_bar)

        # ---- 三栏主区域 ----
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setHandleWidth(6)

        # 左栏：多维筛选
        left_panel = QWidget()
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 0, 4, 0)
        left_layout.setSpacing(4)

        lbl_status = QLabel("复习状态")
        lbl_status.setProperty("section", True)
        left_layout.addWidget(lbl_status)
        self.status_combo = QComboBox()
        self.status_combo.currentIndexChanged.connect(self.on_filter_changed)
        left_layout.addWidget(self.status_combo)

        lbl_type = QLabel("题目类型")
        lbl_type.setProperty("section", True)
        left_layout.addWidget(lbl_type)
        self.type_combo = QComboBox()
        self.type_combo.currentIndexChanged.connect(self.on_filter_changed)
        left_layout.addWidget(self.type_combo)

        lbl_chap = QLabel("章节目录")
        lbl_chap.setProperty("section", True)
        left_layout.addWidget(lbl_chap)
        self.chapter_list = QListWidget()
        self.chapter_list.setMaximumHeight(240)
        self.chapter_list.currentRowChanged.connect(self.on_chapter_changed)
        left_layout.addWidget(self.chapter_list)

        lbl_tag = QLabel("知识点标签")
        lbl_tag.setProperty("section", True)
        left_layout.addWidget(lbl_tag)
        self.tag_list = QListWidget()
        self.tag_list.currentRowChanged.connect(self.on_filter_changed)
        left_layout.addWidget(self.tag_list, stretch=1)

        btn_reset = QPushButton("重置全部筛选")
        btn_reset.clicked.connect(self.on_reset_filters)
        left_layout.addWidget(btn_reset)

        splitter.addWidget(left_panel)

        # 中栏：题目列表
        mid_panel = QWidget()
        mid_layout = QVBoxLayout(mid_panel)
        mid_layout.setContentsMargins(4, 0, 4, 0)
        mid_layout.setSpacing(6)

        self.result_count_label = QLabel("匹配题目：0 道")
        self.result_count_label.setStyleSheet("font-weight: bold; color: #334155;")
        mid_layout.addWidget(self.result_count_label)

        self.progress_label = QLabel("已做 0 道 ｜ 剩余 0 道")
        self.progress_label.setStyleSheet("font-size: 10pt; font-weight: normal; color: #475569;")
        mid_layout.addWidget(self.progress_label)

        self.progress_bar = QProgressBar()
        self.progress_bar.setFixedHeight(6)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setStyleSheet(
            "QProgressBar { background-color: #e2e8f0; border: none; border-radius: 3px; }"
            "QProgressBar::chunk { background-color: #2563eb; border-radius: 3px; }"
        )
        mid_layout.addWidget(self.progress_bar)

        self.question_list = QListWidget()
        self.question_list.currentRowChanged.connect(self.on_question_selected)
        mid_layout.addWidget(self.question_list, stretch=1)

        splitter.addWidget(mid_panel)

        # 右栏：题目详情与刷题区
        right_scroll = QScrollArea()
        right_scroll.setWidgetResizable(True)
        right_scroll.setFrameShape(QFrame.Shape.NoFrame)

        right_container = QFrame()
        right_container.setProperty("card", True)
        self.detail_layout = QVBoxLayout(right_container)
        self.detail_layout.setContentsMargins(20, 18, 20, 20)
        self.detail_layout.setSpacing(12)

        # 编码与快捷操作行
        code_row = QHBoxLayout()
        self.code_label = QLabel("未选择题目")
        self.code_label.setFont(make_clean_font(CODE_FONT_FAMILY, 11, bold=True))
        self.code_label.setStyleSheet(
            "background-color: #0f172a; color: #ffffff; padding: 5px 11px; border-radius: 6px;"
        )
        code_row.addWidget(self.code_label)
        code_row.addStretch()

        self.btn_copy_code = QPushButton("复制编码")
        self.btn_copy_code.clicked.connect(self.on_copy_code)
        code_row.addWidget(self.btn_copy_code)

        self.btn_copy_ai = QPushButton("复制问 AI")
        self.btn_copy_ai.setProperty("role", "primary")
        self.btn_copy_ai.clicked.connect(self.on_copy_for_ai)
        code_row.addWidget(self.btn_copy_ai)

        self.btn_edit = QPushButton("编辑")
        self.btn_edit.clicked.connect(self.on_edit_question)
        code_row.addWidget(self.btn_edit)

        self.btn_delete = QPushButton("删除")
        self.btn_delete.setProperty("role", "danger")
        self.btn_delete.clicked.connect(self.on_delete_question)
        code_row.addWidget(self.btn_delete)
        self.detail_layout.addLayout(code_row)

        # 元信息栏
        self.meta_label = QLabel("")
        self.meta_label.setWordWrap(True)
        self.meta_label.setStyleSheet("color: #475569; font-size: 10pt; font-weight: normal;")
        self.detail_layout.addWidget(self.meta_label)

        # 题干
        self.content_label = QLabel("请在左侧或中间列表中选择一道题目。")
        self.content_label.setWordWrap(True)
        self.content_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.content_label.setStyleSheet("font-size: 12pt; font-weight: normal; color: #0f172a;")
        self.detail_layout.addWidget(self.content_label)

        # 配图容器
        self.images_box = QVBoxLayout()
        self.detail_layout.addLayout(self.images_box)

        # 选项互动容器
        self.options_box = QVBoxLayout()
        self.options_box.setSpacing(6)
        self.detail_layout.addLayout(self.options_box)

        # 答案切换与展示
        ans_ctrl = QHBoxLayout()
        self.btn_toggle_ans = QPushButton("显示 / 隐藏答案与解析")
        self.btn_toggle_ans.clicked.connect(self.on_toggle_answer)
        ans_ctrl.addWidget(self.btn_toggle_ans)
        ans_ctrl.addStretch()
        self.detail_layout.addLayout(ans_ctrl)

        self.answer_frame = QFrame()
        self.answer_frame.setStyleSheet(
            "QFrame { background-color: #f8fafc; border-left: 4px solid #2563eb; border-radius: 6px; padding: 10px; }"
        )
        ans_layout = QVBoxLayout(self.answer_frame)
        ans_layout.setSpacing(6)
        self.answer_title_label = QLabel("正确答案：")
        self.answer_title_label.setStyleSheet("font-size: 11pt; font-weight: bold; color: #1d4ed8;")
        self.answer_label = QLabel("")
        self.answer_label.setWordWrap(True)
        self.answer_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.answer_label.setStyleSheet("font-size: 11pt; font-weight: normal; color: #0f172a;")
        self.explanation_label = QLabel("")
        self.explanation_label.setWordWrap(True)
        self.explanation_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.explanation_label.setStyleSheet("font-size: 11pt; font-weight: normal; color: #334155;")
        ans_layout.addWidget(self.answer_title_label)
        ans_layout.addWidget(self.answer_label)
        ans_layout.addWidget(self.explanation_label)
        self.answer_frame.setVisible(False)
        self.detail_layout.addWidget(self.answer_frame)

        # 复习状态按钮行
        study_row = QHBoxLayout()
        self.btn_mastered = QPushButton("标记：已掌握")
        self.btn_mastered.setProperty("role", "success")
        self.btn_mastered.clicked.connect(lambda: self.on_mark_status("mastered", 0))
        study_row.addWidget(self.btn_mastered)

        self.btn_wrong = QPushButton("加入错题本 (+1)")
        self.btn_wrong.setProperty("role", "danger")
        self.btn_wrong.clicked.connect(lambda: self.on_mark_status("wrong", 1))
        study_row.addWidget(self.btn_wrong)

        self.btn_starred = QPushButton("收藏")
        self.btn_starred.setProperty("role", "warn")
        self.btn_starred.clicked.connect(lambda: self.on_mark_status("starred", 0))
        study_row.addWidget(self.btn_starred)

        self.btn_todo = QPushButton("重置为未做")
        self.btn_todo.clicked.connect(lambda: self.on_mark_status("todo", 0))
        study_row.addWidget(self.btn_todo)
        study_row.addStretch()
        self.detail_layout.addLayout(study_row)

        # 个人笔记区
        note_lbl = QLabel("个人复盘笔记")
        note_lbl.setProperty("section", True)
        self.detail_layout.addWidget(note_lbl)

        note_row = QHBoxLayout()
        self.note_input = QLineEdit()
        self.note_input.setPlaceholderText("记录易错点、思路或关联课件页码...")
        note_row.addWidget(self.note_input, stretch=1)
        self.btn_save_note = QPushButton("保存笔记")
        self.btn_save_note.clicked.connect(self.on_save_note)
        note_row.addWidget(self.btn_save_note)
        self.detail_layout.addLayout(note_row)

        self.detail_layout.addStretch()
        right_scroll.setWidget(right_container)
        splitter.addWidget(right_scroll)

        splitter.setSizes([250, 380, 670])
        root.addWidget(splitter, stretch=1)

        self.statusBar().showMessage(f"数据库已连接：{self.db.db_path}")

    # ---- 数据刷新与筛选 ----

    def _selected_chapter(self) -> str | None:
        item = self.chapter_list.currentItem()
        if not item:
            return None
        val = item.data(Qt.ItemDataRole.UserRole)
        return val or None

    def _selected_tag(self) -> str | None:
        item = self.tag_list.currentItem()
        if not item:
            return None
        val = item.data(Qt.ItemDataRole.UserRole)
        return val or None

    def refresh_all(self, keep_code: str | None = None) -> None:
        self._suppress_filter_signals = True
        prev_status = self.status_combo.currentData()
        prev_type = self.type_combo.currentData()
        prev_chap = self._selected_chapter()
        prev_tag = self._selected_tag()

        stats = self.db.get_stats()

        # 状态下拉
        self.status_combo.clear()
        self.status_combo.addItem(f"全部状态 ({stats['total']})", "")
        for k, v in STUDY_STATUSES.items():
            self.status_combo.addItem(f"{v} ({stats['by_status'].get(k, 0)})", k)
        if prev_status:
            idx = self.status_combo.findData(prev_status)
            if idx >= 0:
                self.status_combo.setCurrentIndex(idx)

        # 题型下拉
        self.type_combo.clear()
        self.type_combo.addItem(f"全部题型 ({stats['total']})", "")
        for k, v in QUESTION_TYPES.items():
            self.type_combo.addItem(f"{v} ({k}) [{stats['by_type'].get(k, 0)}]", k)
        if prev_type:
            idx = self.type_combo.findData(prev_type)
            if idx >= 0:
                self.type_combo.setCurrentIndex(idx)

        # 章节列表
        self.chapter_list.clear()
        all_chap_item = QListWidgetItem(f"全部章节 ({stats['total']})")
        all_chap_item.setData(Qt.ItemDataRole.UserRole, "")
        self.chapter_list.addItem(all_chap_item)
        target_chap_row = 0
        for row_idx, (k, v) in enumerate(self.db.chapters.items(), start=1):
            cnt = stats["by_chapter"].get(k, 0)
            it = QListWidgetItem(f"{v} ({cnt})")
            it.setData(Qt.ItemDataRole.UserRole, k)
            self.chapter_list.addItem(it)
            if prev_chap == k:
                target_chap_row = row_idx
        self.chapter_list.setCurrentRow(target_chap_row)

        self._reload_tags(prev_chap, prev_tag)
        self._suppress_filter_signals = False
        self.refresh_questions(keep_code=keep_code)

    def _reload_tags(self, chapter: str | None, prev_tag: str | None = None) -> None:
        self.tag_list.clear()
        all_tag_item = QListWidgetItem("全部知识点")
        all_tag_item.setData(Qt.ItemDataRole.UserRole, "")
        self.tag_list.addItem(all_tag_item)

        tags = self.db.list_tags(chapter=chapter)
        target_row = 0
        for idx, t in enumerate(tags, start=1):
            it = QListWidgetItem(f"# {t['name']} ({t['count']})")
            it.setData(Qt.ItemDataRole.UserRole, t["name"])
            self.tag_list.addItem(it)
            if prev_tag and t["name"] == prev_tag:
                target_row = idx
        self.tag_list.setCurrentRow(target_row)

    def on_chapter_changed(self) -> None:
        if self._suppress_filter_signals:
            return
        self._suppress_filter_signals = True
        self._reload_tags(self._selected_chapter(), None)
        self._suppress_filter_signals = False
        self.refresh_questions()

    def on_filter_changed(self) -> None:
        if self._suppress_filter_signals:
            return
        self.refresh_questions()

    def on_reset_filters(self) -> None:
        self._suppress_filter_signals = True
        self.status_combo.setCurrentIndex(0)
        self.type_combo.setCurrentIndex(0)
        self.chapter_list.setCurrentRow(0)
        self._reload_tags(None, None)
        self.search_input.clear()
        self._suppress_filter_signals = False
        self.refresh_questions()

    def refresh_questions(self, keep_code: str | None = None) -> None:
        items, total = self.db.search(
            chapter=self._selected_chapter(),
            q_type=self.type_combo.currentData() or None,
            tag=self._selected_tag(),
            status=self.status_combo.currentData() or None,
            keyword=self.search_input.text().strip() or None,
            limit=1000,
        )
        self.current_items = items
        if total > len(items):
            self.result_count_label.setText(f"匹配题目：{total} 道（显示前 {len(items)} 道）")
        else:
            self.result_count_label.setText(f"匹配题目：{total} 道")
        self._update_filter_progress()

        self.question_list.blockSignals(True)
        self.question_list.clear()
        target_row = 0
        for idx, q in enumerate(items):
            preview = q["content"].replace("\n", " ")
            if len(preview) > 36:
                preview = preview[:36] + "..."
            tags_str = f"  [{', '.join(q['tags'])}]" if q["tags"] else ""
            text = f"{q['code']}  |  {q['q_type_name']} · {q['status_name']}\n{preview}{tags_str}"
            it = QListWidgetItem(text)
            it.setData(Qt.ItemDataRole.UserRole, q["code"])
            it.setForeground(QColor(STATUS_COLORS.get(q["status"], "#1e293b")))
            self.question_list.addItem(it)
            if keep_code and q["code"] == keep_code:
                target_row = idx
        self.question_list.blockSignals(False)

        if items:
            self.question_list.setCurrentRow(target_row)
            self._render_detail(items[target_row])
        else:
            self._render_empty_detail()

    def on_question_selected(self, row: int) -> None:
        if 0 <= row < len(self.current_items):
            self._render_detail(self.current_items[row])

    # ---- 右侧详情渲染 ----

    def _clear_layout(self, layout: QVBoxLayout) -> None:
        while layout.count():
            child = layout.takeAt(0)
            if child.widget():
                child.widget().deleteLater()

    def _render_empty_detail(self) -> None:
        self.current_question = None
        self.code_label.setText("暂无匹配题目")
        self.meta_label.setText("")
        self.content_label.setText("当前筛选条件下没有题目。可点击左侧「重置全部筛选」或右上角「+ 手动录题」。")
        self._clear_layout(self.images_box)
        self._clear_layout(self.options_box)
        self.answer_frame.setVisible(False)
        self.note_input.clear()
        self._set_detail_buttons_enabled(False)

    def _set_detail_buttons_enabled(self, enabled: bool) -> None:
        for btn in (
            self.btn_copy_code,
            self.btn_copy_ai,
            self.btn_edit,
            self.btn_delete,
            self.btn_toggle_ans,
            self.btn_mastered,
            self.btn_wrong,
            self.btn_starred,
            self.btn_todo,
            self.btn_save_note,
        ):
            btn.setEnabled(enabled)

    def _render_detail(self, q: dict[str, Any]) -> None:
        self.current_question = q
        self._set_detail_buttons_enabled(True)

        self.code_label.setText(q["code"])
        tags_text = "、".join(q["tags"]) if q["tags"] else "未分类"
        src = f"  |  来源：{q['source_name']}" if q["source_name"] else ""
        wrong_info = f"（错 {q['wrong_count']} 次）" if q["wrong_count"] else ""
        self.meta_label.setText(
            f"章节：{q['chapter_name']}  |  题型：{q['q_type_name']}  |  "
            f"状态：{q['status_name']}{wrong_info}  |  知识点：{tags_text}{src}"
        )
        self.content_label.setText(q["content"])

        # 配图
        self._clear_layout(self.images_box)
        for rel_img in q["images"]:
            img_path = self.db.db_path.parent / rel_img
            if not img_path.exists():
                img_path = DATA_DIR / rel_img
            if img_path.exists():
                pix = QPixmap(str(img_path))
                if not pix.isNull():
                    lbl = QLabel()
                    lbl.setPixmap(pix.scaledToWidth(min(560, pix.width()), Qt.TransformationMode.SmoothTransformation))
                    self.images_box.addWidget(lbl)

        # 互动选项
        self._clear_layout(self.options_box)
        self._option_buttons = []
        for opt in q["options"]:
            btn = QPushButton(f"{opt['key']}.  {opt['text']}")
            btn.setStyleSheet("text-align: left; padding: 9px 12px;")
            btn.clicked.connect(lambda _=False, b=btn, k=opt["key"]: self._on_choose_option(b, k))
            self.options_box.addWidget(btn)
            self._option_buttons.append(btn)

        # 答案区默认折叠
        if q["q_type"] == "CODE" or "\n" in q["answer"]:
            self.answer_title_label.setText("参考答案 / 代码实现：")
            self.answer_label.setFont(make_clean_font(CODE_FONT_FAMILY, UI_FONT_PT, bold=False))
            self.answer_label.setStyleSheet(
                f"font-family: '{CODE_FONT_FAMILY}', 'Cascadia Mono', monospace; font-size: {UI_FONT_PT}pt; "
                "font-weight: normal; color: #0f172a; background-color: #ffffff; "
                "border: 1px solid #e2e8f0; border-radius: 6px; padding: 10px;"
            )
            self.answer_label.setText(q["answer"])
        else:
            self.answer_title_label.setText("正确答案：")
            self.answer_label.setFont(make_clean_font(UI_FONT_FAMILY, UI_FONT_PT + 1, bold=True))
            self.answer_label.setStyleSheet(
                f"font-size: {UI_FONT_PT + 1}pt; font-weight: bold; color: #0f172a; padding: 2px 0;"
            )
            self.answer_label.setText(q["answer"])
        self.explanation_label.setText(f"解析：{q['explanation']}" if q["explanation"] else "解析：暂无")
        self.answer_frame.setVisible(False)
        self.note_input.setText(q["user_note"])

    def _update_filter_progress(self) -> None:
        """更新当前筛选条件下的刷题进度（已做/剩余，错的对的都计入已做）。"""
        total = len(self.current_items)
        todo = sum(1 for q in self.current_items if q["status"] == "todo")
        done = total - todo
        mastered = sum(1 for q in self.current_items if q["status"] == "mastered")
        wrong = sum(1 for q in self.current_items if q["status"] == "wrong")
        starred = sum(1 for q in self.current_items if q["status"] == "starred")

        detail_parts = [f"掌握 {mastered}", f"错题 {wrong}"]
        if starred:
            detail_parts.append(f"收藏 {starred}")
        detail = " · ".join(detail_parts)
        self.progress_label.setText(f"已做 {done} 道（{detail}）｜ 剩余 {todo} 道")
        self.progress_bar.setRange(0, max(total, 1))
        self.progress_bar.setValue(done if total > 0 else 0)

    def _update_status_counts_only(self) -> None:
        """原地刷新左侧复习状态下拉框的数量统计，不重刷当前题目列表以免打断阅读解析。"""
        stats = self.db.get_stats()
        self._suppress_filter_signals = True
        self.status_combo.setItemText(0, f"全部状态 ({stats['total']})")
        for idx, (k, v) in enumerate(STUDY_STATUSES.items(), start=1):
            if idx < self.status_combo.count():
                self.status_combo.setItemText(idx, f"{v} ({stats['by_status'].get(k, 0)})")
        self._suppress_filter_signals = False

    def _sync_current_item_display(self, updated: dict[str, Any]) -> None:
        """原地更新当前题目的元信息栏和列表项显示（保持当前题和展开的解析不跳转）。"""
        self.current_question = updated
        tags_text = "、".join(updated["tags"]) if updated["tags"] else "未分类"
        src = f"  |  来源：{updated['source_name']}" if updated["source_name"] else ""
        wrong_info = f"（错 {updated['wrong_count']} 次）" if updated["wrong_count"] else ""
        self.meta_label.setText(
            f"章节：{updated['chapter_name']}  |  题型：{updated['q_type_name']}  |  "
            f"状态：{updated['status_name']}{wrong_info}  |  知识点：{tags_text}{src}"
        )
        row = self.question_list.currentRow()
        if 0 <= row < len(self.current_items) and self.current_items[row]["code"] == updated["code"]:
            self.current_items[row] = updated
            it = self.question_list.item(row)
            if it:
                preview = updated["content"].replace("\n", " ")
                if len(preview) > 36:
                    preview = preview[:36] + "..."
                tags_str = f"  [{', '.join(updated['tags'])}]" if updated["tags"] else ""
                it.setText(
                    f"{updated['code']}  |  {updated['q_type_name']} · {updated['status_name']}\n{preview}{tags_str}"
                )
                it.setForeground(QColor(STATUS_COLORS.get(updated["status"], "#1e293b")))
        self._update_filter_progress()
        self._update_status_counts_only()

    def _on_choose_option(self, btn: QPushButton, chosen_key: str) -> None:
        if not self.current_question:
            return
        code = self.current_question["code"]
        q_type = self.current_question["q_type"]
        correct = self.current_question["answer"].strip().upper()
        if q_type == "TF":
            if correct in ("对", "T", "TRUE", "正确", "√"):
                correct = "A"
            elif correct in ("错", "F", "FALSE", "错误", "×"):
                correct = "B"
        chosen = chosen_key.strip().upper()

        for b in self._option_buttons:
            b.setStyleSheet("text-align: left; padding: 9px 12px;")

        is_mc = q_type == "MC" or len(correct) > 1
        if is_mc:
            if chosen in correct:
                btn.setStyleSheet(
                    "text-align: left; padding: 9px 12px; background-color: #f0fdf4; "
                    "border-color: #16a34a; color: #166534; font-weight: bold;"
                )
                self.statusBar().showMessage(
                    f"该选项正确！完整答案为 {self.current_question['answer']}，核对后可手动标记状态",
                    3500,
                )
            else:
                btn.setStyleSheet(
                    "text-align: left; padding: 9px 12px; background-color: #fef2f2; "
                    "border-color: #dc2626; color: #991b1b; font-weight: bold;"
                )
                self.db.update_study_record(code, status="wrong", wrong_delta=1)
                updated = self.db.get_by_code(code)
                if updated:
                    self._sync_current_item_display(updated)
                self.statusBar().showMessage(
                    f"回答有误（正确答案：{self.current_question['answer']}），已自动加入「错题本」",
                    3500,
                )
        else:
            if chosen == correct:
                btn.setStyleSheet(
                    "text-align: left; padding: 9px 12px; background-color: #f0fdf4; "
                    "border-color: #16a34a; color: #166534; font-weight: bold;"
                )
                self.db.update_study_record(code, status="mastered", wrong_delta=0)
                updated = self.db.get_by_code(code)
                if updated:
                    self._sync_current_item_display(updated)
                self.statusBar().showMessage("回答正确！已自动标记为「已掌握」", 2500)
            else:
                btn.setStyleSheet(
                    "text-align: left; padding: 9px 12px; background-color: #fef2f2; "
                    "border-color: #dc2626; color: #991b1b; font-weight: bold;"
                )
                self.db.update_study_record(code, status="wrong", wrong_delta=1)
                updated = self.db.get_by_code(code)
                if updated:
                    self._sync_current_item_display(updated)
                self.statusBar().showMessage(
                    f"回答有误（正确答案：{self.current_question['answer']}），已自动加入「错题本」",
                    3500,
                )
        self.answer_frame.setVisible(True)

    # ---- 按钮交互 ----

    def on_toggle_answer(self) -> None:
        self.answer_frame.setVisible(not self.answer_frame.isVisible())

    def on_copy_code(self) -> None:
        if not self.current_question:
            return
        code = self.current_question["code"]
        QApplication.clipboard().setText(code)
        self.statusBar().showMessage(f"已复制题目编码：{code}", 2500)

    def on_copy_for_ai(self) -> None:
        if not self.current_question:
            return
        code = self.current_question["code"]
        prompt = f"请帮我讲解这道题：{code}"
        QApplication.clipboard().setText(prompt)
        self.statusBar().showMessage(f"已复制提问模板：{prompt}", 3000)

    def on_mark_status(self, status: str, wrong_delta: int) -> None:
        if not self.current_question:
            return
        code = self.current_question["code"]
        self.db.update_study_record(code, status=status, wrong_delta=wrong_delta)
        self.statusBar().showMessage(f"已更新 {code} 状态为：{STUDY_STATUSES[status]}", 2500)
        active_status_filter = self.status_combo.currentData() or None
        if active_status_filter and active_status_filter != status:
            self.refresh_all(keep_code=code)
        else:
            updated = self.db.get_by_code(code)
            if updated:
                self._sync_current_item_display(updated)

    def on_save_note(self) -> None:
        if not self.current_question:
            return
        code = self.current_question["code"]
        self.db.update_study_record(code, user_note=self.note_input.text().strip())
        updated = self.db.get_by_code(code)
        if updated:
            self._sync_current_item_display(updated)
        self.statusBar().showMessage(f"已保存 {code} 的个人笔记", 2500)

    def _update_subject_tabs(self) -> None:
        for key, btn in self._subject_buttons.items():
            btn.setProperty("active", key == self.subject)
            btn.style().unpolish(btn)
            btn.style().polish(btn)
        self.setWindowTitle(f"复习题库 — {self.db.subject_name}")
        self.statusBar().showMessage(f"当前空间：{self.db.subject_name}  |  数据库：{self.db.db_path}")

    def switch_subject(self, subject_key: str) -> None:
        if subject_key == self.subject or subject_key not in self.dbs:
            return
        self.subject = subject_key
        self.db = self.dbs[subject_key]
        self._update_subject_tabs()
        self._suppress_filter_signals = True
        self.status_combo.setCurrentIndex(0)
        self.type_combo.setCurrentIndex(0)
        self.search_input.clear()
        self._suppress_filter_signals = False
        self.refresh_all()

    def on_add_question(self) -> None:
        dlg = QuestionEditorDialog(self, chapters=self.db.chapters)
        if dlg.exec() == QDialog.DialogCode.Accepted:
            p = dlg.get_payload()
            code, created = self.db.add_question(**p)
            msg = f"入库成功！题目编码：{code}" if created else f"题库中已存在相同题目，编码：{code}"
            QMessageBox.information(self, "录题结果", msg)
            self.refresh_all(keep_code=code)

    def on_edit_question(self) -> None:
        if not self.current_question:
            return
        code = self.current_question["code"]
        dlg = QuestionEditorDialog(self, question=self.current_question, chapters=self.db.chapters)
        while dlg.exec() == QDialog.DialogCode.Accepted:
            p = dlg.get_payload()
            try:
                self.db.update_question_meta(
                    code,
                    chapter=p["chapter"],
                    q_type=p["q_type"],
                    content=p["content"],
                    options=p["options"],
                    tags=p["tags"],
                    answer=p["answer"],
                    explanation=p["explanation"],
                    difficulty=p["difficulty"],
                    source_name=p["source_name"],
                )
            except ValueError as exc:
                QMessageBox.warning(self, "保存失败", str(exc))
                continue
            self.statusBar().showMessage(f"已更新题目 {code}", 2500)
            self.refresh_all(keep_code=code)
            break

    def on_delete_question(self) -> None:
        if not self.current_question:
            return
        code = self.current_question["code"]
        ans = QMessageBox.question(
            self,
            "确认删除",
            f"确定要从数据库中删除题目 {code} 吗？此操作不可撤销。",
        )
        if ans == QMessageBox.StandardButton.Yes:
            self.db.delete_question(code)
            self.statusBar().showMessage(f"已删除题目 {code}", 2500)
            self.refresh_all()

    def on_import_json(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "选择要导入的题库 JSON 文件",
            str(BASE_DIR),
            "JSON 文件 (*.json);;所有文件 (*.*)",
        )
        if not path:
            return
        try:
            res = import_from_json(path, self.db)
        except Exception as exc:
            QMessageBox.critical(self, "导入失败", f"解析 JSON 出错：\n{exc}")
            return
        QMessageBox.information(
            self,
            "导入完成",
            f"新增：{res['added_count']} 题\n跳过重复：{res['skipped_count']} 题",
        )
        self.refresh_all()

    def on_seed_samples(self) -> None:
        res = seed_samples(self.db)
        QMessageBox.information(
            self,
            "导入示例题",
            f"新增示例题：{res['added']} 题\n已存在跳过：{res['skipped']} 题",
        )
        self.refresh_all()

    def on_show_stats(self) -> None:
        StatsDialog(self.db.get_stats(), self.db.chapters, self.db.subject_name, self).exec()


def main() -> None:
    try:
        parser = argparse.ArgumentParser(description="多学科复习题库桌面端 GUI")
        parser.add_argument(
            "--subject",
            choices=list(SUBJECTS.keys()),
            default="ds",
            help="默认打开的学科空间（ds / cn）",
        )
        args, qt_args = parser.parse_known_args(sys.argv[1:])
        QApplication.setHighDpiScaleFactorRoundingPolicy(
            Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
        )
        app = QApplication([sys.argv[0], *qt_args])
        app.setFont(make_clean_font(UI_FONT_FAMILY, UI_FONT_PT, bold=False))
        app.setStyleSheet(build_stylesheet(UI_FONT_FAMILY, UI_FONT_PT))
        win = QuestionBankWindow(initial_subject=args.subject)
        win.show()
        sys.exit(app.exec())
    except Exception:
        import traceback

        err = traceback.format_exc()
        log_path = BASE_DIR / "gui_error.log"
        try:
            log_path.write_text(err, encoding="utf-8")
        except Exception:
            pass
        if sys.platform == "win32":
            try:
                import ctypes

                ctypes.windll.user32.MessageBoxW(
                    0,
                    f"题库启动失败，详情已写入：\n{log_path}\n\n{err[-800:]}",
                    "复习题库启动错误",
                    0x10,
                )
            except Exception:
                pass
        raise


if __name__ == "__main__":
    main()
