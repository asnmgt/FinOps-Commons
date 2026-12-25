#!/usr/bin/env python3
"""Build a Finance Context Pack: short, plain files an AI assistant can use.

Reads pack.yaml (one project's facts) and context.yaml (your organization's
approval limits), checks them, does the arithmetic, and writes plain text
files. The AI reads the totals. It does not work them out.

Usage:
    python ai/context-pack/build_pack.py                 # uses pack.yaml
    python ai/context-pack/build_pack.py --example       # made-up project
    python ai/context-pack/build_pack.py --check         # check only
    python ai/context-pack/build_pack.py --for-test      # leave out the answers

Needs PyYAML. Output goes to rendered/context-pack/ (git-ignored).
"""

from __future__ import annotations

import argparse
import csv
import re
import sys
from datetime import date
from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError:
    print("ERROR: PyYAML is required. Install with:  pip install pyyaml", file=sys.stderr)
    sys.exit(1)

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
EXAMPLE = Path(__file__).resolve().parent / "pack.example.yaml"
PACK = REPO_ROOT / "pack.yaml"
CONTEXT = REPO_ROOT / "context.yaml"
OUT = REPO_ROOT / "rendered" / "context-pack"
STALE_AFTER_DAYS = 35  # one monthly review, plus a few days

ANSWERS = "04-tested-questions.md"

STATUSES = ("received", "awarded", "pending")
LIMIT_LABELS = {
    "dfo_review": "Finance director review above",
    "board_secondary": "Board president's second approval above",
    "competitive_bids": "Three bids needed above",
    "board_exception": "Full board approval above",
    "deviation": "Budget change needs approval above",
}
PRIVATE_KEYS = re.compile(
    r"(^|_)(ssn|social_security|tin|routing|iban|account_number|card_number|"
    r"donor|donors|salary|salaries|payroll|wage|wages)(_|$)", re.I)
PRIVATE_TEXT = (
    (re.compile(r"\b\d{3}-\d{2}-\d{4}\b"), "looks like a Social Security number"),
    (re.compile(r"\b\d(?:[ -]?\d){12,18}\b"), "looks like a card number"),
    (re.compile(r"\b\d{8,17}\b"), "looks like an account number"),
)


def money(n: float) -> str:
    text = f"${abs(n):,.0f}" if float(n).is_integer() else f"${abs(n):,.2f}"
    return f"-{text}" if n < 0 else text


def _walk(node: Any, path: str = ""):
    if isinstance(node, dict):
        for k, v in node.items():
            here = f"{path}.{k}" if path else str(k)
            yield here, str(k), None
            yield from _walk(v, here)
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from _walk(v, f"{path}[{i}]")
    else:
        yield path, None, node


def find_private(pack: dict) -> list[str]:
    """Catch the common kinds of private data. A person must still read the file."""
    found = []
    for path, key, value in _walk(pack):
        if key is not None:
            if PRIVATE_KEYS.search(key):
                found.append(f"{path}: this field should not be in the pack")
        elif value is not None and not isinstance(value, (date, bool)):
            for pattern, why in PRIVATE_TEXT:
                # Never print the value itself: the point is to keep it out of sight.
                if pattern.search(str(value)):
                    found.append(f"{path}: {why}")
                    break
    return found


def check(pack: dict) -> list[str]:
    """Return every problem that should stop the build."""
    errors: list[str] = []

    def need(row: Any, fields: tuple[str, ...], where: str) -> bool:
        if not isinstance(row, dict):
            errors.append(f"{where}: expected a set of fields")
            return False
        gaps = [f for f in fields if row.get(f) in (None, "", [])]
        errors.extend(f"{where}: missing {f}" for f in gaps)
        return not gaps

    def is_amount(row: dict, field: str, where: str) -> None:
        v = row.get(field)
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            errors.append(f"{where}: {field} must be a plain number, such as 42000")
        elif v < 0:
            errors.append(f"{where}: {field} cannot be negative")

    def is_date(row: dict, field: str, where: str) -> None:
        if type(row.get(field)) is not date:
            errors.append(f"{where}: {field} must be a date like 2027-01-31")

    for section in ("project", "position", "limits"):
        if not isinstance(pack.get(section), dict):
            errors.append(f"{section}: missing")
    if errors:
        return errors + find_private(pack)

    need(pack["project"], ("name", "goals", "who_decides"), "project")
    for i, row in enumerate(pack["project"].get("key_dates") or []):
        if need(row, ("date", "what"), f"project.key_dates[{i}]"):
            is_date(row, "date", f"project.key_dates[{i}]")
    for i, row in enumerate(pack["project"].get("who_decides") or []):
        need(row, ("what", "who"), f"project.who_decides[{i}]")

    funds = {"general"}
    for i, g in enumerate(pack.get("grants") or []):
        where = f"grants[{i}]"
        if not need(g, ("id", "name", "status", "award", "start", "end", "pays_for", "source"), where):
            continue
        if g["id"] in funds:
            errors.append(f"{where}: id '{g['id']}' is used twice")
        funds.add(g["id"])
        if g["status"] not in STATUSES:
            errors.append(f"{where}: status must be one of {', '.join(STATUSES)}")
        is_amount(g, "award", where)
        is_date(g, "start", where)
        is_date(g, "end", where)
        for d in g.get("reports_due") or []:
            if type(d) is not date:
                errors.append(f"{where}: reports_due must hold dates like 2027-01-31")

    for i, row in enumerate(pack.get("sponsor_rules") or []):
        need(row, ("rule", "source"), f"sponsor_rules[{i}]")

    position = pack["position"]
    is_date(position, "as_of", "position")
    if not position.get("cash"):
        errors.append("position: missing cash")
    for name, fields, when in (("cash", ("fund", "amount", "source"), None),
                               ("commitments", ("what", "fund", "amount", "due", "source"), "due"),
                               ("expected", ("what", "fund", "amount", "date", "source"), "date")):
        for i, row in enumerate(position.get(name) or []):
            where = f"position.{name}[{i}]"
            if not need(row, fields, where):
                continue
            is_amount(row, "amount", where)
            if when:
                is_date(row, when, where)
            if row["fund"] not in funds:
                errors.append(f"{where}: fund '{row['fund']}' does not match a grant id or 'general'")

    for i, row in enumerate(pack.get("questions") or []):
        where = f"questions[{i}]"
        if need(row, ("ask", "answer", "checked_by", "checked_on"), where):
            is_date(row, "checked_on", where)
    need(pack["limits"], ("ask_a_person", "never_include"), "limits")
    return errors + find_private(pack)


def balances(pack: dict) -> list[dict]:
    """Money on hand less money promised, per fund. Expected money is left out."""
    position = pack["position"]
    rows: dict[str, dict] = {}
    for kind in ("cash", "commitments"):
        for line in position.get(kind) or []:
            row = rows.setdefault(line["fund"], {"fund": line["fund"], "cash": 0, "commitments": 0})
            row[kind] += line["amount"]
    for row in rows.values():
        row["free"] = row["cash"] - row["commitments"]
    return list(rows.values())


def warnings(pack: dict, today: date, sample_limits: bool) -> list[str]:
    out = []
    as_of = pack["position"]["as_of"]
    age = (today - as_of).days
    if age > STALE_AFTER_DAYS:
        out.append(f"These numbers are {age} days old. Update them before relying on them.")
    if age < 0:
        out.append(f"The numbers are dated {as_of}, which is in the future. Check the date.")
    names = {g["id"]: g["name"] for g in pack.get("grants") or []}
    for row in balances(pack):
        if row["free"] < 0:
            out.append(f"{names.get(row['fund'], 'General money')} has promised "
                       f"{money(-row['free'])} more than it has on hand.")
    for q in pack.get("questions") or []:
        if q["checked_on"] < as_of:
            out.append(f"Answer not checked since the numbers changed: {q['ask']}")
    if sample_limits:
        out.append("No context.yaml found, so approval limits are left out. Run ai/init.py to set them.")
    return out


def _bullets(items: list) -> str:
    return "\n".join(f"- {x}" for x in items) or "- None listed"


def render_files(pack: dict, limits: dict | None, notes: list[str]) -> dict[str, str]:
    project, position = pack["project"], pack["position"]
    grants = pack.get("grants") or []
    names = {g["id"]: g["name"] for g in grants} | {"general": "General money"}
    as_of = position["as_of"]
    head = f"Project: {project['name']}  \nNumbers as of: {as_of}\n"

    start = f"""# Start here

{head}
You are helping people who work on {project['name']}. Use the files in this pack.

1. Use the numbers as written. Do not add up, estimate or guess new ones.
2. Give the date and the source with every number.
3. Money that is expected has not arrived. Never call it available.
4. If the answer is not in the pack, say so and name who to ask.
5. If two facts disagree, show both and pass it to a person.
6. Follow the limits in `05-limits.md`.

## Files

- `01-project-facts.md`: goals, funders, key dates and who decides what
- `02-money-rules.md`: what each grant allows, sponsor rules and approval limits
- `03-where-things-stand.md`: money on hand, promised and expected
- `04-tested-questions.md`: questions a person has checked
- `05-limits.md`: what to pass to a person, and what never goes in
"""
    if notes:
        start += "\n## Read this first\n\n" + _bullets(notes) + "\n"

    facts = f"# Project facts\n\n{head}\n## Goals\n\n{_bullets(project['goals'])}\n"
    if project.get("fiscal_sponsor"):
        facts += f"\nFiscal sponsor: {project['fiscal_sponsor']}\n"
    facts += "\n## Funders\n\n" + _bullets([f"{g['name']} ({g['status']}): {money(g['award'])}" for g in grants]) + "\n"
    dates = sorted(project.get("key_dates") or [], key=lambda d: d["date"])
    facts += "\n## Key dates\n\n" + _bullets([f"{d['date']}: {d['what']}" for d in dates]) + "\n"
    facts += "\n## Who decides what\n\n" + _bullets([f"{d['what']}: {d['who']}" for d in project["who_decides"]]) + "\n"

    rules = f"# Money rules\n\n{head}"
    for g in grants:
        reports = ", ".join(str(d) for d in g.get("reports_due") or []) or "none listed"
        rules += (f"\n## {g['name']}\n\nStatus: {g['status']}. Award: {money(g['award'])}. "
                  f"Runs {g['start']} to {g['end']}.\n\nPays for:\n\n{_bullets(g['pays_for'])}\n\n"
                  f"Does not pay for:\n\n{_bullets(g.get('does_not_pay_for') or [])}\n\n"
                  f"Reports due: {reports}\n\nSource: {g['source']}\n")
    rules += "\n## Sponsor rules\n\n" + _bullets(
        [f"{r['rule']} (Source: {r['source']})" for r in pack.get("sponsor_rules") or []]) + "\n"
    rules += "\n## Approval limits\n\n"
    if limits:
        rules += _bullets([f"{LIMIT_LABELS[k]}: {limits[k]}" for k in LIMIT_LABELS if limits.get(k)]) + "\n"
    else:
        rules += "Not set. Ask the finance director before relying on any approval limit.\n"

    stand = (f"# Where things stand\n\n{head}\nA script worked out these totals from the checked records. Use them as they are.\n\n"
             "| Money | On hand | Already promised | Free to commit |\n| --- | ---: | ---: | ---: |\n")
    for row in balances(pack):
        stand += f"| {names[row['fund']]} | {money(row['cash'])} | {money(row['commitments'])} | {money(row['free'])} |\n"
    stand += "\nFree to commit still has to follow each grant's rules.\n\n## On hand\n\n"
    stand += _bullets([f"{names[c['fund']]}: {money(c['amount'])} (Source: {c['source']})" for c in position["cash"]])
    stand += "\n\n## Promised and not yet paid\n\n" + _bullets(
        [f"{c['what']}: {money(c['amount'])} from {names[c['fund']]}, due {c['due']} (Source: {c['source']})"
         for c in position.get("commitments") or []])
    stand += "\n\n## Expected, not available\n\n" + _bullets(
        [f"{c['what']}: {money(c['amount'])}, hoped for {c['date']} (Source: {c['source']})"
         for c in position.get("expected") or []]) + "\n"

    asked = f"# Tested questions\n\n{head}"
    for q in pack.get("questions") or []:
        asked += f"\n## {q['ask']}\n\n{q['answer']}\n\nChecked by {q['checked_by']} on {q['checked_on']}.\n"

    lim = pack["limits"]
    stop = (f"# Limits\n\n{head}\n## Pass these to a person\n\n{_bullets(lim['ask_a_person'])}\n"
            f"\n## Never put these in the pack or the chat\n\n{_bullets(lim['never_include'])}\n"
            "\nThe AI may explain and draft. It never sends, signs, pays or files.\n")

    return {"00-start-here.md": start, "01-project-facts.md": facts, "02-money-rules.md": rules,
            "03-where-things-stand.md": stand, "04-tested-questions.md": asked, "05-limits.md": stop}


def load_yaml(path: Path) -> dict:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path.name} is empty or is not a set of fields")
    return data


def without_answers(files: dict[str, str]) -> dict[str, str]:
    """Drop the checked answers, so a test measures the facts and not the answer key."""
    out = {k: v for k, v in files.items() if k != ANSWERS}
    out["00-start-here.md"] = "".join(
        line for line in out["00-start-here.md"].splitlines(True) if ANSWERS not in line)
    return out


def build(pack_path: Path, context_path: Path = CONTEXT, today: date | None = None):
    """Return (files, warnings, pack). Raises ValueError listing every problem."""
    pack = load_yaml(pack_path)
    errors = check(pack)
    if errors:
        raise ValueError("\n".join(errors))
    limits = load_yaml(context_path).get("thresholds") if context_path.exists() else None
    notes = warnings(pack, today or date.today(), limits is None)
    return render_files(pack, limits, notes), notes, pack


def main() -> int:
    ap = argparse.ArgumentParser(description="Build a Finance Context Pack.")
    ap.add_argument("--pack", type=Path, default=PACK, help="Source file (default: pack.yaml)")
    ap.add_argument("--example", action="store_true", help="Use the made-up example project")
    ap.add_argument("--check", action="store_true", help="Check the source file and write nothing")
    ap.add_argument("--for-test", action="store_true",
                    help="Leave out the checked answers and write a test sheet")
    ap.add_argument("--out", type=Path, default=OUT, help="Output folder (default: rendered/context-pack)")
    args = ap.parse_args()

    source = EXAMPLE if args.example else args.pack
    if not source.exists():
        print(f"ERROR: {source} not found. Copy ai/context-pack/pack.example.yaml to pack.yaml, "
              "or try --example.", file=sys.stderr)
        return 1
    try:
        files, notes, pack = build(source)
    except (ValueError, yaml.YAMLError) as e:
        print(f"Nothing was built. Fix these first:\n{e}", file=sys.stderr)
        return 1

    for note in notes:
        print(f"NOTE: {note}", file=sys.stderr)
    if args.check:
        print("The source file passed its checks.")
        return 0

    if args.for_test:
        files = without_answers(files)
    args.out.mkdir(parents=True, exist_ok=True)
    for old in [*args.out.glob("0?-*.md"), args.out / "test-sheet.csv"]:
        old.unlink(missing_ok=True)  # so an earlier build cannot leave answers behind
    for name, text in files.items():
        (args.out / name).write_text(text, encoding="utf-8")
    if args.for_test:
        # The answer key is for the tester. Do not load this file into the AI.
        with (args.out / "test-sheet.csv").open("w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["question", "checked answer", "with the pack? (yes/no)", "right? (yes/no)",
                        "fixes needed", "minutes", "notes"])
            for q in pack.get("questions") or []:
                for with_pack in ("no", "yes"):
                    w.writerow([q["ask"], q["answer"], with_pack, "", "", "", ""])
    extra = " and test-sheet.csv (keep that one out of the AI)" if args.for_test else ""
    print(f"Built {len(files)} files{extra} in {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
