"""Build task T0: a chain of four hydrogen atoms, 1.8 angstrom apart, STO-3G.

Writes the Hamiltonian (FCIDUMP) and the reference energy (full CI, exact in this basis).
"""
import json

from pyscf import fci, gto, scf
from pyscf.tools import fcidump

from common import ROOT

OUT = ROOT / "tasks" / "t0-h4-chain"

mol = gto.M(atom=[("H", (0, 0, 1.8 * i)) for i in range(4)], basis="sto-3g", unit="Angstrom", verbose=0)
mf = scf.RHF(mol).run(conv_tol=1e-12)
fcidump.from_scf(mf, str(OUT / "h4.fcidump"), tol=1e-12, float_format=" %.16g")

# Solve the file, not the molecule: the file is what entrants get.
d = fcidump.read(str(OUT / "h4.fcidump"), verbose=False)
solver = fci.direct_spin1.FCI()
solver.conv_tol = 1e-13
e, _ = solver.kernel(d["H1"], d["H2"], d["NORB"], d["NELEC"], ecore=d["ECORE"])
(OUT / "reference.json").write_text(json.dumps({
    "energy": round(float(e), 9),
    "uncertainty": 1e-8,
    "method": "full CI (PySCF), exact for this Hamiltonian",
}, indent=2) + "\n")
print("reference", e)
