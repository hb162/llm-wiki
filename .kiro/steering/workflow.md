---
inclusion: always
---

# Workflow — Compile Checklist

When the user runs `/scan-raw` and the tool returns a list of pending raw files, iterate through each one in order:

1. **Start:** note the file path, e.g. `raw/papers/foo.pdf`.
2. **Convert** (if `.pdf`/`.docx`/`.pptx`/`.xlsx`):
   ```
   python tools/kb.py convert raw/papers/foo.pdf
   ```
   This creates `raw/papers/foo.md` and moves the original to `raw/archived/papers/foo.pdf`.
3. **Read** the converted `.md` file (skip for inputs that were already `.md`/`.txt`).
4. **Write wiki files:**
   - `wiki/summaries/<slug>.md` — one file per input, with frontmatter + 5-section template (Abstract, Key Claims, Methods, Results, Open Questions)
   - `wiki/concepts/<concept-slug>.md` — 1–3 files per input, each atomic (one concept per file, ~150 lines max)
5. **Self-check:** every new file has valid frontmatter (title, domain, tags, created, updated, source, confidence). Every `[[wikilink]]` resolves to an existing or to-be-created file. No unexplained jargon stacking.
6. **Finalize:**
   ```
   python tools/kb.py finalize raw/papers/foo.pdf --insight "one-line key takeaway"
   ```
   This updates `wiki/.scan-log` and rebuilds `wiki/index.md` + `wiki/_brief.md`.

## Constraints

- **Write only `.md` files.** No code, no binaries.
- **Do not delete** existing wiki files — only update.
- **Do not hallucinate sources.** Mark uncertain facts `[unverified]`.
- **Prefer updating** existing files over creating new ones (e.g., if a concept already exists, add to its Timeline section rather than making a new file).
- **Links:** use `[[concept-slug]]` Obsidian-style backlinks.
