// SPDX-License-Identifier: LGPL-3.0-or-later
#include <set>
#include "inet/common/ModuleAccess.h"
#include "inet/common/Simsignals.h"
#include "inet/common/packet/Packet.h"
#include "inet/common/packet/chunk/BytesChunk.h"
#include "inet/networklayer/common/L3AddressResolver.h"
#include "inet/networklayer/common/NetworkInterface.h"
#include "inet/networklayer/contract/IInterfaceTable.h"
#include "inet/networklayer/common/L3AddressTag_m.h"
#include "inet/transportlayer/common/L4PortTag_m.h"
#include "inet/transportlayer/contract/udp/UdpSocket.h"
#include "inet/common/IProtocolRegistrationListener.h"
#include "inet/common/ProtocolTag_m.h"
#include "rodas/applications/automotive/TcpEndpoint.h"
#include "rodas/applications/automotive/diagnostics/Diagnostics.h"
#include "rodas/transportlayer/contract/isotp/IsoTpProtocol.h"
#include "rodas/transportlayer/contract/isotp/IsoTpTag_m.h"

namespace inet::automotive::diagnostics {

using namespace wire;

static std::string hex(const Bytes& data)
{
    std::string result;
    for (auto byte : data) {
        result += "0123456789abcdef"[byte >> 4];
        result += "0123456789abcdef"[byte & 15];
    }
    return result;
}

static Bytes readDid(int did) { return {0x22, uint8_t(did >> 8), uint8_t(did)}; }

class DiagnosticCan : public ApplicationBase
{
    bool server = false;
    opp_component_ptr<cModule> router;
    UdsServer ecu;
    UdsClient tester;
    simtime_t sent;
    cMessage *deadline = nullptr;
    std::set<Packet *> queued;

    void queueMessage(simtime_t delay, const char *name, const Bytes& data)
    {
        auto packet = new Packet(name, makeShared<BytesChunk>(data));
        queued.insert(packet);
        scheduleAfter(delay, packet);
    }

    void clearTimers()
    {
        for (auto packet : queued)
            cancelAndDelete(packet);
        queued.clear();
        cancelAndDelete(deadline);
        deadline = nullptr;
        tester.active = false;
    }

    void initialize(int stage) override
    {
        ApplicationBase::initialize(stage);
        if (stage == INITSTAGE_APPLICATION_LAYER) {
            registerProtocol(isotp::protocol, gate("socketOut"), gate("socketIn"));
            server = par("server");
            if (!par("router").stdstringValue().empty())
                router = getModuleFromPar<cModule>(par("router"), this);
        }
    }

    void handleStartOperation(LifecycleOperation *) override
    {
        if (!par("server").boolValue() && par("router").stdstringValue().empty()) {
            deadline = new cMessage("responseDeadline");
            queueMessage(SimTime(10, SIMTIME_MS), "request", readDid(par("did")));
        }
    }
    void handleStopOperation(LifecycleOperation *) override { clearTimers(); }
    void handleCrashOperation(LifecycleOperation *) override { clearTimers(); }

    void submit(const Bytes& bytes)
    {
        auto packet = new Packet("UDS", makeShared<BytesChunk>(bytes));
        auto req = packet->addTag<isotp::IsoTpReq>();
        req->setTxCanId(getParentModule()->getSubmodule("isotp")->par("txCanId"));
        req->setRxCanId(getParentModule()->getSubmodule("isotp")->par("rxCanId"));
        packet->addTag<DispatchProtocolReq>()->setProtocol(&isotp::protocol);
        send(packet, "socketOut");
    }

    void handleMessageWhenUp(cMessage *msg) override
    {
        if (msg == deadline) {
            tester.active = false;
            emit(registerSignal("timedOut"), 1L);
            return;
        }
        std::unique_ptr<cMessage> owned(msg);
        auto now = simTime().inUnit(SIMTIME_MS);
        if (!msg->isSelfMessage() && msg->arrivedOn("transportIn")) {
            EV_INFO << "ISO-TP " << msg->getName() << " id=" << msg->par("canId") << " result=" << msg->getKind() << endl;
            if (msg->isName("receiving") && tester.active && !tester.timedOut(now)) {
                // Transport timeouts now bound reassembly of the started response.
                cancelEvent(deadline);
                tester.deadlineMs = INT64_MAX;
            }
            if (msg->isName("rxFailure") || msg->isName("txFailure")) {
                if (tester.active) {
                    cancelEvent(deadline);
                    tester.active = false;
                }
                emit(registerSignal("transportFailure"), long(msg->getKind()));
                if (router)
                    sendDirect(new cMessage("routeFailure"), router->gate("canIn"));
            }
            return;
        }
        auto packet = check_and_cast<Packet *>(msg);
        auto bytes = packet->peekDataAsBytes()->getBytes();
        if (msg->isSelfMessage() || msg->arrivedOn("localIn")) {
            queued.erase(packet);
            if (!server && !router) {
                sent = simTime();
                tester.start(bytes, now, SimTime(par("p2")).inUnit(SIMTIME_MS));
                scheduleAfter(par("p2"), deadline);
            }
            submit(bytes);
        }
        else if (!packet->findTag<isotp::IsoTpInd>())
            return;
        else if (server) {
            simtime_t delay = par("serviceTime");
            if (bytes.empty())
                return;
            if (delay > par("pendingAt"))
                queueMessage(par("pendingAt"), "pending", {0x7f, bytes.front(), 0x78});
            auto response = ecu.read(bytes, now);
            if (bytes == readDid(0x1234) && par("changeValueAt").doubleValue() >= 0 && simTime() >= par("changeValueAt"))
                response.back() = 43;
            EV_INFO << "ECU prepared response=" << hex(response) << endl;
            queueMessage(delay, "reply", response);
        }
        else if (router)
            sendDirect(new Packet("UDS", makeShared<BytesChunk>(bytes)), router->gate("canIn"));
        else if (tester.receive(bytes, now, SimTime(par("p2Star")).inUnit(SIMTIME_MS))) {
            cancelEvent(deadline);
            EV_INFO << "CAN response=" << hex(bytes) << endl;
            emit(registerSignal("responseDelay"), simTime() - sent);
        }
        else if (tester.active && !tester.timedOut(now)) {
            if (pending(bytes, tester.request.front()))
                rescheduleAfter(par("p2Star"), deadline);
            else {
                // A complete unrelated payload cannot extend the original wait.
                cancelEvent(deadline);
                tester.active = false;
                emit(registerSignal("transportFailure"), -1L);
            }
        }
    }

  public:
    ~DiagnosticCan() override { clearTimers(); }
};

Define_Module(DiagnosticCan);

class DiagnosticApp : public TcpEndpoint, public UdpSocket::ICallback
{
    static constexpr int port = 13400;
    bool server = false;
    UdpSocket udp;
    L3Address peer;
    Router route;
    UdsServer ecu;
    UdsClient tester;
    opp_component_ptr<cModule> adapter;
    simtime_t sent;
    cMessage *start = nullptr, *timeout = nullptr, *idle = nullptr, *pendingTimer = nullptr, *complete = nullptr;
    Bytes answer;
    bool reconnected = false;
    bool retried = false;
    bool refused = false;

    int64_t now() const { return simTime().inUnit(SIMTIME_MS); }
    int ms(const char *name) const { return SimTime(par(name)).inUnit(SIMTIME_MS); }

    void handleStartOperation(LifecycleOperation *) override
    {
        server = par("server");
        if (!start) {
            start = new cMessage("start");
            timeout = new cMessage("timeout");
            idle = new cMessage("idle");
            pendingTimer = new cMessage("responsePending");
            complete = new cMessage("complete");
        }
        udp.setOutputGate(gate("socketOut"));
        udp.setCallback(this);
        udp.bind(port);
        if (server) {
            if (!par("canAdapter").stdstringValue().empty())
                adapter = getModuleFromPar<cModule>(par("canAdapter"), this);
            openTcp(port);
        }
        else {
            peer = L3AddressResolver().resolve(par("peer"));
            scheduleAfter(par("startTime"), start);
        }
    }

    void streamOpened() override
    {
        rescheduleAfter(par("inactivity"), idle);
        if (!server) {
            auto activation = frame(ACTIVATE, {14, 0, 0, 0, 0, 0, 0});
            auto mode = par("beforeActivation").stdstringValue();
            if (mode != "none") {
                auto probe = frame(DIAGNOSTIC, {14, 0, 0x10, 0, 0x22, 0x12, 0x34});
                if (mode == "badVersion")
                    probe[1] ^= 1;
                // Exercise two frames in one write before activation.
                probe.insert(probe.end(), activation.begin(), activation.end());
                transmit(probe);
            }
            else
                transmit(activation);
        }
    }

    void streamClosed() override
    {
        cancelEvent(idle);
        cancelEvent(timeout);
        route.disconnect();
        if (server && operationalState == State::OPERATING)
            openTcp(port);
    }

    void request()
    {
        auto uds = readDid(par("did"));
        tester.start(uds, now(), ms("p2"));
        sent = simTime();
        Bytes payload{14, 0, 0, 0};
        put(payload, 2, 2, par("target"));
        payload.insert(payload.end(), uds.begin(), uds.end());
        transmit(frame(DIAGNOSTIC, payload));
        rescheduleAfter(par("p2"), timeout);
    }

    void validateHeader(const Bytes& h) override
    {
        auto error = headerError(h, false);
        if (error >= 0) {
            if (server)
                transmit(frame(NACK, {uint8_t(error)}));
            throw std::invalid_argument("Invalid DoIP header");
        }
    }

    void reply(const Bytes& uds)
    {
        auto data = route.reply(uds);
        if (!route.busy)
            cancelEvent(timeout);
        if (!data.empty())
            transmit(data);
    }

    void receiveFrame(const Bytes& data) override
    {
        rescheduleAfter(par("inactivity"), idle);
        auto type = read(data, 2, 2);
        if (server) {
            auto result = route.accept(data, par("refuse") || (par("refuseOnce") && !refused));
            if (!result.empty() && read(result, 2, 2) == REJECT && result[12] == 8)
                refused = true;
            if (result.empty())
                return;
            if (read(result, 2, 2) == ACK) {
                rescheduleAfter(par("routeTimeout"), timeout);
                if (adapter)
                    sendDirect(new Packet("UDS", makeShared<BytesChunk>(route.request)), adapter->gate("localIn"));
                else {
                    answer = ecu.read(route.request, now());
                    if (SimTime(par("serviceTime")) > par("pendingAt"))
                        scheduleAfter(par("pendingAt"), pendingTimer);
                    scheduleAfter(par("serviceTime"), complete);
                }
            }
            transmit(result);
        }
        else if (type == NACK)
            emit(registerSignal("headerNack"), long(data[8]));
        else if (type == ACTIVATED && data[12] == 0x10 && read(data, 8, 2) == 0xe00)
            request();
        else if (tester.active && !tester.timedOut(now()) && data.size() >= 13 &&
                read(data, 8, 2) == unsigned(par("target").intValue()) && read(data, 10, 2) == 0xe00) {
            if (type == ACK && data[12] == 0) {
                emit(registerSignal("ackDelay"), simTime() - sent);
                if (!reconnected && par("reconnectDelay").doubleValue() >= 0) {
                    reconnected = true;
                    tester.active = false;
                    cancelEvent(timeout);
                    cancelEvent(idle);
                    connected = false;
                    tcp.close();
                    scheduleAfter(par("reconnectDelay"), start);
                }
            }
            else if (type == REJECT) {
                cancelEvent(timeout);
                tester.active = false;
                emit(registerSignal("rejection"), long(data[12]));
                if (data[12] == 8 && !retried && par("retryAfterRefusal").doubleValue() >= 0) {
                    retried = true;
                    scheduleAfter(par("retryAfterRefusal"), start);
                }
            }
            else if (type == DIAGNOSTIC) {
                Bytes uds(data.begin() + 12, data.end());
                if (tester.receive(uds, now(), ms("p2Star"))) {
                    cancelEvent(timeout);
                    EV_INFO << "DoIP response=" << hex(uds) << endl;
                    emit(registerSignal("responseDelay"), simTime() - sent);
                    if (par("interval").doubleValue() > 0)
                        scheduleAfter(par("interval"), start);
                }
                else if (pending(uds, tester.request.front())) {
                    emit(registerSignal("pendingResponse"), 1L);
                    rescheduleAfter(par("p2Star"), timeout);
                }
            }
        }
    }

    void handleMessageWhenUp(cMessage *msg) override
    {
        if (msg == start) {
            if (connected)
                request();
            else
                udp.sendTo(new Packet("Identify", makeShared<BytesChunk>(frame(IDENTIFY, {}, par("wildcard") ? 255 : 3))), peer, port);
        }
        else if (msg == idle || msg == timeout) {
            if (msg == timeout)
                emit(registerSignal("timedOut"), 1L);
            tester.active = false;
            route.disconnect();
            tcp.close();
        }
        else if (msg == pendingTimer)
            reply({0x7f, route.request.front(), 0x78});
        else if (msg == complete)
            reply(answer);
        else if (msg->arrivedOn("canIn")) {
            std::unique_ptr<cMessage> owned(msg);
            if (msg->isName("routeFailure"))
                route.quarantined = route.busy;
            else
                reply(check_and_cast<Packet *>(msg)->peekDataAsBytes()->getBytes());
        }
        else if (udp.belongsToSocket(msg))
            udp.processMessage(msg);
        else if (tcp.belongsToSocket(msg))
            tcp.processMessage(msg);
        else
            delete msg; // A closed connection can still finish after a reconnect.
    }

    using TcpEndpoint::socketDataArrived;
    using TcpEndpoint::socketClosed;
    void socketDataArrived(UdpSocket *, Packet *packet) override
    {
        std::unique_ptr<Packet> owned(packet);
        auto src = packet->getTag<L3AddressInd>()->getSrcAddress();
        auto srcPort = packet->getTag<L4PortInd>()->getSrcPort();
        auto data = packet->peekDataAsBytes()->getBytes();
        if (headerError(data, true) >= 0 || data.size() != 8 + read(data, 4, 4))
            return;
        if (server && read(data, 2, 2) == IDENTIFY) {
            // Discovery must not refresh the active diagnostic session.
            auto value = UdsServer{}.read(readDid(0xf190), now());
            Bytes vehicle(value.begin() + 3, value.end());
            vehicle.resize(33);
            put(vehicle, 17, 2, 0x1000);
            udp.sendTo(new Packet("Vehicle", makeShared<BytesChunk>(frame(VEHICLE, vehicle))), src, srcPort);
        }
        else if (!server && src == peer && srcPort == port && !connected && read(data, 2, 2) == VEHICLE)
            openTcp(port, peer);
    }

    void socketClosed(UdpSocket *) override {}
    void socketErrorArrived(UdpSocket *, Indication *error) override { delete error; }
    void handleStopOperation(LifecycleOperation *) override
    {
        for (auto timer : {start, timeout, idle, pendingTimer, complete})
            cancelEvent(timer);
        udp.close();
        tcp.close();
    }
    void handleCrashOperation(LifecycleOperation *op) override { handleStopOperation(op); }

  public:
    ~DiagnosticApp() override
    {
        for (auto timer : {start, timeout, idle, pendingTimer, complete})
            cancelAndDelete(timer);
    }
};

Define_Module(DiagnosticApp);

} // namespace inet::automotive::diagnostics
