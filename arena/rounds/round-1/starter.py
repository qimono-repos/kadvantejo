"""Starter for round 1. It runs, and it loses: it returns the Hartree-Fock state."""
from qiskit import QuantumCircuit


def solve(hamiltonian, n_qubits, n_electrons):
    """hamiltonian: list of (pauli_label, coefficient), Qiskit order (rightmost letter = qubit 0).

    Spin orbital (p, spin) is qubit 2p + spin. Orbitals are sorted by mean-field energy,
    so the lowest n_electrons qubits hold the Hartree-Fock state.
    Return (circuit, error_bar): a circuit with no free parameters and no measurements, and
    how far, in hartree, you believe its energy is from the exact one.
    """
    circuit = QuantumCircuit(n_qubits)
    circuit.x(range(n_electrons))
    return circuit, 0.5
