# Hinges

**Settled by Matt's prints:** nothing yet. These are published starting values.

| Need | Use |
| --- | --- |
| Lid or small door, nothing to buy | Knuckles printed in place |
| Heavy, long, or used many times a day | Knuckles on a 3 mm steel rod or a nail |
| Light lid whose halves print apart | The same on 1.75 mm filament, ends melted flat |
| Folds a few dozen times, or prints in TPU | Bending strip |
| Stays where you leave it | A screw and lock nut as the pin, squeezing the knuckles. Printed friction fades as plastic creeps |

## Knuckles, ready-made

This is the whole call, so leave `tools/shapes.py` closed.

```python
from shapes import hinge
R, GAP, LONG, N = 4, 0.45, 60, 5                                     # N knuckles
fixed, moving = hinge(LONG, radius=R, gap=GAP, knuckles=N, pin=0, bed=DEPTH)
PARTS = {"base": base + fixed, "lid": Rot(X=180) * (lid + moving)}   # modelled open, drawn closed
PRINT = {"lid": Rot(X=-180)}                                         # back to open for the printer
TOGETHER = {"case": ["base", "lid"]}                                 # printed in place: one piece
MOTION = [{"lid": Rot(X=-a)} for a in range(20, 181, 20)]            # from closed to open
NOTE = (f"Hinge: {N} knuckles Ø{2 * R:g} × {(LONG - (N - 1) * GAP) / N:.2f}, {GAP} apart, on 45° cones "
        f"Ø{2 * (R - 1.2 - 0.414 * GAP):.1f} to Ø1. Seats clear them by {GAP} all round.")   # text on both sheets
```

- The axis is X through the origin. Model both halves open and side by side with their closing faces at z = 0. The base's wall stands at y = -(radius + gap + 0.5), the lid's at the same distance on the other side.
- `bed` is how far the print bed lies below the axis: the depth of a box, or the radius for two flat plates.
- The arms run 45° down the outside of both walls for reach + 1.4 × radius, about 11 here. Keep that strip clear, and leave a finger lip on the far side.
- `pin=0` turns on cones that need no support. `pin=3` leaves holes for a 3 mm rod; print the halves apart and leave out `TOGETHER`.
- Use three knuckles for a short hinge, five for a long lid, radius 3–4.
- Printed in place, the gap per side is 0.40 in PLA (0.30–0.35 on a tuned printer) and 0.45–0.50 in PETG.

## What goes wrong

- **Fused.** Free it with one firm, even twist. If it still sticks, add 0.05 to the gap.
- **Levered off.** A lid forced past its end pries the knuckles apart. Stop it first: the table, or a lip that lands.
- **Pulled apart.** Layers part first. Where a lid gets yanked, make the hinge longer.

## Bending strip

Make it 0.4–0.6 thick and at least two layers, or 0.6–1.2 in TPU. Its length across the fold is π × the fold radius. Round both ends by 1.5. Print it standing with the fold line upright, so every layer wraps the bend. Published FDM tests failed after 25–30 folds. PETG is claimed to last hundreds and TPU tens of thousands.

## Test piece

Two small plates on a short hinge with the real gap, in the real material. Pass: frees with one twist, then 50 full swings with no crack.

```python
one, two = hinge(25, radius=R, gap=GAP, knuckles=3)
plate = Pos(0, R + GAP + 8, -R / 2) * Box(25, 15, R)  # its edge on the arms, its top at z = 0
TESTS = {"test-fixed": Rot(Z=180) * plate + one, "test-moving": plate + two}
TOGETHER["test"] = ["test-fixed", "test-moving"]      # already open, so PRINT needs nothing
```
