# Packet-driven gPTP selection experiment

This experiment extends the two-port end-station adapter from [the previous
experiment](clock-27.md) to receive Announce packets from both candidate ports.
A source on each link sends a periodic `GptpAnnounce` and the existing INET
master continues to send Sync and Follow_Up. The receiver forms its ordered
candidate vector from the received priority1, clock quality, priority2,
grandmaster identity, steps removed and source port identity. The lower vector
wins; local candidate order breaks a complete tie. IEEE 802.1AS-2020
clauses 10.3.2–10.3.5 provide the comparison context. Clause 10.3.10.1 defines
the standard receipt timeout in terms of other parameters; this experiment
instead uses a fixed, configured 250 ms lifetime after each accepted packet.

The first selection occurs at 10.00725 ms. The main scenario gives port 1 priority1 100 and port 2 priority1 110. Both
Announce every 100 ms. After the primary's link is disabled at 295 ms, the
last primary packet expires at 460.00725 ms, so the receiver selects port 2.
The link is restored at 805 ms and its next Announce returns selection to port
1 at 810.00725 ms. A second scenario makes port 2's priority1 90 and checks
that it remains selected during the primary outage and recovery. A third sends
port 2's packets in domain 1; the domain 0 receiver ignores them, selects no
port when port 1 expires and recovers when port 1 returns. The test checks
selected-port sequences, accepted-packet signals, selected Follow_Up ports and
matching servo sample times.

The checker also inspects the bytes recorded at the two zone Ethernet
interfaces. It checks the multicast destination, EtherType, PTP type, version,
length and domain, source identity and port, priority, quality, grandmaster
identity and steps removed. These PCAP bytes are produced by INET's recorder
serializing the simulated frames; normal packet transport retains INET packet
chunks, so this is not a claim that the receiver deserialized bytes from a
physical wire. Checksums and Ethernet FCS are computed for capture. The
experiment uses directly connected masters and does not verify physical-layer
interoperability. The 64-byte base Announce omits the Path Trace TLV
described in IEEE 802.1AS-2020 §10.6.3.2.8.

This is not a complete BMCA implementation. Received packets replace the
candidate information for their port directly. Qualification, path trace,
asCapable, management, grandmaster-capability handling and network-wide
convergence are outside the experiment. Only version and domain are checked;
the fixed lifetime does not derive from the packet's log interval. As in the
injected experiment, peer-delay requests are disabled, the delay estimate is
zero, and selection changes must occur between Sync exchanges. The test does
not establish behavior for a change during an exchange, source authentication,
clock accuracy or servo bounds. Candidate ports remain eligible for Announce
reception while only the selected port participates in synchronization.

After loading the RODAS/INET environment and building release, run
`python3 examples/automotive/backbone/check_announce.py`. The checker runs
three 1.15 s simulations and compares captured fields and recorded vectors.
The earlier `check_selection.py` exercises the retained injected mode.

Initialization rejected priorities −1 and 256 and a 0.1 ps interval that rounded
to zero at 1 ps resolution. The release build and both checks passed with the extended INET worktree at
revision `413f502e0db5d3bb6f1e8c37e8776fc2a9fea551`. The inherited scenario
reports unused configuration entries for disabled diagnostic components and
replaced gPTP settings.
