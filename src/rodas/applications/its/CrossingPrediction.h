// SPDX-License-Identifier: LGPL-3.0-or-later
#pragma once

#include <algorithm>
#include <cmath>
#include "inet/common/geometry/common/Coord.h"

namespace inet::its::cpm {

// Straight road, SUMO front bumper reference. Times are offsets from the
// observation, clipped to the horizon. An absent interval has both ends -1.
struct CrossingPrediction
{
    struct Interval {
        double enter = -1, exit = -1;
        void include(double t) {
            if (enter < 0)
                enter = t;
            exit = t;
        }
    };
    Interval vehicle, walker;
    double stoppingDistance = 0, margin = 0;
    bool conflict = false;
};

struct CrossingModel
{
    double length, width, radius, acceleration, limit, horizon;
    double delay, deceleration, jerk, deviations, noise;

    CrossingPrediction predict(Coord front, Coord forward, double speed, Coord centre, Coord velocity,
                               double variance) const
    {
        CrossingPrediction result;
        // Hold speed during reaction. A zero jerk setting selects an immediate
        // step in deceleration, as in the original actuator.
        double ramp = jerk > 0 ? std::min(deceleration / jerk, std::sqrt(2 * speed / jerk)) : 0;
        double residual = speed - jerk * ramp * ramp / 2;
        result.stoppingDistance = speed * (delay + ramp) - jerk * ramp * ramp * ramp / 6 +
                                  residual * residual / (2 * deceleration);
        Coord delta = centre - front;
        double x = delta.x * forward.x + delta.y * forward.y;
        double y = delta.y * forward.x - delta.x * forward.y;
        double vx = velocity.x * forward.x + velocity.y * forward.y;
        double vy = velocity.y * forward.x - velocity.x * forward.y;
        result.margin = x - radius - result.stoppingDistance;
        double accelerate = acceleration > 0 ? std::max(0., (limit - speed) / acceleration) : 0;
        // Test the rounded corners too. Overlapping one-dimensional projections
        // alone can report a contact as the pedestrian passes a corner.
        int steps = std::ceil(horizon / 0.005);
        for (int i = 0; i <= steps; ++i) {
            double t = horizon * i / steps;
            double a = std::min(t, accelerate);
            double travel = speed * t + acceleration * a * (t - a / 2);
            double along = x + vx * t - travel;
            double dx = std::max({0., along, -length - along});
            double dy = std::max(0., std::abs(y + vy * t) - width / 2);
            // New candidate tracks have unit velocity variance and zero
            // position-velocity covariance, as in the receiving filter.
            double r = radius + deviations * std::sqrt(variance + t * t + noise * noise * t * t * t / 3);
            if (dx <= r)
                result.vehicle.include(t);
            if (dy <= r)
                result.walker.include(t);
            result.conflict |= dx * dx + dy * dy <= r * r;
        }
        return result;
    }
};

} // namespace inet::its::cpm
