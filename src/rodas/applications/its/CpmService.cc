// SPDX-License-Identifier: LGPL-3.0-or-later
#include <deque>
#include <map>
#include "inet/common/ModuleAccess.h"
#include "rodas/applications/its/CpmCodec.h"
#include "rodas/mobility/sumo/SumoScenarioManager.h"
#include "rodas/networklayer/geonetworking/GeoNetworkingReq_m.h"
#include "rodas/networklayer/geonetworking/ItsPosition.h"
#include "rodas/transportlayer/contract/btp/BtpPortTag_m.h"
#include "rodas/transportlayer/contract/btp/BtpSocket.h"

namespace inet {

using namespace its::cpm;

class CpmService : public SimpleModule, public BtpSocket::ICallback, public cListener
{
    struct Sample {
        simtime_t ready;
        int64_t timeMs;
        std::map<std::string, Object> objects;
    };
    BtpSocket socket;
    opp_component_ptr<ItsPosition> position;
    opp_component_ptr<SumoScenarioManager> manager;
    std::deque<Sample> samples;
    std::map<std::string, Track> tracks;
    std::map<uint16_t, int64_t> reserved;
    std::map<std::pair<uint32_t, uint16_t>, int64_t> latest;
    cMessage *timer = nullptr;
    simtime_t interval, delay;
    int64_t refresh = 0;
    int radiusDm = 0;

    int numInitStages() const override { return NUM_INIT_STAGES; }
    void initialize(int stage) override
    {
        SimpleModule::initialize(stage);
        if (stage != INITSTAGE_LAST)
            return;
        position = getModuleFromPar<ItsPosition>(par("positionModule"), this);
        socket.setOutputGate(gate("lowerLayerOut"));
        socket.setCallback(this);
        socket.bind(2009);
        if (par("managerModule").stdstringValue().empty())
            return;
        manager = getModuleFromPar<SumoScenarioManager>(par("managerModule"), this);
        interval = par("interval");
        delay = par("delay");
        radiusDm = std::lround(10 * par("radius").doubleValue());
        if (interval < SimTime(100, SIMTIME_MS) || interval > SimTime(1) ||
            par("timestampLagMs").intValue() < 0 || par("timestampLagMs").intValue() > 1000 ||
            delay < SIMTIME_ZERO || delay > SimTime(1) || radiusDm <= 0 || radiusDm > 4095 ||
            par("budget").intValue() <= 0 || par("budget").intValue() > 1394)
            throw cRuntimeError("Invalid CPM timing, coverage or budget");
        manager->subscribe(SumoScenarioManager::stepCompletedSignal, this);
        timer = new cMessage("generateCpm");
        timer->setSchedulingPriority(1);
        scheduleAfter(interval, timer);
    }

    void receiveSignal(cComponent *, simsignal_t, const SimTime&, cObject *) override
    {
        Enter_Method_Silent();
        const auto origin = position->sample();
        Sample sample{simTime() + delay, origin.timestamp - par("timestampLagMs").intValue(), {}};
        for (auto& [name, vehicle] : manager->getSnapshot().vehicles) {
            bool cyclist = name == par("rider").stringValue();
            if ((cyclist && par("obstructed")) || (!cyclist && name != par("car").stringValue()))
                continue;
            const double length = par(cyclist ? "riderLength" : "carLength").doubleValue();
            const double yaw = (90 - vehicle.heading) * M_PI / 180;
            auto p = vehicle.position - origin.scenePosition - Coord(cos(yaw), sin(yaw), 0) * (length / 2);
            if (p.length() > radiusDm / 10.0)
                continue;
            auto& o = sample.objects[name];
            o.kind = cyclist ? Kind::CYCLIST : Kind::CAR;
            o.eastCm = std::lround(100 * (p.x + par("eastError").doubleValue()));
            o.northCm = std::lround(100 * (p.y + par("northError").doubleValue()));
            o.yawDecideg = o.directionDecideg = (4500 - std::lround(10 * vehicle.heading)) % 3600;
            o.lengthDm = std::ceil(length * 10);
            o.speedCms = std::lround(100 * vehicle.speed);
        }
        samples.push_back(std::move(sample));
    }

    void updateTracks(const Sample& sample)
    {
        for (auto it = tracks.begin(); it != tracks.end(); ) {
            if (sample.objects.count(it->first))
                ++it;
            else
                it = tracks.erase(it);
        }
        for (auto it = reserved.begin(); it != reserved.end(); )
            if (it->second <= sample.timeMs)
                it = reserved.erase(it);
            else
                ++it;
        for (auto [name, object] : sample.objects) {
            auto [it, fresh] = tracks.try_emplace(name);
            if (fresh) {
                if (reserved.size() == 65536)
                    throw cRuntimeError("CPM ID space exhausted");
                do {
                    object.id = intuniform(0, 65535, 1);
                } while (reserved.count(object.id));
            }
            else
                object.id = it->second.current.id;
            reserved[object.id] = sample.timeMs + 60000;
            it->second.observe(object, sample.timeMs, 1, true);
        }
    }

    void handleMessage(cMessage *msg) override
    {
        if (msg != timer) {
            socket.processMessage(msg);
            return;
        }
        scheduleAfter(interval, timer);
        while (!samples.empty() && samples.front().ready <= simTime()) {
            updateTracks(samples.front());
            samples.pop_front();
        }
        auto fix = position->sample();
        auto now = fix.timestamp;
        if (par("sensorOnly")) {
            SensorFrame frame;
            frame.origin = fix.scenePosition;
            for (const auto& entry : tracks) {
                frame.measured = position->toSimulationTime(entry.second.sampleMs);
                frame.objects.push_back(entry.second.current);
            }
            emit(registerSignal("observation"), &frame);
            return;
        }
        Report m;
        m.timeMs = now;
        m.station = par("stationId").intValue();
        m.reference = its::ReferencePosition::fromGeographic(fix.geographicPosition);
        m.totalObjects = tracks.size();
        if (now >= refresh)
            m.sensorRadiusDm = radiusDm;
        bool group = std::any_of(tracks.begin(), tracks.end(), [now](const auto& entry) {
            const auto& t = entry.second;
            return t.current.kind == Kind::CYCLIST && now - (t.last ? t.sentMs : t.firstMs) >= 500;
        });
        std::vector<Track *> selected;
        for (auto& [name, t] : tracks) {
            if (t.due(now, group))
                selected.push_back(&t);
            t.firstEvaluation = false;
        }
        if (selected.empty() && m.sensorRadiusDm < 0)
            return;
        std::sort(selected.begin(), selected.end(), [now](auto a, auto b) {
            auto x = a->utility(now), y = b->utility(now);
            return x == y ? a->current.id < b->current.id : x > y;
        });
        for (auto t : selected) {
            auto object = t->current;
            object.deltaMs = std::max<int64_t>(-2048, t->sampleMs - now);
            m.objects.push_back(object);
        }
        auto packets = assemble(m, par("budget").intValue());
        emit(registerSignal("assembled"), long(packets.size()));
        for (auto& data : packets) {
            auto packet = new Packet("CPM", makeShared<BytesChunk>(data));
            auto req = packet->addTag<GeoNetworkingReq>();
            req->setLifetime(SimTime(1));
            req->setTrafficClass(2);
            socket.prepareDatagram(packet, 2009);
            emit(registerSignal("reportSubmitted"), packet);
            socket.send(packet);
        }
        if (m.sensorRadiusDm >= 0)
            refresh = now + 1000;
        for (auto t : selected) {
            t->last = t->current;
            t->sentMs = now;
        }
    }

    void socketDataArrived(BtpSocket *, Packet *packet, const BtpInd& btp) override
    {
        std::unique_ptr<Packet> owned(packet);
        auto geo = packet->findTag<GeoNetworkingInd>();
        if (btp.getInteractive() || btp.getDestinationPort() != 2009 || !geo || geo->getGeoBroadcast())
            return;
        CpmReport details;
        try {
            details.message = decode(packet->peekDataAsBytes()->getBytes());
        }
        catch (const cRuntimeError& error) {
            EV_WARN << "Discarding CPM: " << error.what() << endl;
            return;
        }
        auto& m = details.message;
        auto now = position->getTimestamp();
        if (m.timeMs > now || now - m.timeMs >= 1000)
            return;
        for (auto it = latest.begin(); it != latest.end(); )
            if (now - it->second >= 59000)
                it = latest.erase(it);
            else
                ++it;
        m.objects.erase(std::remove_if(m.objects.begin(), m.objects.end(), [&](const Object& o) {
            auto time = m.timeMs + o.deltaMs;
            auto key = std::make_pair(m.station, o.id);
            if (o.deltaMs == -2048 || o.deltaMs == 2047 || time > now || time < 0 ||
                (latest.count(key) && latest.at(key) >= time))
                return true;
            latest[key] = time;
            emit(registerSignal("objectAge"), simTime() - position->toSimulationTime(time));
            return false;
        }), m.objects.end());
        emit(registerSignal("reportReceived"), packet, &details);
    }

  public:
    ~CpmService() override
    {
        if (manager)
            manager->unsubscribe(SumoScenarioManager::stepCompletedSignal, this);
        cancelAndDelete(timer);
    }
};

Define_Module(CpmService);
} // namespace inet
