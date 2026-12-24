# SPDX-License-Identifier: LGPL-3.0-or-later
"""Build a disposable release copy and suppress PHY decisions after their signals."""
import os
from pathlib import Path
import subprocess
import tempfile


# Require a downstream observation to change even though the diagnostic
# emitted by the modified method remains intact.
CASES = [
    ("Arbitration", "canArbitrationSample", "signal=packetSentToLower"),
    ("ArbitrationTie", "canCollisionSample", "signal=canActiveFlagDrive"),
    ("ArbitrationTie", "canActiveFlagDrive", "signal=dominantInterval"),
    ("BitTimingViolations", "canExcessPropagationTime", "ecuB.can[0].mac signal=packetReceivedFromLower"),
    ("BitTimingViolations", "canDataRateMismatch", "ecuD.can[0].mac signal=packetReceivedFromLower"),
    ("FaultInjection", "canPcrcMismatch", "signal=observedDetectorErrorType"),
    ("NominalSampling", "canActiveFlagDrive", "signal=dominantInterval"),
    ("TransmitterDelayCompensation", "canSecondarySample", "xlBadOffset.receiver.can[0].mac signal=packetReceivedFromLower"),
]


def check_failure(decision, expected, code, output):
    reason = next((line for line in output.splitlines() if "reason:" in line and expected in line), "")
    if (code != 1 or "Aggregate result: FAIL" not in output or not reason or
            "Decision suppressed: " + decision not in output):
        raise RuntimeError(output[-3000:])
    return reason.strip()


def modify(source):
    text = source.read_text()
    for signal in sorted({decision for _, decision, _ in CASES}):
        if signal.endswith("Sample"):
            continue
        start = text.index(f'emit(registerSignal("{signal}")')
        pos = text.index('return true;', start)
        text = text[:pos] + f'return !suppress("{signal}");' + text[pos + len('return true;'):]
    marker = "bool CanPhy::compareBit("
    assert text.count(marker) == text.count("return driven != sampled;") == 1
    text = text.replace(marker, '''static bool suppress(const char *decision)
{
    const char *name = std::getenv("RODAS_SUPPRESS");
    if (!name || std::string(name) != decision)
        return false;
    std::cerr << "Decision suppressed: " << name << std::endl;
    return true;
}

''' + marker)
    text = text.replace("return driven != sampled;", "return driven != sampled && !suppress(getSignalName(signal));")
    source.write_text('#include <cstdlib>\n#include <iostream>\n' + text)


def main():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        with subprocess.Popen(["git", "archive", "HEAD"], stdout=subprocess.PIPE) as archive:
            subprocess.run(["tar", "-x", "-C", root], stdin=archive.stdout, check=True)
            if archive.wait():
                raise RuntimeError("Could not export committed source")
        modify(root / "src/rodas/physicallayer/wired/can/CanPhy.cc")

        def run(command, decision=""):
            return subprocess.run(["bash", "-c", 'source setenv && test "$RODAS_ROOT" = "$PWD" && ' + command],
                                  cwd=root, env=dict(os.environ, MODE="release", RODAS_SUPPRESS=decision),
                                  stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)

        build = run("make -j3 MODE=release")
        if build.returncode:
            raise RuntimeError(build.stdout[-3000:])
        verified = set()
        for case, decision, expected in CASES:
            command = "tests/run-test tests/protocol/can/Iso11898" + case + ".test"
            if case not in verified:
                normal = run(command)
                if normal.returncode or "Aggregate result: PASS" not in normal.stdout:
                    raise RuntimeError(normal.stdout[-1500:])
                verified.add(case)
            trial = run(command, decision)
            reason = check_failure(decision, expected, trial.returncode, trial.stdout)
            print(case, decision, reason, flush=True)


if __name__ == "__main__":
    main()
