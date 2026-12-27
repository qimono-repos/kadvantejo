# Lean: the part of a paper that a machine can check

[Lean](https://lean-lang.org) is a programming language in which a theorem is a type and a
proof is a program. If it compiles, the proof is right. Why we use it:
[Lean in FUNDAMENTO](https://github.com/qimono-repos/fundamento/blob/trunk/wiki/concepts/lean.md).

| File | What it is |
|---|---|
| [Challenge.lean](Challenge.lean) | what every team gets: definitions, a worked example, two theorems to prove, and room for one of its own |
| [Check.lean](Check.lean) | the judge's own copy of the statements, so nobody can prove an easier one |
| [../judge/check_proof.py](../judge/check_proof.py) | compiles an entry and writes which theorems are proved |

```bash
lake exe cache get        # Mathlib, already compiled
lake build Challenge
python ../judge/check_proof.py path/to/proof.lean
```

## Why these two theorems

They turn an energy and its variance into a statement about the exact answer.

- **Weinstein:** some exact level lies within one standard deviation of the energy. It does
  not say which one. A circuit stuck on an excited state passes it happily.
- **Temple:** a true lower bound for the ground state, if you know a floor under the next
  level. That floor is the hard part, and Lean cannot supply it: it is chemistry.

So a team can prove its formula and still be wrong about its molecule. The proof covers the
step from assumptions to conclusion. The judge's program and the sealed molecules test the
rest.
