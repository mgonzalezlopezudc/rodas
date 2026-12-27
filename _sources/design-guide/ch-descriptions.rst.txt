13. Describing vehicle networks
===============================

.. figure:: figures/landscapes/descriptions.webp
   :alt: An engineer compares a wiring plan with three color-coded controllers
         in a service van.
   :align: center
   :width: 100%

A signal definition explains how to recover a value. A schedule adds the
transmission opportunity and a publisher binds that opportunity to a node.
These are distinct questions when designing the rear car's warning path.

First ask who can publish a value. In a LIN Description File (LDF),
the publisher supplies the response to a scheduled header. In a Field
Bus Exchange Format (FIBEX) file, follow the output port to a **frame
triggering**, the record that assigns a frame to transmission times on
a channel. A CAN database (DBC) can tell you what the bytes mean even
when it cannot tell you when the bus will become free.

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

A LIN master sends a header, and the selected publisher supplies the
response. A poll consists of the header and its response. The schedule
controls when the master sends each header. In the example the Motion poll
repeats every 20 ms and State follows 8 ms later. A combined reading can
mix signals sampled at different times if values change between polls.

For FlexRay, the FIBEX importer uses a separate template for the cluster
timing when it reconstructs the transmit buffers. See the `import procedure
<https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/fibex/README.md>`_.

Predict and observe
-------------------

With a stock INET release build and ``source setenv``, run the `LIN
configurations <https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/lin/omnetpp.ini>`_
from ``examples/automotive/lin`` in separate directories.

.. code-block:: sh

   rodas --release -u Cmdenv -c Nominal -r 0 --result-dir=/tmp/lin-nominal
   rodas --release -u Cmdenv -c Missing -r 0 --result-dir=/tmp/lin-missing

Predict the monitor's valid frame count in a 41 ms run when the door stops
answering. The documented results are four in Nominal and two in Missing.
Five headers start in each case. The fifth begins at 40 ms and cannot finish
before the cutoff, so counting started headers would overstate completed
responses. The missing-response counter identifies two completed
failed polls. See the :doc:`LIN lesson </users-guide/ch-lin>` and the `full LIN example
<https://github.com/mgonzalezlopezudc/rodas/blob/main/examples/automotive/lin/README.md>`_.

The LDF importer accepts a bounded subset including unconditional frames
and unsigned scalar signals. It rejects diagnostic, sporadic and
event-triggered definitions. The LIN model itself supports additional
schedule behavior, so importer support and model support need separate
checks. The DBC codec rejects multiplexing. FIBEX import requires explicit
channel and ECU mappings and a compatible cluster template. A description
is an input to a model, not proof that every feature of its format is modeled.
Continue with :doc:`ch-gateways` to connect buses.
