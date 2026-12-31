# SPDX-License-Identifier: LGPL-3.0-or-later
"""Summarize tagged and untagged wheel packets from the long replication run."""

import csv
import hashlib
from pathlib import Path
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "misc/automotive"))
from check_redundancy import LINKS, read_link


def main(folder):
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["link", "events", "first_sample", "last_sample", "nonconsecutive_steps",
                     "sequence_mismatches", "session_mismatches", "payloads_sha256", "capture_sha256"])
    for name, vlan in zip(LINKS, (1, 2, None)):
        capture = folder / (name + ".pcap")
        events, _ = read_link(capture, vlan)
        samples = []
        bad_seq = bad_session = 0
        digest = hashlib.sha256()
        for seq, payload, _ in events:
            session, = struct.unpack_from("!H", payload, 10)
            sample, = struct.unpack_from("!I", payload, 16)
            digest.update(payload)
            samples.append(sample)
            bad_seq += seq is not None and seq != (sample - 1) % 65536
            bad_session += session != sample % 65536
        jumps = sum(b != a + 1 for a, b in zip(samples, samples[1:]))
        writer.writerow([name, len(events), samples[0], samples[-1], jumps, bad_seq if vlan else "",
                         bad_session, digest.hexdigest(), hashlib.sha256(capture.read_bytes()).hexdigest()])


if __name__ == "__main__":
    main(Path(sys.argv[1]))
