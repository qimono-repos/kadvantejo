"""Build round 1: stretched N2, full valence p space, 6 electrons in 6 orbitals, STO-3G, 12 qubits.

Public instances go into the repository. Sealed ones are written to --sealed, outside it,
and only the SHA-256 of that file is published, so nobody (the judge included) can swap
them after seeing the answers.

Usage: python judge/make_round1.py --sealed /private/dir
"""
import argparse
import hashlib
import json
import pathlib
import secrets
import sys

import numpy as np
from pyscf import ao2mo, fci, gto, mcscf, scf

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "engines"))
from quantum import integrals_to_qubits  # noqa: E402

ROUND = pathlib.Path(__file__).resolve().parent.parent / "rounds" / "round-1"


def instance(name, bond):
    mol = gto.M(atom=f"N 0 0 0; N 0 0 {bond}", basis="sto-3g", unit="Angstrom", verbose=0)
    mf = scf.RHF(mol).run(conv_tol=1e-12)
    cas = mcscf.CASCI(mf, 6, 6)
    h1, core = cas.get_h1eff()
    h2 = cas.get_h2eff()
    solver = fci.direct_spin1.FCI()
    solver.conv_tol, solver.max_cycle = 1e-13, 500
    e, _ = solver.kernel(h1, h2, 6, 6, ecore=core)
    op = integrals_to_qubits(h1, ao2mo.restore(1, h2, 6), core)
    return {
        "name": name, "n_qubits": 12, "n_electrons": 6,
        "paulis": [[p, round(float(c.real), 12)] for p, c in op.to_list()],
    }, {"name": name, "bond_angstrom": bond, "energy": round(float(e), 9), "uncertainty": 1e-8,
        "hf": round(float(mf.e_tot), 9)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sealed", required=True)
    sealed_dir = pathlib.Path(ap.parse_args().sealed)
    sealed_dir.mkdir(parents=True, exist_ok=True)
    refs = []
    for name, bond in (("public-1", 1.1), ("public-2", 1.5)):
        inst, ref = instance(name, bond)
        (ROUND / "instances" / f"{name}.json").write_text(json.dumps(inst) + "\n")
        refs.append(ref)
    (ROUND / "public_references.json").write_text(json.dumps(refs, indent=2) + "\n")

    # One bond in each third of the range, so no draw is all easy or all hard.
    edges = np.linspace(1.0, 1.9, 4)
    bonds = [round(lo + (hi - lo) * secrets.randbelow(10**6) / 10**6, 4) for lo, hi in zip(edges, edges[1:])]
    pairs = [instance(f"sealed-{i + 1}", b) for i, b in enumerate(bonds)]
    blob = json.dumps({"salt": secrets.token_hex(16), "instances": [p[0] for p in pairs],
                       "references": [p[1] for p in pairs]}).encode()
    (sealed_dir / "round-1-sealed.json").write_bytes(blob)
    (ROUND / "commitment.json").write_text(json.dumps({
        "sha256": hashlib.sha256(blob).hexdigest(), "covers": "round-1-sealed.json: 3 bond lengths between 1.0 and 1.9 angstrom, their Hamiltonians and exact energies",
        "opened": False}, indent=2) + "\n")


if __name__ == "__main__":
    main()
