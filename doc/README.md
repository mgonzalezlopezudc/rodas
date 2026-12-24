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
