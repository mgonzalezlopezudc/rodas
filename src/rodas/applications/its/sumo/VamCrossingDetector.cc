//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

#include <cmath>
#include "rodas/applications/its/CpmCodec.h"

#include "inet/common/ModuleAccess.h"
#include "rodas/applications/its/VamReport.h"
#include "rodas/mobility/sumo/SumoMobility.h"
#include "rodas/networklayer/geonetworking/ItsPosition.h"

namespace inet {

class VamCrossingDetector : public SimpleModule, public cListener
{
    opp_component_ptr<cModule> vam;
    opp_component_ptr<SumoMobility> mobility;
    opp_component_ptr<ItsPosition> position;
    std::optional<simtime_t> lastFix;
    bool detected = false;
    cMessage *timer = nullptr;
    std::optional<its::cpm::Report> pending;

    void evaluate(const its::cpm::Report& message)
    {
        if (message.reference.latitude == 900000001 || message.reference.longitude == 1800000001)
            return;
        auto origin = position->toScene(GeoCoord(deg(1e-7 * message.reference.latitude), deg(1e-7 * message.reference.longitude), m(0)));
        for (const auto& o : message.objects) {
            if (detected || o.kind != its::cpm::Kind::CYCLIST || o.speedCms <= 0 || o.speedCms >= 16382 ||
                o.directionDecideg < 0 || o.directionDecideg >= 3600 || o.yawDecideg < 0 || o.yawDecideg >= 3600 ||
                o.lengthDm <= 0 || o.lengthDm >= 255 || std::abs(o.eastCm) >= 131071 || std::abs(o.northCm) >= 131071)
                continue;
            auto age = simTime() - position->toSimulationTime(message.timeMs + o.deltaMs);
            emit(registerSignal("decisionAge"), age);
            if (age < SIMTIME_ZERO || age > par("maxReportAge")) {
                emit(registerSignal("staleReport"), 1L);
                continue;
            }
            // Restore SUMO's front reference from a centred bounding box.
            predict(its::cpm::front(origin, o), (900 - o.directionDecideg) * M_PI / 1800, 0.01 * o.speedCms, age);
        }
    }

    void handleMessage(cMessage *) override
    {
        if (pending)
            evaluate(*pending);
    }

    void initialize() override
    {
        SimpleModule::initialize();
        for (auto name : {"turningCrossing", "horizon", "maxSeparation", "maxReportAge", "maxLateralDistance"})
            if (!std::isfinite(par(name).doubleValue()) || par(name).doubleValue() < 0)
                throw cRuntimeError("Invalid VAM crossing parameter %s", name);
        for (auto name : {"conflictX", "conflictY"})
            if (!std::isfinite(par(name).doubleValue()))
                throw cRuntimeError("Invalid VAM crossing coordinate %s", name);
        vam = getModuleFromPar<cModule>(par("vamModule"), this);
        mobility = getModuleFromPar<SumoMobility>(par("mobilityModule"), this);
        position = getModuleFromPar<ItsPosition>(par("positionModule"), this);
        vam->subscribe("reportReceived", this);
        if (par("useCpm").boolValue() && par("decisionTime").doubleValue() >= 0) {
            timer = new cMessage("evaluateCyclist");
            scheduleAt(par("decisionTime"), timer);
        }
    }

    void receiveSignal(cComponent *, simsignal_t, cObject *, cObject *details) override
    {
        Enter_Method_Silent();
        if (par("useCpm")) {
            const auto& m = check_and_cast<its::cpm::CpmReport *>(details)->message;
            if (!timer)
                evaluate(m);
            else if (timer->isScheduled() && std::any_of(m.objects.begin(), m.objects.end(),
                    [](const auto& o) { return o.kind == its::cpm::Kind::CYCLIST; }))
                pending = m;
            return;
        }
        const auto& report = *check_and_cast<VamReport *>(details);
        const auto& parameters = report.message.vam.vamParameters;
        if (detected || report.message.header.stationId != par("riderId").intValue() ||
                parameters.basicContainer.stationType != 2 || parameters.vruClusterInformationContainer)
            return;
        const auto age = simTime() - report.generated;
        if (age < SIMTIME_ZERO || age > par("maxReportAge") || (lastFix && report.generated <= *lastFix)) {
            emit(registerSignal("staleReport"), 1L);
            return;
        }
        lastFix = report.generated;
        const auto& point = parameters.basicContainer.referencePosition;
        const auto& motion = parameters.vruHighFrequencyContainer;
        if (point.latitude == 900000001 || point.longitude == 1800000001 || motion.heading.value > 3600 ||
                motion.speed.speedValue == 0 || motion.speed.speedValue >= 16382)
            return;
        auto p = position->toScene(GeoCoord(deg(1e-7 * point.latitude), deg(1e-7 * point.longitude), m(0)));
        predict(p, motion.heading.value * M_PI / 1800, 0.01 * motion.speed.speedValue, age);
    }

    void predict(const Coord& p, double heading, double speed, simtime_t age)
    {
        const auto approach = mobility->getApproach();
        if (!approach || !approach->lanePosition || approach->laneId != par("turningLane").stringValue())
            return;
        const double carSpeed = mobility->getCurrentVelocity().length();
        const double carDistance = par("turningCrossing").doubleValue() - *approach->lanePosition;
        if (carDistance <= 0 || carSpeed <= 0)
            return;

        // Project the displacement to the conflict point onto and across the reported
        // direction of travel. WGS-84 headings count clockwise from north.
        const double dx = par("conflictX").doubleValue() - p.x;
        const double dy = par("conflictY").doubleValue() - p.y;
        const double along = dx * std::sin(heading) + dy * std::cos(heading);
        const double across = -dx * std::cos(heading) + dy * std::sin(heading);
        if (std::abs(across) > par("maxLateralDistance").doubleValue())
            return;
        const double riderEta = along / speed - age.dbl();
        const double carEta = carDistance / carSpeed;
        emit(registerSignal("turningEta"), carEta);
        emit(registerSignal("throughEta"), riderEta);
        if (riderEta <= 0 || std::max(carEta, riderEta) > par("horizon").doubleValue() ||
                std::abs(carEta - riderEta) > par("maxSeparation").doubleValue())
            return;
        detected = true;
        emit(registerSignal("crossingRisk"), 1L);
    }

  public:
    ~VamCrossingDetector() override
    {
        cancelAndDelete(timer);
        if (vam)
            vam->unsubscribe("reportReceived", this);
    }
};

Define_Module(VamCrossingDetector);

} // namespace inet
