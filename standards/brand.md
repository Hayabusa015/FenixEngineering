# FENIX brand standard

**Create. Organize. Evolve.**

Use this file when designing a FENIX part, revising a model, preparing a print guide or creating a product image. Claude Code and Codex share this standard. A product brief can override a default for that project. Record the exception with the revision so it stays local.

**Start with the hand that will use the part.** On a drawer, make the pull easy to find. On a spool case, make the latch direction clear. On a clip, make its size readable. Give the owner a quiet place to discover the maker’s signature.

## 1. Choose the mark

| What you are making | Use | Placement |
| --- | --- | --- |
| Digital cover, catalog or launch screen | Original version E dual-flame phoenix and the separate FENIX wordmark | Give the full silhouette room on a dark field. Keep the product name editable. |
| Case or organizer with a broad face | Existing product relief or the vector wordmark | Choose one focal area on the lid, end panel or removable badge. Leave the grip and labels clear. |
| Small clip, latch or moving part | A proven small-format mark from that product family, if it fits | Preserve size dots, orientation cues and working surfaces. Move the full signature to the holder or guide when space is tight. |
| Personalized item | The recipient’s artwork or name takes the front | Put the maker’s signature on the back or underside. |
| Fit test, jig or gauge | Revision, size and orientation first | Leave measurement and contact faces clean. A test piece can carry its branding in the guide. |

Use **FENIX** for the brand and **FENIX Talon**, **FENIX Rise** or **FENIX Glide** for product names in prose. The maker’s signature has its own capitalization. Keep identifiers and revision codes separate from the artwork.

The brand line is **Create. Organize. Evolve.** Reserve **Plan. Print. Repeat.** for the printer tracker. Neither line needs to appear on every part.

## 2. Preserve the original artwork

- **Phoenix.** Version E has a warm amber wing on the viewer’s left, an electric blue wing on the right and a white center. Keep the square proportions, crown, wing tips and lower point intact. Never mirror the finished mark, swap the wings, stretch it or generate a replacement bird.
- **Wordmark.** Use the supplied angular lettering in `wordmark.svg`. Its viewBox is 132 × 22, a 6∶1 ratio. Preserve the cutouts, spacing and split strokes. Use Geist for the accompanying product name.
- **Physical relief.** The folded-wing engraving on Vault V3 is a product-specific CAD design. Reuse its source when continuing that family. The full-color phoenix is screen artwork. The original handoff’s `logo.svg` wraps a bitmap and contains no cutting paths.
- **Missing artwork.** Continue the geometry and reserve a clear area for the mark. State which source is missing. Do not pass off a placeholder, generic flame or typed substitute as finished artwork.

## 3. Sign the object

The exact signature is **Forged by Fenix™**. Preserve the space between words, the lowercase “by” and the raised ™. Use the supplied outlined SVG for new engravings. Preserve existing geometry on legacy designs unless the revision calls for a change.

1. Choose a flat, hidden surface on the main part. Prefer the underside, then the rear, then a concealed interior face. One signature per assembled object is usually enough.
2. Recess the artwork in the base material by default. Scale both axes together. The original SVG is **66.018 × 7.840 mm**. Check the dimensions after importing it into CAD.
3. Keep the recess clear of seals, rails, mating faces, flexures, screw seats, thin walls, grip pads and adhesive footprints. Inspect a cross-section through the deepest cut. If the part lacks a suitable face, move the signature to a companion piece or the guide.
4. Read the lettering from the finished object’s viewing side. A face-down part can look correct from the wrong side in CAD. Check the actual underside or rear view after export.
5. Check the sliced paths at final scale. Look for filled letter openings, disappearing strokes, a missing ™ and first-layer smearing. For a new size or finish, print a small patch in the same orientation and material before committing a large part.

**Vault V3 reference.** Its body uses a 74 mm wide signature recessed 0.40 mm. Its lid pairs a folded-wing relief with a 72 mm wide wordmark. These are dimensions from the model. Choose the depth and width again for a different wall, nozzle, layer height or surface finish. No universal minimum has been established.

## 4. Make the product family recognizable

Use the following as design defaults for new work.

- Repeat a small number of edge treatments and align reveals, pulls and label openings. Let the shape of a scoop, tab or latch show where to touch.
- Start with a quiet body color. Use contrast where it helps someone pick a part, find a control or read a label. A single-color, recessed mark is a complete treatment.
- Keep the screen palette independent of filament choices. Use the owner’s actual material and color request. Avoid adding a filament change solely to reproduce a digital glow.
- Use words, dots or tactile differences alongside color when a choice affects fit or assembly. Keep these cues consistent across revisions.

| Family | Detail to preserve | What it communicates |
| --- | --- | --- |
| **Talon** · spool clips | The phoenix sits beside one, two or three dots for S, M or L. | The dots encode jaw size. Each size can appear in multiple colors. |
| **Rise** · clip storage | Keep the retrieval area open and leave the bottom grip footprint clear. | The holder organizes Talon clips. A rear signature can stay visible when the holder is turned over. |
| **Glide** · drawer slides | The scoop is the handhold. Preserve the black-and-white treatment when continuing G1. | The opening and removable stops do the work. The optional flame and badge are decorative. |
| **Vault** · spool case | Keep the lid artwork, replaceable material badge and hidden signature in separate areas. | A user can change the spool identification without changing the permanent branding. |

**Naming collision.** “Vault” also appears on a cabinet system. Qualify it as **Vault · Spool** or **Vault · Cabinet** in search results and review notes. Check the product and revision before borrowing artwork, dimensions or hardware. Keep existing source filenames intact.

## 5. Use Night Shift for digital work

| Role | Color | Use |
| --- | --- | --- |
| Window / graphite | `#080809` / `#0F0F10` | Background and workspace |
| Surface / raised | `#151517` / `#1B1B1D` | Panels and selected details |
| Border | `#2B2B2E` | Quiet separation |
| Porcelain / secondary | `#F5F5F3` / `#BCBCC0` | Main text and secondary copy |
| Orange / flame | `#FF6B2C` / `#FF8A3B` | Primary action with dark text, warm emphasis |
| Ice / sky | `#57C9FF` / `#269CFF` | Cool emphasis and selected details |

Use **Geist** for titles and body text and **Geist Mono** for dimensions, part IDs and revisions. The digital reference uses 30 px titles, 18 px section headings, 14 px body text and 11–13 px short labels. Retain the font licenses when bundling fonts. Limit glow to a focal point and pair status colors with text.

### Product images and print guides

- Show the actual part, its orientation and the feature under discussion. Use a close-up for a latch, rail or engraving. Include the reverse view when the signature needs review.
- Label a concept, CAD render, slicer preview or physical print accurately. Identify optional hardware and styling that the exported geometry omits.
- For paper, use a white page, dark text and linework that survives grayscale. Put the product, revision and prototype status at the top. Lead with the first file to print and the observable result that allows the next step.
- Keep claims tied to the tested revision. An overlapping rim alone does not establish airtightness. A moving drawer in a render does not establish a load rating.

## 6. Verify the source files

These are filenames in the original FENIX handoffs, independent of the repository layout. Match the artwork before modifying a production model. The checksums identify the original bytes. If a file differs, inspect the change before replacing the master.

| Original source | Contents |
| --- | --- |
| `FENIX-Handoff.zip` → `FENIX-Handoff/brand/` | `FENIX.png` (1254 × 1254), `phoenix-hd.webp`, `fenix.webp` and `wordmark.svg` |
| Same handoff → `theme/` and `fonts/` under `FENIX-Handoff/` | Night Shift tokens, CSS, Geist, Geist Mono and both licenses |
| `Forged_by_Fenix.svg` | Outlined maker’s signature with the trademark glyph |
| `FENIX_Vault_V3_One_Case.zip` → `source/` | `vault3.py` defines the lid relief and engraving placement. The `brand/` folder contains matching wordmark and signature vectors. |

<details>
<summary>Original asset checksums · SHA-256</summary>

```text
c64534a5702504475ff8a8e251daf3304f4452d922fb194e32b9b3efd97dbdcc  FENIX.png
b96a5271e6356a650c6b842e38e84afc1599dbe50c29a38803ec1e0c92fbea91  wordmark.svg
7fdbc2571fb448d0dc70a4220ee88e8978e89f890ee357fd930c5fdc4cc03194  Forged_by_Fenix.svg
```

The standalone `FENIX-Logo.png` and the handoff’s `FENIX.png` are byte-identical.

</details>

## 7. Review before release

For a branding review, report the part and revision, chosen artwork, placement, checks completed and any open question. Mark unavailable checks as pending. Keep the note short.

- [ ] The product family and revision match the requested design.
- [ ] The correct artwork is readable in the final viewing orientation.
- [ ] The signature has a suitable hidden location or a documented alternative.
- [ ] Labels, moving parts, fit surfaces and wall thickness remain functional.
- [ ] The preview agrees with the exported part. Optional details are identified.
- [ ] The review distinguishes CAD inspection, sliced paths and physical results.

**Example review note**  
Vault · Spool / V3 — The CAD source places a 74 mm signature inside the body. The wordmark and signature match the original vectors. Slicer legibility and a physical impression still need confirmation.
