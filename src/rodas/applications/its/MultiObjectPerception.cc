// SPDX-License-Identifier: LGPL-3.0-or-later
#include <algorithm>
#include <cmath>
#include <memory>

#include "inet/common/ModuleAccess.h"
#include "inet/common/SimpleModule.h"
#include "inet/mobility/contract/IMobility.h"
#include "rodas/applications/its/CrossingTracks.h"
#include "rodas/mobility/sumo/SumoMobility.h"
#include "rodas/mobility/sumo/SumoScenarioManager.h"
#include "rodas/networklayer/geonetworking/GeoNetworkingReq_m.h"
#include "rodas/networklayer/geonetworking/ItsPosition.h"
#include "rodas/transportlayer/contract/btp/BtpPortTag_m.h"
#include "rodas/transportlayer/contract/btp/BtpSocket.h"

namespace inet {

using namespace its::cpm;

class MultiObjectPerception : public SimpleModule, public BtpSocket::ICallback, public cListener
{
    BtpSocket socket;
    opp_component_ptr<ItsPosition> position;
    opp_component_ptr<SumoScenarioManager> manager;
    opp_component_ptr<cModule> steps;
    opp_component_ptr<IMobility> mobility;
    opp_component_ptr<SumoMobility> car;
    std::map<std::string, Track> tracks;
    // Retain full precision until the copy is expressed relative to the
    // transmitting station. The inclusion history stays in the scene frame.
    std::map<uint16_t, Coord> centres;
    ObjectIds ids;
    ObservationHistory history;
    CrossingTracks receiver;
    Association policy;
    cMessage *generate = nullptr, *release = nullptr;
    simtime_t nextSample, maxAge;
    int64_t nextSensorMs = 0;
    uint32_t station = 0;
    bool warned = false;

    int numInitStages() const override { return NUM_INIT_STAGES; }
    void initialize(int stage) override
    {
        SimpleModule::initialize(stage);
        if (stage != INITSTAGE_LAST)
            return;
        manager = getModuleFromPar<SumoScenarioManager>(par("managerModule"), this);
        mobility = getModuleFromPar<IMobility>(par("mobilityModule"), this);
        position = getModuleFromPar<ItsPosition>(par("positionModule"), this);
        maxAge = par("maxAge");
        nextSample = par("sampleStart");
        if (!par("useCpm") || par("port").intValue() != 2009 || !manager->par("observePedestrians").boolValue() ||
            par("stationId").intValue() < 0 || par("stationId").intValue() > UINT32_MAX ||
            par("budget").intValue() <= 0 || par("budget").intValue() > 1394 ||
            par("range").doubleValue() <= 0 || par("range").doubleValue() > 409.5 ||
            par("positionStddev").doubleValue() < 0 || par("occluderRadius").doubleValue() < 0 ||
            par("missProbability").doubleValue() < 0 || par("missProbability").doubleValue() > 1 ||
            par("fieldOfView").doubleValue() <= 0 || par("fieldOfView").doubleValue() > 360 ||
            par("matchDistance").doubleValue() < 0 || par("matchSpeed").doubleValue() < 0 ||
            par("transmissionDelay").doubleValue() <= 0 || par("transmissionDelay").doubleValue() >= par("sampleInterval").doubleValue() ||
            par("horizon").doubleValue() <= 0 || par("maxLateral").doubleValue() < 0 || par("separation").doubleValue() < 0 ||
            par("deliveryDelay").doubleValue() < 0 || par("secondDelay").doubleValue() < 0 ||
            nextSample < SIMTIME_ZERO || maxAge <= SIMTIME_ZERO || par("sensorStop").doubleValue() <= nextSample.dbl())
            throw cRuntimeError("Invalid multi-object CPM configuration");
        station = par("stationId").intValue();
        auto mode = par("association").stdstringValue();
        if (mode != "separate" && mode != "freshest" && mode != "average")
            throw cRuntimeError("Invalid association policy");
        policy = mode == "separate" ? Association::SEPARATE : mode == "average" ? Association::AVERAGE : Association::FRESHEST;
        if (par("receiver")) {
            car = check_and_cast<SumoMobility *>(mobility.get());
            release = new cMessage("releaseCrossingBrake");
        }
        if (par("transmit"))
            generate = new cMessage("generateCrossingCpm");
        socket.setOutputGate(gate("lowerLayerOut"));
        socket.setCallback(this);
        socket.bind(2009);
        steps = manager->getParentModule();
        steps->subscribe(SumoScenarioManager::stepCompletedSignal, this);
    }

    bool visible(Coord target) const
    {
        Coord from = mobility->getCurrentPosition(), ray = target - from;
        if (ray.length() > par("range").doubleValue() || par("sensorBlocked"))
            return false;
        Coord axis = mobility->getCurrentAngularPosition().rotate(Coord::X_AXIS);
        if (ray.x * axis.x + ray.y * axis.y < ray.length() * cos(par("fieldOfView").doubleValue() * M_PI / 360))
            return false;
        const auto& vehicles = manager->getSnapshot().vehicles;
        auto it = vehicles.find(par("occluderId").stdstringValue());
        if (!par("occlusion") || it == vehicles.end() || ray.length() == 0)
            return true;
        double yaw = (90 - it->second.heading) * M_PI / 180;
        Coord centre = it->second.position - Coord(cos(yaw), sin(yaw), 0) * 3 - from;
        double u = std::clamp((centre.x * ray.x + centre.y * ray.y) / (ray.x * ray.x + ray.y * ray.y), 0., 1.);
        return (centre - ray * u).length() > par("occluderRadius").doubleValue();
    }

    void sample()
    {
        // Draw before visibility tests, even in the ideal control. Each sensor
        // has separate noise, miss and identifier streams in the scenario.
        auto now = position->getTimestamp();
        ids.expire(now);
        centres.clear();
        std::set<std::string> seen;
        auto detect = [&](const std::string& name, Kind kind, Coord p, double speed, double heading) {
            double dx = normal(0, 1, 1);
            double dy = normal(0, 1, 1);
            double draw = uniform(0, 1, 2);
            bool inView = visible(p);
            bool found = inView && draw >= par("missProbability").doubleValue();
            EV_INFO << "Sensor " << name << " " << inView << " " << found << endl;
            if (!found)
                return;
            seen.insert(name);
            p += Coord(dx, dy, 0) * par("positionStddev").doubleValue();
            auto [it, fresh] = tracks.try_emplace(name);
            auto& track = it->second;
            Object o;
            o.id = fresh ? ids.allocate(now, getRNG(3)) : track.current.id;
            ids.retain(o.id, now);
            centres[o.id] = p;
            o.kind = kind;
            o.eastCm = std::lround(100 * p.x);
            o.northCm = std::lround(100 * p.y);
            o.speedCms = std::lround(speed * 100);
            o.directionDecideg = (4500 - std::lround(heading * 10)) % 3600;
            track.observe(o, now, 1, true);
            EV_INFO << "Detection " << name << " " << o.id << " " << o.eastCm << " " << o.northCm << endl;
            emit(registerSignal("observed"), long(o.id));
            if (car)
                accept(station, o, simTime(), p);
        };
        for (const auto& [name, s] : manager->getSnapshot().pedestrians.samples)
            detect(name, Kind::PEDESTRIAN, s.position, s.speed, s.heading);
        if (par("scriptedTargets")) {
            detect("bike", Kind::CYCLIST, Coord(32 + 2 * simTime().dbl(), 72, 0), 2, 90);
            detect("parked", Kind::CAR, Coord(40, 76, 0), 0, 90);
        }
        for (auto it = tracks.begin(); it != tracks.end(); )
            if (!seen.count(it->first))
                it = tracks.erase(it);
            else
                ++it;
        if (generate && !tracks.empty())
            scheduleAfter(par("transmissionDelay"), generate);
        if (car && !seen.empty())
            evaluate();
    }

    void submit()
    {
        auto fix = position->sample();
        auto now = fix.timestamp;
        auto selected = selectTracks(tracks, now);
        Report report;
        report.timeMs = now;
        report.station = station;
        report.reference = its::ReferencePosition::fromGeographic(fix.geographicPosition);
        if (dynamic_cast<SumoMobility *>(mobility.get())) {
            auto axis = mobility->getCurrentAngularPosition().rotate(Coord::X_AXIS);
            report.orientationDecideg = (3600 + std::lround(1800 * atan2(axis.x, axis.y) / M_PI)) % 3600;
        }
        if (now >= nextSensorMs)
            report.sensorRadiusDm = std::lround(10 * par("range").doubleValue());
        if (selected.empty() && report.sensorRadiusDm < 0)
            return;
        report.totalObjects = tracks.size();
        for (auto track : selected) {
            auto o = track->current;
            if (now - track->sampleMs > 2047)
                throw cRuntimeError("CPM observation outside exact delta range");
            o.deltaMs = track->sampleMs - now;
            Coord offset = centres.at(o.id) - fix.scenePosition;
            o.eastCm = std::lround(100 * offset.x);
            o.northCm = std::lround(100 * offset.y);
            report.objects.push_back(o);
        }
        if (par("reverseList"))
            std::reverse(report.objects.begin(), report.objects.end());
        auto pieces = assemble(report, par("budget").intValue());
        if (par("reverseList") && pieces.size() != 1)
            throw cRuntimeError("List order control requires one segment");
        for (auto track : selected) {
            track->last = track->current;
            track->sentMs = now;
        }
        if (report.sensorRadiusDm >= 0)
            nextSensorMs = now + 1000;
        int index = 0;
        for (const auto& bytes : pieces) {
            ++index;
            std::string hex;
            for (auto byte : bytes)
                hex += opp_stringf("%02x", unsigned(byte));
            EV_INFO << "Encoded " << hex << endl;
            if (par("fixedDelivery") && index == 2 && par("dropSecond"))
                continue;
            auto packet = new Packet("CPM", makeShared<BytesChunk>(bytes));
            emit(registerSignal("submitted"), long(index));
            if (par("fixedDelivery")) {
                auto dest = getModuleFromPar<cModule>(par("fixedReceiver"), this)->gate("replay");
                simtime_t delay = par(index == 2 ? "secondDelay" : "deliveryDelay");
                if (par("reverseDelivery"))
                    delay += SimTime(pieces.size() - index, SIMTIME_MS);
                if (index == 2 && par("duplicateSecond"))
                    sendDirect(packet->dup(), delay, 0, dest);
                sendDirect(packet, delay, 0, dest);
            }
            else {
                auto req = packet->addTag<GeoNetworkingReq>();
                req->setLifetime(SimTime(1));
                req->setTrafficClass(2);
                socket.prepareDatagram(packet, 2009);
                socket.send(packet);
            }
        }
    }

    bool accept(uint32_t source, const Object& o, simtime_t measured, Coord centre)
    {
        double angle = o.directionDecideg * M_PI / 1800;
        Coord v = Coord(cos(angle), sin(angle), 0) * (o.speedCms * 0.01);
        if (!receiver.update({source, o.id}, {o.kind, measured, centre, v}, simTime(), maxAge))
            return false;
        EV_INFO << "Accepted " << source << " " << o.id << " " << measured << endl;
        return true;
    }

    void receiveReport(Packet *packet)
    {
        if (!car || !par("acceptRadio"))
            return;
        Report report;
        try {
            report = decode(packet->peekDataAsBytes()->getBytes());
        }
        catch (const cRuntimeError&) {
            return;
        }
        if (report.reference.latitude > 900000000 || report.reference.longitude > 1800000000)
            return;
        auto& objects = report.objects;
        objects.erase(std::remove_if(objects.begin(), objects.end(), [](const Object& o) {
            return o.kind == Kind::UNKNOWN || o.deltaMs > 0 || o.speedCms < 0 || o.speedCms >= 16382 ||
                   o.directionDecideg < 0 || o.directionDecideg >= 3600;
        }), objects.end());
        if (!history.filter(report, position->getTimestamp()) || objects.empty())
            return;
        Coord origin = position->toScene(GeoCoord(deg(1e-7 * report.reference.latitude),
                                                 deg(1e-7 * report.reference.longitude), m(0)));
        bool changed = false;
        for (const auto& o : objects) {
            auto measured = position->toSimulationTime(report.timeMs + o.deltaMs);
            if (accept(report.station, o, measured, origin + Coord(o.eastCm, o.northCm, 0) * 0.01)) {
                emit(registerSignal("received"), long(o.id));
                changed = true;
            }
        }
        if (changed)
            evaluate();
    }

    bool conflict(const Detection& state) const
    {
        if (!isTypeA(state.kind))
            return false;
        Coord point(par("conflictX"), par("conflictY"), 0);
        Coord d = point - state.centre;
        const auto& v = state.velocity;
        double speed = v.length(), carSpeed = car->getCurrentVelocity().length();
        if (speed < 0.1 || carSpeed < 0.1)
            return false;
        double eta = (d.x * v.x + d.y * v.y) / (speed * speed);
        double carEta = (point.x - car->getCurrentPosition().x) / carSpeed;
        return std::abs(d.x * v.y - d.y * v.x) / speed <= par("maxLateral").doubleValue() &&
               eta > 0 && carEta > 0 && std::max(eta, carEta) <= par("horizon").doubleValue() &&
               std::abs(eta - carEta) <= par("separation").doubleValue();
    }

    void evaluate()
    {
        if (!car->hasLiveSample())
            return;
        receiver.expire(simTime(), maxAge);
        auto estimates = receiver.predict(simTime(), policy, par("matchDistance"), par("matchSpeed"));
        bool risk = false;
        for (const auto& estimate : estimates) {
            bool candidate = conflict(estimate.state);
            risk |= candidate;
            std::string members;
            for (auto [source, id] : estimate.members)
                members += opp_stringf(" %u/%u", source, unsigned(id));
            EV_INFO << "Estimate " << candidate << " " << estimate.ambiguous << members << endl;
            emit(registerSignal("used"), long(estimate.members.size()));
        }
        if (risk && !warned) {
            warned = true;
            emit(registerSignal("risk"), 1L);
            if (par("applyBrake")) {
                car->requestSpeedLimit(this, 0);
                emit(registerSignal("brake"), 1L);
                scheduleAfter(SimTime(2), release);
            }
        }
    }

    void receiveSignal(cComponent *, simsignal_t, const SimTime&, cObject *) override
    {
        Enter_Method_Silent();
        if (simTime() >= nextSample && simTime() < par("sensorStop") && par("sensorEnabled")) {
            nextSample = simTime() + par("sampleInterval");
            auto vehicle = dynamic_cast<SumoMobility *>(mobility.get());
            if (!vehicle || vehicle->hasLiveSample())
                sample();
        }
        if (car) {
            receiver.expire(simTime(), maxAge);
            emit(registerSignal("usableSources"), long(receiver.size()));
            if (car->hasLiveSample())
                emit(registerSignal("speed"), car->getCurrentVelocity().length());
        }
    }

    void handleMessage(cMessage *msg) override
    {
        if (msg == release) {
            car->releaseSpeedLimit(this);
            emit(registerSignal("brake"), 0L);
        }
        else if (msg == generate)
            submit();
        else if (msg->arrivedOn("replay")) {
            std::unique_ptr<Packet> packet(check_and_cast<Packet *>(msg));
            receiveReport(packet.get());
        }
        else
            socket.processMessage(msg);
    }

    void socketDataArrived(BtpSocket *, Packet *packet, const BtpInd& ind) override
    {
        std::unique_ptr<Packet> owned(packet);
        auto geo = packet->findTag<GeoNetworkingInd>();
        if (!par("fixedDelivery") && !ind.getInteractive() && ind.getDestinationPort() == 2009 && geo && !geo->getGeoBroadcast())
            receiveReport(packet);
    }

  public:
    ~MultiObjectPerception() override
    {
        if (steps)
            steps->unsubscribe(SumoScenarioManager::stepCompletedSignal, this);
        if (release && release->isScheduled() && car)
            car->releaseSpeedLimit(this);
        cancelAndDelete(generate);
        cancelAndDelete(release);
    }
};

Define_Module(MultiObjectPerception);

} // namespace inet
