// SPDX-License-Identifier: LGPL-3.0-or-later
#include "inet/common/SimpleModule.h"
#include "inet/physicallayer/wired/ethernet/EthernetPlca.h"

namespace inet {

class PlcaStatus : public SimpleModule, public cListener
{
    cMessage *expiry = nullptr;
    bool ok = false;

    void initialize() override
    {
        expiry = new cMessage("plcaStatusExpiry");
        emit(registerSignal("plcaStatus"), false);
        if (par("enabled").boolValue())
            getModuleByPath(par("controlModule").stringValue())->subscribe("controlStateChanged", this);
    }

    void update(bool value)
    {
        if (value != ok) {
            ok = value;
            emit(registerSignal("plcaStatus"), ok);
        }
    }

    void receiveSignal(cComponent *, simsignal_t, intval_t state, cObject *) override
    {
        Enter_Method_Silent();
        if (state == EthernetPlca::CS_SYNCING) {
            cancelEvent(expiry);
            update(true);
        }
        else if (state == EthernetPlca::CS_DISABLE) {
            cancelEvent(expiry);
            update(false);
        }
        else if (ok && !expiry->isScheduled() &&
                (state == EthernetPlca::CS_RESYNC || state == EthernetPlca::CS_RECOVER))
            scheduleAfter(par("holdTime"), expiry);
    }

    void handleMessage(cMessage *message) override
    {
        update(false);
    }

  public:
    ~PlcaStatus() override { cancelAndDelete(expiry); }
};

Define_Module(PlcaStatus);

} // namespace inet
