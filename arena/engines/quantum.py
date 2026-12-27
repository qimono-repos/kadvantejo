"""Quantum entrant: VQE with a unitary coupled-cluster (UCCSD) circuit, simulated exactly.

Everything here runs on a classical computer: a noiseless statevector, no shots, no
device noise. Entries say so ("quantum-simulated"). No advantage is claimed.

Conventions (Qiskit): qubit 0 is the least significant bit. Spin orbital (p, spin)
sits on qubit 2p + spin. Jordan-Wigner: a_q = Z_0 ... Z_(q-1) (X_q + iY_q) / 2.

Usage: python quantum.py [task] [layers]
"""
import itertools
import sys

import numpy as np
from pyscf import ao2mo
from pyscf.tools import fcidump as fd
from qiskit import QuantumCircuit, transpile
from qiskit.circuit.library import PauliEvolutionGate
from qiskit.quantum_info import SparsePauliOp, Statevector
from scipy.optimize import minimize

from common import Clock, fcidump, write_entry


def annihilate(q, n):
    string, wires = "Z" * q, list(range(q + 1))
    return SparsePauliOp.from_sparse_list([(string + "X", wires, 0.5), (string + "Y", wires, 0.5j)], n)


def integrals_to_qubits(h1, h2, core):
    """Jordan-Wigner Hamiltonian from one- and two-electron integrals, (pq|rs) notation."""
    norb = h1.shape[0]
    n = 2 * norb
    a = [annihilate(q, n) for q in range(n)]
    ad = [op.adjoint() for op in a]
    h = SparsePauliOp("I" * n, core)
    for p, q in itertools.product(range(norb), repeat=2):
        for s in (0, 1):
            if abs(h1[p, q]) > 1e-12:
                h += h1[p, q] * (ad[2 * p + s] @ a[2 * q + s])
    h = h.simplify(1e-12)
    pairs = {(x, y): (a[y] @ a[x]).simplify() for x, y in itertools.combinations(range(n), 2)}
    terms = []
    for (i, j), (k, l) in itertools.product(pairs, repeat=2):  # sum over i<j, k<l
        v = 0.0
        if i % 2 == k % 2 and j % 2 == l % 2:
            v += h2[i // 2, k // 2, j // 2, l // 2]
        if i % 2 == l % 2 and j % 2 == k % 2:
            v -= h2[i // 2, l // 2, j // 2, k // 2]
        if abs(v) > 1e-12:
            terms.append(v * (pairs[i, j].adjoint() @ pairs[k, l]))
    return SparsePauliOp.sum([h] + terms).simplify(1e-12)


def qubit_hamiltonian(path):
    d = fd.read(path, verbose=False)
    norb = d["NORB"]
    h = integrals_to_qubits(d["H1"], ao2mo.restore(1, d["H2"], norb), d["ECORE"])
    a = [annihilate(q, 2 * norb) for q in range(2 * norb)]
    return h, a, [op.adjoint() for op in a], d["NELEC"], 2 * norb


def excitations(nelec, n):
    occ, vir = range(nelec), range(nelec, n)
    for i, p in itertools.product(occ, vir):
        if i % 2 == p % 2:
            yield (i,), (p,)
    for (i, j), (p, q) in itertools.product(itertools.combinations(occ, 2), itertools.combinations(vir, 2)):
        if i % 2 + j % 2 == p % 2 + q % 2:
            yield (i, j), (p, q)


def main():
    task = sys.argv[1] if len(sys.argv) > 1 else "t0-h4-chain"
    layers = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    spec, path = fcidump(task)
    with Clock() as clock:
        h, a, ad, nelec, n = qubit_hamiltonian(path)
        hm = h.to_matrix(sparse=True).tocsr()
        gens = []
        for low, high in excitations(nelec, n):
            t = SparsePauliOp("I" * n)
            for q in high:
                t = t @ ad[q]
            for q in reversed(low):
                t = t @ a[q]
            gens.append((t - t.adjoint()).simplify())
        gens = gens * layers
        gm = [g.to_matrix(sparse=True).tocsr() for g in gens]
        hf = np.zeros(2 ** n, complex)
        hf[2 ** nelec - 1] = 1.0  # the lowest spin orbitals are the lowest qubits

        def step(m, th, v):  # exp(th G) is exact, because G^3 = -G
            gv = m @ v
            return v + np.sin(th) * gv + (1 - np.cos(th)) * (m @ gv)

        evals = 0

        def energy_and_gradient(x):
            nonlocal evals
            evals += 1
            psi = hf
            for m, th in zip(gm, x):
                psi = step(m, th, psi)
            lam = hm @ psi
            e = np.vdot(psi, lam).real
            grad = np.zeros_like(x)
            for k in reversed(range(len(x))):
                grad[k] = 2 * np.vdot(lam, gm[k] @ psi).real
                psi, lam = step(gm[k], -x[k], psi), step(gm[k], -x[k], lam)
            return e, grad

        rng = np.random.default_rng(7)
        best = None
        for trial in range(4):
            x0 = np.zeros(len(gm)) if trial == 0 else rng.normal(0, 0.1 * trial, len(gm))
            r = minimize(energy_and_gradient, x0, jac=True, method="BFGS", options={"gtol": 1e-6, "maxiter": 2000})
            if best is None or r.fun < best.fun:
                best = r

        # Independent check: run the same angles as a real Qiskit circuit.
        qc = QuantumCircuit(n)
        qc.x(range(nelec))
        for g, th in zip(gens, best.x):
            qc.append(PauliEvolutionGate((1j * g).simplify(), time=float(th)), range(n))
        psi = Statevector(qc)
        e = psi.expectation_value(h).real
        assert abs(e - best.fun) < 1e-8, (e, best.fun)
        hpsi = hm @ psi.data
        sigma = float(np.sqrt(max(np.vdot(hpsi, hpsi).real - e * e, 0)))
    # Shots a real device would need for 1 kcal/mol: (sum |c_j| / tolerance)^2, best allocation, no noise.
    weight = float(sum(abs(c) for lab, c in h.to_list() if set(lab) != {"I"}))
    native = transpile(qc, basis_gates=["rz", "sx", "x", "cx"], optimization_level=1, seed_transpiler=7)
    write_entry(task, "vqe-uccsd" + (f"-{layers}layers" if layers > 1 else ""), energy=float(e), error_bar=sigma,
                upper_bound=True, method=f"VQE, UCCSD ansatz, {layers} layer(s), BFGS with exact gradients",
                error_bar_basis="sqrt(<H^2> - <H>^2): some eigenvalue lies this close, not necessarily the lowest",
                kind="quantum-simulated",
                cost={"core_seconds": clock.seconds, "qubits": n, "cx_gates": native.count_ops().get("cx", 0),
                      "depth": native.depth(), "parameters": len(best.x), "nonzero_parameters": int((abs(best.x) > 1e-6).sum()),
                      "energy_evaluations": evals, "pauli_terms": len(h), "shots": 0,
                      "shots_per_energy_on_a_device": int(np.ceil((weight / spec["tolerance"]) ** 2))},
                team={"model": "claude-opus-5-6", "harness": "engines/quantum.py"})


if __name__ == "__main__":
    main()
