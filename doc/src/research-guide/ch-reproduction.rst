27. Conducting a reproducible study
===================================

.. figure:: figures/landscapes/reproduction.webp
   :alt: A researcher compares two curves on a laptop beside sketches of the
         cars and two portable drives.
   :align: center
   :width: 100%

A table is reproducible only when its inputs and comparison can be recovered.
Keep the revision, dirty state, build, simulator versions, seeds, command and
raw outputs together. The campaign manifest records these details and input
hashes, but a dirty flag does not preserve the content of uncommitted edits.
Save a patch or commit the inputs as well.

A bounded comparison
--------------------

The `platform guide <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/platform/README.md#reproduce-the-experiments>`_
describes the 50-case benchmark and its prerequisites. Start with a Linux
release build, OMNeT++ 6.5.0, SUMO 1.25.0, Python 3.11 or newer and
Matplotlib. Stock INET 4.8.0 supports the architecture and phase studies.
The radio competition studies require the extended build. From the repository
root, prepare the environment and build, then use a fresh directory::

   source setenv
   make MODE=release -j4
   export RODAS_MODE=release
   cd examples/automotive/platform
   book_results=$(mktemp -d)

Keep this shell open. For a single onset run, stop at 1.2 s, after the
first speed change and before warning expiry::

   single_results=$(mktemp -d)
   rodas --release -u Cmdenv -c DomainLate -r 0 \
       --sim-time-limit=1.2s --result-dir="$single_results" \
       > "$single_results/log" 2>&1

In the edition check on revision ``11c27e61cadb`` with local documentation
edits, the extended INET build, OMNeT++ 6.5.0 and SUMO 1.25.0, this run
reached 1.2 s. The log shows the first rear speed request at 0.902146075 s
and the first lower 100 ms rear sample at 1.1 s. The seeds were OMNeT++
seed set 0 and SUMO seed 42. Check the samples in the log against the
898 ms row of :download:`phase.csv </experiments/platform/phase.csv>`.
A separate default 2 s Domain run stopped at 1.81 s in ``BrakeCanApp``
on warning expiry. This short run supports onset observations only. It
does not validate expiry or sustained braking.

For comparison, the full architecture benchmark uses run 0, OMNeT++
seed set 0 and SUMO seed 42. The expiry failure can interrupt it on this
revision. Skip to the phase sweep for a comparison confined to onset.
These are the reference commands for all 50 architecture cases::

   python3 check.py --jobs 4 --results "$book_results/architecture" \
       --plot "$book_results/architecture/timing.png" \
       --replay "$book_results/architecture/connected.html"
   python3 experiments.py compare architecture "$book_results/architecture"

When all cases finish, the comparison checks the derived summary byte for
byte against the tracked ``measurements.csv``. Inspect validation output
as well. Matching a derived table alone cannot establish that every raw
check ran. Repeating identical seeds checks reproducibility under the
recorded inputs. To measure how results vary across scenarios, draw new
scenarios.

A campaign and interruption
----------------------------

The phase sweep in :doc:`ch-phase` is optional and contains 1,800 layout
runs and 12 controls. Allow several GB. The full twelve-study release
comparison occupied about 9.5 GiB, with actual storage depending on recording
and filesystem. Start in a different fresh directory::

   python3 phase_sweep.py --jobs 4 --results "$book_results/phase"
   python3 experiments.py compare phase "$book_results/phase"

Keep the entire directory, including hidden files and original vector
indexes. If workers stop before completion, rerun the first command with
``--resume`` and the same inputs, build and seeds. The runner verifies
receipts and hashes, reuses complete batches and reruns missing or damaged
ones. It then validates the whole study. Use ``--reuse`` for analysis only.
Both modes can rewrite derived products. A change to a hashed input, even a
comment, can prevent resume. Start a new directory when inputs change.
Older phase campaigns have a special legacy import whose previous build
cannot be authenticated. The `campaign guide <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/platform/consolidation.md>`_
documents recovery and the reference reproduction in detail.

Worked recovery
~~~~~~~~~~~~~~~

On 27 December 2026 the extended release build at ``11c27e61cadb``
ran this sweep with three workers. We interrupted it after 45 seconds.
The manifest recorded four completed batches. From the same directory
we resumed with four workers, retaining those four batches and scheduling
the remaining 98. To reproduce the recovery after an interruption, use::

   python3 phase_sweep.py --jobs 4 --results "$book_results/phase" --resume
   python3 experiments.py compare phase "$book_results/phase"

The completed run verified 600 matched triplets (1,800 measurements)
and 12 controls. Both ``phase.csv`` and ``comparison.csv`` matched the
saved tables byte for byte. The number of batches completed before an
interruption depends on the machine. Check the two attempt records in
``manifest.json`` and add the reused and scheduled batches. The expected
total for this sweep is 102. The campaign stops at 1.15 s, before the
expiry problem in the longer example.

If comparison fails, preserve the evidence. First read the validation error
and compare manifest revision, dirty state, linked libraries, seeds and
input hashes. Check run completion and retain original ``.vci`` indexes,
including indexes for empty series. Then inspect the differing rows and
units. A difference may be a changed model, a partial run, or a measurement
error. For example, first establish whether the same episode and observation
window produced both rows. Only then trace a changed value to its source.
Do not silently replace the reference. Figures may also change with
rendering libraries even when tables agree.

Choose a research project
-------------------------

The `survey <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/research/README.md>`_,
reviewed on 19 December 2026, separates published literature, RODAS
measurements and proposed work. One open question asks whether a follower
can lose its speed target even if every generated packet arrives. First
predict the effect of suppressing generation on a lossless link. Then compare
a faster generator with selected packet losses giving the same received
update times. Log generation, transmission, receipt, expiry and target
withdrawal. The survey's 45 ms lapse is a prediction for stated settings,
not a measured change in vehicle motion. Test a finer traffic step and use
independent scenarios before generalizing.

A second project can vary clock alignment and noncommensurate traffic steps
in the phase study. A third can repeat the urgency comparison with independent
capability errors and a different road. State an outcome that would overturn
each prediction, reserve evaluation episodes and report unsuccessful policies.
To find the code responsible for a surprising result, continue to
:doc:`/developers-guide/ch-modeling`.
