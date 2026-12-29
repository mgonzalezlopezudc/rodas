// SPDX-License-Identifier: LGPL-3.0-or-later
#include "rodas/applications/automotive/gateway/AcfCan.h"

#include <algorithm>
#include <climits>
#include <map>
#include <memory>
#include <optional>
#include <stdexcept>

#include "inet/applications/base/ApplicationBase.h"
#include "inet/common/IProtocolRegistrationListener.h"
#include "inet/common/ModuleAccess.h"
#include "inet/common/ProtocolTag_m.h"
#include "inet/common/packet/Packet.h"
#include "inet/common/packet/chunk/BytesChunk.h"
#include "inet/linklayer/common/InterfaceTag_m.h"
#include "inet/networklayer/common/NetworkInterface.h"
#include "inet/networklayer/contract/IInterfaceTable.h"
#include "rodas/linklayer/can/common/CanProtocol.h"
#include "rodas/linklayer/can/common/CanTag_m.h"

namespace inet::automotive {

class AcfCanGateway : public ApplicationBase
{
    acf::Buffer buffer;
    std::map<int, simtime_t> waitLimits;
    std::multimap<simtime_t, acf::Batch> waiting;
    cMessage *flushTimer = nullptr, *presentationTimer = nullptr;
    bool talker = false, listener = false;
    int interfaceId = -1, bus = 0, txId = -1, rxId = -1, urgentId = -1;
    size_t capacity = 0;
    simtime_t openedAt, maxWait, urgentWait, presentationDelay;
    uint64_t txStream = 0, rxStream = 0;
    uint8_t sequence = 0;
    std::optional<uint8_t> expected;

    void initialize(int stage) override
    {
        ApplicationBase::initialize(stage);
        if (stage == INITSTAGE_LOCAL) {
            auto direction = par("direction").stdstringValue();
            if (direction != "talker" && direction != "listener" && direction != "duplex")
                throw cRuntimeError("Invalid ACF direction");
            talker = direction == "talker" || direction == "duplex";
            listener = direction == "listener" || direction == "duplex";
            auto number = [&](const char *name, int min, int max) {
                auto value = par(name).intValue();
                if (value < min || value > max)
                    throw cRuntimeError("Invalid %s: expected %d..%d", name, min, max);
                return int(value);
            };
            bus = number("busId", 0, 31);
            txId = number("transmitId", -1, 0x1fffffff);
            rxId = number("receiveId", -1, 0x1fffffff);
            urgentId = number("urgentId", -1, 0x1fffffff);
            number("initialSequence", 0, 255);
            capacity = number("presentationCapacity", 1, INT_MAX);
            buffer = acf::Buffer(number("maxPayload", 40, acf::MAX_BYTES));
            txStream = par("transmitStream").intValue();
            rxStream = par("receiveStream").intValue();
            maxWait = par("maxWait");
            urgentWait = par("urgentWait");
            presentationDelay = par("presentationDelay");
            if (par("transmitStream").intValue() < 0 || par("receiveStream").intValue() < 0 ||
                    maxWait < SIMTIME_ZERO || urgentWait < SIMTIME_ZERO || presentationDelay < SIMTIME_ZERO ||
                    presentationDelay >= SimTime(2147483648LL, SIMTIME_NS))
                throw cRuntimeError("Expected nonnegative stream IDs and waits, presentation delay below half the timestamp period");
            auto budgets = check_and_cast<cValueArray *>(par("ingressBudgets").objectValue());
            for (int i = 0; i < budgets->size(); ++i) {
                auto entry = check_and_cast<cValueMap *>(budgets->get(i).objectValue());
                auto id = entry->get("id").intValue();
                simtime_t budget = entry->get("budget").doubleValueInUnit("s");
                simtime_t reserve = entry->get("reserve").doubleValueInUnit("s");
                if (entry->size() != 3 || id < 0 || id > 0x1fffffff || budget < SIMTIME_ZERO || reserve < SIMTIME_ZERO)
                    throw cRuntimeError("Invalid ACF ingress budget at index %d", i);
                // An exhausted budget requires immediate forwarding, even if the deadline is infeasible.
                if (!waitLimits.emplace(id, std::max(SIMTIME_ZERO, budget - reserve)).second)
                    throw cRuntimeError("Duplicate ACF ingress budget at index %d", i);
            }
            if (talker && listener && (txId < 0 || rxId < 0 || txId == rxId || txStream == rxStream))
                throw cRuntimeError("Duplex routing requires distinct explicit CAN IDs and distinct stream IDs");
            flushTimer = new cMessage("closeAcfBatch");
            // Close an expiring batch before a simultaneous CAN arrival.
            flushTimer->setSchedulingPriority(-1);
            presentationTimer = new cMessage("presentAcfBatch");
            presentationTimer->setSchedulingPriority(-1);
        }
        else if (stage == INITSTAGE_APPLICATION_LAYER) {
            auto table = getModuleFromPar<IInterfaceTable>(par("interfaceTableModule"), this);
            auto element = table->findInterfaceByName("can");
            if (!element)
                throw cRuntimeError("Expected a CAN interface named can");
            interfaceId = element->getInterfaceId();
            registerProtocol(can::protocol, gate("canOut"), gate("canIn"));
        }
    }

    void handleStartOperation(LifecycleOperation *) override
    {
        sequence = par("initialSequence").intValue();
        expected.reset();
    }

    void clearPending()
    {
        cancelEvent(flushTimer);
        cancelEvent(presentationTimer);
        size_t discarded = buffer.take().size();
        for (const auto& entry : waiting)
            discarded += entry.second.records.size();
        waiting.clear();
        if (discarded)
            emit(registerSignal("recordDiscarded"), long(discarded));
    }

    void handleStopOperation(LifecycleOperation *) override { clearPending(); }
    void handleCrashOperation(LifecycleOperation *) override { clearPending(); }
    void handleMessageWhenDown(cMessage *msg) override { delete msg; }

    void flush()
    {
        cancelEvent(flushTimer);
        auto presentation = (simTime() + presentationDelay).inUnit(SIMTIME_NS);
        acf::Batch batch{txStream, sequence++, uint32_t(presentation), buffer.take()};
        auto bytes = acf::encode(batch);
        auto packet = new Packet("AVTP-ACF-CAN", makeShared<BytesChunk>(bytes));
        packet->addTag<PacketProtocolTag>()->setProtocol(&Protocol::tsn);
        emit(registerSignal("batchSize"), long(batch.records.size()));
        emit(registerSignal("batchSequence"), long(batch.sequence));
        emit(registerSignal("oldestWait"), simTime() - openedAt);
        send(packet, "ethernetOut");
    }

    void collect(const Packet& packet)
    {
        const auto& ind = packet.getTag<can::CanInd>();
        if (!talker || (txId >= 0 && ind->getCanId() != uint32_t(txId)))
            return;
        auto format = ind->getFrameFormat();
        if (ind->getRtr() || format == can::CAN_XL) {
            emit(registerSignal("recordRejected"), 1L);
            return;
        }
        acf::Record record;
        record.id = ind->getCanId();
        record.extended = format == can::CAN_CEFF || format == can::CAN_FEFF;
        record.fd = format == can::CAN_FBFF || format == can::CAN_FEFF;
        record.brs = ind->getBrs();
        record.esi = ind->getEsi();
        record.bus = bus;
        record.ingressNs = simTime().inUnit(SIMTIME_NS);
        if (packet.getDataLength() > b(0))
            record.data = packet.peekDataAsBytes()->getBytes();
        if (!buffer.canHold(record)) {
            emit(registerSignal("recordRejected"), 1L);
            return;
        }
        if (!buffer.fits(record)) {
            emit(registerSignal("batchOverflow"), 1L);
            flush();
        }
        else if (buffer.due(simTime()))
            flush();
        if (buffer.empty())
            openedAt = simTime();
        auto wait = urgentId == int(record.id) ? std::min(maxWait, urgentWait) : maxWait;
        auto limit = waitLimits.find(record.id);
        if (limit != waitLimits.end())
            wait = std::min(wait, limit->second);
        buffer.append(std::move(record), simTime() + wait);
        if (buffer.due(simTime()))
            flush();
        else
            rescheduleAt(buffer.deadline(), flushTimer);
    }

    void present(const acf::Batch& batch)
    {
        for (const auto& record : batch.records) {
            auto packet = new Packet("ACF-CAN");
            if (!record.data.empty())
                packet->insertAtBack(makeShared<BytesChunk>(record.data));
            auto req = packet->addTag<can::CanReq>();
            req->setFrameFormat(record.fd ? (record.extended ? can::CAN_FEFF : can::CAN_FBFF)
                                          : (record.extended ? can::CAN_CEFF : can::CAN_CBFF));
            req->setCanId(record.id);
            req->setBrs(record.brs);
            // The new controller supplies its own error state and acknowledgement.
            packet->addTag<PacketProtocolTag>()->setProtocol(&can::protocol);
            packet->addTag<InterfaceReq>()->setInterfaceId(interfaceId);
            auto dispatch = packet->addTag<DispatchProtocolReq>();
            dispatch->setProtocol(&can::protocol);
            dispatch->setServicePrimitive(SP_REQUEST);
            emit(registerSignal("canSubmitted"), long(record.id), packet);
            send(packet, "canOut");
        }
    }

    void receiveBatch(const Packet& packet)
    {
        if (!listener)
            return;
        acf::Batch batch;
        try {
            batch = acf::decode(packet.peekDataAsBytes()->getBytes());
        }
        catch (const std::invalid_argument& error) {
            EV_WARN << "Dropping AVTP packet: " << error.what() << endl;
            emit(registerSignal("batchRejected"), 1L);
            return;
        }
        if (batch.stream != rxStream || std::any_of(batch.records.begin(), batch.records.end(),
                [&](const auto& record) { return record.bus != bus || (rxId >= 0 && record.id != uint32_t(rxId)); })) {
            emit(registerSignal("batchRejected"), 1L);
            return;
        }
        if (expected && batch.sequence != *expected)
            emit(registerSignal("sequenceGap"), long(batch.sequence));
        expected = uint8_t(batch.sequence + 1);
        emit(registerSignal("batchReceived"), long(batch.sequence));

        // Unwrap the 32-bit presentation time nearest the ideal local clock.
        // Late packets go to CAN immediately. The observation window is < 2^31 ns.
        uint32_t delta = batch.presentationNs - uint32_t(simTime().inUnit(SIMTIME_NS));
        if (delta == 0 || delta >= 0x80000000U) {
            emit(registerSignal("presentationWait"), SIMTIME_ZERO);
            present(batch);
        }
        else if (waiting.size() == capacity)
            emit(registerSignal("recordDiscarded"), long(batch.records.size()));
        else {
            auto time = SimTime(simTime().inUnit(SIMTIME_NS) + delta, SIMTIME_NS);
            emit(registerSignal("presentationWait"), time - simTime());
            waiting.emplace(time, std::move(batch));
            rescheduleAt(waiting.begin()->first, presentationTimer);
        }
    }

    void handleMessageWhenUp(cMessage *msg) override
    {
        if (msg == flushTimer)
            flush();
        else if (msg == presentationTimer) {
            present(waiting.begin()->second);
            waiting.erase(waiting.begin());
            if (!waiting.empty())
                scheduleAt(waiting.begin()->first, presentationTimer);
        }
        else {
            std::unique_ptr<Packet> packet(check_and_cast<Packet *>(msg));
            if (msg->arrivedOn("canIn"))
                collect(*packet);
            else
                receiveBatch(*packet);
        }
    }

  public:
    ~AcfCanGateway() override
    {
        cancelAndDelete(flushTimer);
        cancelAndDelete(presentationTimer);
    }
};

Define_Module(AcfCanGateway);

} // namespace inet::automotive
