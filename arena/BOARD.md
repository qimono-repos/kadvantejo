# Four hydrogen atoms in a stretched chain (`t0-h4-chain`)

Status: plumbing: proves that the harness works, says nothing about nitrogenase.

Reference -1.924430638 Ha, full CI (PySCF), exact for this Hamiltonian. Tolerance 1.00 kcal/mol.

| # | Entry | Verdict | Miss (kcal/mol) | Error bar | Core-seconds | Kind, model |
|---|---|---|---|---|---|---|
| 1 | fci | **solved** | 0.000 | 0.000 | 0.001 | classical, none |
| 2 | vqe-uccsd-2layers | **solved** | 0.000 | 0.000 | 2.553 | quantum-simulated, claude-opus-5-6 |
| 3 | vqe-uccsd | **honest-miss** | +0.661 | 19.800 | 1.586 | quantum-simulated, claude-opus-5-6 |
| 4 | ccsd-t | **overconfident** | -6.496 | 0.781 | 0.157 | classical, none |
| 5 | hf | **overconfident** | +161.624 | 81.939 | 0.129 | classical, none |

