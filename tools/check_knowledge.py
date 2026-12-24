#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2023-2026 Advanced Scientific Research Projects LLC
"""Check a knowledge corner against the ASRP knowledge standard (rules/knowledge-standard.md, ADR-0006/0007/0008).

    python3 tools/check_knowledge.py <corner-repo>              # report, exit 1 on errors
    python3 tools/check_knowledge.py <corner-repo> --json       # machine-readable report
    python3 tools/check_knowledge.py --selftest                 # run on the built-in fixtures

Checks (rule ids are quoted in every message):
  K1 schema           each knowledge/*.yaml and runs/*.yaml validates against rules/knowledge/*.schema.json
  K2 ids              ids unique and kebab-case; header `corner` equals the folder's corner name
  K3 references       evidence sources and premise findings resolve (local ids; global ids are only format-checked
                      unless --corners maps them)
  K4 quote            for a `path:line` locator inside the corner, the quote is found verbatim (whitespace-normalised)
                      within lines line-1 .. line+3; for "p. N" locators the check is skipped with a warning
  K5 ai-cap           agent-only record without semantic pass → record_status <= stated and evidence_level <= E1
  K6 verifier         verified_by differs from the run in origin
  K7 sign-off         E3/E4 or external: ok → signed_by has both kapustin and banchenko
  K8 critical tier    a finding used by a critical premise has design, falsifiable_by_en/ru, alternatives, assumptions,
                      mechanical pass
  K9 bilingual        every *_en text has a non-empty *_ru twin (same list length for lists)
  K10 affiliation     a finding resting on an asrp-affiliated source has independence.asrp_affiliated: yes
  K11 files           stored file exists, sha256 matches, and access is open
  K12 core tier       tier: core needs basis, K8 fields, mechanical + semantic pass (ADR-0007 D1); > 50 core → warning;
                      in a content hub the K8 fields only for empirical-claim types (causal, mechanism, correlation,
                      prediction, hypothesis) — ADR-0008 amendment A3
  K13 basis           proven is not allowed with basis: study-text (ADR-0007 D2)
  K15 appraisal       a source used by a core finding has `appraisal` (design, N, blinding, level, citation fidelity)
  K16 follow-up       a source under a critical premise has `followup` (replications, critiques) — warning
  K14 claims          claims.yaml members resolve and come from ≥ 2 corners (ADR-0007 D3); in a content-hub
                      from ≥ 2 documents or corners (ADR-0008 D6)
  --- 1.2 (ADR-0008): content hubs (school, media) — knowledge/documents.yaml or knowledge/documents/*.yaml ---
  K17 documents       document path exists (a folder, or a file for a corner of page files); rests_on findings
                      resolve; ids and paths unique
  K18 links-internal  links_internal point to another document of this corner (folder, or a document record's
                      path or id); evidence is 'thematic[…]', `<file>:<line>` in the document folder, or a corner-relative
                      `<path>:<line>` inside this or the linked document
  K19 links-research  links_research targets (and claims same_as) are global ids of another corner, resolved with
                      --corners; strength: direct names a local finding; a private study is linked as
                      `<study>:(private finding)` with strength unknown or none and no note (ADR-0008 A14)
  K20 own-text        basis own-text rests on `self` (or a personal-experience source) with independent_sources 0;
                      `self` only with own-text / own-data, or beside a recorded source in a study-text finding;
                      proven needs mechanical + semantic pass by a verifier who is not the writer
  K21 levels          teaching / opinion / hypothesis stay E0; personal-account and own-text at most E1
  K22 chain           a finding resting on ASRP research (asrp_ref, kind asrp-study) is not own-text and has
                      asrp_affiliated: yes; it enters claims and links_research as `explains`, never as support
  K23 attribution     content-hub sources have attribution + resolution; unresolved sources carry no DOI/PMID/arXiv;
                      kind asrp-study has asrp_ref
  K24 manifest        knowledge/manifest.yaml (optional): type equals the inferred corner type, counts equal the files
  K25 partly          check.result partly (ADR-0008 amendment A13): the schema requires check.difference (strength ·
                      scope · number · population · missing-caveat · wrong-work); difference only with partly; a
                      partly check is never proven
  --- K3 also resolves `speaker` (a source id); K15 is a warning in a content hub (ADR-0008 amendment A7) ---
YAML: only `true`/`false` are booleans (YAML 1.2 style); `yes`/`no` stay strings.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

import jsonschema
import yaml

ROOT = Path(__file__).resolve().parent.parent
SCHEMAS = {n: json.loads((ROOT / "rules" / "knowledge" / f"{n}.schema.json").read_text(encoding="utf-8"))
           for n in ("sources", "findings", "argument", "run", "claims", "documents", "manifest")}
SIGNERS = {"kapustin", "banchenko"}
KEBAB = re.compile(r"^[a-z0-9][a-z0-9-]*$")
LEVEL = {"E0": 0, "E1": 1, "E2": 2, "E3": 3, "E4": 4}
STATUS_RANK = {"open": 0, "refuted": 0, "stated": 1, "proven": 2}
GID = re.compile(r"^[a-z0-9][a-z0-9.-]*:[a-z0-9][a-z0-9-]*$")
PRIVATE_LINK = re.compile(r"^([a-z0-9][a-z0-9.-]*):\(private finding\)$")   # ADR-0008 A14: link to a private study
E0_TYPES = {"teaching", "opinion", "hypothesis"}            # ADR-0008 D4: no empirical claim → E0
NON_EMPIRICAL_KINDS = {"tradition", "personal-experience", "oral-teaching", "unspecified"}
SUPPORT_RELATIONS = {"supports", "replicates", "same"}
NAME_FIELDS = {"author_en"}
EMPIRICAL_TYPES = {"causal", "mechanism", "correlation", "prediction", "hypothesis"}   # ADR-0008 amendment A3


class Yaml12Loader(yaml.SafeLoader):
    """SafeLoader where only true/false are booleans (yes/no/on/off stay strings)."""


Yaml12Loader.yaml_implicit_resolvers = {
    k: [(tag, rx) for tag, rx in v if tag != "tag:yaml.org,2002:bool"]
    for k, v in yaml.SafeLoader.yaml_implicit_resolvers.items()}
Yaml12Loader.add_implicit_resolver("tag:yaml.org,2002:bool", re.compile(r"^(?:true|True|TRUE|false|False|FALSE)$"),
                                   list("tTfF"))


def _dates_to_str(x):
    if isinstance(x, dict):
        return {k: _dates_to_str(v) for k, v in x.items()}
    if isinstance(x, list):
        return [_dates_to_str(v) for v in x]
    if hasattr(x, "isoformat") and not isinstance(x, str):
        return x.isoformat()
    return x


def load(path: Path):
    return _dates_to_str(yaml.load(path.read_text(encoding="utf-8"), Loader=Yaml12Loader))


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip().lower()


def check(corner_dir: Path, corners: dict[str, Path] | None = None) -> dict:
    corner_dir = corner_dir.resolve()
    kdir = corner_dir / "knowledge"
    errors: list[str] = []
    warnings: list[str] = []
    stats = {"sources": 0, "findings": 0, "premises": 0, "runs": 0}

    def err(rule, msg):
        errors.append(f"{rule}: {msg}")

    def warn(rule, msg):
        warnings.append(f"{rule}: {msg}")

    if not kdir.is_dir():
        return {"corner": corner_dir.name, "errors": ["K1: knowledge/ folder missing"], "warnings": [], "stats": stats}

    docs: dict = {}

    def validate(doc, schema, label):
        for e in sorted(jsonschema.Draft202012Validator(SCHEMAS[schema]).iter_errors(doc), key=lambda e: list(e.path)):
            err("K1", f"{label} {'/'.join(map(str, e.path)) or '<root>'}: {e.message}")

    # sources, findings, documents: one file and/or split files knowledge/<name>/*.yaml (ADR-0007 D4, ADR-0008 D2)
    for name in ("sources", "findings", "documents"):
        files = ([kdir / f"{name}.yaml"] if (kdir / f"{name}.yaml").exists() else []) + \
                (sorted((kdir / name).glob("*.yaml")) if (kdir / name).is_dir() else [])
        if not files:
            if name != "documents":
                err("K1", f"knowledge/{name}.yaml missing")
            continue
        merged: dict = {name: []}
        for fp in files:
            doc = load(fp) or {}
            validate(doc, name, str(fp.relative_to(kdir)))
            merged.setdefault("corner", doc.get("corner"))
            if doc.get("corner") not in (None, merged.get("corner")):
                err("K2", f"{fp.relative_to(kdir)} corner {doc.get('corner')!r} differs from {merged.get('corner')!r}")
            items = doc.get(name) or []
            if name == "documents" and isinstance(doc.get("document"), dict):
                items = [doc["document"]]
            merged[name] += [x for x in items if isinstance(x, dict)]
        docs[name] = merged
    content_hub = bool((docs.get("documents") or {}).get("documents"))   # ADR-0008 D1
    ap = kdir / "argument.yaml"
    if ap.exists():
        docs["argument"] = load(ap) or {}
        validate(docs["argument"], "argument", "argument.yaml")
    elif not content_hub:
        err("K1", "knowledge/argument.yaml missing")
    for rp in sorted((kdir / "runs").glob("*.yaml")) if (kdir / "runs").is_dir() else []:
        stats["runs"] += 1
        validate(load(rp) or {}, "run", f"runs/{rp.name}")

    corner = next((d.get("corner") for d in docs.values() if isinstance(d, dict) and d.get("corner")), None)
    for name, d in docs.items():
        if isinstance(d, dict) and d.get("corner") not in (None, corner):
            err("K2", f"{name}.yaml corner {d.get('corner')!r} differs from {corner!r}")

    stats["type"] = "content-hub" if content_hub else ("research-hub" if (kdir / "claims.yaml").exists() else "study")
    sources = {s.get("id"): s for s in (docs.get("sources") or {}).get("sources", []) or [] if isinstance(s, dict)}
    documents = (docs.get("documents") or {}).get("documents", []) or []
    doc_by_path = {str(d.get("path", "")).rstrip("/"): d for d in documents}
    doc_by_id = {d.get("id"): d for d in documents if d.get("id")}

    def doc_of_locator(loc: str):
        m = re.match(r"^(.+?):(\d+)$", loc or "")
        p_ = m.group(1) if m else ""
        return next((dp for dp in doc_by_path if dp and (p_ == dp or p_.startswith(dp + "/") or twin(p_, dp))), None)

    def twin(p_: str, dp: str) -> bool:
        """A document that is a file includes its language twins: docs/X.md ~ docs/X.ru.md (ADR-0008 amendment A4)."""
        stem, dot, ext = dp.rpartition(".")
        return bool(dot) and re.fullmatch(re.escape(stem) + r"\.[a-z]{2}\." + re.escape(ext), p_) is not None

    def doc_of(f: dict):
        return next((d for d in (doc_of_locator(str(ev.get("locator", ""))) for ev in f.get("evidence") or []) if d), None)

    def rests_on_asrp(f: dict) -> bool:
        return any((sources.get(ev.get("source")) or {}).get("asrp_ref") or
                   (sources.get(ev.get("source")) or {}).get("kind") == "asrp-study" for ev in f.get("evidence") or [])
    findings = {f.get("id"): f for f in (docs.get("findings") or {}).get("findings", []) or [] if isinstance(f, dict)}
    arg = docs.get("argument") or {}
    premises = arg.get("premises", []) or []
    stats.update(sources=len(sources), findings=len(findings), premises=len(premises))
    if content_hub:
        stats["documents"] = len(documents)

    for kind, items in (("source", (docs.get("sources") or {}).get("sources", []) or []),
                        ("finding", (docs.get("findings") or {}).get("findings", []) or []), ("premise", premises),
                        ("document", documents)):
        seen = set()
        for it in items:
            i = it.get("id") if isinstance(it, dict) else None
            if i in seen:
                err("K2", f"duplicate {kind} id {i!r}")
            seen.add(i)
    for dp in [x for x in doc_by_path if [str(d.get("path", "")).rstrip("/") for d in documents].count(x) > 1]:
        err("K2", f"two document records for path {dp!r}")

    other_ids: dict[str, set] = {}

    def foreign(ref: str):
        """True/False when the other corner is given with --corners, None when it cannot be resolved."""
        c, local = ref.split(":", 1)
        if not corners or c not in corners:
            return None
        return local in other_ids.setdefault(c, corner_ids(corners[c]))

    def resolve(ref: str, table: dict, what: str, where: str):
        if ":" in ref:
            c, local = ref.split(":", 1)
            if c == corner:
                if local not in table:
                    err("K3", f"{where}: {what} {ref!r} not found in this corner")
            elif corners and c in corners:
                other = check_ids(corners[c], "findings" if what == "finding" else "sources")
                if local not in other:
                    err("K3", f"{where}: {what} {ref!r} not found in corner {c}")
            return
        if ref not in table:
            err("K3", f"{where}: {what} {ref!r} not found")

    critical_findings = set()
    for p in premises:
        for r in p.get("rests_on", []) or []:
            ref = r.get("finding", "")
            resolve(ref, findings, "finding", f"premise {p.get('id')}")
            if p.get("critical") and ":" not in ref:
                critical_findings.add(ref)

    for fid, f in findings.items():
        where = f"finding {fid}"
        v = f.get("verification") or {}
        origin = str(f.get("origin", ""))
        basis = f.get("basis")
        for ev in f.get("evidence", []) or []:
            if ev.get("source") == "self":   # ADR-0008 D3: the document is its own source
                if not doc_of_locator(str(ev.get("locator", ""))):
                    err("K3", f"{where}: source 'self' needs a locator inside a document of this content hub")
                if basis not in ("own-text", "own-data") and not (
                        basis == "study-text" and any(e.get("source") != "self" for e in f.get("evidence") or [])):
                    err("K20", f"{where}: source 'self' is allowed only with basis own-text or own-data, or beside a "
                               f"recorded source in a study-text finding (basis is {basis})")
            else:
                resolve(str(ev.get("source", "")), sources, "source", where)
            loc, quote = str(ev.get("locator", "")), str(ev.get("quote", ""))
            m = re.match(r"^(.+?):(\d+)$", loc)
            if m and not loc.startswith("http"):
                path = (corner_dir / m.group(1))
                if not path.exists():
                    err("K4", f"{where}: locator file {m.group(1)} does not exist")
                else:
                    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
                    n = int(m.group(2))
                    window = norm(" ".join(lines[max(0, n - 2): n + 3]))
                    if norm(quote) not in window:
                        err("K4", f"{where}: quote not found at {loc}")
            else:
                warn("K4", f"{where}: locator {loc!r} is not path:line — quote not machine-checked")
            src = sources.get(ev.get("source"))
            if src and src.get("publisher_affiliation") == "asrp-affiliated" and \
                    (f.get("independence") or {}).get("asrp_affiliated") != "yes":
                err("K10", f"{where}: rests on asrp-affiliated source {src['id']} but independence.asrp_affiliated is not yes")
        if f.get("speaker"):   # 1.2: the speaker is a source of this corner (kind interview, attribution speaker)
            resolve(str(f["speaker"]), sources, "speaker", where)
        level, status = f.get("evidence_level", "E0"), f.get("record_status", "open")
        if origin.startswith("agent:") and v.get("semantic") != "pass":
            if LEVEL.get(level, 0) > 1 or STATUS_RANK.get(status, 0) > 1:
                err("K5", f"{where}: agent-only record without semantic pass must be <= stated / <= E1 (is {status}/{level})")
        vb = str(v.get("verified_by") or "")
        run_in_origin = origin.rsplit(":", 1)[-1] if origin.startswith("agent:") else None
        if v.get("semantic") == "pass" and (not vb or (run_in_origin and run_in_origin in vb)):
            err("K6", f"{where}: semantic pass needs a verifier different from the writer ({origin})")
        if LEVEL.get(level, 0) >= 3 or f.get("external") == "ok":
            if not SIGNERS <= set(v.get("signed_by") or []):
                err("K7", f"{where}: {level}/external={f.get('external')} needs signed_by kapustin and banchenko")
        if status == "proven" and basis == "study-text":
            err("K13", f"{where}: proven needs basis source-text, own-data or own-text (basis is study-text)")
        # ADR-0008 D4: own-text — the document's own words; the record can be proven, the claim stays as weak as it is
        if basis == "own-text":
            bad = [ev.get("source") for ev in f.get("evidence") or [] if ev.get("source") != "self" and
                   (sources.get(ev.get("source")) or {}).get("kind") != "personal-experience"]
            if bad:
                err("K20", f"{where}: basis own-text rests on the document itself ('self'), not on {bad}")
            if (f.get("independence") or {}).get("independent_sources", 0) != 0:
                err("K20", f"{where}: basis own-text needs independent_sources 0 (a document does not support itself)")
            if status == "proven" and (v.get("mechanical") != "pass" or v.get("semantic") != "pass"):
                err("K20", f"{where}: proven with own-text needs mechanical and semantic pass")
            elif status == "proven" and origin.startswith("agent:") and \
                    (not vb or (run_in_origin and run_in_origin in vb)):
                err("K20", f"{where}: proven with own-text is set by a verifier who is not the writer ({origin})")
        if f.get("type") in E0_TYPES and level != "E0":
            err("K21", f"{where}: type {f.get('type')} makes no empirical claim — evidence_level E0 (is {level})")
        elif (f.get("type") == "personal-account" or basis == "own-text") and LEVEL.get(level, 0) > 1:
            err("K21", f"{where}: {f.get('type')}/{basis} is at most E1 (is {level})")
        # ADR-0008 D5: chain of support — retelling ASRP research is not independent support
        if rests_on_asrp(f):
            if basis == "own-text":
                err("K22", f"{where}: rests on ASRP research — basis is study-text (or source-text), not own-text")
            if (f.get("independence") or {}).get("asrp_affiliated") != "yes":
                err("K22", f"{where}: rests on ASRP research but independence.asrp_affiliated is not yes")
        ch = f.get("check") if isinstance(f.get("check"), dict) else {}
        if ch.get("difference") and ch.get("result") != "partly":   # ADR-0008 amendment A13
            err("K25", f"{where}: check.difference names what differs in a partly result (result is {ch.get('result')})")
        if ch.get("result") == "partly" and status == "proven":
            err("K25", f"{where}: a partly check never makes a record proven (the source says only part of it)")
        if f.get("tier") == "core":
            miss = [k for k in ("basis",) if not f.get(k)]
            if not content_hub or f.get("type") in EMPIRICAL_TYPES:   # ADR-0008 amendment A3
                miss += [k for k in ("falsifiable_by_en", "falsifiable_by_ru") if not f.get(k)]
                miss += [k for k in ("alternatives_en", "assumptions_en") if not f.get(k)]
            if v.get("mechanical") != "pass":
                miss.append("verification.mechanical=pass")
            if v.get("semantic") != "pass":
                miss.append("verification.semantic=pass")
            if miss:
                err("K12", f"{where}: tier core needs {', '.join(miss)}")
        if fid in critical_findings:
            missing = [k for k in ("design", "falsifiable_by_en", "falsifiable_by_ru") if not f.get(k)]
            missing += [k for k in ("alternatives_en", "assumptions_en") if not f.get(k)]
            if v.get("mechanical") != "pass":
                missing.append("verification.mechanical=pass")
            if missing:
                err("K8", f"{where}: used by a critical premise; missing {', '.join(missing)}")

    def bilingual(obj, where):
        for k, val in obj.items():
            if k in NAME_FIELDS:   # a name as printed, not a text to translate (ADR-0008 amendment A5)
                continue
            if k.endswith("_en") and val not in (None, "", []):
                twin = obj.get(k[:-3] + "_ru")
                if twin in (None, "", []) or (isinstance(val, list) and len(val) != len(twin or [])):
                    err("K9", f"{where}: {k} has no matching {k[:-3]}_ru")
    for fid, f in findings.items():
        bilingual(f, f"finding {fid}")
    for p in premises:
        bilingual(p, f"premise {p.get('id')}")
    if isinstance(arg.get("thesis"), dict):
        bilingual(arg["thesis"], "thesis")

    for sid, s in sources.items():
        fp = s.get("file")
        if not fp:
            continue
        p = corner_dir / fp
        if s.get("access") != "open":
            err("K11", f"source {sid}: file stored but access is {s.get('access')!r}")
        if not p.exists():
            err("K11", f"source {sid}: file {fp} missing")
            continue
        head = p.read_bytes()[:200]
        if head.startswith(b"version https://git-lfs"):
            warn("K11", f"source {sid}: {fp} is an LFS pointer (not fetched) — sha256 not checked")
        elif s.get("sha256") and hashlib.sha256(p.read_bytes()).hexdigest() != s["sha256"]:
            err("K11", f"source {sid}: sha256 mismatch for {fp}")

    # ADR-0007 D7–D8: sources under core findings are appraised; sources under critical premises get a follow-up
    core_src = {ev.get("source") for f in findings.values() if f.get("tier") == "core" for ev in f.get("evidence") or []}
    crit_src = {ev.get("source") for fid in critical_findings for ev in (findings.get(fid) or {}).get("evidence") or []}
    for sid in sorted(x for x in core_src if x in sources):
        s_ = sources[sid]
        if s_.get("asrp_ref"):
            continue   # ADR-0008 D5: appraised in the research corner it points to
        if s_.get("appraisal"):
            continue
        if s_.get("kind") in NON_EMPIRICAL_KINDS or s_.get("resolution") in ("probable", "unresolved"):
            warn("K15", f"source {sid}: {s_.get('kind')}/{s_.get('resolution')} under a core finding — no appraisal")
        elif s_.get("kind") in ("internal-experiment", "own-publication") and not s_.get("appraisal"):
            warn("K15", f"source {sid}: own work under a core finding has no appraisal")
        elif content_hub:   # ADR-0008 amendment A7: a content hub retells; appraisal is research-corner work
            warn("K15", f"source {sid}: used by a core finding of a content hub, not appraised")
        else:
            err("K15", f"source {sid}: used by a core finding but has no appraisal")
    if any(f.get("tier") == "core" for f in findings.values()):
        for sid in sorted(x for x in crit_src if x in sources):
            if not sources[sid].get("followup"):
                warn("K16", f"source {sid}: holds up a critical premise but has no follow-up (replications / critiques)")
    core = sum(1 for f in findings.values() if f.get("tier") == "core")
    stats["core"] = core
    if content_hub:
        per_doc: dict = {}
        for f in findings.values():
            if f.get("tier") == "core":
                per_doc[doc_of(f)] = per_doc.get(doc_of(f), 0) + 1
        for dp, n in sorted(per_doc.items(), key=lambda x: str(x[0])):
            if n > 12:
                warn("K12", f"{dp}: {n} core findings — ADR-0008 recommends 5–12 per document")
    elif core > 50:
        warn("K12", f"{core} core findings — ADR-0007 recommends 20–50 per corner")
    cp = kdir / "claims.yaml"   # ADR-0007 D3 (hub), ADR-0008 D6 (content hub)
    if cp.exists():
        cd = load(cp) or {}
        validate(cd, "claims", "claims.yaml")
        for c in cd.get("claims") or []:
            owners = set()
            for m in c.get("members") or []:
                g = str(m.get("finding", "")); co, _, local = g.partition(":")
                if co == corner:
                    ok = local in findings
                    owners.add(f"{co}/{doc_of(findings[local])}" if content_hub and ok else co)
                    if ok and m.get("relation") in SUPPORT_RELATIONS and rests_on_asrp(findings[local]):
                        err("K22", f"claim {c.get('id')}: member {g} retells ASRP research — relation explains, not {m.get('relation')}")
                else:
                    owners.add(co)
                    ok = foreign(g)
                    if ok is None:
                        warn("K14", f"claim {c.get('id')}: corner {co} not given with --corners — member not resolved"); continue
                if not ok:
                    err("K14", f"claim {c.get('id')}: member {g} not found")
            if len(owners) < 2:
                err("K14", f"claim {c.get('id')}: members must come from at least two "
                           f"{'documents or corners' if content_hub else 'corners'}")
            sa = c.get("same_as")
            if sa and foreign(sa) is False:
                err("K19", f"claim {c.get('id')}: same_as {sa} not found")
        stats["claims"] = len(cd.get("claims") or [])

    # ADR-0008 D2: document records of a content hub
    unresolved_links = 0
    for d in documents:
        where = f"document {d.get('id')}"
        own = str(d.get("path", "")).rstrip("/")
        if not (corner_dir / own).exists():
            err("K17", f"{where}: path {own} is neither a folder nor a file of this corner")
        for r in d.get("rests_on") or []:
            ref = str(r.get("finding", ""))
            if ":" in ref and not ref.startswith(corner + ":"):
                if foreign(ref) is False:
                    err("K17", f"{where}: rests_on {ref} not found")
                continue
            local = ref.split(":", 1)[-1]
            if local not in findings:
                err("K17", f"{where}: rests_on finding {ref!r} not found")
            elif doc_of(findings[local]) != own:
                warn("K17", f"{where}: rests_on {local} is quoted from another document ({doc_of(findings[local])})")
        for li in d.get("links_internal") or []:
            tgt = str(li.get("document", "")).rstrip("/")
            tgt = str(doc_by_id[tgt].get("path", "")).rstrip("/") if tgt in doc_by_id else tgt
            if tgt == own:
                err("K18", f"{where}: links_internal points to itself")
            elif tgt in doc_by_path:
                pass
            elif not (corner_dir / tgt).is_dir() or (corner_dir / own).is_file():
                err("K18", f"{where}: links_internal {tgt} is not a document of this corner")
            else:
                warn("K18", f"{where}: links_internal {tgt} has no document record yet")
            ev = str(li.get("evidence", ""))
            m = re.match(r"^(.+?):(\d+)$", ev)
            if not re.match(r"^thematic(\b|$)", ev):   # 'thematic', 'thematic: <why>', 'thematic (<why>)'
                fp = None
                if m:   # <file>:<line> in this document's folder, or a corner-relative path inside this or the linked one
                    cands = ([corner_dir / own / m.group(1)] if (corner_dir / own).is_dir() else []) + \
                            [corner_dir / m.group(1)]
                    inside = lambda q: any(q == x or q.startswith(x + "/") for x in (own, tgt))
                    fp = next((c for c in cands if c.is_file() and inside(str(c.relative_to(corner_dir)))), None)
                if not fp:
                    err("K18", f"{where}: links_internal evidence {ev!r} is neither 'thematic' nor <file>:<line> "
                               f"inside {own} or {tgt}")
                elif int(m.group(2)) > len(fp.read_text(encoding="utf-8", errors="replace").splitlines()):
                    err("K18", f"{where}: links_internal evidence {ev} is past the end of the file")
        for lr in d.get("links_research") or []:
            tgt = str(lr.get("target", ""))
            fid = lr.get("finding")
            pm = PRIVATE_LINK.match(tgt)
            if pm:   # A14: only the fact of the link; strength unknown or absent, no note (K1 enforces both)
                if pm.group(1) == corner:
                    err("K19", f"{where}: private-study link {tgt!r} must name another corner")
                if fid and fid in findings and lr.get("relation") in SUPPORT_RELATIONS and rests_on_asrp(findings[fid]):
                    err("K22", f"{where}: {fid} retells ASRP research — link to {tgt} is explains, not {lr.get('relation')}")
                continue
            if lr.get("strength") == "unknown":
                err("K19", f"{where}: strength unknown is only for a private-study target (<study>:(private finding)), not {tgt}")
            if not GID.match(tgt) or tgt.split(":", 1)[0] == corner:
                err("K19", f"{where}: links_research target {tgt!r} must be a global id of another corner")
                continue
            ok = foreign(tgt)
            if ok is None:
                unresolved_links += 1
            elif not ok:
                err("K19", f"{where}: links_research target {tgt} not found")
            if lr.get("strength") == "direct" and (not fid or fid not in findings):
                err("K19", f"{where}: direct link to {tgt} needs a local finding that names it (finding: {fid!r})")
            elif fid and fid in findings and lr.get("relation") in SUPPORT_RELATIONS \
                    and rests_on_asrp(findings[fid]):
                err("K22", f"{where}: {fid} retells ASRP research — link to {tgt} is explains, not {lr.get('relation')}")
        vd = d.get("verification") or {}
        vb, origin = str(vd.get("verified_by") or ""), str(d.get("origin", ""))
        run_in_origin = origin.rsplit(":", 1)[-1] if origin.startswith("agent:") else None
        if vd.get("semantic") == "pass" and (not vb or (run_in_origin and run_in_origin in vb)):
            err("K6", f"{where}: semantic pass needs a verifier different from the writer ({origin})")
        bilingual(d, where)
        for key in ("links_internal", "links_research", "links_other_hubs"):
            for i, li in enumerate(d.get(key) or []):
                bilingual(li, f"{where} {key}[{i}]")
    if unresolved_links:
        warn("K19", f"{unresolved_links} links_research target(s) not resolved — pass --corners to resolve")

    # ADR-0008 D3: source attribution in a content hub; asrp-study names its corner
    for sid, s_ in sources.items():
        if s_.get("kind") == "asrp-study" and not s_.get("asrp_ref"):
            err("K23", f"source {sid}: kind asrp-study needs asrp_ref (research corner or global id)")
        if not content_hub:
            continue
        miss = [k for k in ("attribution", "resolution") if not s_.get(k)]
        if miss:
            err("K23", f"source {sid}: content-hub source needs {', '.join(miss)}")
        ids_ = {k: v for k, v in (s_.get("ids") or {}).items() if v and k in ("doi", "pmid", "arxiv")}
        if s_.get("resolution") == "unresolved" and ids_:
            err("K23", f"source {sid}: unresolved source carries {sorted(ids_)} — an identifier means it is resolved; never guess one")
        if s_.get("asrp_ref") and ":" in s_["asrp_ref"] and foreign(s_["asrp_ref"]) is False:
            err("K23", f"source {sid}: asrp_ref {s_['asrp_ref']} not found")
    mp = kdir / "manifest.yaml"   # ADR-0008 amendment A8: summary of the corner, never a second truth
    if mp.exists():
        man = load(mp) or {}
        validate(man, "manifest", "manifest.yaml")
        if man.get("corner") not in (None, corner):
            err("K24", f"manifest corner {man.get('corner')!r} differs from {corner!r}")
        if man.get("type") and man["type"] != stats["type"]:
            err("K24", f"manifest type {man['type']!r} but the files make a {stats['type']!r}")
        actual = {"documents": len(documents), "findings": len(findings), "sources": len(sources),
                  "core": stats["core"], "runs": stats["runs"],
                  **{f"record_status_{k}": sum(1 for f in findings.values() if f.get("record_status") == k)
                     for k in ("proven", "stated", "open", "refuted")}}
        for k, n in (man.get("counts") or {}).items():
            if k in actual and actual[k] != n:
                err("K24", f"manifest counts.{k} = {n}, files have {actual[k]}")
        for ne in man.get("not_extracted") or []:
            if not (corner_dir / str(ne.get("path", ""))).exists():
                err("K24", f"manifest not_extracted path {ne.get('path')} does not exist")
            elif str(ne.get("path", "")).rstrip("/") in doc_by_path:
                err("K24", f"manifest lists {ne.get('path')} as not extracted but it has a document record")
    return {"corner": corner or corner_dir.name, "errors": errors, "warnings": warnings, "stats": stats}


def check_ids(corner_dir: Path, which: str) -> set:
    k = corner_dir / "knowledge"
    files = [k / f"{which}.yaml"] + (sorted((k / which).glob("*.yaml")) if (k / which).is_dir() else [])
    return {x.get("id") for p in files if p.exists() for x in (load(p) or {}).get(which, []) or [] if isinstance(x, dict)}


def corner_ids(corner_dir: Path) -> set:
    """Every id a global id may name in a corner: findings, sources, thesis, premises, claims, documents."""
    k = corner_dir / "knowledge"
    ids = check_ids(corner_dir, "findings") | check_ids(corner_dir, "sources")
    arg = load(k / "argument.yaml") if (k / "argument.yaml").exists() else {}
    arg = arg or {}
    ids |= {(arg.get("thesis") or {}).get("id")} | {p.get("id") for p in arg.get("premises") or [] if isinstance(p, dict)}
    cl = (load(k / "claims.yaml") or {}) if (k / "claims.yaml").exists() else {}
    ids |= {c.get("id") for c in cl.get("claims") or [] if isinstance(c, dict)}
    for p in ([k / "documents.yaml"] if (k / "documents.yaml").exists() else []) + \
            (sorted((k / "documents").glob("*.yaml")) if (k / "documents").is_dir() else []):
        d = load(p) or {}
        ids |= {x.get("id") for x in (d.get("documents") or ([d["document"]] if d.get("document") else []))}
    return ids - {None}


def selftest() -> int:
    fx = ROOT / "tools" / "fixtures" / "knowledge"
    linked = {"demo-corner": fx / "good"}
    cases = [("good", check(fx / "good"), ["K3", "K4", "K5", "K7", "K8", "K9", "K10", "K12", "K13"], check(fx / "bad")),
             ("content-good", check(fx / "content-good", linked),
              ["K5", "K9", "K14", "K17", "K18", "K19", "K20", "K21", "K22", "K23",
               # amendment A14: link to a private study — fact of the link only
               ("K1", "/note_en: 'Names the private claim.' is not of type 'null'"),
               ("K1", "/strength: 'unknown' was expected"),
               ("K1", "'strength' is a required property"),
               ("K19", "private-study link 'demo-school:(private finding)' must name another corner"),
               ("K19", "strength unknown is only for a private-study target")], check(fx / "content-bad", linked)),
             ("page-good", check(fx / "page-good", linked),   # ADR-0008 amendments after first use
              ["K3", "K12", "K17", "K18", "K20", "K24", "K25",
               # amendment A13: rule + a fragment of the message, for errors that share a rule id
               ("K1", "/check: 'difference' is a required property"),
               ("K1", "/check/difference/0: 'timing' is not one of"),
               ("K25", "f-ov-difference-not-partly: check.difference"),
               ("K25", "f-ov-partly-proven: a partly check never")], check(fx / "page-bad", linked))]
    rc = 0
    for name, good, expect, bad in cases:
        missing = [r for r in expect if not any(e.startswith(r + ":") if isinstance(r, str) else
                                                (e.startswith(r[0] + ":") and r[1] in e) for e in bad["errors"])]
        print(f"{name}:".ljust(14), "PASS" if not good["errors"] else good["errors"])
        print(f"{name.replace('good', 'bad')}:".ljust(14), "PASS" if not missing else f"missing rules {missing}")
        rc |= bool(good["errors"] or missing)
    return rc


def main() -> int:
    ap = argparse.ArgumentParser(description="Check a knowledge corner (ASRP knowledge standard 1.2).")
    ap.add_argument("corner", nargs="?")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--corners", help="JSON map {corner: path} to resolve global ids across corners")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if not a.corner:
        ap.error("corner path required")
    corners = {k: Path(v) for k, v in json.loads(a.corners).items()} if a.corners else None
    r = check(Path(a.corner), corners)
    if a.json:
        print(json.dumps(r, ensure_ascii=False, indent=1))
    else:
        print(f"{r['corner']}: {r['stats']} — {len(r['errors'])} errors, {len(r['warnings'])} warnings")
        for e in r["errors"]:
            print("  ERROR", e)
        for w in r["warnings"][:50]:
            print("  warn ", w)
    return 1 if r["errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
