#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Advanced Scientific Research Projects LLC
"""Render projects/<slug>/README*.md to PDF. Needs Google Chrome (or CHROME=<path>), `markdown` and `pypdf`;
for cases with diagrams also MERMAID_JS=<path to mermaid.min.js> (MIT, version 10.9.1 was used; not stored here).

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
code{font-size:9pt}pre.mermaid{text-align:center;break-inside:avoid}pre.mermaid svg{max-width:100%;max-height:170mm}h3{font-size:11.5pt;margin:12pt 0 4pt;break-after:avoid}
figure{margin:10pt 0;break-inside:avoid}figure img{width:100%}figcaption{font-size:9pt;color:#444}
@page{size:A4;margin:16mm 15mm}"""


def anchor(value, separator):
    return re.sub(r"[^\w\- ]", "", value.strip().lower()).replace(" ", "-")


def diagrams(body):
    """Return the page body and the script that draws its mermaid diagrams."""
    body, n = re.subn(r'<pre><code class="language-mermaid">(.*?)</code></pre>', r'<pre class="mermaid">\1</pre>', body, flags=re.S)
    if not n:
        return body, ""
    body = body.replace("flowchart LR", "flowchart TB")  # an A4 page is narrow: a wide diagram would be unreadable
    js = Path(os.environ["MERMAID_JS"]).read_text(encoding="utf-8")
    return body, f"<script>{js}</script><script>mermaid.initialize({{startOnLoad:true,theme:'neutral'}})</script>"


def figures(text):
    """Replace each figure of the page by its light drawing (a still frame on paper) and the description under it."""
    def still(m):
        svg = ROOT / re.search(r'media="\(prefers-color-scheme: light\)" srcset="[./]*([^"]+)"', m[0])[1]
        caption = re.search(r"(?:Figure description|Описание рисунка)</summary>(.*?)</details>", m[0], re.S)[1].strip()
        caption = re.sub(r" (?:In the animation|В анимации).*", "", caption, flags=re.S)
        return f'<figure><img src="{svg.as_uri()}" alt=""><figcaption>{caption}</figcaption></figure>'
    return re.sub(r"<!-- visual: .*?<!-- /visual -->", still, text, flags=re.S)


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    meta = yaml.safe_load((ROOT / "metadata.yaml").read_text(encoding="utf-8"))
    org, record = meta["organization"], {}
    for c in meta["cases"]:
        for lang in ("en", "ru"):
            src = ROOT / "projects" / c["slug"] / ("README.md" if lang == "en" else "README.ru.md")
            pdf = src.parent / "pdfs" / f"{c['slug']}-{lang}.pdf"
            text = re.sub(r"\A.*?(?=^# )", "", figures(src.read_text(encoding="utf-8")), flags=re.S | re.M)
            body, script = diagrams(markdown.markdown(text, extensions=["fenced_code", "toc"], extension_configs={"toc": {"slugify": anchor}}))
            page = (f'<!doctype html><html lang="{lang}"><meta charset="utf-8"><title>{c["title"][lang]}</title><style>{CSS}</style>'
                    f'<header><b>ASRP</b><div>Advanced Scientific Research Projects · {org["url"]} · {org["email"]}</div></header>{body}{script}</html>')
            with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as t:
                h, raw = Path(t) / "case.html", Path(t) / "case.pdf"
                h.write_text(page, encoding="utf-8")
                printed = [CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--force-prefers-reduced-motion", "--virtual-time-budget=15000",
                           f"--print-to-pdf={raw}"]
                for attempt in (1, 2):  # headless Chrome hangs now and then; a normal run takes a second or two
                    try:
                        subprocess.run([*printed, f"--user-data-dir={t}/profile{attempt}", h.as_uri()], check=True, capture_output=True, timeout=20)
                        break
                    except subprocess.TimeoutExpired:
                        if attempt == 2:
                            raise
                w = PdfWriter()
                for p in PdfReader(raw).pages:
                    w.add_page(p)
                w.add_metadata({"/Title": c["title"][lang], "/Author": "ASRP", "/Producer": "tools/build_pdf.py"})
                pdf.parent.mkdir(parents=True, exist_ok=True)
                w.write(pdf)
            record[pdf.relative_to(ROOT).as_posix()] = {"sha256": sha(pdf), "source": src.relative_to(ROOT).as_posix(), "source_sha256": sha(src),
                                                              "builder_sha256": sha(Path(__file__))}
    (ROOT / "data/pdf_sources.json").write_text(json.dumps(record, indent=1) + "\n", encoding="utf-8")
    print(f"build_pdf: {len(record)} PDF")


if __name__ == "__main__":
    main()
