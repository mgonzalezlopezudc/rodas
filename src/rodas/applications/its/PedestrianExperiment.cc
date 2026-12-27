// SPDX-License-Identifier: LGPL-3.0-or-later
#include <algorithm>
#include <cmath>
#include <map>
#include "rodas/applications/its/CpmCodec.h"
#include "rodas/networklayer/geonetworking/ItsPosition.h"
#include <memory>
#include "inet/common/MemoryInputStream.h"
#include "inet/common/MemoryOutputStream.h"
#include "inet/common/ModuleAccess.h"
#include "inet/common/SimpleModule.h"
#include "inet/common/packet/Packet.h"
#include "inet/mobility/contract/IMobility.h"
#include "rodas/mobility/sumo/SumoMobility.h"
#include "rodas/mobility/sumo/SumoScenarioManager.h"
#include "rodas/networklayer/geonetworking/GeoNetworkingReq_m.h"
#include "rodas/transportlayer/contract/btp/BtpPortTag_m.h"
#include "rodas/transportlayer/contract/btp/BtpSocket.h"

namespace inet {

// One pedestrian track per station. The private control transmits scene
// coordinates directly. CPM reports are relative to the sender at generation.
class PedestrianExperiment : public SimpleModule, public BtpSocket::ICallback, public cListener
{
    struct Observation { simtime_t time; Coord p, v; };
    BtpSocket socket;
    opp_component_ptr<ItsPosition> position;
    its::cpm::Track track;
    int64_t nextSensorMs = 0;
    opp_component_ptr<SumoScenarioManager> manager;
    opp_component_ptr<cModule> steps;
    opp_component_ptr<IMobility> mobility;
    opp_component_ptr<SumoMobility> car;
    std::map<uint32_t, Observation> observations;
    cMessage *release = nullptr;
    cMessage *transmission = nullptr;
    std::optional<Observation> pending;
    std::optional<simtime_t> lastSample;
    bool warned = false, braking = false;
    int port = 0;

    int numInitStages() const override { return NUM_INIT_STAGES; }
    void initialize(int stage) override {
        SimpleModule::initialize(stage);
        if (stage != INITSTAGE_LAST) return;
        manager = getModuleFromPar<SumoScenarioManager>(par("managerModule"), this);
        mobility = getModuleFromPar<IMobility>(par("mobilityModule"), this);
        if (!manager->par("observePedestrians").boolValue()) throw cRuntimeError("Pedestrian samples must be enabled");
        if (par("receiver")) car = check_and_cast<SumoMobility *>(mobility.get());
        if (par("stationId").intValue() < 0 || par("stationId").intValue() > UINT32_MAX ||
            par("port").intValue() <= 0 || par("port").intValue() > 65535 ||
            par("range").doubleValue() <= 0 || par("occluderRadius").doubleValue() < 0 ||
            par("maxAge").doubleValue() <= 0 || par("horizon").doubleValue() <= 0 || par("transmissionDelay").doubleValue() <= 0 ||
            par("sampleInterval").doubleValue() <= 0 || par("transmissionDelay").doubleValue() >= par("sampleInterval").doubleValue() ||
            par("sampleStart").doubleValue() < 0 ||
            par("maxLateral").doubleValue() < 0 || par("separation").doubleValue() < 0)
            throw cRuntimeError("Invalid pedestrian experiment parameters");
        port = par("port");
        if (par("useCpm")) {
            position = getModuleFromPar<ItsPosition>(par("positionModule"), this);
            if (port != 2009 || par("range").doubleValue() > 409.5)
                throw cRuntimeError("Expected CPM port 2009 and representable radius");
        }
        socket.setOutputGate(gate("lowerLayerOut")); socket.setCallback(this); socket.bind(port);
        steps = manager->getParentModule();
        steps->subscribe(SumoScenarioManager::stepCompletedSignal, this);
        if (car) release = new cMessage("releaseExperimentalBrake");
        if (par("transmit")) transmission = new cMessage("transmitObservation");
    }
    static uint32_t encode(double x) {
        const double n = std::round(x * 100) - INT32_MIN;
        if (!std::isfinite(n) || n < 0 || n > UINT32_MAX) throw cRuntimeError("Observation out of range");
        return uint32_t(n);
    }
    static double decode(MemoryInputStream& in) { return (int64_t(in.readUint32Be()) + INT32_MIN) / 100.; }
    bool visible(const Coord& from, const Coord& to) const {
        if ((to - from).length() > par("range").doubleValue()) return false;
        const auto it = manager->getSnapshot().vehicles.find(par("occluderId").stdstringValue());
        if (!par("occlusion") || it == manager->getSnapshot().vehicles.end()) return true;
        // Approximate the van by a circle around the middle of its 6 m body.
        const auto& van = it->second;
        const double yaw = (90 - van.heading) * M_PI / 180;
        const Coord center = van.position - Coord(cos(yaw), sin(yaw), 0) * 3;
        const Coord d = to - from, q = center - from;
        const double length2 = d.x*d.x + d.y*d.y;
        if (length2 == 0) return true;
        const double u = std::clamp((q.x*d.x + q.y*d.y) / length2, 0., 1.);
        const double dx = q.x - u*d.x, dy = q.y - u*d.y;
        return std::hypot(dx, dy) > par("occluderRadius").doubleValue();
    }
    void sample() {
        if (!par("sensorEnabled") || par("sensorBlocked")) return;
        if (simTime() < par("sampleStart")) return;
        if (lastSample && simTime() - *lastSample < par("sampleInterval")) return;
        lastSample = simTime();
        if (auto vehicle = dynamic_cast<SumoMobility *>(mobility.get()); vehicle && !vehicle->hasLiveSample()) return;
        const auto& samples = manager->getSnapshot().pedestrians.samples;
        const auto it = samples.find(par("pedestrianId").stdstringValue());
        if (it == samples.end() || !visible(mobility->getCurrentPosition(), it->second.position)) return;
        const auto& s = it->second;
        const double yaw = (90-s.heading)*M_PI/180;
        Observation o{simTime(), s.position, Coord(cos(yaw), sin(yaw), 0)*s.speed};
        emit(registerSignal("observed"), 1L);
        if (car) { observations[par("stationId").intValue()] = o; evaluate(); }
        if (!par("transmit")) return;
        if (transmission->isScheduled()) throw cRuntimeError("Sensor delay exceeds the sampling interval");
        pending = o;
        scheduleAfter(par("transmissionDelay"), transmission);
    }
    Packet *makeCpm(const Observation& o)
    {
        using namespace its::cpm;
        const auto fix = position->sample();
        auto now = fix.timestamp;
        const auto delayMs = (simTime() - o.time).inUnit(SIMTIME_MS);
        if (delayMs > 2047)
            throw cRuntimeError("Measurement outside CPM timestamp range");
        // This fixture has scene X east, Y north. Keep selection history
        // fixed in that frame. Only the transmitted copy changes origin.
        Object object;
        object.id = 1;
        object.kind = Kind::PEDESTRIAN;
        object.eastCm = std::lround(100 * o.p.x);
        object.northCm = std::lround(100 * o.p.y);
        object.speedCms = std::lround(100 * o.v.length());
        object.directionDecideg = (3600 + std::lround(1800 * std::atan2(o.v.y, o.v.x) / M_PI)) % 3600;
        track.observe(object, now - delayMs, 1, true);
        if (!track.due(now, now - track.sentMs >= 500))
            return nullptr;

        Report report;
        report.timeMs = now;
        report.station = par("stationId").intValue();
        report.reference = its::ReferencePosition::fromGeographic(fix.geographicPosition);
        if (dynamic_cast<SumoMobility *>(mobility.get())) {
            auto axis = mobility->getCurrentAngularPosition().rotate(Coord::X_AXIS);
            report.orientationDecideg = (3600 + std::lround(1800 * std::atan2(axis.x, axis.y) / M_PI)) % 3600;
        }
        if (now >= nextSensorMs) {
            report.sensorRadiusDm = std::lround(10 * par("range").doubleValue());
            nextSensorMs = now + 1000;
        }
        report.totalObjects = 1;
        auto outgoing = track.current;
        outgoing.deltaMs = -delayMs;
        outgoing.eastCm = std::lround(100 * (o.p.x - fix.scenePosition.x));
        outgoing.northCm = std::lround(100 * (o.p.y - fix.scenePosition.y));
        report.objects.push_back(outgoing);
        auto data = its::cpm::encode(report);
        track.firstEvaluation = false;
        track.sentMs = now;
        track.last = track.current;
        std::string hex;
        for (auto byte : data)
            hex += opp_stringf("%02x", unsigned(byte));
        EV_INFO << "Pedestrian CPM payload=" << hex << endl;
        return new Packet("CPM", makeShared<BytesChunk>(data));
    }

    void submit()
    {
        auto o = *pending;
        pending.reset();
        Packet *packet;
        if (position) {
            packet = makeCpm(o);
            if (!packet)
                return;
        }
        else {
            MemoryOutputStream out;
            out.writeUint8(1);
            out.writeUint32Be(par("stationId").intValue());
            out.writeUint32Be(o.time.inUnit(SIMTIME_MS));
            for (auto v : {o.p.x, o.p.y, o.v.x, o.v.y})
                out.writeUint32Be(encode(v));
            packet = new Packet("PrivatePedestrianObservation", makeShared<BytesChunk>(out.getData()));
        }
        auto request = packet->addTag<GeoNetworkingReq>();
        request->setLifetime(SimTime(1));
        if (position)
            request->setTrafficClass(2);
        socket.prepareDatagram(packet, port);
        emit(registerSignal("submitted"), 1L);
        socket.send(packet);
    }

    void evaluate() {
        if (warned || !car || !car->hasLiveSample()) return;
        auto newest = observations.end();
        for (auto it = observations.begin(); it != observations.end(); ++it) {
            if (it->second.time > simTime() || simTime() - it->second.time > par("maxAge")) continue;
            if (newest == observations.end() || it->second.time > newest->second.time) newest = it;
        }
        if (newest == observations.end()) return;
        auto o = newest->second;
        o.p += o.v * (simTime()-o.time).dbl();
        int count = 1;
        if (par("fusion")) for (const auto& [source, other] : observations) {
            if (source == newest->first || other.time > simTime() || simTime()-other.time > par("maxAge")) continue;
            const Coord predicted = other.p + other.v * (simTime()-other.time).dbl();
            if ((predicted-o.p).length() <= 3 && (other.v-o.v).length() <= 2) {
                o.p = (o.p * count + predicted) / (count+1); o.v = (o.v * count + other.v) / (count+1); ++count;
            }
        }
        emit(registerSignal("used"), long(count));
        const Coord conflict(par("conflictX"), par("conflictY"), 0);
        const Coord d = conflict-o.p;
        const double speed = o.v.length(), carSpeed = car->getCurrentVelocity().length();
        if (speed < 0.1 || carSpeed < 0.1) return;
        const double along = (d.x*o.v.x + d.y*o.v.y)/speed;
        const double lateral = std::abs(d.x*o.v.y - d.y*o.v.x)/speed;
        const double pedEta = along/speed;
        const double carEta = (conflict.x-car->getCurrentPosition().x)/carSpeed;
        if (lateral > par("maxLateral").doubleValue() || pedEta <= 0 || carEta <= 0 ||
            std::max(pedEta, carEta) > par("horizon").doubleValue() ||
            std::abs(pedEta-carEta) > par("separation").doubleValue()) return;
        warned = true; emit(registerSignal("risk"), 1L);
        car->requestSpeedLimit(this, 0); braking = true; emit(registerSignal("brake"), 1L);
        scheduleAfter(SimTime(2), release);
    }
    void receiveSignal(cComponent *, simsignal_t, const SimTime&, cObject *) override {
        Enter_Method_Silent();
        if (car && car->hasLiveSample()) emit(registerSignal("speed"), car->getCurrentVelocity().length());
        sample();
        if (car) {
            long count = 0;
            for (const auto& [source, observation] : observations)
                if (observation.time <= simTime() && simTime() - observation.time <= par("maxAge")) ++count;
            emit(registerSignal("usableSources"), count);
        }
    }
    void handleMessage(cMessage *msg) override {
        if (msg == release) { car->releaseSpeedLimit(this); braking = false; emit(registerSignal("brake"), 0L); }
        else if (msg == transmission) submit();
        else socket.processMessage(msg);
    }
    void socketDataArrived(BtpSocket *, Packet *packet, const BtpInd& ind) override {
        std::unique_ptr<Packet> owned(packet);
        const auto geo = packet->findTag<GeoNetworkingInd>();
        if (!car || !par("acceptRadio") || ind.getInteractive() || ind.getDestinationPort() != port || !geo || geo->getGeoBroadcast())
            return;
        Observation o;
        uint32_t source;
        if (position) {
            its::cpm::Report report;
            try {
                report = its::cpm::decode(packet->peekDataAsBytes()->getBytes());
            }
            catch (const cRuntimeError&) {
                return;
            }
            if (report.segments != 1 || report.objects.size() != 1 || report.timeMs > position->getTimestamp())
                return;
            const auto& object = report.objects.front();
            if (object.kind != its::cpm::Kind::PEDESTRIAN || object.id != 1 || object.deltaMs > 0 ||
                    object.deltaMs == -2048 || object.speedCms < 0 || object.speedCms >= 16382 ||
                    object.directionDecideg < 0 || object.directionDecideg >= 3600 ||
                    report.reference.latitude > 900000000 || report.reference.longitude > 1800000000)
                return;
            source = report.station;
            auto origin = position->toScene(GeoCoord(deg(1e-7 * report.reference.latitude),
                                                     deg(1e-7 * report.reference.longitude), m(0)));
            o.time = position->toSimulationTime(report.timeMs + object.deltaMs);
            o.p = origin + Coord(object.eastCm, object.northCm, 0) * 0.01;
            double direction = object.directionDecideg * M_PI / 1800;
            o.v = Coord(cos(direction), sin(direction), 0) * (0.01 * object.speedCms);
        }
        else {
            if (packet->getDataLength() != B(25))
                return;
            MemoryInputStream in(packet->peekDataAsBytes()->getBytes());
            if (in.readUint8() != 1)
                return;
            source = in.readUint32Be();
            auto ms = in.readUint32Be();
            const double x = decode(in), y = decode(in), vx = decode(in), vy = decode(in);
            o = {SimTime(ms, SIMTIME_MS), Coord(x, y, 0), Coord(vx, vy, 0)};
        }
        if (o.time > simTime() || simTime()-o.time > par("maxAge") || (observations.count(source) && o.time <= observations[source].time)) return;
        observations[source] = o; emit(registerSignal("received"), long(source)); evaluate();
    }
  public:
    ~PedestrianExperiment() override {
        if (steps) steps->unsubscribe(SumoScenarioManager::stepCompletedSignal, this);
        if (braking && car) car->releaseSpeedLimit(this);
        cancelAndDelete(release);
        cancelAndDelete(transmission);
    }
};
Define_Module(PedestrianExperiment);
} // namespace inet
