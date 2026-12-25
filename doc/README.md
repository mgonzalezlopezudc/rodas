# RODAS documentation

From the repository root, use Python 3.13 or newer with a virtual environment.

```bash
python3 -m venv doc/_build/venv
source doc/_build/venv/bin/activate
python -m pip install -r doc/requirements.txt
python doc/build.py
python -m http.server --directory doc/_build/html 8000
```

Open [the local manual](http://localhost:8000/). The build treats Sphinx warnings as errors.
It stages the guides and showcases in a temporary directory to preserve their relative paths.
The original INET branch provides two additional Ethernet chapters.

The showcase figures are stored alongside the documentation. The
[FlexRay plots](https://github.com/mgonzalezlopezudc/media/tree/3406e74bd6b9725e051fa090049eef1940708cd2/showcases/flexray)
and [ITS-G5 figures](https://github.com/mgonzalezlopezudc/media/tree/67843ae8e5cdcd0fd52c0f4fd5a0307916a67e8b/showcases/wireless/itsg5/doc)
come from the original INET simulations.

GitHub Pages serves the root of the `gh-pages` branch. Publish the contents of
`doc/_build/html/`, including `.nojekyll`, after checking the build.

## Preview the NED layouts

The NED reference shows optional components together and prints full vector
expressions. For these diagrams, the build spaces out inherited INET components
in a temporary copy. The IDE and Qtenv use the original INET files.

Run the following from the repository root with an X display available.
Adjust the OMNeT++ and INET paths for your installation. Open
`doc/_build/preview/rodas/doc/neddoc/index.html` to inspect the diagrams.

```bash
source ~/omnetpp-6.5.0/setenv
doc/_build/venv/bin/python - <<'PYTHON'
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from doc.build import stage_inet_reference

with TemporaryDirectory() as work:
    reference = Path(work) / "inet"
    stage_inet_reference(Path.home() / "workspace/inet-4.8.0", reference)
    subprocess.run(["opp_neddoc", "--raster-images", "--no-automatic-hyperlinks",
                    "-r", reference, "-l", "inet=https://inet.omnetpp.org/docs/4.8/api/types",
                    "-o", Path.cwd() / "doc/_build/preview", Path.cwd()], check=True)
PYTHON
```

If OMNeT++ 6.5.0 reports `SWTException: Invalid thread access` while starting
`opp_neddoc`, prefix the Python command with `OMNETPP_DISABLE_DEADLOCK_DETECTION=1`.
This prevents the IDE's background deadlock detector from opening the display
before the NED generator starts.
