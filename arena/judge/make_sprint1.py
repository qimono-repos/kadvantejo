"""Build the SPRINT instances: the round 1 molecules, with the orbitals in a fixed order.

Round 1 sorts orbitals by energy, and that order changes as N2 stretches: the sigma
orbital crosses the two pi ones. One list of moves must mean the same thing on every
molecule, so here orbitals are sorted by symmetry instead:

    0 sigma   1 pi_x   2 pi_y   |   3 pi_x*   4 pi_y*   5 sigma*

Python because PySCF exists only there (P1).
Usage: python judge/make_sprint1.py --round1-sealed FILE --out PRIVATE_DIR
"""
import argparse
import hashlib
import json
import pathlib
import secrets
import sys

import numpy as np
from pyscf import ao2mo, fci, gto, mcscf, scf

ARENA = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ARENA / "engines"))
from quantum import integrals_to_qubits  # noqa: E402

ORDER = ["Ag", "B3u", "B2u", "B2g", "B3g", "B1u"]  # D2h names, bond along z
SPRINT, ROUND1 = ARENA / "rounds" / "sprint-1", ARENA / "rounds" / "round-1"


def instance(ref):
    mol = gto.M(atom=f"N 0 0 0; N 0 0 {ref['bond_angstrom']}", basis="sto-3g", symmetry="D2h", verbose=0)
    mf = scf.RHF(mol).run(conv_tol=1e-12)
    irreps = [mol.irrep_name[list(mol.irrep_id).index(s)] for s in mf.get_orbsym()]
    active = sorted(range(4, 10), key=lambda k: ORDER.index(irreps[k]))
    assert [irreps[k] for k in active] == ORDER
    cas = mcscf.CASCI(mf, 6, 6)
    mo = np.asarray(mf.mo_coeff)[:, list(range(4)) + active]
    h1, core = cas.get_h1eff(mo)
    h2 = cas.get_h2eff(mo)
    solver = fci.direct_spin1.FCI()
    solver.conv_tol, solver.max_cycle = 1e-13, 500
    e, _ = solver.kernel(h1, h2, 6, 6, ecore=core)
    assert abs(e - ref["energy"]) < 1e-7 and abs(mf.e_tot - ref["hf"]) < 1e-7  # the same molecule as in round 1
    op = integrals_to_qubits(h1, ao2mo.restore(1, h2, 6), core)
    return {"name": ref["name"], "n_qubits": 12, "n_electrons": 6,
            "paulis": [[p, round(float(c.real), 12)] for p, c in op.to_list()]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--round1-sealed", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    refs = json.loads((ROUND1 / "public_references.json").read_text())
    for ref in refs:
        (SPRINT / "instances" / f"{ref['name']}.json").write_text(json.dumps(instance(ref)) + "\n")
    (SPRINT / "public_references.json").write_text(json.dumps(refs, indent=2) + "\n")
    sealed = json.loads(pathlib.Path(a.round1_sealed).read_text())["references"]
    blob = json.dumps({"salt": secrets.token_hex(16), "instances": [instance(r) for r in sealed],
                       "references": sealed}).encode()
    (pathlib.Path(a.out) / "sprint-1-sealed.json").write_bytes(blob)
    (SPRINT / "commitment.json").write_text(json.dumps({
        "sha256": hashlib.sha256(blob).hexdigest(),
        "covers": "sprint-1-sealed.json: the 3 sealed molecules of round 1, orbitals in the SPRINT order",
        "opened": False}, indent=2) + "\n")


if __name__ == "__main__":
    main()
