"""Checks of the portfolio. Run: python3 -m unittest discover -s tests"""
import hashlib
import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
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


if __name__ == "__main__":
    unittest.main()
