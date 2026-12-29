// SPDX-License-Identifier: LGPL-3.0-or-later

#include <algorithm>
#include <cmath>
#include <deque>
#include <iomanip>
#include <memory>
#include <sstream>
#include <vector>

#include "inet/common/ModuleAccess.h"
#include "inet/common/packet/Packet.h"
#include "inet/common/packet/chunk/BytesChunk.h"
#include "inet/networklayer/common/L3AddressResolver.h"
#include "inet/transportlayer/contract/udp/UdpSocket.h"
#include "rodas/mobility/sumo/SumoMobility.h"

namespace inet {

// Private experimental wire format: timestamp, destination index, position and velocity.
struct CooperationReport {
    double time, x, y, vx, vy;
    int destination;
};

static bool readReport(Packet *packet, CooperationReport& r)
{
    const auto chunk = packet->peekDataAsBytes();
    const auto& bytes = chunk->getBytes();
    std::istringstream input(std::string(bytes.begin(), bytes.end()));
    if (!(input >> r.time >> r.destination >> r.x >> r.y >> r.vx >> r.vy))
        return false;
    return std::isfinite(r.time) && std::isfinite(r.x) && std::isfinite(r.y) &&
        std::isfinite(r.vx) && std::isfinite(r.vy) && (r.destination == 1 || r.destination == 2);
}

static bool fresh(const CooperationReport& r, double maxAge)
{
    return r.time >= 0 && r.time <= simTime().dbl() && simTime() - SimTime(r.time) < SimTime(maxAge);
}

class CooperationBase : public cSimpleModule, public UdpSocket::ICallback
{
  protected:
    UdpSocket socket;
    int numInitStages() const override { return NUM_INIT_STAGES; }
    void initialize(int stage) override
    {
        if (stage == INITSTAGE_LOCAL) {
            socket.setOutputGate(gate("socketOut"));
            socket.setCallback(this);
        }
        else if (stage == INITSTAGE_APPLICATION_LAYER)
            socket.bind(par("localPort"));
    }

    void handleMessage(cMessage *msg) override { socket.processMessage(msg); }
    void socketErrorArrived(UdpSocket *, Indication *indication) override { delete indication; }
    void socketClosed(UdpSocket *) override {}
    void sendPacket(Packet *packet, const char *address)
    {
        socket.sendTo(packet, L3AddressResolver().resolve(address), par("destPort"));
    }
};

class CooperationClient : public CooperationBase
{
    opp_component_ptr<SumoMobility> mobility, observed;
    cMessage *timer = nullptr;
    cMessage *expiry = nullptr;
    simtime_t lastReport = -1;
    bool active = false;
  protected:
    void initialize(int stage) override
    {
        CooperationBase::initialize(stage);
        if (stage == INITSTAGE_LOCAL) {
            for (auto name : {"interval", "maxAge", "sensorRange", "horizon", "missDistance", "headway", "standstillGap", "gain"}) {
                const double value = par(name).doubleValue();
                if (!std::isfinite(value) || value <= 0)
                    throw cRuntimeError("Invalid cooperation parameter %s", name);
            }
            mobility = getModuleFromPar<SumoMobility>(par("mobilityModule"), this);
            if (!par("observedModule").stdstringValue().empty())
                observed = getModuleFromPar<SumoMobility>(par("observedModule"), this);
            expiry = new cMessage("withdraw speed limit");
            if (par("sendReports").boolValue()) {
                timer = new cMessage("cooperationTick");
                scheduleAfter(par("interval"), timer);
            }
        }
    }

    void release()
    {
        if (active && mobility) {
            mobility->releaseSpeedLimit(this);
            active = false;
            emit(registerSignal("controlReleased"), 1L);
        }
    }

    void handleMessage(cMessage *msg) override
    {
        if (msg == expiry) {
            release();
            return;
        }
        if (msg != timer) {
            CooperationBase::handleMessage(msg);
            return;
        }
        if (mobility->hasLiveSample()) {
            auto subject = observed ? observed.get() : mobility.get();
            // Ideal circular sensor: no occlusion, noise, or missed detection.
            if (subject->hasLiveSample() && subject->getCurrentPosition().distance(mobility->getCurrentPosition()) <= par("sensorRange").doubleValue()) {
                auto p = subject->getCurrentPosition();
                auto v = subject->getCurrentVelocity();
                std::ostringstream data;
                data << std::setprecision(17) << simTime().dbl() << ' ' << par("reportDestination").intValue()
                     << ' ' << p.x << ' ' << p.y << ' ' << v.x << ' ' << v.y;
                auto text = data.str();
                std::vector<uint8_t> bytes(text.begin(), text.end());
                sendPacket(new Packet("cooperationReport", makeShared<BytesChunk>(bytes)), par("destAddress"));
                emit(registerSignal("reportSent"), 1L);
            }
        }
        scheduleAfter(par("interval"), timer);
    }

    void socketDataArrived(UdpSocket *, Packet *packet) override
    {
        std::unique_ptr<Packet> owned(packet);
        CooperationReport r;
        if (!readReport(packet, r) || !fresh(r, par("maxAge").doubleValue()) || r.destination != getParentModule()->getIndex() ||
            SimTime(r.time) <= lastReport || !mobility->hasLiveSample()) {
            emit(registerSignal("reportDropped"), 1L);
            return;
        }
        emit(registerSignal("reportReceived"), 1L);
        lastReport = SimTime(r.time);
        cancelEvent(expiry);
        auto p = mobility->getCurrentPosition();
        auto v = mobility->getCurrentVelocity();
        double age = simTime().dbl() - r.time;
        double dx = r.x + age * r.vx - p.x, dy = r.y + age * r.vy - p.y;
        double target;
        if (par("perception").boolValue()) {
            // Relative constant-velocity closest approach, based only on the
            // received observation and this vehicle's own mobility sample.
            double dvx = r.vx - v.x, dvy = r.vy - v.y, vv = dvx * dvx + dvy * dvy;
            double t = vv > 1e-9 ? -(dx * dvx + dy * dvy) / vv : -1;
            double miss = std::hypot(dx + t * dvx, dy + t * dvy);
            bool risk = t >= 0 && t <= par("horizon").doubleValue() && miss <= par("missDistance").doubleValue();
            emit(registerSignal("risk"), risk ? 1L : 0L);
            if (!risk) {
                release();
                return;
            }
            target = 0;
        }
        else {
            double speed = std::hypot(v.x, v.y), leadSpeed = std::hypot(r.vx, r.vy);
            // The configured sender is the immediate predecessor, not a
            // geometric search through the SUMO ground-truth snapshot.
            double gap = std::hypot(dx, dy);
            double desired = par("standstillGap").doubleValue() + par("headway").doubleValue() * speed;
            target = std::max(0.0, leadSpeed + par("gain").doubleValue() * (gap - desired));
        }
        target = std::min(target, mobility->getMaxSpeed());
        mobility->requestSpeedLimit(this, target);
        active = true;
        // A report may have spent most of its validity interval in the MEC queue.
        scheduleAt(lastReport + par("maxAge"), expiry);
        emit(registerSignal("speedCommand"), target);
    }
  public:
    ~CooperationClient() override
    {
        cancelAndDelete(timer);
        cancelAndDelete(expiry);
    }
};

Define_Module(CooperationClient);

class CooperationMec : public CooperationBase
{
    std::deque<std::pair<Packet *, simtime_t>> queue;
    cMessage *service = nullptr;

  protected:
    void initialize(int stage) override
    {
        CooperationBase::initialize(stage);
        if (stage == INITSTAGE_LOCAL) {
            if (par("processingDelay").doubleValue() <= 0 || par("maxAge").doubleValue() <= 0 || par("capacity").intValue() < 1)
                throw cRuntimeError("Invalid MEC queue parameters");
            service = new cMessage("cooperationService");
        }
    }

    void handleMessage(cMessage *msg) override
    {
        if (msg != service) {
            CooperationBase::handleMessage(msg);
            return;
        }
        auto entry = queue.front();
        queue.pop_front();
        emit(registerSignal("queueWait"), (simTime() - entry.second - SimTime(par("processingDelay").doubleValue())).dbl());
        CooperationReport report;
        if (!readReport(entry.first, report) || !fresh(report, par("maxAge").doubleValue())) {
            emit(registerSignal("queueDropped"), 1L);
            delete entry.first;
        }
        else {
            sendPacket(entry.first, report.destination == 1 ? "ue[1]" : "ue[2]");
            emit(registerSignal("reportRelayed"), 1L);
        }
        if (!queue.empty())
            scheduleAfter(par("processingDelay"), service);
    }

    void socketDataArrived(UdpSocket *, Packet *packet) override
    {
        CooperationReport report;
        if (!readReport(packet, report) || !fresh(report, par("maxAge").doubleValue()) ||
            queue.size() >= static_cast<size_t>(par("capacity").intValue())) {
            emit(registerSignal("queueDropped"), 1L);
            delete packet;
            return;
        }
        auto copy = new Packet("queuedCooperationReport", packet->peekData());
        delete packet;
        queue.emplace_back(copy, simTime());
        emit(registerSignal("reportQueued"), 1L);
        if (!service->isScheduled())
            scheduleAfter(par("processingDelay"), service);
    }

  public:
    ~CooperationMec() override
    {
        cancelAndDelete(service);
        for (auto& entry : queue)
            delete entry.first;
    }
};

Define_Module(CooperationMec);

} // namespace inet
