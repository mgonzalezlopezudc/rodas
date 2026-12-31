// SPDX-License-Identifier: LGPL-3.0-or-later
#include "inet/common/SimpleModule.h"
#include "inet/physicallayer/wired/ethernet/EthernetPlca.h"

namespace inet {

class PlcaStatus : public SimpleModule, public cListener
{
    cMessage *expiry = nullptr;
    bool ok = false;
    simsignal_t rxCommand = registerSignal("rxCmd");

    void initialize() override
    {
        expiry = new cMessage("plcaStatusExpiry");
        emit(registerSignal("plcaStatus"), false);
        if (par("enabled").boolValue()) {
            auto control = getModuleByPath(par("controlModule").stringValue());
            control->subscribe("controlStateChanged", this);
            if (par("watchReceivedBeacons").boolValue()) {
                if (control->par("local_nodeID").intValue() == 0 || simtime_t(par("holdTime")) <= SIMTIME_ZERO)
                    throw cRuntimeError("A beacon watchdog needs a non-coordinator and a positive hold time");
                control->subscribe(rxCommand, this);
            }
        }
    }

    void update(bool value)
    {
        if (value != ok) {
            ok = value;
            emit(registerSignal("plcaStatus"), ok);
        }
    }

    void receiveSignal(cComponent *, simsignal_t signal, intval_t state, cObject *) override
    {
        Enter_Method_Silent();
        if (signal == rxCommand) {
            if (state == EthernetPlca::CMD_BEACON) {
                rescheduleAfter(par("holdTime"), expiry);
                update(true);
            }
            return;
        }
        // A silent line need not cause a RESYNC transition in INET.
        if (par("watchReceivedBeacons").boolValue() && state != EthernetPlca::CS_DISABLE)
            return;
        // IEEE 802.3cg Figure 148-3 sets plca_active at the start of a coordinator beacon.
        if (state == EthernetPlca::CS_SEND_BEACON || state == EthernetPlca::CS_SYNCING) {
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
