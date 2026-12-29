# Following a broadcast through a moving fleet

A vehicle has a 200-byte awareness message to send every 100 ms. How often can a nearby vehicle decode it when hundreds of other transmitters choose from the same pool? In [RoadDirect](../examples/fleet/Fleet.ned), every vehicle selects its own resources and listens to the other vehicles whenever its radio is free. One destination per message records the delivery outcome. This makes the denominator explicit even when the number of vehicles changes along the road.

The [FleetRadio module](../src/rodas/cellular/FleetRadio.cc) resolves simultaneous transmissions together at the end of each slot. This RODAS model operates independently of Simu5G's cellular scheduler and uses message lengths and times to simulate broadcast without feedback. For encoded warnings and feedback experiments, see the [three-station braking model](model.md).

## Run one trace

After [building the optional integration](../README.md#build-the-optional-modules), enter the fleet example directory. For a minimal example, the following inputs hold two cars 30 m apart for 200 ms. The second offer lets you see whether the transmitter reuses its reservation.

```sh
cd integrations/simu5g/examples/fleet
run=$(mktemp -d)
cat > "$run/mobility.csv" <<'CSV'
time_ms,id,x_m,y_m,speed_mps
0,0,0,0,20
0,1,30,0,20
100,0,2,0,20
100,1,32,0,20
CSV
cat > "$run/traffic.csv" <<'CSV'
time_ms,seq,src,dst,bytes,kind
0,1,0,1,200,CAM
100,2,0,1,200,CAM
CSV
rodas --release --simu5g -u Cmdenv -c PC5 -r 0 --result-dir="$run" \
    "--*.pool.mobilityFile=\"$run/mobility.csv\"" \
    "--*.pool.trafficFile=\"$run/traffic.csv\"" \
    "--*.pool.outputFile=\"$run/attempts.csv\""
cat "$run/attempts.csv"
```

In a release run with the default seed, the initial transmissions ended at 4 and 104 ms. Their slot indices, 7 and 207, are exactly one reservation period apart. Both used subchannels 3 and 4. The additional transmissions at 5 and 105 ms demonstrate a cost of sending without feedback. The observer had already decoded each message, yet the transmitter still occupied the air twice.

Supply each file in increasing time order, allowing ties. Vehicle IDs are nonnegative integers. Each mobility snapshot replaces the entire active population for 100 ms, including the final snapshot. New arrivals start with empty sensing histories. The channel uses the sampled coordinates and derives travel from successive positions. Speed is retained in the input format for other consumers. A transmission ending exactly at a snapshot boundary uses the preceding positions.

Each offer has a unique positive sequence number, a source, a distinct observer, a byte count and a traffic label. All labels share a single priority and radio policy. Allow at least the packet delay budget after the last offer and provide mobility through that interval. An unfinished run raises an error at simulation finish.

## From bytes to a grant

At the default numerology μ = 1, each 0.5 ms slot contains five subchannels of ten physical resource blocks (PRBs) each. Their occupied bandwidth is 18 MHz at 30 kHz subcarrier spacing. Changing μ to 0 or 2 changes both slot length and occupied bandwidth. Adjust the subchannel count when holding bandwidth constant. The [parameters](../src/rodas/cellular/FleetRadio.ned) describe an abstract pool, without carrier bandwidth validation or guard band allocation.

The transmitter adds eight bytes for bearer overhead and takes the narrowest contiguous allocation that fits. For one layer, 14 sidelink symbols, three demodulation reference signal symbols and no feedback, each PRB contributes 126 resource elements. The model subtracts 360 elements for the physical sidelink control channel (PSCCH) and a fixed allowance of 144 for second-stage sidelink control information (SCI). It then applies the modulation order, target code rate and transport block size (TBS) rounding in [TS 38.214 V16.11.0 §§5.1.3 and 8.1.3][phy]. The fixed SCI allowance approximates the coded symbol calculation in TS 38.212.

| Payload | Bytes with overhead | Subchannels at MCS 13 | TBS in bytes |
| ---: | ---: | ---: | ---: |
| 100 | 108 | 1 | 185 |
| 200 | 208 | 2 | 480 |
| 300 | 308 | 2 | 480 |
| 500 | 508 | 3 | 784 |

A 200-byte offer therefore has four possible frequency positions in each eligible slot. The pool bitmap repeats over a 100 ms reservation period. Selection starts 3, 5 or 9 physical slots after the offer for μ = 0, 1 or 2, respectively. A slot must end by the deadline, normally 20 ms after the offer.

The decision uses the following subset of [TS 38.214 §8.1.4][phy] and [TS 38.321 V16.13.0 §5.22.1][mac].

1. Each listening radio decodes first-stage SCI on the first occupied subchannel. After a processing lag of 1, 1 or 2 slots, it can exclude a declared repeat and the next periodic use of a resource with a continuing grant. The estimated reference signal received power (RSRP) is the received power on that first subchannel divided by its 120 subcarriers.
2. A vehicle cannot listen while transmitting. It excludes the corresponding slot in the next period unless this leaves fewer than 20% of the original candidates. A single overlapping reservation above −112 dBm can then remove an entire candidate. When fewer than 20% survive, the radio raises the threshold in 3 dB steps and retries the filter.
3. The radio draws uniformly from the remaining candidates. To leave room for a blind repeat it first searches the earlier half of the selection window, falling back to the later half if necessary. A repeat gets a separate later slot within 31 physical slots of the first transmission and within the same budget.
4. Semi-persistent scheduling reuses the allocation every 100 ms for a uniformly drawn 5–15 offers. At expiry, the vehicle keeps it with probability 0.5 and draws another counter or selects afresh. A changed allocation width, repeat policy or incompatible arrival time also triggers selection. One outstanding message per transmitter is allowed.

Each vehicle estimates its channel busy ratio (CBR) from the monitored subchannels in the preceding 100 ms, using the available history during startup. A subchannel counts as busy when total received power exceeds −94 dBm. Above 80% busy, new offers suppress the repeat. These thresholds, the half-window split, keep probability and one-message queue are experiment choices. The model omits priority preemption, pre-transmission re-evaluation, alternative reservation intervals and the full congestion-control configuration.

## What reaches the observer?

At 5.9 GHz, each vehicle splits 23 dBm equally across its allocated subchannels. Every listener sees the same set of transmitters through different paths. The implementation uses [TR 37.885 V15.3.0 §§6.2–6.2.3][channel] for the following inputs.

* Highway and urban line-of-sight (LOS) probabilities and path losses follow Tables 6.2-1 and 6.2.1-1. A fixed random quantile per pair makes vehicle obstruction (NLOSv) persistent as distance changes. Equal antenna and blocker heights select case 3 of the additional lognormal loss model. For urban traces, separations exceeding the assumed street width along **both** axes trigger the building-obstructed NLOS formula. This approximation requires roughly axis-aligned streets.
* Shadowing has a standard deviation of 3 dB for LOS and NLOSv and 4 dB for NLOS. The model correlates successive samples exponentially using total endpoint travel and a chosen 10 m correlation distance. It caches the reciprocal large-scale path over each 100 ms snapshot.
* Each occupied subchannel takes an independent unit-mean fading power draw per slot. The LOS Rician K factors use the urban and highway means of 3.48 and 9 dB in Table 6.2.3-1. Obstructed paths use Rayleigh fading. This simplifies clustered multipath and excludes Doppler and frequency correlation.

Rural runs reuse highway propagation. Tunnel runs add an assumed 8 dB loss to that profile for every link, including interferers. These are sensitivity cases. Neither terrain nor tunnel waveguiding has been calibrated. The noise floor uses −174 dBm/Hz and a 9 dB receiver noise figure. Each subchannel sees only the interfering power that overlaps it.

### Decode probabilities

The receiver maps the signal-to-interference-plus-noise ratios (SINRs) across the occupied subchannels to an effective linear SINR using exponential effective SINR mapping. For subchannel values γ, this gives −β ln(mean(exp(−γ/β))). The resulting value in dB, x, enters a logistic block error rate (BLER) curve, 1 / (1 + exp((x − m) / s)).

The data curves use two-point fits to [5G-LENA NR v5.4 Table 1 AWGN simulations][curves]. For each modulation and coding scheme (MCS), linearly interpolate the SINRs at BLER 0.9 and 0.1 in the published tables. Their mean gives m and their difference divided by 2 ln(9) gives s. The small-block fit uses base graph 2 at 1,160 bits, the large-block fit uses base graph 1 at 5,248 bits, and the switch occurs above a TBS of 3,824 bits.

| MCS | Modulation, rate × 1024 | β | Small m, s (dB) | Large m, s (dB) |
| ---: | --- | ---: | --- | --- |
| 4 | QPSK, 308 | 1.67 | 1.7398, 0.1582 | 1.8125, 0.0929 |
| 13 | 16-QAM, 490 | 5.16 | 8.2060, 0.1775 | 8.3246, 0.1147 |
| 21 | 64-QAM, 616 | 17.06 | 14.9389, 0.2019 | 14.7752, 0.1437 |

These are representative code-block fits. They omit exact segmentation and full transport-block error propagation. The two SCI curves use assumed (m, s) pairs of (−9, 0.6) and (−5, 0.7) dB. Their relative robustness follows the qualitative ordering in [Lusvarghi et al., Figs. 4–6][paper]. Only the first stage can announce a reservation, and both stages must succeed before the receiver can combine data. For a blind hybrid automatic repeat request (HARQ) retransmission, the model sums usable linear effective SINRs before another data decode draw. This approximates Chase combining. It does not simulate incremental redundancy, HARQ feedback or a waveform decoder. Absolute reliability needs independent PC5 link-level or field validation.

## Read the attempt trace

Group rows by `seq`. Count a message once at its first `delivered` row, or as unsuccessful at `lost` or `dropped`. A `retry` row means the initial attempt failed with a repeat still scheduled. A `duplicate` is a blind repeat after a previous delivery, even if the second copy fails to decode. Read `reason` to distinguish the actual outcome. Attempt 0 with slot and subchannel −1 denotes a drop outside the radio.

`time_ms` is the absolute slot end or drop time. `interferers` counts overlapping transmissions, irrespective of capture. `sinr_db` applies to this attempt and `combined_db` and `bler` describe the data decision after both control stages succeed. A blank field indicates an unavailable measurement. `candidates` records the size of the first-transmission candidate set when the grant was selected. Reused grants retain this value. The module's `seed` initializes per-vehicle selection streams and separate channel, sensing and observer streams. A changed workload can consume different draws even with the same seed.

[phy]: https://www.etsi.org/deliver/etsi_ts/138200_138299/138214/16.11.00_60/ts_138214v161100p.pdf
[mac]: https://www.etsi.org/deliver/etsi_ts/138300_138399/138321/16.13.00_60/ts_138321v161300p.pdf
[channel]: https://atisorg.s3.amazonaws.com/archive/3gpp-documents/Rel15/ATIS.3GPP.37.885.V1530.pdf#page=27
[curves]: https://gitlab.com/cttc-lena/nr/-/blob/d69b728da75e9be36a2f25f9e141106fef78ecf6/model/nr-eesm-t1.cc
[paper]: https://doi.org/10.1109/JIOT.2024.3402551
