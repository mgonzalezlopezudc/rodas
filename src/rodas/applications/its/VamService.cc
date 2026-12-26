//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

#include <algorithm>
#include <cmath>
#include <memory>

#include "inet/common/ModuleAccess.h"
#include "inet/common/packet/Packet.h"
#include "rodas/applications/its/ItsFacilitiesCodec.h"
#include "rodas/applications/its/VamReport.h"
#include "rodas/networklayer/geonetworking/GeoNetworkingReq_m.h"
#include "rodas/networklayer/geonetworking/ItsPosition.h"
#include "rodas/transportlayer/contract/btp/BtpPortTag_m.h"
#include "rodas/transportlayer/contract/btp/BtpSocket.h"

namespace inet {

class VamService : public SimpleModule, public BtpSocket::ICallback
{
    static constexpr int port = 2018; // ETSI TS 103 248, VAM
    BtpSocket socket;
    opp_component_ptr<ItsPosition> position;
    cMessage *timer = nullptr;
    simtime_t interval;
    simtime_t lowFrequencyInterval;
    simtime_t nextLowFrequency;

    int numInitStages() const override { return NUM_INIT_STAGES; }

    void initialize(int stage) override
    {
        SimpleModule::initialize(stage);
        if (stage != INITSTAGE_LAST)
            return;
        position = getModuleFromPar<ItsPosition>(par("positionModule"), this);
        socket.setOutputGate(gate("lowerLayerOut"));
        socket.setCallback(this);
        socket.bind(port);
        if (!par("generationEnabled"))
            return;
        const auto type = par("stationType").intValue();
        const auto id = par("stationId").intValue();
        if ((type != 1 && type != 2 && type != 12 && type != 13) || id < 0 || id > UINT32_MAX)
            throw cRuntimeError("Expected a VRU station type and 32-bit station ID");
        interval = par("interval");
        lowFrequencyInterval = par("lowFrequencyInterval");
        const simtime_t delay = par("startDelay");
        if (interval < SimTime(100, SIMTIME_MS) || interval > SimTime(5) || delay < SIMTIME_ZERO)
            throw cRuntimeError("Expected VAM interval 100..5000 ms and nonnegative start delay");
        if (lowFrequencyInterval <= SIMTIME_ZERO)
            throw cRuntimeError("Expected a positive VAM low frequency interval");
        timer = new cMessage("generateVam");
        timer->setSchedulingPriority(1); // Sample after the SUMO step at the same time.
        scheduleAfter(delay, timer);
    }

    void handleMessage(cMessage *message) override
    {
        if (message != timer) {
            socket.processMessage(message);
            return;
        }
        const auto sample = position->sample();
        const auto point = its::ReferencePosition::fromGeographic(sample.geographicPosition);
        its::vam::VAM vam;
        vam.header.stationId = par("stationId").intValue();
        vam.vam.generationDeltaTime = sample.timestamp % 65536;
        auto& parameters = vam.vam.vamParameters;
        auto& basic = parameters.basicContainer;
        basic.stationType = par("stationType").intValue();
        basic.referencePosition.latitude = point.latitude;
        basic.referencePosition.longitude = point.longitude;
        basic.referencePosition.altitude.altitudeValue = point.altitude;
        auto& motion = parameters.vruHighFrequencyContainer;
        if (sample.speed > 0)
            motion.heading.value = std::lround(10 * sample.heading) % 3600;
        motion.speed.speedValue = std::min(16382L, std::lround(100 * sample.speed));
        // TS 103 300-3 clause 6.2 and Table 15. No subprofile is inferred
        // from the simulated participant type alone.
        if (simTime() >= nextLowFrequency) {
            auto& profile = parameters.vruLowFrequencyContainer.emplace().profileAndSubprofile;
            if (basic.stationType == 1)
                profile.pedestrian = 0;
            else if (basic.stationType == 13)
                profile.animal = 0;
            else
                profile.bicyclistAndLightVruVehicle = 0;
            nextLowFrequency = simTime() + lowFrequencyInterval;
        }
        auto packet = new Packet("VAM", makeShared<BytesChunk>(its::vam::encode(std::move(vam))));
        packet->addTag<GeoNetworkingReq>()->setLifetime(SimTime(1));
        socket.prepareDatagram(packet, port);
        emit(registerSignal("reportSubmitted"), packet);
        socket.send(packet);
        scheduleAfter(interval, timer);
    }

    void socketDataArrived(BtpSocket *, Packet *packet, const BtpInd& btp) override
    {
        std::unique_ptr<Packet> owned(packet);
        const auto geo = packet->findTag<GeoNetworkingInd>();
        if (btp.getInteractive() || btp.getDestinationPort() != port || !geo || geo->getGeoBroadcast())
            return;
        VamReport report;
        try {
            report.message = its::vam::decode(packet->peekDataAsBytes()->getBytes());
        }
        catch (const cRuntimeError& error) {
            EV_WARN << "Discarding malformed VAM: " << error.what() << endl;
            return;
        }
        const auto& vam = report.message.vam;
        // Only the most recent 65.536 s epoch is unambiguous. All VAMs in
        // this profile have a one-second single-hop packet lifetime.
        const auto now = position->getTimestamp();
        const auto ageMs = (now - vam.generationDeltaTime + 65536) % 65536;
        if (ageMs >= 1000 || ageMs > now)
            return;
        report.generated = position->toSimulationTime(now - ageMs);
        emit(registerSignal("reportAge"), simTime() - report.generated);
        emit(registerSignal("reportedObjects"), 1L);
        emit(registerSignal("objectId"), static_cast<long>(report.message.header.stationId));
        const auto& point = vam.vamParameters.basicContainer.referencePosition;
        if (point.latitude != 900000001 && point.longitude != 1800000001) {
            const auto scene = position->toScene(GeoCoord(deg(1e-7 * point.latitude), deg(1e-7 * point.longitude), m(0)));
            emit(registerSignal("objectX"), std::round(scene.x * 100) / 100);
            emit(registerSignal("objectY"), std::round(scene.y * 100) / 100);
        }
        const auto speed = vam.vamParameters.vruHighFrequencyContainer.speed.speedValue;
        if (speed != 16383)
            emit(registerSignal("objectSpeed"), speed * 0.01);
        emit(registerSignal("reportReceived"), packet, &report);
    }

  public:
    ~VamService() override { cancelAndDelete(timer); }
};

Define_Module(VamService);

} // namespace inet
