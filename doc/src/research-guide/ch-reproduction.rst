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

Look for two events in the log. In the recorded run the rear car
requested a lower speed at 0.902146075 s. The first lower speed sample
appeared at 1.1 s. To check the result against
:download:`phase.csv </experiments/platform/phase.csv>`, select
``Domain``, ``step_ms = 100`` and ``event_ms = 898``. Subtract 898 ms
from both timestamps. The delays should be 4.146075 and 202 ms.

The run used revision ``11c27e61cadb`` with local documentation edits,
extended INET, OMNeT++ 6.5.0 and SUMO 1.25.0. The OMNeT++ seed set
was 0 and the SUMO seed was 42.

**What can the short run verify?** It covers the start of braking.
To check release, omit the time override and look for ``BrakeRelease``
before the 2 s limit. Keep the revision with the result. In an earlier
extended build at ``11c27e61cadb``, ``Domain`` stopped at 1.81 s with
a null component error in ``BrakeCanApp``. In the extended release
rerun at ``3710ac2e``, ``Domain`` released the request at 1.81 s
and ``DomainLate`` at 1.898 s. Both reached 2 s.

For the full architecture benchmark use run 0, OMNeT++ seed set 0 and
SUMO seed 42. To study only the onset of braking, skip to the phase sweep.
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
ones. It then validates the whole study.

Use ``--reuse`` for analysis only.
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
total for this sweep is 102. The campaign stops at 1.15 s, so the
comparison covers the start of braking and leaves release untested.

If a comparison fails, keep the original files and work in this order.

1. Read the validation error. Check that the runs finished and that
   the original ``.vci`` vector indexes are present, even for empty series.
2. Compare the manifests. Look for changes to revision, local edits,
   libraries, seeds and input hashes.
3. Match the first differing rows by episode, observation window and
   units. Trace the value back to its source before changing a reference.

Compare tables before images. Different versions of a plotting library
can draw the same data differently.

Choose a research project
-------------------------

Can a car lose its cruise-control target if every report arrives?
The `survey <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/research/README.md>`_
reviewed on 19 December 2026 proposes the following experiment.

Enable the optional feedback that slows position reporting on a busy
channel. At a sustained busy ratio of 85%, the minimum interval rises
to about 645 ms. The controller withdraws a target when the latest
reported position is 600 ms old. Even with immediate delivery, that
leaves about **645 − 600 = 45 ms** without a target. This is a prediction.
A 100 ms traffic step could hide the entire interval.

First impose that reporting interval on a lossless link. Then send
reports faster and drop selected packets to reproduce the same arrival
times. Log generation, transmission, receipt, expiry and target withdrawal.
Check the position timestamps and contents before attributing a difference
to loss. Use a finer traffic step to look for a change in motion.

A second project can vary clock alignment and noncommensurate traffic steps
in the phase study. A third can repeat the urgency comparison with independent
capability errors and a different road. State an outcome that would overturn
each prediction, reserve evaluation episodes and report unsuccessful policies.
To find the code responsible for a surprising result, continue to
:doc:`/developers-guide/ch-modeling`.
