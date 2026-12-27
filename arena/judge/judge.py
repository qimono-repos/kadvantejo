"""Judge a team: run its solution on every instance and MEASURE the energy ourselves.

The team never reports an energy. We rebuild its circuit from OpenQASM and compute
<H> exactly, so a wrong or invented number cannot get in. What the team must state is
its error bar. Verdicts and ranking are the Clojure referee's job (src/arena).

Usage: python judge/judge.py TEAM [--sealed FILE] [--cpu SECONDS]
"""
import argparse
import hashlib
import json
import pathlib
import subprocess
import sys
import tempfile

import numpy as np
from qiskit import QuantumCircuit, qasm3
from qiskit.quantum_info import SparsePauliOp, Statevector

ROOT = pathlib.Path(__file__).resolve().parent.parent
ROUND = ROOT / "rounds" / "round-1"
ALLOWED = {"rz", "sx", "x", "cx", "barrier"}
SHORTCUTS = {"initialize", "state_preparation", "unitary", "isometry"}


def parse(text):
    """Read the flat QASM we asked for, and refuse anything else in it."""
    qc = QuantumCircuit.from_qasm_str(to_qasm2(text))
    bad = {i.operation.name for i in qc.data} - ALLOWED
    if bad:
        raise ValueError(f"gates not allowed: {sorted(bad)}")
    return qc


def to_qasm2(text):
    """The flat circuit uses four gates that are spelled the same in OpenQASM 2."""
    out, reg, phase = ["OPENQASM 2.0;", 'include "qelib1.inc";'], None, 0
    for line in (ln.strip() for ln in text.splitlines()):
        if not line or line.startswith(("OPENQASM", "include", "//", "gphase")):
            continue
        if line.startswith("qubit["):
            size, reg = line[6:-1].split("] ")
            line = f"qreg {reg}[{size}];"
        out.append(line)
    return "\n".join(out)


def measure(inst, result):
    qc = parse(result["qasm3"])
    n = inst["n_qubits"]
    if qc.num_qubits != n:
        raise ValueError(f"expected {n} qubits, got {qc.num_qubits}")
    psi = Statevector(qc)
    h = SparsePauliOp.from_list([(p, c) for p, c in inst["paulis"]])
    probs = psi.probabilities()
    count = np.array([bin(i).count("1") for i in range(2 ** n)])
    electrons = float(probs @ count)
    return {"energy": float(psi.expectation_value(h).real), "electrons": round(electrons, 6),
            "cx": int(qc.count_ops().get("cx", 0)), "depth": qc.depth()}


def judge(team, instances, references, cpu):
    solution = ROUND / "teams" / team / "solution.py"
    rows = []
    for inst in instances:
        ref = references[inst["name"]]
        row = {"instance": inst["name"], "reference": ref["energy"], "uncertainty": ref["uncertainty"]}
        with tempfile.TemporaryDirectory() as tmp:
            tmp = pathlib.Path(tmp)
            (tmp / "instance.json").write_text(json.dumps(inst))
            cmd = [sys.executable, "-I", "-W", "ignore", str(ROOT / "judge" / "run_solution.py"),
                   str(solution), str(tmp / "instance.json"), str(tmp / "out.json"), str(cpu)]
            try:
                p = subprocess.run(cmd, cwd=tmp, env={"PATH": "/usr/bin:/bin", "HOME": str(tmp)},
                                   capture_output=True, text=True, timeout=2 * cpu + 60)
                if p.returncode:
                    raise RuntimeError((p.stderr.strip().splitlines() or [f"exit code {p.returncode}"])[-1][:200])
                res = json.loads((tmp / "out.json").read_text())
                if set(res["source_gates"]) & SHORTCUTS:
                    raise ValueError("loads a precomputed state instead of building it with gates")
                row |= measure(inst, res) | {"error_bar": res["error_bar"], "core_seconds": res["core_seconds"]}
            except subprocess.TimeoutExpired:
                row["error"] = "out of time"
            except Exception as err:
                row["error"] = f"{type(err).__name__}: {err}"
        rows.append(row)
        print(team, {k: v for k, v in row.items() if k != "reference"}, file=sys.stderr)
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("team")
    ap.add_argument("--sealed")
    ap.add_argument("--cpu", type=int, default=900)
    a = ap.parse_args()
    if a.sealed:
        blob = pathlib.Path(a.sealed).read_bytes()
        if hashlib.sha256(blob).hexdigest() != json.loads((ROUND / "commitment.json").read_text())["sha256"]:
            sys.exit("sealed file does not match the published commitment")
        box = json.loads(blob)
        instances, refs, stage = box["instances"], box["references"], "sealed"
    else:
        instances = [json.loads(p.read_text()) for p in sorted((ROUND / "instances").glob("*.json"))]
        refs, stage = json.loads((ROUND / "public_references.json").read_text()), "public"
    rows = judge(a.team, instances, {r["name"]: r for r in refs}, a.cpu)
    code = (ROUND / "teams" / a.team / "solution.py").read_bytes()
    out = ROUND / "teams" / a.team / f"result-{stage}.json"
    out.write_text(json.dumps({"team": a.team, "stage": stage, "solution_sha256": hashlib.sha256(code).hexdigest(),
                               "house": a.team == "house", "results": rows}, indent=2) + "\n")


main()
