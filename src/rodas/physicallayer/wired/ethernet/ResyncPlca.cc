// SPDX-License-Identifier: LGPL-3.0-or-later
#include "inet/physicallayer/wired/ethernet/EthernetPlca.h"

namespace inet::physicallayer {

class ResyncPlca : public EthernetPlca, public cListener
{
    cMessage *invalidBeaconTimer = nullptr;
    bool skipCarrier = false;

    void initialize(int stage) override
    {
        EthernetPlca::initialize(stage);
        if (stage == INITSTAGE_LOCAL && local_nodeID != 0) {
            if (local_nodeID < 1 || local_nodeID >= 255)
                throw cRuntimeError("PLCA participant ID must be in 1..254");
            invalidBeaconTimer = new cMessage("invalidBeaconTimer");
            // Process a BEACON on the deadline before expiring validation,
            // and expire before INET's opportunity timer (priority 100).
            invalidBeaconTimer->setSchedulingPriority(50);
            subscribe(controlStateChangedSignal, this);
            subscribe(rxCmdSignal, this);
        }
    }

    // SYNCING can be transient within a single call to INET's control FSM.
    // Observe entry synchronously, including a BEACON already reported by the PHY.
    void receiveSignal(cComponent *, simsignal_t signal, intval_t value, cObject *) override
    {
        if (signal == rxCmdSignal) {
            if (value == CMD_BEACON)
                cancelEvent(invalidBeaconTimer);
        }
        else if (value == CS_SYNCING && rx_cmd != CMD_BEACON)
            rescheduleAfter(SimTime(4, SIMTIME_US), invalidBeaconTimer);
        else if (value == CS_RESYNC)
            cancelEvent(invalidBeaconTimer);
    }

    void resync()
    {
        cancelEvent(to_timer);
        cancelEvent(beacon_det_timer);
        cancelEvent(burst_timer);
        toStartTime = -1;
        committed = false;
        controlFsm.setState(CS_RESYNC, "CS_RESYNC");
    }

    void handleSelfMessage(cMessage *message) override
    {
        if (message != invalidBeaconTimer)
            return EthernetPlca::handleSelfMessage(message);
        resync();
        // A short opportunity can already have started a local transmission.
        // Leave its data path intact and ignore the remainder of this carrier.
        skipCarrier = CRS;
    }

    void handleWithControlFSM() override
    {
        // In RESYNC a peer COMMIT or DATA is not a new timing reference.
        // INET reports its receive command before raising carrier sense.
        // Keep the data FSM running, but do not advance a stale opportunity.
        if (!CRS)
            skipCarrier = false;
        else if (local_nodeID != 0 && controlFsm.getState() == CS_RESYNC && (receiving || TX_EN))
            skipCarrier = true;
        if (skipCarrier)
            return;
        EthernetPlca::handleWithControlFSM();
        // INET enters WAIT_TO in the same call that increments curID.
        // Cancel that wait before time advances or another event can use it.
        if (local_nodeID != 0 && curID == 255 && controlFsm.getState() == CS_WAIT_TO)
            resync();
    }

  public:
    ~ResyncPlca() override { cancelAndDelete(invalidBeaconTimer); }
};

Define_Module(ResyncPlca);

} // namespace inet::physicallayer
