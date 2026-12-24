#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Advanced Scientific Research Projects LLC
"""Stop private data and forbidden wording from entering the portfolio. Exit 1 on any hit.

    python3 tools/check_privacy.py

Scans every tracked or new file, and the text and metadata of every PDF. Client names are deliberately not listed here:
compare a new case with its private source before opening a pull request.
"""
import re
import subprocess
import sys
from pathlib import Path

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[1]
SELF = {"tools/check_privacy.py", "tests/test_portfolio.py"}
TOOLS_COPIED = {"tools/check_knowledge.py"}
MAIL_OK = {"info@asrp.tech"}
MAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)*\.[a-z]{2,}", re.I)
RULES = {
    "local path": re.compile(r"/Users/|/home/\w+/|[A-Z]:\\\\?Users"),
    "secret": re.compile(r"gh[pousr]_\w{20}|github_pat_\w{20}|sk-[\w-]{20}|AKIA[0-9A-Z]{16}|AIza[\w-]{35}|BEGIN [A-Z ]*PRIVATE KEY"
                         r"|\w+://[^/\s:@]+:[^@\s/]+@|xox[abp]-[\w-]{8}|sk_live_\w{8}|eyJ[\w-]{8,}\.eyJ"),
    "internal address": re.compile(r"\b(?:(?:10|127)\.\d{1,3}|192\.168|172\.(?:1[6-9]|2\d|3[01]))\.\d{1,3}\.\d{1,3}\b|https?://(?:localhost|[\w.-]+\.(?:local|internal))\b"),
    "contract amount": re.compile(r"[$€£₽₸]\s?\d|\d\s?[$€£₽₸]|\b(?:USD|EUR|KZT|RUB)\s?\d|\d\s?(?:(?:USD|EUR|KZT|RUB)\b|руб|тенге)"),
    "share or rank of commits": re.compile(r"\d\s?%[^.\n]{0,40}(?:commit|коммит)|(?:commit|коммит)[^.\n]{0,40}\d\s?%|(?:top|#1|core) contributor|контрибьютор", re.I),
    "offer of client material": re.compile(r"\bNDA\b|(?:available|provided) (?:up)?on request|по запросу|extended version|расширенн\w+ верси", re.I),
}
MEDIA = {".mp4", ".mov", ".webm", ".mp3", ".wav", ".m4a"}


def main():
    files = subprocess.run(["git", "ls-files", "-co", "--exclude-standard", "-z"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split("\0")
    hits, n = [], 0
    for rel in filter(None, files):
        p = ROOT / rel
        if rel in SELF | TOOLS_COPIED or not p.is_file():
            continue
        n += 1
        if p.suffix.lower() in MEDIA:
            hits.append(f"{rel}: recording")
            continue
        if p.suffix == ".pdf":
            r = PdfReader(p)
            body = "\n".join(x.extract_text() for x in r.pages)
            links = [str((a.get_object().get("/A") or {}).get("/URI", "")) for x in r.pages for a in (x.get("/Annots") or [])]
            # the last lines repeat the text without line breaks, so that wrapped phrases are found too
            text = "\n".join([body, str(dict(r.metadata or {})), *links, *map(str, r.attachments), " ".join(body.split())])
        else:
            text = p.read_text(encoding="utf-8")
        for i, ln in enumerate(text.splitlines(), 1):
            found = [k for k, rx in RULES.items() if rx.search(ln)]
            found += ["e-mail"] if any(m.lower() not in MAIL_OK for m in MAIL.findall(ln)) else []
            hits += [f"{rel}:{i}: {k}" for k in found]
    print(*hits, sep="\n", end="\n" if hits else "")
    print(f"check_privacy: {n} files, {len(hits)} hit(s)")
    return 1 if hits else 0


if __name__ == "__main__":
    sys.exit(main())
