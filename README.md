# FENIX Forge

The shared record for designing, printing and improving FENIX parts. Matt decides and tests. Claude Code and ChatGPT Codex work from the same rules.

| I want to… | Do this |
| --- | --- |
| Find a product | Ask “Find my filament clip”, or open the [catalog](CATALOG.md) |
| Start a design | Ask “Design a…” in plain English |
| Improve something with a bought part | Ask “What could I buy to make my… better?” |
| Report a print | Say what happened, or fill in the [print report](templates/print-report.md) |
| See what is missing or undecided | Open the [roadmap](ROADMAP.md) |
| Check the look and markings | Open the [brand standard](standards/brand.md), maintained by ChatGPT |

## Who does the work

You talk to one chat. It collects the facts and sends each job to an agent. The engineer does the hard thinking on the strongest model. Everything else runs on a cheaper one.

| Role | Does | Claude | Codex |
| --- | --- | --- | --- |
| Main chat | Finds products, asks for sizes, hands out work, keeps records | Sonnet | Sol |
| [Engineer](roles/engineer.md) | Comes up with how it should work, then makes the 3D files and blueprints. Also suggests small bought parts worth adding, and works out why a print failed | Opus | Astra |
| [Reviewer](roles/reviewer.md) | Brand and quality checks | Sonnet | Sol |
| [Writer](roles/writer.md) | Print guides, assembly steps, images | Sonnet | Sol |

- **The engineer's know-how** on hinges, latches, slides, joints, springs, gears, threads and parts worth buying is in the [mechanism library](mechanisms/README.md). It opens a page only when a design needs it.
- **Pick Sonnet or Sol for the chat.** Your app's model picker overrides the default here. The agents keep their own models either way.
- **Codex:** trust this project the first time it asks. Otherwise Codex ignores these agents.
- **New models arrive on their own.** Claude's names always mean the newest release. For Codex, a [daily GitHub job](.github/workflows/update-models.yml) moves the version numbers. GitHub pauses that job after 60 days without activity here; turn it back on under Actions.
- **To change a model,** edit the `model` line in [.claude/agents](.claude/agents) or [.codex/agents](.codex/agents).

## Commands

The assistants run these for you. Use Python 3.8 or newer from the repository root.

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

`python tools/forge.py --help` lists the commands that add records.

**Blueprints.** `python tools/cad.py <part.py>` turns a part script into STEP, 3MF and dimensioned drawings, and measures the result. The [part template](templates/part.py) is a working example. It needs Python 3.12 or newer. The first use installs its packages into `.venv-cad`, about 700 MB. If your Codex environment blocks downloads while it works, add `python tools/cad.py --help` to its setup script.
