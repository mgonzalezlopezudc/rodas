.. _ug:cha:someip:

SOME/IP Service-Oriented Middleware
===================================

.. figure:: figures/landscapes/someip.webp
   :alt: A car faces the marina while its dashboard display shows the bollards
         and bicycle behind it through the reversing camera.
   :align: center
   :width: 100%

Suppose the display in a car needs a parking camera service. It knows
which service to ask for. How does it learn where to send the request?
SOME/IP (Scalable service-Oriented Middleware over IP) separates **finding
a service** from **calling a method** on that service.
Discovery traffic can continue even when nobody calls a method.

The RODAS example uses a small echo request so you can follow both
exchanges in a capture. The camera illustrates a use for discovery.
The example sends a four-byte value and models no video stream.

.. _ug:sec:someip:theory:

What does the client need to know?
----------------------------------

On a CAN bus, a receiver might know that bits 0–11 of a certain frame
carry speed. A SOME/IP client instead knows a service identifier,
instance and version. Service discovery (SOME/IP-SD) tells it which
IP address and port currently provide that instance.

In the RODAS example a **remote procedure call** (RPC) has two parts.
The ``REQUEST`` names the service and method and carries the argument.
The ``RESPONSE`` repeats the client ID and session ID so the client can
match the reply to its call.

Other SOME/IP exchanges include one-way commands that require no reply,
subscriptions to groups of events, and fields that clients can read,
write or monitor for changes. The example uses only request and response.

.. figure:: figures/someip_architecture_and_sd.png
   :align: center
   :width: 100%
   :alt: A client discovers an endpoint and calls a method. The response carries the request identifier.

   Panel A shows the service and its clients. In panel B follow discovery,
   the echo call and the offer's expiry. Use panel C to match the request
   and response in a capture.

How to read a capture
~~~~~~~~~~~~~~~~~~~~~

Each SOME/IP message starts with a 16-byte header. Read it in four
groups of four bytes, most significant byte first, as in panel C.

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

When many controllers start at once, they can flood the network with
announcements. The discovery sequence in panel B spreads out the first
announcements with a random wait, repeats them at increasing intervals,
then switches to periodic offers.

.. figure:: figures/someip_patterns_and_sd_phases.png
   :align: center
   :width: 100%
   :alt: SOME/IP supports calls, one-way messages, events and fields. Discovery uses a sequence of startup phases.

   Find the request and its reply in panel A. The other patterns
   include sending without a reply, publishing events and accessing
   fields. Panel B shows how a full implementation can spread out
   service announcements at startup and divide a large message into
   smaller UDP packets. The echo example uses a single small request.

.. admonition:: Read a 20-byte SOME/IP request

   A client calls method 1 on service ``0x1234`` with a four-byte
   argument. The UDP payload contains these bytes.

   ``12 34 00 01 | 00 00 00 0C | 00 01 00 01 | 01 01 00 00 | 12 34 56 78``

   - ``12 34 00 01`` selects service ``0x1234`` and method 1.
   - ``00 00 00 0C`` counts 12 remaining bytes, eight in the header
     and four in the argument.
   - ``00 01 00 01`` identifies client 1 and session 1.
   - ``01 01 00 00`` specifies protocol and interface version 1,
     a request and return code zero.
   - ``12 34 56 78`` carries the argument.

   The echo server changes the message type to ``0x80`` and returns
   the same argument. Match the service, method, client and session
   IDs to the request. The RODAS client also checks the sender's
   address and port and the returned argument before recording the
   round-trip time.

.. _ug:sec:someip:inet-model:

SOME/IP Modeling in RODAS
-------------------------

The client and provider in ``examples/automotive/someip`` both use
``rodas.applications.someip.SomeIpApp``. They exchange IPv4 UDP packets.
Try ``Echo`` with a configured server address, then ``Multicast`` with
the group ``239.255.0.1``. The provider advertises one instance at
version 1.0. Even with multicast discovery, the call itself goes to the
provider's unicast endpoint.

Each :ned:`SomeIpApp` opens two UDP sockets. Discovery uses
:par:`discoveryPort` (default 30490). Calls use :par:`localPort`
(default 30500). The server advertises its method port in the offer.
The client sends a call from its own method port to that endpoint.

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

An offer proves the client found a matching service. It can still fail
to complete the call. Compare ``serviceAvailable``, ``rpcRoundTripTime``
and ``rpcTimeout`` at the client.

Run these configurations in ``examples/automotive/someip`` with
``rodas --release -u Cmdenv -c Echo -r 0``, replacing ``Echo`` with
the name of each comparison. Inspect the client over the full run.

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

Run ``WrongInstance`` and ``WrongMethod``. Both produce zero replies.
Only the second produces an offer and a method request. To investigate
delays inside a provider or a forwarding device, see
:doc:`ch-automotive-platform`.
