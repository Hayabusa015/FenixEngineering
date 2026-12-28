import contextlib
import io
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import forge  # noqa: E402


def run(root, *args):
    output = io.StringIO()
    with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
        code = forge.main(list(args), root=root)
    return code, output.getvalue()


def direct_ids(query):
    products = [product for _, product, _ in forge.load_products(ROOT)]
    return [p["id"] for p in forge.search(products, query)[0]]


class RealRepository(unittest.TestCase):
    def test_check_passes_and_shows_pending_sources(self):
        code, output = run(ROOT, "check")
        self.assertEqual(code, 0, output)
        self.assertIn("PENDING  glide", output)


class Search(unittest.TestCase):
    def test_clip_and_holder(self):
        self.assertEqual(direct_ids("filament clip"), ["talon", "rise"])
        self.assertEqual(direct_ids("clip container"), ["rise"])
        output = run(ROOT, "find", "clip container")[1]
        self.assertLess(output.index("[rise]"), output.index("Related products"))
        self.assertLess(output.index("Related products"), output.index("[talon]"))

    def test_everyday_phrases_and_case(self):
        self.assertEqual(set(direct_ids("Find my filament clip and its container")),
                         {"talon", "rise"})
        self.assertEqual(direct_ids("SILICA BEADS"), ["drift"])
        self.assertEqual(direct_ids("drawer slides"), ["glide"])
        self.assertEqual(direct_ids("The left rail binds halfway through"), ["glide"])

    def test_vault_shows_both_and_asks(self):
        self.assertEqual(set(direct_ids("Vault")), {"vault-spool", "vault-cabinet"})
        self.assertIn("Ambiguous", run(ROOT, "find", "Vault")[1])
        self.assertIn("Ambiguous", run(ROOT, "find", "make the Vault taller")[1])
        self.assertNotIn("Ambiguous", run(ROOT, "find", "Vault Spool")[1])

    def test_new_idea_has_no_match(self):
        code, output = run(ROOT, "find", "Design a spring-fed weigh boat dispenser")
        self.assertEqual(code, 0)
        self.assertIn("No product matches", output)


class Fixture(unittest.TestCase):
    """Synthetic records live in a temporary copy, never in products/."""

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name) / "repo"
        shutil.copytree(ROOT, self.root, ignore=shutil.ignore_patterns(".git", "__pycache__"))
        shutil.rmtree(self.root / "products")
        (self.root / "products").mkdir()
        shutil.copy(ROOT / "products/README.md", self.root / "products/README.md")
        self.product_path = self.root / "products/example-id/product.json"
        self.revision_path = self.root / "products/example-id/revisions/r1/revision.json"
        self.revision_path.parent.mkdir(parents=True)
        shutil.copy(ROOT / "templates/product.json", self.product_path)
        shutil.copy(ROOT / "templates/revision.json", self.revision_path)
        self.assertEqual(run(self.root, "catalog")[0], 0)

    def edit(self, path, **changes):
        data = json.loads(path.read_text(encoding="utf-8"))
        data.update(changes)
        path.write_text(json.dumps(data), encoding="utf-8")

    def assert_fails(self, *expected):
        code, output = run(self.root, "check")
        self.assertEqual(code, 1, output)
        for text in expected:
            self.assertIn(text, output)

    def snapshot(self):
        return {p: (p.read_bytes(), p.stat().st_mtime_ns)
                for p in self.root.rglob("*") if p.is_file()}

    approval = {"status": "approved", "scope": "reuse", "date": "2026-01-02",
                "statement": "Approved for reuse."}

    def physical(self, *results, revision="r1"):
        reports = [{"date": "2026-01-02", "revision": revision, "setup": "PETG",
                    "observations": "Observed.", "result": r} for r in results]
        return {"status": results[-1], "reports": reports}

    def test_templates_validate_and_check_is_read_only(self):
        before = self.snapshot()
        code, output = run(self.root, "check")
        self.assertEqual(code, 0, output)
        self.assertEqual(self.snapshot(), before)

    def test_second_catalog_run_changes_nothing(self):
        before = self.snapshot()
        self.assertEqual(run(self.root, "catalog")[0], 0)
        self.assertEqual(self.snapshot(), before)

    def test_stale_catalog(self):
        self.edit(self.product_path, name="FENIX Renamed")
        self.assert_fails("CATALOG.md: stale")

    def test_duplicate_id(self):
        other = self.root / "products/other/product.json"
        other.parent.mkdir()
        shutil.copy(self.product_path, other)
        self.assert_fails("products/other/product.json", "duplicate id 'example-id'")

    def test_missing_field_and_invented_approval_field(self):
        data = json.loads(self.product_path.read_text(encoding="utf-8"))
        del data["purpose"]
        data["approved"] = True
        self.product_path.write_text(json.dumps(data), encoding="utf-8")
        self.assert_fails("missing required field 'purpose'", "unknown field 'approved'")

    def test_broken_references(self):
        self.edit(self.product_path, related=["ghost"])
        self.edit(self.revision_path, files=["absent.3mf"])
        self.assert_fails("related product 'ghost'", "file 'absent.3mf'")

    def test_malformed_values_are_reported_without_crashing(self):
        self.edit(self.revision_path, decision={"status": []}, files=[1])
        self.assert_fails("decision status must be", "file list must contain")
        self.product_path.write_text("{", encoding="utf-8")
        self.assert_fails("products/example-id/product.json: cannot read JSON")

    def test_unlisted_revision(self):
        self.edit(self.product_path, revisions=[])
        self.assert_fails("revision folder 'r1' is not listed")

    def test_pending_import_cannot_claim_revisions(self):
        self.edit(self.product_path,
                  source={"status": "pending-import", "leads": [], "files": []})
        self.assert_fails("revisions must stay empty")

    def test_false_approval(self):
        self.edit(self.revision_path, decision=self.approval)
        self.assert_fails("revisions/r1/revision.json", "unsupported approval", "untested")

    def test_approval_needs_matts_statement(self):
        self.edit(self.revision_path, physical_test=self.physical("passed"),
                  decision=dict(self.approval, statement=None))
        self.assert_fails("needs Matt's statement")

    def test_supported_approval_reaches_catalog(self):
        self.edit(self.revision_path, physical_test=self.physical("passed"),
                  decision=self.approval)
        self.assertEqual(run(self.root, "catalog")[0], 0)
        self.assertEqual(run(self.root, "check")[0], 0)
        self.assertIn("approved for reuse", (self.root / "CATALOG.md").read_text(encoding="utf-8"))

    def test_prototype_approval_is_not_reuse(self):
        self.edit(self.revision_path, decision=dict(self.approval, scope="prototype"))
        self.assertEqual(run(self.root, "catalog")[0], 0)
        self.assertIn("Approved for reuse: none", run(self.root, "find", "example")[1])

    def test_failed_print_cannot_be_hidden_or_borrowed(self):
        self.edit(self.revision_path, physical_test=self.physical("failed", "passed"))
        self.assert_fails("reports show mixed")
        self.edit(self.revision_path, physical_test=self.physical("passed", revision="r0"))
        self.assert_fails("report is for revision 'r0'")

    def test_digital_pass_needs_brand_review(self):
        checks = [{"role": "quality-review", "check": "Dimensions", "result": "passed",
                   "reviewer": "Example"}]
        self.edit(self.revision_path, digital_review={"status": "passed", "checks": checks})
        self.assert_fails("without a brand-review check")
        checks.append(dict(checks[0], role="brand-review"))
        self.edit(self.revision_path, digital_review={"status": "passed", "checks": checks})
        self.assertEqual(run(self.root, "catalog")[0], 0)
        checks[1]["result"] = "pending"
        self.edit(self.revision_path, digital_review={"status": "passed", "checks": checks})
        self.assert_fails("without completed, passing checks")

    def test_design_and_review_roles_must_use_brand_standard(self):
        for name in ("industrial-design", "cad", "quality-review", "future-role"):
            with self.subTest(role=name):
                path = self.root / f"roles/{name}.md"
                original = path.read_bytes() if path.exists() else None
                path.write_text("# No brand link\n", encoding="utf-8")
                self.assert_fails(f"roles/{name}.md: must link to standards/brand.md")
                path.write_bytes(original) if original else path.unlink()

    def test_missing_brand_standard_and_broken_entry(self):
        (self.root / "standards/brand.md").unlink()
        (self.root / "AGENTS.md").write_text("# Empty\n", encoding="utf-8")
        self.assert_fails("missing brand standard", "AGENTS.md: must link to dispatch.md")


class EntryFiles(unittest.TestCase):
    def test_both_assistants_get_the_same_instructions(self):
        self.assertEqual((ROOT / "CLAUDE.md").read_text(encoding="utf-8"),
                         (ROOT / "AGENTS.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
