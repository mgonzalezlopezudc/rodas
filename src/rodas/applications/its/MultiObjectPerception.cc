// SPDX-License-Identifier: LGPL-3.0-or-later
#include <algorithm>
#include <cmath>
#include <deque>
#include <memory>

#include "inet/common/ModuleAccess.h"
#include "inet/common/SimpleModule.h"
#include "inet/mobility/contract/IMobility.h"
#include "rodas/applications/its/CrossingPrediction.h"
#include "rodas/applications/its/CrossingTracks.h"
#include "rodas/applications/its/CpmTrust.h"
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
    simtime_t nextRefresh;
    std::set<TrackKey> hazards;
    struct PolicyTrack {
        std::set<TrackKey> members;
        Detection state;
        simtime_t updated, evidence, clearSince = SIMTIME_ZERO;
        bool clearing = false;
        // Independent, identical position/velocity covariance for the two axes.
        double p00 = 1, p01 = 0, p11 = 1;
    };
    std::vector<PolicyTrack> policyTracks;
    opp_component_ptr<cModule> sidelink;
    std::unique_ptr<CpmTrust> trust;
    std::deque<Bytes> verification;
    cMessage *verify = nullptr;
    opp_component_ptr<cModule> busySource;
    double busyFraction = 0;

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
        if ((par("continuous") && par("applyBrake")) || par("refreshInterval").doubleValue() <= 0 ||
            par("approachAcceleration").doubleValue() < 0 || par("approachLimit").doubleValue() <= 0 ||
            par("uncertainty").doubleValue() < 0 || par("clearanceMargin").doubleValue() < 0 ||
            par("verificationTime").doubleValue() < 0 || par("verificationCapacity").intValue() < 1)
            throw cRuntimeError("Invalid crossing controller or verification queue");
        if (par("receptionLoss").doubleValue() < 0 || par("receptionLoss").doubleValue() > 1 ||
            par("busyThreshold").doubleValue() < 0 || par("busyThreshold").doubleValue() > 1)
            throw cRuntimeError("Invalid packet loss probability or busy fraction");
        if (par("adaptiveCpm")) {
            if (!par("transmit") || par("periodicObjects") || par("fixedDelivery"))
                throw cRuntimeError("Adaptive reporting requires an ITS-G5 sender with event selection");
            busySource = getModuleByPath("^.wlan.localBusyRatio");
            if (!busySource)
                throw cRuntimeError("Missing channel busy ratio source");
            busySource->subscribe("localChannelBusyRatio", this);
        }
        if (!par("sidelinkModule").stdstringValue().empty()) {
            if (par("fixedDelivery") || !par("periodicObjects"))
                throw cRuntimeError("Sidelink requires periodic objects and no fixed delivery");
            sidelink = getModuleFromPar<cModule>(par("sidelinkModule"), this);
        }
        if (!par("trustRoot").stdstringValue().empty()) {
            if (par("transmit") && par("credential").stdstringValue().empty())
                throw cRuntimeError("Signed CPM sender requires a credential");
            trust = std::make_unique<CpmTrust>(par("trustRoot").stdstringValue(), par("credential").stdstringValue());
            verify = new cMessage("completeCpmVerification");
        }
        auto controller = par("policyMode").stdstringValue();
        if ((controller != "legacy" && controller != "fixed" && controller != "predictive" &&
             controller != "occupancy" && controller != "kalman" && controller != "swept") ||
            (controller != "legacy" && !par("continuous")) ||
            par("holdTime").doubleValue() < 0 || par("clearTime").doubleValue() < 0 ||
            par("processNoise").doubleValue() < 0 || par("measurementSigma").doubleValue() <= 0 ||
            par("gateSigma").doubleValue() <= 0 || par("localReliability").doubleValue() <= 0 || par("localReliability").doubleValue() > 1 ||
            par("remoteReliability").doubleValue() <= 0 || par("remoteReliability").doubleValue() > 1)
            throw cRuntimeError("Invalid experimental crossing policy");
        auto priority = par("reportPriority").stdstringValue();
        if (priority != "none" && ((priority != "risk" && priority != "deadline") ||
            !par("transmit") || par("periodicObjects") || par("adaptiveCpm") || par("fixedDelivery")))
            throw cRuntimeError("Use prioritized reporting on an event-driven radio sender");
        if (controller == "swept" || priority != "none") {
            for (auto name : {"vehicleLength", "vehicleWidth", "objectRadius", "brakingLimit", "friction", "horizon"})
                if (!std::isfinite(par(name).doubleValue()) || par(name).doubleValue() <= 0)
                    throw cRuntimeError("Invalid prediction parameter %s", name);
            for (auto name : {"reactionTime", "rampJerk", "predictionSigma", "reportDeadline"})
                if (!std::isfinite(par(name).doubleValue()) || par(name).doubleValue() < 0)
                    throw cRuntimeError("Invalid prediction parameter %s", name);
            if (par("horizon").doubleValue() > 60)
                throw cRuntimeError("Crossing prediction horizon exceeds 60 seconds");
        }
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
        if (par("observeCycles"))
            for (const auto& [name, s] : manager->getSnapshot().vehicles)
                if (name.rfind("cyclist", 0) == 0)
                    detect(name, Kind::CYCLIST, s.position, s.speed, s.heading);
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
        if (car && !seen.empty() && !par("continuous"))
            evaluate();
    }

    CrossingModel predictionModel() const
    {
        return {par("vehicleLength"), par("vehicleWidth"), par("objectRadius"),
                par("approachAcceleration"), par("approachLimit"), par("horizon"),
                par("reactionTime"), std::min(par("brakingLimit").doubleValue(), 9.80665 * par("friction").doubleValue()),
                par("rampJerk"), par("predictionSigma"), par("processNoise")};
    }

    void submit()
    {
        if (!par("fixAvailable")) {
            EV_INFO << "Fix unavailable" << endl;
            return;
        }
        auto fix = position->sample();
        // Keep sensor offsets relative to the physical station. Only its
        // advertised reference point moves when the position fix drifts.
        double shift = par("northBias").doubleValue() + simTime().dbl() * par("northDrift").doubleValue();
        if (shift != 0) {
            auto cs = getModuleFromPar<IGeographicCoordinateSystem>(position->par("coordinateSystemModule"), position.get());
            fix.geographicPosition = cs->computeGeographicCoordinate(fix.scenePosition + Coord(0, shift, 0));
        }
        auto now = fix.timestamp;
        auto selected = selectTracks(tracks, now);
        // Refresh tracks close to the crossing before the receiver's age limit.
        // Leave extra airtime for competing services when the channel is busy.
        bool urgent = false;
        if (busySource) {
            int intervalMs = busyFraction >= par("busyThreshold").doubleValue() ? 300 : 100;
            emit(registerSignal("adaptiveInterval"), long(intervalMs));
            Coord point(par("conflictX"), par("conflictY"), 0);
            for (auto& [name, track] : tracks) {
                if ((centres.at(track.current.id) - point).length() > 4)
                    continue;
                urgent = true;
                if (now - track.sentMs >= intervalMs && std::find(selected.begin(), selected.end(), &track) == selected.end())
                    selected.push_back(&track);
            }
        }
        auto priority = par("reportPriority").stdstringValue();
        if (priority != "none") {
            const auto& vehicles = manager->getSnapshot().vehicles;
            auto ego = vehicles.find(par("targetVehicle").stdstringValue());
            if (ego != vehicles.end()) {
                const auto& target = ego->second;
                double heading = target.heading * M_PI / 180;
                Coord forward(sin(heading), cos(heading), 0);
                auto model = predictionModel();
                for (auto& entry : tracks) {
                    auto& track = entry.second;
                    auto& o = track.current;
                    double angle = o.directionDecideg * M_PI / 1800;
                    Coord velocity = Coord(cos(angle), sin(angle), 0) * (o.speedCms * 0.01);
                    auto prediction = model.predict(target.position, forward, target.speed, centres.at(o.id),
                                                    velocity, std::pow(par("measurementSigma").doubleValue(), 2));
                    if (!prediction.conflict || (priority == "deadline" &&
                        prediction.margin > target.speed * par("reportDeadline").doubleValue()))
                        continue;
                    urgent = true;
                    EV_INFO << "Priority " << priority << " " << o.id << " " << prediction.margin << endl;
                    if (std::find(selected.begin(), selected.end(), &track) == selected.end())
                        selected.push_back(&track);
                }
            }
        }
        if (par("periodicObjects")) {
            selected.clear();
            for (auto& entry : tracks)
                selected.push_back(&entry.second);
        }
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
        int budget = par("budget").intValue();
        if (trust)
            budget = std::min(budget, 1394 - int(CpmTrust::overhead));
        auto pieces = assemble(report, budget);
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
            auto wire = trust ? trust->sign(bytes) : bytes;
            if (trust && par("corruptSignature"))
                wire.back() ^= 1;
            if (trust) {
                std::string envelope;
                for (auto byte : wire)
                    envelope += opp_stringf("%02x", unsigned(byte));
                EV_INFO << "SignedCPM " << envelope << endl;
            }
            auto packet = new Packet("CPM", makeShared<BytesChunk>(wire));
            emit(registerSignal("submitted"), long(index));
            if (sidelink)
                sendDirect(packet, sidelink, "in");
            else if (par("fixedDelivery")) {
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
                req->setTrafficClass(urgent ? 1 : 2);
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
        double loss = par("receptionLoss");
        if (loss > 0 && uniform(0, 1, 4) < loss) {
            emit(registerSignal("receptionLost"), 1L);
            return;
        }
        auto bytes = packet->peekDataAsBytes()->getBytes();
        if (!trust)
            return consume(bytes);
        if (verification.size() >= size_t(par("verificationCapacity").intValue())) {
            emit(registerSignal("verificationDropped"), 1L);
            if (!par("newestWaitingFirst") || verification.size() == 1)
                return;
            verification.pop_back();
        }
        // Arrival order is available before verification. Do not rely on an
        // unauthenticated timestamp or disturb the running service timer.
        if (par("newestWaitingFirst") && !verification.empty())
            verification.insert(verification.begin() + 1, std::move(bytes));
        else
            verification.push_back(std::move(bytes));
        if (verification.size() == 1)
            scheduleAfter(par("verificationTime"), verify);
    }

    void consume(const Bytes& bytes)
    {
        Report report;
        try {
            report = decode(bytes);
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
        double distance = point.x - car->getCurrentPosition().x;
        double carEta = distance / carSpeed;
        // A vehicle leaving a stop can reach the crossing well before
        // the constant-speed prediction. Bound that estimate by acceleration.
        if (par("continuous") && distance > 0) {
            double a = par("approachAcceleration").doubleValue();
            double limit = par("approachLimit").doubleValue();
            if (a > 0 && carSpeed < limit) {
                double ramp = (limit - carSpeed) / a;
                double travel = (carSpeed + limit) * ramp / 2;
                carEta = distance > travel ? ramp + (distance - travel) / limit :
                         (sqrt(carSpeed * carSpeed + 2 * a * distance) - carSpeed) / a;
            }
        }
        return std::abs(d.x * v.y - d.y * v.x) / speed <= par("maxLateral").doubleValue() &&
               eta > 0 && carEta > 0 && std::max(eta, carEta) <= par("horizon").doubleValue() &&
               std::abs(eta - carEta) <= par("separation").doubleValue() + par("uncertainty").doubleValue() / speed;
    }

    bool overlap(const Detection& state, double variance) const
    {
        auto forward = car->getCurrentAngularPosition().rotate(Coord::X_AXIS);
        auto p = predictionModel().predict(car->getCurrentPosition(), forward, car->getCurrentVelocity().length(),
                                           state.centre, state.velocity, variance);
        EV_INFO << "Envelope " << state.centre.x << " " << state.centre.y << " "
                << p.vehicle.enter << " " << p.vehicle.exit << " " << p.walker.enter << " " << p.walker.exit << " "
                << p.stoppingDistance << " " << p.margin << " " << int(p.conflict) << endl;
        return p.conflict;
    }

    void evaluatePolicy(const std::vector<Estimate>& estimates)
    {
        const auto mode = par("policyMode").stdstringValue();
        bool filtered = mode == "kalman" || mode == "swept";
        const double q = std::pow(par("processNoise").doubleValue(), 2);
        // Advance once to the decision time; measurements are projected to the
        // same time by CrossingTracks. Do not repeatedly assimilate one report.
        for (auto& track : policyTracks) {
            double dt = (simTime() - track.updated).dbl();
            track.state.centre += track.state.velocity * dt;
            double p00 = track.p00 + 2 * dt * track.p01 + dt * dt * track.p11 + q * dt * dt * dt / 3;
            track.p01 += dt * track.p11 + q * dt * dt / 2;
            track.p11 += q * dt;
            track.p00 = p00;
            track.updated = simTime();
        }
        std::set<size_t> seen;
        for (const auto& estimate : estimates) {
            if (!isTypeA(estimate.state.kind))
                continue;
            double reliability = 0;
            for (auto key : estimate.members)
                reliability += par(key.first == station ? "localReliability" : "remoteReliability").doubleValue();
            reliability /= estimate.members.size();
            double r = std::pow(par("measurementSigma").doubleValue(), 2) / reliability;
            size_t best = policyTracks.size();
            for (size_t i = 0; i < policyTracks.size(); ++i) {
                bool shared = false;
                for (auto key : estimate.members)
                    shared |= policyTracks[i].members.count(key) != 0;
                if (shared && policyTracks[i].state.kind == estimate.state.kind && !seen.count(i)) { best = i; break; }
            }
            // A new reporter can take over only an unambiguous nearby track.
            if (best == policyTracks.size() && !estimate.ambiguous) {
                size_t matches = 0;
                for (size_t i = 0; i < policyTracks.size(); ++i) {
                    double d = (policyTracks[i].state.centre - estimate.state.centre).length();
                    if (!seen.count(i) && policyTracks[i].state.kind == estimate.state.kind &&
                        d <= par("matchDistance").doubleValue() &&
                        (policyTracks[i].state.velocity - estimate.state.velocity).length() <= par("matchSpeed").doubleValue()) {
                        best = i;
                        ++matches;
                    }
                }
                if (matches != 1)
                    best = policyTracks.size();
            }
            if (best == policyTracks.size()) {
                bool candidate = mode == "swept" ? overlap(estimate.state, r) : conflict(estimate.state);
                if (!candidate || (par("requireAgreement") &&
                    (estimate.ambiguous || estimate.members.size() < 2)))
                    continue;
                PolicyTrack track;
                track.state = estimate.state;
                track.updated = simTime();
                track.evidence = estimate.state.measured;
                track.p00 = r;
                track.members.insert(estimate.members.begin(), estimate.members.end());
                policyTracks.push_back(track);
                seen.insert(policyTracks.size() - 1);
                continue;
            }
            auto& track = policyTracks[best];
            if (estimate.state.measured > track.evidence) {
                Coord residual = estimate.state.centre - track.state.centre;
                // Reject conflicting measurements rather than silently pulling a
                // maintained hazard across the lane. The bound is two-dimensional.
                if (filtered && residual.x * residual.x + residual.y * residual.y >
                    std::pow(par("gateSigma").doubleValue(), 2) * (track.p00 + r))
                    continue;
                if (filtered) {
                    double k0 = track.p00 / (track.p00 + r), k1 = track.p01 / (track.p00 + r);
                    track.state.centre += residual * k0;
                    track.state.velocity += residual * k1;
                    double old00 = track.p00, old01 = track.p01;
                    track.p00 -= k0 * old00;
                    track.p01 -= k0 * old01;
                    track.p11 -= k1 * old01;
                }
                else {
                    track.state = estimate.state;
                    track.p00 = r;
                    track.p01 = 0;
                    track.p11 = 1;
                }
                track.evidence = estimate.state.measured;
            }
            track.members.insert(estimate.members.begin(), estimate.members.end());
            seen.insert(best);
        }
        bool risk = false, observed = false;
        for (size_t i = 0; i < policyTracks.size(); ) {
            auto& track = policyTracks[i];
            bool live = seen.count(i) && simTime() - track.evidence <= maxAge;
            bool expired = simTime() - track.evidence > maxAge + SimTime(par("holdTime").doubleValue());
            double sigma = std::sqrt(std::max(0., track.p00));
            double direction = track.state.velocity.y > 0 ? 1 : track.state.velocity.y < 0 ? -1 : 0;
            double beyond = direction * (track.state.centre.y - par("conflictY").doubleValue());
            if (mode == "swept") {
                // Use the same road frame as the admission test, even when
                // the car stops and its velocity no longer gives a heading.
                auto f = car->getCurrentAngularPosition().rotate(Coord::X_AXIS);
                auto offset = track.state.centre - car->getCurrentPosition();
                auto v = track.state.velocity;
                double lateralSpeed = f.x * v.y - f.y * v.x;
                direction = (lateralSpeed > 0) - (lateralSpeed < 0);
                beyond = direction * (f.x * offset.y - f.y * offset.x);
            }
            if (mode == "occupancy" || filtered)
                beyond -= par("gateSigma").doubleValue() * sigma;
            double margin = par("clearanceMargin").doubleValue();
            if (mode == "swept")
                margin = std::max(margin, par("vehicleWidth").doubleValue() / 2 + par("objectRadius").doubleValue());
            bool cleared = direction != 0 && beyond > margin;
            if (!live && mode == "fixed")
                cleared = false;
            if (cleared) {
                if (!track.clearing) { track.clearing = true; track.clearSince = simTime(); }
            }
            else
                track.clearing = false;
            if (expired || (track.clearing && simTime() - track.clearSince >= SimTime(par("clearTime").doubleValue()))) {
                policyTracks.erase(policyTracks.begin() + i);
                // Keep the index set aligned after erasing an earlier track.
                std::set<size_t> shifted;
                for (auto n : seen) if (n != i) shifted.insert(n > i ? n - 1 : n);
                seen.swap(shifted);
                continue;
            }
            risk = true;
            observed |= live;
            emit(registerSignal("predictedX"), track.state.centre.x);
            emit(registerSignal("predictedY"), track.state.centre.y);
            emit(registerSignal("predictedSigma"), sigma);
            ++i;
        }
        emit(registerSignal("policyState"), long(risk ? (observed ? 1 : 2) : 0));
        if (risk != warned || (risk && simTime() >= nextRefresh)) {
            warned = risk;
            nextRefresh = simTime() + par("refreshInterval");
            emit(registerSignal("risk"), long(risk));
        }
    }

    void evaluate()
    {
        if (!car->hasLiveSample())
            return;
        receiver.expire(simTime(), maxAge);
        auto estimates = receiver.predict(simTime(), policy, par("matchDistance"), par("matchSpeed"));
        if (par("policyMode").stdstringValue() != "legacy") {
            evaluatePolicy(estimates);
            return;
        }
        bool risk = false;
        std::set<TrackKey> active;
        for (const auto& estimate : estimates) {
            bool candidate = conflict(estimate.state) && (!par("requireAgreement") ||
                             (!estimate.ambiguous && estimate.members.size() >= 2));
            if (par("continuous")) {
                // Braking changes the car ETA. Keep an existing intervention
                // tied to that track until it clears or its evidence expires.
                for (auto key : estimate.members) {
                    const auto& state = estimate.state;
                    if (hazards.count(key) && state.velocity.y > 0 &&
                        state.centre.y <= par("conflictY").doubleValue() + par("clearanceMargin").doubleValue())
                        candidate = true;
                }
                if (candidate)
                    active.insert(estimate.members.begin(), estimate.members.end());
            }
            risk |= candidate;
            std::string members;
            for (auto [source, id] : estimate.members)
                members += opp_stringf(" %u/%u", source, unsigned(id));
            EV_INFO << "Estimate " << candidate << " " << estimate.ambiguous << members << endl;
            emit(registerSignal("used"), long(estimate.members.size()));
        }
        if (par("continuous")) {
            hazards = std::move(active);
            if (risk != warned || (risk && simTime() >= nextRefresh)) {
                warned = risk;
                nextRefresh = simTime() + par("refreshInterval");
                emit(registerSignal("risk"), long(risk));
            }
        }
        else if (risk && !warned) {
            warned = true;
            emit(registerSignal("risk"), 1L);
            if (par("applyBrake")) {
                car->requestSpeedLimit(this, 0);
                emit(registerSignal("brake"), 1L);
                scheduleAfter(SimTime(2), release);
            }
        }
    }

    void receiveSignal(cComponent *source, simsignal_t, double value, cObject *) override
    {
        if (source == busySource.get() && std::isfinite(value))
            busyFraction = value;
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
            if (par("continuous"))
                evaluate();
            emit(registerSignal("usableSources"), long(receiver.size()));
            if (car->hasLiveSample())
                emit(registerSignal("speed"), car->getCurrentVelocity().length());
        }
    }

    void handleMessage(cMessage *msg) override
    {
        if (msg == verify) {
            Bytes payload;
            bool valid = trust->verify(verification.front(), simTime().inUnit(SIMTIME_MS), payload);
            verification.pop_front();
            emit(registerSignal("verified"), long(valid));
            if (valid)
                consume(payload);
            if (!verification.empty())
                scheduleAfter(par("verificationTime"), verify);
        }
        else if (msg == release) {
            car->releaseSpeedLimit(this);
            emit(registerSignal("brake"), 0L);
        }
        else if (msg == generate)
            submit();
        else if (msg->arrivedOn("replay") || msg->arrivedOn("sidelinkIn")) {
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
        if (busySource)
            busySource->unsubscribe("localChannelBusyRatio", this);
        if (steps)
            steps->unsubscribe(SumoScenarioManager::stepCompletedSignal, this);
        if (release && release->isScheduled() && car)
            car->releaseSpeedLimit(this);
        cancelAndDelete(verify);
        cancelAndDelete(generate);
        cancelAndDelete(release);
    }
};

Define_Module(MultiObjectPerception);

} // namespace inet
