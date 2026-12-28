# Threads, gears and things that turn

**Settled by Matt's prints:** nothing yet. These are published starting values.

| Need | Use |
| --- | --- |
| Lid, clamp or adjuster, M8 size and up | Printed `thread` on both parts |
| Smaller thread | Metal screw with a nut or insert |
| Trade speed for force, or link two shafts | `gear` |
| Turn a knob, move something straight | `gear` and `rack` |
| Spin freely under load | 608 bearing |
| Turn a tray or display by hand | Ring of loose balls |
| Turn one way only | Ratchet |
| Point anywhere | Ball joint |

These are the whole calls, so leave `tools/shapes.py` closed. Prove them with `MOTION`; `FITS` cannot measure teeth. The sheets draw them plain, so write the rest in a note:

- Thread: diameter × pitch, starts, right-hand, depth 0.3 × pitch, flats at crest and root 0.15 × pitch.
- Gear: teeth, module, pressure angle, pitch diameter (module × teeth), width, helix, and 0.1 taken off each tooth for play.

## Thread

```python
from shapes import thread
jar = thread(30, 3, 9) + body                        # diameter, pitch, length; stands on z = 0, body below
lid = Cylinder(18, 12, align=(Align.CENTER, Align.CENTER, Align.MIN)) - thread(30, 3, 10, gap=0.25)
PRINT = {"lid": Rot(X=180)}                          # closed end on the bed
MOTION = [{"lid": Pos(0, 0, 3 * a / 360) * Rot(Z=a)} for a in (90, 360)]   # turning lifts it
```

Both are made where they mate. `starts=2` closes in half the turns and lifts twice as far per turn. Use pitch 2–4 and two or three turns for a lid, layers of 0.2 or less, and 0.15–0.30 per side between printed parts. Against metal, put the whole gap on the printed side. A thread does not seal, so add a gasket. It holds a load by itself while pitch × starts ÷ (3.14 × diameter) stays under 0.09.

## Gear and rack

```python
from shapes import gear, rack
small, big = gear(17, 1.5, 8), Pos(1.5 * (17 + 40) / 2, 0, 0) * Rot(Z=180 + 180 / 40) * gear(40, 1.5, 8)
bar = rack(20, 1.5, 8)       # teeth to +Y; its gear: Pos(0, 1.5 * 17 / 2, 0) * Rot(Z=180 / 17 - 90) * small
```

- The call takes teeth, module and width. Use module 1.5–2, never under 1. Have 17 teeth or more, or 11 with `angle=25` on both.
- Pairs come with 0.2 of play. `helix=20` with a partner at `helix=-20` runs quieter and stays centred.
- One turn moves a rack π × module × teeth. Tooth counts with no common factor wear evenly. Print flat.
- Give the shaft a flat, a hexagon or a key. Friction alone slips.

## Bearings, turntables, ratchets, ball joints

- **608 bearing:** 8 × 22 × 7. Print rings of 22.0, 22.1 and 22.2 first and start at 22.1. The lip behind it opens 19 so it touches only the outer ring, and a shaft shoulder stays under 11.5. Print the pocket opening up, wall 3.
- **Plain shaft:** 0.3–0.35 per side, in two different plastics or on metal.
- **Turntable:** 6 mm airsoft or 6.35 steel balls in facing grooves, with the plates 2 apart. The smallest is about 26 across and 11 thick.
- **Ratchet:** undercut the drive face up to 5°, so load pulls the pawl in. Keep the pawl short and thick: 20 × 6 × 3 in PETG bends 0.2 under 20 N, and 12 long only 0.04. Play over 0.1 skips teeth.
- **Ball joint:** ball 5 or more, gap 0.2–0.4, socket wall 1.0–1.8, mouth narrower than the ball.

**Test piece:** two turns of the real thread, two gears on a plate with nails for shafts, or the bearing rings. Pass: turns by finger with no tight spot after 50 turns.
