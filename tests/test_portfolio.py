"""Checks of the portfolio. Run: python3 -m unittest discover -s tests"""
import hashlib
import json
import re
import subprocess
import sys
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build_visuals  # noqa: E402
import check_privacy  # noqa: E402

META = yaml.safe_load((ROOT / "metadata.yaml").read_text(encoding="utf-8"))


class Portfolio(unittest.TestCase):
    def assert_ok(self, *args):
        r = subprocess.run([sys.executable, *args], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_pages_fresh(self):
        self.assert_ok("tools/build_pages.py", "--check")

    def test_links(self):
        self.assert_ok("tools/check_links.py")

    def test_privacy(self):
        self.assert_ok("tools/check_privacy.py")

    def test_privacy_rules_catch(self):
        bad = {"local path": "/Users/someone/x", "contract amount": "for $5000", "share or rank of commits": "top contributor",
               "offer of client material": "available under NDA", "internal address": "http://localhost:3000", "secret": "ghp_" + "a" * 30}
        for rule, text in bad.items():
            self.assertRegex(text, check_privacy.RULES[rule])
        for text in ("5000$", "USD 5000", "5000 ₽", "500 000 руб"):
            self.assertRegex(text, check_privacy.RULES["contract amount"])
        for text in ("postgres://user:pw@host", "xoxb-1234567890ab", "sk_live_" + "a" * 12):
            self.assertRegex(text, check_privacy.RULES["secret"])
        self.assertRegex("available under\nNDA", check_privacy.RULES["offer of client material"])
        for ip in ("10.0.0.5", "127.0.0.1", "192.168.1.7", "172.16.0.9"):
            self.assertRegex(ip, check_privacy.RULES["internal address"])
        self.assertNotRegex("version 10.9.1", check_privacy.RULES["internal address"])

    def test_knowledge(self):
        self.assert_ok("tools/check_knowledge.py", ".")

    def test_pdfs_match_text(self):
        record = json.loads((ROOT / "data/pdf_sources.json").read_text(encoding="utf-8"))
        self.assertEqual(set(record), {p.relative_to(ROOT).as_posix() for p in (ROOT / "projects").rglob("*.pdf")})
        for pdf, r in record.items():
            self.assertEqual(hashlib.sha256((ROOT / pdf).read_bytes()).hexdigest(), r["sha256"], pdf)
            self.assertEqual(hashlib.sha256((ROOT / r["source"]).read_bytes()).hexdigest(), r["source_sha256"], f"{pdf}: run tools/build_pdf.py")
            self.assertEqual(hashlib.sha256((ROOT / "tools/build_pdf.py").read_bytes()).hexdigest(), r["builder_sha256"], f"{pdf}: run tools/build_pdf.py")

    def test_cases_listed_and_bilingual(self):
        self.assertEqual({p.name for p in (ROOT / "projects").iterdir() if p.is_dir()}, {c["slug"] for c in META["cases"]})
        for c in META["cases"]:
            texts = [(ROOT / "projects" / c["slug"] / f).read_text(encoding="utf-8") for f in ("README.md", "README.ru.md")]
            for rx in (r"^## \d", r"^- "):
                self.assertEqual(*(len(re.findall(rx, t, re.M)) for t in texts))

    def test_machine_files(self):
        graph = json.loads((ROOT / "data/portfolio.jsonld").read_text(encoding="utf-8"))["@graph"]
        self.assertEqual(graph[0]["@id"], "https://ror.org/03v7hjb52")
        works = [n for n in graph if n["@type"] == "CreativeWork"]
        self.assertEqual(len(works), len(META["cases"]))
        for w in works:  # no legal entity is named as the one that delivered a case
            self.assertEqual(w["author"], {"@type": "Organization", "name": "ASRP"})
        self.assertEqual(yaml.safe_load((ROOT / "CITATION.cff").read_text(encoding="utf-8"))["cff-version"], "1.2.0")

    def test_drawings(self):
        files = build_visuals.outputs()
        self.assertEqual({p.relative_to(ROOT).as_posix() for p in (ROOT / "guide/assets").glob("*")}, set(files))
        self.assertEqual({n for n in build_visuals.DRAWINGS if n != "banner"}, {f"{c['slug']}-{k}" for c in META["cases"] for k in ("hero", "flow")})
        self.assertEqual(files, build_visuals.outputs())  # deterministic
        for rel, svg in files.items():
            with self.subTest(rel):
                self.assertLess(len(svg.encode()), 60_000)
                root = ET.fromstring(svg)
                tags = {e.tag.rpartition("}")[2] for e in root.iter()}
                self.assertLessEqual(tags, {"svg", "title", "style", "defs", "g", "use", "path", "rect", "circle", "clipPath", "linearGradient", "stop"})
                self.assertNotRegex(svg, r"href=(?!\"#)|@import|@font-face|url\((?!#)|infinite")
                name = re.match(r"guide/assets/([\w-]+?)(?:-mobile)?-(?:dark|light)\.(\w\w)\.svg", rel)
                self.assertEqual(root.find("{*}title").text, build_visuals.ALT[name[1], name[2]])
                self.assertLessEqual(len(build_visuals.ALT[name[1], name[2]]), 130)
                self.assertNotRegex(svg, r' (fill-|stroke-)?opacity="(?!0")')  # a veil would push text below the contrast that test_contrast checks
                self.assertEqual(len(re.findall(r"\{animation:", svg)), len(re.findall(r"\{animation:\w+ [\d.]+s \S+ \d+ both\}", svg)))
                for seconds, cycles in re.findall(r"\{animation:\w+ ([\d.]+)s \S+ (\d+) both\}", svg):
                    self.assertLessEqual(int(cycles), build_visuals.CYCLES)
                    if not name[1].endswith("-flow"):  # diagrams stand in a block that the reader can close
                        self.assertLessEqual(float(seconds) * int(cycles), 5)

    def test_drawings_rest_on_a_complete_still_frame(self):
        """Without animation, and at the end of it, every element looks as its attributes say. It may start hidden: a drawing builds itself up."""
        default = {"opacity": "1", "stroke-dashoffset": "0"}
        for rel, svg in build_visuals.outputs().items():
            root = ET.fromstring(svg)
            css = root.find("{*}style").text
            self.assertRegex(css, r"^@media \(prefers-reduced-motion:no-preference\)\{.*\}$")
            frames = {k: re.findall(r"([\d.]+)%\{([^}]*)\}", b) for k, b in re.findall(r"@keyframes (\w+)\{((?:[\d.]+%\{[^}]*\})+)\}", css)}
            rules = dict(re.findall(r"\.(a\d+)\{animation:(\w+) ", css))
            used = [e for e in root.iter() if e.get("class")]
            self.assertTrue(used)
            for e in used:
                steps = frames[rules[e.get("class")]]
                times = [float(t) for t, _ in steps]
                self.assertEqual((times[0], times[-1]), (0, 100), rel)
                self.assertEqual(times, sorted(times), rel)
                for _, step in steps:
                    names = [d.split(":")[0] for d in step.split(";")]
                    self.assertEqual(len(names), len(set(names)), rel)
                for prop, value in (d.split(":", 1) for d in steps[-1][1].split(";")):
                    if prop == "transform":
                        self.assertIsNone(e.get("transform"))
                        self.assertIn(value, ("translate(0px,0px)", "rotate(0deg)"), rel)
                    else:
                        self.assertEqual(value, e.get(prop, default.get(prop)), f"{rel}: {prop}")

    def test_figures_described(self):
        pages = [(ROOT / f, lang) for lang, f in (("en", "README.md"), ("ru", "README.ru.md"))]
        cases = [(ROOT / "projects" / c["slug"] / f, lang, c["slug"]) for c in META["cases"] for lang, f in (("en", "README.md"), ("ru", "README.ru.md"))]
        for page, lang in pages:
            text = page.read_text(encoding="utf-8")
            self.assertEqual(len(re.findall(r'<img [^>]*alt="[^"]{40,}"', text)), text.count("<img"))
        for page, lang, slug in cases:
            text = page.read_text(encoding="utf-8")
            for kind in ("hero", "flow"):
                self.assertIn(build_visuals.figure(f"{slug}-{kind}", lang, "../../"), text)
            self.assertEqual(text.count("<details open>"), 1)

    def test_contrast(self):
        def lum(h):
            v = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
            return sum(k * (x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4) for k, x in zip((.2126, .7152, .0722), v))
        parts = build_visuals.FOUR
        for p in build_visuals.PAL.values():
            for need, front, back in ((4.5, ("ink", "muted", "brand", *parts), ("bg", "bg2", "panel")), (4.5, ("ink", "muted"), ("hi",)), (4.5, ("on",), parts),
                                      (4.5, ("bg",), ("ink",)), (3, parts, ("hi",)), (3, ("line",), ("bg", "bg2", "panel"))):
                for f in front:
                    for b in back:
                        hi, lo = sorted((lum(p[f]), lum(p[b])), reverse=True)
                        self.assertGreaterEqual((hi + .05) / (lo + .05), need, f"{f} on {b}")


if __name__ == "__main__":
    unittest.main()
