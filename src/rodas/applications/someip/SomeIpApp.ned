//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

package rodas.applications.someip;

import inet.common.SimpleModule;
import inet.applications.contract.IApp;

//
// Discovers a SOME/IP service and calls a 32-bit echo method over UDP and IPv4.
//
// Use one instance as a provider and another as a client. Discovery can use a
// directed request or multicast. A provider also answers FindService entries
// for instance 0xFFFF with its configured instance. Service ID and version
// must still match. The client selects the first matching offer,
// calls its advertised endpoint once per period of availability and resumes
// discovery when the offer expires. It can wait for only one reply at a time.
//
// Compare `serviceAvailable` with `rpcRoundTripTime` and `rpcTimeout`. A
// provider with `suppressResponse` enabled still advertises its service but
// leaves calls unanswered.
//
simple SomeIpApp extends SimpleModule like IApp
{
    parameters:
        @class(SomeIpApp);
        @display("i=rodas/someip_app");
        @lifecycleSupport;
        bool provider = default(false); // True for a server.
        string discoveryAddress = default(""); // Client's unicast peer or a literal IPv4 multicast group on both sides.
        string multicastInterface = default("eth0"); // Interface for group membership and advertised endpoint.
        int discoveryPort = default(30490); // Local and remote UDP port for discovery.
        int localPort = default(30500); // Local method port. Servers advertise this port.
        int serviceId = default(0x1234); // Concrete service ID.
        int instanceId = default(1); // Concrete service instance.
        int methodId = default(1); // Echo method ID.
        int clientId = default(1); // Client part of the RPC request ID.
        int argument = default(42); // Unsigned 32-bit echo argument.
        int ttlSeconds = default(1); // Finite lifetime of a discovery entry in seconds.
        volatile double startDelay @unit(s) = default(10ms); // Initial wait before first Find or multicast Offer. May be uniform(min, max).
        double findInterval @unit(s) = default(100ms); // Directed retry interval or multicast repetition base delay.
        int repetitionsMax = default(2); // Additional multicast transmissions. Zero skips the repetition phase.
        double cyclicOfferDelay @unit(s) = default(0s); // Provider multicast interval after repetitions. Zero disables it.
        volatile double responseDelay @unit(s) = default(uniform(1ms, 5ms)); // Unicast Offer delay after multicast Find.
        double rpcTimeout @unit(s) = default(50ms); // Maximum wait for a matching echo response.
        bool suppressResponse = default(false); // Drop RPC replies while still advertising the service.
        double stopOperationTimeout @unit(s) = default(2s); // Time allowed to close both sockets.
        double stopOperationExtraTime @unit(s) = default(-1s); // Extra shutdown delay after both sockets close.
        @signal[packetSent](type=inet::Packet);
        @signal[packetReceived](type=inet::Packet);
        @signal[serviceAvailable](type=bool); // True on accepting an offer, false on expiry or shutdown.
        @signal[rpcRoundTripTime](type=simtime_t); // Time from sending a request to accepting its reply.
        @signal[rpcTimeout](type=long); // Timed-out RPC session number.
        @statistic[packetSent](record=count);
        @statistic[packetReceived](record=count);
        @statistic[serviceAvailable](record=count,vector);
        @statistic[rpcRoundTripTime](unit=s; record=count,vector);
        @statistic[rpcTimeout](record=count,vector);
    gates:
        input socketIn @labels(UdpCommand/up);
        output socketOut @labels(UdpCommand/down);
}
