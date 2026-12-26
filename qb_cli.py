"""多学科复习题库 CLI 工具：用于快速按编码查题、多维筛选、导入和查看统计。"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# 确保直接运行脚本时能导入同目录模块
sys.path.insert(0, str(Path(__file__).resolve().parent))

from db import QuestionBankDB
from scrapers.json_importer import import_from_json
from scrapers.sample_seed import seed_samples
from taxonomy import QUESTION_TYPES, STUDY_STATUSES, SUBJECTS, detect_subject_from_code


def _print_question_detail(q: dict) -> None:
    print("=" * 68)
    print(f"编码: {q['code']}  |  章节: {q['chapter_name']}  |  题型: {q['q_type_name']}")
    tags = ", ".join(q["tags"]) if q["tags"] else "无"
    print(f"知识点: {tags}  |  状态: {q['status_name']} (错题次数: {q['wrong_count']})")
    if q["source_name"] or q["source_url"]:
        print(f"来源: {q['source_name']} {q['source_url']}".strip())
    print("-" * 68)
    print(q["content"])
    if q["options"]:
        print()
        for opt in q["options"]:
            print(f"  {opt['key']}. {opt['text']}")
    if q["images"]:
        print("\n配图:")
        for img in q["images"]:
            print(f"  - data/{img}")
    print("-" * 68)
    print(f"【参考答案】 {q['answer']}")
    if q["explanation"]:
        print(f"【解析】 {q['explanation']}")
    if q["user_note"]:
        print(f"【个人笔记】 {q['user_note']}")
    print("=" * 68)


def cmd_init(args: argparse.Namespace, db: QuestionBankDB) -> None:
    db.init_db()
    print(f"数据库已初始化: {db.db_path}")
    if args.seed:
        res = seed_samples(db)
        print(f"示例题目导入完成: 新增 {res['added']} 题，跳过重复 {res['skipped']} 题。")


def cmd_show(args: argparse.Namespace, db: QuestionBankDB) -> None:
    q = db.get_by_code(args.code)
    if not q:
        print(f"未找到编码为 {args.code} 的题目。", file=sys.stderr)
        sys.exit(1)
    if args.json:
        print(json.dumps(q, ensure_ascii=False, indent=2))
    else:
        _print_question_detail(q)


def cmd_search(args: argparse.Namespace, db: QuestionBankDB) -> None:
    items, total = db.search(
        chapter=args.chapter,
        q_type=args.type,
        tag=args.tag,
        status=args.status,
        keyword=args.q,
        limit=args.limit,
    )
    print(f"共匹配 {total} 道题（显示前 {len(items)} 道）：")
    for q in items:
        tags = ",".join(q["tags"]) if q["tags"] else "-"
        preview = q["content"].replace("\n", " ")
        if len(preview) > 54:
            preview = preview[:54] + "..."
        print(f"  [{q['code']}] ({q['q_type_name']}|{q['status_name']}|{tags}) {preview}")


def cmd_stats(_args: argparse.Namespace, db: QuestionBankDB) -> None:
    stats = db.get_stats()
    print(f"【{db.subject_name}】题库总题数: {stats['total']}")
    print("\n按章节分布:")
    for chap, name in db.chapters.items():
        cnt = stats["by_chapter"].get(chap, 0)
        if cnt:
            print(f"  {chap} {name}: {cnt}")
    print("\n按题型分布:")
    for qt, name in QUESTION_TYPES.items():
        cnt = stats["by_type"].get(qt, 0)
        if cnt:
            print(f"  {qt} ({name}): {cnt}")
    print("\n按复习状态分布:")
    for st, name in STUDY_STATUSES.items():
        cnt = stats["by_status"].get(st, 0)
        if cnt:
            print(f"  {st} ({name}): {cnt}")


def cmd_import(args: argparse.Namespace, db: QuestionBankDB) -> None:
    db.init_db()
    res = import_from_json(args.file, db)
    print(
        f"导入完成 ({res['file']}): 新增 {res['added_count']} 题，跳过重复 {res['skipped_count']} 题。"
    )
    if res["added_codes"]:
        print("新增编码:", ", ".join(res["added_codes"][:20]))


def cmd_mark(args: argparse.Namespace, db: QuestionBankDB) -> None:
    wrong_delta = 1 if args.status == "wrong" else 0
    ok = db.update_study_record(
        args.code,
        status=args.status,
        wrong_delta=wrong_delta,
        user_note=args.note,
    )
    if not ok:
        print(f"未找到编码为 {args.code} 的题目。", file=sys.stderr)
        sys.exit(1)
    print(f"已更新 {args.code.upper()} 的复习记录。")


def cmd_delete(args: argparse.Namespace, db: QuestionBankDB) -> None:
    ok = db.delete_question(args.code)
    if not ok:
        print(f"未找到编码为 {args.code} 的题目。", file=sys.stderr)
        sys.exit(1)
    print(f"已删除题目 {args.code.upper()}。")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="多学科复习题库命令行工具（支持 ds / cn）")
    parser.add_argument(
        "--subject",
        choices=list(SUBJECTS.keys()),
        default=None,
        help="学科空间：ds (数据结构) / cn (计算机网络)；按编码查询时可自动识别",
    )
    parser.add_argument(
        "--db",
        default=None,
        help="自定义 SQLite 数据库文件路径（默认使用 data/ 目录）",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="初始化 SQLite 数据库")
    p_init.add_argument("--seed", action="store_true", help="同时写入 5 道内置示例题")
    p_init.set_defaults(func=cmd_init)

    p_show = sub.add_parser("show", help="按题目编码查看完整题干、答案与解析")
    p_show.add_argument("code", help="题目编码，例如 DS-06-FB-001")
    p_show.add_argument("--json", action="store_true", help="以 JSON 格式输出")
    p_show.set_defaults(func=cmd_show)

    p_search = sub.add_parser("search", help="按章节、题型、知识点、状态或关键词检索题目")
    p_search.add_argument("--chapter", help="章节号，如 02, 06, 07, 09, 10")
    p_search.add_argument("--type", help="题型代码：SC, MC, TF, FB, SA, CODE")
    p_search.add_argument("--tag", help="知识点标签名称")
    p_search.add_argument("--status", choices=list(STUDY_STATUSES.keys()), help="复习状态")
    p_search.add_argument("--q", help="关键词或编码片段")
    p_search.add_argument("--limit", type=int, default=30, help="最多显示条数")
    p_search.set_defaults(func=cmd_search)

    p_stats = sub.add_parser("stats", help="查看题库统计信息")
    p_stats.set_defaults(func=cmd_stats)

    p_import = sub.add_parser("import", help="从 JSON 文件批量导入题目")
    p_import.add_argument("file", help="JSON 文件路径")
    p_import.set_defaults(func=cmd_import)

    p_mark = sub.add_parser("mark", help="更新题目复习状态或个人笔记")
    p_mark.add_argument("code", help="题目编码")
    p_mark.add_argument("--status", choices=list(STUDY_STATUSES.keys()), help="状态")
    p_mark.add_argument("--note", help="个人笔记")
    p_mark.set_defaults(func=cmd_mark)

    p_del = sub.add_parser("delete", help="按编码删除题目")
    p_del.add_argument("code", help="题目编码")
    p_del.set_defaults(func=cmd_delete)

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    subject = args.subject
    if subject is None:
        if hasattr(args, "code") and args.code:
            subject = detect_subject_from_code(args.code)
        else:
            subject = "ds"
    db = QuestionBankDB(db_path=args.db, subject=subject)
    if args.command != "init":
        db.init_db()
    args.func(args, db)


if __name__ == "__main__":
    main()
