//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

#include "rodas/environment/sumo/SumoPhysicalEnvironment.h"

#include <algorithm>
#include <cmath>
#include <cstdlib>

#include "inet/common/geometry/object/LineSegment.h"

namespace inet {
namespace physicalenvironment {

Define_Module(SumoPhysicalEnvironment);

void SumoPhysicalEnvironment::initialize(int stage)
{
    PhysicalEnvironment::initialize(stage);
    if (stage == INITSTAGE_LOCAL) {
        manager.reference(this, "sumoManagerModule", true);
        if (objectCache)
            throw cRuntimeError("A static object cache cannot track moving SUMO vehicles");
        auto config = par("vehicleGeometry").xmlValue();
        if (strcmp(config->getTagName(), "vehicles") != 0)
            throw cRuntimeError("Expected a vehicles element for vehicleGeometry");
        for (auto element : config->getChildren()) {
            if (strcmp(element->getTagName(), "vehicle") != 0)
                throw cRuntimeError("Expected a vehicle element in vehicleGeometry");
            auto id = element->getAttribute("type");
            if (!id || !*id || geometries.count(id))
                throw cRuntimeError("Vehicle geometry requires a unique nonempty type");
            auto number = [element](const char *name, bool positive) {
                const char *value = element->getAttribute(name);
                char *end = nullptr;
                double result = value ? std::strtod(value, &end) : NAN;
                if (!value || end == value || *end || !std::isfinite(result) || (positive && result <= 0))
                    throw cRuntimeError("Invalid vehicle geometry attribute %s", name);
                return result;
            };
            Coord bodySize(number("bodyLength", true), number("bodyWidth", true), number("bodyHeight", true));
            Coord cabinSize(number("cabinLength", true), number("cabinWidth", true), number("cabinHeight", true));
            geometries.emplace(id, std::make_unique<VehicleGeometry>(bodySize, cabinSize,
                    number("bodyOffset", false), number("cabinOffset", false)));
        }
        if (!geometries.empty())
            manager->requestVehicleTypes();
    }
}

void SumoPhysicalEnvironment::updateVehicles() const
{
    // Query the committed snapshot directly: radio queries can precede
    // stepCompleted during a mobility update. Never retain departed cars.
    const auto& snapshot = manager->getSnapshot();
    if (snapshot.time == vehicleTime)
        return;

    vehicleObjects.clear();
    for (const auto& entry : snapshot.vehicles) {
        const auto& id = entry.first;
        const auto& state = entry.second;
        Quaternion orientation(EulerAngles(deg(90 - state.heading), rad(0), rad(0)));
        auto addPart = [&](const char *name, const Cuboid& shape, const Coord& offset, const char *material) {
            Coord center = state.position + orientation.rotate(offset);
            // Half the diagonal encloses the cuboid at every heading. Allow a
            // micrometre of roundoff at tangencies in SUMO world coordinates.
            const double radius = shape.computeBoundingBoxSize().length() / 2 + 1e-6;
            auto object = std::make_unique<PhysicalObject>((id + name).c_str(), -1, center, orientation,
                    &shape, MaterialRegistry::getInstance().getMaterial(material), 1, cFigure::BLACK, cFigure::GREY, 1, nullptr, nullptr);
            vehicleObjects.push_back({center, radius * radius, std::move(object)});
        };
        // SUMO reports the centre of the front bumper, facing along local +X.
        auto geometry = geometries.find(state.typeId);
        if (geometry == geometries.end()) {
            addPart("-body", body, Coord(-2.25, 0, 0.45), "aluminium");
            addPart("-cabin", cabin, Coord(-2.65, 0, 1.21), "glass");
        }
        else {
            const auto& g = *geometry->second;
            double bodyHeight = g.body.computeBoundingBoxSize().z;
            double cabinHeight = g.cabin.computeBoundingBoxSize().z;
            addPart("-body", g.body, Coord(g.bodyOffset, 0, bodyHeight / 2), "aluminium");
            addPart("-cabin", g.cabin, Coord(g.cabinOffset, 0, bodyHeight + cabinHeight / 2), "glass");
        }
    }
    vehicleTime = snapshot.time;
}

int SumoPhysicalEnvironment::getNumObjects() const
{
    updateVehicles();
    return PhysicalEnvironment::getNumObjects() + vehicleObjects.size();
}

const PhysicalObject *SumoPhysicalEnvironment::getObject(int index) const
{
    int fixedCount = PhysicalEnvironment::getNumObjects();
    if (index < fixedCount)
        return PhysicalEnvironment::getObject(index);
    updateVehicles();
    return vehicleObjects.at(index - fixedCount).object.get();
}

void SumoPhysicalEnvironment::visitObjects(const IVisitor *visitor, const LineSegment& lineSegment) const
{
    PhysicalEnvironment::visitObjects(visitor, lineSegment);
    updateVehicles();
    const auto& start = lineSegment.getPoint1();
    const Coord direction = lineSegment.getPoint2() - start;
    const double lengthSquared = direction.squareLength();
    const double inverseLengthSquared = std::isnormal(lengthSquared) ? 1 / lengthSquared : 0;
    for (const auto& part : vehicleObjects) {
        // Leave degenerate segments and all possible hits to the exact visitor.
        if (inverseLengthSquared > 0) {
            const Coord toCenter = part.center - start;
            const double fraction = std::clamp((toCenter * direction) * inverseLengthSquared, 0.0, 1.0);
            if ((toCenter - direction * fraction).squareLength() > part.radiusSquared)
                continue;
        }
        visitor->visit(part.object.get());
    }
}

} // namespace physicalenvironment
} // namespace inet
