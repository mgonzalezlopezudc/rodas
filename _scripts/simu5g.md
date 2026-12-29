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
