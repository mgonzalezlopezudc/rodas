# Standalone 5G radio examples

These configurations use one NR UE, two gNBs, a 5G core and a remote server. Both send 100-byte CBR UDP packets in each direction every 20 ms, starting at 1 s and stopping at 5 s. The **Stationary** UE remains at (250, 500) m, 50 m from the first gNB. In **Handover**, it travels east at 25 m/s from that same point toward the second gNB at (400, 550) m. Both configurations enable handover with shadowing and fading disabled. There is one 2 GHz carrier with 50 resource blocks, and the two gNBs are connected by an X2 link. The straight-line mobility is an INET model, not a road or traffic simulation.

From this directory, after [building the optional modules](../../README.md#build-the-optional-modules), run both configurations.

```sh
rodas --release --simu5g -u Cmdenv -c Stationary -r 0
rodas --release --simu5g -u Cmdenv -c Handover -r 0
```

OMNeT++ writes scalar and vector results under `results/`. Compare `cbrGeneratedBytes` at each sender with `cbrReceivedBytes` at the opposite receiver, and inspect `cbrFrameDelay` and `cbrRcvdPkt` vectors for timing and sequence gaps. The uplink sender is `ue[0].app[1]` and its receiver is `server.app[1]`; the downlink sender is `server.app[0]` and its receiver is `ue[0].app[0]`. Packet arrival time and sequence numbers help distinguish a temporary interruption from a persistent failure. The receiver's `cbrFrameLoss` compares its received count with the sender's configured frame count carried in each received packet; compare the actual sender and receiver records as well. Allow for packets still in flight at the end of a run when interpreting sent/received totals.

Read the servingCell vector of ue[0].cellularNic.rrc.nrConnectionControl to locate a completed handover. Geometry alone does not establish that a handover occurred, and one run is not a statistical performance estimate. Radio parameters and the deterministic trajectory are demonstration choices, not a calibrated deployment; use multiple seeds, load levels and justified channel assumptions for performance studies.

## Provenance

The network comes directly from Simu5G v1.9.0's `simulations/nr/networks/MultiCell_Standalone.ned`. `ipv4.xml` adapts `simulations/nr/standalone_multicell/demo.xml` to include nested MEC interfaces, and the carrier, X2 and CBR configuration follows that example. Simu5G is distributed under LGPL; see its `LICENSE.md` and `license.pdf` for the upstream terms and notices.
