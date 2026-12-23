// SPDX-License-Identifier: LGPL-3.0-or-later

#ifndef __RODAS_SUMOMOBILITYBASE_H
#define __RODAS_SUMOMOBILITYBASE_H

#include "inet/mobility/base/MobilityBase.h"

namespace inet {

// Vehicles and pedestrians report discrete SUMO positions and headings.
class SumoMobilityBase : public MobilityBase
{
  protected:
    virtual void updateDisplayStringFromMobilityState() const override
    {
        MobilityBase::updateDisplayStringFromMobilityState();
        if (subjectModule && par("updateDisplayStringIconRotation").boolValue()) {
            auto forward = lastOrientation.rotate(Coord::X_AXIS);
            auto direction = canvasProjection->computeCanvasDirection(lastPosition, forward);
            double angle = math::rad2deg(std::atan2(direction.y, direction.x));
            subjectModule->getDisplayString().setTagArg("it", 0, std::to_string(angle).c_str());
        }
    }
};

} // namespace inet

#endif
