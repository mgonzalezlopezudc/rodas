//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

#include <cmath>

#include "inet/common/ModuleAccess.h"
#include "rodas/applications/its/DenmService.h"
#include "rodas/mobility/sumo/SumoScenarioManager.h"

namespace inet {

class CrossingRiskDetector : public SimpleModule, public cListener
{
  private:
    opp_component_ptr<SumoScenarioManager> manager;
    opp_component_ptr<DenmService> denm;
    bool detected = false;

    void initialize() override
    {
        SimpleModule::initialize();
        manager = getModuleFromPar<SumoScenarioManager>(par("managerModule"), this);
        if (par("broadcast"))
            denm = getModuleFromPar<DenmService>(par("denmModule"), this);
        for (auto name : {"turningVehicle", "throughVehicle", "turningLane", "throughLane"})
            if (par(name).stdstringValue().empty())
                throw cRuntimeError("Missing crossing parameter %s", name);
        for (auto name : {"turningCrossing", "throughCrossing", "horizon", "maxSeparation"})
            if (!std::isfinite(par(name).doubleValue()) || par(name).doubleValue() < 0)
                throw cRuntimeError("Invalid crossing parameter %s", name);
        if (par("turningVehicle").stdstringValue() == par("throughVehicle").stdstringValue() ||
                par("turningLane").stdstringValue() == par("throughLane").stdstringValue() ||
                !(std::abs(par("latitude").doubleValue()) <= 90) || !(std::abs(par("longitude").doubleValue()) <= 180) ||
                par("validity").intValue() < 1 || par("validity").intValue() > 86400 ||
                par("radius").intValue() < 1 || par("radius").intValue() > 65535)
            throw cRuntimeError("Invalid crossing pair, location or warning parameters");
        manager->subscribe(SumoScenarioManager::stepCompletedSignal, this);
    }

    void receiveSignal(cComponent *, simsignal_t, const SimTime&, cObject *) override
    {
        Enter_Method_Silent();
        const auto& vehicles = manager->getSnapshot().vehicles;
        const auto turn = vehicles.find(par("turningVehicle").stringValue());
        const auto through = vehicles.find(par("throughVehicle").stringValue());
        if (turn == vehicles.end() || through == vehicles.end())
            return;
        const auto& a = turn->second;
        const auto& b = through->second;
        if (!a.approach || !b.approach || !a.approach->lanePosition || !b.approach->lanePosition)
            throw cRuntimeError("Crossing detection requires SUMO lane observations");
        if (a.approach->laneId != par("turningLane").stringValue() || b.approach->laneId != par("throughLane").stringValue())
            return;
        const double turnDistance = par("turningCrossing").doubleValue() - *a.approach->lanePosition;
        const double throughDistance = par("throughCrossing").doubleValue() - *b.approach->lanePosition;
        emit(registerSignal("turningDistance"), turnDistance);
        emit(registerSignal("throughDistance"), throughDistance);
        emit(registerSignal("turningSpeed"), a.speed);
        emit(registerSignal("throughSpeed"), b.speed);
        if (par("monitorOnly") || detected || turnDistance <= 0 || throughDistance <= 0 || a.speed <= 0 || b.speed <= 0)
            return;
        const double turnTime = turnDistance / a.speed;
        const double throughTime = throughDistance / b.speed;
        if (std::max(turnTime, throughTime) > par("horizon").doubleValue() ||
                std::abs(turnTime - throughTime) > par("maxSeparation").doubleValue())
            return;

        detected = true;
        emit(registerSignal("riskDetected"), 1L);
        EV_INFO << "Crossing risk: turning arrival in " << turnTime << " s, through arrival in " << throughTime << " s" << endl;
        if (!par("broadcast").boolValue())
            return;
        DenmService::Event event;
        event.position.latitude = std::lround(1e7 * par("latitude").doubleValue());
        event.position.longitude = std::lround(1e7 * par("longitude").doubleValue());
        event.area.latitude = event.position.latitude;
        event.area.longitude = event.position.longitude;
        event.area.distanceA = par("radius").intValue();
        event.validityDuration = par("validity").intValue();
        // ETSI ITS CDD V2.4.1, collisionRisk97 / crossingCollisionRisk.
        event.cause = 97;
        event.subCause = 2;
        event.approachingPath = {{0, 0, 0}};
        denm->trigger(event);
    }

  public:
    ~CrossingRiskDetector() override
    {
        if (manager)
            manager->unsubscribe(SumoScenarioManager::stepCompletedSignal, this);
    }
};

Define_Module(CrossingRiskDetector);

} // namespace inet
