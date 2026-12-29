# SPDX-License-Identifier: LGPL-3.0-or-later
"""Launch isolated SUMO runs. Publish each completed directory by atomic rename."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import tempfile
from time import monotonic

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
POLICIES = ("legacy", "fixed", "predictive", "kalman")
TRIALS = ("NoisyGap", "NearMiss")
CORE = ("Gap", "Prediction", "Dry", "Ice", "Queued", "Fresh")
EXTRA = ("ShortGap", "LongGap", "Conflict", "Loss", "Overload", "Adaptive", "AdaptiveBurst",
         "LateReaction", "Saturated", "Periodic", "Mode2", "Complex", "Slow", "Fast", "Repeat")


def matrix(seeds):
    for case in CORE + (EXTRA if seeds else ()):
        policies = POLICIES if case in ("Gap", "Prediction", "LongGap", "Complex") else ("legacy", "kalman")
        for policy in policies:
            yield case, policy, 0
    if seeds:
        yield "ReferenceNear", "legacy", 0
        yield "Prediction", "occupancy", 0
        for seed in range(seeds):
            for case in TRIALS:
                for policy in POLICIES:
                    yield case, policy, seed


def name(run):
    return "-".join(map(str, run))


def digest(path):
    with path.open("rb") as stream:
        return sha256(stream.read()).hexdigest()


def manifest(mode, runs):
    library = Path(subprocess.check_output(["rodas", "--" + mode, "--print-library"], text=True).strip())
    inputs = [p for d in (HERE, HERE.parent / "intersection", HERE.parent / "emergency")
              for p in d.rglob("*") if p.suffix in (".ini", ".ned", ".xml", ".sumocfg", ".cred", ".pub")]
    inputs.extend((ROOT / "src").rglob("*.ned"))
    return dict(mode=mode, library=str(library), binary=digest(library), runs=list(map(name, runs)),
                inputs={str(p.relative_to(ROOT)): digest(p) for p in sorted(inputs)},
                sumo=subprocess.check_output(["sumo", "--version"], text=True).splitlines()[0])


def launch(root, mode, runs, jobs):
    path = root / "manifest.json"
    current = manifest(mode, runs)
    if path.exists():
        if json.loads(path.read_text()) != current:
            raise ValueError(f"Different run list, environment or inputs in {root}. Use a fresh directory.")
    else:
        if any(root.iterdir()):
            raise ValueError(f"Missing manifest in nonempty directory {root}")
        path.write_text(json.dumps(current, indent=2) + "\n")

    def simulate(run):
        case, policy, seed = run
        dest = root / name(run)
        if dest.exists():
            if not (dest / "execution.json").is_file():
                raise ValueError(f"Incomplete published result {dest}")
            return
        work = Path(tempfile.mkdtemp(prefix=dest.name + ".", dir=root))
        cmd = ["rodas", "--" + mode, "-u", "Cmdenv", "-c", case, "-r", str(seed),
               f'--*.car.perception.policyMode="{policy}"', "--result-dir=" + str(work)]
        start = monotonic()
        with (work / "run.log").open("w") as stream:
            subprocess.run(cmd, cwd=HERE, stdout=stream, stderr=subprocess.STDOUT, check=True)
        record = dict(command=cmd, seconds=monotonic() - start)
        (work / "execution.json").write_text(json.dumps(record, indent=2) + "\n")
        work.rename(dest)
        print(dest.name, flush=True)

    with ThreadPoolExecutor(jobs) as pool:
        list(pool.map(simulate, runs))
