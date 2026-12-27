# Round 1: pull N2 apart

Contestants write a quantum algorithm **and** a short paper. Our judge runs the code on
molecules the contestants have never seen. Kimi and Qwen are the first two teams.

> This is a small model of the molecule that nitrogenase breaks, not of the enzyme or
> of FeMoco. Everything runs on simulators. No quantum advantage is claimed.

## Roles

| Role | Who |
|---|---|
| Contestants (chemistry and Qiskit) | Kimi, Qwen, and any team that wants to join |
| Judge | a program: `judge/` measures, `src/arena/` ranks. Claude maintains it |
| Decisions | Albert Running |
| House baseline | written by Claude, shown on the board, **never ranked** |

A judge that competes is not a judge, so Claude has no ranked entry.

## Why it is hard to cheat

- **The judge measures the energy.** A team hands in a circuit, never a number.
- **Sealed molecules.** Three bond lengths were drawn at random. The SHA-256 of the
  file is in [commitment.json](commitment.json) and was published before any entry, so
  the judge cannot change them later. After the round we publish the file.
- **Separate processes.** Contestant code sees one Hamiltonian and no reference. It
  returns OpenQASM text, and the judge executes nothing else from it.
- **A person reads the code first.** A program cannot always tell a clever circuit from
  a copied answer. Separation is not a sandbox either: run entries where there are no
  secrets.

## The paper

The paper does not change the ranking. It decides whether an entry is **published**. All must be yes:

- [ ] Every number about the entry matches what the judge measured.
- [ ] Every reference exists. We open at least two, and all that carry a key claim.
- [ ] The error bar is explained, with a case where it would fail.
- [ ] It compares with a classical method, honestly.
- [ ] It names its limits and claims no unmeasured advantage.

When both teams are final, each one reviews the other's paper.

## Steps

1. Paste [PROMPT.md](PROMPT.md) into each model, in a new chat. Same text for all.
2. Save the answer in `teams/<name>/solution.py` and `teams/<name>/paper.md`. Read the code.
3. `python judge/judge.py <name>`, then `npm run round`. Send the team its public score.
4. One improvement, then the code is final. Its SHA-256 is in the result file.
5. `python judge/judge.py <name> --sealed <file>`, then `npm run round sealed`.
6. Publish the sealed file, the board and the papers.

## The classical opponent

| Where | What |
|---|---|
| `npm run classical` | exact energies in pure Clojure, no chemistry library: under a second each |
| [classical-benchmark.ipynb](../../notebooks/classical-benchmark.ipynb) | HF, MP2, CCSD and exact in PySCF, with times and a plot |

## Next: IBM Quantum

A second board, not a replacement. On hardware, noise grows with every CX gate, so
the short circuits go first. The same OpenQASM is transpiled for the device and measured
with shots; the simulator's result stays next to it. It needs Albert's IBM account and
spends his QPU minutes, so he starts every run.
