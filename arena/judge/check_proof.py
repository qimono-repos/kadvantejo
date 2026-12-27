"""Compile a team's proof.lean and say which theorems are really proved.

A theorem counts when it fits the judge's own copy of the statement (lean/Check.lean) and
rests only on Lean's three standard axioms. `sorry` shows up as the axiom sorryAx.

Lean runs code while it compiles, so read the entry first and run this where there are no
secrets. The word list below stops accidents, not an attacker.

Usage: python judge/check_proof.py PROOF.lean [--out proof.json]
"""
import argparse
import json
import pathlib
import re
import subprocess
import sys

LEAN = pathlib.Path(__file__).resolve().parent.parent / "lean"
STANDARD = {"propext", "Classical.choice", "Quot.sound"}
FORBIDDEN = ["axiom", "native_decide", "unsafe", "opaque", "implemented_by", "extern", "macro",
             "macro_rules", "syntax", "elab", "elab_rules", "notation", "run_cmd", "run_tac",
             "run_meta", "initialize", "set_option", "#eval", "#exit", "debug.skipKernelTC"]
NAMES = {"weinstein": "Judge.weinstein", "temple": "Judge.temple", "ours": "Entry.ours"}


def refuse(source):
    code = re.sub(r"/-.*?-/|--[^\n]*", " ", source, flags=re.S)
    bad = [w for w in FORBIDDEN if re.search(rf"(?<![\w.]){re.escape(w)}(?![\w])", code)]
    bad += [m for m in re.findall(r"^\s*(?:public\s+)?import\s+(\S+)", code, flags=re.M)
            if m.split(".")[0] != "Mathlib"]
    return bad


def axioms(output, name):
    """None when the name does not exist, else the set of axioms it rests on."""
    if re.search(rf"'{re.escape(name)}' does not depend on any axioms", output):
        return set()
    found = re.search(rf"'{re.escape(name)}' depends on axioms: \[(.*?)\]", output, flags=re.S)
    return {a.strip() for a in found.group(1).split(",")} if found else None


def check(source):
    bad = refuse(source)
    if bad:
        return {"proved": [], "error": f"not allowed: {bad}"}
    (LEAN / "Submission.lean").write_text(source)
    run = subprocess.run(["lake", "build", "Check"], cwd=LEAN, capture_output=True, text=True, timeout=1800)
    output = run.stdout + run.stderr
    rests_on = {short: axioms(output, full) for short, full in NAMES.items()}
    proved = [s for s, a in rests_on.items() if a is not None and a <= STANDARD]
    errors = [ln for ln in output.splitlines() if ln.startswith("error:")][:5]
    statement = re.search(r"@Entry\.ours : (.*?)(?=\n(?:info|warning|error|Build|✔|⚠|✖)|\Z)", output, flags=re.S)
    return {"proved": proved, "ours": statement.group(1).strip() if statement else None, "errors": errors}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("proof", type=pathlib.Path)
    ap.add_argument("--out", type=pathlib.Path)
    args = ap.parse_args()
    result = check(args.proof.read_text())
    text = json.dumps(result, indent=1, ensure_ascii=False)
    print(text)
    if args.out:
        args.out.write_text(text + "\n")
    sys.exit(0 if len(result["proved"]) == 3 else 1)
