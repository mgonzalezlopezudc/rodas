The sleeping lock
=================

You pull a car door handle. One lock has been listening all along.
The other takes **4 ms** to wake up. The sleeping lock confirms your
request **0.305 ms earlier**. How did it get ahead?

Move the startup delay from **4.30** to **4.35** and then **4.50 ms**.
The bars start when the body controller receives the request. The numbers
on the right are reply times on the simulation clock.

.. image:: doorknock.webp
   :class: no-scaled-link night-art
   :alt: A hand pulls a car door handle on a wet street at night.

.. raw:: html

   <template id="night-data">

.. csv-table::
   :file: doorknock.csv
   :header-rows: 1

.. raw:: html

   </template>

.. include:: ../../controls.inc

.. raw:: html
   :file: replay.html

The message that came too early
-------------------------------

The handle starts a wake pulse on the Local Interconnect Network (LIN)
at **15 ms**. LIN gives the door a scheduled turn to answer. At
**20.583333 ms**, ``LinDoorTrigger`` passes request number 42 to the body
controller. Both locks face the same rule from here. The controller's
``CanNmDemo`` application waits for a new network management frame
with identifier ``0x601`` on the Controller Area Network (CAN). That
frame tells it that the lock application is running.

One such frame from the awake lock finished at **20.448 ms**, just
before the request. When request 42 arrives, the body controller clears
its record of the lock's readiness. It waits until **25.448 ms** for the
next frame. In the other run, the first message from the newly awakened
lock arrives at **25.143 ms**. From there both exchanges take 0.500 ms.

.. list-table:: What the passive CAN monitor saw, in milliseconds
   :header-rows: 1

   * - Frame
     - Always awake
     - Selective wake, 4 ms
   * - Lock announces readiness, ``0x601``
     - 25.448
     - 25.143
   * - Body sends 42, ``0x500``
     - 25.698
     - 25.393
   * - Lock replies with 42, ``0x501``
     - 25.948
     - 25.643

Open the :download:`awake capture <awake.pcap>` and the
:download:`selective capture <selective.pcap>` in Wireshark. Display
seconds since the epoch to put both files on the simulation clock.
Find ``2a``, hexadecimal for 42, in the first data byte of the command
and reply. A CAN acknowledgement by itself cannot tell you which service
completed. Here the body application records the matching reply.

.. figure:: lock-queue.png
   :figclass: night-trace lock-queue
   :alt: At event 648 the lock queues the CAN reply with the first byte set to 42.

   In Qtenv, find event 648 in the log. At 25.393333 ms the lock
   queues its reply. The capture records its completion 250 µs later.
   Select the trace to open the full Qtenv window.

Why the delay moves in steps
-----------------------------

While the lock starts, the body tries to send a management frame.
The monitor only listens. A controller that becomes ready partway
through an attempt has to wait for another attempt to acknowledge it.

Look at the body's ``canRetransmissions`` vector. Retry 18 starts at
**24.951333 ms**. With selective wake, the 4.30 and 4.35 ms startups
finish 68 µs and 18 µs before it. Both locks catch the same attempt and
confirm at **25.899333 ms**.

At 4.50 ms the lock becomes ready 132 µs too late. Retry 19 starts at
**25.207333 ms**. That extra 256 µs moves confirmation to **26.155333 ms**,
after the awake lock. The slider visits measured settings only.

Switch to **Full**. The other controller now wakes too. Its readiness
changes, yet the timing and retry count match selective wake at all
eight settings. Full wake gives both sleeping controllers the same
startup delay. This comparison measures a service reply. It says
nothing about mechanical latch motion or battery consumption.

Run the door experiment
-----------------------

After :doc:`setting up the release build <../../index>`, run from the
RODAS root. The first command repeats the 17 runs. The second opens
one of them in the graphical simulator.

.. code-block:: bash

   python3 showcases/automotive/afterdark/record.py doorknock
   (cd showcases/automotive/afterdark/doorknock && rodas --release -u Qtenv -c Selective4 -r 0)

Compare :download:`the recorded timings <doorknock.csv>` with
``doorknock.csv`` in the printed directory. Each 100 ms run keeps its
own ``unlock.pcap``. The capture clock resolves microseconds. The
readiness and confirmation columns come from the simulation vectors.
The configuration extends the
`LIN and CAN door example <https://github.com/mgonzalezlopezudc/rodas/tree/main/examples/automotive/unlock>`__.

Next, :doc:`look past a delivery van <../../blindspot/doc/index>`.
What happens if a sensor goes quiet while a report is still on its way?
