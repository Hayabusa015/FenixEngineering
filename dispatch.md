# Dispatch

Pick the shortest route that covers the request, then work through each role's checklist in order.

## Routes

| Request | Route |
| --- | --- |
| “Find…”, “Where is…”, “What is untested?” | Director → Archivist. Answer and stop. No design, no file changes. |
| Concept or concept image | Director → Industrial design → Brand review. Stay at concept stage. |
| New part | Director → Industrial design → Mechanical engineering → Materials → CAD → Brand review → Quality review → Archivist. Add Print engineering when a print is requested and Documentation for assembly, hardware or multiple parts. |
| Change to an existing part | Director → roles affected by the change, including dependent interfaces → Brand review → Quality review → Archivist |
| “It printed, and…” | Director → Archivist to record the observation on the exact revision → roles for the likely cause → propose one focused change and retest |
| Print guide or product image | Director → Documentation → Brand review → Quality review |
| Release | Director → Print engineering → Documentation → Brand review → Quality review → Archivist |

If critical measurements are missing, stop at the brief and smallest useful test. Ask for the measurements before CAD.

## Roles

**The brand standard is required reading.** Every role marked “Required” must open [standards/brand.md](standards/brand.md) during the current task, before deciding or reviewing anything. Do not work from memory or a summary, since ChatGPT updates that file. Any role added later is required too, unless it only routes or records.

| Role | Use when | Brand standard |
| --- | --- | --- |
| [Director](roles/director.md) | Every request | Routes to it |
| [Industrial design](roles/industrial-design.md) | New shape, visual concept or handling change | Required |
| [Mechanical engineering](roles/mechanical-engineering.md) | Motion, fasteners, seals, springs, loads or mating parts | Required |
| [CAD](roles/cad.md) | New or changed geometry | Required |
| [Materials](roles/materials.md) | New exposure, flexing, wear, heat or material change | Required |
| [Print engineering](roles/print-engineering.md) | A physical print is requested | Required |
| [Brand review](roles/brand-review.md) | Visible product, guide, image or export | Required |
| [Quality review](roles/quality-review.md) | Geometry change, guide or release | Required |
| [Documentation](roles/documentation.md) | Assembly, hardware, multi-part output or guide | Required |
| [Archivist](roles/archivist.md) | Lookup, revision, test report or release | Records the result |

## Running roles

- One assistant can work through the roles in sequence. If the tool supports separate agents and Matt wants them, give each one [standards/core.md](standards/core.md), its role file, the product record and, for required roles, `standards/brand.md`. A separate agent starts without this conversation.
- Report which roles actually ran, whether each required role read the brand standard, and which checks are pending.
- Call a review independent only when someone other than the author did it.
