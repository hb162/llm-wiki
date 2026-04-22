# llm-wiki-win

> Your personal LLM-powered knowledge base. Drop files in `raw/`, type `/scan-raw` in Kiro, get a compiled wiki back. Windows 11 native — no bash, no WSL.

## What is this?

An AI knowledge engineer for your files. Inspired by Andrej Karpathy's workflow: **raw docs → compiled wiki → ask questions**.

Unlike the original (Mac/Linux-focused), this one runs on Windows 11 natively using [Kiro IDE](https://kiro.dev) and plain Python 3.

## Setup (one time, ~5 minutes)

You'll need:
- Windows 11
- [Python 3.10+](https://www.python.org/downloads/) (check with `python --version`)
- [Kiro IDE v0.7+](https://kiro.dev/download)
- [Git](https://git-scm.com/download/win)

```powershell
git clone <your-repo-url> llm-wiki-win
cd llm-wiki-win
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Open the `llm-wiki-win/` folder in Kiro IDE. Done.

## Daily use

1. Drop a file into `raw/` (`papers/`, `articles/`, `images/`)
2. In Kiro chat, type `/scan-raw`
3. Wait 30–60 seconds — the agent compiles new files into `wiki/`

To ask a question:
1. In Kiro chat, type `/query`
2. Agent asks "what's your question?" — type it
3. Answer comes back with citations to the wiki files it used

## Folder tour

| Folder | What's in it |
|---|---|
| `raw/` | Your source material. Drop files here. |
| `wiki/` | Compiled knowledge. The agent writes here; you curate. |
| `outputs/` | Reserved for future features (reports, slides). Empty in V1. |
| `tools/kb.py` | The Python engine. Agent calls it — you usually don't. |
| `.kiro/` | Slash commands + steering. Kiro reads this automatically. |

## What V1 does (and doesn't)

### Does
- Convert PDF, DOCX, PPTX, XLSX → Markdown
- Compile into `wiki/summaries/` + `wiki/concepts/` with frontmatter + `[[links]]`
- Rebuild `wiki/index.md` + `wiki/_brief.md` after every compile
- Answer questions from the wiki via `/query`

### Doesn't (yet)
- Reports, slides, or charts
- Fetch from the web or GitHub
- File-back insights from external tools

Planned for V2.

## Known issues

- **PowerShell execution policy** blocks `.venv` activation → run once: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`
- **Encoding errors on Unicode filenames** → `$env:PYTHONIOENCODING="utf-8"` in PowerShell, or add to your profile
- **`/scan-raw` not in slash palette** → confirm Kiro ≥ v0.7 in About; restart Kiro after first opening the repo

## Manual CLI (optional)

All agent operations route through `python tools\kb.py`. Call it directly if you like:

```powershell
python tools\kb.py scan          # list pending files
python tools\kb.py convert raw\papers\foo.pdf
python tools\kb.py finalize raw\papers\foo.pdf --insight "key takeaway"
python tools\kb.py search "attention"
python tools\kb.py index
```

Run `python tools\kb.py --help` for the full list.

## License

MIT.
