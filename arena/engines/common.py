"""Shared by the reference entrants. Python because PySCF and Qiskit exist only there (P1)."""
import json
import pathlib
import time

ROOT = pathlib.Path(__file__).resolve().parent.parent


def fcidump(task):
    spec = json.loads((ROOT / "tasks" / task / "task.json").read_text())
    return spec, str(ROOT / "tasks" / task / spec["hamiltonian"])


def write_entry(task, name, **fields):
    entry = {"task": task, "entry": name, **fields}
    path = ROOT / "entries" / task / f"{name}.json"
    path.write_text(json.dumps(entry, indent=2, ensure_ascii=False) + "\n")
    print(f"{name}: {fields['energy']:.8f} +/- {fields['error_bar']:.2e} Ha")


class Clock:
    """CPU seconds of this process, all threads: the cost an entry reports."""

    def __enter__(self):
        self.t = time.process_time()
        return self

    def __exit__(self, *_):
        self.seconds = round(time.process_time() - self.t, 4)
