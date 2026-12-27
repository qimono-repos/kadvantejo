"""Classical entrants for a task: Hartree-Fock, CCSD(T) and full CI, all from the FCIDUMP file.

The error bars follow common practice, on purpose: HF uses its MP2 correction and
CCSD(T) uses the size of its (T) term. The referee decides whether they were honest.
"""
import sys

from pyscf import cc, fci, mp, scf
from pyscf.tools import fcidump as fd

from common import Clock, fcidump, write_entry

task = sys.argv[1] if len(sys.argv) > 1 else "t0-h4-chain"
_, path = fcidump(task)
team = {"model": "none", "harness": "engines/classical.py"}


def mean_field():
    mf = fd.to_scf(path, verbose=0)
    mf.conv_tol = 1e-12
    return mf.run()


with Clock() as c:
    mf = mean_field()
    e2 = mp.MP2(mf).run().e_corr
write_entry(task, "hf", energy=float(mf.e_tot), error_bar=abs(float(e2)), upper_bound=True,
            method="restricted Hartree-Fock", error_bar_basis="size of the MP2 correction",
            kind="classical", cost={"core_seconds": c.seconds}, team=team)

with Clock() as c:
    mf = mean_field()
    solver = cc.CCSD(mf)
    solver.conv_tol, solver.max_cycle = 1e-10, 300
    solver.run()
    t = float(solver.ccsd_t())
write_entry(task, "ccsd-t", energy=float(solver.e_tot) + t, error_bar=abs(t), upper_bound=False,
            method="CCSD(T)", error_bar_basis="size of the (T) correction",
            kind="classical", cost={"core_seconds": c.seconds}, team=team)

with Clock() as c:
    d = fd.read(path, verbose=False)
    solver = fci.direct_spin1.FCI()
    solver.conv_tol = 1e-12
    e, _ = solver.kernel(d["H1"], d["H2"], d["NORB"], d["NELEC"], ecore=d["ECORE"])
write_entry(task, "fci", energy=float(e), error_bar=1e-7, upper_bound=True,
            method="full CI", error_bar_basis="solver convergence",
            kind="classical", cost={"core_seconds": c.seconds}, team=team)
