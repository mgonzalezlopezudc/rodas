# SPDX-License-Identifier: LGPL-3.0-or-later
"""Compare brake application bytes, security decisions and CPU completion times."""
import argparse
from binascii import crc_hqx
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import struct
import subprocess
import tempfile

from Cryptodome.Cipher import AES
from Cryptodome.Hash import CMAC

HERE = Path(__file__).resolve().parent
RELEASES = [110, 115, 120, 125, 130, 140, 145, 150, 155]


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def vectors(folder):
    samples, ids = {}, {}
    path, = folder.glob("*.vec")
    for line in path.read_text().splitlines():
        if line.startswith("vector "):
            _, i, module, signal, _ = line.split()
            key = module.partition(".")[2] + "." + signal.partition(":")[0]
            samples[key] = ids[i] = []
        elif line and line[0].isdigit():
            i, _, time, value = line.split()
            ids[i].append((float(time), float(value)))
    return samples


def captured(path):
    data = path.read_bytes()
    require(data[:4] == b"\xd4\xc3\xb2\xa1" and int.from_bytes(data[20:24], "little") == 227, path)
    pos = 24
    frames = []
    while pos < len(data):
        _, _, captured_size, original = struct.unpack_from("<IIII", data, pos)
        ident, length, flags = struct.unpack_from(">IBB", data, pos + 16)
        require(captured_size == original == 72 and ident == 0x100 and flags == 5, "CAN FD")
        frames.append(data[pos + 24:pos + 24 + length])
        pos += 88
    require(pos == len(data), path)
    return frames


def reference(secure, protected, fault):
    frames = []
    for i, ms in enumerate(RELEASES):
        cancel = i in (2, 8)
        unit = struct.pack(">BIHB", i + 1, ms, 0 if cancel else 1000, 128 if cancel else 45)
        if protected:
            data = bytes([i]) + unit + b"\0"
            crc = crc_hqx(data + bytes.fromhex("3412"), 0xffff)
            if i == 3 and fault == "badChecksum":
                crc ^= 1
            unit = crc.to_bytes(2, "little") + data
        if secure:
            auth = CMAC.new(bytes(range(16)), ciphermod=AES)
            auth.update(bytes.fromhex("3210") + unit + (i + 1).to_bytes(4, "big"))
            unit += bytes([i + 1]) + auth.digest()[:3]
        if i == 3:
            if fault == "repeat":
                unit = frames[-1]
            elif fault == "badTag":
                unit = unit[:-1] + bytes([unit[-1] ^ 1])
            elif fault == "drop":
                continue
        frames.append(unit)
    return frames


def inspect(folder, config, secure, protected, fault):
    samples = vectors(folder)
    flex = config == "ViaFlexRay"
    sink = "onboard.peer[1].host." if flex else "sink."
    source = ("onboard." if flex else "") + "source.app[0]."

    def values(k):
        return [v for _, v in samples[k]]

    def times(k):
        return [t for t, _ in samples[k]]

    auth = values(sink + "authenticationResult")
    e2e = values(sink + "profileResult")
    accepted = values(sink + "brakeSerial")
    applied = times(sink + "brakeApplied")
    released = times(sink + "brakeReleased")
    verify = times("verify.cpu.ecuSent")
    require(all(t in verify for t in times(sink + "brakeSerial") + applied), "early decision")
    if config == "Interrupted":
        require(len(verify) == 1 and verify[0] > .135 and not (auth or accepted or applied), "interrupted job")
    elif secure:
        require(times(sink + "authenticationResult") == verify, "missing authentication")
    else:
        require(not auth, "unexpected security check")
    if config == "Interrupted":
        require(len(captured(folder / "can.pcap")) == 1, "interrupted command")
    elif config == "AtExpiry":
        require(auth == [0] and not accepted and not applied and verify == [1.110], "at expiry")
    elif config == "BeforeExpiry":
        require(auth == [0] and accepted == [1] and applied == [1.109999999999999] and
                released == [1.110], "before expiry")
    elif config == "Expired":
        require(auth == [0] and not accepted and not applied and verify[0] > 1.110, "expired")
    elif config == "InvalidCancellation":
        require(auth == [0, 2] and accepted == [1] and len(applied) == 1 and released == [1.110],
                "original expiry")
    elif config == "TwoCauses":
        require(auth == [0, 0, 0] and values(source + "brakeActionCount") == [1, 2, 1] and
                accepted == [1, 2, 3] and len(applied) == 1 and released == [2.210], "remaining cause")
    else:
        require(captured(folder / "can.pcap") == reference(secure, protected, fault), "CAN bytes")
        serials = list(range(1, 10))
        require(values(source + "brakeCommandSerial") == serials, "admitted serials")
        if secure:
            expected = [0] * 9
            if flex:
                expected = [0]*5 + [1] + [0]*4 + [1]*4
            if fault == "drop":
                del expected[3]
            elif fault in ("repeat", "badTag"):
                expected[3] = 1 if fault == "repeat" else 2
            require(auth == expected, (folder, auth))
        if protected and secure:
            expected = [0]*9
            if fault == "badChecksum":
                expected[3:5] = [4, 1]
            elif fault:
                expected[3:5] = [1]
            require(e2e == expected, ("E2E", folder, e2e))
        if not protected:
            require(not e2e, "unexpected E2E")
        if protected:
            serials.remove(1)
        if fault:
            serials.remove(4)
        require(accepted == serials, ("accepted", folder, accepted, serials))
        require(len(applied) == len(released) == (3 if config == "ReceiverRestart" else 2), "actuation")
        if config == "ReceiverRestart":
            require(released[1] == .132 and .140 < applied[-1] < .141, "receiver crash and reapply")
        if config == "Contention":
            require(max(values("generate.cpu.ecuLatency")) > .005, "no contention")
        if config == "Zero":
            require(values("generate.cpu.ecuLatency") == values("verify.cpu.ecuLatency") == [0] * 9, "CPU cost")
    sca, = folder.glob("*.sca")
    bus = "onboard.bus" if flex else "first"
    busy = sum(float(line.split()[3]) for line in sca.read_text().splitlines()
               if line.startswith(f"scalar BrakeExperiment.{bus} canBus") and
               line.split()[2] in ("canBusNominalTime:sum", "canBusDataRateTime:sum"))
    require(busy > 0, "missing bus time")
    first = f"{applied[0] * 1000:.6f}" if applied else "-"
    print(folder.name, "first brake ms", first, "first CAN bus us", round(busy * 1e6, 2),
          "accepted", [int(i) for i in accepted], flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("release", "debug"), default="release")
    parser.add_argument("--jobs", type=int, default=2)
    args = parser.parse_args()
    base = HERE.parents[2] / "out"
    base.mkdir(exist_ok=True)
    root = Path(tempfile.mkdtemp(dir=base, prefix="authentication-"))
    print(root, flush=True)

    def run(case):
        config, secure, protected, fault = case
        folder = root / f"{config}-{secure}-{protected}{fault}"
        folder.mkdir()
        cmd = ["rodas", "--" + args.mode, "-u", "Cmdenv", "-c", config, "-r", "0",
               "--result-dir=" + str(folder), f"--*.secure={bool(secure)}".lower(),
               f"--*.e2e={bool(protected)}".lower()]
        if config == "ViaFlexRay":
            size = 8 + 4 * (secure + protected)
            cmd.append(f"""--*.onboard.gateway.host.routes=xml("<routes><route canId='0x100' slot='3' format='fd{size}'/></routes>")""")
        if fault:
            cmd.append(f'--*.source.app[0].simulationFault="{fault}"')
        with (folder / "run.log").open("w") as log:
            subprocess.run(cmd, check=True, stdout=log, stderr=subprocess.STDOUT, cwd=HERE)
        require("Simulation time limit reached" in (folder / "run.log").read_text(), folder)
        inspect(folder, *case)

    cases = [(route, secure, protected, "") for route in ("Authentic", "ViaAcf", "ViaFlexRay")
             for secure in (0, 1) for protected in (0, 1)]
    cases += [("Authentic", 1, 1, fault) for fault in ("badTag", "badChecksum", "repeat", "drop")]
    cases += [(config, 1, 0, "") for config in ("Zero", "Contention", "Expired", "TwoCauses",
              "AtExpiry", "BeforeExpiry", "Interrupted",
              "InvalidCancellation", "SenderRestart", "ReceiverRestart")]
    with ThreadPoolExecutor(args.jobs) as pool:
        list(pool.map(run, cases))


if __name__ == "__main__":
    main()
