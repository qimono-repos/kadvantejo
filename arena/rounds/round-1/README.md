# Round 1: pull N2 apart

Contestants write a quantum algorithm, Lean proofs **and** a short paper. Our judge runs the code on
molecules the contestants have never seen. Kimi, Qwen and Mistral are the first teams.

> This is a small model of the molecule that nitrogenase breaks, not of the enzyme or
> of FeMoco. Everything runs on simulators. No quantum advantage is claimed.

## Roles

| Role | Who |
|---|---|
| Contestants (chemist, Qiskit programmer, Lean mathematician and coder in one) | Kimi and Qwen (China), Mistral (France). Invited: Sarvam (India) |
| Score | a program: `judge/` measures, `src/arena/` ranks. Claude maintains it |
| Paper judges | ChatGPT, Grok and Gemini (USA). Two of three decide |
| Decisions | Albert Running |
| House baseline | written by Claude, shown on the board, **never ranked** |

A judge that competes is not a judge, so Claude has no ranked entry, and a paper judge
cannot enter the same round.

**Blind review.** Judges see `team-a`, `team-b` and so on, never the model's name. This
matters more than usual: no judge comes from the countries that compete. They pass an
exam first: a paper with planted errors. Prompt: [JUDGE-PROMPT.md](JUDGE-PROMPT.md).

**Open book.** Contestants may read this whole public folder, the house circuit and the
judge's code included, and use any tool they have. Same rule for all. What protects the
round is the sealed molecules, not a hidden repository.

**Sealed means private, not hard to find.** Sealed molecules, unpublished entries and
reviews live in a private repository. They never go into a Linear issue, because our
issues are copied to a public board that contestants can read.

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

## The Lean proofs

Each team also hands in `proof.lean`: two theorems that we chose and one of its own. We
compile the file ([how](../../lean/README.md)). The result is a badge on the board, `Lean n/3`, and
does not change the ranking, because a proof about error bars says nothing about how short
a circuit is.

Lean checks that a conclusion follows from its assumptions. It does not check that the
assumptions are true for N2, or that the paper describes its theorem honestly. The first is
tested by the sealed molecules, the second by the paper judges.

## The paper

The paper does not change the ranking. It decides whether an entry is **published**. All must be yes:

- [ ] Every number about the entry matches what the judge measured.
- [ ] Every reference exists. We open at least two, and all that carry a key claim.
- [ ] The error bar is explained, with a case where it would fail.
- [ ] It compares with a classical method, honestly.
- [ ] It says correctly what its Lean theorem states, and calls "proved" only what compiled.
- [ ] It names its limits and claims no unmeasured advantage.

The paper judges vote on this list. When all teams are final, each one may also comment on
the other papers.

## Steps

1. Paste the two messages of [PROMPT.md](PROMPT.md) into each model, in one new chat. Same text for all.
2. Save the answer in `teams/<name>/` as `solution.py`, `proof.lean` and `paper.md`, **locally or in
   the private repository, not here**: an early entry on a public board is a gift to the
   others. Read the code.
3. `python judge/judge.py <name>` and
   `python judge/check_proof.py rounds/round-1/teams/<name>/proof.lean --out rounds/round-1/teams/<name>/proof.json`, then `npm run round`. Send the team its public score.
4. One improvement, then the code is final. Its SHA-256 is in the result file.
5. `python judge/judge.py <name> --sealed <file>`, then `npm run round sealed`.
6. When every entry is final, publish the entries, the sealed file, the board and the papers.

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
