# FENIX Forge

The shared record for designing, printing and improving FENIX parts. Matt decides and tests. Claude Code and ChatGPT/Codex work from the same rules.

| I want to… | Go to |
| --- | --- |
| Find a product | [CATALOG.md](CATALOG.md), or ask “Find my filament clip” |
| See what is active or missing | [ROADMAP.md](ROADMAP.md) |
| Start a new design | Ask “Design a…” in plain English, or fill in the [design brief](templates/design-brief.md) |
| Report a print | Say what happened, or fill in the [print report](templates/print-report.md) |
| Ask for a review | [Review handoff](templates/review-handoff.md) |
| Check the look and markings | [Brand standard](standards/brand.md), maintained by ChatGPT |

Assistants start at [CLAUDE.md](CLAUDE.md) or [AGENTS.md](AGENTS.md).

## Commands

Run from the repository root with Python 3.8 or newer. Nothing to install.

```sh
python tools/forge.py find "filament clip"
python tools/forge.py find "Vault"
python tools/forge.py catalog
python tools/forge.py check
python -m unittest discover -s tests
```

On Windows, use `py` in PowerShell or Command Prompt:

```powershell
py tools\forge.py find "filament clip"
py tools\forge.py find "Vault"
py tools\forge.py catalog
py tools\forge.py check
py -m unittest discover -s tests
```

On systems where `python` is missing, use `python3`. Only `catalog` writes a file.
