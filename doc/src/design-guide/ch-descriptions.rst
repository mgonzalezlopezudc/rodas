13. Describing vehicle networks
===============================

.. figure:: figures/landscapes/descriptions.webp
   :alt: An engineer compares a wiring plan with three color-coded controllers
         in a service van.
   :align: center
   :width: 100%

The body controller now needs to display a speed and a temperature
together. In :doc:`ch-signals` they arrived in one CAN frame. Suppose
we read them from two LIN devices instead. How far apart could the
readings arrive?

Three questions help you read a network description. Which bits carry
the value? Which device publishes it? When can that device transmit?
A CAN database (DBC) describes the message but cannot predict competing
traffic. A LIN Description File (LDF) can also give us the polling
schedule. For FlexRay, a Field Bus Exchange Format (FIBEX) file links a
controller's output port to a **frame triggering**, the record that
assigns transmission opportunities on a channel.

.. list-table:: What each example describes
   :header-rows: 1

   * - Format and source
     - Value and publisher
     - Opportunity
   * - `DBC <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/signals/vehicle.dbc>`_
     - CAN message ID and signal bit layout, scale and offset
     - Application release and CAN arbitration determine transmission
   * - `LDF <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/signals/body.ldf>`_
     - LIN frames assign signals and a publisher
     - A named schedule supplies ordered polling slots
   * - `FIBEX <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/fibex/passive.fibex.xml>`_
     - An ECU output port references a frame triggering and frame
     - Channel, slot, base cycle and repetition identify opportunities

Open the ``Display`` schedule in the LDF. A delay there measures
the time from the start of one header to the start of the next.
The door publishes speed in ``Motion``. The mirror publishes temperature
in ``State``. These roles make the example easy to trace.

.. container:: message-path display-poll

   A 20 ms cycle in the Display schedule

   #. **0 ms** The master polls the door for Motion.
   #. **8 ms** It polls the mirror for State.
   #. **20 ms** The next Motion poll starts.

   The header starts are 8 ms apart. The second slot lasts 12 ms.
   To find the age of either reading you also need to know when its
   publisher sampled the value.

For FlexRay, the FIBEX importer uses a separate template for the cluster
timing when it reconstructs the transmit buffers. See the `import procedure
<https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/fibex/README.md>`_.

Predict and observe
-------------------

Now switch to the two publishers in :doc:`the LIN lesson
</users-guide/ch-lin>`. The ``Nominal`` and ``Missing`` runs both use
**two equal 10 ms slots**. They do not load the ``Display`` schedule.
Mark door headers at 0, 20 and 40 ms and mirror headers at 10 and 30 ms.
How many valid frames can the monitor receive before the run ends at
41 ms? Predict the count again with a silent door.

With a stock INET release build and ``source setenv``, run the `LIN
configurations <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/lin/omnetpp.ini>`_
from ``examples/automotive/lin`` in separate directories.

.. code-block:: sh

   rodas --release -u Cmdenv -c Nominal -r 0 --result-dir=/tmp/lin-nominal
   rodas --release -u Cmdenv -c Missing -r 0 --result-dir=/tmp/lin-missing

**Check the count.** The last door header starts at 40 ms. The
header alone takes about 1.77 ms, so even a working door cannot reply
before the cutoff. In ``Nominal`` four replies complete. In ``Missing``
only the two mirror replies complete. The master has time to record
two missing door responses. See the `full LIN example
<https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/lin/README.md>`_ for the counters.

The LDF importer accepts a bounded subset including unconditional frames
and unsigned scalar signals. It rejects diagnostic, sporadic and
event-triggered definitions. The LIN model itself supports additional
schedule behavior, so importer support and model support need separate
checks. The DBC codec rejects multiplexing. FIBEX import requires explicit
channel and ECU mappings and a compatible cluster template. A description
is an input to a model, not proof that every feature of its format is modeled.
Continue with :doc:`ch-gateways` to connect buses.
