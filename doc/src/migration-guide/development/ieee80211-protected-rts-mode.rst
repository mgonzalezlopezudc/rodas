Choosing a request-to-send format
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

If you maintain custom IEEE 802.11 rate selection in the extended INET build,
check how it selects the request-to-send format. Stock INET 4.8.0 uses its own
interface.

A sender can reserve the channel using a request-to-send (RTS) frame
before it sends data. A peer that only understands legacy frames must
also be able to decode that request. For example, when a profile 2
station requests legacy 10 MHz data, ``ItsG5RateSelection`` chooses
a legacy RTS format even if the station also supports next-generation
vehicular (NGV) frames.

The hybrid coordination function (HCF) calls
``IQosRateSelection::computeRtsFrameMode()`` when it estimates the
exchange duration and when it builds the RTS. It passes the RTS packet,
its header, the protected data packet and the transmission opportunity
(TXOP) procedure. Both calls must select the same mode for the same
exchange.

* Subclasses of ``QosRateSelection`` inherit the existing control rate
  policy. Override the new method if the policy depends on the data.
* If you implement ``IQosRateSelection`` directly, implement the new
  method. To keep the old behavior, pass the RTS packet, its header and
  the TXOP procedure to your existing ``computeMode()``. To select a
  compatible format, inspect the protected packet as well.
