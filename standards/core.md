# Core standard

The current shared rules. The [original plan](../docs/original-plan.md) is history; this file wins where they differ.

## Who does what

- **Matt** owns intent, measurements, physical observations and approval.
- **Claude Code** implements, tests and opens pull requests.
- **ChatGPT/Codex** writes briefs and reviews. It also maintains [brand.md](brand.md).

Use one implementer per change. Reviewers report findings and leave edits to the implementer unless Matt reassigns the work. Leave merging to Matt. Never assume you can see the other assistant's chat, local files or unpushed work.

**Brand standard ownership.** Read and apply `brand.md`. Do not edit, reformat or restate it elsewhere. If it seems wrong, conflicts with a design or lacks a rule you need, put the question in the handoff for ChatGPT. Only edit it when Matt explicitly assigns that change to you.

## Default workflow

1. Search first: `python tools/forge.py find "<Matt's words>"`. Without a shell, read [CATALOG.md](../CATALOG.md).
2. If several products fit an edit request, ask which one before editing. “Vault” alone always means asking: spool case or cabinet.
3. Use [dispatch.md](../dispatch.md) to pick the shortest route.
4. Read the selected product record, then summarize the known constraints, what is untested and the next useful step.
5. For a physical prototype, record the revision, fit-critical assumptions and success criteria. Skip paperwork for a concept or lookup.

A lookup changes no files and starts no design.

## Which instruction wins

1. Matt's current instructions
2. Confirmed decisions for that project
3. Confirmed shared rules: this file and `brand.md`
4. Defaults, such as [the printer profile](../profiles/p2s.json)

Flag a physical conflict or missing critical dimension, and continue work that does not depend on it. Keep one-off exceptions in the project's revision. Propose global changes separately for Matt to approve.

## Engineering

- Use millimetres. State whether each clearance is per side, total or diametral.
- Never invent a measurement, tolerance or spring value. Write “unknown” and ask. Label estimates and give their basis.
- Prefer editable geometry, replaceable wear parts and the cheapest test that answers the riskiest question.
- For a print-ready request, aim for editable source, 3MF, preview, settings and any assembly or hardware notes. Label geometry-only files.
- Report print time and filament only from the matching slice. If nothing was sliced, say so.

## Evidence

Each revision keeps three independent records. None implies another.

| Record | Values | Needs |
| --- | --- | --- |
| Digital review | unchecked, passed, failed | Checks performed, by role, with results |
| Physical test | untested, passed, failed, mixed | Date, exact revision, setup and observations |
| Matt's decision | pending, approved, retired | Matt's words, date and scope |

- Approval scope is `prototype` (go ahead and print) or `reuse` (trusted for other work). Reuse needs a passed physical test and Matt's explicit decision.
- New revisions start fresh. Keep failed tests and earlier revisions.
- A good render proves nothing physical. A self-review is never an independent review.
- One print can support a proposed rule. It becomes a shared default only when Matt agrees to its scope.

Record formats are in [products/README.md](../products/README.md).

## Sources

Preserve original filenames. Mark a source `pending-import` until someone has opened it. List missing files in [ROADMAP.md](../ROADMAP.md). Never link to absent files, invent binaries or redraw missing artwork.

## Before handing back

Run `catalog` if records changed, then `check` and the tests. Return the [review handoff](../templates/review-handoff.md) with actual results.
