from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
import unittest
from urllib.parse import unquote, urlsplit

from tools.build import ROOT, curriculum


class Page(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.ids = []
        self.links = []
        self.articles = []
        self.rels = []
        self.figures = []
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            self.ids.append(a["id"])
        self.links.extend(a[key] for key in ("href", "src") if key in a)
        if tag == "article" and "data-week" in a:
            self.articles.append((a["id"], a["data-week"]))
        if tag == "a" and a.get("rel") in ("prev", "next"):
            self.rels.append(a["href"])
        if tag == "svg" and a.get("aria-hidden") != "true":
            self.figures.append(a)


class SiteTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.page = Page((ROOT / "index.html").read_text())

    def test_coverage_and_navigation(self):
        rows = curriculum()
        ids = [row[0] for row in rows]
        self.assertEqual(ids, [f"OBS{i:02}" for i in range(1, 19)])
        self.assertEqual(self.page.articles, [(id_, week) for id_, week, _, _ in rows])
        self.assertEqual(set(p.stem for p in (ROOT / "lessons").glob("*.html")), set(ids))
        pairs = zip(["home"] + ids[:-1], ids[1:] + ["capstone"])
        self.assertEqual(self.page.rels, ["#" + id_ for pair in pairs for id_ in pair])
        for id_ in ids:
            for target in ("lab", "assessment", "progress"):
                self.assertIn(f"{id_}-{target}", self.page.ids)
        self.assertFalse([id_ for id_, n in Counter(self.page.ids).items() if n > 1])

    def test_links_assets_and_figures(self):
        sibling_files = {
            "../linux/05-linux-processes.html",
            "../C-lern/lessons/29-file-records.html",
            "../k8s-learn/modules/control-loop/linux-and-containers/index.html",
        }
        for url in self.page.links:
            with self.subTest(url=url):
                parsed = urlsplit(url)
                if parsed.scheme:
                    continue
                path = unquote(parsed.path)
                if not path:
                    self.assertIn(parsed.fragment, self.page.ids)
                    continue
                target = ROOT / path
                if path in sibling_files and not target.exists():
                    continue
                self.assertTrue(target.is_file(), target)
                if parsed.fragment:
                    self.assertIn(parsed.fragment, Page(target.read_text()).ids)
        self.assertGreaterEqual(len(self.page.figures), 2)
        for attrs in self.page.figures:
            self.assertEqual(attrs.get("role"), "img")
            self.assertIn("viewbox", attrs)
            self.assertEqual(len(attrs["aria-labelledby"].split()), 2)
            for id_ in attrs["aria-labelledby"].split():
                self.assertIn(id_, self.page.ids)
