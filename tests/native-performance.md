# Native fixture performance

## Measurement plan

[Worker study](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51569397632) uses the 194 fixtures from `0d22bc3` on a separate Ubuntu runner for each extended INET mode. The experiment branch keeps the workflow and driver used for the measurements. Each job warms the compiler cache, profiles two passes, then rotates 2, 4 and 8 workers through three rounds. Each round ends with a two-worker pass excluding the INET examples, showcases and tutorials from NED loading. This last trial always runs last, so ordering can affect small differences.

Compare median wall time against two workers, checking CPU time, cache misses and memory cost. Require at least 10% improvement in both modes for a common worker change. Each trial checks the tracked paths, successful exits, zero skips and the same per-fixture verified run counts. CPU time includes the sampler. Summed process resident memory sampled every 250 ms counts shared pages repeatedly and can miss brief peaks.

## Keeping fixtures independent

On the study revision, 109 fixtures use `Define_ProtocolTestProgram()` to register a default program. Two fixtures also expose `::RecoveryObserver`. Loading all probes together would change registration and failure isolation. Keep one process per fixture, reuse the compiled INET protocol test library and cached probe objects, and continue to run a fixture's selected configurations together.

## Reproduction

Build extended INET, its protocol test library and RODAS as described in the [test instructions](README.md). On a dedicated Linux machine with ccache, run `MODE=release python3 tests/benchmark-workers.py out/release-trials` from the repository root. Repeat with a debug build and a new directory. Each invocation runs 15 full passes and records the logs, profiles and trial measurements. Avoid concurrent compiler activity because the miss counter covers the whole compiler cache.
