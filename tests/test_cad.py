"""Needs the CAD packages. After the first run of tools/cad.py:
    .venv-cad/bin/python -m unittest discover -s tests
"""
import contextlib
import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
try:
    import cad
    from build123d import Cylinder, Mesher, Pos, Rot
    from shapes import gear, rack, thread
except ImportError as exc:
    raise unittest.SkipTest(f"CAD packages are not installed here: {exc}")

MISTAKES = '''
from build123d import *
tray = Box(300, 20, 20) - Pos(0, 0, 2) * Box(296, 19, 20)
plug = Pos(0, 0, 8) * Box(20, 20, 8)
loose = Pos(60, 0, 2) * Box(20, 18, 16) + Pos(60, 60, 2) * Box(10, 10, 10)
PARTS = {"tray": tray, "plug": plug, "loose": loose}
FITS = [("loose", "tray", "Y", 0.25)]
MOTION = [{"loose": Pos(-50, 0, 0)}, {"loose": None, "plug": Pos(0, 0, 100) * plug}]
TOGETHER = {"set": ["loose", "ghost"]}
HARDWARE = [("Stainless M3 × 8 socket head cap screw", 4)]
SHEETS = {"plug": {"dims": [("front", "X", (0, 0, 8), (99, 0, 8))]}}
'''

CASE = '''
from build123d import *
from shapes import hinge
def tray():
    outside = Pos(0, 4.9, 0) * Box(70, 40, 16, align=(Align.CENTER, Align.MIN, Align.MAX))
    return outside - Pos(0, 6.9, 0) * Box(66, 36, 28, align=(Align.CENTER, Align.MIN, Align.CENTER))
fixed, moving = hinge(60, gap=0.4, bed=16)
PARTS = {"base": Rot(Z=180) * tray() + fixed, "lid": Rot(X=180) * (tray() + moving)}
PRINT = {"lid": Rot(X=-180)}
TOGETHER = {"case": ["base", "lid"]}
MOTION = [{"lid": Rot(X=-angle)} for angle in range(30, 181, 30)]
'''

JAR = '''
from build123d import *
from shapes import thread
UP = (Align.CENTER, Align.CENTER, Align.MIN)
jar = thread(20, 3, 6) + Pos(0, 0, -6) * Cylinder(12, 6, align=UP) - Pos(0, 0, -4) * Cylinder(7, 20, align=UP)
lid = Cylinder(13, 9, align=UP) - thread(20, 3, 7, gap=0.25)
PARTS = {"jar": jar, "lid": lid}
PRINT = {"lid": Rot(X=180)}
MOTION = [{"lid": Pos(0, 0, angle / 120) * Rot(Z=angle)} for angle in (100, 360)]
'''


class Tool(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name) / "box"
        self.folder.mkdir()
        self.script = self.folder / "part.py"

    def run_tool(self, *options):
        done = subprocess.run([sys.executable, str(ROOT / "tools/cad.py"), str(self.script), *options],
                              capture_output=True, text=True, encoding="utf-8")
        return done.returncode, done.stdout + done.stderr


class Blueprints(Tool):
    def test_template_passes_and_rebuilds_the_same(self):
        shutil.copy(ROOT / "templates/part.py", self.script)
        code, output = self.run_tool()
        self.assertEqual(code, 0, output)
        self.assertIn("0 failed, 0 to look at.", output)
        self.assertEqual({p.name for p in self.folder.iterdir() if p.is_file()}, {
            "part.py", "box.step", "box.3mf", "box-test.3mf", "box-drawing.pdf", "box-assembly.png",
            "box-body.png", "box-lid.png", "report.json"})
        size = json.loads((self.folder / "report.json").read_text(encoding="utf-8"))["parts"]["body"]
        self.assertEqual(size["size_as_printed"], [53.6, 33.6, 21.6])

        code, output = self.run_tool("--check")
        self.assertIn("PASS  STEP, 3MF and report beside the script match its source", output)
        good = Path(shutil.copytree(self.folder, self.folder.parent / "good"))
        (self.folder / "box.step").write_text("edited by hand", encoding="utf-8")
        self.assertEqual(cad.compare(sorted(good.iterdir()), self.folder),
                         ("WARN", "out of date beside the script: box.step"))

    def test_records_follow_the_build(self):
        root = self.folder.parent
        shutil.copytree(ROOT / "templates", root / "templates")

        def forge(*args):
            with contextlib.redirect_stdout(io.StringIO()) as output:
                self.assertEqual(cad.forge.main(list(args), root), 0, output.getvalue())

        def record():
            return json.loads((folder / "revision.json").read_text(encoding="utf-8"))

        forge("new", "box", "r1", "--name", "Box", "--purpose", "Test.", "--alias", "box", "--change", "First.")
        folder = root / "products/box/revisions/r1"
        self.script = folder / "part.py"
        shutil.copy(ROOT / "templates/part.py", self.script)
        self.assertEqual(self.run_tool()[0], 0)
        self.assertEqual({"revision.json", *record()["files"]}, {p.name for p in folder.iterdir()})
        self.assertIn("box-r1-lid.png", record()["files"])

        # Changing the part reopens its review and drops the sheet of a renamed part.
        forge("review", "box", "r1", "--by", "Test", "--brand", "passed", "Name", "--quality", "passed", "Fit")
        text = self.script.read_text(encoding="utf-8")
        self.script.write_text(text.replace('"lid"', '"cover"'), encoding="utf-8")
        self.assertIn("needs the reviewer again", self.run_tool()[1])
        self.assertEqual(record()["digital_review"]["status"], "unchecked")
        self.assertEqual({"revision.json", *record()["files"]}, {p.name for p in folder.iterdir()})
        self.assertNotIn("box-r1-lid.png", record()["files"])

        # A printed revision keeps the files that were printed.
        forge("printed", "box", "r1", "failed", "--setup", "PETG", "--saw", "Tight")
        before = {p.name: p.read_bytes() for p in folder.iterdir() if p != self.script}
        self.script.write_text(text.replace("GAP = 0.25", "GAP = 0.35"), encoding="utf-8")
        code, output = self.run_tool()
        self.assertEqual(code, 1)
        self.assertIn("Put the change in a new revision", output)
        self.assertEqual(before, {p.name: p.read_bytes() for p in folder.iterdir() if p != self.script})

    def test_mistakes_are_caught(self):
        self.script.write_text(MISTAKES, encoding="utf-8")
        code, output = self.run_tool()
        self.assertEqual(code, 1, output)
        for problem in ("larger than the printer", "under 0.8 mm as printed: 0.50", "2 solids",
                        "tray and plug overlap by 120.00 mm3", "loose in tray, Y: 0.50 and 0.50",
                        "moving: loose hits plug by 1080.0 mm3 at step 1\n",
                        "plug sheet, front view, 99: nothing is drawn at one end",
                        "TOGETHER names 'ghost', which is not a part",
                        "assembly sheet, 'Stainless M3 × 8 socket head cap screw' runs into '4'"):
            self.assertIn(problem, output)

    def test_the_3mf_follows_curves(self):
        path = self.folder / "disc.3mf"
        cad.write_3mf(path, {"small & round": Pos(0, 0, 2) * Cylinder(100, 4)})
        triangles, _ = cad.read_3mf(path)["small & round"]
        side = triangles[cad.np.ptp(triangles[..., 2], axis=1) > 1][..., :2]
        self.assertGreater(cad.np.linalg.norm((side + side[:, [1, 2, 0]]) / 2, axis=2).min(), 99.98)
        self.assertEqual(len(Mesher().read(path)), 1)       # the reader slicers use accepts it


class Shapes(Tool):
    """The ready-made mechanisms fit, move and print without supports."""

    def test_hinge_prints_in_place(self):
        self.script.write_text(CASE, encoding="utf-8")
        code, output = self.run_tool()
        self.assertEqual(code, 0, output)
        self.assertIn("base and lid 0.40 mm apart", output)
        self.assertIn("lid clear through 6 steps", output)
        self.assertIn("0 failed, 0 to look at.", output)
        self.assertEqual(list(cad.read_3mf(self.folder / "box.3mf")), ["case"])
        self.script.write_text(CASE.replace("gap=0.4", "gap=0.1"), encoding="utf-8")
        self.assertIn("base and lid would fuse", self.run_tool()[1])

    def test_lid_screws_on(self):
        self.script.write_text(JAR, encoding="utf-8")
        code, output = self.run_tool()
        self.assertEqual(code, 0, output)
        self.assertIn("lid clear through 2 steps", output)
        self.assertIn("0 failed, 0 to look at.", output)

    def test_library_examples_fit(self):
        """The engineer copies the code on these pages."""
        for page, mates in {"hinges": [("base", "lid"), ("test-fixed", "test-moving")],
                            "turning": [("jar", "lid"), ("small", "big")]}.items():
            names = {"DEPTH": 10}
            exec("from build123d import *\nlid = Pos(0, 14.95, -5) * Box(64, 20, 10)\n"
                 "base, body = Rot(Z=180) * lid, Pos(0, 0, -4) * Cylinder(18, 8)", names)
            text = (ROOT / "mechanisms" / f"{page}.md").read_text(encoding="utf-8")
            for example in re.findall(r"```python\n(.*?)```", text, re.S):
                exec(example, names)
            if page == "hinges":
                names.update({**names["PARTS"], **names["TESTS"]})
            for one, two in mates:
                self.assertTrue(names[one].is_valid and names[two].is_valid)
                self.assertLess(cad.overlap(names[one], names[two]), 0.01, f"{one} and {two} on {page}.md")

    def test_threads_and_gears_mesh(self):
        nut, screw = Cylinder(24, 20) - thread(40, 4, 11, gap=0.25, starts=2), thread(40, 4, 8, starts=2)
        small, big, place = gear(17, 1.5, 6), gear(40, 1.5, 6), Pos(1.5 * 57 / 2, 0, 0) * Rot(Z=180 + 180 / 40)
        bar, wheel = rack(7, 1.5, 6), Pos(0, 1.5 * 17 / 2, 0) * Rot(Z=180 / 17 - 90) * small
        for shape in (nut, screw, small, big, bar, gear(20, 1.5, 6, helix=20)):
            self.assertTrue(shape.is_valid and len(shape.solids()) == 1)
        self.assertTrue(cad.clear(nut, screw))
        self.assertTrue(cad.clear(nut, Pos(0, 0, 2) * Rot(Z=90) * screw))
        self.assertFalse(cad.clear(nut, Rot(Z=90) * screw))
        for angle in (0, 5, 13):
            self.assertTrue(cad.clear(Rot(Z=angle) * small, place * Rot(Z=-angle * 17 / 40) * big))
        self.assertFalse(cad.clear(Pos(0.5, 0, 0) * small, place * big))
        self.assertTrue(cad.clear(bar, wheel))
        self.assertFalse(cad.clear(Pos(1, 0, 0) * bar, wheel))


if __name__ == "__main__":
    unittest.main()
