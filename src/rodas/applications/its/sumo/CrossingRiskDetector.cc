//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

#include <cmath>
#include <sstream>
#include "rodas/applications/its/CpmCodec.h"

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
    opp_component_ptr<cModule> sensor;
    std::vector<Coord> turnShape, throughShape;

    std::vector<Coord> laneShape(const char *id)
    {
        for (auto edge : par("lanes").xmlValue()->getChildrenByTagName("edge")) {
            for (auto lane : edge->getChildrenByTagName("lane")) {
                if (!lane->getAttribute("id") || strcmp(id, lane->getAttribute("id")) || !lane->getAttribute("shape"))
                    continue;
                std::vector<Coord> points;
                std::istringstream input(lane->getAttribute("shape"));
                double x, y;
                char comma;
                while (input >> x >> comma >> y) {
                    if (comma != ',')
                        throw cRuntimeError("Invalid lane coordinates for %s", id);
                    points.emplace_back(x, y, 0);
                }
                if (points.size() >= 2 && input.eof())
                    return points;
            }
        }
        throw cRuntimeError("Missing or incomplete lane shape for %s", id);
    }

    // Salzburg uses metre coordinates without a network offset. Project
    // onto the nearest segment and accumulate arc length from the start.
    static double project(const std::vector<Coord>& shape, const Coord& point)
    {
        double arc = 0, nearest = INFINITY, result = 0;
        for (size_t i = 1; i < shape.size(); ++i) {
            Coord delta = shape[i] - shape[i - 1];
            double length = delta.length();
            if (length == 0)
                continue;
            auto p = point - shape[i - 1];
            double u = std::clamp((p.x * delta.x + p.y * delta.y) / (length * length), 0., 1.);
            double distance = (p - delta * u).length();
            if (distance < nearest) {
                nearest = distance;
                result = arc + u * length;
            }
            arc += length;
        }
        return result;
    }

    void receiveSignal(cComponent *, simsignal_t, cObject *value, cObject *) override
    {
        Enter_Method_Silent();
        auto frame = check_and_cast<its::cpm::SensorFrame *>(value);
        const its::cpm::Object *car = nullptr, *bike = nullptr;
        for (const auto& o : frame->objects) {
            if (o.kind == its::cpm::Kind::CAR)
                car = &o;
            if (o.kind == its::cpm::Kind::CYCLIST)
                bike = &o;
        }
        if (!car || !bike)
            return;
        double age = (simTime() - frame->measured).dbl();
        double a = car->speedCms / 100., b = bike->speedCms / 100.;
        evaluate(par("turningCrossing").doubleValue() - project(turnShape, front(frame->origin, *car)) - a * age,
                 par("throughCrossing").doubleValue() - project(throughShape, front(frame->origin, *bike)) - b * age, a, b);
    }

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
        if (!par("sensorModule").stdstringValue().empty()) {
            sensor = getModuleFromPar<cModule>(par("sensorModule"), this);
            turnShape = laneShape(par("turningLane"));
            throughShape = laneShape(par("throughLane"));
            sensor->subscribe("observation", this);
        }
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
        if (!sensor)
            evaluate(turnDistance, throughDistance, a.speed, b.speed);
    }

    void evaluate(double turnDistance, double throughDistance, double carSpeed, double riderSpeed)
    {
        if (par("monitorOnly") || detected || turnDistance <= 0 || throughDistance <= 0 || carSpeed <= 0 || riderSpeed <= 0)
            return;
        const double turnTime = turnDistance / carSpeed;
        const double throughTime = throughDistance / riderSpeed;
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
        if (sensor)
            sensor->unsubscribe("observation", this);
        if (manager)
            manager->unsubscribe(SumoScenarioManager::stepCompletedSignal, this);
    }
};

Define_Module(CrossingRiskDetector);

} // namespace inet
