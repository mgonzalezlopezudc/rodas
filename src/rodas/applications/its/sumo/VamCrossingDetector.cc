//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

#include <cmath>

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

    void initialize() override
    {
        SimpleModule::initialize();
        for (auto name : {"turningCrossing", "horizon", "maxSeparation", "maxReportAge", "maxLateralDistance"})
            if (!std::isfinite(par(name).doubleValue()) || par(name).doubleValue() < 0)
                throw cRuntimeError("Invalid VAM crossing parameter %s", name);
        vam = getModuleFromPar<cModule>(par("vamModule"), this);
        mobility = getModuleFromPar<SumoMobility>(par("mobilityModule"), this);
        position = getModuleFromPar<ItsPosition>(par("positionModule"), this);
        vam->subscribe("reportReceived", this);
    }

    void receiveSignal(cComponent *, simsignal_t, cObject *, cObject *details) override
    {
        Enter_Method_Silent();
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
        const auto approach = mobility->getApproach();
        if (!approach || !approach->lanePosition || approach->laneId != par("turningLane").stringValue())
            return;
        const double carSpeed = mobility->getCurrentVelocity().length();
        const double carDistance = par("turningCrossing").doubleValue() - *approach->lanePosition;
        if (carDistance <= 0 || carSpeed <= 0)
            return;

        const auto p = position->toScene(GeoCoord(deg(1e-7 * point.latitude), deg(1e-7 * point.longitude), m(0)));
        // Project the displacement to the origin onto and across the reported
        // direction of travel. WGS-84 headings count clockwise from north.
        const double heading = motion.heading.value * M_PI / 1800;
        const double along = -p.x * std::sin(heading) - p.y * std::cos(heading);
        const double across = p.x * std::cos(heading) - p.y * std::sin(heading);
        if (std::abs(across) > par("maxLateralDistance").doubleValue())
            return;
        const double riderEta = along / (0.01 * motion.speed.speedValue) - age.dbl();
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
        if (vam)
            vam->unsubscribe("reportReceived", this);
    }
};

Define_Module(VamCrossingDetector);

} // namespace inet
