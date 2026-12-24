// SPDX-License-Identifier: LGPL-3.0-or-later

#include "rodas/InetFeatures.h"
#ifndef RODAS_WITH_INET_EXTENSIONS
#include "inet/linklayer/ieee80211/mac/coordinationfunction/Hcf.h"
#include "rodas/linklayer/ieee80211/mac/contract/IDataTransmissionAdmission.h"

namespace inet::ieee80211 {

class ItsG5Hcf : public Hcf
{
  protected:
    opp_component_ptr<cModule> admissionModule;
    IDataTransmissionAdmission *admission = nullptr;
    cMessage *resumeContention = nullptr;

    virtual void initialize(int stage) override
    {
        Hcf::initialize(stage);
        if (stage == INITSTAGE_LOCAL && !par("dataAdmissionModule").stdstringValue().empty()) {
            admissionModule = getModuleByPath(par("dataAdmissionModule"));
            admission = check_and_cast<IDataTransmissionAdmission *>(admissionModule.get());
            resumeContention = new cMessage("resumeContention");
            admissionModule->subscribe(dataTransmissionAdmissionChangedSignal, this);
        }
    }

    using Hcf::hasFrameToTransmit;
    virtual bool hasFrameToTransmit(AccessCategory ac) override
    {
        if (!Hcf::hasFrameToTransmit(ac))
            return false;
        if (!admission)
            return true;
        if (!admission->isAvailable())
            return false;
        // The PPDU sequence is still unknown here. Only the off-time for
        // previous transmissions can be enforced at this point in stock HCF.
        auto start = admission->getEarliestStart({}, simTime());
        if (start <= simTime())
            return true;
        if (!resumeContention->isScheduled() || start < resumeContention->getArrivalTime())
            rescheduleAt(start, resumeContention);
        return false;
    }

    using Hcf::receiveSignal;
    virtual void receiveSignal(cComponent *source, simsignal_t id, bool value, cObject *details) override
    {
        if (id == dataTransmissionAdmissionChangedSignal && source == admissionModule.get()) {
            Enter_Method_Silent();
            // The radio may still be completing a transmission in this callback.
            rescheduleAt(simTime(), resumeContention);
        }
        else
            Hcf::receiveSignal(source, id, value, details);
    }

    virtual void handleMessage(cMessage *message) override
    {
        if (message == resumeContention)
            updateContention();
        else
            Hcf::handleMessage(message);
    }

  public:
    virtual ~ItsG5Hcf()
    {
        if (admissionModule)
            admissionModule->unsubscribe(dataTransmissionAdmissionChangedSignal, this);
        cancelAndDelete(resumeContention);
    }
};

Define_Module(ItsG5Hcf);

} // namespace inet::ieee80211
#endif
