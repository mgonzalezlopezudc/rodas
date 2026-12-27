// SPDX-License-Identifier: LGPL-3.0-or-later
#include <cmath>
#include "inet/common/ModuleAccess.h"
#include "inet/common/SimpleModule.h"
#include "rodas/mobility/sumo/SumoMobility.h"
#include "rodas/mobility/sumo/SumoScenarioManager.h"
namespace inet {
class PhysicalRoadSign : public SimpleModule, public cListener {
    opp_component_ptr<SumoMobility> mobility;
    opp_component_ptr<cModule> steps;
    bool active = false, entered = false, seen = false;
    void initialize() override {
        SimpleModule::initialize();
        mobility = getModuleFromPar<SumoMobility>(par("mobilityModule"), this);
        auto manager = getModuleFromPar<SumoScenarioManager>(par("managerModule"), this);
        double a=par("recognitionX"), b=par("entryX"), c=par("exitX"), v=par("limit");
        if (!std::isfinite(a) || !std::isfinite(b) || !std::isfinite(c) || !std::isfinite(v) || a>=b || b>=c || v<=0)
            throw cRuntimeError("Invalid sign geometry or limit");
        steps = manager->getParentModule();
        steps->subscribe(SumoScenarioManager::stepCompletedSignal, this);
    }
    void receiveSignal(cComponent *, simsignal_t, const SimTime&, cObject *) override {
        Enter_Method_Silent();
        if (!mobility->hasLiveSample()) {
            if (active) { mobility->releaseSpeedLimit(this); active=false; emit(registerSignal("withdrawn"),1L); }
            return;
        }
        const auto x=mobility->getCurrentPosition().x;
        if (!seen && x>=par("recognitionX").doubleValue() && x<par("exitX").doubleValue() && mobility->getCurrentAngularPosition().rotate(Coord::X_AXIS).x>0) {
            seen=active=true; mobility->requestSpeedLimit(this, par("limit"));
            emit(registerSignal("recognized"),mobility->getCurrentVelocity().length());
        }
        if (seen && !entered && x>=par("entryX").doubleValue()) {
            entered=true; emit(registerSignal("entrySpeed"),mobility->getCurrentVelocity().length());
        }
        if (active && x>=par("exitX").doubleValue()) {
            active=false; mobility->releaseSpeedLimit(this); emit(registerSignal("withdrawn"),1L);
        }
    }
    void handleMessage(cMessage *) override { throw cRuntimeError("Unexpected physical sign message"); }
  public:
    ~PhysicalRoadSign() override {
        if (steps) steps->unsubscribe(SumoScenarioManager::stepCompletedSignal,this);
        if (active && mobility) mobility->releaseSpeedLimit(this);
    }
};
Define_Module(PhysicalRoadSign);
}
