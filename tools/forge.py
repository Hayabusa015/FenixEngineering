"""FENIX Forge: find products, keep their records, and validate the repository.

Standard library only. Run from anywhere:
    python tools/forge.py find "filament clip"
    python tools/forge.py new glide g2 --change "Wider rail gap."
    python tools/forge.py review glide g2 --by "Reviewer agent" --brand passed "Signature is clear"
    python tools/forge.py printed glide g2 failed --setup "PETG, 0.2 mm" --saw "Left rail binds"
    python tools/forge.py decide glide g2 approved --scope prototype --said "Print it"
    python tools/forge.py catalog
    python tools/forge.py check
    python tools/forge.py models gpt-6.3-astra gpt-6.2-sol
Add --help after a command for its options.
"""

import argparse
import datetime
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

PRODUCT_FIELDS = {"id", "name", "aliases", "purpose", "source", "revisions", "related"}
REVISION_FIELDS = {
    "product", "id", "date", "based_on", "change", "files", "brand_exceptions",
    "digital_review", "physical_test", "decision",
}
SOURCE_STATUS = {"pending-import", "not-started", "partial", "available"}
DIGITAL_STATUS = {"unchecked", "passed", "failed"}
PHYSICAL_STATUS = {"untested", "passed", "failed", "mixed"}
DECISION_STATUS = {"pending", "approved", "retired"}
APPROVAL_SCOPE = {"prototype", "reuse"}
ID_PATTERN = re.compile(r"[a-z0-9][a-z0-9.-]*")

ENTRY_FILES = ("CLAUDE.md", "AGENTS.md")
CORE_STANDARD = "standards/core.md"
BRAND_STANDARD = "standards/brand.md"
ENTRY_TARGETS = (CORE_STANDARD, "dispatch.md")
# Claude family names always mean the newest release. Codex has no such names, so its files
# hold an exact ID that the `models` command moves forward.
CLAUDE_FAMILIES = {"fable", "opus", "sonnet", "haiku"}
CODEX_MODEL = re.compile(r"gpt-(\d+(?:\.\d+)*)-([a-z]+)")
CODEX_PIN = re.compile(r'^(model\s*=\s*")([^"]*)(")', re.M)

STOP_WORDS = set(
    "a an and any are can change do does edit find for from get have help i in is it "
    "its look me my need of old on open or our please project product show that the "
    "their this to up want was we what where which with you".split()
)


class RecordError(Exception):
    pass


# --- Loading ---------------------------------------------------------------

def read_json(path):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise RecordError(f"cannot read JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise RecordError("expected a JSON object")
    return data


def product_paths(root):
    return sorted((root / "products").glob("*/product.json"))


def revision_path(product_path, revision):
    return product_path.parent / "revisions" / revision / "revision.json"


def load_products(root):
    """Return [(path, product, [revision, ...])]. Assumes valid records."""
    loaded = []
    for path in product_paths(root):
        product = read_json(path)
        revisions = [read_json(revision_path(path, r)) for r in product["revisions"]]
        loaded.append((path, product, revisions))
    return loaded


# --- Status summaries ------------------------------------------------------

def reuse_approved(revisions):
    """Latest revision approved for reuse, or None. Prototype approval is not reuse."""
    for revision in reversed(revisions):
        decision = revision["decision"]
        if decision["status"] == "approved" and decision["scope"] == "reuse":
            return revision
    return None


def evidence(revision):
    decision = revision["decision"]
    label = decision["status"]
    if label == "approved":
        label += f" for {decision['scope']}"
    review = revision["digital_review"]
    pending = sum(check["result"] == "pending" for check in review["checks"])
    return (f"digital {review['status']}{f' with {pending} pending' if pending else ''}, "
            f"physical {revision['physical_test']['status']}, decision {label}")


def untested(revisions):
    if not revisions:
        return "everything; no revision has been recorded"
    latest = revisions[-1]
    gaps = []
    if latest["digital_review"]["status"] == "unchecked":
        gaps.append("digital review")
    if latest["physical_test"]["status"] == "untested":
        gaps.append("physical print")
    if not gaps:
        return "see the revision record for limits of the tests run"
    return f"{' and '.join(gaps)} of {latest['id']}"


# --- Find ------------------------------------------------------------------

def stem(word):
    if len(word) > 4 and word.endswith("ies"):
        return word[:-3] + "y"
    if len(word) > 4 and word.endswith(("ses", "xes", "ches", "shes")) \
            and not word.endswith("cases"):
        return word[:-2]
    if len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
        return word[:-1]
    return word


def words(text):
    found = (stem(w) for w in re.findall(r"[a-z0-9]+", text.casefold()))
    return {w for w in found if w not in STOP_WORDS}


def name_words(product):
    ordered = [stem(w) for w in re.findall(r"[a-z0-9]+", product["name"].casefold())]
    return [w for w in ordered if w != "fenix"]


def search(products, query):
    """Return (direct, partial, ambiguous) lists of product dicts.

    Direct: every query word is in the record, the query contains a whole alias,
    or the query uses the family name (so "Vault" always reaches both Vaults).
    """
    asked = words(query)
    if asked == {"fenix"}:
        return list(products), [], []
    asked.discard("fenix")
    if not asked:
        return [], [], []

    direct, partial = [], []
    for product in products:
        name = name_words(product)
        phrases = [words(alias) for alias in product["aliases"]]
        handles = set(name).union(*phrases)
        everything = handles | words(product["purpose"]) | words(product["id"])
        whole_phrase = any(p and p <= asked for p in phrases + [set(name)])
        family = bool(name) and name[0] in asked
        if asked <= everything or whole_phrase or family:
            exact = asked in phrases or asked == set(name)
            score = (exact, whole_phrase, len(asked & handles))
            direct.append((score, product))
        elif asked & handles:
            partial.append((len(asked & handles), product))

    # Stable sort: ties stay in ID order.
    direct = [p for _, p in sorted(direct, key=lambda item: item[0], reverse=True)]
    partial = [p for _, p in sorted(partial, key=lambda item: item[0], reverse=True)]

    ambiguous = []
    for family in sorted({name_words(p)[0] for p in direct if name_words(p)}):
        members = [p for p in direct if name_words(p)[:1] == [family]]
        named = [p for p in members if set(name_words(p)) <= asked]
        if family in asked and len(members) > 1 and len(named) != 1:
            ambiguous += members
    return direct, partial, ambiguous


def command_find(root, query):
    loaded = load_products(root)
    by_id = {product["id"]: (path, product, revs) for path, product, revs in loaded}
    products = [product for _, product, _ in loaded]
    direct, partial, ambiguous = search(products, query)

    def show(product):
        path, _, revisions = by_id[product["id"]]
        approved = reuse_approved(revisions)
        print(f"  {product['name']}  [{product['id']}]")
        print(f"    {product['purpose']}")
        print(f"    Record: {path.relative_to(root).as_posix()}")
        print(f"    Source: {product['source']['status']}")
        if revisions:
            print(f"    Latest: {revisions[-1]['id']} ({evidence(revisions[-1])})")
        else:
            print("    Latest: unknown")
        print(f"    Approved for reuse: {approved['id'] if approved else 'none recorded'}")
        print(f"    Untested: {untested(revisions)}")

    if not direct and not partial:
        print(f'No product matches "{query}".')
        return 0
    if direct:
        print("Direct matches")
        for product in direct:
            show(product)
    else:
        print("No direct match. Partial matches")
        for product in partial:
            show(product)

    shown = {p["id"] for p in (direct or partial)}
    related = []
    for product in direct:
        for other in product["related"]:
            if other not in shown and other in by_id:
                shown.add(other)
                related.append(by_id[other][1])
    if related:
        print("Related products")
        for product in related:
            show(product)
    if ambiguous:
        names = " or ".join(p["name"] for p in ambiguous)
        print(f"Ambiguous: confirm {names} before editing.")
    return 0


# --- Catalog ---------------------------------------------------------------

def cell(text):
    return " ".join(str(text).split()).replace("|", "\\|")


def render_catalog(root):
    lines = [
        "# FENIX catalog",
        "",
        "<!-- Generated by tools/forge.py catalog. Edit product records, not this file. -->",
        "",
        "| Product | Also called | Source | Latest known | Evidence for latest | Approved for reuse |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for path, product, revisions in load_products(root):
        base = path.parent.relative_to(root).as_posix()

        def link(revision):
            return f"[{revision['id']}]({base}/revisions/{revision['id']}/revision.json)"

        approved = reuse_approved(revisions)
        lines.append("| " + " | ".join([
            f"[{cell(product['name'])}]({base}/product.json)",
            cell(", ".join(product["aliases"])),
            product["source"]["status"],
            link(revisions[-1]) if revisions else "Unknown",
            evidence(revisions[-1]) if revisions else "None recorded",
            link(approved) if approved else "None recorded",
        ]) + " |")
    return "\n".join(lines) + "\n"


def command_catalog(root):
    errors = check_products(root)
    if errors:
        return report(errors, [])
    path = root / "CATALOG.md"
    content = render_catalog(root)
    if path.is_file() and path.read_text(encoding="utf-8") == content:
        print("CATALOG.md is already up to date.")
        return 0
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(content)
    print("CATALOG.md updated.")
    return 0


# --- Record ----------------------------------------------------------------

def save_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def settled(record):
    """A printed or decided revision keeps its files, because the evidence is about those files."""
    revision = read_json(record)
    return bool(revision["physical_test"]["reports"]) or revision["decision"]["status"] != "pending"


def add_files(record, rebuilt=False):
    """List what is in a revision folder. A part script also counts as the product's source."""
    folder, revision = record.parent, read_json(record)
    made = f"{revision['product']}-{revision['id']}"                 # cad.py names its files like this
    revision["files"] = [f for f in revision["files"] if (folder / f).exists() or not f.startswith(made)]
    if rebuilt and revision["digital_review"]["status"] == "passed":
        revision["digital_review"]["status"] = "unchecked"
        print("The part changed after its digital review. It needs the reviewer again.")
    revision["files"] += sorted(p.name for p in folder.iterdir() if p.is_file() and p != record
                                and p.name not in revision["files"] and not p.name.startswith("."))
    save_json(record, revision)
    path, script = folder.parent.parent / "product.json", f"revisions/{folder.name}/part.py"
    product = read_json(path)
    source = product["source"]
    if (folder / "part.py").is_file() and script not in source["files"]:
        source["files"].append(script)
        if source["status"] == "not-started":
            source["status"] = "available"
        save_json(path, product)


def refuse(errors):
    if errors:
        raise RecordError("; ".join(errors))


def command_new(root, args):
    path = root / "products" / args.product / "product.json"
    if path.is_file():
        product = read_json(path)
        if product["source"]["status"] == "pending-import":
            raise RecordError(f"the original files of {args.product} are not here yet. Import them, "
                              "or give a separate design its own ID")
    elif args.name and args.purpose and args.alias:
        product = dict(read_json(root / "templates/product.json"), id=args.product, name=args.name,
                       purpose=args.purpose, aliases=args.alias, revisions=[])
    else:
        raise RecordError("a new product needs --name, --purpose and at least one --alias")
    if args.revision in product["revisions"]:
        raise RecordError(f"{args.product} already has a revision {args.revision}")
    earlier = product["revisions"][-1:]
    product["revisions"] = product["revisions"] + [args.revision]
    record = revision_path(path, args.revision)
    revision = dict(read_json(root / "templates/revision.json"), product=args.product, id=args.revision,
                    date=args.date, based_on=earlier[0] if earlier else None, change=args.change)
    refuse([] if is_id(args.revision) else ["the revision needs lowercase letters, digits, dots or hyphens"])
    refuse(product_errors(product, path, root) + revision_errors(revision, record, product, root))
    save_json(path, product)
    save_json(record, revision)
    print(f"Created {record.parent.relative_to(root).as_posix()}/revision.json")
    script = path.parent / "revisions" / earlier[0] / "part.py" if earlier else None
    if script and script.is_file():
        shutil.copyfile(script, record.parent / "part.py")
        add_files(record)
        print(f"Copied part.py from {earlier[0]}. Edit the copy.")
    return command_catalog(root)


def command_review(root, args, revision):
    """Replace the digital review, or only its guide checks. The status follows from the checks."""
    mark = "Guide: " if args.guide else ""
    kept = [c for c in revision["digital_review"]["checks"] if mark and not c["check"].startswith(mark)]
    revision["brand_exceptions"] += [e for e in args.exception if e not in revision["brand_exceptions"]]
    checks = [{"role": role, "check": mark + text, "result": result, "reviewer": args.by}
              for role, given in (("brand-review", args.brand), ("quality-review", args.quality))
              for result, text in given]
    for item in checks:
        if item["result"] == "not-applicable":
            item["note"] = item["check"]
    checks = kept + checks
    failed = any(item["result"] == "failed" for item in checks)
    revision["digital_review"] = {
        "status": "failed" if failed else "passed" if reviewed(checks) else "unchecked",
        "checks": checks}


def command_printed(root, args, revision):
    test = revision["physical_test"]
    test["reports"].append({"date": args.date, "revision": args.revision, "setup": args.setup,
                            "observations": args.saw, "result": args.result})
    results = {item["result"] for item in test["reports"]}
    test["status"] = results.pop() if len(results) == 1 else "mixed"
    if revision["decision"].get("scope") == "reuse" and test["status"] != "passed":
        earlier = revision["decision"]
        revision["decision"] = {"status": "pending", "date": None, "scope": None, "statement":
                                f"Withdrawn by a later print. Was approved for reuse on {earlier['date']}: "
                                f"{earlier['statement']}"}
        print("The approval for reuse no longer holds. Ask Matt to decide again.")


def command_decide(root, args, revision):
    revision["decision"] = {"status": args.decision, "date": args.date, "scope": args.scope,
                            "statement": args.said}


def change_revision(root, args, change):
    path = root / "products" / args.product / "product.json"
    product, record = read_json(path), revision_path(path, args.revision)
    revision = read_json(record)
    change(root, args, revision)
    refuse(revision_errors(revision, record, product, root))
    save_json(record, revision)
    add_files(record)
    print(f"{args.product} {args.revision}: {evidence(revision)}")
    return command_catalog(root)


# --- Models ----------------------------------------------------------------

def version(match):
    return tuple(int(part) for part in match[1].split("."))


def command_models(root, listed):
    """Move each Codex model to the newest listed version of its own family."""
    newest = {}
    for match in filter(None, map(CODEX_MODEL.fullmatch, listed)):
        if match[2] not in newest or version(match) > version(newest[match[2]]):
            newest[match[2]] = match
    errors = []
    for path in codex_files(root):
        name, text = path.relative_to(root).as_posix(), path.read_text(encoding="utf-8")
        for _, model, _ in CODEX_PIN.findall(text):
            current = CODEX_MODEL.fullmatch(model)
            best = newest.get(current[2]) if current else None
            if not best:
                errors.append(f"{name}: no model from the family of '{model}' is listed")
            elif version(best) > version(current):
                text = text.replace(f'"{model}"', f'"{best[0]}"')
                with path.open("w", encoding="utf-8", newline="\n") as handle:
                    handle.write(text)
                print(f"{name}: {model} -> {best[0]}")
            else:
                print(f"{name}: {model} is the newest")
    for error in errors:
        print(f"ERROR    {error}")
    return 1 if errors else 0


# --- Check -----------------------------------------------------------------

def is_text(value):
    return isinstance(value, str) and bool(value.strip())


def is_date(value):
    try:
        datetime.date.fromisoformat(value)
    except (TypeError, ValueError):
        return False
    return True


def is_id(value):
    return isinstance(value, str) and bool(ID_PATTERN.fullmatch(value))


def field_errors(record, expected):
    errors = [f"missing required field '{f}'" for f in sorted(expected - record.keys())]
    errors += [f"unknown field '{f}'" for f in sorted(record.keys() - expected)]
    return errors


def file_errors(files, base, root):
    if not isinstance(files, list) or not all(is_text(f) for f in files):
        return ["file list must contain relative paths"]
    errors = []
    for name in files:
        target = (base / name).resolve()
        if root.resolve() not in target.parents or not target.exists():
            errors.append(f"file '{name}' does not exist in this repository")
    return errors


def status_errors(record, field, allowed):
    value = record.get(field)
    if not isinstance(value, dict):
        return [f"{field} must be an object with a status"]
    if not isinstance(value.get("status"), str) or value["status"] not in allowed:
        return [f"{field} status must be one of {sorted(allowed)}"]
    return []


def reviewed(checks):
    """Both kinds of review were done. Checks still pending are shown beside the status."""
    return {"brand-review", "quality-review"} <= {c["role"] for c in checks if c["result"] == "passed"}


def digital_errors(review):
    checks = review.get("checks")
    if not isinstance(checks, list):
        return ["digital_review needs a checks list"]
    errors = []
    for item in checks:
        if not isinstance(item, dict) or not all(
                is_text(item.get(k)) for k in ("role", "check", "result", "reviewer")):
            return ["each digital check needs role, check, result and reviewer"]
        if item["result"] not in {"passed", "failed", "pending", "not-applicable"}:
            errors.append(f"unknown digital check result '{item['result']}'")
        if item["result"] == "not-applicable" and not is_text(item.get("note")):
            errors.append(f"not-applicable {item['role']} check needs a note giving the reason")
    results = [item["result"] for item in checks]
    status = review["status"]
    if status == "failed" and "failed" not in results:
        errors.append("digital review claims failed without a failed check")
    if status != "failed" and "failed" in results:
        errors.append(f"digital review claims {status} but records a failed check")
    if status == "passed" and not reviewed(checks):
        errors.append("digital review claims passed without a passed quality-review check and a "
                      f"passed brand-review check against {BRAND_STANDARD}")
    return errors


def physical_errors(test, revision_id):
    reports = test.get("reports")
    if not isinstance(reports, list):
        return ["physical_test needs a reports list"]
    for item in reports:
        if not isinstance(item, dict) or not is_date(item.get("date")) or not all(
                is_text(item.get(k)) for k in ("revision", "setup", "observations", "result")):
            return ["each physical report needs date, revision, setup, observations and result"]
        if item["result"] not in {"passed", "failed", "mixed"}:
            return [f"unknown physical result '{item['result']}'"]
        if item["revision"] != revision_id:
            return [f"physical report is for revision '{item['revision']}', not '{revision_id}'"]
    results = {item["result"] for item in reports}
    expected = "untested" if not results else results.pop() if len(results) == 1 else "mixed"
    if test["status"] != expected:
        return [f"physical test claims {test['status']} but its reports show {expected}"]
    return []


def decision_errors(decision, physical_status):
    if decision["status"] == "pending":
        return []
    errors = []
    if not is_date(decision.get("date")) or not is_text(decision.get("statement")):
        errors.append(f"{decision['status']} decision needs Matt's statement and a date")
    if decision["status"] == "approved":
        if decision.get("scope") not in APPROVAL_SCOPE:
            errors.append(f"approval scope must be one of {sorted(APPROVAL_SCOPE)}")
        elif decision["scope"] == "reuse" and physical_status != "passed":
            errors.append("unsupported approval: reuse needs a passed physical test, "
                          f"found {physical_status}")
    return errors


def revision_errors(revision, path, product, root):
    errors = field_errors(revision, REVISION_FIELDS)
    if errors:
        return errors
    if revision["product"] != product["id"]:
        errors.append(f"belongs to product '{revision['product']}', not '{product['id']}'")
    if revision["id"] != path.parent.name:
        errors.append(f"id '{revision['id']}' does not match folder '{path.parent.name}'")
    if not is_date(revision["date"]):
        errors.append("date must be YYYY-MM-DD")
    if not is_text(revision["change"]):
        errors.append("change must describe this revision")
    listed = product["revisions"]
    based_on = revision["based_on"]
    if based_on is not None and (
            based_on not in listed or revision["id"] not in listed
            or listed.index(based_on) >= listed.index(revision["id"])):
        errors.append(f"based_on '{based_on}' is not an earlier revision of this product")
    if not isinstance(revision["brand_exceptions"], list) \
            or not all(is_text(e) for e in revision["brand_exceptions"]):
        errors.append("brand_exceptions must be a list of text entries")
    errors += file_errors(revision["files"], path.parent, root)

    shape = (status_errors(revision, "digital_review", DIGITAL_STATUS)
             + status_errors(revision, "physical_test", PHYSICAL_STATUS)
             + status_errors(revision, "decision", DECISION_STATUS))
    if shape:
        return errors + shape
    errors += digital_errors(revision["digital_review"])
    errors += physical_errors(revision["physical_test"], revision["id"])
    errors += decision_errors(revision["decision"], revision["physical_test"]["status"])
    return errors


def product_errors(product, path, root):
    errors = field_errors(product, PRODUCT_FIELDS)
    if errors:
        return errors
    if not is_id(product["id"]):
        errors.append("id must use lowercase letters, digits, dots and hyphens")
    elif product["id"] != path.parent.name:
        errors.append(f"id '{product['id']}' does not match folder '{path.parent.name}'")
    for field in ("name", "purpose"):
        if not is_text(product[field]):
            errors.append(f"{field} must not be empty")
    for field in ("aliases", "revisions", "related"):
        if not isinstance(product[field], list) or not all(is_text(v) for v in product[field]):
            errors.append(f"{field} must be a list of text entries")
        elif len(set(product[field])) != len(product[field]):
            errors.append(f"{field} contains a repeated entry")

    source = product["source"]
    if not isinstance(source, dict) or source.keys() != {"status", "leads", "files"}:
        errors.append("source needs exactly status, leads and files")
    else:
        errors += status_errors(product, "source", SOURCE_STATUS)
        if not isinstance(source["leads"], list) or not all(is_text(v) for v in source["leads"]):
            errors.append("source leads must be a list of text entries")
        errors += file_errors(source["files"], path.parent, root)
        if source["status"] == "available" and not source["files"]:
            errors.append("source claims available but lists no files")
        if source["status"] == "pending-import" and product["revisions"]:
            errors.append("revisions must stay empty until the source is inspected")
    return errors


def check_products(root):
    errors = []
    paths = product_paths(root)
    if not paths:
        return ["products/: no product records found"]
    products_dir = root / "products"
    for folder in sorted(p for p in products_dir.iterdir() if p.is_dir()):
        if not (folder / "product.json").is_file():
            errors.append(f"products/{folder.name}: missing product.json")

    seen, valid = {}, []
    for path in paths:
        label = path.relative_to(root).as_posix()
        try:
            product = read_json(path)
        except RecordError as exc:
            errors.append(f"{label}: {exc}")
            continue
        product_id = product.get("id")
        if isinstance(product_id, str):
            if product_id in seen:
                errors.append(f"{label}: duplicate id '{product_id}', also in {seen[product_id]}")
            seen.setdefault(product_id, label)
        found = product_errors(product, path, root)
        errors += [f"{label}: {e}" for e in found]
        if not found:
            valid.append((path, label, product))

    for path, label, product in valid:
        for other in product["related"]:
            if other == product["id"] or other not in seen:
                errors.append(f"{label}: related product '{other}' does not exist")
        folder = path.parent / "revisions"
        on_disk = {p.name for p in folder.iterdir() if p.is_dir()} if folder.is_dir() else set()
        for name in sorted(on_disk - set(product["revisions"])):
            errors.append(f"{label}: revision folder '{name}' is not listed")
        for name in product["revisions"]:
            if not is_id(name):
                errors.append(f"{label}: invalid revision id '{name}'")
                continue
            record = revision_path(path, name)
            record_label = record.relative_to(root).as_posix()
            try:
                revision = read_json(record)
            except RecordError as exc:
                errors.append(f"{record_label}: {exc}")
                continue
            errors += [f"{record_label}: {e}"
                       for e in revision_errors(revision, record, product, root)]
    return errors


def markdown_links(path):
    """Yield local link targets, resolved against the file that contains them."""
    text = re.sub(r"```.*?```", "", path.read_text(encoding="utf-8"), flags=re.S)
    for target in re.findall(r"\]\(([^)\s]+)\)", text):
        target = target.split("#")[0]
        if target and not re.match(r"[a-z][a-z0-9+.-]*:", target, flags=re.I):
            yield target, (path.parent / target).resolve()


def check_guidance(root):
    """Entry files, role routing, the brand requirement and Markdown links."""
    errors = []

    def links(path):
        return {resolved for _, resolved in markdown_links(path)}

    for name in ENTRY_FILES:
        path = root / name
        if not path.is_file():
            errors.append(f"{name}: missing assistant entry file")
            continue
        lines = path.read_text(encoding="utf-8").splitlines()
        for target in ENTRY_TARGETS:
            if f"@{target}" not in lines or not (root / target).is_file():
                errors.append(f"{name}: needs the line @{target}")

    brand = (root / BRAND_STANDARD).resolve()
    if not brand.is_file():
        errors.append(f"{BRAND_STANDARD}: missing brand standard")
    dispatch = root / "dispatch.md"
    routed = links(dispatch) if dispatch.is_file() else set()
    if dispatch.is_file() and brand not in routed:
        errors.append(f"dispatch.md: must link to {BRAND_STANDARD}")
    roles = sorted((root / "roles").glob("*.md"))
    if not roles:
        errors.append("roles/: no role instructions found")
    for role in roles:
        if role.resolve() not in routed:
            errors.append(f"roles/{role.name}: not listed in dispatch.md")
        if brand not in links(role):
            errors.append(f"roles/{role.name}: must link to {BRAND_STANDARD}")

    for path in sorted(root.rglob("*.md")):
        relative = path.relative_to(root)
        if any(part.startswith(".") for part in relative.parts):
            continue
        for target, resolved in markdown_links(path):
            if not resolved.exists():
                errors.append(f"{relative.as_posix()}: broken link to '{target}'")
    return errors


def codex_files(root):
    return sorted((root / ".codex").rglob("*.toml"))


def check_agents(root):
    """Each agent role exists for both assistants, reads its files and follows new models."""
    errors = []
    for role in sorted(p.stem for p in (root / "roles").glob("*.md")):
        for name in (f".claude/agents/{role}.md", f".codex/agents/{role}.toml"):
            path = root / name
            if not path.is_file():
                errors.append(f"{name}: missing agent")
                continue
            text = path.read_text(encoding="utf-8")
            errors += [f"{name}: must send the agent to {target}"
                       for target in (CORE_STANDARD, BRAND_STANDARD, f"roles/{role}.md")
                       if target not in text]
    for path in sorted((root / ".claude/agents").glob("*.md")):
        model = re.search(r"^model:\s*(\S+)\s*$", path.read_text(encoding="utf-8"), re.M)
        if not model or model[1] not in CLAUDE_FAMILIES:
            errors.append(f"{path.relative_to(root).as_posix()}: model must be a family name "
                          f"({', '.join(sorted(CLAUDE_FAMILIES))}), so it follows new releases")
    settings = root / ".claude/settings.json"
    if not settings.is_file() or read_json(settings).get("model") not in CLAUDE_FAMILIES:
        errors.append(".claude/settings.json: model must be a family name")
    for path in codex_files(root):
        pins = CODEX_PIN.findall(path.read_text(encoding="utf-8"))
        if len(pins) != 1 or not CODEX_MODEL.fullmatch(pins[0][1]):
            errors.append(f"{path.relative_to(root).as_posix()}: needs one model such as "
                          "gpt-6.3-astra")
    return errors


def command_check(root):
    errors = check_products(root)
    if not errors:
        catalog = root / "CATALOG.md"
        if not catalog.is_file() or catalog.read_text(encoding="utf-8") != render_catalog(root):
            errors.append("CATALOG.md: stale; run python tools/forge.py catalog")
    errors += check_guidance(root) + check_agents(root)
    notes = []
    if not errors:
        for _, product, _ in load_products(root):
            source = product["source"]
            if source["status"] == "pending-import":
                leads = ", ".join(source["leads"]) or "no filename known"
                notes.append(f"{product['id']}: source pending import ({leads})")
    return report(errors, notes)


def report(errors, notes):
    for note in notes:
        print(f"PENDING  {note}")
    for error in errors:
        print(f"ERROR    {error}")
    print(f"Check failed: {len(errors)} error(s)." if errors else "Check passed.")
    return 1 if errors else 0


def main(argv=None, root=ROOT):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    today = datetime.date.today().isoformat()
    parser = argparse.ArgumentParser(description="FENIX Forge records")
    commands = parser.add_subparsers(dest="command", required=True)
    find = commands.add_parser("find", help="search products by everyday words")
    find.add_argument("query", nargs="+")

    def revision_command(name, text):
        command = commands.add_parser(name, help=text, description=text)
        command.add_argument("product")
        command.add_argument("revision")
        command.add_argument("--date", default=today, help="YYYY-MM-DD, default today")
        return command

    new = revision_command("new", "start a revision, and the product if it is new")
    new.add_argument("--change", required=True, help="one sentence: what is different")
    new.add_argument("--name", help="new product only, for example 'FENIX Glide'")
    new.add_argument("--purpose", help="new product only, one short sentence")
    new.add_argument("--alias", action="append", help="new product only, an everyday phrase; repeat")
    review = revision_command("review", "record every check of a part, replacing its last review")
    review.add_argument("--guide", action="store_true",
                        help="the checks are about a guide or image; keep the part's checks")
    review.add_argument("--by", required=True, help="who reviewed")
    for name in ("--brand", "--quality"):
        review.add_argument(name, nargs=2, action="append", default=[], metavar=("RESULT", "CHECK"),
                            help="passed, failed, pending or not-applicable, then the check; repeat")
    review.add_argument("--exception", action="append", default=[],
                        help="a brand exception and its reason; repeat")
    printed = revision_command("printed", "add a print report")
    printed.add_argument("result", choices=sorted(PHYSICAL_STATUS - {"untested"}))
    printed.add_argument("--setup", required=True, help="part, material and settings")
    printed.add_argument("--saw", required=True, help="Matt's observations, in Matt's words")
    decide = revision_command("decide", "record Matt's decision")
    decide.add_argument("decision", choices=sorted(DECISION_STATUS - {"pending"}))
    decide.add_argument("--scope", choices=sorted(APPROVAL_SCOPE), help="for an approval")
    decide.add_argument("--said", required=True, help="Matt's words")

    commands.add_parser("catalog", help="regenerate CATALOG.md after editing records by hand")
    commands.add_parser("check", help="validate the repository without changing it")
    models = commands.add_parser("models", help="move Codex models to the newest of the given IDs")
    models.add_argument("listed", nargs="+", metavar="ID")

    args = parser.parse_args(argv)
    if args.command == "catalog":
        return command_catalog(root)
    if args.command == "check":
        return command_check(root)
    if args.command == "models":
        return command_models(root, args.listed)
    try:
        if args.command == "find":
            return command_find(root, " ".join(args.query))
        if args.command == "new":
            return command_new(root, args)
        return change_revision(root, args, {"review": command_review, "printed": command_printed,
                                            "decide": command_decide}[args.command])
    except RecordError as exc:
        print(f"Not saved: {exc}." if args.command != "find" else
              f"A product record is damaged ({exc}). Run: python tools/forge.py check", file=sys.stderr)
    except (KeyError, TypeError) as exc:
        print(f"A product record is damaged ({exc}). Run: python tools/forge.py check", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
