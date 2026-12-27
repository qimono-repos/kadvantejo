"""House baseline for round 1: textbook VQE with one UCCSD layer. Not ranked.

It is here to prove that the judge works and to give contestants something to beat.
"""
import itertools

import numpy as np
from qiskit import QuantumCircuit
from qiskit.circuit.library import PauliEvolutionGate
from qiskit.quantum_info import SparsePauliOp
from scipy.optimize import minimize


def ladder(q, n):  # a_q in Jordan-Wigner, qubit 0 = least significant
    string, wires = "Z" * q, list(range(q + 1))
    return SparsePauliOp.from_sparse_list([(string + "X", wires, 0.5), (string + "Y", wires, 0.5j)], n)


def generators(n, ne):
    a = [ladder(q, n) for q in range(n)]
    occ, vir = range(ne), range(ne, n)
    moves = [((i,), (p,)) for i in occ for p in vir if i % 2 == p % 2]
    moves += [(x, y) for x in itertools.combinations(occ, 2) for y in itertools.combinations(vir, 2)
              if sum(k % 2 for k in x) == sum(k % 2 for k in y)]
    for low, high in moves:
        t = SparsePauliOp("I" * n)
        for q in high:
            t = t @ a[q].adjoint()
        for q in reversed(low):
            t = t @ a[q]
        yield (t - t.adjoint()).simplify()


def solve(hamiltonian, n_qubits, n_electrons):
    h = SparsePauliOp.from_list(hamiltonian).to_matrix(sparse=True).tocsr()
    psi0 = np.zeros(2 ** n_qubits, complex)
    psi0[2 ** n_electrons - 1] = 1
    gens = list(generators(n_qubits, n_electrons))
    mats = [g.to_matrix(sparse=True).tocsr() for g in gens]

    # Doubles that do not touch the energy at first order stay zero: leave them out.
    hpsi = h @ psi0
    keep = [k for k, m in enumerate(mats) if abs(np.vdot(hpsi, m @ psi0)) > 1e-8]
    gens, mats = [gens[k] for k in keep], [mats[k] for k in keep]

    def rotate(m, th, v):  # exact exp(th G), because G^3 = -G
        gv = m @ v
        return v + np.sin(th) * gv + (1 - np.cos(th)) * (m @ gv)

    def cost(x):
        psi = psi0
        for m, th in zip(mats, x):
            psi = rotate(m, th, psi)
        lam = h @ psi
        e, grad = np.vdot(psi, lam).real, np.zeros_like(x)
        for k in reversed(range(len(x))):
            grad[k] = 2 * np.vdot(lam, mats[k] @ psi).real
            psi, lam = rotate(mats[k], -x[k], psi), rotate(mats[k], -x[k], lam)
        return e, grad

    best = minimize(cost, np.zeros(len(mats)), jac=True, method="BFGS", options={"gtol": 1e-5})
    qc = QuantumCircuit(n_qubits)
    qc.x(range(n_electrons))
    for g, th in zip(gens, best.x):
        qc.append(PauliEvolutionGate((1j * g).simplify(), time=float(th)), range(n_qubits))
    psi = psi0
    for m, th in zip(mats, best.x):
        psi = rotate(m, th, psi)
    hp = h @ psi
    sigma = np.sqrt(max(np.vdot(hp, hp).real - best.fun ** 2, 1e-16))
    return qc, float(sigma)
