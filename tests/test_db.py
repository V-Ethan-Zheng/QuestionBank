from __future__ import annotations

import sqlite3
import tempfile
import unittest
from pathlib import Path

from db import DATA_DIR, QuestionBankDB
from scrapers.json_importer import import_from_json
from scrapers.sample_seed import seed_samples

PROJECT_ROOT = Path(__file__).resolve().parent.parent


class TestQuestionBankDB(unittest.TestCase):
    def test_temp_db_isolation_and_cleanup(self) -> None:
        """Temp DB does not touch repo data/images/ and closes connections cleanly on Windows."""
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "isolated.db"
            db = QuestionBankDB(db_path=db_path, subject="ds")
            db.init_db()
            self.assertEqual(db.images_dir, Path(tmp) / "images")
            code, created = db.add_question(
                content="顺序表支持随机存取的时间复杂度是（ ）。",
                options=["A. O(1)", "B. O(n)"],
                answer="A",
                chapter="02",
                q_type="SC",
            )
            self.assertTrue(created)
            self.assertEqual(code, "DS-02-SC-001")
            self.assertIsNotNone(db.get_by_code(code))
        # Exiting TemporaryDirectory must succeed without WinError 32
        self.assertFalse((DATA_DIR / "images").exists())

    def test_add_question_validation_and_dedup(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db = QuestionBankDB(db_path=Path(tmp) / "ds.db", subject="ds")
            db.init_db()

            with self.assertRaises(ValueError):
                db.add_question(content="   ", answer="A")
            with self.assertRaises(ValueError):
                db.add_question(content="有效题干", answer="   ")
            with self.assertRaises(ValueError):
                db.add_question(content="有效题干", answer="A", chapter="08")

            c1, created1 = db.add_question(
                content="二叉树第 i 层最多有多少个结点？",
                options=["A. 2^(i-1)", "B. 2^i"],
                answer="A",
                q_type="SC",
            )
            c2, created2 = db.add_question(
                content="  二叉树第 i 层最多有 多少个结点？ ",
                options=["A. 2^(i-1)", "B. 2^i"],
                answer="A",
                q_type="SC",
            )
            self.assertTrue(created1)
            self.assertFalse(created2)
            self.assertEqual(c1, c2)
            self.assertTrue(c1.startswith("DS-06-SC-"))

    def test_update_meta_validation_and_immutable_code(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db = QuestionBankDB(db_path=Path(tmp) / "ds.db", subject="ds")
            db.init_db()

            c1, _ = db.add_question(
                content="测试题干1",
                options=["A. 1", "B. 2"],
                answer="A",
                chapter="02",
                q_type="SC",
            )
            c2, _ = db.add_question(
                content="测试题干2",
                options=["A. 3", "B. 4"],
                answer="B",
                chapter="02",
                q_type="SC",
            )

            with self.assertRaises(ValueError):
                db.update_question_meta(c1, chapter="08")
            with self.assertRaises(ValueError):
                db.update_question_meta(c1, q_type="INVALID")
            with self.assertRaises(ValueError):
                db.update_question_meta(c1, answer="   ")
            with self.assertRaises(ValueError):
                db.update_question_meta(c1, content="   ")
            with self.assertRaises(ValueError):
                db.update_question_meta(c1, content="测试题干2", options=["A. 3", "B. 4"])

            ok = db.update_question_meta(
                c1,
                chapter="06",
                q_type="MC",
                answer="AB",
                tags=["二叉树性质", "自定义标签"],
                difficulty=3,
            )
            self.assertTrue(ok)
            updated = db.get_by_code(c1)
            self.assertIsNotNone(updated)
            assert updated is not None
            # Code stays immutable even after chapter/q_type update
            self.assertEqual(updated["code"], c1)
            self.assertEqual(updated["chapter"], "06")
            self.assertEqual(updated["q_type"], "MC")
            self.assertEqual(updated["answer"], "AB")
            self.assertEqual(updated["difficulty"], 3)
            self.assertIn("自定义标签", updated["tags"])
            self.assertFalse(db.update_question_meta("DS-99-SC-999", answer="A"))
            self.assertNotEqual(c1, c2)

    def test_study_record_and_cascade_delete(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "cn.db"
            db = QuestionBankDB(db_path=db_path, subject="cn")
            db.init_db()

            code, _ = db.add_question(
                content="TCP 协议工作在 OSI 模型的哪一层？",
                options=["A. 网络层", "B. 传输层"],
                answer="B",
                chapter="05",
                q_type="SC",
            )
            self.assertTrue(
                db.update_study_record(code, status="wrong", wrong_delta=2, user_note="易错点")
            )
            q = db.get_by_code(code)
            assert q is not None
            self.assertEqual(q["status"], "wrong")
            self.assertEqual(q["wrong_count"], 2)
            self.assertEqual(q["user_note"], "易错点")

            # wrong_count clamps at 0
            db.update_study_record(code, status="mastered", wrong_delta=-10)
            q = db.get_by_code(code)
            assert q is not None
            self.assertEqual(q["wrong_count"], 0)
            self.assertEqual(q["status"], "mastered")

            self.assertTrue(db.delete_question(code))
            self.assertIsNone(db.get_by_code(code))
            self.assertFalse(db.delete_question(code))

            # Verify no orphan rows in study_records or question_tags
            conn = sqlite3.connect(db_path)
            try:
                sr_cnt = conn.execute("SELECT COUNT(*) FROM study_records").fetchone()[0]
                qt_cnt = conn.execute("SELECT COUNT(*) FROM question_tags").fetchone()[0]
                self.assertEqual(sr_cnt, 0)
                self.assertEqual(qt_cnt, 0)
            finally:
                conn.close()

    def test_seed_and_json_import_both_subjects(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ds_db = QuestionBankDB(db_path=Path(tmp) / "ds.db", subject="ds")
            ds_db.init_db()
            res_ds = seed_samples(ds_db)
            self.assertEqual(res_ds["added"], 5)
            self.assertEqual(seed_samples(ds_db)["skipped"], 5)

            cn_db = QuestionBankDB(db_path=Path(tmp) / "cn.db", subject="cn")
            cn_db.init_db()
            res_cn = seed_samples(cn_db)
            self.assertEqual(res_cn["added"], 5)
            items, total = cn_db.search(limit=10)
            self.assertEqual(total, 5)
            self.assertTrue(all(it["code"].startswith("CN-") for it in items))

            # Importing sample JSONs into fresh DBs works cleanly
            ds_db2 = QuestionBankDB(db_path=Path(tmp) / "ds2.db", subject="ds")
            ds_db2.init_db()
            imp_ds = import_from_json(PROJECT_ROOT / "samples" / "sample_ds.json", ds_db2)
            self.assertEqual(imp_ds["added_count"], 5)

            cn_db2 = QuestionBankDB(db_path=Path(tmp) / "cn2.db", subject="cn")
            cn_db2.init_db()
            imp_cn = import_from_json(PROJECT_ROOT / "samples" / "sample_cn.json", cn_db2)
            self.assertEqual(imp_cn["added_count"], 5)


if __name__ == "__main__":
    unittest.main()
