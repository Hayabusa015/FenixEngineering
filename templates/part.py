"""Example box with a drop-in lid, for tools/cad.py. Copy it beside revision.json as part.py.

Model in assembly position, millimetres, Z up. The origin is the datum that fits are measured from.
An existing model works too: PARTS = {"body": import_step("body.step")}
"""
from build123d import *

# Parameters. Say where each comes from: measured, assumed or derived.
INSIDE = (50.0, 30.0, 20.0)     # measured: the item it holds, plus its clearance
WALL = 1.8                      # assumed: about four lines from a 0.4 mm nozzle
FLOOR = 1.6                     # assumed: eight 0.2 mm layers
CORNER = 3.0                    # assumed: outside radius, the inside follows
GAP = 0.25                      # assumed: per side, sliding, not calibrated
LIP = 4.0                       # assumed: how far the lid reaches in
FOOT = 0.4                      # assumed: chamfer against first-layer spread
HOLE, HOLE_X = 3.4, 15.0        # M3 clearance hole, distance from centre
TOP = FLOOR + INSIDE[2]


def block(size, z, radius):
    """Rounded block standing on z."""
    shape = Pos(0, 0, z) * Box(*size, align=(Align.CENTER, Align.CENTER, Align.MIN))
    return fillet(shape.edges().filter_by(Axis.Z), radius)


outside = (INSIDE[0] + 2 * WALL, INSIDE[1] + 2 * WALL)
body = block((*outside, TOP), 0, CORNER)
body = chamfer(body.faces().sort_by(Axis.Z)[0].edges(), FOOT)
body -= block(INSIDE, FLOOR, CORNER - WALL)
for x in (-HOLE_X, HOLE_X):
    body -= Pos(x, 0, 0) * Cylinder(HOLE / 2, 3 * FLOOR)

lip = (INSIDE[0] - 2 * GAP, INSIDE[1] - 2 * GAP)
lid = block((*outside, WALL), TOP, CORNER) + block((*lip, LIP), TOP - LIP, CORNER - WALL)

PARTS = {"body": body, "lid": lid}
corner = Pos(outside[0] / 2, outside[1] / 2, TOP) * Box(40, 40, 16)
TESTS = {"test-body": body & corner, "test-lid": lid & corner}  # small pieces of the real parts, own 3MF
PRINT = {"lid": Rot(X=180), "test-lid": Rot(X=180)}       # turn from the drawn position to print
TOGETHER = {}                                             # {"case": ["body", "lid"]}: one print, kept in place
FITS = [("lid", "body", "X", GAP), ("lid", "body", "Y", GAP)]   # part, in what, axis (or +X, -X), per side
REFERENCE = {}                                            # solids of real objects, checked for clashes
MOTION = [{"lid": Pos(0, 0, z)} for z in (2, 4, 8)]       # each step: what moved, as a position or new solid
MATERIAL = "PETG"
HARDWARE = [("M3 × 8 screw", 2)]
EXPLODE = {"lid": (0, 0, 18)}                             # moves parts on the assembly sheet only
ASSEMBLY = ["Screw the body down, then press the lid in."]


def on_corner(size, radius, z):
    """Middle of a block's rounded corner, where a radius note points."""
    return (size[0] / 2 - 0.293 * radius, size[1] / 2 - 0.293 * radius, z)


# Overall sizes are added for you. dims: view, axis, from, to, extra text. notes: view, point, text.
SHEETS = {
    "body": {
        "views": ["front", "top"],                        # default: front, right, top. Also back, left, bottom
        "section": ("XZ", 0),                             # plane and position; or "YZ", "XY"
        "detail": ("section", (INSIDE[0] / 2 + WALL / 2, 0, TOP - 3), 4, 4),  # view, centre, radius, times
        "dims": [
            ("detail", "X", (INSIDE[0] / 2, 0, TOP), (outside[0] / 2, 0, TOP)),
            ("section", "X", (-INSIDE[0] / 2, 0, TOP), (INSIDE[0] / 2, 0, TOP), "FIT"),
            ("section", "Z", (-outside[0] / 2, 0, 0), (-INSIDE[0] / 2, 0, FLOOR)),
            ("top", "X", (-HOLE_X, 0, 0), (HOLE_X, 0, 0)),
            ("top", "Y", (0, -INSIDE[1] / 2, TOP), (0, INSIDE[1] / 2, TOP), "FIT"),
        ],
        "notes": [
            ("top", on_corner(outside, CORNER, TOP), f"4× R{CORNER:g} OUTSIDE, R{CORNER - WALL:g} INSIDE"),
            ("top", (HOLE_X + HOLE / 2, 0, 0), f"2× Ø{HOLE:g} THRU"),
            ("front", (outside[0] / 2, 0, FOOT / 2), f"{FOOT:g} × 45° ALL ROUND"),
        ],
        "text": ["FIT sizes mate with the lid. Print the fit test first."],
    },
    "lid": {
        "views": ["front", "bottom"],                     # the bottom view goes below the front
        "hidden": False,                                  # no dashed lines, when they only add clutter
        "dims": [
            ("front", "X", (-lip[0] / 2, 0, TOP - LIP), (lip[0] / 2, 0, TOP - LIP), "FIT"),
            ("front", "Z", (0, 0, TOP - LIP), (0, 0, TOP)),
            ("bottom", "Y", (0, -lip[1] / 2, TOP - LIP), (0, lip[1] / 2, TOP - LIP), "FIT"),
        ],
        "notes": [("bottom", on_corner(outside, CORNER, TOP), f"4× R{CORNER:g}, LIP R{CORNER - WALL:g}")],
    },
}
