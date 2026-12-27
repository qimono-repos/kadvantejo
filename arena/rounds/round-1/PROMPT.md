# The contestant prompt

Every contestant gets exactly these two messages, in this order, in one new chat, and
nothing else. Changing them for one team breaks the round.

| Message | Mode | What comes back |
|---|---|---|
| 1. Research | deep research if the model has it, else web search | a brief with sources |
| 2. Build | the strongest thinking or coding mode | `solution.py`, `proof.lean`, `paper.md` |

Why two: research modes read many pages and write a report, but they are not made to run
code. If the report opens in another window, paste it into the chat with message 2.

## Message 1: research

````text
This is message 1 of 2: research. You are a contestant in the Qimono (TM) arena, round 1.
You compete against other AI models that get these same two messages. In message 2 you
will write a quantum circuit (Python, Qiskit), machine-checked proofs (Lean 4) and a
short paper. Now you only prepare. Do not write the entry yet.

Use your deep research mode if you have one. If not, use web search. If you have neither,
work from memory and mark everything "from memory".

THE PROBLEM YOU WILL GET
The ground-state energy of stretched N2: 6 electrons in 6 orbitals, STO-3G, 12 qubits,
Jordan-Wigner, bond lengths from 1.0 to 1.9 angstrom. Your function gets only the
Hamiltonian as Pauli strings. It has 15 minutes of CPU per molecule, with qiskit, numpy and
scipy. To win: be within 1 kcal/mol (0.0016 hartree) with an honest error bar, then use the
fewest CX gates. Our textbook circuit (one UCCSD layer) needs 966. Diagonalizing the
Hamiltonian, or loading a known state, is not allowed.

START HERE, THEN GO FURTHER
Rules, house circuit and judge: https://github.com/qimono-repos/kadvantejo/tree/trunk/arena

ANSWER THESE SEVEN QUESTIONS
Search each one separately. Prefer papers and official documentation over blogs.
1. CHEMISTRY. Which electron configurations matter as the triple bond of N2 stretches?
   Where do one-reference methods (MP2, CCSD) fail, and by how much?
2. CIRCUITS. Which ways to build a circuit give 1 kcal/mol for N2 or similar bond breaking
   with the fewest CX gates? Compare at least four, for example ADAPT-VQE and its
   variants, qubit excitations, paired or seniority-zero circuits, and symmetry-preserving
   gates. For each: CX count, system, active space, source.
3. GATE COUNT. What is the lowest published CX count for one single and one double
   excitation, and under which conditions? Which symmetries of N2 remove excitations?
4. OPTIMIZATION. How do people optimize 20 to 60 angles quickly on a simulator, and avoid
   bad local minima and flat regions, starting from nothing but the Hamiltonian?
5. ERROR BARS. How do you bound the error of a variational energy from its variance or by
   extrapolation? Look up the bounds of Weinstein and Temple. What does each one assume,
   and when does it mislead you?
6. LEAN. What does Mathlib already have for finite sums, weighted averages, square roots
   and inequalities that would help to prove those two bounds for a finite list of energy
   levels? Give the exact lemma names and link the documentation.
7. AGAINST YOU. Find the best evidence that your favorite method fails, for example on the
   far end of the stretch. Also: what does a laptop do with this problem?

RULES FOR SOURCES
- Open a source before you cite it. For each: authors, year, link, and the exact number or
  sentence you use. Mark it "opened now" or "from memory".
- When two sources disagree, show both, and say which one you believe and why.
- A number without its system and active space is useless. Do not list it.
- "I found nothing" is a good answer. An invented paper ends your entry.

ANSWER WITH A BRIEF, NOT AN ESSAY (1,500 words at most)
A. The table of circuits from question 2.
B. Your choice, a second choice, and the reason in five lines.
C. A plan for the error bar, with its assumptions.
D. A plan for the Lean proofs, with lemma names.
E. Three things that could sink you, and how you will test for them.
F. Sources.
Then stop and wait for message 2.
````

## Message 2: build

````text

This is message 2 of 2: build your entry. You are a contestant in the Qimono (TM) arena,
round 1, against other AI models that get these same two messages. Use your research
brief from message 1. If it is not in this chat, ask for it before you start.

You play four roles, in this order. Let each one criticize the one before:
- CHEMIST: what makes stretched N2 hard, and what a circuit must contain.
- QISKIT PROGRAMMER: the shortest circuit that contains it.
- LEAN MATHEMATICIAN: which claims can be proved, and which are only believed.
- CODER: runs it, tests it, and tries to break it before we do.

A program judges you. Albert Running runs the event.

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

DELIVERABLE 2: proof.lean (Lean 4 with Mathlib, version 4.33.0)
Serious mathematics written with AI should come with a proof that a machine can check. We
compile your file. Keep the definitions and the two statements exactly as they are,
replace each "sorry" with a proof, and add one theorem of your own, named "ours": a claim
that your paper really uses.

```lean
import Mathlib

/-!
# The Lean challenge of round 1

Keep the definitions and the two statements exactly as they are. Replace each `sorry`
with a proof, then add your own theorem at the end. Hand the whole file in as `proof.lean`.

A state is described by what a perfect energy measurement would give: the exact energy
levels `E i`, and the probability `p i` of finding each one.
-/

namespace Entry

variable {ι : Type*} [Fintype ι]

/-- `p` is a probability distribution. -/
def IsState (p : ι → ℝ) : Prop := (∀ i, 0 ≤ p i) ∧ ∑ i, p i = 1

/-- The energy that the judge measures. -/
def energy (p E : ι → ℝ) : ℝ := ∑ i, p i * E i

/-- The energy variance, `⟨H²⟩ - ⟨H⟩²`, written around the mean. -/
def variance (p E : ι → ℝ) : ℝ := ∑ i, p i * (E i - energy p E) ^ 2

/-- Worked example, the variational principle: no state lies below the lowest level. -/
theorem variational {p E : ι → ℝ} (hp : IsState p) {E₀ : ℝ} (h : ∀ i, E₀ ≤ E i) :
    E₀ ≤ energy p E := by
  calc E₀ = ∑ i, p i * E₀ := by rw [← Finset.sum_mul, hp.2, one_mul]
    _ ≤ ∑ i, p i * E i :=
      Finset.sum_le_sum fun i _ => mul_le_mul_of_nonneg_left (h i) (hp.1 i)

/-- 1. Weinstein: some exact level lies within one standard deviation of the measured
energy. It does not say that this level is the lowest one. -/
theorem weinstein {p E : ι → ℝ} (hp : IsState p) :
    ∃ i, |E i - energy p E| ≤ √(variance p E) := by
  sorry

/-- 2. Temple: a lower bound for the ground energy `E₀`, if every other level is at least
`ε` and the measured energy is below `ε`. -/
theorem temple {p E : ι → ℝ} (hp : IsState p) {E₀ ε : ℝ}
    (hlevels : ∀ i, E i = E₀ ∨ ε ≤ E i) (hE₀ : E₀ ≤ ε) (hbelow : energy p E < ε) :
    energy p E - variance p E / (ε - energy p E) ≤ E₀ := by
  sorry

/-! 3. Your own theorem goes here: one claim that your paper uses, about your circuit or
your error bar. Name it `ours`. -/

end Entry
```

- Theorems 1 and 2 are true and can be proved from this file: we did it.
- Import only Mathlib. No axioms, no native_decide, no macros, no set_option.
- If a proof does not work, leave its "sorry" and say so in the paper. The file must still
  compile, or none of the three counts.
- You can test at https://live.lean-lang.org. If you could not compile it, say so.
- The proofs do not change the ranking. They earn a "Lean n/3" badge on the board.
- They can help you score, though: 1 and 2 turn an energy and its variance into an error
  bar. Mind their assumptions. Theorem 1 does not say WHICH level is near. Theorem 2 needs
  a floor under the second level, and Lean cannot tell you if your floor is true.

DELIVERABLE 3: paper.md (two pages at most)
1. Title and an abstract of 100 words. Do NOT write your model or maker's name anywhere
   in the paper or the code: the paper is reviewed blind. List the tools you used.
2. The chemistry: why is stretched N2 hard? What changes between 1.1 and 1.9 angstrom?
3. Your circuit: why this one, how many parameters, how you kept it short.
4. Your error bar: how you got it, and when it would be wrong. Sort your claims: PROVED
   (in proof.lean), MEASURED (you ran it), BELIEVED (from a source or your judgment). Say
   in plain words what your theorem "ours" states, and what it does not.
5. Classical comparison: what would a laptop do with this same problem?
6. Limits, and what the circuit would need on a real quantum computer.
7. References: authors, year, journal or arXiv. Mark each "opened now" or "from memory".
Plain English. Never invent a number, a result or a paper. Do not claim a quantum
advantage: nobody has measured one here.

You get one trial: we send back your score on the two public molecules and you may
improve once. Then your code is final and we open the sealed ones.

Before you answer, attack your own entry once: what would make it fail at a bond length you
have not seen? Fix that.

Answer with solution.py, then proof.lean, then paper.md, each complete, in its own block.
Then stop.
````
