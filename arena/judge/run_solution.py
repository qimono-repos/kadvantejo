"""Run ONE contestant solution on ONE instance, in its own process. Called by judge.py.

Contestant code is untrusted. This process gets the instance and nothing else: no
reference energies, no other team's files. It hands back OpenQASM 3 text, not Python
objects, so the judge never executes anything a contestant wrote.
This is separation, not a sandbox: read the code first and run it with no secrets around.
"""
import importlib.util
import json
import resource
import sys


def main(solution, instance, out, cpu_seconds):
    resource.setrlimit(resource.RLIMIT_CPU, (cpu_seconds, cpu_seconds + 5))
    spec = importlib.util.spec_from_file_location("solution", solution)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    inst = json.load(open(instance))
    circuit, error_bar = mod.solve(
        [(p, c) for p, c in inst["paulis"]], inst["n_qubits"], inst["n_electrons"])
    from qiskit import qasm3, transpile
    flat = transpile(circuit, basis_gates=["rz", "sx", "x", "cx"], optimization_level=1, seed_transpiler=7)
    usage = resource.getrusage(resource.RUSAGE_SELF)
    json.dump({"qasm3": qasm3.dumps(flat), "error_bar": float(error_bar),
               "source_gates": sorted({i.operation.name for i in circuit.decompose(reps=0).data}),
               "core_seconds": round(usage.ru_utime + usage.ru_stime, 2)}, open(out, "w"))


main(sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]))
