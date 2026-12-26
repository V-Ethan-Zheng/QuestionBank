from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CLI_PATH = PROJECT_ROOT / "qb_cli.py"


class TestCLI(unittest.TestCase):
    def _run_cli(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, "-B", str(CLI_PATH), *args],
            cwd=str(PROJECT_ROOT),
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )

    def test_ds_init_seed_show_search_mark_delete(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_file = str(Path(tmp) / "cli_ds.db")

            res = self._run_cli("--subject", "ds", "--db", db_file, "init", "--seed")
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertIn("新增 5 题", res.stdout)

            res_stats = self._run_cli("--subject", "ds", "--db", db_file, "stats")
            self.assertEqual(res_stats.returncode, 0, res_stats.stderr)
            self.assertIn("题库总题数: 5", res_stats.stdout)

            res_show = self._run_cli("--db", db_file, "show", "DS-02-SC-001", "--json")
            self.assertEqual(res_show.returncode, 0, res_show.stderr)
            data = json.loads(res_show.stdout)
            self.assertEqual(data["code"], "DS-02-SC-001")

            res_search = self._run_cli("--subject", "ds", "--db", db_file, "search", "--chapter", "06")
            self.assertEqual(res_search.returncode, 0, res_search.stderr)
            self.assertIn("DS-06-FB-001", res_search.stdout)

            res_mark = self._run_cli(
                "--db", db_file, "mark", "DS-06-FB-001", "--status", "wrong", "--note", "CLI笔记"
            )
            self.assertEqual(res_mark.returncode, 0, res_mark.stderr)
            show_marked = json.loads(
                self._run_cli("--db", db_file, "show", "DS-06-FB-001", "--json").stdout
            )
            self.assertEqual(show_marked["status"], "wrong")
            self.assertEqual(show_marked["wrong_count"], 1)
            self.assertEqual(show_marked["user_note"], "CLI笔记")

            res_del = self._run_cli("--db", db_file, "delete", "DS-06-FB-001")
            self.assertEqual(res_del.returncode, 0, res_del.stderr)

            res_missing = self._run_cli("--db", db_file, "show", "DS-06-FB-001")
            self.assertEqual(res_missing.returncode, 1)

    def test_cn_init_seed_and_import(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_file = str(Path(tmp) / "cli_cn.db")
            res = self._run_cli("--subject", "cn", "--db", db_file, "init", "--seed")
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertIn("新增 5 题", res.stdout)

            # Re-importing sample_cn.json skips duplicates
            res_imp = self._run_cli(
                "--subject", "cn", "--db", db_file, "import", str(PROJECT_ROOT / "samples" / "sample_cn.json")
            )
            self.assertEqual(res_imp.returncode, 0, res_imp.stderr)
            self.assertIn("新增 0 题，跳过重复 5 题", res_imp.stdout)


if __name__ == "__main__":
    unittest.main()
