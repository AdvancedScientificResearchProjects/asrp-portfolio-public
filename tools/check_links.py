#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2023-2026 Advanced Scientific Research Projects LLC
"""Check every relative link and #anchor in the hub's pages, and that each page has its language twin.

    python3 tools/check_links.py     # exit 1 on any problem

A link into a private ASRP repository is an error: readers would get a 404. PUBLIC lists the repositories that may be linked.
"""
import re
import sys
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = {"asrp-portfolio-public", "ASRP_ASRP.science_Documents", "ASRP_Research_Hub", "ASRP_Ecosystem_Marketing", "ASRP_ASRP.media_Documents", "ASRP_ASRP.press_Documents",
          "ASRP_Arcanum12th_Documents", "ASRP_Courses_Catalog", "ASRP_Patents_Hub", "ASRP_All_Memory",
          "ASRP_Hyperbolic_Field_BloodPlasma_Study", "ASRP_Hyperbolic_Field_SaccharomycesCerevisiae_Study",
          "ASRP_Hyperbolic_Field_Agricultural_Study", "ASRP_UAP_Reverse_Engineering_Study"}
NO_TWIN = {"AGENTS.md", "CLAUDE.md"}
LINK = re.compile(r"\]\(([^)\s]+)\)|(?:src|href|srcset)=\"([^\"]+)\"")
REPO = re.compile(r"github\.com/AdvancedScientificResearchProjects/([\w.-]+)", re.I)


def slug(h):
    h = re.sub(r"<[^>]+>|\[([^\]]*)\]\([^)]*\)", r"\1", h)
    return re.sub(r"[^\w\- ]", "", h.replace("`", "").replace("*", "").strip().lower()).replace(" ", "-")


def anchors(path):
    seen, out, fence = {}, set(), False
    for ln in path.read_text(encoding="utf-8").splitlines():
        if ln.startswith("```"):
            fence = not fence
        m = None if fence else re.match(r"^#{1,6}\s+(.*)$", ln)
        if m:
            s = slug(re.sub(r"<!--.*?-->", "", m.group(1)))
            n = seen.get(s, 0)
            seen[s] = n + 1
            out.add(f"{s}-{n}" if n else s)
    return out


def main():
    pages = sorted([*ROOT.glob("*.md"), *(ROOT / "guide").glob("*.md"), *(ROOT / "projects").rglob("*.md"), *(ROOT / "knowledge").glob("*.md")])
    errors, n = [], 0
    for page in pages:
        rel = page.relative_to(ROOT).as_posix()
        twin = page.with_name(page.name[:-6] + ".md" if page.name.endswith(".ru.md") else page.name[:-3] + ".ru.md")
        if rel not in NO_TWIN and not rel.startswith("knowledge/") and not page.name.startswith("content.") and not twin.exists():
            errors.append(f"{rel}: no language twin {twin.name}")
        for a, b in LINK.findall(page.read_text(encoding="utf-8")):
            target = a or b
            n += 1
            m = REPO.search(target)
            if m and m.group(1).removesuffix(".git") not in PUBLIC:
                errors.append(f"{rel}: link to a repository that is not public: {target}")
            if re.match(r"^[a-z][a-z0-9+.-]*:", target, re.I):
                continue
            path, _, anchor = target.partition("#")
            dest = (page.parent / unquote(path)).resolve() if path else page
            if not dest.is_relative_to(ROOT) or not dest.exists():
                errors.append(f"{rel}: missing target {target}")
            elif anchor and dest.suffix == ".md" and unquote(anchor) not in anchors(dest):
                errors.append(f"{rel}: missing anchor {target}")
    print(*errors, sep="\n", end="\n" if errors else "")
    print(f"check_links: {len(pages)} pages, {n} links, {len(errors)} problem(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
