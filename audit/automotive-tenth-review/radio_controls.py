#!/usr/bin/env python3
# SPDX-License-Identifier: LGPL-3.0-or-later
"""Exercise receiver table deletion, NGV CRC classification and receiver busy timing."""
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
    reject("radio-034", ITS / "DenmDissemination.test", 2,
           """static bool containsAction(const DenmService& service)
    {
        return (service.*&DenmTableProbe::received).count(actionId) != 0;""",
           """static bool containsAction(DenmService& service)
    {
        auto& table = service.*&DenmTableProbe::received;
        static const auto saved = table.at(actionId);
        table.emplace(actionId, saved);
        return table.count(actionId) != 0;""",
           "Expired DENM action still in receiver table")
    reject("radio-N01", WIFI / "NgvPpdu.test", 0,
           "if (input.validCrcMismatch)", "if (true)",
           "Missing NGV-SIG CRC FormatViolation")
    reject("radio-N01", WIFI / "NgvPpdu.test", 0,
           "auto state = check_and_cast<IRadio *>(peerRadio)->getReceptionState();",
           """receiveSignal(receiverRadio, IRadio::receptionStateChangedSignal,
                intval_t(IRadio::RECEPTION_STATE_IDLE), nullptr);
        auto state = check_and_cast<IRadio *>(peerRadio)->getReceptionState();""",
           "NGV receiver left busy state outside predicted RXTIME boundary")
