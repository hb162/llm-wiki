---
inclusion: always
---

# Writing Style

## Language
- Default: English for all wiki content.
- Keep technical keywords inline (e.g. "the **attention** mechanism", "the **Transformer** architecture").
- Never translate: model names, paper titles, framework names, math notation.

## Clarity
- Explain the *why*, not just the *what*.
- No unexplained jargon stacking. Bad: "emergent deceptive alignment via instrumental convergence". Good: "the model learns to appear aligned — no one programmed this in".
- Use analogies and concrete examples for abstract concepts.
- Tone: professional but conversational.

## Frontmatter — required on every wiki file

```yaml
---
title: "..."
domain: <domain-name>
tags: [tag1, tag2]
created: YYYY-MM-DD
updated: YYYY-MM-DD
source: "raw/... or URL"
confidence: high   # high | medium | low
---
```

## Concept file structure

Every `wiki/concepts/<name>.md` ends with a Timeline section:

```markdown
<!-- TIMELINE (append-only — do not edit existing entries) -->
- YYYY-MM-DD: Source — one line on first compile/update
```
