# Physical-layer implementation and validation roadmap

[Review 30](physical-30.md) implements the first exploratory 10BASE-T1S data replay and compares three voltage traces against an ideal circuit. The next step is to pin final-edition limits and obtain measured reference traces.

Three [vehicle assessments](vehicle.csv) need electrical evidence. The current packet simulations can establish when a station transmitted, which frame arrived and how a protocol reacted. To decide whether a receiver could recover the symbols on a particular cable, the model also needs the transmitter waveform, channel response, receiver characteristics and a time reference. Keep each of these assessments **missing** until executable evidence reaches that boundary.

## 1. Establish the electrical reference

Start with 10BASE-T1S because the existing beacon-loss and collision-avoidance workloads already provide repeatable traffic. For each medium, select a specific topology and transceiver role, pin the controlling edition, and record each applicable clause, test point, stimulus, units, measurement bandwidth, limit and tolerance. Record the provenance and license of every imported channel or trace. Where normative limits or reference traces are unavailable, label the experiment exploratory and leave the corresponding requirement open.

For each reference case save the transmitted symbols, sampled differential voltages at the relevant terminals, receiver decisions and recovered timing. Use the same input sequence for the reference and simulation. Record sample rate, clock offset, filtering, termination, noise seed and reference-plane alignment. Check sample-rate convergence by repeating at twice the rate. Derive acceptance tolerances from the applicable measurement procedure and instrument uncertainty before comparing the model with held-out traces.

## 2. Build three bounded models

| Medium and source boundary | First implementation | Independent comparison and controls |
| --- | --- | --- |
| 10BASE-T1S, IEEE 802.3cg-2019 clauses 147 and 148 | Convert PHY symbols to differential Manchester waveforms. Propagate them through a measured mixing segment with terminations and stubs. Recover signal presence, transitions and bits at each tap. Keep PLCA scheduling visible separately. | Compare near and far captures on the same segment. Vary stub length, termination and simultaneous transmitters, then check recovered symbols and carrier indications against captures. Repeat the beacon-loss workload to measure the effect on PLCA. |
| 100BASE-T1 and 1000BASE-T1, IEEE 802.3-2022 clauses 96 and 97 | Build separate rate-specific coding, training and receive paths. Model both directions on one pair with echo, insertion loss and clock recovery. Start with one master and one slave on a calibrated link at each rate. | Compare training events, decoded symbols and error counts with independent PHY traces at each rate. Sweep cable loss, residual echo and clock offset independently. Include failure to establish a link and loss of synchronization. |
| FlexRay EPL 3.0.1 | Begin with a passive bus, differential driver levels, propagation, termination and receiver thresholds. Map idle, wakeup and active transitions to the existing protocol controller. Add active stars only after validating the bus. | Measure both ends of a bus against a transceiver or independent circuit simulation. Sweep loading, propagation and pulse widths around the specified boundaries. Check receiver decisions, wakeup detection and the resulting controller state separately. |

## 3. Integrate and qualify

Give each detailed model a selectable simulation mode so packet-level studies retain their existing cost and assumptions. Pass symbols and timestamps across the physical interface, and record the reason for each failed reception. For example, an absent beacon can result from silence at the source or a transmitted waveform that the listener fails to decode. A packet-loss counter alone cannot distinguish them. Align the source trace, tap voltage and listener decision before attributing the loss.

Validate the electrical model first, then replay identical traffic through the protocol stack. Keep calibration and validation channels separate. Report timing residuals, voltage errors, symbol decisions, error rates with confidence intervals and runtime per simulated second. For every applicable threshold include a passing case, a failing case and a boundary case. Retain raw trace hashes, configuration, simulator version and comparison scripts with each result. A reduced model may reuse the resulting error distributions only within its validated channel and operating range. Report that range alongside any protocol-level conclusions.
