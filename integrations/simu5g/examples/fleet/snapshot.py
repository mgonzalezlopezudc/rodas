# SPDX-License-Identifier: LGPL-3.0-or-later
"""Private RODAS runtime and per-path checkpoints for long fleet runs."""

import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def write_json(path, data):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(data, indent=2))
    temporary.replace(path)


def plan_id(manifest):
    data = {k: v for k, v in manifest.items() if k != "plan"}
    return hashlib.sha256(json.dumps(data, sort_keys=True).encode()).hexdigest()


def ned_files(root, folders):
    for folder in folders:
        if not folder or Path(folder).is_absolute() or ".." in Path(folder).parts:
            raise ValueError(f"Expected a relative NED folder under {root}")
        yield from (root / folder).rglob("*.ned")


def runtime_files(root):
    integration = root / "integrations/simu5g"
    examples = integration / "examples"
    yield root / "bin/rodas"
    yield root / ".nedfolders"
    yield from ned_files(root, (root / ".nedfolders").read_text().splitlines())
    yield from (integration / "src/rodas/cellular").rglob("*.ned")
    yield from examples.rglob("*.ned")
    yield examples / "cells.ini"
    yield examples / "radio/ipv4.xml"
    for name in ("omnetpp.ini", "cellular.ini", "fleet.xml"):
        yield examples / "fleet" / name


def freeze(source, runtime, libraries):
    # Hard links would still follow an in-place relink in the working tree.
    files = [*runtime_files(source), *libraries]
    before = {path: digest(path) for path in files}
    for path in files:
        dest = runtime / path.relative_to(source)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(path, dest)
    if any(digest(runtime / path.relative_to(source)) != sha for path, sha in before.items()):
        raise RuntimeError("RODAS changed during the snapshot. Start a fresh campaign.")


def identity(runtime, inet, simu):
    """Bind the plan to the launch inputs independently of the output directory."""
    if os.getenv("RODAS_INET_ARGV") or (inet / "src/INET").exists():
        raise ValueError("Isolated campaigns require bin/inet with shared INET and opp_run_release")
    paths = [*runtime_files(runtime), Path(__file__), Path(__file__).with_name("campaign.py"),
             Path(__file__).with_name("traffic.py"), inet / "bin/inet", inet / ".nedfolders",
             inet / ".nedexclusions", *ned_files(inet, (inet / ".nedfolders").read_text().splitlines()),
             *ned_files(simu, ("src", "simulations"))]
    for tool in ("opp_run_release", "sumo", "netconvert"):
        executable = shutil.which(tool)
        if not executable:
            raise ValueError(f"Missing {tool} on PATH")
        paths.append(Path(executable))
        if tool == "opp_run_release":
            lib = Path(executable).resolve().parents[1] / "lib"
            paths.extend(lib / f"libopp{name}.so" for name in ("sim", "cmdenv", "envir", "common", "nedxml"))
    records = sorted((str(p.relative_to(runtime) if p.is_relative_to(runtime) else p), digest(p)) for p in paths)
    options = {k: os.getenv(k) for k in ("INET_OMNETPP_OPTIONS", "OMNETPP_NED_PACKAGE_EXCLUSIONS",
                                          "LD_LIBRARY_PATH", "LD_PRELOAD", "TOOL")}
    return hashlib.sha256(json.dumps([records, options]).encode()).hexdigest()


def archive(path):
    if path.exists():
        backup = Path(tempfile.mkdtemp(prefix=".previous-", dir=path.parent))
        path.rename(backup / path.name)


def checkpoint(folder, expected):
    try:
        record = json.loads((folder / "trial.json").read_text())
        if (all(record[key] == value for key, value in expected.items())
                and isinstance(record["runs"], dict)
                and record["inputs"] == inputs(folder)):
            return record
    except (FileNotFoundError, ValueError, KeyError, TypeError):
        pass
    # Without the original common inputs none of the four paths is reusable.
    archive(folder)
    return None


def inputs(folder):
    return {f: digest(folder / f) for f in ("traffic.csv", "mobility.csv", "motion.txt", "collisions.xml")}


def receipt(target, run):
    return dict(id=run, sha256=digest(target / "events.csv"), log=digest(target / "run.log"),
                command=digest(target / "command.json"))


def reusable(target, saved):
    try:
        run = saved["id"]
        return (run.startswith(target.name + "-0-") and saved == receipt(target, run)
                and f"Assigned runID={run}\n" in (target / "run.log").read_text())
    except (FileNotFoundError, ValueError, KeyError, TypeError, AttributeError):
        return False
