# PC5 sensing comparison with 5G-LENA

At the 810 ms selection in two RODAS braking runs, the 5G-LENA resource selector agreed on every initial and retained slot–subchannel pair. Passing RODAS observations into the reference selector isolates the Mode 2 sensing decision from propagation, decoding and scheduling differences between the simulators.

| RODAS observation at the source | Initial pairs | Retained pairs | Agreement |
| --- | ---: | ---: | --- |
| First-stage sidelink control information (SCI) decoded on subchannel 0 in slots 712, 716, …, 768 | 30 | 15 | Both selectors exclude subchannel 0 in slots 812, 816, …, 868 and retain subchannel 1 in those same slots. |
| The source transmits in slot 712 and therefore cannot monitor it | 22 | 20 | Both selectors exclude both subchannels in slot 812 and retain both in slots 813–822. |

Both comparisons used 1 ms slots, two 10-resource-block subchannels, one subchannel per candidate, a 100 ms sensing window, one processing slot, a 100 ms reservation period and a 20% minimum retained fraction. All priorities were 3. The received-SCI case used the pool bitmap `1000`, a packet delay budget of 70 ms and an RSRP threshold of −128 dBm. The trace recorded the reference signal received power (RSRP) as −82.636 dBm, comfortably above this threshold. The own-transmit case used an all-slots pool and a 50 ms packet delay budget. Both results held at the initial thresholds and without restoring the resources excluded for unmonitored slots.

5G-LENA required a physical pool pattern whose length divides the reservation period. Its pool construction used all uplink slots and repeated the RODAS bitmap to a 20-slot pattern for the received-SCI case and a 10-slot pattern for the own-transmit case. With these patterns, a 100 ms reservation returns to the same point in the bitmap. This is the subset in which RODAS's logical-slot advancement and 5G-LENA's physical-slot projection produce identical target slots. Cases with arbitrary pool holes or periods that are not a multiple of the reference pattern need separate treatment. [5G-LENA resource pool implementation][lena-pool]

The comparison ends at candidate selection. RODAS simulated the transmissions that supplied the SCI and own-transmit entries. The reference driver injects those entries directly into the 5G-LENA MAC and observes the candidate trace. Evaluating packet delivery, collision and hidden-terminal effects, PSFCH feedback, or HARQ across the simulators would require a paired radio scenario. The comparison covers allocations one subchannel wide. [RODAS Mode 2 model](../model.md)

The [extended comparison](../../../../tests/reports/conformance/pc5-followup.md) covers an uneven bitmap, three numerologies, asymmetric priority thresholds and a separate feedback timing probe.

The [link and delivery comparison](../../../../tests/reports/conformance/pc5-next.md) calls the native MAC for feedback timing, compares free-space received power and exercises live unicast delivery and retransmission in both simulators.

## Executed evidence

The RODAS runs used OMNeT++ 6.5.0, stock INET 4.8.0 at `d32fbda99f64004f9797f40da6626b1b390cf033`, and Simu5G at `524f22705028bb638ad1d5ccb3069b735354a4a8` with the [stock initialization patch](../../../../_scripts/simu5g.md). The braking configuration and PC5 pool came from RODAS commit `c0bca707774b644f4267d1d81f1f1dcda089ccf2`. The separate [RODAS replay](../replay.py) agreed with 16 transmissions and 30 selection passes in the received-SCI run and 6 transmissions and 6 selection passes in the own-transmit run. These [matched observations](observations.json) were also reproduced byte for byte with the locally extended INET build at `413f502e0db5d3bb6f1e8c37e8776fc2a9fea551`, whose working tree included mobility and radio changes.

Two controls changed the input history while preserving the logged RODAS candidate decisions. Lowering the traced SCI power to −130 dBm restored all 30 candidates in 5G-LENA, and removing the source's slot-712 transmission restored all 22 in the own-transmit case. The comparison reported a mismatch in both controls.

The original `nr-sl-sensing` suite passed all 4 checks and `nr-sl-sensing-verification` passed all 14 checks with the complete NR module built with sidelink enabled. The build used GCC 15.2, CMake 4.5.2 and Ninja 1.13.2. In the first suite's numerology-2 TDD case, the one-subchannel branch retained 15 of 30 pairs, all on subchannel 1. Its two-subchannel branch retained 15 of 15 after a 3 dB threshold increase. With SCI detected in only two earlier slots, it retained 13 of 15, with slots 8445 and 8446 excluded. The own-transmit branch retained 28 of 30, with both candidates at slot 8445 excluded.

The candidate driver linked to the complete NR module reproduced the recorded comparison JSON byte for byte with both INET builds. The [isolated build](#reproduce-with-ns-3-core) also produced the same candidate sets and passed all 18 checks. It compiled the pinned candidate selection, history expiry and pool construction functions unchanged, with a minimal MAC object for attributes and tracing.

## Reproduce the comparison

Use GCC with C++23 support, CMake 3.25 or later, Ninja, Git, Python 3 and the SQLite development headers and library. For RODAS, set up the [optional Simu5G integration](../../README.md#build-the-optional-modules) first. Run the following from the RODAS project root. The source directories are new clones in `out/lena`.

```sh
rodas_root="$PWD"
reference_root="$rodas_root/out/lena"
ns3_root="$reference_root/ns-3"
(
    set -e
    mkdir -p "$reference_root"
    git clone --depth 1 --branch ns-3.49 https://gitlab.com/nsnam/ns-3-dev.git "$ns3_root"
    git clone --depth 1 --branch v5.4 https://gitlab.com/cttc-lena/nr.git "$ns3_root/contrib/nr"
    test "$(git -C "$ns3_root" rev-parse HEAD)" = 418210e8914e9f6bcb5cddbcc94a2cecb7853b68
    test "$(git -C "$ns3_root/contrib/nr" rev-parse HEAD)" = d69b728da75e9be36a2f25f9e141106fef78ecf6
    cd "$ns3_root"
    ./ns3 configure -G Ninja --enable-modules=nr --disable-examples --enable-tests \
        --enable-asserts --enable-logs --build-profile=debug \
        -- -DNR_SIDELINK=ON '-DCMAKE_CXX_FLAGS_DEBUG=-O0 -g0'
    ./ns3 build -j 3 nr
)
```

The two upstream suites use synthetic inputs with a broader set of checks than the matched braking runs. The first suite tests candidate widths of one and two subchannels, threshold relaxation, own-transmit exclusions and history expiry. The second suite tests the selection and sensing windows, reservation projection, threshold handling and other sensing decisions. Compile the original suite sources into the ns-3 runner so the build is limited to the required simulator modules. [Original sensing suite][lena-sensing] [Sensing verification suite][lena-verification]

```sh
mkdir -p "$reference_root/native/verification"
(
    set -e
    cd "$ns3_root"
    c++ -std=c++23 -I"$ns3_root/build/include" -DNS3_ASSERT_ENABLE -DNS3_LOG_ENABLE \
        utils/test-runner.cc contrib/nr/test/sidelink/nr-sl-sensing-test.cc \
        contrib/nr/test/sidelink/nr-sl-sensing-verification-test.cc \
        contrib/nr/test/sidelink/nr-sl-verification-test-utils.cc \
        -L"$ns3_root/build/lib" -Wl,-rpath,"$ns3_root/build/lib" \
        -lns3.49-nr-debug -lns3.49-core-debug -o "$reference_root/native/test-runner"
    NS_LOG=NrSlSensingTest=level_debug "$reference_root/native/test-runner" --suite=nr-sl-sensing --verbose \
        > "$reference_root/native/nr-sl-sensing.log" 2>&1
    "$reference_root/native/test-runner" --suite=nr-sl-sensing-verification --verbose \
        --tempdir="$reference_root/native/verification" \
        > "$reference_root/native/nr-sl-sensing-verification.log" 2>&1
)
```

Generate the RODAS radio observations and capture textual candidate decisions. The selection at 810 ms is a fresh selection in both cases. In the own-transmit run, five opportunities exhaust the grant used for the last transmission in slot 712.

```sh
mkdir -p "$reference_root/rodas/sensing" "$reference_root/rodas/history"
(
    set -e
    cd integrations/simu5g/examples/braking
    rodas --release --simu5g -u Cmdenv -c Pc5Collision -r 0 \
        --result-dir="$reference_root/rodas/sensing" --cmdenv-express-mode=false \
        --sim-time-limit=870ms '--*.numUe=0' '--*.middle.brake.brakeTime=710ms' \
        '--*.middle.brake.repetitionInterval=4ms' '--*.middle.brake.repetitionDuration=60ms' \
        '--*.pool.dataSinrDb=2' '--*.pool.poolBitmap="1000"' '--*.pool.selectionEndSlots=59' \
        '--*.pool.packetDelayBudget=70ms' '--*.pool.rsrpThresholdDbm=-128' \
        > "$reference_root/rodas/sensing/run.log" 2>&1
    rodas --release --simu5g -u Cmdenv -c Pc5 -r 0 \
        --result-dir="$reference_root/rodas/history" --cmdenv-express-mode=false \
        --sim-time-limit=830ms '--*.numUe=0' '--*.front.brake.brakeTime=310ms' \
        '--*.front.brake.repetitionInterval=100ms' '--*.front.brake.repetitionDuration=600ms' \
        '--*.pool.poolBitmap="1"' '--*.pool.sourcePreference=0' '--*.pool.reselectionCounter=5' \
        > "$reference_root/rodas/history/run.log" 2>&1
)
```

The [candidate driver](candidates.cc) links the 5G-LENA NR library and connects to the MAC's public sensing trace. It uses the same class name that the upstream MAC declares as a friend for standalone selector access. The [comparison script](compare.py) passes decoded SCI and own-transmit history through that driver. It compares retained candidate identities with the RODAS trace and reconstructs the initial grid from the bitmap and selection window, checking its size against the logged count. It also compares the retained sensing entries, both windows, the history reset and the threshold increase.

```sh
reference_driver="$rodas_root/integrations/simu5g/sidelink/reference"
c++ -std=c++23 -I"$ns3_root/build/include" -DNS3_ASSERT_ENABLE -DNS3_LOG_ENABLE \
    "$reference_driver/candidates.cc" \
    -L"$ns3_root/build/lib" -Wl,-rpath,"$ns3_root/build/lib" \
    -lns3.49-nr-debug -lns3.49-core-debug -o "$reference_root/native/candidates"
python3 "$reference_driver/compare.py" "$reference_root/native/candidates" \
    "$reference_root/rodas/sensing/run.log" "$reference_root/rodas/history/run.log" \
    > "$reference_root/native/comparison.json"
cmp "$reference_root/native/comparison.json" "$reference_driver/observations.json"
```

## Reproduce with ns-3 core

For the isolated run, configure the same pinned checkouts as above and build the `core` target instead of `nr`. The build script uses GNU Make to assemble the selector with the upstream functions and compile the original suite sources into the ns-3 runner. Keep the same RODAS observations.

```sh
reference_driver="$rodas_root/integrations/simu5g/sidelink/reference"
(
    cd "$ns3_root"
    ./ns3 build -j 3 core
)
python3 "$reference_driver/build-isolated.py" "$ns3_root" "$reference_root/isolated"
mkdir -p "$reference_root/isolated/verification"
NS_LOG=NrSlSensingTest=level_debug "$reference_root/isolated/test-runner" \
    --suite=nr-sl-sensing --verbose > "$reference_root/isolated/nr-sl-sensing.log" 2>&1
"$reference_root/isolated/test-runner" --suite=nr-sl-sensing-verification --verbose \
    --tempdir="$reference_root/isolated/verification" \
    > "$reference_root/isolated/nr-sl-sensing-verification.log" 2>&1
python3 "$reference_driver/compare.py" "$reference_root/isolated/candidates" \
    "$reference_root/rodas/sensing/run.log" "$reference_root/rodas/history/run.log" \
    > "$reference_root/isolated/comparison.json"
cmp "$reference_root/isolated/comparison.json" "$reference_driver/observations.json"
```

### Reuse the native reference programs

For repeated comparisons, keep the pinned ns-3 and NR build from [the full procedure](#reproduce-the-comparison). With that tree and the RODAS logs available, run the following from the RODAS root with Python 3.11 or later. Set `ns3_root` to the retained build if it lives outside this worktree. Give the helper an empty directory on first use and keep it for later runs.

```sh
(
    set -e
    ns3_root="$PWD/out/lena/ns-3"
    driver="$PWD/integrations/simu5g/sidelink/reference"
    native="$PWD/out/lena/native-incremental"
    python3 "$driver/build-native.py" "$ns3_root" "$native"
    mkdir -p "$native/verification"
    NS_LOG=NrSlSensingTest=level_debug "$native/test-runner" --suite=nr-sl-sensing --verbose \
        > "$native/nr-sl-sensing.log" 2>&1
    "$native/test-runner" --suite=nr-sl-sensing-verification --verbose \
        --tempdir="$native/verification" > "$native/nr-sl-sensing-verification.log" 2>&1
    python3 "$driver/compare.py" "$native/candidates" \
        out/lena/rodas/sensing/run.log out/lena/rodas/history/run.log > "$native/comparison.json"
    cmp "$native/comparison.json" "$driver/observations.json"
)
```

The helper checks the pinned revisions, tracked sources and debug configuration, including sidelink, assertions, logs and tests. A clean checkout alone cannot establish which sources produced a library. Rebuild NR after any changes to its inputs or toolchain and keep the native tree stable throughout validation.

The helper checks the compiler and build settings, source and header contents, native libraries and saved programs. It serializes builds in the same directory and stages new files before replacing the previous programs. Use separate directories for simultaneous validations to keep their logs separate. Run both suites and the comparison each time, regenerating the RODAS logs whenever their scenario changes.

[lena-pool]: https://gitlab.com/cttc-lena/nr/-/blob/d69b728da75e9be36a2f25f9e141106fef78ecf6/model/sidelink/nr-sl-comm-resource-pool.cc#L513
[lena-sensing]: https://gitlab.com/cttc-lena/nr/-/blob/d69b728da75e9be36a2f25f9e141106fef78ecf6/test/sidelink/nr-sl-sensing-test.cc
[lena-verification]: https://gitlab.com/cttc-lena/nr/-/blob/d69b728da75e9be36a2f25f9e141106fef78ecf6/test/sidelink/nr-sl-sensing-verification-test.cc
