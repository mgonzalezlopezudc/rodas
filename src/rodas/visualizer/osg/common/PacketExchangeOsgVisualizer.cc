//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

#include "rodas/visualizer/osg/common/PacketExchangeOsgVisualizer.h"

#include <algorithm>
#include <osg/BlendFunc>
#include <osg/LineWidth>

#include "inet/visualizer/osg/util/OsgScene.h"

namespace inet {
namespace visualizer {

Define_Module(PacketExchangeOsgVisualizer);

void PacketExchangeOsgVisualizer::initialize(int stage)
{
    PacketExchangeVisualizerBase::initialize(stage);
    if (!hasGUI() || stage != INITSTAGE_LOCAL || !par("displayExchanges"))
        return;

    senderOffset = Coord(par("senderOffsetX"), 0, par("senderOffsetZ"));
    receiverOffsetZ = par("receiverOffsetZ");
    auto color = cFigure::Color(par("lineColor").stringValue());
    lineColor.set(color.red / 255.0, color.green / 255.0, color.blue / 255.0, 1);
    layer = new osg::Geode();
    auto state = layer->getOrCreateStateSet();
    state->setMode(GL_LIGHTING, osg::StateAttribute::OFF);
    state->setAttributeAndModes(new osg::LineWidth(par("lineWidth").doubleValue()));
    state->setAttributeAndModes(new osg::BlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA));
    state->setRenderingHint(osg::StateSet::TRANSPARENT_BIN);
    osg::TopLevelScene::getSimulationScene(visualizationTargetModule)->addChild(layer);
}

void PacketExchangeOsgVisualizer::preDelete(cComponent *root)
{
    if (layer && layer->getNumParents() != 0)
        layer->getParent(0)->removeChild(layer);
    PacketExchangeVisualizerBase::preDelete(root);
}

void PacketExchangeOsgVisualizer::recordDelivery(const Submission& submission, cModule *origin, cModule *receiver)
{
    // Keep the most recent pair at the back. Reuse its geometry on the next CAM.
    auto it = std::find_if(deliveries.begin(), deliveries.end(), [&](const Delivery& d) {
        return d.originId == origin->getId() && d.receiverId == receiver->getId();
    });
    if (it != deliveries.end()) {
        it->time = simTime();
        std::rotate(it, it + 1, deliveries.end());
        return;
    }
    if (deliveries.size() == maxExchanges) {
        layer->removeDrawable(deliveries.front().line);
        deliveries.pop_front();
    }
    auto line = new osg::Geometry();
    auto points = new osg::Vec3Array(41);
    auto color = new osg::Vec4Array(1);
    color->front() = lineColor;
    line->setUseDisplayList(false);
    line->setUseVertexBufferObjects(true);
    line->setDataVariance(osg::Object::DYNAMIC);
    line->setVertexArray(points);
    line->setColorArray(color, osg::Array::BIND_OVERALL);
    line->addPrimitiveSet(new osg::DrawArrays(GL_LINE_STRIP, 0, points->size()));
    layer->addDrawable(line);
    deliveries.push_back({origin->getId(), receiver->getId(), simTime(), line, points, color});
}

void PacketExchangeOsgVisualizer::refreshDisplay() const
{
    for (const auto& delivery : deliveries) {
        auto origin = getSimulation()->getModule(delivery.originId);
        auto receiver = getSimulation()->getModule(delivery.receiverId);
        double age = (simTime() - delivery.time) / fadeOutTime;
        if (!origin || !receiver || age >= 1) {
            delivery.line->setNodeMask(0);
            continue;
        }
        auto p = getPosition(origin) + getOrientation(origin).rotate(senderOffset);
        auto q = getPosition(receiver);
        osg::Vec3 start(p.x, p.y, p.z), end(q.x, q.y, q.z + receiverOffsetZ);
        // Keep short links low and long ones within the view of a street scene.
        float lift = std::min(10.f, (end - start).length() * 0.16f);
        auto& points = *delivery.points;
        for (size_t i = 0; i < points.size(); i++) {
            float t = float(i) / (points.size() - 1);
            points[i] = start * (1 - t) + end * t + osg::Vec3(0, 0, 4 * t * (1 - t) * lift);
        }
        delivery.color->front().a() = 1 - age * age;
        points.dirty();
        delivery.color->dirty();
        delivery.line->dirtyBound();
        delivery.line->setNodeMask(~0u);
    }
}

} // namespace visualizer
} // namespace inet
