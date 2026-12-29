# Sharing the air

Open [index.html](index.html) directly in a browser. The replay uses the checked-in [data.js](data.js) without network requests. Start at message 178 and compare subchannel 2 in slot 1353 with the sender’s later repeat in slot 1372. Choose a cell, then a message below the grid to see the overlapping transmission from its own observer’s perspective.

## Rebuild the recorded trace

From the repository root, prepare the [optional integration](../../../../integrations/simu5g/README.md) with extended INET and follow the [fleet protocol](../../../../integrations/simu5g/examples/fleet/README.md). Run the matched experiment with the four default paths.

```sh
python3 integrations/simu5g/examples/fleet/campaign.py --roads urban --sizes 100 --periods 4 --seeds 1
```

Supply the printed output directory in place of `RUN` below.

```sh
python3 showcases/wireless/cellular/fleet/export.py RUN/urban-100-1
```

The exporter verifies the hashes of the two source CSVs and four event logs against `trial.json`. It checks shared offers, observer IDs, PC5 outcomes and the slot clock before including the trial metadata, all mobility samples, 400 offers, relay events and transmission attempts. Exporting the same recorded inputs reproduces the same JavaScript. A new simulation creates different run identifiers.

The street view assumes the generated four-arm junction at (1250 m, 1250 m) and the campaign’s vehicle numbering. It rotates the selected approach and magnifies lateral lane spacing. The full view preserves along-road distances and exaggerates lane spacing for readability. Both views interpolate measured positions for display, while the [PC5 model](../../../../integrations/simu5g/sidelink/fleet.md) holds a position for each 100 ms mobility interval. The arc, background, traffic markings, trees and buildings are illustrative. No radio propagation or driving behavior is calculated in the browser.

PC5 attempt times and the first observer arrival on each route use the same simulation clock across separate runs. Selecting an arrival, including a future arrival, seeks to that event. A missing receipt seeks to the end of the run. The PC5 grid labels slot ends and shows recorded traffic on both sides of the cursor. An overlapping transmission can survive interference. First-stage control, second-stage control, data decoding and half-duplex failures are distinct observations. A successful repeat alone does not establish how a receiver would perform without combining.
