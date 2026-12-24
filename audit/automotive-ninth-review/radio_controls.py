# SPDX-License-Identifier: LGPL-3.0-or-later
"""Reject a late DENM, an incorrect eviction reason, ACK loss and the old NGV split."""
import os
from pathlib import Path
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
ITS = ROOT / "tests/protocol/itsg5"
WIFI = ROOT / "tests/protocol/wifi/itsg5"


def reject(identifier, path, number, before, after, diagnostic):
    source = path.read_text()
    if source.count(before) != 1:
        raise ValueError(f"{identifier} needs one mutation target")
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, prefix="RadioControl", suffix=".test") as tmp:
        tmp.write(source.replace(before, after))
        tmp.flush()
        result = subprocess.run([ROOT / "tests/run-test", "--runs", str(number), tmp.name], cwd=ROOT, text=True,
                                env=dict(os.environ, MODE="release"), stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if not result.returncode or diagnostic not in result.stdout:
        raise RuntimeError(f"{identifier} expected {diagnostic}\n{result.stdout}")
    print(identifier, number, "rejected at", diagnostic, flush=True)


if __name__ == "__main__":
    reject("radio-033", ITS / "DenmDissemination.test", 11, "        if (run == 2)\n            test.act(action().at(1.08)",
           '''        test.act(action().at(1.14).run<DenmService>("first.denm", [](DenmService& service) {
            Packet late("late");
            service.emit(cComponent::registerSignal("denmSubmitted"), &late);
        }));
        if (run == 2)
            test.act(action().at(1.08)''', "signal=denmSubmitted")
    reject("radio-048", ITS / "GeoNetworkingGbc.test", 11, "getReason() != QUEUE_OVERFLOW",
           "getReason() != CONGESTION", "Expected overflow of the first tree at second ingress")
    reject("radio-101", WIFI / "ItsG5DccAirtime.test", 7, "if (loseAck)", "if (true)", "packetReceivedFromLower")
    for run, filled, original in [(1, "469, 2", "467, 18"), (3, "472, 4", "467, 44"), (5, "622, 0", "610, 96")]:
        reject("radio-N02", WIFI / "NgvPpdu.test", run, filled, original, "Unexpected NGV PSDU length or PHY padding")
