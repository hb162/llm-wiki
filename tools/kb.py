#!/usr/bin/env python3
"""kb.py — LLM Wiki CLI for Windows + Kiro. Single-file, no external bash."""

import argparse
import json
import os
import re
import shutil
import sys
from datetime import date
from pathlib import Path

# Force UTF-8 on stdout/stderr for Windows PowerShell cp1252 default.
try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

# --- Constants ---
REPO_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = REPO_ROOT / "raw"
WIKI_DIR = REPO_ROOT / "wiki"
ARCHIVED_DIR = RAW_DIR / "archived"
SCAN_LOG = WIKI_DIR / ".scan-log"
SUPPORTED_CONVERT = {".pdf", ".docx", ".pptx", ".xlsx"}
SUPPORTED_TEXT = {".md", ".txt"}
WIKI_KINDS = ("concepts", "summaries", "domains", "topics")

INDEX_TEMPLATE = """---
title: "Knowledge Base Index"
tags: [index, meta]
created: {today}
updated: {today}
---

# Knowledge Base — Index

> Master index. Auto-rebuilt by `kb.py index`.
> Read [[_brief]] for quick context before querying.

## Domains

<!-- BUILD_INDEX:DOMAINS_START -->
| Domain | MOC | Description |
|--------|-----|-------------|
| _(empty)_ | - | - |
<!-- BUILD_INDEX:DOMAINS_END -->

## Concepts

<!-- BUILD_INDEX:CONCEPTS_START -->
| File | Domain | Description |
|------|--------|-------------|
| _(empty)_ | - | - |
<!-- BUILD_INDEX:CONCEPTS_END -->

## Topics

<!-- BUILD_INDEX:TOPICS_START -->
| File | Domain | Description |
|------|--------|-------------|
| _(none yet)_ | - | - |
<!-- BUILD_INDEX:TOPICS_END -->

## Summaries

<!-- BUILD_INDEX:SUMMARIES_START -->
| Source | File | Date |
|--------|------|------|
| _(empty)_ | - | - |
<!-- BUILD_INDEX:SUMMARIES_END -->
"""

BRIEF_TEMPLATE = """---
title: "Wiki Brief — Quick Context"
tags: [meta, index]
created: {today}
updated: {today}
---

# Wiki Brief

## What This Wiki Covers

<!-- BUILD_INDEX:OVERVIEW_START -->
_(empty — run `kb.py index` after first compile)_
<!-- BUILD_INDEX:OVERVIEW_END -->

## Recently Ingested

<!-- BUILD_INDEX:INGEST_START -->
_(empty)_
<!-- BUILD_INDEX:INGEST_END -->
"""


# --- Helpers ---

def relpath(p: Path) -> str:
    """POSIX-style relative path from REPO_ROOT for log/stdout consistency."""
    try:
        return p.resolve().relative_to(REPO_ROOT).as_posix()
    except ValueError:
        return p.as_posix()


def _ensure_inside_repo(p: Path) -> Path:
    resolved = p.resolve()
    if not resolved.is_relative_to(REPO_ROOT):
        print(f"error: path escapes repo root: {p}", file=sys.stderr)
        sys.exit(2)
    return resolved


def is_compiled(rel_path: str) -> bool:
    if not SCAN_LOG.exists():
        return False
    target = rel_path.replace("\\", "/")
    for line in SCAN_LOG.read_text(encoding="utf-8").splitlines():
        parts = [x.strip() for x in line.split("|")]
        if len(parts) >= 3 and parts[2].replace("\\", "/") == target:
            return True
    return False


def append_scan_log(rel_path: str, insight: str, model: str) -> None:
    today = date.today().isoformat()
    insight_clean = insight.replace("|", "/").replace("\n", " ").strip() or "(no insight)"
    line = f"{today} | {model} | {rel_path} | {insight_clean}\n"
    SCAN_LOG.parent.mkdir(parents=True, exist_ok=True)
    with SCAN_LOG.open("a", encoding="utf-8") as f:
        f.write(line)


def parse_frontmatter(path: Path):
    """Return dict or None. YAML-parsed if pyyaml is available, else hand-parsed."""
    try:
        text = path.read_text(encoding="utf-8")
    except Exception as e:
        print(f"warn: cannot read {relpath(path)}: {e}", file=sys.stderr)
        return None
    match = re.match(r"^---\s*\n(.*?)\n---\s*\n", text, re.DOTALL)
    if not match:
        return None
    body = match.group(1)
    try:
        import yaml  # lazy
        data = yaml.safe_load(body)
        return data if isinstance(data, dict) else None
    except Exception as e:
        print(f"warn: YAML parse failed in {relpath(path)}: {e}", file=sys.stderr)
        return None


def replace_between(text: str, marker_prefix: str, new_body: str) -> str:
    pattern = rf"(<!-- {marker_prefix}_START -->)(.*?)(<!-- {marker_prefix}_END -->)"
    body = new_body if new_body.endswith("\n") else new_body + "\n"
    return re.sub(pattern, lambda m: f"{m.group(1)}\n{body}{m.group(3)}", text, flags=re.DOTALL)


def render_table(rows, headers):
    sep = "|" + "|".join("---" for _ in headers) + "|"
    head = "| " + " | ".join(headers) + " |"
    if not rows:
        placeholder = "| " + " | ".join("_(empty)_" if i == 0 else "-" for i in range(len(headers))) + " |"
        return "\n".join([head, sep, placeholder])
    body = "\n".join("| " + " | ".join(str(c) for c in row) + " |" for row in rows)
    return "\n".join([head, sep, body])


def write_template(filename: str, today: str) -> None:
    target = WIKI_DIR / filename
    if target.exists():
        return
    if filename == "index.md":
        target.write_text(INDEX_TEMPLATE.format(today=today), encoding="utf-8")
    elif filename == "_brief.md":
        target.write_text(BRIEF_TEMPLATE.format(today=today), encoding="utf-8")


def slugify(name: str) -> str:
    s = re.sub(r"[^\w\s-]", "", name.lower()).strip()
    s = re.sub(r"[-\s]+", "-", s)
    return s or "untitled"


# --- Subcommand: scan ---

def cmd_scan(args):
    if not RAW_DIR.exists():
        print("error: raw/ directory missing", file=sys.stderr)
        sys.exit(2)
    files = []
    for p in sorted(RAW_DIR.rglob("*")):
        if not p.is_file():
            continue
        if ARCHIVED_DIR in p.parents or p == SCAN_LOG:
            continue
        if p.name == ".gitkeep":
            continue
        if p.suffix.lower() not in (SUPPORTED_CONVERT | SUPPORTED_TEXT):
            continue
        rel = relpath(p)
        files.append((rel, is_compiled(rel)))

    new = [f for f in files if not f[1]]
    done = [f for f in files if f[1]]

    print(f"{'STATUS':<10} {'PATH'}")
    print("-" * 60)
    for rel, compiled in files:
        status = "compiled" if compiled else "NEW"
        print(f"{status:<10} {rel}")

    if args.status:
        print()
        print(f"{len(new)} new, {len(done)} compiled, {len(files)} total")


# --- Subcommand: convert ---

def cmd_convert(args):
    src = _ensure_inside_repo(Path(args.file))
    if not src.exists():
        print(f"error: file not found: {args.file}", file=sys.stderr)
        sys.exit(2)

    ext = src.suffix.lower()
    if ext in SUPPORTED_TEXT:
        print(f"skip: {src.name} is already text", file=sys.stderr)
        print(relpath(src))
        return

    if ext not in SUPPORTED_CONVERT:
        print(f"error: unsupported extension {ext!r}", file=sys.stderr)
        sys.exit(1)

    out_path = src.with_suffix(".md")
    try:
        if ext == ".pdf":
            import pymupdf4llm  # lazy
            md_text = pymupdf4llm.to_markdown(str(src))
        else:
            from markitdown import MarkItDown  # lazy
            result = MarkItDown().convert(str(src))
            md_text = getattr(result, "text_content", None) or getattr(result, "markdown", "")
    except ImportError as e:
        print(f"error: conversion dep missing: {e}. Run `pip install -r requirements.txt`.", file=sys.stderr)
        sys.exit(2)
    except Exception as e:
        print(f"error: conversion failed for {src.name}: {e}", file=sys.stderr)
        sys.exit(2)

    out_path.write_text(md_text, encoding="utf-8")

    # Move original into raw/archived/<same-subdir>/
    try:
        rel_under_raw = src.resolve().relative_to(RAW_DIR.resolve())
    except ValueError:
        rel_under_raw = Path(src.name)
    archive_dest = ARCHIVED_DIR / rel_under_raw
    archive_dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(src), str(archive_dest))

    print(relpath(out_path))
    print(f"archived: {relpath(archive_dest)}", file=sys.stderr)


# --- Subcommand: finalize ---

def cmd_finalize(args):
    target = Path(args.file)
    rel = relpath(_ensure_inside_repo(target) if target.exists() else (REPO_ROOT / target))
    append_scan_log(rel, args.insight, args.model)
    # Rebuild index
    try:
        cmd_index(argparse.Namespace())
    except Exception as e:
        print(f"warn: index rebuild failed: {e}", file=sys.stderr)
    print(f"compiled: {rel}")


# --- Subcommand: search ---

def cmd_search(args):
    query = args.query.strip().lower()
    if not query:
        print(json.dumps({"hits": []}))
        return
    terms = [t for t in re.split(r"\s+", query) if t]

    hits = []
    for kind in ("concepts", "summaries"):
        d = WIKI_DIR / kind
        if not d.exists():
            continue
        for p in d.rglob("*.md"):
            try:
                text = p.read_text(encoding="utf-8")
            except Exception:
                continue
            lower = text.lower()
            matched = sum(1 for t in terms if t in lower)
            if matched == 0:
                continue
            snippet = _first_match_snippet(text, terms)
            hits.append({
                "path": relpath(p),
                "matched_terms": matched,
                "size": len(text),
                "snippet": snippet,
            })

    hits.sort(key=lambda h: (-h["matched_terms"], -h["size"]))
    top = [{"path": h["path"], "snippet": h["snippet"]} for h in hits[:3]]
    print(json.dumps({"hits": top}, ensure_ascii=False))


def _first_match_snippet(text: str, terms, width: int = 120) -> str:
    lower = text.lower()
    pos = -1
    for t in terms:
        i = lower.find(t)
        if i != -1 and (pos == -1 or i < pos):
            pos = i
    if pos == -1:
        return text[:width].replace("\n", " ")
    start = max(0, pos - width // 2)
    end = min(len(text), start + width)
    return text[start:end].replace("\n", " ").strip()


# --- Subcommand: index ---

def cmd_index(args):
    today = date.today().isoformat()
    WIKI_DIR.mkdir(parents=True, exist_ok=True)
    write_template("index.md", today)
    write_template("_brief.md", today)

    entries = {k: [] for k in WIKI_KINDS}
    for kind in WIKI_KINDS:
        d = WIKI_DIR / kind
        if not d.exists():
            continue
        for p in sorted(d.rglob("*.md")):
            if p.name.startswith("_"):
                continue
            fm = parse_frontmatter(p)
            if fm is None:
                print(f"warn: missing/bad frontmatter in {relpath(p)}", file=sys.stderr)
                continue
            entries[kind].append({"slug": p.stem, "fm": fm, "path": p})

    # Build tables
    concept_rows = [
        (f"[[concepts/{e['slug']}]]", e["fm"].get("domain", "?"), e["fm"].get("title", e["slug"]))
        for e in entries["concepts"]
    ]
    topic_rows = [
        (f"[[topics/{e['slug']}]]", e["fm"].get("domain", "?"), e["fm"].get("title", e["slug"]))
        for e in entries["topics"]
    ]
    summary_rows = [
        (e["fm"].get("title", e["slug"]), f"[[summaries/{e['slug']}]]", e["fm"].get("created", "-"))
        for e in entries["summaries"]
    ]
    domain_rows = [
        (e["fm"].get("title", e["slug"]), f"[[domains/{e['slug']}]]", e["fm"].get("description", "-"))
        for e in entries["domains"]
    ]

    index_path = WIKI_DIR / "index.md"
    text = index_path.read_text(encoding="utf-8")
    text = replace_between(text, "BUILD_INDEX:DOMAINS",
                           render_table(domain_rows, ["Domain", "MOC", "Description"]))
    text = replace_between(text, "BUILD_INDEX:CONCEPTS",
                           render_table(concept_rows, ["File", "Domain", "Description"]))
    text = replace_between(text, "BUILD_INDEX:TOPICS",
                           render_table(topic_rows, ["File", "Domain", "Description"]))
    text = replace_between(text, "BUILD_INDEX:SUMMARIES",
                           render_table(summary_rows, ["Source", "File", "Date"]))
    index_path.write_text(text, encoding="utf-8")

    # Brief: overview + recent ingest
    total_concepts = len(entries["concepts"])
    total_summaries = len(entries["summaries"])
    total_domains = len(entries["domains"])
    total_topics = len(entries["topics"])
    overview = (
        f"This wiki contains **{total_concepts} concept(s)** across "
        f"**{total_domains} domain(s)**, compiled from "
        f"**{total_summaries} source document(s)** and **{total_topics} topic deep-dive(s)**."
    )

    def ingest_sort_key(e):
        return (e["fm"].get("updated") or e["fm"].get("created") or "", e["slug"])
    recent = sorted(entries["summaries"], key=ingest_sort_key, reverse=True)[:5]
    if recent:
        ingest_body = "\n".join(
            f"- [[summaries/{e['slug']}]] — {e['fm'].get('title', e['slug'])} "
            f"({e['fm'].get('updated') or e['fm'].get('created') or '-'})"
            for e in recent
        )
    else:
        ingest_body = "_(empty)_"

    brief_path = WIKI_DIR / "_brief.md"
    btext = brief_path.read_text(encoding="utf-8")
    btext = replace_between(btext, "BUILD_INDEX:OVERVIEW", overview)
    btext = replace_between(btext, "BUILD_INDEX:INGEST", ingest_body)
    brief_path.write_text(btext, encoding="utf-8")

    total = sum(len(v) for v in entries.values())
    print(f"index: {total} entries ({total_concepts} concepts, {total_summaries} summaries, "
          f"{total_domains} domains, {total_topics} topics)")


# --- Dispatch ---

def main():
    p = argparse.ArgumentParser(
        prog="kb",
        description="LLM Wiki CLI — ingest, index, and search the wiki.",
    )
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("scan", help="List files in raw/ and their compile status.")
    s.add_argument("--status", action="store_true", help="Show summary counts.")
    s.set_defaults(func=cmd_scan)

    c = sub.add_parser("convert", help="Convert PDF/DOCX/PPTX/XLSX to Markdown.")
    c.add_argument("file", help="Path to the source document.")
    c.set_defaults(func=cmd_convert)

    f = sub.add_parser("finalize", help="Record a raw file as compiled and rebuild index.")
    f.add_argument("file", help="The raw file that was compiled.")
    f.add_argument("--insight", required=True, help="One-line key takeaway.")
    f.add_argument("--model", default="kb-py", help="Identifier of the compiling agent.")
    f.set_defaults(func=cmd_finalize)

    se = sub.add_parser("search", help="Search wiki concepts + summaries (substring match).")
    se.add_argument("query", help="Search query text.")
    se.set_defaults(func=cmd_search)

    sub.add_parser("index", help="Rebuild wiki/index.md and wiki/_brief.md.").set_defaults(func=cmd_index)

    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
