"""SQLite 数据库管理层：题目存储、自动编码、去重、标签关联与刷题记录。"""

from __future__ import annotations

import contextlib
import hashlib
import json
import re
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any, Iterator

from taxonomy import (
    CHAPTERS,
    DEFAULT_TAG_RULES,
    QUESTION_TYPES,
    STUDY_STATUSES,
    SUBJECTS,
    infer_chapter_and_tags,
)

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
IMAGES_DIR = DATA_DIR / "images"
DEFAULT_DB_PATH = DATA_DIR / "question_bank.db"


def _now_iso() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def compute_content_hash(content: str, options: list[dict[str, str]] | None = None) -> str:
    """对题干和选项做归一化哈希，用于自动去重。"""
    norm_content = re.sub(r"\s+", "", content or "").lower()
    opt_parts: list[str] = []
    for opt in options or []:
        if isinstance(opt, dict):
            opt_parts.append(re.sub(r"\s+", "", str(opt.get("text", ""))).lower())
        else:
            opt_parts.append(re.sub(r"\s+", "", str(opt)).lower())
    raw = norm_content + "||" + "|".join(opt_parts)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def normalize_options(options: list[Any] | None) -> list[dict[str, str]]:
    """统一选项格式为 [{'key': 'A', 'text': '...'}, ...]。"""
    if not options:
        return []
    result: list[dict[str, str]] = []
    letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    for idx, item in enumerate(options):
        if isinstance(item, dict) and "text" in item:
            key = str(item.get("key") or (letters[idx] if idx < len(letters) else str(idx + 1))).strip()
            result.append({"key": key, "text": str(item["text"]).strip()})
        else:
            text = str(item).strip()
            m = re.match(r"^([A-Za-z])[\.、\s:：\)）]+(.*)$", text)
            if m:
                result.append({"key": m.group(1).upper(), "text": m.group(2).strip()})
            else:
                key = letters[idx] if idx < len(letters) else str(idx + 1)
                result.append({"key": key, "text": text})
    return result


class QuestionBankDB:
    def __init__(self, db_path: Path | str | None = None, subject: str = "ds") -> None:
        cfg = SUBJECTS.get(subject, SUBJECTS["ds"])
        self.subject = cfg["key"]
        self.subject_name: str = cfg["name"]
        self.prefix: str = cfg["prefix"]
        self.chapters: dict[str, str] = cfg["chapters"]
        self.tag_rules: dict[str, dict[str, list[str]]] = cfg["tag_rules"]

        self.db_path = Path(db_path) if db_path else (DATA_DIR / cfg["db_filename"])
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.images_dir = self.db_path.parent / "images"

    @contextlib.contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def init_db(self) -> None:
        """创建表结构并初始化默认知识点标签。"""
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS questions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    code TEXT UNIQUE NOT NULL,
                    chapter TEXT NOT NULL DEFAULT '00',
                    q_type TEXT NOT NULL DEFAULT 'SC',
                    content TEXT NOT NULL,
                    options_json TEXT NOT NULL DEFAULT '[]',
                    answer TEXT NOT NULL,
                    explanation TEXT NOT NULL DEFAULT '',
                    images_json TEXT NOT NULL DEFAULT '[]',
                    difficulty INTEGER NOT NULL DEFAULT 2,
                    source_name TEXT NOT NULL DEFAULT '',
                    source_url TEXT NOT NULL DEFAULT '',
                    content_hash TEXT UNIQUE NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE INDEX IF NOT EXISTS idx_questions_chapter ON questions(chapter);
                CREATE INDEX IF NOT EXISTS idx_questions_type ON questions(q_type);
                CREATE INDEX IF NOT EXISTS idx_questions_code ON questions(code);

                CREATE TABLE IF NOT EXISTS tags (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT UNIQUE NOT NULL,
                    chapter TEXT NOT NULL DEFAULT '00'
                );

                CREATE TABLE IF NOT EXISTS question_tags (
                    question_id INTEGER NOT NULL,
                    tag_id INTEGER NOT NULL,
                    PRIMARY KEY (question_id, tag_id),
                    FOREIGN KEY (question_id) REFERENCES questions(id) ON DELETE CASCADE,
                    FOREIGN KEY (tag_id) REFERENCES tags(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS study_records (
                    question_id INTEGER PRIMARY KEY,
                    status TEXT NOT NULL DEFAULT 'todo',
                    wrong_count INTEGER NOT NULL DEFAULT 0,
                    user_note TEXT NOT NULL DEFAULT '',
                    last_reviewed_at TEXT,
                    FOREIGN KEY (question_id) REFERENCES questions(id) ON DELETE CASCADE
                );
                """
            )
            for chap, tag_map in self.tag_rules.items():
                for tag_name in tag_map:
                    conn.execute(
                        "INSERT OR IGNORE INTO tags (name, chapter) VALUES (?, ?)",
                        (tag_name, chap),
                    )

    def _next_code(self, conn: sqlite3.Connection, chapter: str, q_type: str) -> str:
        prefix = f"{self.prefix}-{chapter}-{q_type}-"
        rows = conn.execute(
            "SELECT code FROM questions WHERE code LIKE ?",
            (f"{prefix}%",),
        ).fetchall()
        max_seq = 0
        for row in rows:
            suffix = row["code"][len(prefix):]
            if suffix.isdigit():
                max_seq = max(max_seq, int(suffix))
        return f"{prefix}{max_seq + 1:03d}"

    def _ensure_tag(self, conn: sqlite3.Connection, name: str, chapter: str = "00") -> int:
        clean = name.strip()
        row = conn.execute("SELECT id FROM tags WHERE name = ?", (clean,)).fetchone()
        if row:
            return int(row["id"])
        cur = conn.execute(
            "INSERT INTO tags (name, chapter) VALUES (?, ?)",
            (clean, chapter),
        )
        return int(cur.lastrowid)

    def add_question(
        self,
        *,
        content: str,
        answer: str,
        q_type: str = "SC",
        chapter: str | None = None,
        options: list[Any] | None = None,
        explanation: str = "",
        tags: list[str] | None = None,
        images: list[str] | None = None,
        difficulty: int = 2,
        source_name: str = "",
        source_url: str = "",
        code: str | None = None,
    ) -> tuple[str, bool]:
        """新增题目（自动去重、自动编码、自动打标）。返回 (code, is_newly_created)。"""
        content = (content or "").strip()
        answer = (answer or "").strip()
        if not content or not answer:
            raise ValueError("题干和答案不能为空")
        if chapter is not None and chapter != "" and chapter not in self.chapters:
            raise ValueError(f"无效章节编号: {chapter}")
        q_type = q_type.upper().strip()
        if q_type not in QUESTION_TYPES:
            q_type = "SA"

        norm_opts = normalize_options(options)
        c_hash = compute_content_hash(content, norm_opts)

        # 自动推断章节与知识点标签
        infer_text = f"{content}\n{explanation}"
        inferred_chapter, inferred_tags = infer_chapter_and_tags(
            infer_text,
            explicit_chapter=chapter,
            chapters=self.chapters,
            tag_rules=self.tag_rules,
        )
        final_chapter = chapter if (chapter and chapter in self.chapters) else inferred_chapter
        final_tags = list(dict.fromkeys([t.strip() for t in (tags or []) if t.strip()] or inferred_tags))

        now = _now_iso()
        with self._connect() as conn:
            existing = conn.execute(
                "SELECT code FROM questions WHERE content_hash = ?",
                (c_hash,),
            ).fetchone()
            if existing:
                return str(existing["code"]), False

            final_code = code.strip().upper() if code else self._next_code(conn, final_chapter, q_type)
            cur = conn.execute(
                """
                INSERT INTO questions (
                    code, chapter, q_type, content, options_json, answer, explanation,
                    images_json, difficulty, source_name, source_url, content_hash,
                    created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    final_code,
                    final_chapter,
                    q_type,
                    content,
                    json.dumps(norm_opts, ensure_ascii=False),
                    answer,
                    explanation.strip(),
                    json.dumps(images or [], ensure_ascii=False),
                    max(1, min(3, int(difficulty))),
                    source_name.strip(),
                    source_url.strip(),
                    c_hash,
                    now,
                    now,
                ),
            )
            qid = int(cur.lastrowid)
            conn.execute(
                "INSERT OR IGNORE INTO study_records (question_id, status) VALUES (?, 'todo')",
                (qid,),
            )
            for tag_name in final_tags:
                tid = self._ensure_tag(conn, tag_name, final_chapter)
                conn.execute(
                    "INSERT OR IGNORE INTO question_tags (question_id, tag_id) VALUES (?, ?)",
                    (qid, tid),
                )
            return final_code, True

    def _hydrate_rows(self, conn: sqlite3.Connection, rows: list[sqlite3.Row]) -> list[dict[str, Any]]:
        if not rows:
            return []
        qids = [int(r["id"]) for r in rows]
        placeholders = ",".join("?" for _ in qids)
        tag_rows = conn.execute(
            f"""
            SELECT qt.question_id, t.name
            FROM question_tags qt
            JOIN tags t ON t.id = qt.tag_id
            WHERE qt.question_id IN ({placeholders})
            ORDER BY t.chapter, t.id
            """,
            qids,
        ).fetchall()
        tags_map: dict[int, list[str]] = {}
        for tr in tag_rows:
            tags_map.setdefault(int(tr["question_id"]), []).append(str(tr["name"]))

        results: list[dict[str, Any]] = []
        for r in rows:
            qid = int(r["id"])
            results.append(
                {
                    "id": qid,
                    "code": r["code"],
                    "chapter": r["chapter"],
                    "chapter_name": self.chapters.get(r["chapter"], r["chapter"]),
                    "q_type": r["q_type"],
                    "q_type_name": QUESTION_TYPES.get(r["q_type"], r["q_type"]),
                    "content": r["content"],
                    "options": json.loads(r["options_json"] or "[]"),
                    "answer": r["answer"],
                    "explanation": r["explanation"],
                    "images": json.loads(r["images_json"] or "[]"),
                    "difficulty": int(r["difficulty"]),
                    "source_name": r["source_name"],
                    "source_url": r["source_url"],
                    "tags": tags_map.get(qid, []),
                    "status": r["status"] or "todo",
                    "status_name": STUDY_STATUSES.get(r["status"] or "todo", "未做"),
                    "wrong_count": int(r["wrong_count"] or 0),
                    "user_note": r["user_note"] or "",
                    "last_reviewed_at": r["last_reviewed_at"] or "",
                    "created_at": r["created_at"],
                    "updated_at": r["updated_at"],
                }
            )
        return results

    def get_by_code(self, code: str) -> dict[str, Any] | None:
        clean_code = code.strip().upper()
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT q.*, sr.status, sr.wrong_count, sr.user_note, sr.last_reviewed_at
                FROM questions q
                LEFT JOIN study_records sr ON sr.question_id = q.id
                WHERE UPPER(q.code) = ?
                """,
                (clean_code,),
            ).fetchone()
            if not row:
                return None
            return self._hydrate_rows(conn, [row])[0]

    def search(
        self,
        *,
        chapter: str | None = None,
        q_type: str | None = None,
        tag: str | None = None,
        status: str | None = None,
        keyword: str | None = None,
        difficulty: int | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[list[dict[str, Any]], int]:
        where: list[str] = []
        params: list[Any] = []

        if chapter:
            where.append("q.chapter = ?")
            params.append(chapter.strip())
        if q_type:
            where.append("q.q_type = ?")
            params.append(q_type.upper().strip())
        if status:
            where.append("COALESCE(sr.status, 'todo') = ?")
            params.append(status.strip())
        if difficulty:
            where.append("q.difficulty = ?")
            params.append(int(difficulty))
        if tag:
            where.append(
                """
                EXISTS (
                    SELECT 1 FROM question_tags qt
                    JOIN tags t ON t.id = qt.tag_id
                    WHERE qt.question_id = q.id AND t.name = ?
                )
                """
            )
            params.append(tag.strip())
        if keyword:
            kw = f"%{keyword.strip()}%"
            where.append(
                "(q.code LIKE ? OR q.content LIKE ? OR q.options_json LIKE ? OR q.explanation LIKE ? OR sr.user_note LIKE ?)"
            )
            params.extend([kw, kw, kw, kw, kw])

        where_sql = f"WHERE {' AND '.join(where)}" if where else ""
        base_from = """
            FROM questions q
            LEFT JOIN study_records sr ON sr.question_id = q.id
        """
        with self._connect() as conn:
            total = int(
                conn.execute(f"SELECT COUNT(*) {base_from} {where_sql}", params).fetchone()[0]
            )
            rows = conn.execute(
                f"""
                SELECT q.*, sr.status, sr.wrong_count, sr.user_note, sr.last_reviewed_at
                {base_from}
                {where_sql}
                ORDER BY q.chapter ASC, q.q_type ASC, q.code ASC
                LIMIT ? OFFSET ?
                """,
                [*params, limit, offset],
            ).fetchall()
            return self._hydrate_rows(conn, rows), total

    def update_study_record(
        self,
        code: str,
        *,
        status: str | None = None,
        wrong_delta: int = 0,
        user_note: str | None = None,
    ) -> bool:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT id FROM questions WHERE UPPER(code) = ?",
                (code.strip().upper(),),
            ).fetchone()
            if not row:
                return False
            qid = int(row["id"])
            conn.execute(
                "INSERT OR IGNORE INTO study_records (question_id, status) VALUES (?, 'todo')",
                (qid,),
            )
            updates: list[str] = ["last_reviewed_at = ?"]
            params: list[Any] = [_now_iso()]
            if status is not None and status in STUDY_STATUSES:
                updates.append("status = ?")
                params.append(status)
            if wrong_delta:
                updates.append("wrong_count = MAX(0, wrong_count + ?)")
                params.append(int(wrong_delta))
            if user_note is not None:
                updates.append("user_note = ?")
                params.append(user_note)
            params.append(qid)
            conn.execute(
                f"UPDATE study_records SET {', '.join(updates)} WHERE question_id = ?",
                params,
            )
            return True

    def update_question_meta(
        self,
        code: str,
        *,
        chapter: str | None = None,
        q_type: str | None = None,
        content: str | None = None,
        options: list[Any] | None = None,
        tags: list[str] | None = None,
        answer: str | None = None,
        explanation: str | None = None,
        difficulty: int | None = None,
        source_name: str | None = None,
    ) -> bool:
        """更新题目元信息。

        注意：题目编码 `code`（<SUBJECT>-<CHAPTER>-<TYPE>-<SEQ>）在创建后保持不可变，
        即使修改了章节或题型也不会重命名 `code`，以保证外部引用、个人笔记、AI 提问与 API URL 稳定。
        """
        if chapter is not None and chapter != "" and chapter not in self.chapters:
            raise ValueError(f"无效章节编号: {chapter}")
        clean_type: str | None = None
        if q_type is not None:
            clean_type = q_type.upper().strip()
            if clean_type not in QUESTION_TYPES:
                raise ValueError(f"无效题型代码: {q_type}")
        clean_answer: str | None = None
        if answer is not None:
            clean_answer = answer.strip()
            if not clean_answer:
                raise ValueError("答案不能为空")

        with self._connect() as conn:
            row = conn.execute(
                "SELECT id, chapter, content, options_json FROM questions WHERE UPPER(code) = ?",
                (code.strip().upper(),),
            ).fetchone()
            if not row:
                return False
            qid = int(row["id"])
            cur_chapter = chapter if (chapter and chapter in self.chapters) else row["chapter"]
            updates: list[str] = ["updated_at = ?"]
            params: list[Any] = [_now_iso()]
            if chapter and chapter in self.chapters:
                updates.append("chapter = ?")
                params.append(chapter)
            if clean_type is not None:
                updates.append("q_type = ?")
                params.append(clean_type)
            if content is not None:
                clean_content = content.strip()
                if not clean_content:
                    raise ValueError("题干不能为空")
                updates.append("content = ?")
                params.append(clean_content)
            else:
                clean_content = row["content"]
            if options is not None:
                norm_opts = normalize_options(options)
                updates.append("options_json = ?")
                params.append(json.dumps(norm_opts, ensure_ascii=False))
            else:
                norm_opts = json.loads(row["options_json"] or "[]")
            if content is not None or options is not None:
                new_hash = compute_content_hash(clean_content, norm_opts)
                dup = conn.execute(
                    "SELECT code FROM questions WHERE content_hash = ? AND id != ?",
                    (new_hash, qid),
                ).fetchone()
                if dup:
                    raise ValueError(f"修改后的题干/选项与题库中已有题目 {dup['code']} 重复")
                updates.append("content_hash = ?")
                params.append(new_hash)
            if clean_answer is not None:
                updates.append("answer = ?")
                params.append(clean_answer)
            if explanation is not None:
                updates.append("explanation = ?")
                params.append(explanation.strip())
            if difficulty is not None:
                updates.append("difficulty = ?")
                params.append(max(1, min(3, int(difficulty))))
            if source_name is not None:
                updates.append("source_name = ?")
                params.append(source_name.strip())
            params.append(qid)
            conn.execute(
                f"UPDATE questions SET {', '.join(updates)} WHERE id = ?",
                params,
            )
            if tags is not None:
                conn.execute("DELETE FROM question_tags WHERE question_id = ?", (qid,))
                for t in dict.fromkeys(x.strip() for x in tags if x.strip()):
                    tid = self._ensure_tag(conn, t, cur_chapter)
                    conn.execute(
                        "INSERT OR IGNORE INTO question_tags (question_id, tag_id) VALUES (?, ?)",
                        (qid, tid),
                    )
            return True

    def delete_question(self, code: str) -> bool:
        with self._connect() as conn:
            cur = conn.execute(
                "DELETE FROM questions WHERE UPPER(code) = ?",
                (code.strip().upper(),),
            )
            return cur.rowcount > 0

    def list_tags(self, chapter: str | None = None) -> list[dict[str, Any]]:
        with self._connect() as conn:
            if chapter:
                rows = conn.execute(
                    """
                    SELECT t.id, t.name, t.chapter, COUNT(qt.question_id) AS count
                    FROM tags t
                    LEFT JOIN question_tags qt ON qt.tag_id = t.id
                    WHERE t.chapter = ?
                    GROUP BY t.id
                    ORDER BY count DESC, t.id ASC
                    """,
                    (chapter,),
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT t.id, t.name, t.chapter, COUNT(qt.question_id) AS count
                    FROM tags t
                    LEFT JOIN question_tags qt ON qt.tag_id = t.id
                    GROUP BY t.id
                    ORDER BY t.chapter ASC, count DESC, t.id ASC
                    """
                ).fetchall()
            return [dict(r) for r in rows]

    def get_stats(self) -> dict[str, Any]:
        with self._connect() as conn:
            total = int(conn.execute("SELECT COUNT(*) FROM questions").fetchone()[0])
            by_chapter = {
                r["chapter"]: int(r["cnt"])
                for r in conn.execute(
                    "SELECT chapter, COUNT(*) AS cnt FROM questions GROUP BY chapter"
                ).fetchall()
            }
            by_type = {
                r["q_type"]: int(r["cnt"])
                for r in conn.execute(
                    "SELECT q_type, COUNT(*) AS cnt FROM questions GROUP BY q_type"
                ).fetchall()
            }
            by_status = {
                r["status"]: int(r["cnt"])
                for r in conn.execute(
                    """
                    SELECT COALESCE(sr.status, 'todo') AS status, COUNT(*) AS cnt
                    FROM questions q
                    LEFT JOIN study_records sr ON sr.question_id = q.id
                    GROUP BY COALESCE(sr.status, 'todo')
                    """
                ).fetchall()
            }
            return {
                "total": total,
                "by_chapter": by_chapter,
                "by_type": by_type,
                "by_status": by_status,
            }
