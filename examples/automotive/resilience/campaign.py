# SPDX-License-Identifier: LGPL-3.0-or-later
"""Launch isolated SUMO runs. Publish each completed directory by atomic rename."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import os
import shutil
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
        h = sha256()
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
        return h.hexdigest()


def manifest(mode, runs, directories=()):
    library = Path(subprocess.check_output(["rodas", "--" + mode, "--print-library"], text=True).strip())
    inputs = [p for d in (HERE, HERE.parent / "intersection", HERE.parent / "emergency", *directories)
              for p in d.rglob("*") if p.suffix in (".ini", ".ned", ".xml", ".sumocfg", ".cred", ".pub", ".py")]
    inputs.extend((ROOT / "src").rglob("*.ned"))
    inputs.append(HERE.parent / "acf/check.py")
    suffix = "_dbg.so" if mode == "debug" else ".so"
    inet = Path(os.environ["INET_ROOT"])
    omnet = Path(shutil.which("opp_run")).resolve().parents[1]
    def revision(path):
        result = subprocess.run(["git", "-C", path, "rev-parse", "HEAD"], capture_output=True, text=True)
        return result.stdout.strip() if result.returncode == 0 else None
    return dict(rodas=revision(ROOT), inet=revision(inet), omnet=revision(omnet),
                inet_binary=digest(inet / "src" / ("libINET" + suffix)),
                simulation_kernel=digest(omnet / "lib" / ("liboppsim" + suffix)),
                mode=mode, library=str(library), binary=digest(library), runs=list(map(name, runs)),
                inputs={str(p.relative_to(ROOT)): digest(p) for p in sorted(inputs)},
                sumo=subprocess.check_output(["sumo", "--version"], text=True).splitlines()[0])


def launch(root, mode, runs, jobs, scenarios=None):
    path = root / "manifest.json"
    scenarios = scenarios or {}
    current = manifest(mode, runs, set(scenarios.values()) - {HERE})
    current["scenarios"] = {case: str(folder.relative_to(ROOT)) for case, folder in scenarios.items()}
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
            subprocess.run(cmd, cwd=scenarios.get(case, HERE), stdout=stream, stderr=subprocess.STDOUT, check=True)
        record = dict(command=cmd, seconds=monotonic() - start)
        (work / "execution.json").write_text(json.dumps(record, indent=2) + "\n")
        work.rename(dest)
        print(dest.name, flush=True)

    with ThreadPoolExecutor(jobs) as pool:
        list(pool.map(simulate, runs))
