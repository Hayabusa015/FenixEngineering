"""Build, measure and draw a FENIX part.

    python tools/cad.py products/<id>/revisions/<revision>/part.py
    python tools/cad.py products/<id>/revisions/<revision>/part.py --check

The first writes beside the script: STEP, 3MF, a dimensioned drawing (one PDF, plus a PNG of each
sheet) and report.json, and updates the product records. It leaves a printed or approved revision
alone. The second only rebuilds in a temporary folder and compares.
Checks read the exported files back, so they test what gets printed. templates/part.py shows what
a part script contains. The first run installs the pinned CAD packages into .venv-cad.
"""

import argparse
import copy
import hashlib
import itertools
import json
import math
import os
import re
import runpy
import shutil
import subprocess
import sys
import tempfile
import textwrap
import warnings
import zipfile
from pathlib import Path
from xml.etree import ElementTree
from xml.sax.saxutils import quoteattr

import forge

ROOT = Path(__file__).resolve().parent.parent


def run_with_packages():
    """Run this script again from .venv-cad, installing the pinned packages there if they changed."""
    home, wanted = ROOT / ".venv-cad", (ROOT / "tools/requirements-cad.txt").read_text(encoding="utf-8")
    if Path(sys.prefix).resolve() == home.resolve():
        raise                                     # installed, and still will not import
    if sys.version_info < (3, 12):
        sys.exit(f"tools/cad.py needs Python 3.12 or newer, and this is {sys.version.split()[0]}.")
    python, done = home / ("Scripts/python.exe" if os.name == "nt" else "bin/python"), home / "installed.txt"
    if not done.is_file() or done.read_text(encoding="utf-8") != wanted:
        print("Installing the CAD packages into .venv-cad. This happens once.", flush=True)
        try:
            subprocess.run([sys.executable, "-m", "venv", "--clear", str(home)], check=True)
            subprocess.run([str(python), "-m", "pip", "install", "-q", "--disable-pip-version-check", "-r",
                            str(ROOT / "tools/requirements-cad.txt")], check=True)
        except subprocess.CalledProcessError:
            sys.exit("Could not install the CAD packages. Run `python tools/cad.py --help` once with "
                     "internet access, for example in the environment's setup script.")
        done.write_text(wanted, encoding="utf-8")
    sys.exit(subprocess.run([str(python), *sys.argv]).returncode)


try:
    import numpy as np
    from build123d import Box, Compound, GeomType, Location, Pos, export_step, import_step
    from matplotlib import rcParams
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.backends.backend_pdf import PdfPages
    from matplotlib.collections import LineCollection
    from matplotlib.figure import Figure
    from matplotlib.patches import Circle, PathPatch, Polygon
    from matplotlib.path import Path as Outline
    from nanocct.BRepExtrema import BRepExtrema_ShapeProximity
    from nanocct.BRepMesh import BRepMesh_IncrementalMesh
    from nanocct.BRepTools import BRepTools
    from nanocct.IMeshTools import IMeshTools_Parameters
except ImportError:
    if __name__ != "__main__":
        raise
    run_with_packages()

PROFILE = json.loads((ROOT / "profiles/p2s.json").read_text(encoding="utf-8"))
MIN_WALL = 2 * PROFILE["nozzle_diameter"]
STEEP = math.radians(45.2)                        # an underside flatter than this needs help
TOUCH = 0.02                                      # mm, how closely a gap must match its design
FUSES = 0.2                                       # mm, parts printed closer than this become one
EXACT, SMOOTH = 0.01, 0.03                        # mm, how far the printed mesh may stray from the model
MODEL = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"

PAGE_W, PAGE_H, EDGE = 279.4, 215.9, 8.0          # US Letter, landscape. All sheet sizes in mm.
HEADER, FOOTER, TITLE_W = 11.0, 33.0, 112.0
NOTE_ROWS = 7                                     # lines of text beside the title block
PICTURE = 45.0                                    # least room for the picture of the part
FIRST, STEP, CUT_ROOM = 7.0, 6.5, 9.0             # dimension lines, and space for section arrows
TEXT = 9.0                                        # points
SCALES = [10, 5, 4, 2, 1, 1 / 2, 1 / 2.5, 1 / 3, 1 / 4, 1 / 5, 1 / 10, 1 / 20]
# view: (where the viewer stands, up)
VIEWS = {"front": ((0, -1, 0), (0, 0, 1)), "back": ((0, 1, 0), (0, 0, 1)),
         "right": ((1, 0, 0), (0, 0, 1)), "left": ((-1, 0, 0), (0, 0, 1)),
         "top": ((0, 0, 1), (0, 1, 0)), "bottom": ((0, 0, -1), (0, -1, 0)),
         "iso": ((1, -1, 1), (0, 0, 1))}
# cutting plane: (view the section is seen in, view that shows the line, axis, side kept)
CUTS = {"XZ": ("front", "top", 1, 1), "YZ": ("right", "top", 0, -1), "XY": ("top", "front", 2, -1)}
warnings.filterwarnings("error", message="Glyph")     # a missing symbol would print as an empty box
rcParams.update({"font.family": ["DejaVu Sans"], "hatch.linewidth": 0.35, "pdf.fonttype": 42})


# --- Export and measure ----------------------------------------------------

def pieces(group, spec):
    """What lands on the bed: {piece: {part: shape turned for printing}}. Parts named in TOGETHER make one piece."""
    turns, joined = spec.get("PRINT", {}), spec.get("TOGETHER", {})
    piece = {part: name for name, parts in joined.items() for part in parts}
    found = {}
    for n, shape in group.items():
        found.setdefault(piece.get(n, n), {})[n] = turns.get(n, Pos()) * copy.copy(shape)
    return found


def print_pose(parts):
    """One piece with its low corner at the origin. Its parts keep their places."""
    shape = Compound(list(parts.values())) if len(parts) > 1 else next(iter(parts.values()))
    low = shape.bounding_box().min
    return Pos(-low.X, -low.Y, -low.Z) * shape


def mesh(shape):
    """Cover the shape with triangles. Its edges stay within EXACT of the model, and curved faces within SMOOTH."""
    if not BRepTools.Triangulation_s(shape.wrapped, SMOOTH):
        limits = IMeshTools_Parameters()
        limits.Deflection, limits.DeflectionInterior, limits.InParallel = EXACT, SMOOTH, True
        limits.Angle, limits.AngleInterior = 0.3, 0.6
        BRepMesh_IncrementalMesh(shape.wrapped, limits)
    return shape


def write_3mf(path, posed):
    """One object for each piece, side by side. build123d's own export strays too far from large curves."""
    objects, items, x = "", "", 0.0
    for i, (name, shape) in enumerate(posed.items(), 1):
        points, corners = mesh(shape).tessellate(1)               # reads that mesh, face by face
        points, same = np.unique(np.round([tuple(p) for p in points], 4), axis=0, return_inverse=True)
        corners = same.reshape(-1)[np.array(corners)]
        corners = corners[(corners != np.roll(corners, 1, axis=1)).all(axis=1)]
        objects += (f'<object id="{i}" type="model" name={quoteattr(name)}><mesh><vertices>'
                    + "".join('<vertex x="%.4f" y="%.4f" z="%.4f"/>' % tuple(v) for v in points.tolist())
                    + "</vertices><triangles>"
                    + "".join('<triangle v1="%d" v2="%d" v3="%d"/>' % tuple(c) for c in corners.tolist())
                    + "</triangles></mesh></object>\n")
        items += f'<item objectid="{i}" transform="1 0 0 0 1 0 0 0 1 {x:.4f} 0 0"/>'
        x += shape.bounding_box().size.X + 10
    head, types = '<?xml version="1.0" encoding="UTF-8"?>\n', "http://schemas.openxmlformats.org/package/2006/"
    with zipfile.ZipFile(path, "w") as archive:
        for name, text in (
            ("[Content_Types].xml", f'<Types xmlns="{types}content-types">'
             '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
             '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>'
             "</Types>"),
            ("_rels/.rels", f'<Relationships xmlns="{types}relationships"><Relationship Id="model" '
             'Target="/3D/3dmodel.model" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>'
             "</Relationships>"),
            ("3D/3dmodel.model", f'<model unit="millimeter" xml:lang="en-US" xmlns="{MODEL}"><resources>\n{objects}'
             f"</resources><build>{items}</build></model>")):
            # A fixed date, so the same source always gives the same file.
            archive.writestr(zipfile.ZipInfo(name, (2000, 1, 1, 0, 0, 0)), head + text, zipfile.ZIP_DEFLATED)


def read_3mf(path):
    """{name: (triangles as an (n, 3, 3) array, corner numbers)} from the exported file."""
    ns = "{" + MODEL + "}"
    with zipfile.ZipFile(path) as archive:
        name = next(n for n in archive.namelist() if n.endswith(".model"))
        model = ElementTree.fromstring(archive.read(name))
    if model.get("unit") != "millimeter":
        raise ValueError(f"3MF unit is {model.get('unit')}")
    meshes = {}
    for item in model.iter(ns + "object"):
        points = np.array([[float(v.get(a)) for a in "xyz"] for v in item.iter(ns + "vertex")])
        corners = np.array([[int(t.get(a)) for a in ("v1", "v2", "v3")]
                            for t in item.iter(ns + "triangle")])
        if len(corners):
            meshes[item.get("name")] = (points[corners], corners)
    return meshes


def closed(corners):
    edges = np.concatenate([corners[:, [0, 1]], corners[:, [1, 2]], corners[:, [2, 0]]])
    seen = {tuple(e) for e in edges.tolist()}
    return len(seen) == len(edges) and all((b, a) in seen for a, b in seen)


def wall_samples(triangles, rays=1500):
    """Shoot rays inward from random surface points: [(mm to the facing surface, point)]."""
    a, e1, e2 = triangles[:, 0], triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0]
    cross = np.cross(e1, e2)
    area = np.linalg.norm(cross, axis=1)
    longest = np.linalg.norm(triangles - np.roll(triangles, 1, axis=1), axis=2).max(axis=1)
    keep = area > 2 * SMOOTH * longest            # which way a sliver faces means nothing
    a, e1, e2, cross, area = a[keep], e1[keep], e2[keep], cross[keep], area[keep]
    normal = cross / area[:, None]
    rng = np.random.default_rng(0)
    pick = rng.choice(len(a), size=rays, p=area / area.sum())
    u, v = rng.random((2, rays))
    over = u + v > 1
    u[over], v[over] = 1 - u[over], 1 - v[over]
    starts = a[pick] + u[:, None] * e1[pick] + v[:, None] * e2[pick] - 1e-4 * normal[pick]
    corners = np.stack([a, a + e1, a + e2])
    for look in (3.0, 12.0, np.inf):              # thin walls are close by, so look only there first
        low, high, found = corners.min(axis=0) - look, corners.max(axis=0) + look, []
        for start, ray in zip(starts, -normal[pick]):
            near = ((low <= start) & (high >= start)).all(axis=1)
            one, two = e1[near], e2[near]
            p, t = np.cross(ray, two), start - a[near]
            q = np.cross(t, one)
            with np.errstate(divide="ignore", invalid="ignore"):
                scale = 1 / np.einsum("ij,ij->i", one, p)
                s, r = np.einsum("ij,ij->i", t, p) * scale, (q @ ray) * scale
                far = np.einsum("ij,ij->i", two, q) * scale
                hit = (s >= 0) & (r >= 0) & (s + r <= 1) & (far > 1e-6) & (far <= look) & (normal[near] @ ray > 0.9)
            if hit.any():
                found.append((float(far[hit].min()), tuple(start)))
        if found:
            return sorted(found)


def places(samples, apart=10):
    """Thinnest sample of each separate place, so an engraving cannot hide a wall elsewhere."""
    groups = []
    for sample in samples:
        near = [g for g in groups if any(math.dist(sample[1], point) < apart for _, point in g)]
        groups = [g for g in groups if g not in near] + [[*sum(near, []), sample]]
    return sorted(min(g) for g in groups)


def measure(printed, posed, mesh_path):
    """Return ([(level, text)], {piece: figures}) measured on the exported 3MF."""
    found, figures, meshes, bed = [], {}, read_3mf(mesh_path), PROFILE["build_volume"]
    for name, shape in posed.items():
        size = [round(v, 2) for v in shape.bounding_box().size]
        triangles, corners = meshes[name]
        cross = np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])
        area = np.linalg.norm(cross, axis=1) / 2
        volume = float(np.einsum("ij,ij->i", triangles[:, 0], cross).sum() / 6)
        # A small triangle on a curve can tilt a little, so allow for how far the mesh may stray.
        longest = np.linalg.norm(triangles - np.roll(triangles, 1, axis=1), axis=2).max(axis=1)
        tilt = np.arctan2(2 * SMOOTH * longest, 2 * area)
        down = -cross[:, 2] > 2 * area * np.sin(np.minimum(STEEP + tilt, math.pi / 2 - 1e-3))
        on_bed = triangles[:, :, 2].max(axis=1) < 0.02
        contact, steep = float(area[down & on_bed].sum()), float(area[down & ~on_bed].sum())
        walls = wall_samples(triangles)
        wall, thin = walls[0][0], places([w for w in walls if w[0] < MIN_WALL - 0.01])

        problems, solids, wanted = [], len(shape.solids()), len(printed[name])
        if not shape.is_valid or solids != wanted:
            problems.append(("FAIL", f"{solids} solids instead of {wanted}, geometry "
                             f"{'valid' if shape.is_valid else 'broken'}"))
        if not closed(corners) or abs(volume - shape.volume) > max(0.005 * shape.volume, 0.5):
            problems.append(("FAIL", f"3MF mesh is open or differs from the model ({volume:.0f} of "
                             f"{shape.volume:.0f} mm3)"))
        if bed and (size[2] > bed[2] or max(size[:2]) > max(bed[:2]) or min(size[:2]) > min(bed[:2])):
            problems.append(("FAIL", f"larger than the printer's {' x '.join(map(str, bed))} mm"))
        if thin:
            problems.append(("WARN", f"under {MIN_WALL:g} mm as printed: " + ", ".join(
                f"{t:.2f} near ({', '.join(f'{v:.0f}' for v in at)})" for t, at in thin[:6])))
        if steep > 1:
            heights = triangles[down & ~on_bed][:, :, 2]
            problems.append(("WARN", f"{steep:.0f} mm2 steeper than 45 degrees, z {heights.min():.1f} to "
                             f"{heights.max():.1f}: bridge, support or redesign"))
        facts = (f"{' x '.join(f'{v:g}' for v in size)} mm as printed, {shape.volume / 1000:.1f} cm3, "
                 f"thinnest wall {wall:.2f} mm, {contact:.0f} mm2 on the bed")
        for (a, one), (b, two) in itertools.combinations(printed[name].items(), 2):
            gap = one.distance_to(two)
            facts += f", {a} and {b} {gap:.2f} mm apart"
            if gap < FUSES:
                problems.append(("FAIL", f"{a} and {b} would fuse: leave at least {FUSES:g} mm"))
        level = next((k for k in ("FAIL", "WARN") if any(p[0] == k for p in problems)), "PASS")
        found.append((level, "; ".join([f"{name}: {facts}", *(text for _, text in problems)])))
        figures[name] = {"size_as_printed": size, "volume_mm3": round(shape.volume, 1),
                         "thinnest_wall": round(wall, 2), "steep_mm2": round(steep),
                         "bed_contact_mm2": round(contact)}
    return found, figures


def check_step(parts, path):
    back, total = import_step(path), sum(s.volume for s in parts.values())
    same = len(back.solids()) == sum(len(s.solids()) for s in parts.values()) \
        and abs(back.volume - total) <= 0.001 * total
    return ("PASS" if same else "FAIL", f"STEP reads back as {len(back.solids())} solid(s), "
            f"{back.volume / 1000:.1f} of {total / 1000:.1f} cm3")


def overlap(a, b, shift=(0, 0, 0)):
    a = Pos(*shift) * a
    if clear(a, b):
        return 0.0
    common = a & b
    return sum(s.volume for s in common.solids()) if common else 0.0


def clear(a, b):
    """Quick look at the surfaces only, because cutting a thread out of its nut takes a minute."""
    near = BRepExtrema_ShapeProximity(mesh(a).wrapped, mesh(b).wrapped, 0.0)
    near.Perform()
    return near.IsDone() and not near.OverlapSubShapes1().Extent() and not any(
        solid.is_inside(part.vertices()[0].center()) for part, other in ((a, b), (b, a)) for solid in other.solids())


def check_fits(solids, fits):
    """No two solids may overlap, and each declared fit must have its designed free play."""
    found, names = [], list(solids)
    clashes = [(a, b, overlap(solids[a], solids[b])) for i, a in enumerate(names) for b in names[i + 1:]]
    for a, b, volume in clashes:
        if volume > 0.01:
            found.append(("FAIL", f"{a} and {b} overlap by {volume:.2f} mm3"))
    if clashes and not found:
        found.append(("PASS", f"no overlap between {', '.join(names)}"))
    for a, b, axis, gap in fits:
        unit = [float(k == axis[-1]) for k in "XYZ"]
        signs = {"+": [1], "-": [-1]}.get(axis[0], [1, -1])

        def touches(distance, sign):
            return overlap(solids[a], solids[b], [sign * distance * k for k in unit]) > 0.001

        if all(touches(gap + TOUCH, s) and not touches(max(gap - TOUCH, 0), s) for s in signs):
            found.append(("PASS", f"{a} in {b}, {axis}: {gap:g} mm per side as designed"))
            continue
        play = []
        for sign in signs:
            low, high = 0.0, 4 * gap + 2
            for _ in range(9 if touches(high, sign) else 0):
                middle = (low + high) / 2
                low, high = (low, middle) if touches(middle, sign) else (middle, high)
            play.append(f"{high:.2f}" if low < high < 4 * gap + 2 else "no contact")
        found.append(("FAIL", f"{a} in {b}, {axis}: {' and '.join(play)} mm, designed {gap:g} per side"))
    return found


def check_motion(solids, steps):
    """At each step, put what moved in its new place and look for clashes with everything else."""
    hits = []
    for i, step in enumerate(steps, 1):
        moved = {n: to * solids[n] if isinstance(to, Location) else to for n, to in step.items()}
        around = {n: s for n, s in {**solids, **moved}.items() if s is not None}
        for a in [n for n in moved if n in around]:
            shape = around.pop(a)
            volumes = {b: overlap(shape, other) for b, other in around.items()}
            hits += [f"{a} hits {b} by {v:.1f} mm3 at step {i}" for b, v in volumes.items() if v > 0.01]
    if hits or not steps:
        return [("FAIL", "moving: " + ", ".join(hits[:6]))] if hits else []
    names = ", ".join(dict.fromkeys(n for step in steps for n in step))
    return [("PASS", f"{names} clear through {len(steps)} steps of movement")]


# --- Draw ------------------------------------------------------------------

def number(value):
    return f"{value:.2f}".rstrip("0").rstrip(".")


def sample(edge):
    steps = [0, 1] if edge.geom_type == GeomType.LINE else np.linspace(0, 1, 33)
    return [tuple(edge.position_at(float(t))) for t in steps]


def ratio(scale):
    return f"{number(scale)}:1" if scale >= 1 else f"1:{number(1 / scale)}"


def text_width(text, size=TEXT):
    return max(len(line) for line in text.split("\n")) * size * 0.205


def span(a, b, text):
    """A dimension from a to b on paper: (its lowest point, its highest, the middle of its text)."""
    width = text_width(text) + 1
    if b - a > width + 3.5:
        return a, b, (a + b) / 2
    low, high = (a, b) if b - a > 6 else (a - 5, b + 5)      # arrows outside when they do not fit
    return low, high + 0.5 + width, high + 0.5 + width / 2


class View:
    """One projection with its dimensions and notes. Margins are in paper mm."""

    def __init__(self, kind, shape, dims=(), notes=(), cut=None, line=None, detail=None, hidden=True):
        """cut: section plane. line: the cut to mark here. detail: (view, centre, radius, times).

        A detail view enlarges that circle. The view it is taken from marks it with a B.
        """
        self.kind, self.detail = kind, detail
        self.zoom = detail[3] if detail and kind == "detail" else 1
        base = CUTS[cut[0]][0] if cut else detail[0] if self.zoom != 1 else kind
        self.label = {"right": "RIGHT SIDE", "left": "LEFT SIDE", "section": "SECTION A–A",
                      "iso": "NOT TO SCALE"}.get(kind, kind.upper())
        away, up = (np.array(v, float) for v in VIEWS[base])
        across = np.cross(up, away)
        self.across = across / np.linalg.norm(across)
        self.upward = np.cross(away, self.across) / np.linalg.norm(away)
        box = shape.bounding_box()
        reach = 10 * max(1.0, *(abs(v) for v in (*box.min, *box.max)))
        self.hatch = []
        if cut:
            _, _, axis, side = CUTS[cut[0]]
            centre = [0.0, 0.0, 0.0]
            centre[axis] = cut[1] + side * reach / 2
            shape = shape & (Pos(*centre) * Box(reach, reach, reach))
            for face in shape.faces().filter_by(GeomType.PLANE):
                if abs(abs(tuple(face.normal_at())[axis]) - 1) < 1e-6 \
                        and abs(tuple(face.center())[axis] - cut[1]) < 1e-5:
                    self.hatch.append([self.ring(w) for w in (face.outer_wire(), *face.inner_wires())])
        seen, behind = shape.drawing_view(tuple(reach * away), tuple(up), (0, 0, 0))
        self.seen, self.hidden = ([[(p[0] * self.zoom, p[1] * self.zoom) for p in sample(e)] for e in edges]
                                  for edges in (seen, [] if cut or kind == "iso" or not hidden else behind))
        points = np.array([p for path in self.seen + self.hidden for p in path])
        self.low, self.high = points.min(axis=0), points.max(axis=0)
        if detail:
            self.circle = np.array(self.flat(detail[1])), detail[2] * self.zoom
        if self.zoom != 1:
            self.low, self.high = self.circle[0] - self.circle[1], self.circle[0] + self.circle[1]
        self.size = self.high - self.low
        self.holes = {} if kind == "iso" else {
            (round(e.arc_center.X * self.zoom, 3), round(e.arc_center.Y * self.zoom, 3)): e.radius * self.zoom
            for e in sorted((e for e in [*seen, *behind] if e.geom_type == GeomType.CIRCLE and e.is_closed),
                            key=lambda e: e.radius)}

        self.level_dims, self.upright_dims, self.problems = [], [], []
        marks = [np.concatenate([points[:, i], [c[i] + k * r for c, r in self.holes.items() for k in (-1, 0, 1)]])
                 for i in (0, 1)]                 # where something is drawn, across and up
        for _, axis, a, b, extra in dims:
            i = "XYZ".index(axis)
            level = abs(self.across[i]) > 0.99
            if not level and abs(self.upward[i]) < 0.99:
                self.problems.append(f"the {kind} view cannot show a dimension along {axis}")
                continue
            text = " ".join(filter(None, [number(abs(tuple(b)[i] - tuple(a)[i])), extra]))
            ends = sorted((self.flat(a), self.flat(b)), key=lambda p: p[0 if level else 1])
            for end in ends:
                i = 0 if level else 1
                if not self.covers(end) or np.abs(marks[i] - end[i]).min() > 0.01:
                    self.problems.append(f"{kind} view, {text}: nothing is drawn at one end")
            (self.level_dims if level else self.upright_dims).append((ends, text))
        self.notes = sorted(((self.flat(p), text) for _, p, text in notes), key=lambda n: -n[0][1])
        self.problems += [f"{kind} view, note '{text}' points off the part" for p, text in self.notes
                          if not self.covers(p)]

        self.cut = None
        if line:
            _, _, axis, side = CUTS[line[0]]
            point = [0.0, 0.0, 0.0]
            point[axis] = line[1]
            look = [0.0, 0.0, 0.0]
            look[axis] = float(side)
            self.cut = self.flat(point), self.flat(look)
        level_cut = bool(self.cut) and abs(self.cut[1][1]) > 0.5
        self.room = CUT_ROOM if level_cut else 0.0, CUT_ROOM if self.cut and not level_cut else 0.0
        self.place(1.0)

    def place(self, scale):
        """Give each dimension a row at this scale, shortest nearest the part, and set the margins."""
        self.rows, before, after = [], [], []
        for i, dims in enumerate((self.level_dims, self.upright_dims)):
            dims.sort(key=lambda d: d[0][1][i] - d[0][0][i])
            rows, chosen, spans = [], [], [span(*(end[i] * scale for end in ends), text) for ends, text in dims]
            for low, high, _ in spans:
                row = next((k for k, taken in enumerate(rows)
                            if all(low >= b - 1e-6 or high <= a + 1e-6 for a, b in taken)), len(rows))
                if row == len(rows):
                    rows.append([])
                rows[row].append((low, high))
                chosen.append(row)
            self.rows.append(chosen)
            before.append(max([1.0, *(self.low[i] * scale - low for low, _, _ in spans)]) + 1)
            after.append(max([1.0, *(high - self.high[i] * scale for _, high, _ in spans)]) + 1)
        level, upright = (FIRST + STEP * max(rows) + 3 if rows else 2.0 for rows in self.rows)
        self.left = self.room[0] + max(upright, before[0])
        self.right = max(after[0], self.room[0] + (
            11 + max(text_width(t) for _, t in self.notes) if self.notes else 2))
        self.above, self.below = (level, before[1]) if self.kind == "top" else (after[1], level)
        self.above = self.room[1] + max(self.above, after[1])
        self.below = self.room[1] + max(self.below, before[1]) + 5       # and the label

    def covers(self, p):
        return all(self.low - 0.01 <= p) and all(p <= self.high + 0.01)

    def flat(self, point):
        point = self.zoom * np.array(tuple(point), float)
        return float(point @ self.across), float(point @ self.upward)

    def ring(self, wire):
        """A face outline as 2D points, joining its edges end to end."""
        runs = [[self.flat(p) for p in sample(edge)] for edge in wire.edges()]
        ring = runs.pop(0)
        while runs:
            i, flip = min(((i, f) for i in range(len(runs)) for f in (0, 1)),
                          key=lambda c: math.dist(ring[-1], runs[c[0]][-c[1]]))
            run = runs.pop(i)
            ring += (run[::-1] if flip else run)[1:]
        return ring

    def draw(self, ax, x, y, scale):
        """Draw with the lower left corner of the geometry at (x, y) on paper."""
        def at(p):
            return x + (p[0] - self.low[0]) * scale, y + (p[1] - self.low[1]) * scale

        def lines(paths, **style):
            ax.add_collection(clip(LineCollection([[at(p) for p in path] for path in paths],
                                                  snap=False, **style)))

        def clip(artist):
            if self.zoom != 1:
                artist.set_clip_path(Circle(at(self.circle[0]), self.circle[1] * scale,
                                            transform=ax.transData))
            return artist

        if self.detail:
            (cx, cy), radius = at(self.circle[0]), self.circle[1] * scale
            ax.add_patch(Circle((cx, cy), radius, fill=False, edgecolor="0.3", linewidth=0.6))
            if self.zoom == 1:
                ax.text(cx + 0.75 * radius + 1.6, cy + 0.75 * radius + 1.6, "B", fontsize=TEXT + 1,
                        weight="bold", ha="center", va="center",
                        bbox={"facecolor": "white", "edgecolor": "none", "pad": 0.6})
        for rings in self.hatch:
            points, codes = [], []
            for i, ring in enumerate(rings):      # holes run the other way, so they stay empty
                px, py = np.array(ring).T
                turn = np.sum(px * np.roll(py, -1) - np.roll(px, -1) * py) > 0
                ring = [at(p) for p in (ring if turn == (i == 0) else ring[::-1])]
                points += [*ring, ring[0]]
                codes += [Outline.MOVETO, *[Outline.LINETO] * (len(ring) - 1), Outline.CLOSEPOLY]
            clip(ax.add_patch(PathPatch(Outline(points, codes), facecolor="none", edgecolor="0.35",
                                        hatch="/////", linewidth=0)))
        lines(self.hidden, colors="0.45", linewidths=0.6, linestyles=(0, (4, 2.5)))
        lines(self.seen, colors="black", linewidths=1.3, capstyle="round")
        for (cx, cy), radius in self.holes.items():
            reach = radius + 2 / scale
            lines([[(cx - reach, cy), (cx + reach, cy)], [(cx, cy - reach), (cx, cy + reach)]],
                  colors="0.3", linewidths=0.45, linestyles=(0, (10, 2, 2, 2)))

        right, top = x + self.size[0] * scale, y + self.size[1] * scale
        for (ends, text), row in zip(self.level_dims, self.rows[0]):
            offset = self.room[1] + FIRST + STEP * row
            dimension(ax, at(ends[0]), at(ends[1]), top + offset if self.kind == "top" else y - offset,
                      text, upright=False)
        for (ends, text), row in zip(self.upright_dims, self.rows[1]):
            dimension(ax, at(ends[0]), at(ends[1]), x - self.room[0] - FIRST - STEP * row, text, True)

        edge, slot = right + self.room[0] + 10, top + 1
        heights, middles = [4.4 * len(text.split("\n")) for _, text in self.notes], []
        for (point, _), height in zip(self.notes, heights):      # level with their tips, down from the top
            slot = min(slot, at(point)[1] + height / 2)
            if self.room[0] and abs(slot - height / 2 - at(self.cut[0])[1]) < 5:
                slot = at(self.cut[0])[1] - 5 + height / 2       # keep clear of the cutting line
            middles.append(slot - height / 2)
            slot -= height + 1.2
        slot = y
        for i in reversed(range(len(middles))):                  # and none lower than the view
            middles[i] = max(middles[i], slot + heights[i] / 2)
            slot = middles[i] + heights[i] / 2 + 1.2
        for (point, text), middle in zip(self.notes, middles):
            tip = at(point)
            ax.plot([tip[0], edge - 4, edge - 1], [tip[1], middle, middle], color="black", linewidth=0.5)
            arrow(ax, tip, (tip[0] - edge + 4, tip[1] - middle))
            ax.text(edge, middle, text, fontsize=TEXT, va="center", linespacing=1.05)
        label = self.label if self.zoom == 1 else f"DETAIL B, {ratio(scale * self.zoom)}"
        ax.text(x, y - self.below + 0.5, label, fontsize=TEXT - 1.5, color="0.3", va="bottom")
        if self.cut:
            (px, py), look = at(self.cut[0]), np.array(self.cut[1])
            level = abs(look[1]) > 0.5
            ends = [(x - 4, py), (right + 4, py)] if level else [(px, y - 4), (px, top + 4)]
            ax.plot(*zip(*ends), color="black", linewidth=0.9, dashes=(12, 3, 2, 3, 2, 3))
            for end in np.array(ends):
                tip = end + 5 * look
                ax.plot(*zip(end, tip), color="black", linewidth=0.9)
                arrow(ax, tip, look, 1.3)
                ax.text(*(tip + ((0, 2.4 * look[1]) if level else (2.4 * look[0], 0))), "A",
                        fontsize=TEXT + 1, weight="bold", ha="center", va="center")


def arrow(ax, tip, direction, size=1.0):
    d = np.array(direction, float)
    d /= np.linalg.norm(d) or 1
    side, back = np.array([-d[1], d[0]]) * 0.45 * size, np.array(tip) - d * 2.4 * size
    ax.add_patch(Polygon([tip, back + side, back - side], color="black", linewidth=0))


def dimension(ax, a, b, line, text, upright):
    """Extension lines from a and b to a dimension line at the given paper coordinate."""
    if upright:
        a, b = a[::-1], b[::-1]
    out = -1 if line < min(a[1], b[1]) else 1

    def put(u, v):
        return (v, u) if upright else (u, v)

    for u, v in (a, b):
        ax.plot(*zip(put(u, v + out), put(u, line + 1.5 * out)), color="black", linewidth=0.4)
    inside, middle = b[0] - a[0] > 6, span(a[0], b[0], text)[2]
    low, high = (a[0], b[0]) if inside else (a[0] - 5, b[0] + 5)
    ax.plot(*zip(put(low, line), put(high, line)), color="black", linewidth=0.4)
    arrow(ax, put(a[0], line), put(-1 if inside else 1, 0))
    arrow(ax, put(b[0], line), put(1 if inside else -1, 0))
    ax.text(*put(middle, line), text, fontsize=TEXT, ha="center", va="center",
            rotation=90 if upright else 0,
            bbox={"facecolor": "white", "edgecolor": "none", "pad": 0.8})


def sheet(info, title, index, count, scale, notes=()):
    """An empty sheet with its frame, title block and notes: (figure, axes, problems)."""
    fig = Figure(figsize=(PAGE_W / 25.4, PAGE_H / 25.4))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set(xlim=(0, PAGE_W), ylim=(0, PAGE_H))
    ax.axis("off")

    def box(x, y, w, h, line=0.8):
        ax.add_patch(Polygon([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], fill=False,
                             linewidth=line, edgecolor="black"))

    box(EDGE, EDGE, PAGE_W - 2 * EDGE, PAGE_H - 2 * EDGE, 1.2)
    head = PAGE_H - EDGE - HEADER
    ax.plot([EDGE, PAGE_W - EDGE], [head, head], color="black", linewidth=0.8)
    ax.text(EDGE + 4, head + HEADER / 2, f"{info['name']}  ·  {title}", fontsize=15, weight="bold",
            va="center")
    ax.text(PAGE_W - EDGE - 4, head + HEADER / 2, f"Revision {info['revision']}  ·  {info['status']}",
            fontsize=11, va="center", ha="right")
    left, top = PAGE_W - EDGE - TITLE_W, EDGE + FOOTER
    box(left, EDGE, TITLE_W, FOOTER)
    for i, (label, value) in enumerate([("MATERIAL", info["material"]), ("SCALE", scale),
                                        ("DATE", info["date"]), ("SHEET", f"{index} of {count}")]):
        x, y = left + TITLE_W / 2 * (i % 2), top - 11 * (1 + i // 2)
        box(x, y, TITLE_W / 2, 11, 0.5)
        ax.text(x + 1.5, y + 9.6, label, fontsize=5.5, va="top", color="0.35")
        ax.text(x + 1.5, y + 1.7, value, fontsize=TEXT, va="bottom")
    ax.text(left + 1.5, EDGE + 5.5, "Millimetres. Third-angle projection. Gaps are per side.\n"
            "Fits are starting values until a print confirms them.", fontsize=6.5, va="center")
    cx, cy = left + 91, EDGE + 5.5
    for radius in (1.4, 2.8):
        ax.add_patch(Circle((cx, cy), radius, fill=False, linewidth=0.6))
    ax.add_patch(Polygon([(cx + 6, cy - 1.4), (cx + 14, cy - 2.8), (cx + 14, cy + 2.8), (cx + 6, cy + 1.4)],
                         fill=False, linewidth=0.6))
    rows = [row for note in notes for row in textwrap.wrap(note, 82)]
    for i, row in enumerate(rows[:NOTE_ROWS]):
        ax.text(EDGE + 4, top - 3 - min(4.7, 30 / len(rows[:NOTE_ROWS])) * i, row, fontsize=TEXT - 1, va="top")
    return fig, ax, [f"notes need {len(rows)} lines and {NOTE_ROWS} fit"] if len(rows) > NOTE_ROWS else []


def crowded(fig):
    """Text on a finished sheet that runs into other text or over the frame."""
    renderer, dot = FigureCanvasAgg(fig).get_renderer(), fig.dpi / 25.4
    boxes = [(" ".join(t.get_text().split()), t.get_window_extent(renderer).padded(-0.4 * dot))
             for t in fig.axes[0].texts if t.get_text().strip()]
    found = [f"'{a}' runs into '{b}'" for i, (a, one) in enumerate(boxes) for b, two in boxes[i + 1:]
             if one.overlaps(two)]
    return found + [f"'{a}' runs over the frame" for a, one in boxes
                    if one.x0 < EDGE * dot or one.y0 < EDGE * dot
                    or one.x1 > (PAGE_W - EDGE) * dot or one.y1 > (PAGE_H - EDGE) * dot]


def draw_part(info, name, shape, spec, index, count, turned):
    box = shape.bounding_box()
    low, high = tuple(box.min), tuple(box.max)
    dims = [tuple(d) + ("",) * (5 - len(d)) for d in spec.get("dims", [])]
    notes, cut = spec.get("notes", []), spec.get("section")
    detail, hidden = spec.get("detail"), spec.get("hidden", True)
    # Draw every view the sheet asks for, in the list or by dimensioning it, and always the front.
    given = {"section": cut, "detail": detail}
    named = [*spec.get("views", ["front", "right", "top"]), *(d[0] for d in dims), *(n[0] for n in notes),
             *([detail[0]] if detail else []), *(k for k in given if given[k])]
    problems = [f"there is no view called '{k}'" + (f": {name} has no {k}" if k in given else "")
                for k in dict.fromkeys(named) if not given.get(k, k in VIEWS)]
    kinds = [k for k in dict.fromkeys(["front", *named]) if k == "front" or given.get(k, k in VIEWS)]
    kinds.sort(key=lambda k: list(given).index(k) if k in given else -1)
    if not {"top", "right", "left", "bottom"} & set(kinds):
        kinds.insert(1, "top")
    detail = detail if detail and detail[0] in kinds else None
    kinds = [k for k in kinds if k != "detail" or detail]
    for axis, shown_in in (("X", ["front"]), ("Z", ["front"]), ("Y", ["top", "right", "left", "bottom"])):
        view = next(k for k in shown_in if k in kinds)
        i = "XYZ".index(axis)
        far = tuple(high[k] if k == i else low[k] for k in range(3))
        if not any(d[1] == axis and abs(abs(tuple(d[3])[i] - tuple(d[2])[i]) - high[i] + low[i]) < 1e-3
                   for d in dims):
            dims.append((view, axis, low, far, ""))
    views = {k: View(k, shape, [d for d in dims if d[0] == k], [n for n in notes if n[0] == k],
                     cut=cut if k == "section" or k == "detail" and detail[0] == "section" else None,
                     line=cut if cut and k == CUTS[cut[0]][1] else None,
                     detail=detail if detail and k in ("detail", detail[0]) else None, hidden=hidden)
             for k in kinds}
    # Third angle: the top view goes above the front, or else the bottom view below it. The rest stand
    # beside the front, and the picture beside that other view.
    front, other = views["front"], views.get("top") or views.get("bottom")
    over = "top" in views or not other
    beside = [v for v in views.values() if v not in (front, other)]
    corner = other or front
    room_w, room_h = PAGE_W - 2 * EDGE - 8, PAGE_H - 2 * EDGE - HEADER - FOOTER - 6

    def layout(s):
        """Free space at this scale (along the front's row, along the picture's row, upright), then margins."""
        for v in views.values():
            v.place(s)
        left, tallest = max(front.left, corner.left), max((v.size[1] for v in beside), default=0) * s
        below, above = (max(getattr(v, side) for v in (front, *beside)) for side in ("below", "above"))
        own = other.below + other.size[1] * s + other.above if other else 0
        high = max(front.size[1] * s + own, tallest + PICTURE) if over \
            else max(front.size[1] * s, tallest) + max(own, PICTURE)
        return (room_w - left - front.size[0] * s - front.right - sum(v.left + v.size[0] * s + v.right for v in beside),
                room_w - left - corner.size[0] * s - corner.right - PICTURE,
                room_h - below - above - high), left, below, above

    scale = next((s for s in SCALES if min(layout(s)[0]) >= 0), SCALES[-1])
    (free, free_picture, free_h), left, below, above = layout(scale)
    fig, ax, extra = sheet(info, name, index, count, ratio(scale),
                           [*spec.get("text", []), "Printed turned from this view. Follow the 3MF." if turned
                            else "Printed as drawn."])
    first = min(free / (len(beside) + 2), free_picture / 2)
    gap, gap_h, bottom = (free - first) / (len(beside) + 1), free_h / 3, EDGE + FOOTER + 3
    x, y = EDGE + 4 + first + left, bottom + gap_h + below
    if not over:                                  # the other view stands under the front's row
        other.draw(ax, x, bottom + gap_h + other.below, scale)
        y += max(other.below + other.size[1] * scale + other.above, PICTURE) + gap_h
    elif other:
        other.draw(ax, x, y + front.size[1] * scale + above + gap_h + other.below, scale)
    front.draw(ax, x, y, scale)
    start = x + corner.size[0] * scale + corner.right
    x += front.size[0] * scale + front.right + gap
    for view in beside:
        view.draw(ax, x + view.left, y, scale)
        x += view.left + view.size[0] * scale + view.right + gap
    low, high = bottom + 5, PAGE_H - EDGE - HEADER - 5
    if over:
        low = y + max((v.size[1] for v in beside), default=0) * scale + above + 6
    else:
        high = y - below - 3
    iso, wide = View("iso", shape), PAGE_W - EDGE - 6 - start
    fit = 0.92 * min(wide / iso.size[0], (high - low) / iso.size[1], scale * 1.5)
    iso.draw(ax, start + (wide - iso.size[0] * fit) / 2, (low + high - iso.size[1] * fit) / 2, fit)
    problems += [p for v in views.values() for p in v.problems] + extra + crowded(fig)
    return fig, [f"{name} sheet, {' '.join(p.split())}" for p in dict.fromkeys(problems)]


def draw_assembly(info, parts, sizes, spec, index, count):
    apart = spec.get("EXPLODE", {})
    moved = {n: Pos(*apart.get(n, (0, 0, 0))) * copy.copy(p) for n, p in parts.items()}
    fig, ax, problems = sheet(info, "assembly", index, count, "Not to scale", spec.get("ASSEMBLY", []))
    iso = View("iso", Compound(children=list(moved.values())))
    room_w, room_h, x, y = 122.0, PAGE_H - 2 * EDGE - HEADER - FOOTER - 14, EDGE + 6, EDGE + FOOTER + 7
    fit = min(room_w / iso.size[0], room_h / iso.size[1])
    x, y, iso.label = x + (room_w - iso.size[0] * fit) / 2, y + (room_h - iso.size[1] * fit) / 2, ""
    iso.draw(ax, x, y, fit)
    tips = {}
    for n, p in moved.items():                    # point at the right-hand edge of each part
        u, v = max(iso.flat(q) for edge in p.edges() for q in sample(edge))
        tips[n] = x + (u - iso.low[0]) * fit, y + (v - iso.low[1]) * fit
    slot = PAGE_H
    for n in sorted(tips, key=lambda n: -tips[n][1]):
        slot = min(slot - 11, tips[n][1])
        ax.plot([tips[n][0], EDGE + 134], [tips[n][1], slot], color="black", linewidth=0.5)
        arrow(ax, tips[n], (tips[n][0] - EDGE - 134, tips[n][1] - slot))
        ax.add_patch(Circle((EDGE + 138, slot), 4, facecolor="white", edgecolor="black", linewidth=0.8))
        ax.text(EDGE + 138, slot, str(list(tips).index(n) + 1), fontsize=TEXT, ha="center", va="center")
    rows = [("", "ITEM", "QTY", "PRINTED SIZE, MM")]
    rows += [(str(i + 1), n, "1", sizes[n]) for i, n in enumerate(parts)]
    rows += [("", n, str(q), "hardware") for n, q in spec.get("HARDWARE", [])]
    x, y = PAGE_W - EDGE - TITLE_W, PAGE_H - EDGE - HEADER - 9
    for i, row in enumerate(rows):
        for offset, value in zip((2, 9, 65, 75), row):
            ax.text(x + offset, y - 6.5 * i, value, fontsize=TEXT if i else 6.5, va="center",
                    color="black" if i else "0.35")
        ax.plot([x, PAGE_W - EDGE - 4], [y - 6.5 * i - 3.2] * 2, color="0.6", linewidth=0.4)
    low, high = EDGE + FOOTER + 8, y - 6.5 * len(rows) - 1
    if high - low > 30:                           # room below the list for the finished assembly
        whole = Compound(children=[copy.copy(p) for p in parts.values()])
        iso, size = View("iso", whole), whole.bounding_box().size
        iso.label = "ASSEMBLED, " + " × ".join(f"{round(v, 2):g}" for v in size)
        fit = min((high - low) / iso.size[1], (TITLE_W - 8) / iso.size[0], 1.0)
        iso.draw(ax, x + (TITLE_W - iso.size[0] * fit) / 2, low + (high - low - iso.size[1] * fit) / 2, fit)
    return fig, [f"assembly sheet, {p}" for p in problems + crowded(fig)]


# --- Run -------------------------------------------------------------------

def describe(folder, material):
    """Title block facts come from the records, never from the part script."""
    try:
        revision = json.loads((folder / "revision.json").read_text(encoding="utf-8"))
        product = json.loads((folder.parent.parent / "product.json").read_text(encoding="utf-8"))
    except OSError:
        return folder.name, {"name": folder.name, "revision": "draft", "date": "", "material": material,
                             "status": "NOT PRINT-TESTED"}
    tested = revision["physical_test"]["status"]
    return f"{product['id']}-{revision['id']}", {
        "name": product["name"], "revision": revision["id"], "date": revision["date"],
        "material": material,
        "status": "NOT PRINT-TESTED" if tested == "untested" else f"PRINT TEST: {tested.upper()}"}


def load(script):
    """The part script's settings, and its parts as they are drawn: threads and slanted teeth plain, as usual."""
    spec = runpy.run_path(str(script))
    shapes = sys.modules.get("shapes")
    if not shapes:
        return spec, spec["PARTS"]
    shapes.PLAIN = True
    try:
        return spec, runpy.run_path(str(script))["PARTS"]
    finally:
        shapes.PLAIN = False


def build(script, out):
    """Make every file in the folder `out`. Returns what the checks found, and the files."""
    out = Path(out).resolve()
    os.chdir(script.parent)
    sys.path.insert(0, str(script.parent))
    spec, drawn = load(script)
    parts, turns, tests = spec["PARTS"], spec.get("PRINT", {}), spec.get("TESTS", {})
    name, info = describe(script.parent, spec.get("MATERIAL", "Not chosen"))

    labelled = []
    for n, shape in parts.items():
        labelled.append(copy.copy(shape))
        labelled[-1].label = n
    files, found, figures = [out / f"{name}.step"], [], {}
    export_step(Compound(label=name, children=labelled), files[0],
                timestamp=(info["date"] or "2000-01-01") + "T00:00:00")
    for suffix, group in ("-test", tests), ("", parts):
        if group:
            printed = pieces(group, spec)
            posed = {n: print_pose(p) for n, p in printed.items()}
            files.append(out / f"{name}{suffix}.3mf")
            write_3mf(files[-1], posed)
            lines, sizes = measure(printed, posed, files[-1])
            found, figures = found + lines, {**figures, **sizes}
    found.append(check_step(parts, files[0]))
    solids = {**parts, **spec.get("REFERENCE", {})}
    found += check_fits(solids, spec.get("FITS", [])) + check_motion(solids, spec.get("MOTION", []))

    sheets, assembly = spec.get("SHEETS", {}), len(parts) > 1 or bool(spec.get("HARDWARE"))
    count, pages, problems = len(parts) + assembly, [], []
    if assembly:
        by = " × "
        sizes = {n: by.join(f"{round(v, 2):g}" for v in tuple(shape.bounding_box().size))
                 for group in printed.values() for n, shape in group.items()}
        text = [*spec.get("ASSEMBLY", [])]
        for piece, group in printed.items():
            if len(group) > 1:
                whole = by.join(f"{v:g}" for v in figures[piece]["size_as_printed"])
                text.append(f"Print {' and '.join(group)} together, as placed in the 3MF: {whole}.")
        fig, problems = draw_assembly(info, drawn, sizes, {**spec, "ASSEMBLY": text}, 1, count)
        pages.append(("assembly", fig))
    for n, shape in drawn.items():
        sheet_spec = sheets.get(n, {})
        if len(shape.faces()) != len(parts[n].faces()):
            sheet_spec = {**sheet_spec, "text": [*sheet_spec.get("text", []), "Threads and slanted teeth drawn plain."]}
        fig, more = draw_part(info, n, shape, sheet_spec, len(pages) + 1, count, n in turns)
        pages.append((n, fig))
        problems += more
    problems += [f"SHEETS names '{n}', which is not a part" for n in sheets if n not in parts]
    problems += [f"TOGETHER names '{n}', which is not a part" for group in spec.get("TOGETHER", {}).values()
                 for n in group if n not in {**parts, **tests}]
    found += [("FAIL", p) for p in problems]
    files.append(out / f"{name}-drawing.pdf")
    with PdfPages(files[-1], metadata={"CreationDate": None}) as pdf:
        for n, fig in pages:
            pdf.savefig(fig)
            files.append(out / f"{name}-{n}.png")
            fig.savefig(files[-1], dpi=120)
    files.append(out / "report.json")
    source = hashlib.sha256(script.read_text(encoding="utf-8").encode()).hexdigest()
    files[-1].write_text(json.dumps({"script_sha256": source, "files": [f.name for f in files], "parts": figures,
                                     "checks": [f"{a}  {b}" for a, b in found]},
                                    indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    return found, files


def compare(files, folder):
    """Do the files beside the script still match what the script makes?"""
    stale = [f.name for f in files if f.suffix in (".step", ".3mf", ".json")
             and (not (folder / f.name).is_file() or (folder / f.name).read_bytes() != f.read_bytes())]
    return ("WARN", f"out of date beside the script: {', '.join(stale)}") if stale \
        else ("PASS", "STEP, 3MF and report beside the script match its source")


def save(files, folder, record, changed):
    """Put a finished build beside its script and bring the records up to date."""
    report = folder / "report.json"
    if report.is_file():                          # drop what the last build made and this one does not
        for name in json.loads(report.read_text(encoding="utf-8")).get("files", []):
            if name.startswith(files[0].stem) and name == Path(name).name \
                    and name not in {f.name for f in files}:
                (folder / name).unlink(missing_ok=True)
    for file in files:
        shutil.copyfile(file, folder / file.name)
    print(f"Wrote to {folder}: {', '.join(f.name for f in files)}")
    if record.is_file():
        forge.add_files(record, changed)
        forge.command_catalog(record.parents[4])


def main(argv=None):
    parser = argparse.ArgumentParser(description="Build, measure and draw a FENIX part")
    parser.add_argument("script")
    parser.add_argument("--check", action="store_true",
                        help="rebuild in a temporary folder and compare, changing nothing")
    args = parser.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    script = Path(args.script).resolve()
    record = script.parent / "revision.json"
    with tempfile.TemporaryDirectory(prefix="fenix-", ignore_cleanup_errors=True) as temporary:
        found, files = build(script, temporary)
        same = compare(files, script.parent)
        settled = record.is_file() and forge.settled(record)
        if args.check:
            found.append(same)
        elif settled and same[0] != "PASS":
            found.append(("FAIL", "this revision was already printed or decided on, so its files were "
                                  "left alone. Put the change in a new revision"))
        for level, text in sorted(found, key=lambda f: ("FAIL", "WARN", "PASS").index(f[0])):
            print(f"{level}  {text}")
        if not args.check and not settled:
            save(files, script.parent, record, same[0] != "PASS")
    failed = sum(level == "FAIL" for level, _ in found)
    print(f"{failed} failed, {sum(level == 'WARN' for level, _ in found)} to look at.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
