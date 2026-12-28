# Product records

Each product has one `product.json`. Its folder name and `id` match and never change, even if the display name does. `tools/forge.py` writes and checks these records, so edit them by hand only for an import.

| Field | Meaning |
| --- | --- |
| `aliases` | Everyday phrases Matt might use |
| `source.status` | `pending-import` (exists elsewhere, not inspected), `not-started` (new idea), `partial` or `available` |
| `source.leads` | Filenames to look for that are not in this repository |
| `source.files` | Files that are in this repository, relative to the product folder |
| `revisions` | Revision IDs, oldest first. Empty while the source is pending import. |
| `related` | Other product IDs |

## Revisions

A revision lives in `<id>/revisions/<revision>/` with its `revision.json`, brief, source and outputs. Every file in that folder is listed in `files`. `based_on` names an earlier revision or is `null`.

- **`digital_review`** passes with a passed `brand-review` check, a passed `quality-review` check and nothing failed. Checks nobody could do yet, such as slicer paths, stay `pending` and show beside the status. Rebuilding a changed part sets it back to `unchecked`.
- **`physical_test`** follows its reports, so a failure followed by a pass on the same revision is `mixed`.
- **`decision`** needs Matt's words, a date and, for approval, a scope of `prototype` or `reuse`.
- Once a revision is printed or decided on, its part files stay as they are. Changes go in a new revision.

## Import original files

1. Put them in `<id>/source/` with their filenames unchanged. Compare any checksum listed in the [brand standard](../standards/brand.md).
2. In `product.json`, list them in `source.files`, remove them from `source.leads`, and set the status to `partial` or `available`.
3. Run `python tools/forge.py new <id> <revision> --change "Imported original."` with the original's own revision name. Import one version at a time, oldest first.
4. Remove the file from the [roadmap](../ROADMAP.md) and run `python tools/forge.py check`.

Record a past print only if Matt describes it. An old guide is not a test result.
