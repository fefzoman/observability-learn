from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from tempfile import TemporaryDirectory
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
        self.route = None
        self.intensive_contents = []
        self.week_contents = False
        self.figures = []
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            self.ids.append(a["id"])
        self.links.extend(a[key] for key in ("href", "src") if key in a)
        if tag == "article" and "data-week" in a:
            self.articles.append((a["id"], a["data-week"]))
        if tag == "nav":
            self.route = a.get("data-route")
            self.week_contents = a.get("aria-label") == "Intensive week contents"
        if tag == "a" and self.week_contents and a["href"].startswith("#OBS"):
            self.intensive_contents.append(a["href"][1:])
        if tag == "a" and a.get("rel") in ("prev", "next"):
            self.rels.append((self.route, a["href"]))
        if tag == "svg" and a.get("aria-hidden") != "true":
            self.figures.append(a)

    def handle_endtag(self, tag):
        if tag == "nav":
            self.route = None
            self.week_contents = False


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
        intensive = [f"OBS{i:02}" for i in (1, 2, 3, 4, 5, 6, 15, 7, 8, 9, 11, 12, 13, 17, 18)]
        self.assertEqual(self.page.intensive_contents, intensive)
        for mode, order in (("full", ids), ("intensive", intensive)):
            pairs = dict(zip(order, zip(["home"] + order[:-1], order[1:] + ["capstone"])))
            self.assertEqual([href for route, href in self.page.rels if route == mode],
                             ["#" + neighbor for id_ in ids if id_ in pairs for neighbor in pairs[id_]])
        for id_ in intensive:
            self.assertIn(f"{id_}-focus", self.page.ids)
            self.assertIn(f"{id_}-stop", self.page.ids)
        for id_ in ids:
            for target in ("lab", "assessment", "progress"):
                self.assertIn(f"{id_}-{target}", self.page.ids)
        self.assertFalse([id_ for id_, n in Counter(self.page.ids).items() if n > 1])

    def test_links_assets_and_figures(self):
        sibling_files = {
            "../linux/05-linux-processes.html",
            "../c-learn/lessons/29-file-records.html",
            "../k8s-learn/modules/control-loop/linux-and-containers/index.html",
            "../k8s-learn/modules/workload-operations/placement-and-eviction/index.html",
            "../docker-learn/index.html",
            "../cicd-learn/index.html",
            "../perfomance-learn/index.html",
            "../performance-learn/index.html",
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
                if path in sibling_files and not (ROOT.parent / Path(path).parts[1]).exists():
                    self.skipTest(f"optional sibling checkout unavailable: {path}")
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

    def test_perf20_link_contract(self):
        lesson = Page((ROOT / "lessons/OBS17.html").read_text())
        self.assertEqual([url for url in lesson.links if urlsplit(url).fragment == "PERF20-lab"],
                         ["../perfomance-learn/index.html#PERF20-lab",
                          "../performance-learn/index.html#PERF20-lab"])
        self.assertIn("#OBS17-lab", lesson.links)

    def test_record_contract_standard_clone(self):
        link = "../c-learn/lessons/29-file-records.html#record-trace"
        self.assertEqual([url for url in self.page.links if urlsplit(url).path.endswith("/29-file-records.html")],
                         [link])
        parsed = urlsplit(link)
        installed = ROOT.parent / "C-lern" / "lessons/29-file-records.html"
        with TemporaryDirectory() as directory:
            course = Path(directory) / ROOT.name
            course.mkdir()
            target = course / parsed.path
            target.parent.mkdir(parents=True)
            target.write_text(installed.read_text() if installed.is_file() else '<h2 id="record-trace">Trace</h2>')
            self.assertIn(parsed.fragment, Page(target.read_text()).ids)
