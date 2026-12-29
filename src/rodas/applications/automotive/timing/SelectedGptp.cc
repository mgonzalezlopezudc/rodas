// SPDX-License-Identifier: LGPL-3.0-or-later
#include <algorithm>
#include <array>
#include <sstream>
#include <tuple>
#include <vector>
#include "inet/linklayer/ieee8021as/Gptp.h"
#include "inet/linklayer/common/InterfaceTag_m.h"
#include "inet/networklayer/common/NetworkInterface.h"

namespace rodas {
using namespace inet;

// Experimental end-station adapter: it does not transmit or decode Announce.
class SelectedGptp : public Gptp
{
    struct Candidate {
        int interfaceId = -1;
        bool valid = false;
        simtime_t expires;
        std::array<unsigned long long, 9> vector{};
    };
    struct Injection { simtime_t at, lifetime; int port; std::array<unsigned long long, 9> vector; };
    std::array<Candidate, 2> candidates;
    std::vector<Injection> injections;
    size_t next = 0;
    cMessage *timer = nullptr;
    int selected = -1;
    simsignal_t selectedSignal = registerSignal("selectedPort");
    simsignal_t syncSignal = registerSignal("observedFollowUpPort");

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
        if (best == selected) return;
        if (slavePortId != -1) subscribePort(slavePortId, false);
        // Selection changes are restricted to quiescent instants in this profile.
        if (syncReceiverProcess.state != SyncReceiverProcess::State::INITIALIZED)
            throw cRuntimeError("selection changed during a gPTP exchange");
        selected = best;
        slavePortId = best < 0 ? -1 : candidates[best].interfaceId;
        if (slavePortId != -1) subscribePort(slavePortId, true);
        previousSourceTime = previousLocalTime = -1;
        previousCorrectedResponderEventTimestamp = previousPdelayRespEventIngressTimestamp = -1;
        // No peer-delay requests run here. The servo requires a nonnegative estimate.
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
    virtual void initialize(int stage) override {
        Gptp::initialize(stage);
        if (stage == INITSTAGE_LOCAL) {
            timer = new cMessage("injectedAnnounce");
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
            emit(selectedSignal, 0L); reschedule();
        }
    }
    virtual void handleMessage(cMessage *msg) override {
        if (msg == timer) {
            while (next < injections.size() && injections[next].at == simTime()) {
                auto& v = injections[next++]; auto& c = candidates[v.port];
                c.valid = true; c.vector = v.vector; c.expires = simTime() + v.lifetime;
            }
            choose(); reschedule();
        }
        // This profile deliberately disables peer delay; no request can straddle a switch.
        else if (msg == pdelayTimer) scheduleClockEventAfter(pdelayInterval, pdelayTimer);
        else {
            if (msg != pdelayTimer && msg != syncTimer) {
                auto packet = check_and_cast<Packet *>(msg);
                if (packet->getTag<InterfaceInd>()->getInterfaceId() == slavePortId &&
                    packet->peekAtFront<GptpBase>()->getMessageType() == GPTPTYPE_FOLLOW_UP)
                    emit(syncSignal, (long)(selected + 1));
            }
            Gptp::handleMessage(msg);
        }
    }
  public:
    virtual ~SelectedGptp() { cancelAndDelete(timer); }
};
Define_Module(SelectedGptp);
}
