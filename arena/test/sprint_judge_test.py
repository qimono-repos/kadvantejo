"""Tests of the SPRINT judge. Run from arena/: python test/sprint_judge_test.py"""
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "judge"))
import sprint as s  # noqa: E402

inst = json.loads((s.SPRINT / "instances" / "public-2.json").read_text())
ref = json.loads((s.SPRINT / "public_references.json").read_text())[1]
h = s.block(inst["paulis"])

# The fast 400-state block has the exact ground energy and the Hartree-Fock energy.
assert abs(np.linalg.eigvalsh(h)[0] - ref["energy"]) < 1e-7
assert abs(h[s.START, s.START] - ref["hf"]) < 1e-7

# Slopes agree with small steps, on 40 random rotations.
rng = np.random.default_rng(1)
moves = []
while len(moves) < 20:
    a, b, c, d = map(int, rng.integers(0, 6, 4))
    line = [f"pair {a} -> {b}", f"single {a} -> {b}", f"double {a} {b} -> {c} {d}"][len(moves) % 3]
    try:
        moves.append(s.read_move(line))
    except ValueError:
        pass
rot = [s.partners(hop) for m in moves for hop in s.hops(m)]
x = rng.normal(0, 1, len(rot))
e, g = s.energy_and_slopes(x, h, rot)
for k in range(len(x)):
    up, down = x.copy(), x.copy()
    up[k] += 1e-5
    down[k] -= 1e-5
    assert abs((s.energy_and_slopes(up, h, rot)[0] - s.energy_and_slopes(down, h, rot)[0]) / 2e-5 - g[k]) < 1e-6

# The transpiled Qiskit circuit gives the same energy with the full Hamiltonian.
qc = s.circuit(moves, x)
full = s.Statevector(qc).expectation_value(s.SparsePauliOp.from_list([tuple(p) for p in inst["paulis"]])).real
assert abs(full - e) < 1e-9, (full, e)

# The gate prices that PROMPT.md promises, for a move that stands alone.
for line, price in (("single 2 -> 5", 4), ("pair 2 -> 5", 13), ("double 0 3 -> 2 4", 26)):
    m = s.read_move(line)
    assert s.circuit([m], [0.3] * len(s.hops(m))).count_ops()["cx"] <= price, line

# The clock stops the search, and what was found until then still counts.
x, done = s.find_angles(h, rot, seconds=0.02)
assert not done and s.energy_and_slopes(x, h, rot)[0] <= ref["hf"] + 1e-9

# Bad lines are named, good ones are not.
good = "```\npair 0 -> 5\nSINGLE 2 \u2192 5\ndouble 0 3->2 4\n```\nWHY\none\ntwo\nSIGNED: Qwen test, weights unknown\n"
assert [s.show(m) for m in s.read_entry(good)[0]] == ["pair 0 -> 5", "single 2 -> 5", "double 0 3 -> 2 4"]
assert s.read_entry(good)[1:] == ([], "Qwen test, weights unknown")
assert len(s.read_entry(good.replace("test", "x" * 60))[1]) == 1  # signature too long
for bad in ("pair 0 5", "pair 0 -> 6", "pair 0 -> 0", "single 1 2 -> 3 4", "double 1 1 -> 3 3", "triple 1 -> 2",
            "1. pair 0 -> 5", "pair 0 -> 5 # best", "pair -> 5", "double 0 1 -> 0 5"):
    assert len(s.read_entry(bad + "\nWHY\nx\nSIGNED me")[1]) == 1, bad
assert len(s.read_entry("pair 0 -> 5\n" * 21 + "WHY\nx\nSIGNED me")[1]) == 1
assert len(s.read_entry("pair 0 -> 5\nSIGNED me")[1]) == 1  # no WHY
assert len(s.read_entry("pair 0 -> 5\nWHY\nx")[1]) == 1  # not signed
print("sprint judge: all tests pass")
