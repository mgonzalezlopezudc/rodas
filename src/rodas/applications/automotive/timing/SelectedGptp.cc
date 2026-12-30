// SPDX-License-Identifier: LGPL-3.0-or-later
#include <algorithm>
#include <array>
#include <sstream>
#include <tuple>
#include <vector>
#include "inet/linklayer/ieee8021as/Gptp.h"
#include "inet/common/packet/chunk/BytesChunk.h"
#include "inet/linklayer/common/InterfaceTag_m.h"
#include "inet/linklayer/common/MacAddressTag_m.h"
#include "inet/networklayer/common/NetworkInterface.h"

namespace rodas {
using namespace inet;

// INET's timestamp receiver only handles Sync and Pdelay messages. Announce
// frames need no timestamps, but still generate physical-layer notifications.
class AnnounceAwareGptp : public Gptp
{
  protected:
    virtual void receiveSignal(cComponent *source, simsignal_t signal, cObject *object, cObject *details) override {
        if (signal == receptionEndedSignal || signal == transmissionEndedSignal) {
            auto frame = dynamic_cast<cPacket *>(object);
            auto packet = frame ? dynamic_cast<Packet *>(frame->getEncapsulatedPacket()) : nullptr;
            auto message = packet ? extractGptpMessage(packet) : nullptr;
            if (message && message->getMessageType() == GPTPTYPE_ANNOUNCE) {
                int port = getContainingNicModule(check_and_cast<cModule *>(source))->getInterfaceId();
                if (signal == receptionEndedSignal) receptionStartTimestamps.erase(port);
                else transmissionStartTimestamps.erase(port);
                return;
            }
        }
        Gptp::receiveSignal(source, signal, object, details);
    }
};

// Bounded two-port end-station selection experiment.
class SelectedGptp : public AnnounceAwareGptp
{
    struct Candidate {
        int interfaceId = -1;
        bool valid = false;
        int consecutive = 0;
        simtime_t expires;
        std::array<unsigned long long, 9> vector{};
    };
    struct Injection { simtime_t at, lifetime; int port; std::array<unsigned long long, 9> vector; };
    std::array<Candidate, 2> candidates;
    std::vector<Injection> injections;
    size_t next = 0;
    cMessage *timer = nullptr;
    cMessage *syncExpiry = nullptr;
    simtime_t syncTimeout;
    bool wireAnnounce = false;
    bool measurePeerDelay = false;
    int requiredAnnounces = 1;
    simtime_t announceLifetime;
    int selected = -1;
    bool selectionPending = false;
    bool dropFirstFollowUp = false;
    simsignal_t selectedSignal = registerSignal("selectedPort");
    simsignal_t syncSignal = registerSignal("observedFollowUpPort");
    simsignal_t announceSignal = registerSignal("receivedAnnouncePort");
    simsignal_t delayPortSignal = registerSignal("peerDelayPort");
    simsignal_t deferredSignal = registerSignal("selectionDeferred");

    virtual void computePropTime() override {
        Gptp::computePropTime();
        emit(delayPortSignal, (long)(selected + 1));
    }

    void clearSync() {
        delete syncReceiverProcess.sync;
        delete syncReceiverProcess.followUp;
        syncReceiverProcess.sync = nullptr;
        syncReceiverProcess.followUp = nullptr;
        syncReceiverProcess = SyncReceiverProcess();
        if (syncExpiry->isScheduled()) cancelEvent(syncExpiry);
    }
    void clearRequester(int port) {
        auto it = pdelayMeasurementRequesterProcesses.find(port);
        if (it == pdelayMeasurementRequesterProcesses.end()) return;
        auto& p = it->second;
        delete p.pdelayReq; delete p.pdelayResp; delete p.pdelayRespFollowUp;
        p.pdelayReq = nullptr; p.pdelayResp = nullptr; p.pdelayRespFollowUp = nullptr;
        p = PdelayMeasurementRequesterProcess();
    }
    void subscribePort(int id, bool subscribe) {
        auto nic = interfaceTable->getInterfaceById(id);
        for (auto signal : {transmissionStartedSignal, transmissionEndedSignal, receptionStartedSignal, receptionEndedSignal}) {
            if (subscribe) nic->subscribe(signal, this); else nic->unsubscribe(signal, this);
        }
        if (subscribe && !nic->matchesMulticastMacAddress(GPTP_MULTICAST_ADDRESS))
            nic->addMulticastMacAddress(GPTP_MULTICAST_ADDRESS);
    }
    void choose() {
        int best = -1;
        for (int i = 0; i < 2; ++i) {
            auto& c = candidates[i];
            if (c.valid && c.expires <= simTime()) c.valid = false;
            if (c.valid && (best < 0 || c.vector < candidates[best].vector)) best = i;
        }
        if (best == selected) { selectionPending = false; return; }
        // Finish a received Sync/Follow_Up pair on its original port. The next
        // decision re-evaluates the candidates rather than caching a stale winner.
        if (syncReceiverProcess.state != SyncReceiverProcess::State::INITIALIZED) {
            selectionPending = true;
            emit(deferredSignal, (long)(best + 1));
            return;
        }
        selectionPending = false;
        if (slavePortId != -1) {
            subscribePort(slavePortId, false);
            clearRequester(slavePortId);
            receptionStartTimestamps.erase(slavePortId);
            transmissionStartTimestamps.erase(slavePortId);
        }
        if (best >= 0) {
            int port = candidates[best].interfaceId;
            clearRequester(port);
            receptionStartTimestamps.erase(port);
            transmissionStartTimestamps.erase(port);
        }
        neighborRateRatio = ClockTimeScale::fromPpm(0);
        selected = best;
        slavePortId = best < 0 ? -1 : candidates[best].interfaceId;
        if (slavePortId != -1) subscribePort(slavePortId, true);
        previousSourceTime = previousLocalTime = -1;
        previousCorrectedResponderEventTimestamp = previousPdelayRespEventIngressTimestamp = -1;
        // The servo requires a nonnegative estimate before the first measurement.
        pdelay = CLOCKTIME_ZERO;
        emit(selectedSignal, (long)(best + 1));
    }
    void reschedule() {
        if (timer->isScheduled()) cancelEvent(timer);
        simtime_t when = SIMTIME_MAX;
        if (next < injections.size()) when = injections[next].at;
        for (auto& c : candidates) if (c.valid && c.expires < when) when = c.expires;
        if (when != SIMTIME_MAX) scheduleAt(when, timer);
    }
  protected:
    virtual void receiveSignal(cComponent *source, simsignal_t signal, cObject *object, cObject *details) override {
        if (signal == receptionEndedSignal || signal == transmissionEndedSignal) {
            auto frame = dynamic_cast<cPacket *>(object);
            auto packet = frame ? dynamic_cast<Packet *>(frame->getEncapsulatedPacket()) : nullptr;
            auto message = packet ? extractGptpMessage(packet) : nullptr;
            if (message && message->getDomainNumber() == domainNumber) {
                int port = getContainingNicModule(check_and_cast<cModule *>(source))->getInterfaceId();
                auto type = message->getMessageType();
                auto& requester = pdelayMeasurementRequesterProcesses[port];
                using Phase = PdelayMeasurementRequesterProcess::State;
                // Switching away and back can leave an end signal for an abandoned exchange.
                if (signal == transmissionEndedSignal) {
                    if (type == GPTPTYPE_PDELAY_REQ &&
                        (!transmissionStartTimestamps.count(port) || port != slavePortId ||
                         requester.state != Phase::INITIALIZED || !requester.pdelayReq ||
                         message->getSequenceId() != requester.pdelayReq->getSequenceId())) {
                        transmissionStartTimestamps.erase(port);
                        return;
                    }
                }
                else {
                    if (!receptionStartTimestamps.count(port)) return;
                    bool ignore = false;
                    if (type == GPTPTYPE_PDELAY_RESP || type == GPTPTYPE_PDELAY_RESP_FOLLOW_UP) {
                        bool first = type == GPTPTYPE_PDELAY_RESP;
                        auto identity = first ? check_and_cast<const GptpPdelayResp *>(message)->getRequestingPortIdentity()
                                              : check_and_cast<const GptpPdelayRespFollowUp *>(message)->getRequestingPortIdentity();
                        ignore = port != slavePortId || !requester.pdelayReq ||
                            message->getSequenceId() != requester.pdelayReq->getSequenceId() ||
                            identity.clockIdentity != clockIdentity || identity.portNumber != port ||
                            (first ? requester.state != Phase::PDELAY_REQ_TRANSMISSION_ENDED :
                                     requester.state != Phase::PDELAY_RESP_RECEPTION_ENDED || !requester.pdelayResp);
                    }
                    else if (type == GPTPTYPE_SYNC && syncReceiverProcess.state != SyncReceiverProcess::State::INITIALIZED) {
                        Enter_Method_Silent();
                        clearSync();
                    }
                    else if (type == GPTPTYPE_FOLLOW_UP) {
                        ignore = dropFirstFollowUp || syncReceiverProcess.state != SyncReceiverProcess::State::SYNC_RECEPTION_ENDED ||
                            !syncReceiverProcess.sync || message->getSequenceId() != syncReceiverProcess.sync->getSequenceId();
                        dropFirstFollowUp = false;
                    }
                    if (ignore) {
                        receptionStartTimestamps.erase(port);
                        return;
                    }
                }
            }
        }
        AnnounceAwareGptp::receiveSignal(source, signal, object, details);
    }
    virtual void initialize(int stage) override {
        Gptp::initialize(stage);
        if (stage == INITSTAGE_LOCAL) {
            timer = new cMessage("announceExpiry");
            syncExpiry = new cMessage("syncExpiry");
            syncTimeout = par("syncPairTimeout");
            dropFirstFollowUp = par("dropFirstFollowUp");
            if (syncTimeout <= SIMTIME_ZERO) throw cRuntimeError("syncPairTimeout must be positive");
            wireAnnounce = par("wireAnnounce");
            measurePeerDelay = par("measurePeerDelay");
            requiredAnnounces = par("requiredAnnounces");
            if (requiredAnnounces < 1) throw cRuntimeError("requiredAnnounces must be positive");
            announceLifetime = par("announceLifetime");
            if (wireAnnounce && announceLifetime <= SIMTIME_ZERO) throw cRuntimeError("announceLifetime must be positive");
            std::stringstream rows(par("injections").stdstringValue()); std::string row;
            while (std::getline(rows, row, ';')) {
                std::replace(row.begin(), row.end(), ',', ' ');
                std::istringstream in(row); double at, lifetime; Injection v;
                if (!(in >> at >> v.port)) throw cRuntimeError("invalid injection");
                for (auto& field : v.vector) if (!(in >> field)) throw cRuntimeError("invalid priority vector");
                if (!(in >> lifetime) || at < 0 || lifetime <= 0 || v.port < 1 || v.port > 2 || (!injections.empty() && at < injections.back().at.dbl()))
                    throw cRuntimeError("invalid injection time, port or lifetime");
                v.at = at; v.lifetime = lifetime; --v.port; injections.push_back(v);
            }
        }
        if (stage == INITSTAGE_LINK_LAYER) {
            if (gptpNodeType != SLAVE_NODE || !masterPortIds.empty()) throw cRuntimeError("only end-station slave profile supported");
            std::stringstream in(par("candidatePorts").stdstringValue()); std::string name;
            for (auto& c : candidates) {
                if (!std::getline(in, name, ',')) throw cRuntimeError("two candidate ports required");
                c.interfaceId = CHK(interfaceTable->findInterfaceByName(name.c_str()))->getInterfaceId();
            }
            if (std::getline(in, name, ',') || candidates[0].interfaceId == candidates[1].interfaceId || slavePortId != candidates[0].interfaceId)
                throw cRuntimeError("invalid candidate ports or initial slavePort");
            subscribePort(slavePortId, false); slavePortId = -1;
            // Passive candidates must receive multicast Announce frames too.
            if (wireAnnounce) for (auto& c : candidates) {
                auto nic = interfaceTable->getInterfaceById(c.interfaceId);
                if (!nic->matchesMulticastMacAddress(GPTP_MULTICAST_ADDRESS)) nic->addMulticastMacAddress(GPTP_MULTICAST_ADDRESS);
            }
            emit(selectedSignal, 0L); reschedule();
        }
    }
    virtual void handleMessage(cMessage *msg) override {
        if (msg == syncExpiry) {
            clearSync();
            if (selectionPending) { choose(); reschedule(); }
        }
        else if (msg == timer) {
            while (next < injections.size() && injections[next].at == simTime()) {
                auto& v = injections[next++]; auto& c = candidates[v.port];
                c.valid = true; c.vector = v.vector; c.expires = simTime() + v.lifetime;
            }
            choose(); reschedule();
        }
        else if (msg == pdelayTimer) {
            if (measurePeerDelay && slavePortId != -1) { clearRequester(slavePortId); Gptp::handleMessage(msg); }
            else scheduleClockEventAfter(pdelayInterval, pdelayTimer);
        }
        else {
            if (wireAnnounce && msg != syncTimer) {
                auto packet = check_and_cast<Packet *>(msg);
                auto base = packet->peekAtFront<GptpBase>();
                if (base->getMessageType() == GPTPTYPE_ANNOUNCE) {
                    auto announce = packet->peekAtFront<GptpAnnounce>();
                    int port = packet->getTag<InterfaceInd>()->getInterfaceId();
                    bool pathOkay = announce->getMessageLengthField() >= 64;
                    if (announce->getMessageLengthField() > 64) {
                        auto length = announce->getMessageLengthField() - 64;
                        if (length < 4 || packet->getDataLength() < B(64 + length)) pathOkay = false;
                        else {
                            const auto& bytes = packet->peekDataAt<BytesChunk>(B(64), B(length))->getBytes();
                            if (bytes[0] != 0 || bytes[1] != 8 || ((unsigned(bytes[2]) << 8) | bytes[3]) != length - 4 || (length - 4) % 8 != 0)
                                pathOkay = false;
                            else for (size_t i = 4; i < bytes.size(); i += 8) {
                                uint64_t id = 0;
                                for (int j = 0; j < 8; ++j) id = (id << 8) | bytes[i + j];
                                if (id == clockIdentity) pathOkay = false;
                            }
                        }
                    }
                    if (pathOkay && announce->getDomainNumber() == domainNumber && announce->getVersionPTP() == 2 &&
                        announce->getStepsRemoved() < 255 &&
                        announce->getSourcePortIdentity().clockIdentity != clockIdentity) {
                        for (auto& c : candidates) if (c.interfaceId == port) {
                            auto quality = announce->getGrandmasterClockQuality();
                            auto source = announce->getSourcePortIdentity();
                            std::array<unsigned long long, 9> incoming = {announce->getGrandmasterPriority1(), quality >> 24, (quality >> 16) & 255,
                                        quality & 65535, announce->getGrandmasterPriority2(), announce->getGrandmasterIdentity(),
                                        announce->getStepsRemoved(), source.clockIdentity, source.portNumber};
                            if (c.expires <= simTime() || incoming != c.vector) c.consecutive = 0;
                            c.vector = incoming;
                            if (c.consecutive < requiredAnnounces) ++c.consecutive;
                            c.valid = c.consecutive >= requiredAnnounces;
                            c.expires = simTime() + announceLifetime;
                            emit(announceSignal, (long)(&c - candidates.data() + 1));
                            choose(); reschedule(); break;
                        }
                    }
                    delete packet; return;
                }
            }
            bool receivedSync = false;
            if (msg != pdelayTimer && msg != syncTimer) {
                auto packet = check_and_cast<Packet *>(msg);
                auto header = packet->peekAtFront<GptpBase>();
                auto type = header->getMessageType();
                int port = packet->getTag<InterfaceInd>()->getInterfaceId();
                bool active = port == slavePortId && header->getDomainNumber() == domainNumber;
                receivedSync = active && type == GPTPTYPE_SYNC;
                // An ignored physical reception must not advance the packet-side state.
                if (receivedSync && (syncReceiverProcess.state != SyncReceiverProcess::State::SYNC_RECEPTION_ENDED || syncReceiverProcess.sync)) {
                    delete packet;
                    return;
                }
                if (active && (type == GPTPTYPE_PDELAY_RESP || type == GPTPTYPE_PDELAY_RESP_FOLLOW_UP)) {
                    auto& requester = pdelayMeasurementRequesterProcesses[port];
                    using Phase = PdelayMeasurementRequesterProcess::State;
                    bool first = type == GPTPTYPE_PDELAY_RESP;
                    if (!requester.pdelayReq || requester.pdelayReq->getSequenceId() != header->getSequenceId() ||
                        (first ? requester.state != Phase::PDELAY_RESP_RECEPTION_ENDED || requester.pdelayResp :
                                 requester.state != Phase::PDELAY_RESP_FOLLOW_UP_RECEPTION_ENDED || !requester.pdelayResp)) {
                        delete packet;
                        return;
                    }
                }
                if (active && type == GPTPTYPE_FOLLOW_UP) {
                    if (syncReceiverProcess.state != SyncReceiverProcess::State::FOLLOW_UP_RECEPTION_ENDED || !syncReceiverProcess.sync ||
                        packet->peekAtFront<GptpFollowUp>()->getSequenceId() != syncReceiverProcess.sync->getSequenceId()) {
                        delete packet;
                        return;
                    }
                    emit(syncSignal, (long)(selected + 1));
                }
            }
            Gptp::handleMessage(msg);
            if (receivedSync) {
                if (syncExpiry->isScheduled()) cancelEvent(syncExpiry);
                scheduleAt(simTime() + syncTimeout, syncExpiry);
            }
            else if (syncReceiverProcess.state == SyncReceiverProcess::State::INITIALIZED && syncExpiry->isScheduled())
                cancelEvent(syncExpiry);
            if (selectionPending && syncReceiverProcess.state == SyncReceiverProcess::State::INITIALIZED) {
                choose();
                reschedule();
            }
        }
    }
  public:
    virtual ~SelectedGptp() { cancelAndDelete(timer); cancelAndDelete(syncExpiry); }
};
Define_Module(SelectedGptp);

// Traffic source for the bounded experiment; Sync remains INET's normal path.
class AnnouncingGptp : public AnnounceAwareGptp
{
    cMessage *announceTimer = nullptr;
    simtime_t announceInterval;
  protected:
    virtual void initialize(int stage) override {
        Gptp::initialize(stage);
        if (stage == INITSTAGE_LOCAL) announceTimer = new cMessage("announceTimer");
        if (stage == INITSTAGE_LINK_LAYER) {
            if (gptpNodeType != MASTER_NODE || masterPortIds.size() != 1) throw cRuntimeError("one master port required");
            announceInterval = par("announceInterval").doubleValue();
            if (announceInterval <= SIMTIME_ZERO)
                throw cRuntimeError("announceInterval must be at least one simulation tick");
            const auto priority = par("announcePriority1").intValue();
            if (priority < 0 || priority > 255)
                throw cRuntimeError("announcePriority1 must be in [0,255]");
            if (par("announceStepsRemoved").intValue() < 0 || par("announceStepsRemoved").intValue() > 65535)
                throw cRuntimeError("announceStepsRemoved must be in [0,65535]");
            scheduleAt(simTime() + par("announceStart").doubleValue(), announceTimer);
        }
    }
    virtual void handleMessage(cMessage *msg) override {
        if (msg != announceTimer) { Gptp::handleMessage(msg); return; }
        auto a = makeShared<GptpAnnounce>();
        a->setDomainNumber(domainNumber);
        a->setGrandmasterPriority1(par("announcePriority1").intValue());
        a->setStepsRemoved(par("announceStepsRemoved").intValue());
        a->setGrandmasterClockQuality((248u << 24) | (254u << 16) | 65535u);
        a->setGrandmasterPriority2(128);
        a->setGrandmasterIdentity(par("announceIdentity").intValue());
        PortIdentity source; source.clockIdentity = par("announceIdentity").intValue(); source.portNumber = 1;
        a->setSourcePortIdentity(source);
        auto packet = new Packet("GptpAnnounce");
        if (par("announcePathTrace").boolValue()) {
            auto path = par("announcePathTraceClockPath").stdstringValue();
            auto identities = par("announcePathTraceIdentities").stdstringValue();
            std::vector<uint64_t> ids;
            if (!identities.empty()) {
                std::stringstream in(identities); std::string item;
                while (std::getline(in, item, ',')) {
                    size_t consumed = 0;
                    uint64_t id;
                    try { id = std::stoull(item, &consumed, 0); }
                    catch (const std::exception&) { throw cRuntimeError("invalid Path Trace identity"); }
                    if (consumed != item.size() || item.empty() || item[0] == '-')
                        throw cRuntimeError("invalid Path Trace identity");
                    ids.push_back(id);
                }
                if (identities.back() == ',' || ids.empty() || ids.size() > 8183)
                    throw cRuntimeError("invalid Path Trace identity list");
            }
            else if (path.empty()) ids.push_back(par("announceIdentity").intValue());
            if (!path.empty()) ids.push_back(std::hash<std::string>()(path));
            if (ids.size() > 8183) throw cRuntimeError("Path Trace too long");
            size_t length = ids.size() * 8;
            std::vector<uint8_t> bytes = {0, 8, uint8_t(length >> 8), uint8_t(length)};
            for (auto id : ids)
                for (int i = 7; i >= 0; --i) bytes.push_back((id >> (i * 8)) & 255);
            packet->insertAtBack(makeShared<BytesChunk>(bytes));
            a->setMessageLengthField(68 + length);
        }
        packet->addTag<MacAddressReq>()->setDestAddress(GPTP_MULTICAST_ADDRESS);
        packet->insertAtFront(a);
        sendPacketToNic(packet, *masterPortIds.begin());
        scheduleAt(simTime() + announceInterval, announceTimer);
    }
  public:
    virtual ~AnnouncingGptp() { cancelAndDelete(announceTimer); }
};
Define_Module(AnnouncingGptp);
}
