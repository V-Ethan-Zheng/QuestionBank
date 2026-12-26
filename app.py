"""多学科复习题库本地 Web 服务（Flask）。"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

from flask import Flask, jsonify, render_template, request, send_from_directory

sys.path.insert(0, str(Path(__file__).resolve().parent))

from db import QuestionBankDB
from scrapers.sample_seed import seed_samples
from taxonomy import QUESTION_TYPES, STUDY_STATUSES, SUBJECTS, detect_subject_from_code


def _parse_int(value: Any, field_name: str) -> int:
    if isinstance(value, bool):
        raise ValueError(f"{field_name} 必须是整数")
    try:
        return int(value)
    except (ValueError, TypeError) as exc:
        raise ValueError(f"{field_name} 必须是整数") from exc


def _validate_options(raw_options: Any) -> list[Any] | None:
    if raw_options is None:
        return None
    if not isinstance(raw_options, list) or not all(
        isinstance(item, (str, dict)) for item in raw_options
    ):
        raise ValueError("options 必须是字符串或对象数组")
    return raw_options


def _parse_tags(raw_tags: Any) -> list[str] | None:
    if raw_tags is None:
        return None
    if isinstance(raw_tags, str):
        return [t.strip() for t in raw_tags.replace("，", ",").split(",") if t.strip()]
    if isinstance(raw_tags, list):
        if not all(isinstance(t, str) for t in raw_tags):
            raise ValueError("tags 列表元素必须是字符串")
        return [t.strip() for t in raw_tags if t.strip()]
    raise ValueError("tags 必须是字符串或字符串数组")


def create_app(
    default_subject: str = "ds",
    db_paths: dict[str, Path | str] | None = None,
) -> Flask:
    """创建并配置 Flask 应用（惰性初始化各学科数据库，导入期不写盘）。"""
    if default_subject not in SUBJECTS:
        raise ValueError(f"不支持的默认学科代码: {default_subject}")

    flask_app = Flask(__name__, template_folder="templates")
    dbs: dict[str, QuestionBankDB] = {}
    custom_paths = dict(db_paths or {})

    def get_db(subject: str) -> QuestionBankDB:
        if subject not in SUBJECTS:
            raise ValueError(f"不支持的学科代码: {subject}")
        if subject not in dbs:
            sdb = QuestionBankDB(db_path=custom_paths.get(subject), subject=subject)
            sdb.init_db()
            dbs[subject] = sdb
        return dbs[subject]

    def resolve_subject(code: str | None = None) -> str:
        req_subject = request.args.get("subject")
        if req_subject is not None and req_subject != "":
            clean = req_subject.strip().lower()
            if clean not in SUBJECTS:
                raise ValueError(f"不支持的学科代码: {req_subject}")
            return clean
        if code is not None:
            inferred = detect_subject_from_code(code, default=None)
            if inferred is None:
                raise ValueError(f"无法识别题目编码所属学科: {code}")
            return inferred
        return default_subject

    @flask_app.route("/")
    def index():
        return render_template("index.html", default_subject=default_subject)

    @flask_app.route("/media/images/<path:filename>")
    def serve_image(filename: str):
        try:
            subject = resolve_subject()
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400
        return send_from_directory(get_db(subject).images_dir, filename)

    @flask_app.route("/api/meta")
    def api_meta():
        try:
            subject = resolve_subject()
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400
        sdb = get_db(subject)
        cfg = SUBJECTS[subject]
        chapter = request.args.get("chapter") or None
        ordered_keys = [k for k in ("ds", "cn") if k in SUBJECTS] + [
            k for k in SUBJECTS if k not in ("ds", "cn")
        ]
        subjects_list = [
            {
                "key": k,
                "name": SUBJECTS[k]["name"],
                "prefix": SUBJECTS[k]["prefix"],
            }
            for k in ordered_keys
        ]
        return jsonify(
            {
                "subject": subject,
                "subject_name": cfg["name"],
                "prefix": cfg["prefix"],
                "subjects": subjects_list,
                "chapters": cfg["chapters"],
                "question_types": QUESTION_TYPES,
                "study_statuses": STUDY_STATUSES,
                "tags": sdb.list_tags(chapter=chapter),
                "stats": sdb.get_stats(),
            }
        )

    @flask_app.route("/api/questions", methods=["GET"])
    def api_list_questions():
        try:
            subject = resolve_subject()
            raw_diff = request.args.get("difficulty")
            difficulty = (
                _parse_int(raw_diff, "difficulty")
                if raw_diff not in (None, "")
                else None
            )
            raw_limit = request.args.get("limit")
            limit = min(
                200,
                max(
                    1,
                    _parse_int(raw_limit, "limit")
                    if raw_limit not in (None, "")
                    else 50,
                ),
            )
            raw_offset = request.args.get("offset")
            offset = max(
                0,
                _parse_int(raw_offset, "offset")
                if raw_offset not in (None, "")
                else 0,
            )
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400

        sdb = get_db(subject)
        items, total = sdb.search(
            chapter=request.args.get("chapter") or None,
            q_type=request.args.get("q_type") or None,
            tag=request.args.get("tag") or None,
            status=request.args.get("status") or None,
            keyword=request.args.get("q") or None,
            difficulty=difficulty,
            limit=limit,
            offset=offset,
        )
        return jsonify(
            {
                "items": items,
                "total": total,
                "limit": limit,
                "offset": offset,
                "subject": subject,
            }
        )

    @flask_app.route("/api/questions", methods=["POST"])
    def api_create_question():
        try:
            subject = resolve_subject()
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400

        payload = request.get_json(silent=True)
        if payload is None or not isinstance(payload, dict):
            return jsonify({"error": "请求体必须是有效的 JSON 对象"}), 400

        raw_content = payload.get("content")
        raw_answer = payload.get("answer")
        if not isinstance(raw_content, str) or not isinstance(raw_answer, str):
            return jsonify({"error": "题干和正确答案不能为空"}), 400
        content = raw_content.strip()
        answer = raw_answer.strip()
        if not content or not answer:
            return jsonify({"error": "题干和正确答案不能为空"}), 400

        try:
            options = _validate_options(payload.get("options")) or []
            tags = _parse_tags(payload.get("tags")) or []
            raw_diff = payload.get("difficulty")
            difficulty = _parse_int(raw_diff, "difficulty") if raw_diff is not None else 2
            sdb = get_db(subject)
            code, created = sdb.add_question(
                content=content,
                answer=answer,
                q_type=payload.get("q_type") or "SC",
                chapter=payload.get("chapter") or None,
                options=options,
                explanation=payload.get("explanation") or "",
                tags=tags,
                difficulty=difficulty,
                source_name=payload.get("source_name") or "手动录入",
                source_url=payload.get("source_url") or "",
            )
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400

        question = sdb.get_by_code(code)
        return jsonify(
            {"code": code, "created": created, "subject": subject, "question": question}
        ), (201 if created else 200)

    @flask_app.route("/api/questions/<code>", methods=["GET"])
    def api_get_question(code: str):
        try:
            subject = resolve_subject(code)
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400
        q = get_db(subject).get_by_code(code)
        if not q:
            return jsonify({"error": "题目不存在"}), 404
        return jsonify(q)

    @flask_app.route("/api/questions/<code>", methods=["DELETE"])
    def api_delete_question(code: str):
        try:
            subject = resolve_subject(code)
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400
        ok = get_db(subject).delete_question(code)
        if not ok:
            return jsonify({"error": "题目不存在"}), 404
        return jsonify({"ok": True})

    @flask_app.route("/api/questions/<code>/study", methods=["POST"])
    def api_update_study(code: str):
        try:
            subject = resolve_subject(code)
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400

        payload = request.get_json(silent=True)
        if payload is None or not isinstance(payload, dict):
            return jsonify({"error": "请求体必须是有效的 JSON 对象"}), 400

        status = payload.get("status")
        if status is not None and status not in STUDY_STATUSES:
            return jsonify({"error": f"无效复习状态: {status}"}), 400

        try:
            raw_delta = payload.get("wrong_delta")
            wrong_delta = _parse_int(raw_delta, "wrong_delta") if raw_delta is not None else 0
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400

        user_note = payload.get("user_note")
        if user_note is not None and not isinstance(user_note, str):
            return jsonify({"error": "user_note 必须是字符串"}), 400

        sdb = get_db(subject)
        ok = sdb.update_study_record(
            code,
            status=status,
            wrong_delta=wrong_delta,
            user_note=user_note,
        )
        if not ok:
            return jsonify({"error": "题目不存在"}), 404
        return jsonify({"ok": True, "question": sdb.get_by_code(code)})

    @flask_app.route("/api/questions/<code>/meta", methods=["PATCH"])
    def api_update_meta(code: str):
        try:
            subject = resolve_subject(code)
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400

        payload = request.get_json(silent=True)
        if payload is None or not isinstance(payload, dict):
            return jsonify({"error": "请求体必须是有效的 JSON 对象"}), 400

        try:
            options = _validate_options(payload.get("options")) if "options" in payload else None
            tags = _parse_tags(payload.get("tags")) if "tags" in payload else None
            raw_diff = payload.get("difficulty")
            difficulty = _parse_int(raw_diff, "difficulty") if raw_diff is not None else None
            sdb = get_db(subject)
            ok = sdb.update_question_meta(
                code,
                chapter=payload.get("chapter"),
                q_type=payload.get("q_type"),
                content=payload.get("content"),
                options=options,
                tags=tags,
                answer=payload.get("answer"),
                explanation=payload.get("explanation"),
                difficulty=difficulty,
                source_name=payload.get("source_name"),
            )
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400

        if not ok:
            return jsonify({"error": "题目不存在"}), 404
        return jsonify({"ok": True, "question": sdb.get_by_code(code)})

    @flask_app.route("/api/seed", methods=["POST"])
    def api_seed():
        try:
            subject = resolve_subject()
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400
        res = seed_samples(get_db(subject))
        return jsonify({"ok": True, "subject": subject, **res})

    return flask_app


app = create_app()


def main() -> None:
    parser = argparse.ArgumentParser(description="启动多学科复习题库本地 Web 界面")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=5050)
    parser.add_argument(
        "--subject",
        choices=list(SUBJECTS.keys()),
        default="ds",
        help="默认打开的学科空间（ds / cn）",
    )
    args = parser.parse_args()
    application = create_app(default_subject=args.subject)
    print(
        f"多学科题库 Web 服务已启动 ({SUBJECTS[args.subject]['name']}): http://{args.host}:{args.port}"
    )
    application.run(host=args.host, port=args.port, debug=False)


if __name__ == "__main__":
    main()
