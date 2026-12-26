// SPDX-License-Identifier: LGPL-3.0-or-later
#include "inet/common/ModuleAccess.h"
#include "rodas/applications/its/SignalPriority.h"
#include "rodas/applications/its/ItsInfrastructureMessages.h"
#include "rodas/mobility/sumo/SumoScenarioManager.h"
#include "rodas/networklayer/geonetworking/GeoNetworkingReq_m.h"
#include "rodas/transportlayer/contract/btp/BtpPortTag_m.h"
#include "rodas/transportlayer/contract/btp/BtpSocket.h"

namespace inet {

using namespace its::priority;

class SignalPriorityService : public SimpleModule, public BtpSocket::ICallback, public cListener
{
    using Ticket = SumoScenarioManager::PhaseTicket;
    struct Client {
        Message request;
        int lastRevision = -1;
        simtime_t sent, retry;
        bool answered = false;
    };
    struct Candidate {
        Movement movement;
        simtime_t received;
        std::shared_ptr<Ticket> ticket;
        bool changed = true;
        bool cancelled = false;
        bool green = false;

        void withdraw()
        {
            if (ticket && ticket->outcome == Ticket::QUEUED)
                ticket->outcome = Ticket::CANCELLED;
            ticket.reset();
        }
    };
    std::map<int, Client> clients;
    std::map<std::pair<uint32_t, int>, Candidate> candidates;
    std::map<int, int> maps;
    opp_component_ptr<SumoScenarioManager> manager;
    opp_component_ptr<cModule> mapem;
    BtpSocket socket;
    cMessage *timer = nullptr;
    std::string light;
    uint32_t station = 0;
    int intersection = 0;
    int sequence = 0, revision = 0;
    int phase = -1;
    simtime_t phaseStart;
    Message lastStatus;
    simtime_t repeatAt;

    int64_t now() const { return simTime().inUnit(SIMTIME_MS); }
    int nextSequence() { sequence = (sequence + 1) % 128; return sequence; }
    int numInitStages() const override { return NUM_INIT_STAGES; }

    void initialize(int stage) override
    {
        SimpleModule::initialize(stage);
        if (stage != INITSTAGE_LAST)
            return;
        station = par("stationId");
        light = par("light").stdstringValue();
        intersection = par("intersection");
        socket.setOutputGate(gate("lowerLayerOut"));
        socket.setCallback(this);
        socket.bind(light.empty() ? 2008 : 2007);
        if (!light.empty())
            manager = getModuleFromPar<SumoScenarioManager>(par("managerModule"), this);
        else {
            mapem = getParentModule()->getSubmodule("mapem");
            mapem->subscribe("mapemReceived", this);
        }
        timer = new cMessage("priorityTick");
        scheduleAfter(SimTime(light.empty() ? (station == 502 ? 2 : 1) : 5, SIMTIME_MS), timer);
    }

    void receiveSignal(cComponent *, simsignal_t, cObject *, cObject *details) override
    {
        const auto& map = check_and_cast<its::InfrastructureMessageIndication<its::Mapem> *>(details)->message;
        const int id = map.intersection.id;
        if ((id != 42 && id != 43) || map.stationId != unsigned(id + 58) || (station == 502 && id != 42))
            return;
        int inbound = station == 501 ? 1 : 2;
        for (auto& lane : map.lanes)
            if (lane.id == inbound && lane.ingress)
                for (auto& movement : lane.connections)
                    if (movement.egressLane == inbound + 2 && movement.signalGroup == 3 - inbound)
                        maps[id] = inbound;
    }

    void sendMessage(const Message& m, int port)
    {
        auto packet = new Packet(port == 2007 ? "SREM" : "SSEM", makeShared<BytesChunk>(encode(m, port)));
        auto req = packet->addTag<GeoNetworkingReq>();
        req->setLifetime(SimTime(1));
        req->setTrafficClass(0);
        socket.prepareDatagram(packet, port);
        emit(registerSignal("submitted"), packet);
        socket.send(packet);
    }

    void publishRequests()
    {
        if (simTime() < par("requestAt") || !par("enabled").boolValue())
            return;
        for (auto [id, inbound] : maps) {
            if (id == 43 && simTime() < SimTime(par("requestAt")) + SimTime(150, SIMTIME_MS))
                continue;
            auto& client = clients[id];
            auto& m = client.request;
            bool fresh = m.entries.empty();
            if (fresh) {
                m.intersection = id;
                m.sender = station;
                auto eta = SimTime(par("arrival")).inUnit(SIMTIME_MS) + (id == 43 ? 6000 : 0);
                m.entries.push_back({station, 7, 0, inbound, inbound + 2, eta, 5000});
            }
            auto& e = m.entries.front();
            if (now() >= e.expiry())
                continue;
            auto due = [&](const char *name) { return par(name).doubleValue() >= 0 && simTime() >= par(name); };
            if (!fresh && m.action != Action::CANCEL && due("cancelAt")) {
                m.action = Action::CANCEL;
                fresh = true;
            }
            else if (!fresh && m.action == Action::REQUEST && due("updateAt")) {
                m.action = Action::UPDATE;
                e.arrivalMs += 1000;
                fresh = true;
            }
            if (fresh) {
                e.version = m.sequence = nextSequence();
                m.timeMs = now();
                client.sent = simTime();
                client.answered = false;
            }
            if (fresh || (!client.answered && simTime() >= client.retry && now() - m.timeMs < 10000)) {
                sendMessage(m, 2007);
                client.retry = simTime() + SimTime(200, SIMTIME_MS);
            }
        }
    }

    void receiveStatus(const Message& m)
    {
        auto it = clients.find(m.intersection);
        if (it == clients.end())
            return;
        auto& client = it->second;
        auto decision = matchStatus(m, client.request, m.intersection + 58, client.lastRevision, now());
        if (!decision)
            return;
        client.lastRevision = m.revision;
        if (!client.answered)
            emit(registerSignal("responseDelay"), simTime() - client.sent);
        client.answered = true;
        emit(registerSignal("decision"), long(*decision));
        EV_INFO << "Priority reply intersection=" << m.intersection << " station=" << station
                << " decision=" << int(*decision) << " delay=" << simTime() - client.sent << endl;
    }

    void receiveRequest(const Message& m)
    {
        auto& e = m.entries.front();
        if (m.intersection != intersection || (e.requester != 501 && e.requester != 502) ||
            e.inbound != (e.requester == 501 ? 1 : 2) || e.outbound != e.inbound + 2 ||
            e.expiry() <= now() || e.expiry() > now() + 30000)
            return;
        auto key = std::make_pair(m.sender, e.id);
        auto it = candidates.find(key);
        // Each corridor station has one active request identifier.
        if (it == candidates.end() && (m.action == Action::UPDATE || candidates.size() == 32))
            return;
        if (it != candidates.end()) {
            auto& old = it->second;
            if (!canReplace(m, old.movement, old.cancelled, now()))
                return;
            old.withdraw();
        }
        auto& c = candidates[key];
        c = Candidate{};
        c.movement = e;
        c.received = simTime();
        emit(registerSignal("requestReceived"), long(e.requester));
        c.cancelled = m.action == Action::CANCEL;
        if (c.cancelled)
            c.movement.decision = Decision::REJECTED;
    }

    void control()
    {
        // Keep the key through the 10 s reordering window, including
        // cancellations. Expired entries no longer belong in a status.
        for (auto it = candidates.begin(); it != candidates.end(); ) {
            if (now() >= it->second.movement.expiry() + 10000) {
                it->second.withdraw();
                it = candidates.erase(it);
            }
            else
                ++it;
        }
        const auto& snapshot = manager->getSnapshot();
        auto it = snapshot.trafficLightTiming.find(light);
        if (it == snapshot.trafficLightTiming.end() || it->second.programId != "0")
            return;
        const auto& timing = it->second;
        if (phase != timing.phaseIndex) {
            phase = timing.phaseIndex;
            phaseStart = snapshot.time;
            emit(registerSignal("observedPhase"), long(phase));
            EV_INFO << "Priority light=" << light << " observed=" << snapshot.trafficLights.at(light)
                    << " snapshot=" << snapshot.time << endl;
        }
        auto decide = [](Candidate& c, Decision value) {
            if (c.movement.decision != value) {
                c.movement.decision = value;
                c.changed = true;
            }
            if (value == Decision::REJECTED)
                c.withdraw();
        };
        Candidate *winner = nullptr;
        for (auto& [key, c] : candidates) {
            auto& e = c.movement;
            if (c.received >= simTime() || e.decision == Decision::REJECTED)
                continue;
            int green = e.inbound == 1 ? 2 : 0;
            int clearance = (green + 3) % 4;
            if (c.ticket && c.ticket->outcome == Ticket::SUBMITTED && snapshot.time > c.ticket->submittedAt) {
                if (phase == clearance)
                    decide(c, Decision::GRANTED);
                else if (e.decision == Decision::GRANTED && phase == green)
                    c.green = true;
                else if (e.decision == Decision::PROCESSING)
                    c.withdraw();
            }
            if (now() >= e.expiry() || (c.green && phase != green)) {
                decide(c, Decision::REJECTED);
                continue;
            }
            if (c.ticket && c.ticket->outcome == Ticket::DISCARDED)
                c.withdraw();
            auto rank = [](const Candidate& a) {
                return std::make_tuple(!(a.ticket && a.ticket->outcome == Ticket::SUBMITTED),
                        a.movement.arrivalMs, a.movement.requester);
            };
            if (!winner || rank(c) < rank(*winner))
                winner = &c;
        }
        if (winner) {
            for (auto& [key, c] : candidates)
                if (&c != winner && c.received < simTime())
                    decide(c, Decision::REJECTED);
            auto& e = winner->movement;
            const int green = e.inbound == 1 ? 2 : 0;
            if (!winner->ticket && phase == green && timing.nextSwitch &&
                    timing.nextSwitch->inUnit(SIMTIME_MS) >= e.expiry())
                decide(*winner, Decision::REJECTED);
            else if (!winner->ticket && phase == (green + 2) % 4 && snapshot.trafficLights.at(light) == (phase ? "rG" : "Gr")) {
                auto earliest = snapshot.time + SimTime(2200, SIMTIME_MS);
                if (earliest.inUnit(SIMTIME_MS) >= e.expiry())
                    decide(*winner, Decision::REJECTED);
                else if (simTime() - phaseStart >= par("minimumGreen") && earliest.inUnit(SIMTIME_MS) + 15000 > e.arrivalMs)
                    winner->ticket = manager->requestTrafficLightPhase(light, "0", phase, phase + 1, SimTime(e.expiry(), SIMTIME_MS));
            }
        }
        bool changed = false;
        // A repeated broadcast can include more than one requester. Rebuild
        // it if one entry expires while another still needs its replies.
        if (now() - lastStatus.timeMs < 1000)
            for (const auto& entry : lastStatus.entries)
                changed |= now() >= entry.expiry();
        for (auto& [key, c] : candidates)
            changed |= c.received < simTime() && c.changed;
        if (changed) {
            lastStatus = {};
            lastStatus.sender = station;
            lastStatus.timeMs = now();
            lastStatus.intersection = intersection;
            lastStatus.sequence = nextSequence();
            lastStatus.revision = revision = (revision + 1) % 128;
            for (auto& [key, c] : candidates) {
                if (c.received >= simTime())
                    continue;
                c.changed = false;
                if (now() < c.movement.expiry() &&
                    (!par("suppressFinal").boolValue() || c.movement.decision == Decision::PROCESSING))
                    lastStatus.entries.push_back(c.movement);
            }
            repeatAt = simTime();
        }
        if (!lastStatus.entries.empty() && simTime() >= repeatAt && now() - lastStatus.timeMs < 1000) {
            sendMessage(lastStatus, 2008);
            repeatAt = simTime() + SimTime(200, SIMTIME_MS);
        }
    }

    void handleMessage(cMessage *msg) override
    {
        if (msg != timer) {
            socket.processMessage(msg);
            return;
        }
        if (manager)
            control();
        else
            publishRequests();
        scheduleAfter(SimTime(10, SIMTIME_MS), timer);
    }

    void socketDataArrived(BtpSocket *, Packet *packet, const BtpInd& btp) override
    {
        std::unique_ptr<Packet> owned(packet);
        int port = manager ? 2007 : 2008;
        auto geo = packet->findTag<GeoNetworkingInd>();
        if (btp.getInteractive() || btp.getDestinationPort() != port || !geo || geo->getGeoBroadcast())
            return;
        Message m;
        try {
            m = decode(packet->peekDataAsBytes()->getBytes(), port);
        }
        catch (const cRuntimeError&) {
            return;
        }
        if (m.timeMs > now() || now() - m.timeMs >= 10000)
            return;
        if (manager)
            receiveRequest(m);
        else
            receiveStatus(m);
    }

  public:
    ~SignalPriorityService() override
    {
        for (auto& [key, c] : candidates)
            c.withdraw();
        if (mapem)
            mapem->unsubscribe("mapemReceived", this);
        cancelAndDelete(timer);
    }
};

Define_Module(SignalPriorityService);
} // namespace inet
