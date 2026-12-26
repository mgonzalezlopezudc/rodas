Why did the tester get an acknowledgement but no data?
=======================================================

The gateway acknowledges a diagnostic request when it accepts the work.
The electronic control unit (ECU) still has to return the vehicle
identifier over CAN. In phase 5, a single missed Flow Control frame
prevents that transfer from finishing.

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

The Ethernet trace cannot tell you why the ECU stopped. In the
``LostFlowControl-0`` log the ECU times out at 36.50315 ms waiting
for permission to continue. The adapter times out at 41.74115 ms
waiting for the next data frame. The simulator deliberately ignores
the grant at the ECU while preserving confirmation at the adapter.

When CAN priority helps
-----------------------

Release a brake command at 11.300 ms and it wins the next arbitration
against the diagnostic response. Release it at 11.400 ms and the
response is already transmitting. CAN priority cannot interrupt that
frame. The brake now takes 426 µs, compared with 218 µs in the matching
control. It misses a 400 µs deadline. Setting the deadline to exactly
426 µs counts the same delivery as on time.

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
