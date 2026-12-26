#!/usr/bin/env bash
# SPDX-License-Identifier: LGPL-3.0-or-later
# Reproduce queue-ingress demand separately on each shared link.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p "$RODAS_ROOT/out"
base="$(mktemp -d "$RODAS_ROOT/out/diagnostic-load-XXXXXXXX")"
echo "$base"
for size in Short Long; do
    folder="$base/$size"
    mkdir "$folder"
    for config in "Record$size" ReplayEthernet ReplayCan; do
        rodas --release -u Cmdenv -f zonal.ini -c "$config" -r 0 --result-dir="$folder" >"$folder/$config.log"
        sed -n 's/^.*|DiagnosticLoad //p' "$folder/$config.log" >"$folder/$config.txt"
        if [[ $config == Record* ]]; then
            cp "$folder/$config.txt" "$folder/releases.txt"
        fi
    done
done
