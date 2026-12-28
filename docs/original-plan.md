# FENIX Forge

**Implementation plan for Claude Code**  |  Prepared for Matthew Shull  |  December 28, 2026

> **Claude Code, start here.** Build the first milestone of a new, standalone, private GitHub repository called `FENIX-Forge`. You own implementation. Matt owns product decisions and physical testing. ChatGPT/Codex will help design products and independently review your work when Matt shares the repository or a change. Read this plan, implement Milestone 1, run its checks, then return the handoff in Section 7. Leave the later milestones on the roadmap.

## 1. What Matt should be able to do

Matt should be able to say “Design a spring-fed weigh boat dispenser for my chemistry classroom” without explaining his printer, branding or preferred workflow all over again.

The assistant should find existing designs, select relevant specialties, identify measurements that affect fit, and propose the cheapest useful test. After printing, Matt should be able to describe what happened in plain English. The assistant should attach that observation to the exact revision and propose the next change.

**The first milestone succeeds when a fresh session can find an old project by ordinary words, route a new request, and tell Matt exactly what remains untested.** Keep the first version small enough to maintain from a phone through a conversation with either assistant.

## 2. Boundaries and ownership

| Participant | Owns | Hands back |
|---|---|---|
| Matt | Intent, measurements, material on hand, physical observations, final approval | A decision or a short print report |
| Claude Code | Repository creation, implementation, scripts, tests, fixes and pull requests | Reviewable changes with a commit ID and test evidence |
| ChatGPT / Codex | Design briefs, mechanical reasoning, brand review, independent checks and review of proposed rules | Findings against a specific revision and suggested acceptance tests |

Use GitHub as the shared record. The assistants work in separate sessions. Neither should assume it has seen the other's chat, local files or unpushed changes. When access is missing, exchange a change summary and the relevant files or diff. Keep one implementer per change. A reviewer should report findings and leave edits to the implementer unless Matt explicitly reassigns the task.

**New repository only.** Use Matt's authenticated personal account. Verify the owner and target before writing. If the remote name is occupied, preserve it and work in a fresh local folder until the target is resolved. If private creation is unavailable, finish locally and give Matt the exact remaining step. Keep other repositories independent. Do not copy in unrelated rules, code, histories or assets.

## 3. Milestone 1 — Build the working foundation

### A. Give both assistants the same instructions

Create the following files. Keep each rule in one place. Use relative links and short entry files so updates apply to both assistants.

| Path | Purpose |
|---|---|
| `README.md` | A one-screen start guide with links to the catalog, active work, new design and print feedback |
| `CLAUDE.md` and `AGENTS.md` | Small entry points directing each assistant to read `standards/core.md` and `dispatch.md` first |
| `standards/core.md` | Shared workflow, evidence rules, units, source handling and decisions Matt has confirmed |
| `standards/brand.md` | Visual references, physical mark placement and asset availability |
| `profiles/p2s.json` | Editable printer defaults with unknown values explicitly unset |
| `dispatch.md` and `roles/` | Routing table and short specialty instructions with inputs, decisions and deliverables |
| `products/<id>/product.json` | One searchable record per product, including aliases and revision references |
| `products/<id>/revisions/<revision>/` | Brief, source references, tests, feedback and outputs for that revision as available |
| `CATALOG.md` | Automatically generated index linking to each product and its latest known and approved revisions |
| `components/README.md` | How to register a reusable part, its interface, test evidence and dependent products |
| `templates/` | Short Markdown forms for a design brief, print report and review handoff |
| `tools/forge.py` and `tests/` | Local search, catalog generation, validation and regression tests |
| `ROADMAP.md` | Later milestones, open decisions and missing source assets |

Use plain Markdown and JSON. A small Python standard-library command line tool is sufficient. Keep the repository usable through GitHub's file viewer. Defer a web app, database, background agents and paid API integrations.

**Default for every new print.** Look up likely matches before creating a new product. Read the selected product record and relevant standards, then summarize the known constraints and the next useful step. For a concept or lookup, skip paperwork that adds no value. For a physical prototype, record the revision, fit-critical assumptions and success criteria.

**Decision order.** Apply Matt's current project instructions first, then confirmed project decisions, then confirmed shared rules, then defaults. Flag a physical conflict or missing critical dimension. Continue any work that does not depend on it. Record one-off exceptions in the project. Propose global changes separately for Matt to approve.

### B. Capture the current FENIX identity

| Area | Starting treatment |
|---|---|
| Printer | Bambu Lab P2S. Start with a 0.4 mm nozzle and consider 0.20 mm layers for ordinary prototypes. Record overrides per print. |
| Engineering | Use millimetres. Prefer editable geometry, replaceable wear parts and small fit tests. Record whether a clearance is per side, total or diametral. Never invent calibrated tolerances. |
| Product identity | Preserve the original FENIX dual-flame mark and wordmark. Use the discreet “Forged by Fenix™” engraving on a hidden bottom or rear face where practical. Keep mating faces, seals and thin features clear. |
| Guides and previews | Use Geist and Geist Mono where available. Reference Night Shift graphite `#0F0F10`, porcelain `#F5F5F3`, orange `#FF6B2C` and ice `#57C9FF`. Physical filament colors remain product-specific. |
| Outputs | For a print-ready request, aim for editable source, 3MF, preview, settings and concise assembly or hardware notes where relevant. Identify geometry-only files. Label estimates and state their basis. |
| Evidence | Keep digital checks, physical results and Matt's approval separate. An untested design remains untested even if it renders perfectly. |

Source references for later import include `FENIX-Brand-Guide.html`, `FENIX-Handoff.zip`, `Forged_by_Fenix.svg`, `FENIX_Glide_Guide.pdf` and `FENIX_Vault_V2_Guide.pdf`. These filenames are leads from Matt's saved files. This handoff does not contain those assets. List missing items in the roadmap. Do not redraw the logo, fabricate binaries or link to files that are absent.

### C. Implement selective dispatch

Treat each specialty as a reusable checklist first. If the active tool supports separate agents, the same instructions can guide them. Otherwise work through the selected roles in sequence. Record which checks actually ran. Never describe a self-review as an independent review.

| Specialty | When to use it | Required result |
|---|---|---|
| Director | Every request | Identify intent, existing product or new ID, relevant roles and critical unknowns |
| Industrial design | New shape, visual concept or handling change | Form, ergonomics, access and appearance |
| Mechanical engineering | Motion, fasteners, seals, springs, loads or mating parts | Interface dimensions, likely failure modes and smallest useful test |
| CAD | New geometry or geometry change | Editable parameters, units and export plan |
| Materials | New exposure, flexing, wear, heat or material change | Material choice with reasons and uncertainties |
| Print engineering | A physical print is requested | Orientation, support locations, plate plan and printer checks |
| Brand review | Visible product, guide or export | Correct marks, location, legibility and exceptions |
| Quality review | Geometry change or release | Checks performed, unresolved risks and physical acceptance criteria |
| Documentation | Assembly, hardware or multi-part output | Part identification, print order and assembly instructions |
| Archivist | Lookup, revision, test report or release | Search result or updated traceable record |

Use one short route for a lookup. Use the relevant engineering roles for a new design. A request for a concept image should stay at concept stage. A revision should reopen checks affected by the change, including dependent interfaces.

### D. Seed the catalog so Matt can find things

Use these as **provisional catalog entries**. Make the ID stable even if the display name changes. Mark each source as pending import until inspected. Keep revision and approval unknown where evidence is missing.

| Suggested ID | Display name | Search aliases |
|---|---|---|
| `talon` | FENIX Talon | filament clip, spool clip, slim clip |
| `rise` | FENIX Rise | filament clip container, clip holder, clip storage |
| `drift` | FENIX Drift | silica beads, desiccant tray, vented lid |
| `vault-spool` | FENIX Vault · Spool | filament case, dry storage, latch, overlapping rim |
| `vault-cabinet` | FENIX Vault · Cabinet | medicine cabinet, bottle drawer, shelf fit gauge |
| `glide` | FENIX Glide | drawer slide, rail, stop key, miniature test |
| `relay` | FENIX Relay | test tube rack, lab drawer, tube lane |
| `sidecar` | FENIX Sidecar | printer tools, tool organizer, tool bins |

The two Vault records are intentional. The spool case and the cabinet prototype use similar names. Searching “Vault” must show both. A request to change “Vault” with no distinguishing context must resolve the ambiguity before editing.

Keep revision records simple from day one. Follow the three evidence fields in Section 5. Leave revision lists empty for uninspected imports.

Each product record needs an ID, name, aliases, short purpose, source availability, revision list and optional related product IDs. Cross-link Talon and Rise. Generate the catalog from these records. Search should ignore case, match everyday phrases and show related products separately from direct matches.

### E. Ship a verifiable first change

Keep a copy of this brief under `docs/` as the original plan. Direct future sessions to the current standards if those evolve. Provide these commands from the repository root. Include Windows equivalents in the README.

```sh
python tools/forge.py find "filament clip"
python tools/forge.py find "Vault"
python tools/forge.py catalog
python tools/forge.py check
python -m unittest discover -s tests
```

Make `check` read-only. Fail clearly on duplicate IDs, broken internal references, stale catalog output, missing required fields and unsupported approval claims. Missing source assets that are explicitly pending should be visible without breaking the initial build. Keep synthetic test data out of the real product catalog.

| Acceptance test | Expected outcome |
|---|---|
| Search “filament clip” or “clip container” | Matt can reach Talon and Rise and distinguish the clip from its holder. |
| Search “Vault” | Two distinct products appear. Neither inherits the other's revision history. |
| Generate the catalog twice | The second run makes no changes. |
| Insert a duplicate ID or a false approval in a test fixture | Validation fails and identifies the record and the reason. |
| Read either assistant entry file in a fresh session | Both lead to the same rules and routing instructions. |
| Dry-run “Design a spring-fed weigh boat dispenser” | The brief asks for the nested stack dimensions, lip shape, available space and spring data. It proposes a short feed test before committing to a full housing. No fabricated measurements. |
| Dry-run “Find my filament clip and its container” | The assistant returns the matching records without initiating a design or changing files. |

For the last three tests, report the actual manual checks separately from automated tests. If an assistant environment is unavailable, mark that check pending.

## 4. Milestone 2 — Prove the workflow with one real print

Use **Glide G1** as the first end-to-end example once Matt supplies the guide and corresponding files. Preserve original filenames and identify the exact version. Keep the miniature and full-size drawer separate.

1. Read the source guide and inventory the actual files. Document any missing editable geometry.
2. Record the proposed setup for the miniature. The existing guide specifies P2S, PETG, 0.4 mm nozzle, 0.20 mm layers, four walls and 20% infill.
3. Record a planned test with roughly 48 mm of travel and 20 opening cycles. Watch for binding, a key riding over a stop, cracking or a disengaged rail. These are test instructions. No result is known.
4. Capture Matt's observations against the correct revision. If a change is needed, preserve the original and create a new revision with one specific change and a retest.
5. Show the updated catalog, the evidence and the next physical test. A miniature pass alone cannot establish full-size load capacity.

**Done when** Matt can say “The left rail binds halfway through,” and the assistant can identify the affected part, ask only for missing diagnostic details and propose a focused retest without changing every future slide design.

## 5. Milestone 3 — Reuse tested parts and preserve lessons

Begin with a single component that has real print evidence. Record the component ID and revision, parameters, interface drawing or dimensions, material, orientation, printer settings, test method, result and limits of use. Pin each product to the exact component revision it uses.

Keep these three fields independent for each revision.

| Record | Allowed values | Evidence |
|---|---|---|
| Digital review | Unchecked, passed, failed | Checks performed and their results |
| Physical test | Untested, passed, failed, mixed | Date, exact revision, setup and observations |
| Matt's decision | Pending, approved, retired | Explicit decision, date and scope |

A physical approval for reuse requires a passing physical report and Matt's explicit decision. New revisions start with fresh status. Preserve failed tests. A print observation can support a proposed rule. Only promote it to a shared default when Matt agrees on its scope.

## 6. Milestone 4 — Streamline releases

Add automated repository checks on pull requests once local checks are stable. Add CAD and mesh checks only for formats that can actually be inspected. Keep editable sources and small records versioned. Package heavy print exports and previews by revision, with a manifest that identifies the source commit. Avoid committing repeated ZIP archives.

Provide a release summary with the first file to print, settings, materials, hardware quantities, what changed and open limitations. Report time and filament from the matching slice when available. If the slicer has not run, say so.

## 7. Working together after each change

For a new repository, make a minimal initial commit on `main` if needed. Put Milestone 1 on `feat/forge-foundation` and open one reviewable pull request when GitHub access permits. Record remaining milestones on the roadmap. Keep the change available for review and leave merging to Matt or his explicit direction.

**Claude Code should return this block after each implementation pass.**

```text
FENIX Forge — Ready for review
Repository and pull request or local diff
Branch, base commit and head commit to review
What changed
Commands run and actual results
Manual checks completed and checks still pending
Missing assets or measurements
Decisions needed from Matt, if any
Specific request for ChatGPT / Codex
```

**Matt can paste this into ChatGPT with the pull request link.**

> Review this FENIX Forge change at the supplied commit. Check it against the agreed milestone, try the acceptance examples, and look for anything that could mix up my projects or turn an untested idea into a trusted rule. Give Claude Code prioritized fixes with file references and a way to verify each one. Tell me what you could actually check. Leave implementation and merging alone.

Claude Code should address agreed findings on the same branch, rerun the relevant checks and return the new commit ID. Close the loop by recording which findings are resolved, which still need a print and what Matt should try next.
