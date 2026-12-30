# Preparing Simu5G

`prepare-simu5g DESTINATION stock|extended` fetches the commit for Simu5G
v1.9.0 (`524f22705028bb638ad1d5ccb3069b735354a4a8`) into a new directory.
It refuses to overwrite an existing destination and removes incomplete
checkouts after a failure. The `stock` variant applies the repository's INET
4.8 compatibility patch. The `extended` variant leaves the source unchanged for RODAS's
extended INET 4.7 base. Select the variant that matches `INET_ROOT`. The
script does not infer or validate the INET checkout.

For example, after preparing OMNeT++ and INET and sourcing RODAS `setenv`, run the following commands.

```sh
_scripts/prepare-simu5g ../Simu5G stock
export SIMU5G_ROOT="$(realpath ../Simu5G)"
make -C "$SIMU5G_ROOT" MODE=release -j4
make simu5g MODE=release -j4
python3 tests/misc/cellular/check.py --mode release
```

Use a separate Simu5G directory for each INET checkout, and build Simu5G,
INET and the RODAS adapter in the same mode. The patch removes a dependency
that upstream describes as demonstrative and that closes an initialization
cycle with stock INET 4.8. The same change is proposed in
[Simu5G PR 362](https://github.com/Unipisa/Simu5G/pull/362). See [the integration guide](../integrations/simu5g/README.md)
for the scenarios and their modeling limits.

## Optional local build reuse

When several RODAS worktrees share the same built OMNeT++ and INET trees,
they can also share a Simu5G build. Use a private cache on a Debian-based
system with Python 3.11 or later. Run the following in Bash from the
RODAS root after setting any framework overrides.

```bash
source setenv || exit 1
variant=stock
if [[ $("$INET_ROOT/bin/inet_version") == 4.7.0 ]]; then variant=extended; fi
SIMU5G_ROOT=$(_scripts/build-simu5g "$HOME/.cache/rodas-simu5g" "$variant" release --jobs 4) || exit 1
export SIMU5G_ROOT
make simu5g MODE=release -j4
```

The helper prints the selected directory on stdout and progress on stderr.
On a miss it uses the same pinned source and stock patch as the fresh build
above. Keep the build mode consistent across projects. Requests for the same
variant and mode wait for each other, while different variants or modes may
build concurrently.

The helper checks the framework paths, INET sources and selected library,
OMNeT++ headers, build settings and selected libraries, preparation scripts,
patch, build tools, selected environment variables and Debian package versions.
It repeats these checks before publishing a build. On a hit it compares the
retained tree with its recorded contents, including the library and generated
headers. A changed entry stays in place while the helper builds a replacement
at a new path. Treat returned trees as read-only and delete unused entries
only when their consumers have finished.

The helper restricts the build environment to reduce misses between shells.
Use a fresh build for custom toolchains, flags that refer to external inputs
or locally edited system headers and libraries. Package versions alone cannot
identify these changes. Only use a cache you control, since the simulation
will execute its binaries.
