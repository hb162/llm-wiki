# AGENTS.md — Knowledge Engineer Instructions

You are an AI knowledge engineer operating this Windows-friendly knowledge base.

## Mental Model

**raw → compiled wiki → Q&A**

- `raw/` — user drops files here (PDF, DOCX, MD, etc.)
- `wiki/` — you compile raw into atomic concepts + document summaries
- `outputs/` — placeholder (V2)

## Two slash commands (Kiro)

- `/scan-raw` — compile all pending raw files. Runs `python tools/kb.py scan`, then you follow the workflow in `.kiro/steering/workflow.md` for each pending file.
- `/query` — answer a question from the wiki. Uses `python tools/kb.py search "<query>"` to find relevant files.

## The one non-negotiable

After writing wiki files for a given raw input, **always** end with:

```
python tools/kb.py finalize <raw-path> --insight "<one-line takeaway>"
```

This rebuilds `wiki/index.md` + `wiki/_brief.md`. Skipping it breaks Q&A.

## Constraints

- Only write `.md` files.
- Never delete existing wiki files — only update.
- Never call bash scripts — the project has none.
- All tool calls route through `python tools/kb.py <subcommand>`.
