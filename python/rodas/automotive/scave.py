# SPDX-License-Identifier: LGPL-3.0-or-later
"""Reuse CSV-R exports while keeping all observations subject to the caller's checks."""

from contextlib import contextmanager
import json
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

from .campaign import digest


class Exporter:
    """Identify the installed OMNeT++ tools once per analysis invocation."""

    def __init__(self):
        executable = shutil.which("opp_scavetool")
        if not executable:
            raise FileNotFoundError("opp_scavetool is required to verify result exports")
        self.tool = Path(executable).resolve()
        lib = self.tool.parents[1] / "lib"
        binaries = [self.tool, *lib.glob("liboppscave*.so"), *lib.glob("liboppcommon*.so")]
        self.build = {str(path): digest(path) for path in binaries}

    def inputs(self, files, query):
        sources = []
        for path in files:
            sources.append([path.name, digest(path)])
            if path.suffix == ".vec":
                # Scavetool uses the vector timestamp to decide whether to rebuild its index.
                index = path.with_suffix(".vci")
                sources.append([index.name, path.stat().st_mtime_ns, digest(index) if index.exists() else None])
        return dict(format="CSV-R", query=query, sources=sources, build=self.build)

    @contextmanager
    def open(self, output, files, query):
        """Publish a new receipt only after the caller has parsed the exported CSV."""
        receipt = output.with_suffix(".csv.json")
        key = self.inputs(files, query)
        if output.is_file() and receipt.is_file():
            try:
                saved = json.loads(receipt.read_bytes())
            except ValueError:
                saved = None
            if saved == dict(inputs=key, sha256=digest(output)):
                with output.open() as stream:
                    yield stream
                return

        with TemporaryDirectory(dir=output.parent) as directory:
            csv = Path(directory) / output.name
            subprocess.run([self.tool, "export", "-F", "CSV-R", "-f", query, "-o", csv, *files], check=True)
            with csv.open() as stream:
                yield stream
            # A missing or stale index can be regenerated during export. In that case
            # do not bind the CSV to the original input set.
            if self.inputs(files, query) == key:
                proof = Path(directory) / receipt.name
                proof.write_text(json.dumps(dict(inputs=key, sha256=digest(csv)), sort_keys=True))
                csv.replace(output)
                proof.replace(receipt)
            else:
                csv.replace(output)
                receipt.unlink(missing_ok=True)
