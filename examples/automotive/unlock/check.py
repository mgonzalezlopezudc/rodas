# SPDX-License-Identifier: LGPL-3.0-or-later
"""Check the numbered LIN-to-CAN unlock and startup outcomes."""
from pathlib import Path
import struct
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from check_communications import AUTO, Run, require


def frames(path):
    data = path.read_bytes()
    if not data:
        return []
    endian = {b"\xd4\xc3\xb2\xa1": "<", b"\xa1\xb2\xc3\xd4": ">"}[data[:4]]
    require(struct.unpack_from(endian + "I", data, 20)[0] == 227, "CAN capture link type")
    result = []
    pos = 24
    while pos < len(data):
        sec, usec, length, original = struct.unpack_from(endian + "4I", data, pos)
        require(length == original == 16, "CAN capture length")
        ident, dlc, payload = struct.unpack_from(">IB3x8s", data, pos + 16)
        result.append((sec + usec / 1e6, ident, dlc, payload))
        pos += 16 + length
    require(pos == len(data), "CAN capture termination")
    return result


def samples(run, module, signal):
    return run.samples.get((module, signal), [])


def main():
    output = Path(__file__).resolve().parents[3] / "out"
    output.mkdir(exist_ok=True)
    base = Path(tempfile.mkdtemp(prefix="unlock-", dir=output))
    for config in ("Always", "Full", "Selective", "Reject", "NoDoor"):
        run = Run(base, AUTO / "unlock", config)
        require("Simulation time limit reached -- at t=0.1s" in run.log, (config, run.log[-800:]))
        request = samples(run, "trigger", "doorRequest")
        confirm = samples(run, "body.app[0]", "serviceConfirmation")
        rejected = samples(run, "body.app[0]", "serviceRejected")
        command = samples(run, "body.app[0]", "serviceCommand")
        wake = samples(run, "lin", "linWake")
        sleeping = samples(run, "lin", "linSleeping")
        capture = frames(base / run.name / "unlock.pcap")
        service = [f for f in capture if f[1] in (0x500, 0x501)]
        require(wake == [(0.01525, 1)] and sleeping == [(0.006458333333, 1), (0.01525, 0)], (config, wake, sleeping))
        require(request == ([] if config == "NoDoor" else [(0.020583333333, 42)]), (config, request))
        succeeds = config in ("Always", "Full", "Selective")
        require(len(confirm) == len(command) == int(succeeds), (config, command, confirm))
        require(rejected == ([(request[0][0], 42)] if config == "Reject" else []), (config, rejected))
        require([f[1:] for f in service] == ([(0x500, 8, b"\x2a" + b"\0" * 7), (0x501, 8, b"\x2a" + b"\0" * 7)] if succeeds else []), (config, service))
        if succeeds:
            require(command[0][1] == confirm[0][1] == 42 and request[0][0] <= command[0][0] and command[0][0] <= service[0][0] + 1e-6 and service[0][0] <= service[1][0] and service[1][0] <= confirm[0][0] + 1e-6, (config, request, command, service, confirm))
        retransmissions = samples(run, "body.can[0].mac", "canRetransmissions")
        tx_confirmed = samples(run, "body.can[0].mac", "canTransmissionConfirmed")
        lock_ready = samples(run, "lock.can[0].mac", "canControllerReady")
        if config in ("Full", "Selective", "Reject"):
            require([value for _, value in lock_ready] == [0, 1, 0], (config, lock_ready))
            ready_time = lock_ready[1][0]
            sleeping = samples(run, "lock.can[0].mac", "canControllerSleeping")
            require(sleeping[-1] == (lock_ready[-1][0], 1) and
                    samples(run, "lock.app[0]", "nmState")[-1] == (lock_ready[-1][0], 0) and
                    lock_ready[-1][0] > 0.06, (config, lock_ready, sleeping))
            require(any(t < ready_time for t, _ in retransmissions) and
                    any(t > ready_time for t, _ in tx_confirmed),
                    (config, retransmissions, lock_ready, tx_confirmed))
        unrelated = samples(run, "unrelated.can[0].mac", "canControllerReady")
        if config == "Always":
            require(unrelated == lock_ready == [(0, 1)], (config, unrelated, lock_ready))
        if config == "Full":
            require(unrelated == lock_ready, (config, unrelated, lock_ready))
        if config in ("Selective", "Reject", "NoDoor"):
            require(unrelated == [(0, 0)], (config, unrelated))
        print(config, "request", request, "command", command, "confirmation", confirm, "rejected", rejected,
              "handle-to-confirmation", confirm[0][0] - 0.015 if confirm else "failure", "retransmissions", len(retransmissions), "unrelated-ready", unrelated)
    print("Results:", base)


if __name__ == "__main__":
    main()
