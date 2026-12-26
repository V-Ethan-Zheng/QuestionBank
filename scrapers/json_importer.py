"""结构化 JSON 题库导入器：支持批量导入标准 JSON 格式题目。"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from db import QuestionBankDB


def import_from_json(json_path: Path | str, db: QuestionBankDB) -> dict[str, Any]:
    """从 JSON 文件导入题目列表到 SQLite 数据库。

    JSON 格式示例：
    [
      {
        "chapter": "06",
        "q_type": "SC",
        "content": "题干...",
        "options": ["A. ...", "B. ...", "C. ...", "D. ..."],
        "answer": "B",
        "explanation": "解析...",
        "tags": ["二叉树性质"],
        "difficulty": 2,
        "source_name": "来源名",
        "source_url": "https://..."
      }
    ]
    """
    path = Path(json_path)
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, dict) and "questions" in data:
        items = data["questions"]
    elif isinstance(data, list):
        items = data
    else:
        raise ValueError("JSON 顶层必须是题目数组，或包含 'questions' 键的对象。")

    added: list[str] = []
    skipped: list[str] = []
    for item in items:
        code, created = db.add_question(
            content=item["content"],
            answer=item["answer"],
            q_type=item.get("q_type", "SC"),
            chapter=item.get("chapter"),
            options=item.get("options"),
            explanation=item.get("explanation", ""),
            tags=item.get("tags"),
            images=item.get("images"),
            difficulty=item.get("difficulty", 2),
            source_name=item.get("source_name", path.stem),
            source_url=item.get("source_url", ""),
            code=item.get("code"),
        )
        if created:
            added.append(code)
        else:
            skipped.append(code)

    return {
        "file": str(path),
        "added_count": len(added),
        "skipped_count": len(skipped),
        "added_codes": added,
    }
