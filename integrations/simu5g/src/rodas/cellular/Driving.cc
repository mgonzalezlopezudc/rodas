// SPDX-License-Identifier: LGPL-3.0-or-later

#include <algorithm>
#include <array>
#include <cmath>
#include <deque>
#include <iomanip>
#include <memory>
#include <sstream>

#include "inet/common/ModuleAccess.h"
#include "inet/common/packet/Packet.h"
#include "inet/common/packet/chunk/BytesChunk.h"
#include "inet/networklayer/common/L3AddressResolver.h"
#include "inet/transportlayer/contract/udp/UdpSocket.h"
#include "rodas/mobility/sumo/SumoMobility.h"

namespace inet {

namespace driving {

// UE indices follow the original braking experiment. The final two streams
// are independent observations of the middle car, with known association.
enum Source { FRONT, REAR, MIDDLE, FRONT_SENSOR, REAR_SENSOR, NUM_STREAMS };
enum Mode { RELEASE, PREDECESSOR, LEADER_AND_PREDECESSOR, RISK, YIELD, PROCEED };

struct Track {
    int source = -1;
    double time = -1, x = 0, y = 0, vx = 0, vy = 0, ax = 0;

    double speed() const { return std::hypot(vx, vy); }
    double predictedX() const { return x + vx * (simTime().dbl() - time); }
    double predictedY() const { return y + vy * (simTime().dbl() - time); }
};

struct Session {
    std::array<Track, NUM_STREAMS> tracks;
    int reservation = -1;
};

struct Checkpoint : cMessage {
    std::unique_ptr<Session> state;
    Checkpoint() : cMessage("drivingCheckpoint") {}
};

static std::istringstream payload(Packet *packet)
{
    auto chunk = packet->peekDataAsBytes();
    const auto& bytes = chunk->getBytes();
    return std::istringstream(std::string(bytes.begin(), bytes.end()));
}

class Endpoint : public cSimpleModule, public UdpSocket::ICallback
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
            socket.bind(par("port"));
    }

    void transmit(const char *name, const std::string& address, const std::string& data)
    {
        std::vector<uint8_t> bytes(data.begin(), data.end());
        auto packet = new Packet(name, makeShared<BytesChunk>(bytes));
        socket.sendTo(packet, L3AddressResolver().resolve(address.c_str()), par("port"));
    }

    void socketErrorArrived(UdpSocket *, Indication *indication) override { delete indication; }
    void socketClosed(UdpSocket *) override {}
};

} // namespace driving

using namespace driving;

class DrivingMec : public Endpoint
{
    std::unique_ptr<Session> session;
    std::deque<Track> queue;
    cMessage *service = nullptr;
    opp_component_ptr<DrivingMec> nextSite;
    bool redirected = false;
    simtime_t maxAge;

    bool fresh(const Track& track) const
    {
        return track.time >= 0 && SimTime(track.time) <= simTime() && SimTime(track.time) + maxAge > simTime();
    }

    void advise(int recipient, Mode mode, double target, double oldest)
    {
        // The entire command expires with its oldest input, even during
        // downlink delivery. Production time orders commands across sites.
        std::ostringstream data;
        data << std::setprecision(17) << simTime().dbl() << ' ' << (SimTime(oldest) + maxAge).dbl()
             << ' ' << recipient << ' ' << mode << ' ' << target;
        transmit("drivingAdvice", "ue[" + std::to_string(recipient) + "]", data.str());
    }

    void platoon(const Track& ego)
    {
        if (ego.source != MIDDLE && ego.source != REAR)
            return;
        const auto& preceding = session->tracks[ego.source == MIDDLE ? FRONT : MIDDLE];
        const auto& leader = session->tracks[FRONT];
        if (!fresh(preceding))
            return;
        const double spacing = preceding.predictedX() - ego.predictedX();
        if (spacing <= 0)
            return;
        const double error = spacing - par("standstillSpacing").doubleValue() - par("headway").doubleValue() * ego.speed();
        emit(registerSignal("spacingError"), error);
        const double preview = par("predictionTime").doubleValue();
        double feedforward = preceding.vx + preview * preceding.ax;
        auto oldest = std::min(ego.time, preceding.time);
        Mode mode = PREDECESSOR;
        if (ego.source == REAR && par("useLeader").boolValue() && fresh(leader)) {
            feedforward = (feedforward + leader.vx + preview * leader.ax) / 2;
            oldest = std::min(oldest, leader.time);
            mode = LEADER_AND_PREDECESSOR;
        }
        advise(ego.source, mode, std::max(0.0, feedforward + error / par("correctionTime").doubleValue()), oldest);
    }

    void fusion(const Track& ego)
    {
        if (ego.source != REAR)
            return;
        int n = 0;
        double x = 0, y = 0, vx = 0, vy = 0, oldest = ego.time;
        for (auto source : {FRONT_SENSOR, REAR_SENSOR}) {
            const auto& track = session->tracks[source];
            if (fresh(track)) {
                x += track.predictedX();
                y += track.predictedY();
                vx += track.vx;
                vy += track.vy;
                oldest = std::min(oldest, track.time);
                ++n;
            }
        }
        emit(registerSignal("observerCount"), static_cast<long>(n));
        if (n == 0)
            return;
        emit(registerSignal("fusedX"), x / n);
        const double dx = x / n - ego.predictedX(), dy = y / n - ego.predictedY();
        const double dvx = vx / n - ego.vx, dvy = vy / n - ego.vy;
        const double vv = dvx * dvx + dvy * dvy;
        const double t = vv > 1e-9 ? -(dx * dvx + dy * dvy) / vv : 0;
        const bool risk = t >= 0 && t <= par("horizon").doubleValue() &&
                std::hypot(dx + t * dvx, dy + t * dvy) <= par("missDistance").doubleValue();
        advise(REAR, risk ? RISK : RELEASE, 0, oldest);
    }

    void coordinate(bool merge)
    {
        const auto& main = session->tracks[REAR];
        const auto& side = session->tracks[MIDDLE];
        if (!fresh(main) || !fresh(side))
            return;
        // The main lane runs east. The side lane runs south at the crossing
        // and joins the eastbound lane from the southwest in the merge.
        const double dx = par("conflictX").doubleValue() - side.predictedX();
        const double dy = side.predictedY() - par("conflictY").doubleValue();
        const double sideDistance = merge ? std::copysign(std::hypot(dx, dy), dx) : dy;
        const double mainDistance = par("conflictX").doubleValue() - main.predictedX();
        const double mainEta = mainDistance / std::max(0.1, main.speed());
        const double sideEta = sideDistance / std::max(0.1, side.speed());
        const double separation = par("separation").doubleValue();
        const double clearance = par("clearance").doubleValue();
        auto& winner = session->reservation;
        if (winner == -1 && std::min(mainDistance, sideDistance) > 0 &&
            std::abs(mainEta - sideEta) < separation && std::min(mainEta, sideEta) <= par("horizon").doubleValue()) {
            winner = mainEta <= sideEta ? REAR : MIDDLE;
            emit(registerSignal("reservation"), static_cast<long>(winner));
        }
        if (winner == -1)
            return;
        const double remaining = winner == REAR ? mainDistance : sideDistance;
        const double otherDistance = winner == REAR ? sideDistance : mainDistance;
        const int other = winner == REAR ? MIDDLE : REAR;
        const double oldest = std::min(main.time, side.time);
        if (remaining <= -clearance || otherDistance <= 0) {
            advise(other, RELEASE, 0, oldest);
            winner = -1;
            emit(registerSignal("reservation"), -1L);
            return;
        }
        // No acceleration or traffic-rule override for the selected vehicle.
        const double wait = std::max(0.0, winner == REAR ? mainEta : sideEta) + separation;
        advise(winner, PROCEED, 0, oldest);
        advise(other, YIELD, std::max(0.0, otherDistance - clearance) / wait, oldest);
    }

    void migrate()
    {
        auto checkpoint = new Checkpoint();
        if (par("keepState").boolValue())
            checkpoint->state = std::move(session);
        else
            session.reset();
        redirected = true;
        emit(registerSignal("migrationStarted"), 1L);
        for (const auto& pending : queue)
            emit(registerSignal("serviceDrop"), static_cast<long>(pending.source));
        queue.clear();
        sendDirect(checkpoint, par("migrationDelay"), SIMTIME_ZERO, nextSite->gate("checkpoint"));
    }

    void process(const Track& report)
    {
        auto& track = session->tracks[report.source];
        if (!fresh(report) || report.time <= track.time) {
            emit(registerSignal("serviceDrop"), static_cast<long>(report.source));
            return;
        }
        track = report;
        emit(registerSignal("processedSource"), static_cast<long>(report.source));
        const auto function = par("functionName").stdstringValue();
        if (function == "platoon")
            platoon(report);
        else if (function == "fusion")
            fusion(report);
        else if (report.source == MIDDLE || report.source == REAR)
            coordinate(function == "merge");
        if (nextSite && report.source == FRONT && report.x >= par("boundaryX").doubleValue())
            migrate();
    }

  protected:
    void initialize(int stage) override
    {
        Endpoint::initialize(stage);
        if (stage == INITSTAGE_LOCAL) {
            for (auto name : {"maxAge", "serviceTime", "headway", "standstillSpacing", "correctionTime",
                              "predictionTime", "horizon", "missDistance", "separation", "clearance", "migrationDelay"})
                if (!std::isfinite(par(name).doubleValue()) || par(name).doubleValue() <= 0)
                    throw cRuntimeError("Invalid driving parameter %s", name);
            maxAge = par("maxAge");
            if (par("capacity").intValue() < 1)
                throw cRuntimeError("Invalid driving queue capacity");
            service = new cMessage("drivingService");
            if (!par("nextSite").stdstringValue().empty()) {
                nextSite = getModuleFromPar<DrivingMec>(par("nextSite"), this);
                if (par("standby").boolValue() || !nextSite->par("standby").boolValue())
                    throw cRuntimeError("The driving service must move from the active to the standby site");
            }
        }
    }

    void handleMessage(cMessage *msg) override
    {
        if (msg == service) {
            Track report = queue.front();
            queue.pop_front();
            process(report);
            if (!queue.empty())
                scheduleAfter(par("serviceTime"), service);
        }
        else if (msg->arrivedOn("checkpoint")) {
            std::unique_ptr<Checkpoint> transfer(check_and_cast<Checkpoint *>(msg));
            if (session || !par("standby").boolValue())
                throw cRuntimeError("Unexpected driving session transfer");
            session = transfer->state ? std::move(transfer->state) : std::make_unique<Session>();
            long restored = 0;
            for (const auto& track : session->tracks)
                if (fresh(track))
                    ++restored;
            emit(registerSignal("restoredTracks"), restored);
            emit(registerSignal("serviceStarted"), 1L);
        }
        else
            socket.processMessage(msg);
    }

    void socketDataArrived(UdpSocket *, Packet *packet) override
    {
        std::unique_ptr<Packet> owned(packet);
        Track r;
        auto data = payload(packet);
        if (!(data >> r.source >> r.time >> r.x >> r.y >> r.vx >> r.vy >> r.ax) ||
            r.source < 0 || r.source >= NUM_STREAMS || !std::isfinite(r.time) ||
            !std::isfinite(r.x) || !std::isfinite(r.y) || !std::isfinite(r.vx) ||
            !std::isfinite(r.vy) || !std::isfinite(r.ax) || !fresh(r) ||
            redirected || (!session && par("standby").boolValue()) ||
            queue.size() >= static_cast<size_t>(par("capacity").intValue())) {
            emit(registerSignal("serviceDrop"), static_cast<long>(r.source));
            return;
        }
        if (!session) {
            session = std::make_unique<Session>();
            emit(registerSignal("serviceStarted"), 1L);
        }
        queue.push_back(r);
        if (!service->isScheduled())
            scheduleAfter(par("serviceTime"), service);
    }

  public:
    std::string destination() const
    {
        const auto host = redirected ? nextSite->getParentModule() : getParentModule();
        return std::string(host->getFullName()) + ".virtualisationInfrastructure";
    }

    ~DrivingMec() override { cancelAndDelete(service); }
};

Define_Module(DrivingMec);

class DrivingClient : public Endpoint
{
    opp_component_ptr<SumoMobility> mobility, observed;
    opp_component_ptr<DrivingMec> directory;
    cMessage *tick = nullptr, *expiry = nullptr;
    simtime_t lastAdvice = -1;
    bool active = false;
    int id = -1;

    void report(int source, SumoMobility *subject, double bias = 0)
    {
        const auto& p = subject->getCurrentPosition();
        const auto& v = subject->getCurrentVelocity();
        std::ostringstream data;
        data << std::setprecision(17) << source << ' ' << simTime().dbl() << ' ' << p.x + bias << ' '
             << p.y << ' ' << v.x << ' ' << v.y << ' ' << subject->getCurrentAcceleration().x;
        transmit("drivingReport", directory->destination(), data.str());
        emit(registerSignal("reportSent"), static_cast<long>(source));
    }

    void observe()
    {
        const auto a = mobility->getCurrentPosition();
        const auto b = observed->getCurrentPosition();
        if (a.distance(b) > par("sensorRange").doubleValue())
            return;
        // Closest point on the finite sight line to the circular obstacle.
        const Coord centre(par("obstacleX"), par("obstacleY"), 0);
        const auto segment = b - a;
        const double t = (segment * segment) == 0 ? 0 :
                std::clamp((centre - a) * segment / (segment * segment), 0.0, 1.0);
        const double radius = par("obstacleRadius").doubleValue();
        if (radius > 0 && centre.distance(a + segment * t) <= radius)
            emit(registerSignal("occluded"), 1L);
        else
            report(id == FRONT ? FRONT_SENSOR : REAR_SENSOR, observed.get(), par("observationBiasX"));
    }

    void release()
    {
        if (active) {
            mobility->releaseSpeedLimit(this);
            active = false;
            emit(registerSignal("controlReleased"), 1L);
        }
    }

  protected:
    void initialize(int stage) override
    {
        Endpoint::initialize(stage);
        if (stage == INITSTAGE_LOCAL) {
            id = getParentModule()->getIndex();
            directory = getModuleFromPar<DrivingMec>(par("directory"), this);
            mobility = getModuleFromPar<SumoMobility>(par("mobilityModule"), this);
            if (!par("observedModule").stdstringValue().empty())
                observed = getModuleFromPar<SumoMobility>(par("observedModule"), this);
            if (id < FRONT || id > MIDDLE || (observed && id == MIDDLE) ||
                par("interval").doubleValue() <= 0 || par("sensorRange").doubleValue() <= 0 ||
                par("obstacleRadius").doubleValue() < 0 ||
                par("silenceStart").doubleValue() > par("silenceEnd").doubleValue())
                throw cRuntimeError("Invalid driving client or sensor parameters");
            tick = new cMessage("drivingSample");
            tick->setSchedulingPriority(1); // Sample after the SUMO step at the same time.
            expiry = new cMessage("expireDrivingAdvice");
            if (par("enabled").boolValue())
                scheduleAfter(par("interval"), tick);
        }
    }

    void handleMessage(cMessage *msg) override
    {
        if (msg == tick) {
            if (mobility->hasLiveSample() && (simTime() < par("silenceStart") || simTime() >= par("silenceEnd"))) {
                report(id, mobility.get());
                if (observed && observed->hasLiveSample())
                    observe();
            }
            scheduleAfter(par("interval"), tick);
        }
        else if (msg == expiry)
            release();
        else
            socket.processMessage(msg);
    }

    void socketDataArrived(UdpSocket *, Packet *packet) override
    {
        std::unique_ptr<Packet> owned(packet);
        auto data = payload(packet);
        double time, until, target;
        int recipient, mode;
        if (!(data >> time >> until >> recipient >> mode >> target) || recipient != id ||
            mode < RELEASE || mode > PROCEED || !std::isfinite(time) || !std::isfinite(until) ||
            !std::isfinite(target) || target < 0 || SimTime(time) <= lastAdvice ||
            SimTime(time) > simTime() || SimTime(until) <= simTime() || !mobility->hasLiveSample()) {
            emit(registerSignal("commandRejected"), 1L);
            return;
        }
        lastAdvice = SimTime(time);
        emit(registerSignal("controlMode"), static_cast<long>(mode));
        cancelEvent(expiry);
        if (mode == RELEASE || mode == PROCEED)
            release();
        else {
            target = std::min(target, mobility->getMaxSpeed());
            mobility->requestSpeedLimit(this, target);
            active = true;
            scheduleAt(SimTime(until), expiry);
            emit(registerSignal("speedCommand"), target);
        }
    }

  public:
    ~DrivingClient() override
    {
        cancelAndDelete(tick);
        cancelAndDelete(expiry);
    }
};

Define_Module(DrivingClient);

} // namespace inet
