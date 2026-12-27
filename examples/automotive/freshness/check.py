# SPDX-License-Identifier: LGPL-3.0-or-later
"""Exercise freshness boundaries and lifecycle using the authenticated brake network."""
import argparse
import importlib.util
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("auth_check", HERE.parent / "authentication" / "check.py")
auth = importlib.util.module_from_spec(spec)
spec.loader.exec_module(auth)


def reference(frame, counter):
    mac = auth.CMAC.new(bytes(range(16)), ciphermod=auth.AES)
    mac.update(bytes.fromhex("3210") + frame[:-4] + counter.to_bytes(4, "big"))
    return frame[-4:] == bytes([counter & 255]) + mac.digest()[:3]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("release", "debug"), default="release")
    parser.add_argument("--case", help="Run only the named case")
    args = parser.parse_args()
    (HERE.parents[2] / "out").mkdir(exist_ok=True)
    root = Path(tempfile.mkdtemp(prefix="freshness-", dir=HERE.parents[2] / "out"))
    print(root, flush=True)
    cases = ("Freshness", "WindowEight", "WindowNine", "BadTagRecovery", "BadWindowEdge",
             "ColdReset", "ColdAligned", "ReplayAfterRestart", "Interrupted", "SenderInterrupted", "Exhaustion")
    if args.case and args.case not in cases:
        parser.error("unknown case: " + args.case)
    for case in cases:
        if args.case and case != args.case:
            continue
        folder = root / case
        folder.mkdir()
        cmd = ["rodas", "--" + args.mode, "-u", "Cmdenv", "-c", case, "-r", "0", "--result-dir=" + str(folder)]
        if case == "Interrupted":
            cmd.append("--*.secure=true")
        run = subprocess.run(cmd, cwd=HERE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        (folder / "run.log").write_text(run.stdout)
        if case == "Exhaustion":
            auth.require(run.returncode != 0 and "Brake freshness exhausted" in run.stdout, "exhaustion did not stop sender")
            frames = auth.captured(folder / "can.pcap")
            auth.require(len(frames) == 1 and reference(frames[0], 0xffffffff), (case, "final usable counter"))
            print(case, "sender stopped on counter exhaustion")
            continue
        auth.require(run.returncode == 0 and "Simulation time limit reached" in run.stdout, (case, run.stdout[-2000:]))
        samples = auth.vectors(folder)
        values = lambda key: [int(v) for _, v in samples["sink." + key]]
        result, accepted = values("authenticationResult"), values("brakeSerial")
        capture = folder / "can.pcap"
        frames = [] if case == "SenderInterrupted" and capture.read_bytes() == b"" else auth.captured(capture)
        expected_count = {"SenderInterrupted": 0, "Interrupted": 1}.get(case, 9)
        auth.require(len(frames) == expected_count, (case, len(frames)))
        if not accepted:
            auth.require(not values("brakeApplied"), (case, "unexpected application"))
        initial = {"Freshness": 254, "WindowEight": 7, "WindowNine": 8, "BadWindowEdge": 7,
                   "ColdReset": 256, "ColdAligned": 256}.get(case, 0)
        for i, frame in enumerate(frames):
            counter = initial + i + 1
            if i == 0 and case in ("BadTagRecovery", "BadWindowEdge"):
                auth.require(not reference(frame, counter), (case, "expected bad first tag"))
                frame = frame[:-1] + bytes([frame[-1] ^ 1])
            if i == 5 and case == "ReplayAfterRestart":
                counter = 5
            auth.require(reference(frame, counter), (case, counter, "reference CMAC"))
        if case == "Freshness":
            auth.require(result == [0] * 9 and [f[-4] for f in frames[:3]] == [255, 0, 1] and accepted == list(range(1, 10)), case)
        elif case in ("WindowEight", "ColdAligned"):
            auth.require(result == [0] * 9 and accepted == list(range(1, 10)), case)
        elif case == "WindowNine":
            auth.require(result == [1] * 9 and not accepted, case)
        elif case == "BadTagRecovery":
            auth.require(result == [2] + [0] * 8 and accepted == list(range(2, 10)), case)
        elif case == "BadWindowEdge":
            # Accepting the failed count of 8 would put count 9 inside the next window.
            auth.require(result == [2] + [1] * 8 and not accepted, (case, result, accepted))
        elif case == "ColdReset":
            # Low bytes match 1..9, but all source tags use the next high byte.
            auth.require(result == [2] * 8 + [1] and not accepted, (case, result, accepted))
        elif case == "ReplayAfterRestart":
            auth.require(frames[5] == frames[4] and result == [0] * 5 + [1] + [0] * 3 and accepted == [1, 2, 3, 4, 5, 7, 8, 9], (case, result, accepted))
            auth.require(any(t == .132 for t, _ in samples["sink.brakeReleased"]), "restart did not release")
        elif case == "SenderInterrupted":
            auth.require(not frames and not result and not accepted and len(samples["generate.cpu.ecuSent"]) == 1 and samples["generate.cpu.ecuSent"][0][0] > .125, case)
        elif case == "Interrupted":
            auth.require(not result and not accepted and len(samples["verify.cpu.ecuSent"]) == 1 and samples["verify.cpu.ecuSent"][0][0] > .135, case)
        print(case, "authentication", result, "accepted", accepted, flush=True)


if __name__ == "__main__":
    main()
