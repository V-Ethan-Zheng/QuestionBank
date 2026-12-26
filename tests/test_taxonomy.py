from __future__ import annotations

import unittest

from taxonomy import (
    CHAPTERS,
    CN_CHAPTERS,
    CN_TAG_RULES,
    DEFAULT_TAG_RULES,
    SUBJECTS,
    detect_subject_from_code,
    infer_chapter_and_tags,
)


class TestTaxonomy(unittest.TestCase):
    def test_chapters_and_subjects_structure(self) -> None:
        self.assertIn("ds", SUBJECTS)
        self.assertIn("cn", SUBJECTS)
        # DS chapters intentionally omit "08" (9 chapters + "00")
        self.assertNotIn("08", CHAPTERS)
        self.assertEqual(len(CHAPTERS), 10)
        # CN chapters 01..07 + "00"
        self.assertEqual(len(CN_CHAPTERS), 8)

    def test_detect_subject_from_code(self) -> None:
        self.assertEqual(detect_subject_from_code("DS-06-FB-001"), "ds")
        self.assertEqual(detect_subject_from_code(" cn-04-sc-002 "), "cn")
        self.assertEqual(detect_subject_from_code("XX-01-SC-001"), "ds")
        self.assertIsNone(detect_subject_from_code("XX-01-SC-001", default=None))
        self.assertIsNone(detect_subject_from_code("", default=None))

    def test_infer_chapter_and_tags(self) -> None:
        chap, tags = infer_chapter_and_tags(
            "使用 Dijkstra 算法求解带权有向图的最短路径",
            chapters=CHAPTERS,
            tag_rules=DEFAULT_TAG_RULES,
        )
        self.assertEqual(chap, "07")
        self.assertIn("最短路径", tags)

        cn_chap, cn_tags = infer_chapter_and_tags(
            "TCP 三次握手与慢开始拥塞窗口控制",
            chapters=CN_CHAPTERS,
            tag_rules=CN_TAG_RULES,
        )
        self.assertEqual(cn_chap, "05")
        self.assertIn("TCP连接管理", cn_tags)
        self.assertIn("TCP拥塞控制", cn_tags)

        fallback_chap, fallback_tags = infer_chapter_and_tags("完全无关的描述文本")
        self.assertEqual(fallback_chap, "00")
        self.assertEqual(fallback_tags, [])


if __name__ == "__main__":
    unittest.main()
