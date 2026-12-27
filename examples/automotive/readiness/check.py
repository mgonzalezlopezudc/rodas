# SPDX-License-Identifier: LGPL-3.0-or-later
"""Exercise CAN wake, its zero-delay boundary, and a nonmatching wake filter."""
import argparse
from decimal import Decimal
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def events(path):
    ids, values = {}, {}
    for line in path.read_text().splitlines():
        if line.startswith("vector "):
            _, index, module, signal, columns = line.split()
            if columns != "ETV":
                raise ValueError(line)
            key = module.partition(".")[2] + "." + signal.partition(":")[0]
            ids[index] = key
            values[key] = []
        elif line and line[0].isdigit():
            index, _, time, value = line.split()
            values[ids[index]].append((Decimal(time), float(value)))
    return values


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def verify(name, folder):
    log = (folder / "run.log").read_text()
    require("Simulation time limit reached" in log and "<!> Error" not in log, log[-1000:])
    path, = folder.glob("*.vec")
    v = events(path)
    def get(node, signal):
        key = node + ".can[0].mac." + signal
        require(key in v, (name, "missing vector", key))
        return v[key]
    def app(node):
        key = node + ".app[0].packetReceived"
        require(key in v, (name, "missing vector", key))
        return v[key]
    attempts = get("sender", "canArbitrationAttempt")
    retries = get("sender", "canRetransmissions")
    confirmations = get("sender", "canTransmissionConfirmed")
    ready = get("receiver", "canControllerReady")
    sleeping = get("receiver", "canControllerSleeping")
    acknowledgements = v["bus.canAckContributor"]
    require(not get("receiver", "canRec"), (name, "unexpected receive error count change"))
    receiver = app("receiver")
    monitor = app("monitor")
    require(attempts and attempts[0] == (Decimal("0.001"), 1), attempts)
    require(sleeping and ready and sleeping[0] == (Decimal(0), 1) and ready[0] == (Decimal(0), 0), (sleeping, ready))
    require(retries and [t for t, _ in retries] == [t for t, _ in attempts[1:]] and
            all(value == 1 for _, value in attempts + retries), (attempts, retries))
    if name == "NoMatch":
        require(not acknowledgements, acknowledgements)
        require(len(sleeping) == len(ready) == 1 and not confirmations and not receiver and not monitor,
                (sleeping, ready, confirmations, receiver, monitor))
    else:
        require([x[1] for x in sleeping] == [1, 0] and [x[1] for x in ready] == [0, 1], (sleeping, ready))
        require(sleeping[-1][0] == attempts[0][0], (sleeping, attempts))
        require(ready[-1][0] - sleeping[-1][0] == (Decimal("0.0006") if name == "Wake" else 0), (sleeping, ready))
        require(len(attempts) == (4 if name == "Wake" else 2), attempts)
        require(len(confirmations) == len(receiver) == len(monitor) == 1, (confirmations, receiver, monitor))
        require(len(acknowledgements) == 1 and acknowledgements[0][1] == 1 and
                attempts[-1][0] < acknowledgements[0][0] < receiver[0][0], (acknowledgements, attempts, receiver))
        require(ready[-1][0] < retries[-1][0] == attempts[-1][0] < receiver[0][0] == monitor[0][0] < confirmations[0][0],
                (ready, attempts, retries, receiver, monitor, confirmations))
    print(name, "attempts", len(attempts), "retries", len(retries), "ready", ready, "confirmations", len(confirmations))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=["release", "debug"], default="release")
    args = parser.parse_args()
    (ROOT / "out").mkdir(exist_ok=True)
    root = Path(tempfile.mkdtemp(prefix="readiness-", dir=ROOT / "out"))
    print("Results", root, flush=True)
    for name in ("Wake", "NoMatch", "Immediate"):
        folder = root / name
        folder.mkdir()
        with (folder / "run.log").open("w") as log:
            subprocess.run(["rodas", "--" + args.mode, "-u", "Cmdenv", "-c", name, "-r", "0", "--result-dir=" + str(folder)], cwd=HERE, stdout=log, stderr=subprocess.STDOUT, check=True)
        verify(name, folder)


if __name__ == "__main__":
    main()
