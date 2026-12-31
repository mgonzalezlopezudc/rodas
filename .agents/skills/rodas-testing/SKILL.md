---
name: rodas-testing
description: Select, run or diagnose RODAS smoke checks, native .test fixtures and Python checks. Use for runner options, CI coverage, protocol verdicts and observation windows.
---

# Run RODAS checks

Work in Bash at the repository root. In the test shell, run `mkdir -p out && export TMPDIR="$PWD/out"` so tools such as `tests/smoke` create temporary result directories there.

For a test or claim change, follow the [project review rules](../../../AGENTS.md#rodas-test-reviews) and [review workflow](../../../tests/quality/README.md#review-a-change). A passing run cannot establish the independence of a review. For a black-box assignment, stay within the supplied evidence even when investigating a failure.

## Choose the smallest useful check

Python-only changes can use `make check-python` without simulator setup. For native runs, use [rodas-build](../rodas-build/SKILL.md) first. Match the framework and build mode across the simulator, INET, RODAS and probes. Set `mode=debug` or `mode=release` explicitly. The direct fixture runner defaults to debug while the top-level Makefile defaults to release. Protocol fixtures also need `make -C "$INET_ROOT/tests/protocol/lib" -j4 MODE="$mode"` if that library is missing or stale.

| Question | Command |
| --- | --- |
| Does one fixture pass all its selected runs? | `MODE="$mode" tests/run-test tests/protocol/lin/LinUnconditional.test` |
| Which fixtures does a branch change affect? | `tests/run-changed --base origin/main --list` then, on extended INET, `MODE="$mode" tests/run-changed --base origin/main --jobs 4` |
| Do the five stock CI fixtures pass? | `make check-focused MODE="$mode" JOBS=2` |
| Do the scenarios deliver the expected results? | `MODE="$mode" tests/smoke --jobs 2` |

Omit `--base origin/main` for local edits since HEAD. Inspect the preview before launching. Unrecognized files, including untracked artifacts, can select the entire suite. Use the checkout's `out/` for scratch files and generated runs, and `audit/` for local review material. Follow the [report publication rules](../../../AGENTS.md#publishing-test-reports) for finished evidence.

For a cross-family change, use the [extended CI selection](../../../.github/workflows/verification.yml) with the prepared extended INET tree. Stock smoke expects the profile 2 diagnostic, while extended smoke expects delivery. `make check` builds the core and runs Python, feature and smoke checks, leaving native fixtures separate.

## Interpret the verdict

For [native fixtures](../../../tests/README.md#native-fixtures), check the effective `%extraargs`, run headers and each run's expected marker or diagnostic. A `--runs` subset still has to satisfy the fixture's output expectations. Parallel workers can finish after the first failure. Use `--jobs 2 --keep-going` after `tests/run-test` to continue scheduling the rest.

For timed protocol checks, verify exactly one expected named PASS per selected run and check for conflicting verdicts. A [RodasProtocolTester window](../../../tests/README.md#completing-an-observation-window) starts when its guard is reached. Receiving one frame by 2 ms leaves a possible duplicate before 3 ms, so observe through the deadline.

In release mode OMNeT++ removes `ASSERT` expressions. Trace runtime matcher predicates such as `assertEvent` and `assertValue` through the permitted helpers to the verdict. Use `omnetpp-fixture-review` for assertion mechanics and `rodas-standards` when the expected result depends on a specification.
