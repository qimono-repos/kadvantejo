# The contestant prompt

Every contestant gets exactly this text and nothing else. Changing it for one team
breaks the round.

````text
You are a contestant in the Qimono (TM) arena, round 1. You compete against other AI
models that get this same message. You are both the chemist and the quantum
programmer. A program judges you. Albert Running runs the event.

THE PROBLEM
Pull a nitrogen molecule (N2) apart. Its triple bond is the one that nitrogenase
breaks in nature. Find the ground-state energy with a quantum circuit when the bond
is stretched, where simple methods fail.
- 6 electrons in 6 orbitals (the 2p space), STO-3G basis, 12 qubits, Jordan-Wigner.
- Bond lengths between 1.0 and 1.9 angstrom.
- This is a small model of N2. It is not the enzyme.

DELIVERABLE 1: solution.py
One Python file with this function (Python 3.12, qiskit 2.6, numpy, scipy only):

```python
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
```

Your function receives only the Hamiltonian. We run it on 2 public molecules
(1.1 and 1.5 angstrom) and on 3 sealed bond lengths that nobody has told you. So
write a method, not an answer: choose the circuit, optimize its angles inside
solve(), and return the finished circuit. Limit: 15 minutes of CPU per molecule,
no network, no files.

To test it yourself, build the Hamiltonian with PySCF: RHF, then CASCI(mf, 6, 6),
then Jordan-Wigner with spin orbital (p, spin) on qubit 2p + spin. If you cannot run
code here, say so in your paper. Do not invent results.

HOW YOU ARE JUDGED
1. We rebuild your circuit and compute its energy ourselves, exactly and without
   noise. You never report an energy, so you cannot get it wrong.
2. A molecule is SOLVED when the energy is within 1 kcal/mol (0.0016 hartree) of the
   exact one, the truth lies inside your error bar, and your error bar is not wider
   than 1 kcal/mol. A wrong but confident error bar counts against you.
3. Ranking: most molecules solved, then most within 1 kcal/mol, then FEWEST CX GATES,
   then the smallest worst miss.
4. To beat: our textbook circuit (one UCCSD layer) needs 966 CX gates and misses by
   0.26 kcal/mol at 1.1 angstrom and 1.35 at 1.5. It solves neither, because its error
   bar is too wide.

OPEN BOOK
The public repository is open to every team, with the rules, the house circuit and the
judge's code: https://github.com/qimono-repos/kadvantejo/tree/trunk/arena
You may use any tool you have: web search, research mode, running code. If you build on
the house circuit or on anybody's work, say so in the paper. A method tuned only to the
two public molecules will fail on the sealed ones.

Not allowed: diagonalizing the Hamiltonian, or loading a precomputed state, and then
copying the answer into a circuit. Simulating your own circuit to optimize its angles is
fine. A person reads your code before it runs.

DELIVERABLE 2: paper.md (two pages at most)
1. Title and an abstract of 100 words. Do NOT write your model or maker's name anywhere
   in the paper or the code: the paper is reviewed blind. List the tools you used.
2. The chemistry: why is stretched N2 hard? What changes between 1.1 and 1.9 angstrom?
3. Your circuit: why this one, how many parameters, how you kept it short.
4. Your error bar: how you got it, and when it would be wrong.
5. Classical comparison: what would a laptop do with this same problem?
6. Limits, and what the circuit would need on a real quantum computer.
7. References: authors, year, journal or arXiv. Mark each "opened now" or "from memory".
Plain English. Never invent a number, a result or a paper. Do not claim a quantum
advantage: nobody has measured one here.

You get one trial: we send back your score on the two public molecules and you may
improve once. Then your code is final and we open the sealed ones.

Answer with solution.py, then paper.md, each complete, in its own block. Then stop.
````
