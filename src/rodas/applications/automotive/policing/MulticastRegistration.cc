// SPDX-License-Identifier: LGPL-3.0-or-later
#include "inet/linklayer/ethernet/contract/IMacForwardingTable.h"
#include "inet/networklayer/common/NetworkInterface.h"
#include "inet/networklayer/contract/IInterfaceTable.h"

namespace inet::automotive {

class MulticastRegistration : public cSimpleModule
{
  protected:
    cMessage *join = nullptr;

    void initialize() override
    {
        scheduleAt(par("joinAt"), join = new cMessage("registerListener"));
    }

    void handleMessage(cMessage *message) override
    {
        auto bridge = getModuleByPath(par("bridge").stringValue());
        if (!bridge || message != join)
            throw cRuntimeError("Expected a scheduled bridge registration");
        auto table = check_and_cast<IMacForwardingTable *>(bridge->getSubmodule("macTable"));
        auto interfaces = check_and_cast<IInterfaceTable *>(bridge->getSubmodule("interfaceTable"));
        auto port = interfaces->findInterfaceByName(par("port").stringValue());
        MacAddress group(par("group").stringValue());
        auto vid = par("vid").intValue();
        if (!port || !group.isMulticast() || group.isBroadcast() || vid < 0 || vid > 4094)
            throw cRuntimeError("Invalid multicast listener registration");
        auto members = table->getMulticastAddressForwardingInterfaces(group, vid);
        if (std::find(members.begin(), members.end(), port->getInterfaceId()) == members.end())
            table->addMulticastAddressForwardingInterface(port->getInterfaceId(), group, vid);
    }

  public:
    ~MulticastRegistration() override { cancelAndDelete(join); }
};

Define_Module(MulticastRegistration);

} // namespace inet::automotive
