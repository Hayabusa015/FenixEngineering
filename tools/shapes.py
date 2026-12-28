"""Shapes that are slow or risky to draw from scratch. In part.py: from shapes import hinge, thread, gear, rack

Millimetres. Each prints as it comes, without supports. The pages in mechanisms/ say when to use which.
Old revisions rebuild with this file, so never change what an existing call makes. Add an option instead.
"""
import math

from build123d import *

ROOT2 = math.sqrt(2)
WALL = 1.2                                        # least plastic left around a pin or cone
FOOT = 0.5                                        # clears first-layer spread
CREST, FLANK = 0.075, 0.35                        # of a thread's pitch: half its flat top, and one side
UP = (Align.CENTER, Align.CENTER, Align.MIN)
PLAIN = False                                     # tools/cad.py draws threads and slanted teeth plain


def hinge(length, radius=4.0, gap=0.4, knuckles=5, pin=0, reach=None, bed=None):
    """Knuckles for two parts that lie open side by side. Returns (fixed, moving).

    The axis is X through the origin. Add `fixed` to a wall at y = -reach and `moving` to one at
    y = reach (radius + gap + 0.5 unless given). Both parts close on z = 0: Rot(X=angle) swings the
    moving one from 0, open flat as printed, to 180, closed.
    pin: 0 turns on cones and prints in place; name both parts in TOGETHER. Otherwise the diameter of a
    metal pin, held 0.1 per side in the fixed knuckles and free by 0.3 in the moving ones.
    bed: height of the axis above the print bed. Two flat leaves: radius. Box and lid: their depth.
    """
    reach, bed = reach or radius + gap + 0.5, bed or radius
    each = (length - (knuckles - 1) * gap) / knuckles
    cone, tip = radius - WALL - (ROOT2 - 1) * gap, 0.5            # radius at the root and the end
    deep = cone - tip
    if knuckles % 2 == 0 or knuckles < 3:
        raise ValueError("hinge: use 3, 5 or 7 knuckles, so the fixed part holds both ends")
    if pin and radius < (pin / 2 + 0.3) * ROOT2 + 0.8:
        raise ValueError(f"hinge: a {pin:g} pin needs radius {(pin / 2 + 0.3) * ROOT2 + 0.8:.1f} or more")
    if not pin and (deep < 1 or each < 2 * (deep + gap) + WALL):
        raise ValueError(f"hinge: {each:.1f} long knuckles cannot hold cones for radius {radius:g}. Use radius 3 "
                         f"or more and knuckles of {2 * (deep + gap) + WALL:.1f} or more")

    def outline(way):
        """Barrel and an arm to the wall, seen along the axis. The arm's underside slopes 45 degrees."""
        side = radius / ROOT2
        arm = make_face(Polyline((-way * side, -side), (way * reach, -reach - radius * ROOT2),
                                 (way * reach, -gap / 2), (0, -gap / 2), close=True))
        above = Rectangle(4 * reach, bed + radius, align=(Align.CENTER, Align.MIN))
        return (Circle(radius) + arm) & (Pos(0, -bed) * above)

    def hole(size):
        """Round hole with a pointed 45 degree roof."""
        side = size / ROOT2
        return Circle(size) + make_face(Polyline((-side, side), (0, size * ROOT2), (side, side), close=True))

    sides = {-1: [], 1: []}
    for i in range(knuckles):
        way, start = 1 if i % 2 else -1, i * (each + gap) - length / 2
        shape = outline(way) - hole(pin / 2 + (0.3 if i % 2 else 0.1)) if pin else outline(way)
        knuckle = extrude(Plane.YZ.offset(start) * shape, each)
        for out, x in ((-1, start), (1, start + each)):
            if abs(x) > length / 2 - 0.01:
                continue                          # the hinge's own ends stay flat
            relief = Polyline((-FOOT, 0), (FOOT, 0), (0, FOOT), close=True)
            knuckle -= extrude(Pos(x, 0, -bed) * Plane.XZ * make_face(relief), 2 * reach, both=True)
            if not pin and i % 2:                 # moving knuckles carry the cones
                knuckle += Pos(x, 0, 0) * Rot(Y=90 * out) * Cone(cone, tip, deep, align=UP)
            elif not pin:                         # fixed ones carry the seats, one gap away all round
                knuckle -= Pos(x + out * gap, 0, 0) * Rot(Y=-90 * out) * Cone(
                    cone + ROOT2 * gap, tip + (ROOT2 - 1) * gap, deep + gap, align=UP)
        sides[way].append(knuckle)
    return tuple(Part(children=sides[way]) for way in (-1, 1))


def thread(diameter, pitch, length, gap=0, starts=1):
    """Coarse screw thread with flanks that need no support, standing on z = 0. Print it upright.

    gap=0 is the screw or jar neck, its free end chamfered. With a gap per side it is the shape to
    subtract for the nut or lid, whose mouth is at z = 0 and flared so the two find each other. Made in
    the same place they mate. For a hole right through, make it longer than the part. Two or three
    starts close a lid in fewer turns. Right-handed: turning by Rot(Z=a) lifts pitch * starts * a / 360.
    """
    outer, depth = diameter / 2 + gap, 0.3 * pitch
    core, low, turn = outer - depth, -pitch if gap else 0, 360 / starts
    if PLAIN:
        return Pos(0, 0, low) * Cylinder(outer, length - low, align=UP)

    def at(radius, angle):
        return radius * math.cos(math.radians(angle)), radius * math.sin(math.radians(angle))

    # A thread is its own cross section, twisted as it rises.
    edges = []
    for i in range(starts):
        a = i * turn
        edges += [ThreePointArc(*[at(outer, a + part * turn) for part in (-CREST, 0, CREST)]),
                  Spline(*[at(outer - depth * k / 12, a + (CREST + FLANK * k / 12) * turn) for k in range(13)]),
                  ThreePointArc(*[at(core, a + part * turn) for part in (0.5 - CREST, 0.5, 0.5 + CREST)]),
                  Spline(*[at(core + depth * k / 12, a + (0.5 + CREST + FLANK * k / 12) * turn) for k in range(13)])]
    rise = length - low
    shape = Pos(0, 0, low) * Solid.extrude_linear_with_rotation(
        make_face(edges).face(), (0, 0, 0), (0, 0, rise), rise / pitch * turn)
    if gap:
        return shape + Rot(Z=200) * Pos(0, 0, -0.3) * Cone(outer + 0.6, core - 0.3, depth + 0.9, align=UP)
    end = make_face(Polyline((core - 0.3, length + 0.3), (outer + 0.3, length - depth - 0.3),
                             (outer + 0.3, length + 0.3), close=True))
    return shape - Rot(Z=200) * revolve(Plane.XZ * end, Axis.Z)


def gear(teeth, module, width, play=0.1, angle=20, helix=0):
    """Involute gear standing on z = 0, one tooth pointing along X. Cut the bore yourself.

    play thins each tooth at the pitch circle, so two gears made with 0.1 have 0.2 between them.
    angle: 20 needs 17 teeth or more, 25 needs 11. Both gears use the same one.
    helix: 15 to 30 makes a herringbone, quieter and self-centring. Its partner uses the negative.
    Gear 2 sits at x = module * (teeth1 + teeth2) / 2, turned by 180 + 180 / teeth2.
    """
    if teeth < round(2 / math.sin(math.radians(angle)) ** 2):
        raise ValueError(f"gear: {teeth} teeth at {angle:g} degrees would be undercut")
    pitch, slope = module * teeth / 2, math.radians(angle)
    base, tip, root = pitch * math.cos(slope), pitch + module, pitch - 1.25 * module

    def half(radius):
        """Half the angle one tooth spans at this radius."""
        a = math.acos(min(base / radius, 1))
        return math.pi / 2 / teeth - play / 2 / pitch + math.tan(slope) - slope - math.tan(a) + a

    def at(radius, a):
        return radius * math.cos(a), radius * math.sin(a)

    start, edges = max(base, root), []
    radii = [start + (tip - start) * k / 8 for k in range(9)]
    for i in range(teeth):
        a, after = math.tau * i / teeth, math.tau * (i + 1) / teeth
        up = [at(r, a - half(r)) for r in radii]
        down = [at(r, a + half(r)) for r in reversed(radii)]
        foot, following = at(root, a + half(start)), at(root, after - half(start))
        edges += [Spline(*up), ThreePointArc(up[-1], at(tip, a), down[0]), Spline(*down),
                  ThreePointArc(foot, at(root, (a + after) / 2), following)]
        if start > root:
            edges += [Line(down[-1], foot), Line(following, at(start, after - half(start)))]
    face = make_face(edges)
    if PLAIN or not helix:
        return extrude(face, width)
    twist = math.degrees(math.tan(math.radians(helix)) * width / 2 / pitch)
    lower = Solid.extrude_linear_with_rotation(face.face(), (0, 0, 0), (0, 0, width / 2), twist)
    return lower.fuse(mirror(lower, about=Plane.XY.offset(width / 2)), glue=True)


def rack(teeth, module, width, back=3, play=0.1, angle=20):
    """Straight gear along X. Teeth point to +Y, their pitch line is y = 0 and one tooth is at x = 0.

    back is the solid strip behind the teeth. A gear on it sits at y = module * gear teeth / 2, turned by
    180 / gear teeth - 90. One turn of the gear moves the rack pi * module * gear teeth.
    """
    pitch, slope = math.pi * module, math.tan(math.radians(angle))
    foot, points = -1.25 * module, []
    for i in range(teeth):
        x = (i - teeth // 2) * pitch
        wide, narrow = (pitch / 2 - play) / 2 - foot * slope, (pitch / 2 - play) / 2 - module * slope
        points += [(x - wide, foot), (x - narrow, module), (x + narrow, module), (x + wide, foot)]
    left, right = points[0][0] - pitch / 4, points[-1][0] + pitch / 4
    outline = [(left, foot - back), (left, foot), *points, (right, foot), (right, foot - back)]
    return extrude(make_face(Polyline(*outline, close=True)), width)
