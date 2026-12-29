# RODAS documentation

If you’re editing a chapter, use the [manual
preview](#previewing-changes). For a site you can publish, build the
manual, the OMNeT++ module and message reference (NED and MSG), and the
C++ reference together.

Run the commands from the repository root. You need Python 3.13 or
newer, the INET checkout you use with RODAS and OMNeT++ with its IDE,
which supplies `opp_neddoc`. Install Doxygen and Graphviz and make an X
display available to the NED generator. This example uses INET 4.8.0.

```bash
source ~/omnetpp-6.5.0/setenv
export OPP_NEDDOC="$(command -v opp_neddoc)"
python3 -m venv doc/_build/venv
source doc/_build/venv/bin/activate
python -m pip install -r doc/requirements.txt
INET_ROOT="$HOME/workspace/inet-4.8.0" make docs
python -m http.server --directory doc/_build/html 8000
```

Open [the local manual](http://localhost:8000/). The left navigation links to
`ned/` and `cpp/`. The build reads the project's `.nedfolders` (including
examples and showcases), resolves framework types against `INET_ROOT`, and
links them to the INET 4.8 API reference. C++ documentation covers
`src/rodas`. The NED and message reference covers the message types, so
Doxygen skips the C++ files generated from them. Doxygen warnings, when present, are
saved in `doc/_build/cpp-warnings.log`.

The NED reference shows optional components together and prints full vector
expressions. For these diagrams, the build spaces out inherited INET components
in a temporary copy. The IDE and Qtenv use the original INET files.

If OMNeT++ 6.5.0 reports `SWTException: Invalid thread access` while starting
`opp_neddoc`, prefix the `make docs` command with
`OMNETPP_DISABLE_DEADLOCK_DETECTION=1`. This prevents the IDE's background
deadlock detector from opening the display before the NED generator starts.

## Previewing changes

For repeated chapter edits, activate the documentation environment and
run `python doc/build.py --preview` after each edit. Open
`doc/_build/preview/html/index.html`. The first run builds the manual.
Later runs let Sphinx reuse unchanged pages and figures. The preview
has no API references and leaves `doc/_build/html` untouched.

When only the contents of the existing RODAS stylesheets or scripts in
`doc/_static/` change, run `make preview-assets` and hard-refresh the
preview in your browser. This copies the CSS and JavaScript into the
existing preview. It leaves the HTML and its asset version strings
unchanged. Run the normal preview build for other edits.

Use the preview for local edits only. Sphinx updates it in place, so a
failed build can leave partial output. After changing shared navigation,
templates or configuration, remove `doc/_build/preview` for a fresh preview.
Run one preview build at a time in each checkout.

For a clean manual build, run `python doc/build.py --manual-only`. This
replaces `doc/_build/html` with just the manual. Run `make docs` again
to restore the API references before publishing.

The full build looks for `opp_neddoc` on `PATH` unless you set `OPP_NEDDOC`.
It treats Sphinx warnings as errors and checks that both API indexes were
generated. The guides and showcases build in a temporary directory, so
a failed build leaves the previous output intact. The links to the 10BASE-T1S
and TSN chapters point to source files on the original INET branch.

## Where to make changes

* Edit the [user](src/users-guide/) and [developer](src/developers-guide/)
  chapters in `doc/src/`. Edit the [installation](../README.md) and
  [compatibility](../COMPATIBILITY.md) pages at the repository root.
* Each [showcase](../showcases/) keeps its configuration, instructions
  and figures together. Run the configurations specified on its page before
  regenerating figures. Use a clean results directory so that a previous
  run cannot contribute samples to a new plot.
* The [automotive examples](../examples/automotive/) include experiments
  with gateway routing, connected braking and traffic control. The
  [design notes](project/design/) explain how the modules implement these
  behaviors. The [FlexRay measurements](project/evidence/model/flexray/results.md)
  give timing definitions and the commands for exporting the data.
* For the API reference, edit the comments on NED, MSG and C++ declarations
  in [the source tree](../src/rodas/). The build replaces the generated HTML.

## Earlier versions

The [migration notes](src/migration-guide/development/) and
[release fragments](whatsnew/) describe changes made while the automotive
models were part of INET. In particular, feature profiles and changes
to framework classes depend on the checkout. See the
[compatibility table](../COMPATIBILITY.md) for standalone RODAS.

The original [FlexRay plots](https://github.com/mgonzalezlopezudc/media/tree/3406e74bd6b9725e051fa090049eef1940708cd2/showcases/flexray)
and [ITS-G5 figures](https://github.com/mgonzalezlopezudc/media/tree/67843ae8e5cdcd0fd52c0f4fd5a0307916a67e8b/showcases/wireless/itsg5/doc)
remain available for comparison. The showcase pages describe the runs
and measurement windows used for their results.

## Publishing

GitHub Pages serves the root of the `gh-pages` branch. After a full build,
prepare a copy in a new directory. The script keeps the public page URLs
and puts the API diagrams, stylesheets and scripts under `_static/`.

```bash
preview=$(mktemp -d)
python3 doc/stage_pages.py "$preview/site"
python3 -m http.server --directory "$preview/site" 8000
```

Check the manual, a NED diagram and a C++ search result at
[localhost](http://localhost:8000/). Publish the contents of
`$preview/site`, including `.nojekyll` and `.buildinfo`, to `gh-pages`.

## Maintain the book

Use `doc/index.rst` for reading order. Give each chapter or lab one place
in the contents. Add cross-links in `doc/src/reference/topics.rst` and at
the point where the reader needs another explanation. Keep existing page
names and section anchors. Reuse the example's plot and table through
`/experiments/<directory>/` in the staged manual. Update the staging list
in `doc/build.py` when adding another source directory.

For every generated image, save the **full detailed text prompt exactly as
submitted** beside the image in the source tree. Commit them together.
Pair `name.webp` with `name.prompt.txt`. For multi-pass work keep every
prompt in order, including edits, with each pass's input and output names.
A shared file beside several variants must map each filename to its full
prompt history, as in [the coastal illustrations](src/rodas-coast-prompts.md).
Check these pairs before accepting a new or replacement image. A caption
or a reconstructed prompt cannot recover a missing original.

For simulation plots and screenshots keep the data, plotting commands
or capture procedure with the owning example. Link that source from
the relevant lesson so readers can reproduce the figure.
