# Springs, clicks and feeders

**Settled by Matt's prints:** nothing yet. These are published starting values.

| Need | Use |
| --- | --- |
| Move or feed a stack | Gravity first |
| Steady push over a short travel | Metal compression spring, long and soft, squeezed only a little |
| The same push over a long travel | Constant-force spring |
| Small return or grip | Printed arm, with the sums on the [latches page](latches.md) |
| Clear click, many thousand times | Bought ball plunger |

- **Compression spring.** Rate is G × d⁴ ÷ (8 × D³ × n): wire d, mean coil D (outside minus d), active coils n (total minus 2 for closed ends), G 79,000 N/mm² for music wire or 69,000 for 302 stainless. Work between 20% and 80% of its travel. Guide it when the free length is over 4 × D. Quote no force without measured spring data.
- **Constant-force spring.** It reaches full force after pulling out 1.25 × the drum diameter. Keep 1.5 turns on the drum at full travel. Make the drum 10–20% bigger than the coil's own inside diameter, and guide a long strip so it cannot twist.
- **Printed spring.** Let it rest straight, because plastic held bent goes slack. Even lightly loaded, keep PLA below about 30 °C and PETG below 50 °C. Never use fibre-filled filament.
- **Several thin fingers** grip things of varying size better than one stiff one.

## Feeding from a stack

- Pitch is (stack height − height of one) ÷ (count − 1). Measure a counted stack.
- Design the release around the lip: hold the next one by its rim while the first leaves. Allow for the variation Matt measured.
- The follower must not tilt. Use the jam rule on the [slides page](slides.md).
- Work out the push at full and at nearly empty. The full stack must not release two, and the last one must still move.

**Test piece:** the release end with ten real items. Pass: 20 in a row, one at a time, from a full stack and from the last five.
