# SPDX-License-Identifier: LGPL-3.0-or-later
"""Observe two-channel sleep and authenticated external manager records."""
from pathlib import Path
import subprocess
import tempfile

from Cryptodome.Cipher import AES
from Cryptodome.Hash import CMAC
from check_autosar27 import AUTO, captured, require
from check_autosar28 import controls


def vectors(folder):
    ids, values = {}, {}
    vec, = folder.glob("*.vec")
    for line in vec.read_text().splitlines():
        f = line.split()
        if line.startswith("vector "):
            key = (f[2].partition(".")[2], f[3].partition(":")[0])
            ids[f[1]] = key
            values[key] = []
        elif f and f[0] in ids:
            values[ids[f[0]]].append((float(f[2]), float(f[3])))
    return values


def run(folder, example, ini, config, *args, error=None):
    folder.mkdir()
    cmd = ["rodas", "--release", "-u", "Cmdenv", "-f", ini, "-c", config, "-r", "0",
           f"--result-dir={folder}", *args]
    p = subprocess.run(cmd, cwd=AUTO / example, capture_output=True, text=True)
    if error:
        require(p.returncode and error in p.stdout + p.stderr, (config, p.stdout[-500:]))
        return
    end = "0.1s" if example == "management" else "0.18s"
    require(p.returncode == 0 and f"Simulation time limit reached -- at t={end}" in p.stdout, p.stdout[-1500:])
    return vectors(folder)


def paired(folder, config):
    values = run(folder, "management", "paired.ini", config)
    for channel, onset in (("left", .035244), ("right", .050244)):
        lock = channel + ".lock.app[0]"
        ready = [] if channel == "right" and config == "Missing" else [(onset, 1)]
        if channel == "left" and config == "Revoked":
            ready.append((.042244, 0))
        require(values[lock, "nmCoordinatorReady"] == ready, values[lock, "nmCoordinatorReady"])
        frames = controls(folder / (channel + ".pcap"))
        changes = []
        bit = 0
        for t, ident, data in frames:
            if ident == 0x600 and bit != (data[1] >> 3 & 1):
                bit ^= 1
                changes.append((t, bit))
        require(any(i == 0x600 for _, i, _ in frames), channel)
        require(len(changes) == len(ready) and all(v == w and abs(t - u) <= 1.01e-6
                for (t, v), (u, w) in zip(changes, ready)), (channel, changes, ready))
        states = [(0, 0), (.001244, 1), (.021244, 3)]
        if config == "Paired":
            states.extend([(.059244, 4), (.069244, 0)])
        require(values[lock, "nmState"] == states, (channel, values[lock, "nmState"]))
    print("PASS", config)


def token(value):
    counter = value.to_bytes(4, "big")
    mac = CMAC.new(bytes(range(32, 48)), ciphermod=AES)
    mac.update(bytes.fromhex("3210") + counter)
    return (counter + mac.digest()).hex()


def sync(base):
    checkpoint = base / "verified.txt"
    checkpoint.write_text("0\n")

    def exchange(name, update, error=None):
        folder = base / name
        values = run(folder, "authentication", "omnetpp.ini", "Authentic", "--*.secure=true",
                     "--*.source.app[0].initialFreshness=512", f'--*.sink.managerCheckpoint="{update}"',
                     f'--*.sink.verifiedFreshnessFile="{checkpoint}"', error=error)
        if not error:
            require([p[8] for p in captured(folder / "can.pcap")] == list(range(1, 10)), name)
            return [x for t, x in values["sink", "authenticationResult"]]

    require(exchange("unsynced", "") == [2] * 8 + [1], "unaided counter alias")
    valid = token(512)
    exchange("altered", token(513)[:8] + valid[8:], "Unauthenticated manager checkpoint")
    require(checkpoint.read_text() == "0\n", "invalid record stored")
    require(exchange("synced", valid) == [0] * 9, "synchronized decisions")
    require(checkpoint.read_text() == "521\n", "advance")
    exchange("stale", valid, "Stale manager checkpoint")
    require(checkpoint.read_text() == "521\n", "rollback")
    print("PASS manager record, altered record and stale replay")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        for config in ("Paired", "Missing", "Revoked"):
            paired(base / config, config)
        sync(base)
