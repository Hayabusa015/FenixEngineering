# Print engineering

**Read first:** [standards/brand.md](../standards/brand.md). Apply its checks on sliced signature paths, small marks and test patches.

**Inputs:** exported geometry, material, [printer profile](../profiles/p2s.json) and critical faces.

**Decide**
- Orientation for strength, fit surfaces and signature legibility
- Support locations and faces that must stay support-free
- Plate plan, starting with the smallest test, and overrides to the profile

**Deliver:** orientation, supports, plates, settings and printer checks. State whether a slicer ran. Give time and filament only from that slice.
