34. What does correctness mean?
================================

.. figure:: figures/landscapes/correctness.webp
   :alt: An engineer checks a receiver connected to a car. Three indicator
         lamps show activity at different observation points.
   :align: center
   :width: 100%

The rear car's radio has received a warning. A gateway sends two frames
on the Controller Area Network (CAN). At the next computer you see just
one packet delivered to the application. Has the simulation lost a frame?

Start by writing down exactly where you looked. A controller can recognize
a valid frame on the wire, acknowledge it and decide that the application
has no use for its contents. The acceptance filter makes that last decision.
Recall :doc:`the controller path </developers-guide/ch-can>`. A measurement
on one side of the filter leaves you guessing about the other.

Separate the questions
----------------------

Imagine putting a probe on each side of the receiver's medium access
control (MAC) layer. A third probe listens on the bus. You now have three
quite different questions to ask of the same experiment.

* **Implementation.** Does this filter pass the identifiers selected by
  its mask? Calculate the expected set by hand. Compare the incoming
  identifiers with every upward delivery.
* **Protocol.** Should the receiver still acknowledge a valid frame whose
  identifier fails the filter? Find the rule for this receiver's role,
  then ask which port contributed the acknowledgment (ACK).
* **Fidelity.** Can this model predict whether a particular vehicle will
  start braking in time? Even an exact match at both probes leaves the
  gateway's workload, the actuator and the traffic model to investigate.

For a small, repeatable experiment, replace the gateway with a sender
called ``ecuA``. Keep a single receiving electronic control unit, ``ecuB``.
Send one four-byte frame at 1 ms and another at 3 ms on a 500 kbit/s bus.
These are the inputs of a dedicated CAN test. It has no radio or brakes.

.. container:: message-path

   Four observations for each offer

   #. **Sender** Offer ``0x205`` at 1 ms and ``0x305`` at 3 ms.
   #. **Bus** Which port acknowledges each frame?
   #. **Receiver MAC** Which identifiers arrive before filtering?
   #. **Host** Which identifiers pass the filter?

   Give each offer its own row in your notes. A single total at the host
   cannot tell you where the other frame disappeared.

Before looking at the test, predict what you could infer if the sender
reported two successes. You would know that both transmissions completed.
You would still need evidence of which identifiers reached the host.

Try three conclusions
---------------------

Classify the following statements. Which observation would you request
first in each case?

1. The filter delivered only the selected identifier.
2. The receiver met the acknowledgment requirement for a rejected frame.
3. The extra onboard delay increased the car's stopping distance.

**Worked answer.** For the first, match the delivered tag to an offer and
check the total count. For the second, establish the applicable requirement
and observe an ACK from the receiving port for that frame. For the third,
compare matched trajectories to a defined stopping condition, as in
:doc:`/research-guide/ch-distance`. A 100 ms difference between the first
lower speed samples alone cannot settle the third question. Even measured
simulation distances need independent validation before applying them to a
physical vehicle.

Take the second question to :doc:`ch-requirements`. Write a prediction
that would expose a receiver that mistakenly uses its filter to suppress
ACKs.
