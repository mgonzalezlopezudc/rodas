# SPDX-License-Identifier: LGPL-3.0-or-later
"""Build the native reference programs against a prepared, pinned ns-3 tree."""

import argparse
import concurrent.futures
import fcntl
from functools import lru_cache
import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import tempfile
from pathlib import Path


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("ns3", type=Path, help="configured and built ns-3.49 checkout")
parser.add_argument("output", type=Path, help="private incremental build directory")
args = parser.parse_args()
ns3 = args.ns3.resolve()
nr = ns3 / "contrib/nr"
output = args.output.resolve()
reference = Path(__file__).resolve().parent
for repo, revision in ((ns3, "418210e8914e9f6bcb5cddbcc94a2cecb7853b68"),
                       (nr, "d69b728da75e9be36a2f25f9e141106fef78ecf6")):
    head = subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"], text=True).strip()
    if head != revision or subprocess.run(["git", "-C", str(repo), "diff", "--quiet", "HEAD"]).returncode:
        parser.error(f"{repo} must have the pinned revision {revision} and unchanged tracked sources")
cache_path = ns3 / "cmake-cache/CMakeCache.txt"
cache = {}
for line in cache_path.read_text().splitlines():
    if line and not line.startswith(("#", "/")) and "=" in line and ":" in line.split("=", 1)[0]:
        key, value = line.split("=", 1)
        cache[key.split(":", 1)[0]] = value
for key, value in (("CMAKE_BUILD_TYPE", "debug"), ("NR_SIDELINK", "ON"),
                   ("NS3_ASSERT", "ON"), ("NS3_LOG", "ON"), ("NS3_TESTS", "ON")):
    if cache.get(key) != value:
        parser.error(f"{cache_path}: expected {key}={value}")
compiler = Path(cache["CMAKE_CXX_COMPILER"]).resolve()
libdir = ns3 / "build/lib"
libraries = sorted(libdir.glob("libns3.49-*.so"))
for name in ("libns3.49-nr-debug.so", "libns3.49-core-debug.so"):
    if not (libdir / name).is_file():
        parser.error(f"missing {libdir / name}; build the native NR target first")
# Make's dependency syntax cannot represent every possible pathname safely.
for path in (ns3, output, reference, compiler):
    if not re.fullmatch(r"[A-Za-z0-9_./+\-]+", str(path)):
        parser.error(f"unsupported character in path: {path}")
output.mkdir(parents=True, exist_ok=True)
lock = (output / ".rodas-native-lock").open("a")
fcntl.flock(lock, fcntl.LOCK_EX)
marker = output / ".rodas-native-owner"
if not marker.exists() and any(p.name != ".rodas-native-lock" for p in output.iterdir()):
    parser.error(f"{output} is not empty; choose a dedicated output directory")
marker.touch(exist_ok=True)
flags = shlex.split(cache.get("CMAKE_CXX_FLAGS", "")) + shlex.split(cache.get("CMAKE_CXX_FLAGS_DEBUG", ""))
flags += ["-std=c++23", "-DNS3_ASSERT_ENABLE", "-DNS3_LOG_ENABLE", f"-I{ns3 / 'build/include'}"]
version = subprocess.check_output([str(compiler), "--version"])
digest = hashlib.sha256(compiler.read_bytes() + version + cache_path.read_bytes()
                        + str(ns3).encode() + str(reference).encode()
                        + Path(__file__).read_bytes()
                        + repr([(name, os.environ.get(name)) for name in (
                            "CPATH", "CPLUS_INCLUDE_PATH", "C_INCLUDE_PATH",
                            "LIBRARY_PATH", "COMPILER_PATH", "GCC_EXEC_PREFIX",
                            "LD_LIBRARY_PATH", "SOURCE_DATE_EPOCH")]).encode())
for program in ("cc1plus", "as", "ld"):
    found = subprocess.check_output([str(compiler), f"-print-prog-name={program}"], text=True).strip()
    tool = shutil.which(found)
    if not tool:
        parser.error(f"cannot locate compiler tool {found}")
    tool_path = Path(tool).resolve()
    digest.update(str(tool_path).encode())
    digest.update(tool_path.read_bytes())
for library in ("libstdc++.so", "libgcc_s.so"):
    found = subprocess.check_output([str(compiler), f"-print-file-name={library}"], text=True).strip()
    path = Path(found).resolve()
    if not path.is_file():
        parser.error(f"cannot locate compiler library {library}")
    digest.update(str(path).encode())
    digest.update(path.read_bytes())
identity = digest.hexdigest()
sources = [ns3 / "utils/test-runner.cc", nr / "test/sidelink/nr-sl-sensing-test.cc",
           nr / "test/sidelink/nr-sl-sensing-verification-test.cc",
           nr / "test/sidelink/nr-sl-verification-test-utils.cc", reference / "candidates.cc"]
objects = [output / f"source-{i}.o" for i in range(len(sources))]
state_path = output / "build-state.json"
try:
    state = json.loads(state_path.read_text())
except (OSError, ValueError):
    state = {}
if not isinstance(state, dict):
    state = {}


@lru_cache(maxsize=None)
def checksum(path):
    # Many of the upstream translation units include the same headers.
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").digest()


def file_digest(paths):
    result = hashlib.sha256()
    for path in paths:
        result.update(str(path).encode() + b"\0")
        result.update(checksum(path))
    return result.hexdigest()


def dependencies(depfile):
    # GCC's first rule contains all dependencies; subsequent -MP rules are phony.
    content = depfile.read_text().replace("\\\n", "")
    return [Path(p) for p in shlex.split(content.split("\n", 1)[0].split(":", 1)[1])]


def object_key(obj, depfile):
    return identity + checksum(obj).hex() + file_digest(dependencies(depfile))


with tempfile.TemporaryDirectory(prefix=".build-", dir=output) as temporary:
    temp = Path(temporary)
    changed = []
    new_state = {}
    driver = checksum(sources[-1])
    for index, obj in enumerate(objects):
        depfile = obj.with_suffix(".d")
        try:
            key = object_key(obj, depfile)
        except (OSError, ValueError, IndexError):
            key = None
        if key is None or state.get(obj.name) != key:
            changed.append(index)
        else:
            new_state[obj.name] = key

    def compile_one(index):
        obj = objects[index]
        subprocess.run([str(compiler), *flags, "-MD", "-MP", "-MT", str(obj),
                        "-MF", str(temp / f"source-{index}.d"), "-c", str(sources[index]),
                        "-o", str(temp / obj.name)], check=True)

    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as executor:
        list(executor.map(compile_one, changed))
    for index in changed:
        obj = temp / objects[index].name
        new_state[obj.name] = object_key(obj, obj.with_suffix(".d"))
    new_state["libraries"] = identity + file_digest(libraries)
    linked = []
    for name, indices in (("test-runner", range(4)), ("candidates", range(4, 5))):
        target = output / name
        if (state.get("libraries") != new_state["libraries"] or any(i in changed for i in indices)
                or not os.access(target, os.X_OK) or state.get(name) != checksum(target).hex()):
            inputs = [temp / objects[i].name if i in changed else objects[i] for i in indices]
            subprocess.run([str(compiler), *flags, *map(str, inputs), f"-L{libdir}",
                            f"-Wl,-rpath,{libdir}", "-lns3.49-nr-debug", "-lns3.49-core-debug",
                            "-o", str(temp / name)], check=True)
            linked.append(name)
            target = temp / name
        new_state[name] = checksum(target).hex()
    checksum.cache_clear()
    if driver != checksum(sources[-1]):
        parser.error("candidates.cc changed during the build. Run again.")
    for index in changed:
        (temp / objects[index].name).replace(objects[index])
        (temp / f"source-{index}.d").replace(objects[index].with_suffix(".d"))
    for name in linked:
        (temp / name).replace(output / name)
    (temp / "build-state.json").write_text(json.dumps(new_state, sort_keys=True))
    (temp / "build-state.json").replace(state_path)
print(f"Compiled {len(changed)} sources and linked {len(linked)} programs")
