# CI turnaround on hosted Ubuntu runners

In the package pilot, setup took 39 s in each mode on the first run and 27 s
on the repeat with a cached Ubuntu snapshot. The whole workflow took eight
seconds longer on the repeat. The smoke checks ran more slowly.

Cache the weekly Ubuntu downloads so a cache hit saves a trip to the mirror.
Keep the existing fixture order and simulation settings. Runner performance
varied enough to obscure small differences in total CI time. The [runner
instructions](README.md) explain where to find the timing artifacts and how to
try other schedules.

## Workflow wall time

Use the GitHub CLI from this checkout to compare successful first attempts of the same suite. Group runs with the same framework cache state. For example, these extended runs used the same workflow revision.

```sh
_scripts/ci-turnaround 51770565283 51770692236 51770806816
```

The script fetches up to four run records concurrently and prints them in argument order. Across eight local invocations covering five stock or five extended runs each, median time fell from 6.34 s to 2.53 s. The order of the serial and concurrent trials was reversed for the two suites. Output was byte-identical for each set of run IDs. This improves the time to inspect completed runs. It has no effect on the hosted workflow.

When comparing several subsets, fetch the runs once and reuse the same snapshots. Choose a new file under `out/` for each collection.

```sh
mkdir -p out
_scripts/ci-turnaround --save out/extended.json 51770565283 51770692236 51770806816
_scripts/ci-turnaround --offline out/extended.json 51770806816 51770565283
```

Offline mode reads only the named file. It rejects missing IDs and applies the same first-attempt and success checks. A later rerun on GitHub will not appear in the snapshot. Omit both options to fetch current results.

GitHub reports whole seconds. **Start** measures the delay from workflow
creation to the job starting. **Checkout** covers separate source steps.
**Setup** counts the time spent installing packages, fetching sources and
restoring caches during installation. It counts overlapping work once.

Read **Restores** separately. It adds up all cache restore steps, including
those already counted in setup. **Checks** covers feature migration, smoke and
native fixtures.

Total measures elapsed time from workflow creation to its final update. Runner seconds sum the job durations, including work running in parallel. Use this sum to compare resource use. It excludes queue time and billing rounding.

With several runs, the report shows medians and ranges. The workflow row separates time to the last successful check, the wait for the reporting runner and the reporting job itself. The Python job includes the reporting script from the checked-out commit in the replay artifact. That removes a checkout from the reporting job while keeping the comparison dependent on all successful checks.

### Scheduling smoke and native checks

Use two smoke workers alongside two focused fixture workers on stock INET. Give the extended suite all four workers for each stage in turn. Measure the stock pair from the first launch to the last exit. Adding the two times in the performance report would count their overlap twice. Individual fixture times can rise when workers share the CPU.

The [stock traces](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51856881513) showed two idle slots while the queue waited for an earlier FlexRay run. In the first debug pass, two scenarios finished at 1.7 s and the next launches waited until 2.0 s. Profile 2 ran alone for another 0.66 s. Bash 5.1 and later can report which child finished first. The revised queue uses that slot and includes profile 2. Its stock run still requires the missing NGV diagnostic and a failure status.

The [first stock comparison](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51857529084) and [reverse order](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51857667804) ran each setting twice on each runner. The table gives mean wall seconds for smoke and the five fixtures together. The middle column isolates the queue change with four smoke workers. The last column also overlaps the stages within the same four-worker limit.

| Stock runner | Previous | Revised queue | Revised queue and overlap |
| --- | ---: | ---: | ---: |
| First debug | 7.22 | 6.84 | 6.07 |
| Second debug | 10.30 | 9.49 | 8.95 |
| First release | 4.36 | 3.98 | 3.35 |
| Second release | 4.57 | 4.14 | 3.44 |

The [extended overlap trial](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51857241975) reserved one worker for smoke and three for native fixtures. The 197 fixtures kept running long after smoke finished. Combined time rose from 50.33 to 55.04 s in debug and from 32.80 to 36.52 s in release. This comparison used the previous smoke queue.

### Simulation checkout

The simulation jobs initially check out only `_scripts/`, which contains
the package installer and framework setup scripts. While those scripts run,
Git fetches the rest of the simulation inputs. The workflow waits for Git
before hashing the compiler inputs. A failed checkout stops the job.

A [two-runner comparison](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51979497054)
timed each checkout twice per runner, reversing the order on the second
runner. The median initial checkout fell from 3.29 s to 0.74 s. Expanding
the checkout took another 2.99 s at the median. This moves work into the
installation window. The saving depends on how much of that window is
available. Git index flags and hashes of the checked-out files matched in
all eight trials.

Keep sparse checkout. In [six paired checkouts](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51857121055), three runners fetched the full tree first and three fetched the sparse tree first. Git reported 22.11 MiB of packed objects for sparse checkout and 45.46 MiB for full checkout. The index and simulation inputs matched on all six runners. Sparse checkout finished first on five runners, with median step times of 1.68 versus 1.83 s. The slowest sparse checkout took 5.09 s. The [earlier stall](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51854066178) did not recur, so this sample cannot tell whether a full checkout would prevent it.

### Loading network definitions in extended fixtures

The [startup profile](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51856884663) recorded 46.32 s in debug and 44.12 s in release between process launch and the first simulation loop, summed across 197 fixtures. The measured loops took 23.48 and 12.18 s respectively. These times overlap across workers. The expected DENM error has no completed loop measurement.

With `--wired-ned`, 142 wired, module and unit fixtures and 12 SUMO fixtures can skip unused mobility and queueing packages. A local empty network loaded 195 INET source NED files with the revised exclusions, down from 303. CAN still needs the queue package, which imports filters. The other 43 fixtures keep their broader network definitions. Every fixture still starts a separate simulator.

The [first comparison](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51857525785) and [reverse order](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51857664955) ran each setting twice on each runner. Values are mean native wall seconds. The final column also started the `opp_test` Python interpreter without site initialization. That extra change slowed one release pair, so keep the standard interpreter.

| Extended runner | Previous | Fewer NED files | Fewer NED files and Python `-S` |
| --- | ---: | ---: | ---: |
| First debug | 30.53 | 28.96 | 28.59 |
| Second debug | 40.74 | 40.52 | 40.20 |
| First release | 30.41 | 30.08 | 30.61 |
| Second release | 29.33 | 28.89 | 27.94 |

Loading fewer files saved 0.23–1.57 s per native pass in these pairs. The revised four-worker smoke queue saved another 0.27–0.50 s per extended pass. Each native pass had 197 successful fixtures, the same 272 checked verdicts, zero skips and 196 compiler hits in 196 calls.

### End-to-end scheduling comparison

Five pairs of first attempts per suite alternated dispatch order against `471f7ce`. The [stock candidate](https://github.com/mgonzalezlopezudc/rodas/commit/cd17a6063e4629ed89b455b217bc1d5724d423e7) changed the smoke queue and shared workers. The [extended candidate](https://github.com/mgonzalezlopezudc/rodas/commit/a4c7f3401afc7fd4105a655e90ce9e80fd8ba9e4) also reduced network loading. The checks columns measure the step containing feature migration, smoke and native fixtures. Verified includes the Python job, setup and builds. Times are medians in seconds except for the workflow range.

| Suite | Revision | Debug checks | Release checks | Verified | Workflow | Range | Runner seconds |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Stock | Previous | 13 | 6 | 69 | 82 | 73–97 | 125 |
| Stock | Revised | 10 | 5 | 69 | 93 | 84–98 | 127 |
| Extended | Previous | 42 | 34 | 101 | 112 | 100–119 | 178 |
| Extended | Revised | 33 | 30 | 92 | 108 | 89–126 | 171 |

Both workflow medians missed their targets of 80 s for stock and 105 s for extended. Extended verification finished 9 s earlier at the median and its workflow finished 4 s earlier. Stock verification stayed at 69 s and its workflow took 11 s longer. The median stock wait for reporting rose from 6 to 7 s and the reporting job from 5 to 9 s. These components vary independently and their medians need not sum to the workflow median.

Keep the scheduling changes for the repeatable savings within each runner. The different hosts and overlapping workflow ranges leave the end-to-end effect uncertain. The Ubuntu installation and reporting configuration stayed the same throughout.

All 40 simulation jobs used cached packages, OMNeT++ and INET. The extended candidate changed the compiler archive key because it edited `tests/run-extended`. The fallback archive supplied every object. Stock recorded 152 hits in 152 calls per job and extended recorded 336 in 336. The fixture selections and verdicts matched the reference in both modes, with no skips. All 20 replays produced the same output digest.

Recalculate the rows in table order.

```sh
_scripts/ci-turnaround 51857809301 51857880674 51857928584 51858003489 51858051054
_scripts/ci-turnaround 51857821766 51857869687 51857940851 51857991163 51858062668
_scripts/ci-turnaround 51858083518 51858157152 51858206189 51858280530 51858333102
_scripts/ci-turnaround 51858096454 51858145100 51858219009 51858267773 51858344777
```

### Warm reference runs

At `9358fa8`, five first attempts per suite used the cached packages, simulator and INET libraries. Each mode recorded all eight native compiler calls as hits in stock and all 196 in extended. The table gives medians and the range of complete workflow times. The final reporting job and its queue time explain why the workflow ends after verification.

| Suite | Verified s | Workflow s | Workflow range s | Runner seconds |
| --- | ---: | ---: | ---: | ---: |
| Stock | 78 | 91 | 74–101 | 128 |
| Extended | 100 | 117 | 99–130 | 184 |

Recalculate each row separately.

```sh
_scripts/ci-turnaround 51841760717 51841795341 51841848936 51841898609 51841953187
_scripts/ci-turnaround 51841759595 51841800001 51841853040 51841902796 51841958127
```

These ranges describe ten runs on shared runners. Use the [performance summary](README.md#reading-the-performance-summary) to check for repeated changes under comparable conditions before investigating an individual run.

### Recovering stalled framework fetches

The hosted simulation jobs fetch the pinned OMNeT++ and INET commits in parallel while Ubuntu installs packages. In the 12 workflows at `4366c99` (two initial runs and five warm pairs), 47 of 48 source fetches reported their revisions within 4.8 s of the setup step starting. In the [remaining stock run](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51837545516), INET reported after 1.6 s and OMNeT++ after 326.5 s. The workflow took 378 s. This identifies the slow operation but does not establish why the transfer stalled.

`_scripts/ci-fetch` allows 15 s for the first fetch, about three times the longest of the other observations. On a timeout or Git failure, it retries the same commits once in a fresh directory with a 60 s allowance. Each attempt allows up to five additional seconds to stop an unresponsive process. A failed retry fails setup. The temporary directories keep a stale Git lock or incomplete pack out of the next attempt.

These limits apply to the simulation source fetches. The separate Actions checkouts of RODAS and the INET build scripts, package installation, local preparation and the time Git takes to populate the working tree are outside those limits.

In the [stock](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51841492777) and [extended](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51841496124) trials, both debug jobs deliberately delayed each first fetch and left a Git lock in its temporary directory. The four retries took 2–5 s each. The release jobs ran without injected delays. Extended release also reached the first OMNeT++ deadline and fetched the same commit in 3 s on retry. Both workflows passed. The trials demonstrate recovery from an isolated stall. They cannot establish how long the interrupted transfer would have taken to finish or guarantee availability during an outage.

### Overlapping setup and cache restoration

Start the RODAS compiler cache restore as soon as the source trees, image and build mode are known. ccache checks each compiler invocation before reuse. When the weekly Ubuntu snapshot includes a valid environment fingerprint, also download OMNeT++ and INET while Ubuntu installs the packages. A file lock lets CI wait for installation across the restore steps. A missing exit status fails the job.

After installation, compute the fingerprint again from the workspace path, toolchain and installed package versions. If it differs, recreate both source trees from their Git indices to remove all downloaded files and retain the staged INET changes. Then restore using the installed versions. Without a usable fingerprint, CI goes directly to this later restore. In either case a cache miss builds the missing framework.

A [paired download trial](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51836195957) restored the same extended debug simulator, INET and compiler archives twice per runner. Running all three transfers concurrently took 8.82 s versus 14.78 s on the runner that started with serial transfers. Reversing the order on another runner gave 7.29 s versus 8.76 s. This excluded a separate checkout of the cache action and used its internal JavaScript entry point. Production keeps the supported restore steps. Overlapping transfers with package installation avoids that extra checkout.

In the [archive trial](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51836321200), extended debug restored the compiler archive in 6 s with 15 s still to wait for installation. All 336 compiler calls hit. Evicting entries unused for an hour took 0.28 s and reduced the local cache from 740 MB to 171 MB. Recompressing at level 6 took another 3.24 s to reach 151 MB. Keep the default compression and trim only when saving a successful job's RODAS snapshot. The hour is a retention window, so recently used entries from another revision may remain.

The [first compact save](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51836621161) produced 171 MB in debug and 31 MB in release, down from 729 and 129 MB. On [fresh runners](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51836881368), each mode restored the smaller archive and hit all 336 compiler calls, including 196 native calls. This measures reuse of unchanged inputs. A change to a shared header can still require recompilation.

### Framework restores during installation

The median workflow times at `1ea66b3` exceeded the targets of 80 s for stock and 105 s for extended. Each row gives the median and workflow range in seconds for five warm first attempts. The earlier series used `f933dd8`. Verification ends when the last check finishes. Workflow time includes the dependent performance report.

| Suite | Restore timing | Verification | Workflow | Workflow range | Runner seconds |
| --- | --- | ---: | ---: | ---: | ---: |
| Stock | After installation | 62 | 77 | 73–84 | 125 |
| Stock | During installation | 71 | 86 | 74–96 | 129 |
| Extended | After installation | 97 | 111 | 97–134 | 177 |
| Extended | During installation | 101 | 115 | 107–133 | 182 |

The downloads finished before the package wait ended in all 20 new simulation jobs. In extended debug, the median interval from querying installed versions to starting the RODAS build fell from 7.62 to 0.95 s. Measuring from the start of package installation instead gives 27.93 and 27.15 s. For stock debug this longer interval rose from 27.96 to 29.43 s. These intervals use the first log timestamp in each step. The shorter wait after installation alone overstates the benefit.

The two series ran on different hosts and successive Ubuntu snapshots. For example, extended native debug time rose from 31.34 to 38.30 s while release fell from 36.41 to 30.96 s. Both series recorded 4,880 compiler hits in 4,880 calls and identical replay output. In each mode, stock passed five fixtures with nine run checks and extended passed 197 fixtures with 272 run checks. No fixture was skipped.

Keep the overlap for its setup benefit. A [separate comparison](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51851427763) interleaved five extended debug jobs per strategy using the same Ubuntu snapshot and the same framework and compiler archives. From installation start to verified frameworks, the median fell from 32.63 s with sequential restores to 28.45 s with overlapping restores. Overlap finished sooner in three of five rounds. Each job ran on a separate host and stopped before the RODAS build. The result supports a shorter setup phase, while the full runs above show no overall speedup.

Reproduce the workflow rows in table order.

```sh
_scripts/ci-turnaround 51848275479 51848327873 51848379816 51848431913 51848491103
_scripts/ci-turnaround 51850939019 51850994414 51851049259 51851102241 51851155752
_scripts/ci-turnaround 51848279901 51848333460 51848384805 51848437607 51848496604
_scripts/ci-turnaround 51850944441 51850999960 51851053991 51851107427 51851162380
```

The [fallback trial](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51850536005) supplied a wrong fingerprint in debug and an empty one in release. Debug removed injected files from both trees, restored a modified Makefile and kept the staged INET tree unchanged. Both jobs restored the matching binaries after installation and passed the full suite. The first [stock](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51850839430) and [extended](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51850840119) runs populated a new package snapshot and are excluded from the warm comparison.

### Debug archive size

Keep the full INET debug library in the cache. The [compression trial](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51850576155) measured the 925,549,008-byte extended debug shared library alone. The real 274 MiB cache entry also includes generated headers and the protocol test library. These figures use decimal MB and exclude network transfer.

| File supplied to Zstandard level 3 | File MB | Archive MB | Conversion s | Archive s |
| --- | ---: | ---: | ---: | ---: |
| Original | 925.5 | 284.0 | 0 | 1.66 |
| Debug sections compressed with Zstandard | 378.2 | 282.3 | 3.95 | 0.30 |
| Debug sections compressed with zlib | 466.0 | 370.0 | 26.35 | 0.37 |

Compressing the debug sections with Zstandard saved only 1.7 MB in the archive. Compressing the original library directly at levels 8 and 12 with a 128 MiB window produced 253.4 and 242.7 MB files in 7.02 and 16.28 s. Both unpacked to byte-identical copies of the original library. Using these levels would require a separate packaging step and unpacking the library on each hit. All five warm extended debug restores finished at least 3.7 s before the package wait ended at `1ea66b3`.

A separate [debug information check](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51851317873) compared all nine debug sections after a Zstandard round trip. Every byte matched. GNU `addr2line` resolved `inet::Packet::trimFront()` to `Packet.cc` line 293 in both versions. Ubuntu GDB 17.1 failed an internal `get_section_for_ref` assertion on the original and compressed libraries, including with worker threads disabled. The following check isolates the failure.

### Reading INET debug information with GDB

Use LLDB for an existing LLDB-oriented build. On a local extended INET library, LLDB 21.1.8 resolved both the class and the source line without recompiling.

```sh
lldb --no-lldbinit --batch \
    -o "target create --no-dependents $INET_ROOT/src/libINET_dbg.so" \
    -o 'image lookup -v -n inet::Packet::trimFront' \
    -o 'image lookup -t inet::Packet'
```

[OMNeT++ 6.5](https://github.com/omnetpp/omnetpp/blob/ccd51e11a4abcb2052cdccfb9e3ae8e02c6a389f/configure.in#L498-L505) selects `-glldb` when available. With this setting, [Clang can encode the object pointer as a parameter index](https://llvm.googlesource.com/llvm-project/%2B/711f6a8603717a6dc7e6202c614433ea2f9c0967). GDB 17.1 expected a reference and failed an internal assertion. The [hosted reproducer](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51853634673) triggered it with one class template and a global variable, without linking INET.

For a separate GDB build, append `-ggdb` to `CFLAGS_EXTRA` when rebuilding the affected debug objects and precompiled headers. This puts the option after `-glldb`. With Clang 21.1.8, GDB then displayed `inet::Packet` and located `trimFront()` at line 293 in `Packet.cc`. The two packet objects had identical `.text` sections. Verbose GDB diagnostics still reported other symbol warnings. The trial covered a single INET translation unit and left the CI build flags unchanged.

### Runner variation and reporting cost

Five warm runs per suite at `4d89314` gave median workflow times of 84 s for stock and 129 s for extended. The corresponding summed job times were 129 and 203 runner seconds. Compare runs with the same compiler hit rate and CPU model when attributing a change to the simulation. The [Xeon 6975P-C run](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51830439994) took 29.13 s for extended native debug checks and transferred the compiler archive at 79.8 MiB/s. The [EPYC 7763 run](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51830598280) took 48.47 s for the same checks despite transferring the same archive at 210.8 MiB/s. Both had 196 native compiler hits and zero misses. The cache action reports throughput separately from lookup and extraction. These observations cannot isolate CPU speed from other host load.

Keep the dependent reporting job. The median wait to start it was 6 s for stock and 7 s for extended. Having the Python job wait for both simulation jobs would have left its runner idle for a median of 48 and 93 s respectively, assuming the same job timings. It would also require coordinating failures and cancellations before updating performance history. The current dependency enforces that all checks succeed first.

### Time spent producing the performance report

Keep the reporting job on `ubuntu-26.04`. In five comparisons, both runners read the same verification artifacts and wrote byte-identical performance JSON. The `ubuntu-slim` job finished sooner in two comparisons. Its shorter queue time was partly offset by a longer job.

| Runner | Median wait | Median job | Median time after checks |
| --- | ---: | ---: | ---: |
| `ubuntu-26.04` | 6 s | 6 s | 13 s |
| `ubuntu-slim` | 2 s | 10 s | 12 s |

Each column is a separate median. The last measures the interval from the last successful check to report completion. The [first pair](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51853375054) restored the performance history and skipped saving it. The [stock control](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51853791984), [stock variant](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51853799889), [extended control](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51853838427) and [extended variant](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51853845959) saved separate experimental cache entries for each runner.

In the ten warm production runs at `1ea66b3`, the interval from starting the Python comparison to starting the artifact upload had a median of 0.13 s. Changing the comparison code alone would save little of the reporting delay.

### Ubuntu package profile

The [package profile](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51853291717) and [follow-up](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51853479066) timestamped APT output on fresh runners after restoring the same weekly snapshot. Each installed 150 new packages and upgraded eight. Across four ordinary installations the median was 22.85 s, including 15.19 s from the first unpack message to the first trigger. That interval includes configuration work. Output buffering limits the precision of the boundaries.

The manual page index was already disabled. The interval after the `man-db` trigger included other work, such as notifications after installation. Excluding manuals, documentation and translations took 20.16 and 28.86 s. Disabling APT binary cache generation and clearing all post-invocation hooks together took 17.66 and 19.10 s. Clearing the entire list would also suppress any future runner hooks, so the full workflow trial kept them enabled.

### Interleaved package comparison

Keep the existing package installation. The trial compared the default with `Dir::Cache::pkgcache=` and `Dir::Cache::srcpkgcache=`, which suppress writing the two APT binary caches. These settings preserved the weekly package archive and the package list. Both variants used the same compiler and framework caches for each suite and mode.

The [trial](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51853791984) used commit `9a4a587` and reversed dispatch order on alternating rounds. Each row gives the median of five warm first attempts on fresh runners, in seconds. The first round also ran the reporting comparison above. The standard report column ends when the ordinary reporting job finishes. The workflow column includes any remaining time for the second report and GitHub's final update.

| Suite | APT binary caches | Verified | Through standard report | Workflow |
| --- | --- | ---: | ---: | ---: |
| Stock | Default | 61 | 81 | 82 |
| Stock | Disabled | 69 | 83 | 84 |
| Extended | Default | 96 | 113 | 113 |
| Extended | Disabled | 96 | 114 | 114 |

Across the 20 simulation jobs per strategy, median time from installation start through the package wait changed from 26.55 to 26.46 s. Neither suite improved its median workflow time. Both missed the targets of 80 s for stock and 105 s for extended.

All 40 simulation jobs passed their smoke checks. Each mode passed 5 stock fixtures with 9 run checks or 197 extended fixtures with 272 run checks, with zero skips. Each strategy hit all 4,880 compiler calls. Replay hashes, phase inputs and per-fixture run counts agreed with the respective runs at `bec8acb`.

Results include a [137-second stock run](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51854066178) with binary caches disabled. Its debug checkout spent 68 s between starting `git checkout` and reporting the first file, before package installation began. Host variation and delays outside the measured change limit the conclusions from small timing differences.

### Installing packages on disposable runners

The [package trial](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51829828930) timed three installations per variant from the same cached Ubuntu snapshot. Each job installed 150 new packages. The measurements exclude the source checkouts and snapshot download.

| Installation | Median | Range | Upgraded packages |
| --- | ---: | ---: | ---: |
| Original | 28.1 s | 27.1–33.4 s | 8 |
| Skip pre-rename disk sync and service restart scan | 21.4 s | 19.3–26.0 s | 8 |
| Also skip upgrades | 24.5 s | 22.7–36.6 s | 0 |

Keep upgrades. The middle variant preserved the dependency versions used in the framework cache key. The last variant changed them. The jobs used different processors, so the median difference includes runner variation. Both changes in the middle row were measured together.

Only GitHub-hosted runners use the middle variant. A crash during unpacking can leave files incomplete, but a failed job discards its machine. Long-lived hosts keep the normal disk synchronization and service restart checks.

### Choosing a package list

Keep the full INET build dependencies. A [comparison of five fresh runners per list](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51844538660) installed from the same cached snapshot after download. Each job upgraded eight packages.

| List | Newly installed | Median s | Range s |
| --- | ---: | ---: | ---: |
| Full | 150 | 21.99 | 19.92–23.37 |
| Reduced | 130 | 19.56 | 17.64–24.82 |

The reduced list omitted GDB, Doxygen, Graphviz, Bison, Flex and Python venv and replaced FFmpeg development packages with runtime libraries. Both [stock](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51844220848) and [extended](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51844216612) passed with previously built OMNeT++ and INET libraries. The trial selected those known archives explicitly. It did not exercise rebuilding the frameworks from that list.

The 2.43 s median difference is small relative to the variation between runners. The full list supplies build tools on a library cache miss and lets one installed package set identify the framework binaries. A separate warm path would need to decide which archives to restore before all those package versions were known.

### Cache and fetch failures

In a [stock recovery trial](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51844088026), debug truncated the local copy of the ccache package to 1 KiB and release removed it. Both offline installs failed. Both jobs recovered from the mirror, built OMNeT++ and RODAS, and passed smoke and five focused fixtures. All 152 compiler calls measured from the start of each RODAS build were misses. INET was restored. The trial covers these two incomplete downloads and leaves the shared snapshot intact.

A [second trial](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51844821394) repeated the package faults and requested a compiler key that could only match by prefix. Both verification artifacts and the combined report recorded `fallback` for both caches. Setup took 59 s in debug and 30 s in release. All eight native compiler calls hit in each mode. A prefix match describes how the archive was located. Individual object reuse still depends on ccache.

The extended profiling run also recovered from an unplanned INET fetch timeout in release. The second fetch took 4 s. In a separate local check a Git stand-in left a lock and slept through both the 15 s and 60 s limits. The helper exited with status 124 and removed both temporary repositories without publishing a checkout.

### Compiler cache retention

Run `_scripts/ci-prune-probes` to preview older main-branch RODAS compiler snapshots. Review the keys and byte counts before running `_scripts/ci-prune-probes --apply`. The command groups RODAS compiler snapshots for the same mode, platform, simulator, INET tree and runner image. Changes to clock build rules or the archive format do not start a new retention group. These rules affect cleanup only. The restore keys still distinguish the build inputs. The command keeps the two newest snapshots and the most recently accessed one in each group. Framework, package and performance caches are outside its scope.

The first cleanup removed 19 superseded archives and brought repository cache use from 10.60 GB to 7.34 GB. This is a point-in-time measurement. The five-miss save threshold limits new copies but does not cap total storage. A fallback archive already supports incremental compilation through ccache. Each saved archive is still a full snapshot.

### Dependency image trial

Keep the weekly Ubuntu snapshot. The [image trial](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51770351045) built an Ubuntu 26.04 Docker image with the INET 4.8.0 package list, SUMO, SUMO tools, build-essential and zstd. The image job took 134 s. Three fresh runners downloaded the same 639 MB compressed artifact in 6, 7 and 51 s. Loading the image and starting a container to check Clang, ccache and SUMO brought those times to 23, 23 and 69 s.

The image could save installation time on a fast connection. Its slowest transfer alone exceeded the 20–41 s installation range in the two preceding stock and two extended runs. This trial measured artifact delivery and tool startup. It did not measure registry pulls, framework rebuilds or simulations inside Docker. There is insufficient evidence to switch the verification jobs to containers.

### Hosted measurements

The two preceding stock runs (51768504126 and 51768441537) took 99 and 98 s. The corresponding extended runs (51768503778 and 51768440442) took 150 and 139 s. With overlapping checkouts, the three extended runs above took 162, 124 and 122 s. The median fell from 144.5 to 124 s. Debug checkout plus installation fell from a median of 49 to 36 s. Runner start delays ranged from 7 to 35 s for these three debug jobs. These are small, unmatched samples.

Stock runs 51770564756 and 51770802511 took 115 and 112 s. A third stock run (51770688713) spent over three minutes on the initial repository checkout alone. To reduce the transfer, subsequent simulation jobs omit documentation, audits and plans. Python checks retain the full tree. Compare the time to the last check separately from reporting. For example, run 51770802511 finished its checks after 80 s and waited another 18 s for the reporting runner.

## Decisions and controls

The [paired study](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51579306283) starts from `d8aad15`. It keeps OMNeT++ 6.5.0, extended INET, four workers and the same NED exclusions as CI. One runner per mode profiles the 194 fixtures to predict their duration. Three pairs of subsequent unprofiled passes alternate which order goes first. Compare median wall time for longest-first dispatch against Git order. Keep automatic ordering only if it saves at least 5% in both modes. Each pass must preserve the tracked paths, exits, zero skips and per-fixture run counts.

On the same runners, compare three pairs of profiled passes of the canvas and CAN tests. Suppress unused recordings and canvas simulation logging while preserving the probe's final message. Keep the four canvas configurations, fake GUI, both CAN seeds, time limits, and all assertions. Require a repeatable reduction of at least 5% in the fixture's elapsed time without slowing the other mode. These short trials screen for useful changes on a given host. They cannot establish a fleet-wide speedup.

Measure setup from package cache lookup through SUMO installation. Compare mirror and cached runs on the same runner image, checking installed dependency versions through the framework cache keys. Cache misses must still build successfully. The one-minute stock and three-minute extended goals include queue and report overhead.

## Package setup pilot

The [first snapshot](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51579451073) cached both Ubuntu lists and archives. Both jobs spent 39 s from lookup through the save step. The [repeat](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51579634879) restored 206 MiB and spent 27 s in each mode. The jobs reused the existing simulator and INET libraries. Unpacking and configuring packages still took time. The repeat ran the smoke checks more slowly and total workflow time increased from 106 to 114 s. This prompted a second experiment installing SUMO, SUMO tools and the framework dependencies together to avoid duplicate package processing.

## Interpreting a slow run

The [original extended run](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51576054256) spent 139.22 s of wall time and 542.19 CPU seconds on native debug checks. The [controlled study](native-performance.md) had medians of 78.09 s and 305.69 CPU seconds at the same worker count. Both consumed about 3.9 CPU seconds per second of elapsed time. The difference therefore came with increased CPU time. Waiting for scarce workers alone would have reduced that ratio. The original run had two compiler cache misses across build and test. The original logs lack the CPU model and individual fixture durations, so they cannot isolate the cause.

The [repeat on the same commit](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51579909092) completed in 2 min 56 s. Debug used 78.85 wall seconds and 306.76 CPU seconds with three compiler misses. Release fell from 55.77 to 38.59 s with no misses in either run. Both framework caches hit throughout. Runner differences are plausible. The cache miss count and worker count do not explain the gap. Future summaries show the CPU model, and the extended verification artifacts include per-fixture elapsed times without the profiling wrapper.

## One package transaction

The [cold trial](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51580114736) and [warm trial](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51580291889) used the same workflow and runner image. Both restored OMNeT++ and INET. The warm jobs installed from the snapshot with downloads disabled. The debug installation logs showed the same packages and versions as the two-transaction pilot. The cold release job includes the time to save the snapshot.

| Package setup | Debug | Release | Whole workflow |
| --- | ---: | ---: | ---: |
| Cold | 46 s | 35 s | 134 s |
| Warm | 42 s | 25 s | 113 s |

Runner CPUs differed between trials. The snapshot eliminates the 177 MB mirror download on a hit but still transfers a compressed cache with package lists and archives. It also leaves package unpacking and configuration on the critical path. Keep one transaction for simplicity. These measurements do not show a consistent win over two transactions or establish a one-minute stock workflow.

## Dispatch order and fixture costs

Keep Git order for extended CI. All 12 timed full-suite passes completed the same 194 fixtures with zero skips, 264 verified runs apiece and no compiler misses. Longest-first scheduling was slightly slower in both modes. The slow canvas test is already among the first fixtures in Git order. The optional `--longest-first` flag is useful for testing other selections with a different mix of durations.

| Mode | Git order, wall s | Longest first, wall s | Median change |
| --- | --- | --- | ---: |
| Debug | 78.10, 78.41, 78.12 | 78.90, 78.58, 79.20 | +1.0% |
| Release | 56.26, 57.22, 56.20 | 56.68, 57.12, 55.69 | +0.7% |

Keep the original recording and logging settings in both fixtures. The table gives median elapsed seconds across three paired trials per mode with two workers. All four canvas runs and both CAN runs finished in each trial. The largest apparent improvement was about 2%, below the 5% threshold. For example, the debug canvas fixture spent about 17.7 of its 19.1 seconds in the simulation loops even with recording enabled. Removing more observations or shortening the simulation could change the test coverage.

| Fixture | Debug original | Debug reduced | Release original | Release reduced |
| --- | ---: | ---: | ---: | ---: |
| AutomotiveEventChainCanvasVisualizer_1 | 19.07 | 18.98 | 3.44 | 3.48 |
| Iso11898FaultInjection | 12.93 | 12.94 | 4.91 | 4.81 |

The [experiment driver](https://github.com/mgonzalezlopezudc/rodas/blob/ca7933a/tests/order-study.py) records the trial order and temporary fixture changes. Run it in a disposable checkout of that revision. The subsequent eleventh review expanded the suite to 196 fixtures. Its verification checks correctness on the newer sources separately from these comparisons.

## Where the extended fixtures spend time

In the [four-worker profile](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51844216612), each mode passed 197 fixtures with zero skips and 196 native compiler hits in 196 calls. The runner explicitly checked 272 run selections or protocol verdicts in each mode. The profiler counted 422 completed simulation loops, including fixtures without those additional checks.

| Mode | Native wall s | Sum of fixture times s | Probe builds s | Launch to first loop s | Completed loops s |
| --- | ---: | ---: | ---: | ---: | ---: |
| Debug | 35.95 | 136.21 | 24.19 | 45.40 | 21.93 |
| Release | 41.75 | 164.00 | 27.65 | 62.95 | 16.78 |

Only the first numeric column measures the whole suite on a clock. The other columns sum time across overlapping workers. The profiler measures startup once per fixture, ending at the first `Running simulation...` marker. It does not isolate initialization between successive runs, teardown or verdict checking. The expected error in `DenmEventSourceCoordinates` left its loop time unknown, so the loop sums cover 196 fixtures. Profiling adds a wrapper and the two jobs ran on different CPU models.

Launch time exceeded the measured loop time in both jobs. Combining fixtures into a single process would require a separate check that they cannot share state and that expected errors still terminate the right run. Keep process isolation and use [unprofiled timings](README.md#reading-the-performance-summary) for the trend.

## Runner variation on the same revision

Three extended runs of `aabf5fe` used identical native inputs, four workers and cached OMNeT++ and INET libraries. Each mode verified the same 272 runs across 197 fixtures with zero skips and 196 out of 196 native compiler hits. Times are native wall seconds.

| GitHub Actions run | Debug CPU | Debug s | Release CPU | Release s |
| --- | --- | ---: | --- | ---: |
| [First](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51707496258) | EPYC 9V74 | 66.85 | EPYC 9V74 | 36.07 |
| [Second](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51708336736) | EPYC 9V74 | 69.61 | EPYC 9V45 | 32.05 |
| [Third](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51709580411) | EPYC 7763 | 86.44 | EPYC 9V45 | 28.74 |

Even the two release jobs on EPYC 9V45 differed by 3.31 seconds. GitHub assigned the runners, so the results cannot isolate processor effects from other host differences. Use the CPU model to narrow historical comparisons and compare changes on one runner with the same compiler hit rate.

## Cold INET compilation

The [first clock build](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51704356644) restored OMNeT++ but missed both the extended debug INET library and its compiler cache. Building INET and the protocol test library took 907 seconds. A later cache inventory showed 41 RODAS compiler snapshots occupying 8.57 GB of 10.45 GB across 88 entries. Only one dependency compiler archive remained. The inventory cannot establish the cause of the earlier miss.

A fallback cache can already contain every object needed by a new source key. CI now skips saving the RODAS compiler archive when ccache reports zero local writes since the build started. If the counter is unavailable the previous save policy applies. The workflow retains existing caches.

On this particular double miss with OMNeT++ restored, extended debug now precompiles the common INET header once before starting parallel compilation. Clang requires consistent optimization and assertion macros, so the four optimized clock objects include the same header as text. The build bypasses ccache for this step and saves the finished libraries on main. A later revision cannot reuse individual objects from this build. When a dependency archive is available, the ordinary ccache path takes priority. A full rebuild including OMNeT++ still populates the dependency archive. The change leaves stock builds, release builds and fixture compilation alone.

For a local comparison without compiler cache hits, select 48 files with Python's `random.Random(23).sample` from the sorted list of 1,754 INET debug source paths. Compile the same set with four workers, including the header preparation time on each optimized pass. Three pairs using ordinary then precompiled, reversed order, then precompiled first again gave medians of 28.55 and 17.79 seconds, a 37.7% reduction. An earlier two-pair pilot under variable load showed a smaller 26.0% mean reduction. The sample excludes linking and cannot establish the gain for a complete cold build.

The [paired GitHub sample](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51710363005) selected 48 of 1,754 sorted object targets with the same seed. On one EPYC 7763, four workers compiled them in 46.66 and 44.71 seconds with ordinary headers, compared with 26.52 and 26.45 seconds including header preparation. The order was ordinary, precompiled, precompiled, ordinary. The mean fell by 42.0%. Both variants disabled ccache and started after message header generation.

The [complete extended debug build](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51708853182) took 972 seconds for INET and the protocol test library, including header preparation. Smoke checks passed and all 197 fixtures matched the 272 verified runs by fixture with zero skips. The build was 65 seconds longer than the earlier 907-second job. The two jobs ran on separate runners and the experimental workflow did not record its CPU model. Only the paired source samples isolate the compilation change. The 25% goal for a complete cold build remains unverified.

### Complete same-runner comparison

A [follow-up on one Xeon Platinum 8573C runner](https://github.com/mgonzalezlopezudc/rodas/actions/runs/51763365274) timed both builds at `bf48325`. The job restored OMNeT++ once, disabled ccache, then built extended debug INET and the protocol test library from two fresh copies of the same staged source tree at the same path. Both logs list the same 1,754 INET and 10 protocol test C++ files. The interval included feature setup, header generation, compilation and linking.

| Order | Header handling | Elapsed s |
| --- | --- | ---: |
| 1 | Precompile the common header | 705.78 |
| 2 | Compile headers with each source | 1,147.70 |

Precompilation saved 441.93 seconds (38.5%) and met the 25% reduction and 730-second targets on this runner. The comparison used one pair in a fixed order. The second build could reuse operating system file caches. Other runner models and loads may yield different absolute times. This comparison excludes building OMNeT++ and predates the subsequent INET linker change.
