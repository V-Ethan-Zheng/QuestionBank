from __future__ import annotations

import ast
import importlib.util
import tempfile
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
APP_PATH = PROJECT_ROOT / "app.py"
TEMPLATE_PATH = PROJECT_ROOT / "templates" / "index.html"
HAS_FLASK = importlib.util.find_spec("flask") is not None


class TestAppContracts(unittest.TestCase):
    def test_app_ast_and_no_import_time_db_write(self) -> None:
        source = APP_PATH.read_text(encoding="utf-8")
        tree = ast.parse(source, filename=str(APP_PATH))

        # Ensure module top-level does not instantiate QuestionBankDB or call init_db()
        top_level_calls: list[str] = []
        for node in tree.body:
            if isinstance(node, ast.Assign) and isinstance(node.value, ast.Call):
                func = node.value.func
                if isinstance(func, ast.Name):
                    top_level_calls.append(func.id)
            elif isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
                func = node.value.func
                if isinstance(func, ast.Attribute):
                    top_level_calls.append(func.attr)
                elif isinstance(func, ast.Name):
                    top_level_calls.append(func.id)

        self.assertNotIn("QuestionBankDB", top_level_calls)
        self.assertNotIn("init_db", top_level_calls)
        self.assertIn("create_app", top_level_calls)
        self.assertNotIn("force=True", source)

    def test_template_contains_multi_subject_pagination_edit_and_fixed_check(self) -> None:
        html = TEMPLATE_PATH.read_text(encoding="utf-8")
        self.assertIn("subject-tab", html)
        self.assertIn("paginationBar", html)
        self.assertIn("editModal", html)
        self.assertIn("submitMultiChoice", html)
        self.assertIn("normalizeAnswerLetters", html)
        self.assertIn("/api/seed", html)
        self.assertIn("/meta?subject=", html)


@unittest.skipUnless(HAS_FLASK, "flask is not installed in current Python environment")
class TestFlaskAppEndpoints(unittest.TestCase):
    def test_import_app_writes_no_files(self) -> None:
        import app as app_module

        data_dir = PROJECT_ROOT / "data"
        self.assertFalse((data_dir / "question_bank.db").exists())
        self.assertFalse((data_dir / "cn_question_bank.db").exists())
        self.assertTrue(callable(app_module.create_app))

    def test_multi_subject_crud_seed_and_validation(self) -> None:
        from app import create_app

        with tempfile.TemporaryDirectory() as tmp:
            ds_path = Path(tmp) / "ds.db"
            cn_path = Path(tmp) / "cn.db"
            flask_app = create_app(default_subject="ds", db_paths={"ds": ds_path, "cn": cn_path})
            client = flask_app.test_client()

            # Meta & seed for DS and CN
            r_meta_ds = client.get("/api/meta?subject=ds")
            self.assertEqual(r_meta_ds.status_code, 200)
            self.assertEqual(r_meta_ds.get_json()["subject"], "ds")

            r_bad_subj = client.get("/api/meta?subject=invalid")
            self.assertEqual(r_bad_subj.status_code, 400)

            r_seed_cn = client.post("/api/seed?subject=cn")
            self.assertEqual(r_seed_cn.status_code, 200)
            self.assertEqual(r_seed_cn.get_json()["added"], 5)

            # Create & validate options/difficulty
            r_bad_opts = client.post(
                "/api/questions?subject=ds",
                json={"content": "题干", "answer": "A", "options": "not-a-list"},
            )
            self.assertEqual(r_bad_opts.status_code, 400)

            r_bad_diff = client.post(
                "/api/questions?subject=ds",
                json={"content": "题干", "answer": "A", "difficulty": "abc"},
            )
            self.assertEqual(r_bad_diff.status_code, 400)

            r_bad_json = client.post(
                "/api/questions?subject=ds",
                data="{invalid",
                content_type="application/json",
            )
            self.assertEqual(r_bad_json.status_code, 400)

            r_create = client.post(
                "/api/questions?subject=ds",
                json={
                    "chapter": "02",
                    "q_type": "SC",
                    "content": "Web 创建测试题",
                    "options": ["A. 1", "B. 2"],
                    "answer": "A",
                },
            )
            self.assertEqual(r_create.status_code, 201)
            code = r_create.get_json()["code"]
            self.assertTrue(code.startswith("DS-"))

            # PATCH meta & validation
            r_patch_bad = client.patch(
                f"/api/questions/{code}/meta",
                json={"chapter": "08"},
            )
            self.assertEqual(r_patch_bad.status_code, 400)

            r_patch_ok = client.patch(
                f"/api/questions/{code}/meta",
                json={"chapter": "06", "answer": "B"},
            )
            self.assertEqual(r_patch_ok.status_code, 200)
            self.assertEqual(r_patch_ok.get_json()["question"]["chapter"], "06")

            # Study update & bad wrong_delta
            r_study_bad = client.post(
                f"/api/questions/{code}/study",
                json={"wrong_delta": "bad"},
            )
            self.assertEqual(r_study_bad.status_code, 400)

            r_study_ok = client.post(
                f"/api/questions/{code}/study",
                json={"status": "wrong", "wrong_delta": 1, "user_note": "note"},
            )
            self.assertEqual(r_study_ok.status_code, 200)
            self.assertEqual(r_study_ok.get_json()["question"]["wrong_count"], 1)

            # Media image served from per-subject images_dir
            img_dir = ds_path.parent / "images"
            img_dir.mkdir(parents=True, exist_ok=True)
            (img_dir / "demo.txt").write_bytes(b"img-bytes")
            r_img = client.get("/media/images/demo.txt?subject=ds")
            self.assertEqual(r_img.status_code, 200)
            self.assertEqual(r_img.data, b"img-bytes")
            r_img.close()


if __name__ == "__main__":
    unittest.main()
