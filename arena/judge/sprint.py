"""SPRINT judge: reads a list of moves, finds the angles, builds the circuit, counts CX gates.

Why it is fast: this N2 has 3 spin-up and 3 spin-down electrons in 6 orbitals, and no move
changes that, so only 400 of the 4096 basis states ever matter. A move rotates pairs of
those states, and one backward pass gives the exact slope of every angle at once.

Why to trust it: the fast part only proposes angles. The CX count and the energy on the
board come from the transpiled Qiskit circuit and the full 12-qubit Hamiltonian, and the
judge stops if the two energies differ.

Conventions: orbital p has spin up on qubit 2p and spin down on qubit 2p + 1. Qubit 0 is
the rightmost letter of a Pauli string (Qiskit). Python because Qiskit exists only there (P1).

Usage: python judge/sprint.py TEAM/attempt-1.txt [--sealed FILE] [--export DIR]
Prints the message for the team, and saves TEAM/attempt-1.json for the board.
"""
import argparse
import hashlib
import itertools
import json
import os
import pathlib
import re
import sys
import time

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")  # 400 x 400 is too small for threads
import numpy as np
from qiskit import QuantumCircuit, qasm3, transpile
from qiskit.quantum_info import SparsePauliOp, Statevector
from scipy.optimize import minimize

SPRINT = pathlib.Path(__file__).resolve().parent.parent / "rounds" / "sprint-1"
KCAL, TOLERANCE = 627.5095, 1.0
MAX_MOVES, MAX_SIGNATURE, SECONDS, KICKS, SEED = 20, 75, 10.0, 24, 7
N_ORB, N_QUBITS = 6, 12
STATES = np.array(sorted(
    sum(1 << 2 * p for p in up) + sum(2 << 2 * p for p in down)
    for up in itertools.combinations(range(N_ORB), 3) for down in itertools.combinations(range(N_ORB), 3)))
START = int(np.searchsorted(STATES, 0b111111))  # orbitals 0, 1 and 2 are full


# ---------- reading an entry ----------

SHAPE = {"pair": (1, "pair A -> B"), "single": (1, "single A -> B"), "double": (2, "double A B -> C D")}


def read_move(line):
    """'double 1 2 -> 3 4' becomes ('double', (1, 2), (3, 4)). Raises ValueError with the reason."""
    m = re.fullmatch(r"([a-z]+)\s+([^>]*?)\s*->\s*([^>]*)", line.strip().lower())
    kind = line.split()[0].lower()
    if kind not in SHAPE:
        raise ValueError("a move starts with pair, single or double")
    count, shape = SHAPE[kind]
    if not m:
        raise ValueError(f"write it as: {shape}")
    src, dst = m[2].split(), m[3].split()
    if len(src) != count or len(dst) != count:
        raise ValueError(f"write it as: {shape}")
    if not all(re.fullmatch("[0-5]", x) for x in src + dst):
        raise ValueError("orbitals are whole numbers from 0 to 5")
    src, dst = tuple(map(int, src)), tuple(map(int, dst))
    if any(a == b for a, b in zip(src, dst)):
        raise ValueError("an electron must go to a different orbital")
    if kind == "double" and src[0] == src[1] and dst[0] == dst[1]:
        raise ValueError(f"this is a pair move: pair {src[0]} -> {dst[0]}")
    return kind, src, dst


def read_entry(text):
    """Moves, one per line; a line WHY and at most 5 lines; a line SIGNED. Returns (moves, errors, signature)."""
    moves, errors, why, signed = [], [], None, None
    for n, line in enumerate(text.splitlines(), 1):
        line = line.strip().replace("\u2192", "->")
        if line.startswith("```"):                   # chat apps wrap answers in code fences
            continue
        sign = re.fullmatch(r"signed\b:?\s*(.*)", line, re.I)
        if sign:
            signed = sign[1].strip()
        elif why is not None:
            why += bool(line)
        elif re.fullmatch(r"why:?", line, re.I):
            why = 0
        elif line:
            try:
                moves.append(read_move(line))
            except ValueError as err:
                errors.append(f"line {n}: \"{line[:60]}\": {err}")
    if not moves and not errors:
        errors.append("no moves found")
    if len(moves) > MAX_MOVES:
        errors.append(f"{len(moves)} moves, the limit is {MAX_MOVES}")
    if why is None:
        errors.append("the line WHY is missing after the moves")
    elif why > 5:
        errors.append(f"{why} lines after WHY, the limit is 5")
    if not signed:
        errors.append("the last line is missing: SIGNED your model, version and weights")
    elif len(signed) >= MAX_SIGNATURE:
        errors.append(f"the signature has {len(signed)} characters, it must be shorter than {MAX_SIGNATURE}")
    return moves, errors, signed


def show(move):
    kind, src, dst = move
    return f"{kind} {' '.join(map(str, src))} -> {' '.join(map(str, dst))}"


def hops(move):
    """A move as rotations, each with its own angle: (qubits that empty, qubits that fill)."""
    kind, src, dst = move
    if kind == "pair":
        return [((2 * src[0], 2 * src[0] + 1), (2 * dst[0], 2 * dst[0] + 1))]
    if kind == "single":
        return [((2 * src[0] + s,), (2 * dst[0] + s,)) for s in (0, 1)]
    (a, b), (c, d) = src, dst
    return [((2 * a, 2 * b + 1), (2 * c, 2 * d + 1)), ((2 * b, 2 * a + 1), (2 * d, 2 * c + 1))]


# ---------- the fast part: 400 states ----------

def block(paulis):
    """The part of the Hamiltonian that acts on the 400 states."""
    h, col = np.zeros((400, 400), complex), np.arange(400)
    for label, c in paulis:
        wires = list(enumerate(reversed(label)))
        flip = sum(1 << q for q, s in wires if s in "XY")
        sign = sum(1 << q for q, s in wires if s in "ZY")
        row = np.searchsorted(STATES, STATES ^ flip) % 400
        ok = STATES[row] == STATES ^ flip
        v = c * 1j ** label.count("Y") * (1 - 2.0 * (np.bitwise_count(STATES & sign) % 2))
        h[row[ok], col[ok]] += v[ok]
    assert abs(h.imag).max() < 1e-10
    return h.real


def partners(hop):
    """Which states a hop connects: electrons on every source qubit and on no target qubit."""
    s, d = (sum(1 << q for q in qs) for qs in hop)
    i = np.flatnonzero((STATES & (s | d)) == s)
    return i, np.searchsorted(STATES, STATES[i] ^ s ^ d)


def turn(v, ij, t):
    i, j = ij
    a, b, c, s = v[i], v[j], np.cos(t), np.sin(t)
    v[i], v[j] = c * a - s * b, c * b + s * a


def energy_and_slopes(x, h, rot):
    v = np.zeros(400)
    v[START] = 1
    for ij, t in zip(rot, x):
        turn(v, ij, t)
    back = h @ v
    e, g = v @ back, np.zeros(len(x))
    for k in reversed(range(len(x))):
        i, j = rot[k]
        g[k] = 2 * (back[j] @ v[i] - back[i] @ v[j])
        turn(v, rot[k], -x[k])
        turn(back, rot[k], -x[k])
    return e, g


class OutOfTime(Exception):
    pass


def find_angles(h, rot, seconds=SECONDS):
    """The best angles of a fixed list of starts. The same entry always gets the same answer,
    unless the clock runs out: then the best angles so far count, and the board says so."""
    end, best = time.perf_counter() + seconds, [np.inf, np.zeros(len(rot))]

    def f(x, k):
        if time.perf_counter() > end:
            raise OutOfTime
        e, g = energy_and_slopes(x, h, rot[:k])
        if e < best[0] - 1e-9:
            best[:] = e, np.append(x, np.zeros(len(rot) - k))
        return e, g

    def descend(x):
        return minimize(f, x, args=(len(x),), jac=True, method="BFGS", options={"gtol": 1e-6 if len(x) == len(rot) else 1e-4, "maxiter": 1000}).x

    rng, done = np.random.default_rng(SEED), True
    try:
        descend(np.zeros(len(rot)))                  # start 1: all angles zero
        x = np.zeros(0)
        for _ in rot:                                # start 2: one rotation more each time
            x = descend(np.append(x, 0.0))
        for k in range(KICKS):                       # then: kick the best angles so far, and descend again
            descend(best[1] + rng.normal(0, (0.1, 0.3, 0.6)[k % 3], len(rot)))
    except OutOfTime:
        done = False
    x, v = best[1].copy(), np.zeros(400)
    v[START] = 1
    for k, (i, j) in enumerate(rot):                 # a rotation that moves nothing costs nothing
        if max(abs(v[i]).max(), abs(v[j]).max()) < 1e-9 or abs(np.sin(x[k])) < 1e-6:
            x[k] = 0.0
        turn(v, rot[k], x[k])
    return x, done


# ---------- the real circuit ----------

def add_hop(qc, hop, t):
    if len(hop[0]) == 1:                             # 2 CX
        (a,), (b,) = hop
        qc.cx(b, a)
        qc.ry(t, b); qc.cx(a, b); qc.ry(-t, b); qc.cx(a, b)
        qc.cx(b, a)
        return
    (a, b), (c, d) = hop                             # 13 CX after Qiskit merges neighbors
    qc.cx(a, b); qc.cx(c, d); qc.cx(a, c)            # now only qubit a differs: b=0, c=1, d=0
    signs = {b: 1, c: -1, d: 1}
    order = [d, b, d, c, d, b, d, c]                 # Gray code: a rotation with 3 controls
    angles = np.zeros(8)
    parity, seen = [], frozenset()
    for q in order:
        parity.append(seen)
        seen = seen ^ {q}
    for k, s in enumerate(parity):
        angles[k] = -2 * t / 8 * np.prod([signs[q] for q in s])
    for k, q in enumerate(order):
        qc.ry(angles[k], a)
        qc.cz(q, a)
    qc.cx(a, c); qc.cx(c, d); qc.cx(a, b)


def circuit(moves, x):
    qc = QuantumCircuit(N_QUBITS)
    qc.x(range(6))
    for hop, t in zip([h for m in moves for h in hops(m)], x):
        if t:
            add_hop(qc, hop, float(t))
    return transpile(qc, basis_gates=["rz", "sx", "x", "cx"], optimization_level=3,
                     approximation_degree=1.0, seed_transpiler=SEED)


def measure(moves, inst, ref):
    t0 = time.perf_counter()
    h, rot = block(inst["paulis"]), [partners(hop) for m in moves for hop in hops(m)]
    x, done = find_angles(h, rot, SECONDS - (time.perf_counter() - t0))
    seconds = time.perf_counter() - t0
    fast = energy_and_slopes(x, h, rot)[0]
    qc = circuit(moves, x)
    e = Statevector(qc).expectation_value(SparsePauliOp.from_list([tuple(p) for p in inst["paulis"]])).real
    if abs(e - fast) > 1e-7:
        sys.exit(f"JUDGE BUG: circuit and fast judge disagree by {abs(e - fast):.1e} hartree. Do not score.")
    miss = (e - ref["energy"]) * KCAL
    it = iter(np.degrees((x + np.pi / 2) % np.pi - np.pi / 2))
    return {"instance": inst["name"], "miss_kcal": round(float(miss), 4), "solved": bool(miss <= TOLERANCE),
            "cx": int(qc.count_ops().get("cx", 0)), "depth": qc.depth(), "seconds": round(seconds, 2),
            "finished": done, "angles_deg": [[round(float(next(it)), 1) for _ in hops(m)] for m in moves]}, qc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("entry", type=pathlib.Path)
    ap.add_argument("--sealed", type=pathlib.Path, help="the private file: prints only how many were solved")
    ap.add_argument("--export", type=pathlib.Path, help="folder for the circuits, as OpenQASM 3")
    a = ap.parse_args()
    text = a.entry.read_text()
    moves, errors, signed = read_entry(text)
    if errors:
        print("NOT SCORED. Fix these lines and send the whole list again:\n" + "\n".join(f"- {e}" for e in errors))
        sys.exit(1)
    if a.sealed:
        blob = a.sealed.read_bytes()
        if hashlib.sha256(blob).hexdigest() != json.loads((SPRINT / "commitment.json").read_text())["sha256"]:
            sys.exit("sealed file does not match the published commitment")
        box = json.loads(blob)
        insts, refs = box["instances"], box["references"]
    else:
        insts = [json.loads(p.read_text()) for p in sorted((SPRINT / "instances").glob("*.json"))]
        refs = json.loads((SPRINT / "public_references.json").read_text())
    refs, rows = {r["name"]: r for r in refs}, []
    for inst in insts:
        row, qc = measure(moves, inst, refs[inst["name"]])
        rows.append(row)
        if a.export:
            a.export.mkdir(parents=True, exist_ok=True)
            (a.export / f"{inst['name']}.qasm").write_text(qasm3.dumps(qc))
    stage = "sealed" if a.sealed else "public"
    result = {"attempt": a.entry.stem, "stage": stage, "moves": len(moves), "signed": signed,
              "entry_sha256": hashlib.sha256(text.encode()).hexdigest(), "results": rows}
    out = a.entry.with_name(a.entry.stem + ("-sealed.json" if a.sealed else ".json"))  # *-sealed.json is git-ignored
    out.write_text(json.dumps(result, indent=2) + "\n")
    solved, cx = sum(r["solved"] for r in rows), max(r["cx"] for r in rows)
    if a.sealed:
        print(f"sealed: solved {solved}/{len(rows)}, {cx} CX, slowest {max(r['seconds'] for r in rows)} s, all finished: {all(r['finished'] for r in rows)}")
        return
    print(f"SCORE: solved {solved} of {len(rows)}, {cx} CX gates, {len(moves)} moves\n")
    print("| Molecule | Miss (kcal/mol) | Solved (1.0 or less) | CX gates | Seconds |\n|---|---|---|---|---|")
    for r in rows:
        bond = refs[r["instance"]]["bond_angstrom"]
        print(f"| N2 at {bond} | {r['miss_kcal']:.2f} | {'yes' if r['solved'] else 'no'} | {r['cx']} | {r['seconds']}{'' if r['finished'] else ' (stopped)'} |")
    print("\n| # | Move | " + " | ".join(f"Angles at {refs[r['instance']]['bond_angstrom']}" for r in rows) + " |\n|---|---|" + "---|" * len(rows))
    for k, m in enumerate(moves):
        print(f"| {k + 1} | {show(m)} | " + " | ".join(", ".join(f"{t:g}" for t in r["angles_deg"][k]) for r in rows) + " |")


if __name__ == "__main__":
    main()
