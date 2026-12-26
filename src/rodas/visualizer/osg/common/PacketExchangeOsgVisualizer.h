//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

#ifndef __RODAS_PACKETEXCHANGEOSGVISUALIZER_H
#define __RODAS_PACKETEXCHANGEOSGVISUALIZER_H

#include <osg/Geode>
#include <osg/Geometry>

#include "rodas/visualizer/base/PacketExchangeVisualizerBase.h"

namespace inet {
namespace visualizer {

/** Draws recent packet deliveries in the network's OpenSceneGraph scene. */
class INET_API PacketExchangeOsgVisualizer : public PacketExchangeVisualizerBase
{
  protected:
    struct Delivery {
        int originId;
        int receiverId;
        simtime_t time;
        osg::ref_ptr<osg::Geometry> line;
        osg::ref_ptr<osg::Vec3Array> points;
        osg::ref_ptr<osg::Vec4Array> color;
    };

    osg::ref_ptr<osg::Geode> layer;
    std::deque<Delivery> deliveries;
    osg::Vec4 lineColor;
    Coord senderOffset;
    double receiverOffsetZ = 0;

    virtual void initialize(int stage) override;
    virtual void preDelete(cComponent *root) override;
    virtual void recordDelivery(const Submission& submission, cModule *origin, cModule *receiver) override;
    virtual void refreshDisplay() const override;
};

} // namespace visualizer
} // namespace inet

#endif
