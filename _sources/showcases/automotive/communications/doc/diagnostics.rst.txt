Why did the tester get an acknowledgement but no data?
=======================================================

A technician plugs a tester into the car and asks for its 17-byte
vehicle identifier. The tester speaks Diagnostics over IP (DoIP)
over Ethernet. The electronic control unit (ECU) holding the answer
speaks CAN. The gateway between them can acknowledge the request as
soon as it accepts the work.

The phase 5 comparison runs with :doc:`stock INET </README>` in release
mode. Use the :doc:`lab setup <index>` to find the frame capture and
the diagnostic tester's log.

Now follow the return path in phase 5. The response is too long for
one Classical CAN frame. After the first six bytes, the ECU waits
for a Flow Control frame from the gateway's adapter. That permission
is the point at which our two runs diverge.

.. figure:: media/read.svg
   :width: 100%
   :alt: A gateway acknowledges the vehicle identifier read. The ECU sends six bytes, waits for Flow Control, then sends two more frames to complete the record.

   Logical exchanges in ``Routed``. Ethernet and CAN activity can
   overlap. The CAN adapter belongs to the gateway in this diagram.
   ``LostFlowControl`` interrupts the transfer at the red arrow.

Compare two captures
--------------------

Open the :download:`successful read <media/Routed.pcapng>` and
:download:`missing Flow Control <media/LostFlowControl.pcapng>`
side by side. These are tester Ethernet captures. Use frame numbers
to compare the same stages.

#. Frames 6 and 7 activate routing over TCP. Frame 8 requests data
   identifier ``F190`` with Unified Diagnostic Services (UDS).
#. Frame 9 acknowledges the diagnostic message in both captures.
   The tester records this after 14.82 µs.
#. In ``Routed``, frame 10 returns ``62 f1 90`` followed by the
   17-byte identifier ``RODAS000000000001``. The complete response
   takes 2.18234 ms from submission. In ``LostFlowControl``, frame 10
   starts closing TCP after the tester's 70 ms wait.

.. admonition:: Exercise · Who is waiting for whom?

   Stop the capture after frame 9. Could you pick the failing run?
   Then locate the first timeout in the ``LostFlowControl-0`` log.
   Which endpoint was expecting a data frame?

   **Read the two timers.** Both captures look successful through
   the acknowledgement. The ECU times out at 36.50315 ms waiting
   for permission to continue. The adapter times out at 41.74115 ms
   waiting for the next data frame. Each side is waiting for the
   other. The experiment makes the ECU ignore the grant while the
   adapter still sees confirmation.

When CAN priority helps
-----------------------

Move a brake command by just 100 µs while the diagnostic response
is in progress. At 11.300 ms the brake wins the next arbitration.
At 11.400 ms the diagnostic frame is already on the wire and the
brake must wait. Delivery takes 426 µs against 218 µs in the matching
control. With a 400 µs deadline the command is late. With a deadline
of exactly 426 µs the same delivery counts as on time.

Reproduce the captures
----------------------

With the release build active, run these commands from the repository
root. The extra options enable packet recording and computed checksums.

.. code-block:: bash

   cd examples/automotive/diagnostics
   mkdir -p "$RODAS_ROOT/out/diagnostic-captures"
   for run in Routed LostFlowControl; do
       rodas --release -u Cmdenv -c "$run" -r 0 \
           --result-dir="$RODAS_ROOT/out/diagnostic-captures" \
           '--*.tester.numPcapRecorders=1' \
           '--*.tester.pcapRecorder[0].moduleNamePatterns="eth[0]"' \
           "--*.tester.pcapRecorder[0].pcapFile=\"$RODAS_ROOT/out/diagnostic-captures/$run.pcapng\"" \
           '--**.checksumMode="computed"' '--**.fcsMode="computed"'
   done

The model covers one tester and one physical route. It uses selected
AUTOSAR Classic R24-11 behavior and independent reference bytes. These
runs do not establish conformance to the ISO diagnostic standards.

We moved a release across the start of a frame. In :doc:`timing`,
the release stays on schedule while the switch clock drifts.
