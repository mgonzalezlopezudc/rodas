// SPDX-License-Identifier: LGPL-3.0-or-later

#include "inet/common/packet/Packet.h"
#include "rodas/applications/its/DenmService.h"
#include "rodas/networklayer/geonetworking/ItsPosition.h"

namespace inet {

class WarningUpdates : public cSimpleModule, public cListener
{
    opp_component_ptr<DenmService> source, receiver;
    ItsPosition *position = nullptr;
    its::DenmActionId action;
    cMessage *timer = nullptr;
    int submitted = 0;

    void initialize() override
    {
        source = check_and_cast<DenmService *>(getModuleByPath("^.front.denm"));
        receiver = check_and_cast<DenmService *>(getModuleByPath("^.rear.denm"));
        position = check_and_cast<ItsPosition *>(getModuleByPath("^.front.position"));
        source->subscribe("denmSubmitted", this);
        receiver->subscribe("denmReceived", this);
        timer = new cMessage("refresh brake warning");
    }

    void receiveSignal(cComponent *origin, simsignal_t, cObject *value, cObject *) override
    {
        Enter_Method_Silent();
        auto packet = check_and_cast<Packet *>(value);
        auto report = its::Denm::decode(packet->peekDataAsBytes()->getBytes());
        if (origin == source && submitted == 0)
            action = report.actionId;
        if (report.actionId < action || action < report.actionId)
            return;
        // The reference timestamp identifies each distinct version of the same action.
        emit(registerSignal(origin == source ? "offered" : "accepted"), position->toSimulationTime(report.referenceTime));
        if (origin == source && ++submitted < 10)
            scheduleAfter(SimTime(100, SIMTIME_MS), timer);
    }

    void handleMessage(cMessage *) override
    {
        DenmService::Event event;
        event.position = its::ReferencePosition::fromGeographic(position->sample().geographicPosition);
        event.area.latitude = event.position.latitude;
        event.area.longitude = event.position.longitude;
        event.area.distanceA = 250;
        event.validityDuration = 1;
        event.cause = 99;
        event.subCause = 1;
        event.approachingPath = {{0, 0, 0}};
        source->update(action, event);
    }

  public:
    ~WarningUpdates() override
    {
        if (source)
            source->unsubscribe("denmSubmitted", this);
        if (receiver)
            receiver->unsubscribe("denmReceived", this);
        cancelAndDelete(timer);
    }
};

Define_Module(WarningUpdates);

} // namespace inet
