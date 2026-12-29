# SPDX-License-Identifier: LGPL-3.0-or-later
"""Check configured freshness synchronization, key switch and crash fence."""
from pathlib import Path
import sys
import tempfile
import subprocess
import struct
import shutil

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from check_communications import AUTO, Run, require


def captured(path):
    data = path.read_bytes()
    require(data[:4] == b"\xd4\xc3\xb2\xa1" and int.from_bytes(data[20:24], "little") == 227, path)
    frames, pos = [], 24
    while pos < len(data):
        _, _, captured_size, original = struct.unpack_from("<IIII", data, pos)
        ident, length, flags = struct.unpack_from(">IBB", data, pos + 16)
        require(captured_size == original == 72 and ident == 0x100 and length == 12 and flags == 5, (path, pos))
        frames.append(data[pos + 24:pos + 24 + length])
        pos += 88
    require(pos == len(data), path)
    return frames


def file_run(base, name, fence, sync=False, error=None):
    folder = base / name
    folder.mkdir()
    cmd = ["rodas", "--release", "-u", "Cmdenv", "-f", "omnetpp.ini", "-c", "FileReservation",
           "-r", "0", "--result-dir=" + str(folder),
           '--*.source.app[0].freshnessReservationFile="' + str(fence) + '"']
    if sync:
        cmd += ["--*.sink.trustedUpdateAt=100ms", "--*.sink.trustedFreshness=12"]
    result = subprocess.run(cmd, cwd=AUTO / "authentication", capture_output=True, text=True)
    require((result.returncode == 0) == (error is None), (name, result.stdout, result.stderr))
    if error is not None:
        require(error in result.stdout + result.stderr, name)
        return None
    ids, values = {}, {}
    vec, = folder.glob("*.vec")
    for line in vec.read_text().splitlines():
        if line.startswith("vector "):
            _, index, module, signal, *_ = line.split()
            ids[index] = (module.partition(".")[2], signal.split(":")[0])
            values[ids[index]] = []
        elif line and line[0].isdigit():
            index, _, _, value = line.split()
            values[ids[index]].append(float(value))
    return captured(folder / "can.pcap"), values


def main():
    with tempfile.TemporaryDirectory(prefix="autosar27-") as temp:
        base = Path(temp)
        for name in ("LaggingReceiver", "TrustedSync", "KeyChange", "KeyMismatch",
                     "ReservedFreshnessRestart"):
            run = Run(base, AUTO / "authentication", name)
            frames = captured(base / run.name / "can.pcap")
            counters = ([1, 2, 3, 4, 5, 9, 10, 11, 12] if name == "ReservedFreshnessRestart"
                        else list(range(256, 265)))
            require(len(frames) == len(counters), (name, len(frames)))
            for i, (frame, counter) in enumerate(zip(frames, counters)):
                require(len(frame) == 12 and frame[8] == counter % 256, (name, i, frame.hex()))
                replacement = name in ("KeyChange", "KeyMismatch") and i >= 5
                key = bytes(range(16, 32)) if replacement else bytes(range(16))
                mac = subprocess.run(["openssl", "mac", "-macopt", "cipher:AES-128-CBC",
                                      "-macopt", "hexkey:" + key.hex(), "CMAC"],
                                     input=bytes.fromhex("3210") + frame[:8] + counter.to_bytes(4, "big"),
                                     capture_output=True, check=True)
                require(frame[9:] == bytes.fromhex(mac.stdout.decode())[:3], (name, i, frame.hex()))
            expected = ([1] + [2] * 8 if name == "LaggingReceiver" else
                        [0] * 5 + [2] * 4 if name == "KeyMismatch" else [0] * 9)
            serials = ([] if name == "LaggingReceiver" else list(range(1, 6))
                       if name == "KeyMismatch" else list(range(1, 10)))
            require(run.values("sink", "authenticationResult") == expected, name)
            require(run.values("sink", "brakeSerial") == serials, name)
            print(name, "freshness", counters, "receiver", expected)
        fence = base / "reservation.txt"
        frames, values = file_run(base, "first-process", fence)
        require([frame[8] for frame in frames] == list(range(1, 10)), "first process freshness")
        require(fence.read_text().strip() == "12", "first process fence")
        cold_fence = base / "cold.txt"
        shutil.copyfile(fence, cold_fence)
        frames, values = file_run(base, "cold-unsynchronized", cold_fence)
        require([frame[8] for frame in frames] == list(range(13, 22)), "cold freshness")
        require(values["sink", "authenticationResult"] == [1] * 9, "cold receiver")
        frames, values = file_run(base, "cold-synchronized", fence, sync=True)
        require([frame[8] for frame in frames] == list(range(13, 22)), "synchronized freshness")
        require(values["sink", "authenticationResult"] == [0] * 9 and
                values["sink", "brakeSerial"] == list(range(1, 10)), "synchronized receiver")
        broken = base / "invalid.txt"
        broken.write_text("invalid\n")
        file_run(base, "invalid-fence", broken, error="Invalid freshness reservation file")
        file_run(base, "unwritable-fence", base / "missing" / "fence", error="Cannot write freshness reservation")
        require(broken.read_text() == "invalid\n", "invalid fence changed")
        print("File reservation: separate process resumes at 13; synchronized receiver accepts; invalid file fails closed")
        cases = {
            "CoordinatorWait": [(0, 0), (.001244, 1), (.021244, 3), (.035244, 4), (.045244, 0)],
            "CoordinatorAbsent": [(0, 0), (.001244, 1), (.021244, 3)],
            "CoordinatorCancel": [(0, 0), (.001244, 1), (.021244, 3), (.035244, 4), (.04, 1), (.06, 2)],
        }
        for config, expected in cases.items():
            management = Run(base, AUTO / "management", config)
            require(management.samples["lock.app[0]", "nmState"] == expected, config)
            ready = management.samples["lock.app[0]", "nmCoordinatorReady"]
            require(ready == ([] if config == "CoordinatorAbsent" else [(.035244, 1)]), (config, ready))
            print(config, expected)
        management = Run(base, AUTO / "management", "ClusterExpiry")
        clusters = management.samples["lock.app[0]", "nmActiveClusters"]
        require(clusters == [(.001242, 1), (.012238, 3), (.038242, 2), (.039238, 0)], clusters)
        print("ClusterExpiry", clusters)


if __name__ == "__main__":
    main()
