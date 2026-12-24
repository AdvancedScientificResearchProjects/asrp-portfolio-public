#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Advanced Scientific Research Projects LLC
"""Render projects/<slug>/README*.md to PDF. Needs Google Chrome (or CHROME=<path>), `markdown` and `pypdf`.

    python3 tools/build_pdf.py

data/pdf_sources.json records the hash of each PDF and of its source text; the tests fail when a PDF is out of date.
"""
import hashlib
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path

import markdown
import yaml
from pypdf import PdfReader, PdfWriter

ROOT = Path(__file__).resolve().parents[1]
CHROME = os.environ.get("CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
CSS = """body{font:10.5pt/1.5 Helvetica,Arial,sans-serif;color:#1a1a1a;margin:0}h1{font-size:21pt;margin:14pt 0 4pt}
h2{font-size:14pt;margin:18pt 0 6pt;border-bottom:2px solid #0369A1;break-after:avoid}p,li{orphans:3;widows:3}
blockquote{margin:8pt 0;padding:4pt 12pt;border-left:3px solid #0369A1;background:#f6f8fa;color:#444;font-size:9.5pt}
header{border-bottom:1.5pt solid #1a1a1a;padding-bottom:6pt}header b{font-size:12.5pt}header div{font-size:8.5pt;color:#555}
@page{size:A4;margin:16mm 15mm}"""


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    meta = yaml.safe_load((ROOT / "metadata.yaml").read_text(encoding="utf-8"))
    org, record = meta["organization"], {}
    for c in meta["cases"]:
        for lang in ("en", "ru"):
            src = ROOT / "projects" / c["slug"] / ("README.md" if lang == "en" else "README.ru.md")
            pdf = src.parent / "pdfs" / f"{c['slug']}-{lang}.pdf"
            body = markdown.markdown(re.sub(r"\A.*?(?=^# )", "", src.read_text(encoding="utf-8"), flags=re.S | re.M))
            page = (f'<!doctype html><html lang="{lang}"><meta charset="utf-8"><title>{c["title"][lang]}</title><style>{CSS}</style>'
                    f'<header><b>{org["name"]}</b><div>St. Petersburg, Florida, USA · {org["url"]} · {org["email"]}</div></header>{body}</html>')
            with tempfile.TemporaryDirectory() as t:
                h, raw = Path(t) / "case.html", Path(t) / "case.pdf"
                h.write_text(page, encoding="utf-8")
                subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", f"--user-data-dir={t}/profile",
                                f"--print-to-pdf={raw}", h.as_uri()], check=True, capture_output=True, timeout=60)
                w = PdfWriter()
                for p in PdfReader(raw).pages:
                    w.add_page(p)
                w.add_metadata({"/Title": c["title"][lang], "/Author": org["name"], "/Producer": "tools/build_pdf.py"})
                pdf.parent.mkdir(parents=True, exist_ok=True)
                w.write(pdf)
            record[pdf.relative_to(ROOT).as_posix()] = {"sha256": sha(pdf), "source": src.relative_to(ROOT).as_posix(), "source_sha256": sha(src)}
    (ROOT / "data/pdf_sources.json").write_text(json.dumps(record, indent=1) + "\n", encoding="utf-8")
    print(f"build_pdf: {len(record)} PDF")


if __name__ == "__main__":
    main()
