# SPDX-License-Identifier: LGPL-3.0-or-later
"""Challenge the ISO-TP and single-hop byte comparisons in disposable fixture copies."""

from concurrent.futures import ThreadPoolExecutor
from runpy import run_path

probe = run_path("audit/automotive-eleventh-review/native_controls.py")["probe"]
address = "Iso15765CanFdAndAddressing"
segmented = "Iso15765SingleAndMultiFrame"


def report_fault(name, offset):
    emit = "emit(packetSentToLowerSignal, packet.get());"
    replacement = f"""
        if (packet->isName("{name}")) {{
            auto bytes = packet->peekDataAsBytes()->getBytes();
            bytes.at({offset}) ^= 1;
            packet.reset(new Packet("{name}", makeShared<BytesChunk>(bytes)));
        }}
        {emit}"""
    return name, "VanetzaInteroperability", 0, emit, replacement


cases = [
    report_fault("interactive", 36),
    report_fault("CAM", 38),
    # Change only the MAC expectation. The ISO-TP submission still matches.
    (
        "target",
        address,
        0,
        "auto frame = [=]",
        "auto frame = [=, expected = [&] { auto bytes = expected; bytes[0] ^= 1; return bytes; }()]",
    ),
    ("fixed-pad", address, 1, "${default,0xA5}", "${default,0xCC}"),
    (
        "peer-pad",
        address,
        1,
        "*.ecuB.isotp.targetAddress",
        "*.ecuB.isotp.paddingByte = 0xA5\n*.ecuB.isotp.targetAddress",
    ),
    (
        "short-pad",
        segmented,
        0,
        "getBytes() == single;",
        "getBytes() == std::vector<uint8_t>{5, 0, 1, 2, 3, 4, 0xcc, 0};",
    ),
    *[
        (f"tail-{run}", segmented, run, "32 : 8, 0xcc", "32 : 8, 0xa5")
        for run in (0, 1)
    ],
]

if __name__ == "__main__":
    with ThreadPoolExecutor(max_workers=2) as pool:
        for output in pool.map(
            probe,
            [
                (*case, "assertion failed", mode)
                for mode in ("release", "debug")
                for case in cases
            ],
        ):
            print(output, flush=True)
