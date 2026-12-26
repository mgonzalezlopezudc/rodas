// SPDX-License-Identifier: LGPL-3.0-or-later
#include <fstream>
#include <sstream>
#include "inet/applications/base/ApplicationBase.h"
#include "inet/common/IProtocolRegistrationListener.h"
#include "inet/common/ProtocolTag_m.h"
#include "inet/common/packet/Packet.h"
#include "inet/common/packet/chunk/BytesChunk.h"
#include "inet/networklayer/common/L3AddressResolver.h"
#include "inet/transportlayer/contract/udp/UdpSocket.h"
#include "rodas/linklayer/can/common/CanProtocol.h"
#include "rodas/linklayer/can/common/CanTag_m.h"

namespace inet::automotive::diagnostics {

// Capture at the endpoint's output queue. Replays bypass TCP and ISO-TP.
// Ethernet contention depends on frame length. On CAN, preserve the actual
// payload as well because bit stuffing depends on its contents.
class DiagnosticLoad : public ApplicationBase, public cListener
{
    opp_component_ptr<cModule> queue;
    bool wiredCan = false;
    UdpSocket udp;
    L3Address peer;
    cMessage *release = nullptr;
    std::ifstream input;
    std::string body;
    unsigned identifier = 0;

    void initialize(int stage) override
    {
        if (stage == INITSTAGE_LOCAL)
            wiredCan = par("canBus");
        ApplicationBase::initialize(stage);
        if (stage != INITSTAGE_APPLICATION_LAYER)
            return;
        queue = getModuleByPath(wiredCan ? "^.can[0].queue" : "^.eth[0].macLayer.queue");
        if (!queue)
            throw cRuntimeError("Missing diagnostic output queue");
        queue->subscribe("packetPushStarted", this);
        if (!par("traceFile").stdstringValue().empty() && wiredCan)
            registerProtocol(can::protocol, gate("socketOut"), gate("socketIn"));
    }

    void receiveSignal(cComponent *, simsignal_t, cObject *obj, cObject *) override
    {
        auto packet = check_and_cast<Packet *>(obj);
        std::ostringstream line;
        line << simTime().str() << " " << getParentModule()->getName() << " ";
        if (wiredCan) {
            line << packet->getTag<can::CanReq>()->getCanId() << " ";
            auto data = packet->peekDataAsBytes();
            for (auto byte : data->getBytes())
                line << "0123456789abcdef"[byte >> 4] << "0123456789abcdef"[byte & 15];
        }
        else
            line << "0 " << packet->getByteLength();
        EV_INFO << "DiagnosticLoad " << line.str() << endl;
    }

    void readRelease()
    {
        std::string time, host;
        while (input >> time >> host >> identifier >> body) {
            if (host != getParentModule()->getName())
                continue;
            scheduleAt(SimTime::parse(time.c_str()), release);
            return;
        }
        if (!input.eof())
            throw cRuntimeError("Malformed diagnostic trace");
    }

    void handleStartOperation(LifecycleOperation *) override
    {
        auto path = par("traceFile").stdstringValue();
        if (path.empty())
            return;
        input.open(path);
        if (!input)
            throw cRuntimeError("Cannot open diagnostic load trace %s", path.c_str());
        if (!wiredCan) {
            peer = L3AddressResolver().resolve(par("peer"));
            udp.setOutputGate(gate("socketOut"));
            udp.bind(13400);
        }
        if (!release)
            release = new cMessage("load");
        readRelease();
    }

    void handleMessageWhenUp(cMessage *msg) override
    {
        if (msg != release) {
            delete msg;
            return;
        }
        if (wiredCan) {
            if (identifier > 0x7ff || body.size() != 16 || body.find_first_not_of("0123456789abcdef") != std::string::npos)
                throw cRuntimeError("Expected a padded eight-byte Classical CAN diagnostic frame");
            std::vector<uint8_t> bytes;
            for (size_t i = 0; i < body.size(); i += 2)
                bytes.push_back(std::stoul(body.substr(i, 2), nullptr, 16));
            auto packet = new Packet("CAN load", makeShared<BytesChunk>(bytes));
            auto req = packet->addTag<can::CanReq>();
            req->setCanId(identifier);
            req->setFrameFormat(can::CAN_CBFF);
            req->setDlc(8);
            auto dispatch = packet->addTag<DispatchProtocolReq>();
            dispatch->setProtocol(&can::protocol);
            dispatch->setServicePrimitive(SP_REQUEST);
            packet->addTag<PacketProtocolTag>()->setProtocol(&can::protocol);
            send(packet, "socketOut");
        }
        else {
            // Untagged Ethernet header and FCS, IPv4 and UDP.
            auto length = std::stoul(body);
            if (identifier || length < 64 || length > 1518)
                throw cRuntimeError("Invalid diagnostic Ethernet frame length");
            auto data = makeShared<BytesChunk>(std::vector<uint8_t>(length - 46));
            udp.sendTo(new Packet("Ethernet load", data), peer, 13400);
        }
        readRelease();
    }

    void handleStopOperation(LifecycleOperation *) override
    {
        if (release)
            cancelEvent(release);
        input.close();
        if (udp.isOpen())
            udp.close();
    }

    void handleCrashOperation(LifecycleOperation *op) override { handleStopOperation(op); }

  public:
    ~DiagnosticLoad() override
    {
        if (queue)
            queue->unsubscribe("packetPushStarted", this);
        cancelAndDelete(release);
    }
};

Define_Module(DiagnosticLoad);

} // namespace inet::automotive::diagnostics
