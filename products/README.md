# Product records

Each product has one `product.json`. Its folder name and `id` match and never change, even if the display name does. Start from [templates/product.json](../templates/product.json).

| Field | Meaning |
| --- | --- |
| `aliases` | Everyday phrases Matt might use |
| `source.status` | `pending-import` (exists elsewhere, not inspected), `not-started` (new idea), `partial` or `available` |
| `source.leads` | Filenames to look for that are not in this repository |
| `source.files` | Files that are in this repository, relative to the product folder |
| `revisions` | Revision IDs, oldest first. Empty while the source is pending import. |
| `related` | Other product IDs |

## Revisions

Each listed revision has `<id>/revisions/<revision>/revision.json`. Start from [templates/revision.json](../templates/revision.json). Put its brief, tests and outputs in the same folder and list them in `files`. `based_on` names an earlier revision or is `null`.

**`digital_review.checks`** entries need `role`, `check`, `result` and `reviewer`. Results are `passed`, `failed`, `pending` or `not-applicable`. The last needs a `note`. A passed review must include a `brand-review` check and no pending checks.

**`physical_test.reports`** entries need `date`, `revision`, `setup`, `observations` and `result` (`passed`, `failed` or `mixed`). The status must match all reports, so a failure followed by a pass on the same revision is `mixed`.

**`decision`** needs Matt's `statement`, a `date` and, for approval, a `scope` of `prototype` or `reuse`.

Then run `python tools/forge.py catalog` and `python tools/forge.py check`.
