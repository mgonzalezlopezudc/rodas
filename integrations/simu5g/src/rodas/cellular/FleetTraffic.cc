// SPDX-License-Identifier: LGPL-3.0-or-later

#include <algorithm>
#include <fstream>
#include <iomanip>
#include <map>
#include <memory>
#include <sstream>

#include "inet/common/IProtocolRegistrationListener.h"
#include "inet/common/ProtocolGroup.h"
#include "inet/common/ProtocolTag_m.h"
#include "inet/common/packet/Packet.h"
#include "inet/common/packet/chunk/BytesChunk.h"
#include "inet/linklayer/common/MacAddressTag_m.h"
#include "inet/linklayer/common/UserPriorityTag_m.h"
#include "inet/networklayer/common/L3AddressResolver.h"
#include "inet/transportlayer/contract/udp/UdpSocket.h"

namespace inet {

namespace {
const Protocol fleetProtocol("rodasFleet", "Experimental fleet traffic", Protocol::UnspecifiedLayer);
constexpr int fleetPort = 5101;

uint32_t readField(const Packet *packet, int offset)
{
    auto bytes = packet->peekDataAsBytes();
    uint32_t value = 0;
    for (int i = 0; i < 4; ++i)
        value = (value << 8) | bytes->getBytes().at(offset + i);
    return value;
}
} // namespace

class FleetTrace : public cSimpleModule
{
    std::ifstream traffic;
    std::ofstream output;
    cMessage *timer = nullptr;
    int seq, src, dst, size;
    std::string kind;
    int offered = 0;

    void next()
    {
        std::string line;
        if (!getline(traffic, line)) {
            if (!traffic.eof() || offered == 0)
                throw cRuntimeError("Missing or unreadable fleet traffic");
            return;
        }
        std::replace(line.begin(), line.end(), ',', ' ');
        std::istringstream input(line);
        int ms;
        if (!(input >> ms >> seq >> src >> dst >> size >> kind) || seq != offered + 1 ||
            src < 0 || dst < 0 || src == dst || size < 8 || size > 1400 || SimTime(ms, SIMTIME_MS) < simTime())
            throw cRuntimeError("Invalid fleet offer '%s'", line.c_str());
        scheduleAt(SimTime(ms, SIMTIME_MS), timer);
    }

    void initialize() override
    {
        traffic.open(par("trafficFile").stringValue());
        output.open(par("outputFile").stringValue());
        std::string header;
        if (!output || !getline(traffic, header) || header != "time_ms,seq,src,dst,bytes,kind")
            throw cRuntimeError("Cannot open fleet logs or read traffic header");
        output << "seq,event,time_ms,node\n" << std::setprecision(15);
        timer = new cMessage("fleet offer");
        next();
    }

    void handleMessage(cMessage *) override
    {
        std::vector<uint8_t> bytes(size);
        for (int i = 0; i < 4; ++i) {
            bytes[i] = seq >> (24 - 8*i);
            bytes[4+i] = dst >> (24 - 8*i);
        }
        auto packet = new Packet(kind.c_str(), makeShared<BytesChunk>(bytes));
        bool direct = par("direct");
        auto node = getParentModule()->getSubmodule(direct ? "car" : "ue", src);
        if (!node)
            throw cRuntimeError("Missing fleet source %d", src);
        record(packet, "offer", src);
        sendDirect(packet, node->getSubmodule("app", 0), "offer");
        ++offered;
        next();
    }

    void finish() override
    {
        output.flush();
        if (!output || timer->isScheduled())
            throw cRuntimeError("Fleet log failed or simulation ended before the last offer");
    }

  public:
    void record(Packet *packet, const char *event, int node)
    {
        output << readField(packet, 0) << ',' << event << ',' << simTime().dbl() * 1000 << ',' << node << '\n';
    }

    ~FleetTrace() override { cancelAndDelete(timer); }
};

Define_Module(FleetTrace);

class FleetEndpoint : public cSimpleModule, public UdpSocket::ICallback
{
    UdpSocket socket;
    FleetTrace *trace = nullptr;
    bool direct, relay;
    int index;
    L3Address destination;
    std::map<int, L3Address> peers;

    int numInitStages() const override { return NUM_INIT_STAGES; }

    void initialize(int stage) override
    {
        if (stage == INITSTAGE_LOCAL) {
            direct = par("direct");
            relay = par("relay");
            index = relay ? -1 : getParentModule()->getIndex();
            trace = check_and_cast<FleetTrace *>(getSimulation()->getSystemModule()->getSubmodule("trace"));
            if (direct) {
                auto group = ProtocolGroup::getEthertypeProtocolGroup();
                auto existing = group->findProtocol(0x88b6);
                if (!existing)
                    group->addProtocol(0x88b6, &fleetProtocol);
                else if (existing != &fleetProtocol)
                    throw cRuntimeError("Experimental fleet EtherType is occupied");
            }
            else {
                socket.setOutputGate(gate("socketOut"));
                socket.setCallback(this);
            }
        }
        if (stage == INITSTAGE_NETWORK_LAYER && direct)
            registerProtocol(fleetProtocol, gate("socketOut"), gate("socketIn"));
        if (stage == INITSTAGE_APPLICATION_LAYER && !direct)
            socket.bind(fleetPort);
    }

    void handleMessage(cMessage *msg) override
    {
        if (msg->isSelfMessage()) {
            auto packet = check_and_cast<Packet *>(msg);
            int dst = readField(packet, 4);
            auto& address = peers[dst];
            if (address.isUnspecified())
                address = L3AddressResolver().resolve(("ue[" + std::to_string(dst) + "]").c_str());
            trace->record(packet, "forward", dst);
            socket.sendTo(packet, address, fleetPort);
        }
        else if (msg->arrivedOn("offer")) {
            auto packet = check_and_cast<Packet *>(msg);
            if (direct) {
                packet->addTag<PacketProtocolTag>()->setProtocol(&fleetProtocol);
                packet->addTag<MacAddressReq>()->setDestAddress(MacAddress::BROADCAST_ADDRESS);
                packet->addTag<UserPriorityReq>()->setUserPriority(packet->isName("DENM") ? 7 : 3);
                send(packet, "socketOut");
            }
            else {
                if (destination.isUnspecified())
                    destination = L3AddressResolver().resolve(par("destination").stringValue());
                socket.sendTo(packet, destination, fleetPort);
            }
        }
        else if (direct)
            socketDataArrived(nullptr, check_and_cast<Packet *>(msg));
        else
            socket.processMessage(msg);
    }

    void socketDataArrived(UdpSocket *, Packet *packet) override
    {
        std::unique_ptr<Packet> owned(packet);
        int dst = readField(packet, 4);
        if (relay) {
            trace->record(packet, "ingress", dst);
            scheduleAfter(par("serviceTime"), new Packet(packet->getName(), packet->peekData()));
        }
        else if (dst == index)
            trace->record(packet, "delivered", index);
        else if (!direct)
            throw cRuntimeError("Unicast delivery to incorrect UE");
    }

    void socketErrorArrived(UdpSocket *, Indication *indication) override { delete indication; }
    void socketClosed(UdpSocket *) override {}
};

Define_Module(FleetEndpoint);

} // namespace inet
