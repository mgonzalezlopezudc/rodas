// SPDX-License-Identifier: LGPL-3.0-or-later
#include "rodas/applications/automotive/management/CanNmDemo.h"
#include "rodas/applications/automotive/management/UdpNmDemo.h"
#include "inet/common/packet/Packet.h"
#include "inet/common/packet/chunk/BytesChunk.h"
namespace inet::can {
class LinDoorTrigger : public cSimpleModule, public cListener
{
    bool sent = false;
    opp_component_ptr<cComponent> bus;
    void initialize() override {
        bus = getModuleByPath(par("busModule"));
        if (!bus) throw cRuntimeError("Missing LIN bus");
        bus->subscribe("linFrame", this);
    }
    void receiveSignal(cComponent *, simsignal_t, cObject *obj, cObject *) override {
        auto packet = check_and_cast<Packet *>(obj);
        auto bytes = packet->peekDataAsBytes()->getBytes();
        if (!sent && simTime() >= simtime_t(par("after")) && bytes.size() >= 4 && bytes[1] == 0x92 && bytes[2] != 0) {
            sent = true;
            auto app = check_and_cast<CanNmDemo *>(getModuleByPath(par("bodyModule")));
            app->requestFromDoor(bytes[2]);
            if (*par("udpModule").stringValue())
                check_and_cast<UdpNmDemo *>(getModuleByPath(par("udpModule")))->request();
            emit(registerSignal("doorRequest"), long(bytes[2]));
        }
    }
    void handleMessage(cMessage *msg) override { delete msg; }
    ~LinDoorTrigger() override { if (bus) bus->unsubscribe("linFrame", this); }
};
Define_Module(LinDoorTrigger);
}
