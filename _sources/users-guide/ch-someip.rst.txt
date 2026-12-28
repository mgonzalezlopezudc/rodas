.. _ug:cha:someip:

.. _some-ip-service-oriented-middleware:

7. Finding a service with SOME/IP
=================================

.. figure:: figures/landscapes/someip.webp
   :alt: A car faces the marina while its dashboard display shows the bollards
         and bicycle behind it through the reversing camera.
   :align: center
   :width: 100%

Before pulling out, the driver selects reverse. The dashboard needs
the rear camera. From the Ethernet chapter we know how to schedule
frames on their way to the display. But where should the display
send its first request? What if the car has two cameras?

**SOME/IP** (Scalable service-Oriented Middleware over IP) lets
software ask for a named capability, a **service**. A particular
provider of that capability offers an **instance**. Front and rear
cameras could offer two instances of the same service. Once the
display learns the endpoint for the rear instance, it can call an
operation, or **method**, there.

We will separate the exchange that finds the provider from the one
that calls it. To make both easy to recognize in a packet capture,
the RODAS example uses a service that echoes a four-byte value. The
camera is an illustration. The packets below carry no video.

.. _ug:sec:someip:theory:

What does the client need to know?
----------------------------------

On CAN, a listener might decode wheel speed from bits 0–11 of a
particular frame. Its configuration already tells it which identifier
to watch. Here the client begins with a service identifier, instance
and version. **Service discovery (SOME/IP-SD)** supplies the missing
IP address and port. The client can then make several different calls
to that endpoint. Discovery establishes where to send a request. It
does not establish that the method will reply or that the reply will
arrive before the client timeout.

In the RODAS example a **remote procedure call** (RPC) has two parts.
The ``REQUEST`` names the service and method and carries the argument.
The ``RESPONSE`` repeats the client ID and session ID so the client can
match the reply to its call.

Other SOME/IP exchanges include one-way commands that require no reply,
subscriptions to groups of events, and fields that clients can read,
write or monitor for changes. The example uses only request and response.

.. container:: message-path echo-call
   :name: id1

   Follow one echo call

   #. **Find** The client asks who provides the service.
   #. **Offer** The provider returns its address and port.
   #. **Request** The client sends the argument to that endpoint.
   #. **Response** The provider echoes the argument and request ID.

   The first two messages locate the provider. The last two carry the call.
   A capture can show a valid offer even when no response ever arrives.

How to read a capture
~~~~~~~~~~~~~~~~~~~~~

Start with a call. You want to identify the operation, find the
argument and match a later reply to this request even if several
clients use the same service. Each SOME/IP message starts with a
16-byte header. Read it in four groups of four bytes, most significant
byte first. The example below uses service ``0x1234`` and method 1.

#. The **message ID** identifies the service and its method or event.
   Each ID occupies two bytes.
#. The **length** counts the bytes from the client ID to the end of
   the payload. Add eight to the payload size to get this field.
#. The **request ID** pairs the two-byte client ID with a two-byte
   session ID. The client changes the session ID on each call.
#. The last four bytes give the protocol version, the interface's major
   version, the message type and the return code. For example, a request
   uses type ``0x00`` and a successful response uses type ``0x80`` with
   return code ``0x00``. Other types include notifications (``0x02``)
   and errors (``0x81``).

To find discovery messages, look for service ``0xFFFF`` and method
``0x8100`` on UDP port 30490. Follow the exchange in this order.

#. A **FindService** entry names the service, instance and major
   version the client wants.
#. The provider answers with **OfferService**. An IPv4 endpoint option
   gives the address, transport protocol and port for the call. For
   example, the server below accepts calls on UDP port 30501.
#. The offer's **time to live** (TTL) says how many seconds the client
   may use that information. In ``Multicast`` a new offer for the same
   endpoint refreshes the timer. If the timer expires, the client marks
   the service unavailable and restarts discovery. A server that goes
   silent can therefore remain listed until expiry.

If every controller advertises its services immediately at startup,
the announcements can compete for the same link. A random initial
wait spreads out the first offers. Periodic offers can then refresh
the information held by clients. In the ``Multicast`` example the
provider waits between 140 and 150 ms before starting and sends cyclic
offers every 300 ms.

.. container::
   :name: id2

   .. raw:: html

      <figure class="bit-chart" aria-label="Read a 20-byte SOME/IP request">
        <p>Read a 20-byte SOME/IP request</p>
        <div>Bytes 0–3 · service and method</div>
        <div class="bits" style="--cells: 4">
          <span class="key">12</span><span class="key">34</span><span class="bit">00</span><span class="bit">01</span>
        </div>
        <div>Bytes 4–7 · length</div>
        <div class="bits" style="--cells: 4">
          <span class="bit">00</span><span class="bit">00</span><span class="bit">00</span><span class="bit">0C</span>
        </div>
        <div>Bytes 8–11 · client and session</div>
        <div class="bits" style="--cells: 4">
          <span class="key">00</span><span class="key">01</span><span class="bit">00</span><span class="bit">01</span>
        </div>
        <div>Bytes 12–15 · protocol version, interface version, type, return code</div>
        <div class="bits" style="--cells: 4">
          <span class="bit">01</span><span class="bit">01</span><span class="other">00</span><span class="bit">00</span>
        </div>
        <div>Bytes 16–19 · argument</div>
        <div class="bits" style="--cells: 4">
          <span class="bit">12</span><span class="bit">34</span><span class="bit">56</span><span class="bit">78</span>
        </div>
        <p>Read each pair of hexadecimal digits as one byte. The length field counts the twelve bytes that follow it. The message type at byte 14 tells us this is a request.</p>
      </figure>

.. admonition:: Match the reply

   This client uses ID 1 and session 1. The request names service
   ``0x1234`` and method 1, and carries the argument ``0x12345678``.
   Which byte would change in a successful reply?

   The echo server changes the message type to ``0x80`` and returns
   the same argument. Match the service, method, client and session
   IDs to the request. The RODAS client also checks the sender's
   address and port and the returned argument before recording the
   round-trip time.

.. _ug:sec:someip:inet-model:

SOME/IP Modeling in RODAS
-------------------------

In ``examples/automotive/someip``, open :ned:`SomeIpApp` from
``rodas.applications.someip`` on each IPv4 host. Each
application uses two UDP sockets. Follow the first discovery packet
to :par:`discoveryPort` (30490 by default). Read the method port in
the reply. Now find a request from the client's :par:`localPort`
(default 30500) to that advertised endpoint.

Try ``Echo``, where the server address is configured. Then switch to
``Multicast``, where the client can use the group ``239.255.0.1``.
The provider advertises one instance at version 1.0. In both runs
the method request goes to a single provider. The multicast address
lets a client find that provider.

Configure a client and server
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

For two IPv4 hosts named ``server`` and ``client``, these settings use
port 30490 for discovery. The server advertises port 30501 for calls.

.. code-block:: ini

   # Server (service provider)
   *.server.numApps = 1
   *.server.app[0].typename = "SomeIpApp"
   *.server.app[0].provider = true
   *.server.app[0].discoveryPort = 30490
   *.server.app[0].localPort = 30501
   *.server.app[0].serviceId = 0x1234
   *.server.app[0].instanceId = 1
   *.server.app[0].methodId = 1
   *.server.app[0].ttlSeconds = 1

   # Client (service consumer)
   *.client.numApps = 1
   *.client.app[0].typename = "SomeIpApp"
   *.client.app[0].provider = false
   *.client.app[0].discoveryAddress = "server"
   *.client.app[0].discoveryPort = 30490
   *.client.app[0].localPort = 30500
   *.client.app[0].serviceId = 0x1234
   *.client.app[0].instanceId = 1
   *.client.app[0].methodId = 1
   *.client.app[0].clientId = 1
   *.client.app[0].argument = 0x12345678
   *.client.app[0].startDelay = 10ms
   *.client.app[0].findInterval = 100ms
   *.client.app[0].rpcTimeout = 50ms

.. _ug:sec:someip:failure-modes:

Failure Modes, Lifecycle, and Statistics
----------------------------------------

There are two clocks to watch at the client. The offer lifetime
limits how long the client can rely on an endpoint. The call timeout
limits how long it waits for an answer. In the configuration above
they are 1 s and 50 ms respectively. There can be several changes of
availability during one run.

From ``examples/automotive/someip``, run
``rodas --release -u Cmdenv -c Echo -r 0``. Repeat with each of the
following names. Trace ``serviceAvailable`` first, then compare the
samples of ``rpcRoundTripTime`` and ``rpcTimeout``.

* **Echo** — The first offer expires after one second. The client
  discovers the service again. Both calls succeed in 11.94 µs each.
* **Multicast** — Five offers keep the service available. The first
  starts a call, the next four extend the lifetime. The single call
  takes 23.56 µs. The client still needs to resolve the provider's
  Ethernet address after discovering it by multicast.
* **NoReply** — The provider advertises the service but suppresses replies.
  Both calls time out after 50 ms.
* **WrongInstance** and **WrongMethod** — In the first case none of
  twelve searches finds a matching provider. In the second the client
  learns a valid endpoint twice, but both calls time out.
* **ExpireDuringCall** — The offer expires before the two-second call
  deadline. The client counts the first call as a timeout. The second is
  still pending when the run stops at 1.2 s.
* **Restart** — Stopping the client at 30 ms cancels its pending call.
  After restart at 100 ms it discovers the service again. Only the
  second call times out.

The ``rpcTimeout`` signal records the session number. Count its samples
to count timeouts. In Qtenv, use ``EchoVisualized`` or
``NoReplyVisualized`` to see the discovery and method packets separately.
For the timer implementation see :doc:`/developers-guide/ch-automotive-extensions`.

.. _ug:sec:someip:next:

Diagnose a missing reply
------------------------

.. admonition:: Exercise · A silent client

   A client records no round-trip times in either of two runs. In
   one it records two timeouts, in the other none. Which trace comes
   from ``WrongInstance`` and which from ``WrongMethod``?

   **Find the first request.** With the wrong instance the client
   finds no suitable offer and starts no call timer. With the wrong
   method it discovers an endpoint and makes two unanswered calls.
   Look for method requests in the trace with two timeouts.

Use :doc:`the failure exercise </design-guide/ch-failures>` to choose
observations that distinguish an unavailable service from a lost reply.

We can now distinguish finding a provider, reaching it and getting a
reply. Return to the rear car. It faces a similar problem when a
monitor receives a brake command. Does that prove the brakes got it
too? :doc:`ch-automotive-platform` follows both copies.
