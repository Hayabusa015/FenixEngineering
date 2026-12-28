# Core standard

Shared rules for both assistants and every agent. The [original plan](../docs/original-plan.md) is history; do not open it for normal work.

## Who decides

- **Matt** owns intent, measurements, observations and approval. When instructions disagree, follow Matt's current words, then confirmed decisions for that project, then this file and [brand.md](brand.md), then defaults such as the [printer profile](../profiles/p2s.json).
- Claude Code normally builds and opens pull requests. ChatGPT/Codex normally writes briefs and reviews, and maintains `brand.md`. Either can run every agent.
- One implementer per change. Reviewers report and leave edits to the implementer. Leave merging to Matt.
- Never assume you can see the other assistant's chat or unpushed work.
- **`brand.md` belongs to ChatGPT.** Open it fresh whenever your role requires it, and follow it. Do not edit, reformat, copy or summarize it. Send questions about it to ChatGPT in your handoff. Edit it only when Matt assigns you that change.

## Do not make things up

- Use millimetres. Say whether each gap is per side, total or diametral.
- Never invent a measurement, tolerance, spring value or test result. Write “unknown” and ask. Label an estimate and say what it rests on.
- Give print time and filament only from the matching slice. If nothing was sliced, say so.
- If a file is missing, name it and carry on. Never redraw artwork, fake a file or link to something absent. Keep original filenames.
- Flag a physical conflict or missing critical size, and continue the work that does not depend on it.

## Evidence

Each revision keeps three separate records. None implies another.

| Record | Values | Needs |
| --- | --- | --- |
| Digital review | unchecked, passed, failed | Each check, its result and who did it |
| Physical test | untested, passed, failed, mixed | Date, exact revision, setup and observations |
| Matt's decision | pending, approved, retired | Matt's words, date and scope |

- Approval is for `prototype` (go ahead and print) or `reuse` (trusted in other designs). Reuse needs a passed print and Matt's clear yes.
- A new revision starts fresh. Keep failed tests and old revisions.
- A good render proves nothing physical. Checking your own work is a self-review, never an independent review.
- A one-off exception stays in its revision. A shared rule changes only when Matt agrees.

## Spend few tokens

- Open only the files your task names. Read them together, once.
- Read, write and edit files with your app's file tools where it has them, never with shell commands such as `cat`. Matt then gets fewer permission prompts.
- Run independent commands in one step.
- Answer first, briefly, in plain English. Skip recaps of the request, the rules and the process.
