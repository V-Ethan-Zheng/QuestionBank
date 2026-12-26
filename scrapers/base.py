"""通用爬虫基类：负责 HTTP 抓取、图片本地化、去重与统一入库。"""

from __future__ import annotations

import hashlib
import mimetypes
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

from db import IMAGES_DIR, QuestionBankDB


@dataclass
class ScrapedQuestion:
    content: str
    answer: str
    q_type: str = "SC"
    chapter: str | None = None
    options: list[Any] = field(default_factory=list)
    explanation: str = ""
    tags: list[str] = field(default_factory=list)
    images: list[str] = field(default_factory=list)
    difficulty: int = 2
    source_name: str = ""
    source_url: str = ""


class BaseScraper(ABC):
    """所有站点爬虫的基类。新网站只需继承并实现 parse_url()。"""

    site_name: str = "generic"

    def __init__(self, timeout: int = 15) -> None:
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": (
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/125.0.0.0 Safari/537.36"
                ),
                "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            }
        )

    def fetch_html(self, url: str) -> str:
        resp = self.session.get(url, timeout=self.timeout)
        resp.raise_for_status()
        resp.encoding = resp.apparent_encoding or resp.encoding or "utf-8"
        return resp.text

    def fetch_soup(self, url: str) -> BeautifulSoup:
        return BeautifulSoup(self.fetch_html(url), "html.parser")

    def download_image(self, img_url: str, base_url: str | None = None) -> str | None:
        """下载题目配图到 data/images/ 并返回相对路径（如 images/xxxx.png）。"""
        full_url = urljoin(base_url, img_url) if base_url else img_url
        try:
            resp = self.session.get(full_url, timeout=self.timeout)
            resp.raise_for_status()
        except Exception:
            return None

        digest = hashlib.sha1(full_url.encode("utf-8")).hexdigest()[:16]
        ext = Path(urlparse(full_url).path).suffix.lower()
        if ext not in {".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg"}:
            ctype = resp.headers.get("Content-Type", "").split(";")[0].strip()
            ext = mimetypes.guess_extension(ctype) or ".png"

        IMAGES_DIR.mkdir(parents=True, exist_ok=True)
        filename = f"{digest}{ext}"
        target = IMAGES_DIR / filename
        if not target.exists():
            target.write_bytes(resp.content)
        return f"images/{filename}"

    @abstractmethod
    def parse_url(self, url: str) -> list[ScrapedQuestion]:
        """解析单个页面并返回 ScrapedQuestion 列表。"""

    def run(self, urls: list[str], db: QuestionBankDB) -> dict[str, Any]:
        """批量抓取并入库，返回统计摘要。"""
        added: list[str] = []
        skipped: list[str] = []
        errors: list[dict[str, str]] = []

        for url in urls:
            try:
                questions = self.parse_url(url)
            except Exception as exc:
                errors.append({"url": url, "error": str(exc)})
                continue

            for q in questions:
                code, created = db.add_question(
                    content=q.content,
                    answer=q.answer,
                    q_type=q.q_type,
                    chapter=q.chapter,
                    options=q.options,
                    explanation=q.explanation,
                    tags=q.tags,
                    images=q.images,
                    difficulty=q.difficulty,
                    source_name=q.source_name or self.site_name,
                    source_url=q.source_url or url,
                )
                if created:
                    added.append(code)
                else:
                    skipped.append(code)

        return {
            "site": self.site_name,
            "added_count": len(added),
            "skipped_count": len(skipped),
            "error_count": len(errors),
            "added_codes": added,
            "errors": errors,
        }
