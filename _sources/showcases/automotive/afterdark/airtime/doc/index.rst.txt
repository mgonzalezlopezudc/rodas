The sixth warning
=================

The front car sends a warning every 100 ms. The rear car receives
the first five. At **710 ms** the front car makes a fresh choice
about where to transmit. The rear car never hears another warning
in this run.

Select warnings **5** and **6** in turn. Each column is a one-millisecond
slot and each row is a frequency channel. Look for two cars in the same
cell. Then try **Prefer frequency B** and repeat the comparison.

.. image:: airtime.webp
   :class: no-scaled-link night-art
   :alt: The blue rear car follows two other cars down a winding coastal road.

.. raw:: html

   <template id="night-data">

.. csv-table::
   :file: airtime.csv
   :header-rows: 1

.. raw:: html

   </template>

.. include:: ../../controls.inc

.. raw:: html
   :file: replay.html

How the front car loses track
-----------------------------

The cars use **sidelink**, a direct link between vehicles. The
``SidelinkPool`` module offers eight resources per warning. Each
resource pairs a time slot with a frequency. The first slot offers
0 and 1, the second offers 2 and 3, and so on. The sender starts
at its preferred resource, skips reservations it has heard, and keeps
its choice for five transmissions.

1. **Before the first warning**, the middle car transmits on resource
   0 at 111 ms. The front car hears it and expects it to use the same
   resource again at 211 ms.
2. **For warnings 1 to 5**, the front car skips resource 0 and takes
   resource 1. The rear car hears the front car on frequency B while
   the middle car uses A. But a transmitting car cannot listen, even on
   the other frequency. The front car misses every new announcement.
3. **For warning 6**, the last prediction has expired. The front car
   starts its search at 0 again and chooses it. Both cars transmit
   on A from 711 to 712 ms. At 712 ms the pool records an overlap.
   Both keep using that cell for the rest of the front car's warnings.

The sender had been getting through while losing the information it
needed for its next decision. Does moving to another time slot explain
all ten successes in the next run? Compare the two middle rows below.

.. list-table:: What the rear car accepted
   :header-rows: 1

   * - Setting
     - First five
     - Last five
     - Time from release to acceptance
   * - Visible rival
     - 5
     - 0
     - 2 ms for the first five
   * - Prefer frequency B
     - 5
     - 5
     - 2 ms
   * - Prefer slot 2
     - 5
     - 5
     - 3 ms
   * - Hidden rival
     - 0
     - 0
     - No reception
   * - Rear transmits
     - 0
     - 0
     - No reception

**Prefer frequency B** starts the search at 1. The front car still
cannot hear the middle car while transmitting. This time its first
choice remains free. **Prefer slot 2** starts at 2. The cars can
hear each other again, at the cost of one extra millisecond per
warning. Both changes work for this particular rival.

.. figure:: slot-end.png
   :figclass: night-trace slot-end
   :alt: The Qtenv event log shows two packets entering SidelinkPool at 710 ms and a slot ending at 712 ms.

   In Qtenv, events 166 and 167 bring both packets to the pool.
   Event 168 ends the slot at 712 ms. The log shows when the packets
   arrived. The pool's ``overlap`` vector identifies the collision.
   Select the trace for the full window.

Two ways to hear nothing
------------------------

With **Hidden rival**, the front car misses even the first announcement.
Both senders use resource 0 throughout. With **Rear transmits**, the rear
car itself sends on B while the front car uses A. The receiver cannot
listen during its own transmission, a constraint called *half duplex*.
There are ten losses and **zero** same-cell overlaps. Counting deliveries
alone would hide the difference.

Run the radio experiment
------------------------

Use the :doc:`extended release build <../../index>` and run from the
RODAS root. The five configurations each run for 1.3 s.

.. code-block:: bash

   python3 showcases/automotive/afterdark/record.py airtime
   (cd showcases/automotive/afterdark/airtime && rodas --release -u Qtenv -c Visible -r 0)

Open :download:`the 50 warning records <airtime.csv>`. Warning 6 has
action identifier ``10/5`` because station 10 starts counting at zero.
Compare ``resource``, ``otherResource`` and ``outcome`` at the pool with
``denmReceived`` at the rear car's ``DenmService``. The latter records
the accepted Decentralized Environmental Notification Message (DENM).

The `sidelink example <https://github.com/mgonzalezlopezudc/rodas/tree/main/examples/automotive/sidelink>`__
uses an experimental grid with a fixed range limit. The warnings here
go straight through the pool. The model omits fading, signal capture
and physical channel coding. These counts describe the selection rules
in this grid. They cannot predict delivery rates on a deployed network.

Return to :doc:`RODAS after dark <../../index>` or trace a warning
through :doc:`the ITS-G5 radio stack </showcases/wireless/itsg5/doc/denm>`.
