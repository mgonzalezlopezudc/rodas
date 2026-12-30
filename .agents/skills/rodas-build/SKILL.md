---
name: rodas-build
description: Build or rebuild the RODAS C++ library and Simu5G adapters, choose between ccache and Clang precompiled headers, and diagnose slow or repeated compilation across worktrees.
---

# Build RODAS locally

Run from the RODAS root in Bash. Select the [stock or extended INET build](../../../README.md#build-on-linux) required by the scenario before sourcing `setenv`. Keep the compiler, framework installations and mode consistent with the intended run.

## Choose a build

For an existing build, keep its current settings unless the task calls for a change. Switching or dropping `RODAS_BUILD` changes the compiler flags and triggers a rebuild. If unsure, inspect the matching `out/*/src/.last-copts` for `-fdebug-prefix-map` (portable) or `-include-pch` (pch). Leave current objects in place for incremental builds.

For a new worktree with ccache enabled, prefer portable builds. Use the same option and cache directory in the worktree that populates the cache and in the ones that reuse it.

```bash
source setenv || exit 1
make -j4 MODE=release RODAS_BUILD=portable
```

Portable builds record project-relative debug paths. Start the debugger at the project root. If the local `audit/core-build-20261230/README.md` exists, its cache reuse section identifies a prewarmed extended release cache. Use it only when the framework selection matches and the paths still exist. Keep any cache overrides local to the build shell.

For a one-off cold Clang build, use `make -j4 MODE=release RODAS_BUILD=pch` after setup. It precompiles the common OMNeT++ headers and bypasses ccache for the core. For an ordinary build or to check for missing includes that precompilation could hide, omit `RODAS_BUILD`.

## Build and verify the requested target

- Append `simu5g` to the chosen make command for the core and adapters together. The simulator also needs a [matching Simu5G installation](../../../_scripts/simu5g.md#optional-local-build-reuse) at runtime.
- Keep the same mode and build option on `make check`, which also invokes the core build. Build the core first for `make check-focused` or `tests/run-changed`. Python-only checks use `make check-python` without compiling RODAS.
- Check that `rodas --release --print-library` points to an existing `src/libRODAS.so` for stock INET or `src/libRODAS_ext.so` for extended INET in this checkout. For debug runs, pair `MODE=debug` with `--debug` and expect the `_dbg` suffix.
- When measuring reuse, use a fresh `CCACHE_STATSLOG` for the build and read it with `ccache --show-log-stats` in the same environment. Distinguish an unchanged build with no compiler calls from a clean build with cache hits.
