//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

#include <cmath>
#include <map>
#include <memory>
#include "rodas/applications/automotive/vehicle/BrakeSecurity.h"
#include "inet/common/packet/chunk/BytesChunk.h"

#include "rodas/applications/automotive/vehicle/BrakeCommand.h"
#include "rodas/applications/canapp/CanApp.h"
#include "rodas/applications/its/DenmService.h"
#include "inet/common/ModuleAccess.h"
#include "inet/common/packet/Packet.h"
#include "rodas/networklayer/geonetworking/ItsPosition.h"

#include "rodas/applications/automotive/e2e/Protection.h"

namespace inet::automotive {

class BrakeCanApp : public can::CanApp, public cListener
{
  protected:
    opp_component_ptr<DenmService> denm;
    opp_component_ptr<cModule> crossingDetector;
    opp_component_ptr<cModule> perception;
    opp_component_ptr<cModule> directSink;
    uint16_t lifetimeMs = 0;
    int64_t timestampOffsetMs = 0;
    bool renewable = false;
    opp_component_ptr<ItsPosition> position;
    std::map<its::DenmActionId, int64_t> deadlinesMs;
    bool multiEvent = false;
    uint8_t decelerationTenths = 0;
    std::optional<e2e::Stream> protection;
    uint8_t counter = 0, serial = 0;
    std::optional<BrakeSecurity> security;
    opp_component_ptr<cModule> processor;
    std::vector<uint8_t> previous;
    std::string fault;
    uint8_t faultSerial = 0;
    BrakeCommand command = {};
    long session = 0;

    void handleStartOperation(LifecycleOperation *operation) override
    {
        ++session;
        CanApp::handleStartOperation(operation);
    }

    void handleCrashOperation(LifecycleOperation *operation) override
    {
        if (security) security->recoverAfterCrash();
        CanApp::handleCrashOperation(operation);
    }

    void initialize(int stage) override
    {
        CanApp::initialize(stage);
        if (stage == INITSTAGE_LOCAL) {
            multiEvent = par("multiEvent");
            double offset = par("timestampOffset").doubleValueInUnit("ms");
            if (!std::isfinite(offset) || std::abs(offset - std::round(offset)) > 1e-9 || std::abs(offset) > UINT32_MAX)
                throw cRuntimeError("Timestamp offset must be a whole number of milliseconds within the 32-bit range");
            timestampOffsetMs = std::llround(offset);
            if (par("authenticated")) {
                if (!multiEvent || frameFormat != can::CAN_FBFF)
                    throw cRuntimeError("Brake authentication requires multi-event CAN FD base frames");
                auto initial = par("initialFreshness").intValue();
                if (initial < 0 || uint64_t(initial) > UINT32_MAX)
                    throw cRuntimeError("Initial brake freshness must be in the range 0..4294967295");
                security.emplace(static_cast<uint32_t>(initial));
                security->configureUpdate(*this);
            }
            fault = par("simulationFault").stdstringValue();
            if (!fault.empty()) {
                auto selected = par("faultSerial").intValue();
                if (!security || selected < 1 || selected > 255 || ((fault == "badChecksum" || fault == "repeatCounter") && !par("protectedSnapshot").boolValue()))
                    throw cRuntimeError("Invalid security fault configuration");
                faultSerial = selected;
            }
            if (par("protectedSnapshot")) {
                if (!multiEvent || par("dataId").intValue() < 0 || par("dataId").intValue() > 65535)
                    throw cRuntimeError("Protection requires multi-event snapshots and a 16-bit Data ID");
                e2e::Stream stream{e2e::Profile::P05, static_cast<uint32_t>(par("dataId").intValue()), 12};
                if (frameFormat != can::CAN_FBFF)
                    throw cRuntimeError("Protected snapshots require CAN FD base format");
                protection = stream;
            }
            if (frameFormat != can::CAN_CBFF && !(multiEvent && frameFormat == can::CAN_FBFF))
                throw cRuntimeError("Brake commands require Classical CAN base format or multi-event CAN FD base format");
            if (multiEvent) {
                double tenths = 10 * par("deceleration").doubleValue();
                if (!std::isfinite(tenths) || tenths < 1 || tenths > 127 || std::abs(tenths - std::round(tenths)) > 1e-8)
                    throw cRuntimeError("Expected deceleration in increments of 0.1 m/s² from 0.1 through 12.7");
                decelerationTenths = std::lround(tenths);
            }
        }
        else if (stage == INITSTAGE_LAST) {
            renewable = par("renewable");
            if (renewable && par("perceptionModule").stdstringValue().empty())
                throw cRuntimeError("Renewable brake commands require a local perception source");
            if (!par("processorModule").stdstringValue().empty()) {
                if (!multiEvent)
                    throw cRuntimeError("Brake CPU requires multi-event snapshots");
                processor = getModuleFromPar<cModule>(par("processorModule"), this);
            }
            if (!par("perceptionModule").stdstringValue().empty()) {
                if (!security || !par("crossingDetectorModule").stdstringValue().empty())
                    throw cRuntimeError("Local risk requires authenticated snapshots and a single perception source");
                // Unit conversion passes through a double. At fs resolution
                // an exact 3050 ms parameter can miss its tick by 1 fs.
                double ms = par("commandLifetime").doubleValueInUnit("ms");
                if (!std::isfinite(ms) || std::round(ms) < 1 || std::round(ms) > UINT16_MAX ||
                    std::abs(ms - std::round(ms)) > 1e-9)
                    throw cRuntimeError("Local brake command lifetime must be 1..65535 whole milliseconds");
                lifetimeMs = std::lround(ms);
                if (!par("directSinkModule").stdstringValue().empty()) {
                    directSink = getModuleFromPar<cModule>(par("directSinkModule"), this);
                    if (!directSink->par("idealControl").boolValue() || !fault.empty())
                        throw cRuntimeError("Direct brake delivery requires ideal control and no security fault");
                }
                perception = getModuleFromPar<cModule>(par("perceptionModule"), this);
                perception->subscribe("risk", this);
                return;
            }
            if (!par("directSinkModule").stdstringValue().empty())
                throw cRuntimeError("Direct brake delivery requires a local perception source");
            denm = getModuleFromPar<DenmService>(par("denmModule"), this);
            denm->subscribe("denmReceived", this);
            if (!par("crossingDetectorModule").stdstringValue().empty()) {
                if (multiEvent)
                    throw cRuntimeError("A local crossing detector requires single-command mode");
                crossingDetector = getModuleFromPar<cModule>(par("crossingDetectorModule"), this);
                crossingDetector->subscribe("crossingRisk", this);
            }
            if (multiEvent) {
                position = getModuleFromPar<ItsPosition>(denm->par("positionModule"), denm);
                denm->subscribe("denmExpired", this);
            }
        }
    }

    std::vector<uint8_t> buildPayloadBytes(uint16_t len, can::CanFrameFormat fmt, uint16_t dlc) override
    {
        if (!multiEvent)
            return CanApp::buildPayloadBytes(len, fmt, dlc);
        auto bytes = command.encode();
        bool inject = !fault.empty() && command.serial == faultSerial;
        if (protection) {
            bytes.push_back(0);
            auto sequence = counter++;
            if (inject && fault == "repeatCounter") {
                if (sequence == 0)
                    throw cRuntimeError("No previous E2E counter for repeatCounter");
                --sequence;
            }
            bytes = protection->protect(bytes, sequence);
            if (inject && fault == "badChecksum")
                bytes[0] ^= 1;
        }
        if (security) {
            security->protect(bytes);
            if (inject && fault == "badTag")
                bytes.back() ^= 1;
            if (inject && fault == "repeat") {
                if (previous.empty())
                    throw cRuntimeError("No previous brake unit for repeat");
                bytes = previous;
            }
            previous = bytes;
        }
        if (bytes.size() != len)
            throw cRuntimeError("Wrong CAN FD length for brake snapshot");
        return bytes;
    }

    void handleMessageWhenUp(cMessage *msg) override
    {
        if (msg->isSelfMessage() || !msg->arrivedOn("completedJob"))
            return CanApp::handleMessageWhenUp(msg);
        std::unique_ptr<Packet> job(check_and_cast<Packet *>(msg));
        if (job->par("session").longValue() != session)
            return;
        command = BrakeCommand::decode(job->peekDataAsBytes()->getBytes()).value();
        transmitCommand();
    }

    void handleMessageWhenDown(cMessage *message) override
    {
        if (message->isSelfMessage())
            throw cRuntimeError("Unexpected timer while brake CAN application is stopped");
        // The bus may still deliver frames from other ECUs while this app is down.
        delete message;
    }

    void submitCommand()
    {
        if (!processor)
            return transmitCommand();
        auto job = new Packet("generateBrake", makeShared<BytesChunk>(command.encode()));
        job->addPar("session") = session;
        job->addPar("endpoint") = long(getId());
        sendDirect(job, processor, "in");
    }

    void transmitCommand()
    {
        if (fault == "drop" && command.serial == faultSerial) {
            buildPayloadBytes(payloadLength, frameFormat, 0);
            return;
        }
        sendCanFrame(false, false);
        emit(registerSignal("brakeCommand"), 1L);
    }

    void receiveSignal(cComponent *source, simsignal_t, intval_t value, cObject *details) override
    {
        Enter_Method_Silent();
        if (perception && source == perception.get()) {
            // In one-shot mode latch before CPU submission. In renewable mode
            // each observation is a complete snapshot, even after a lost job.
            if (!isUp() || (value != 0 && value != 1))
                return;
            if (!renewable && (value == 0 || serial != 0))
                return;
            auto nowMs = simTime().inUnit(SIMTIME_MS) + timestampOffsetMs;
            if (nowMs < 0 || nowMs > UINT32_MAX)
                throw cRuntimeError("Brake command needs a 32-bit simulation time in ms");
            command = {++serial, static_cast<uint32_t>(nowMs),
                       value ? lifetimeMs : uint16_t(0), value ? decelerationTenths : uint8_t(0), value == 0};
            emit(registerSignal("brakeCommandSerial"), long(command.serial));
            if (directSink)
                sendDirect(new Packet("idealBrake", makeShared<BytesChunk>(command.encode())), directSink, "idealIn");
            else
                submitCommand();
            return;
        }
        if (crossingDetector && source == crossingDetector.get()) {
            if (value && isUp() && numSent == 0)
                submitCommand();
            return;
        }
        // The actuator already has the absolute deadline, even if CAN is down.
        deadlinesMs.erase(check_and_cast<DenmService::Expiration *>(details)->actionId);
    }

    void receiveSignal(cComponent *, simsignal_t, cObject *value, cObject *) override
    {
        Enter_Method_Silent();
        if (!multiEvent && !isUp())
            return;
        const auto packet = check_and_cast<const Packet *>(value);
        const auto warning = its::Denm::decode(packet->peekDataAsBytes()->getBytes());
        const bool electronicBrake = warning.cause == 99 && warning.subCause == 1;
        const bool crossingRisk = warning.cause == 97 && warning.subCause == 2 && par("acceptCrossingRisk").boolValue();
        const bool withdrawal = warning.cancellation || !(electronicBrake || crossingRisk);
        if (!multiEvent) {
            if (numSent != 0 || withdrawal)
                return;
        }
        else {
            const auto nowMs = simTime().inUnit(SIMTIME_MS);
            const auto detectionMs = position->toSimulationTime(warning.detectionTime).inUnit(SIMTIME_MS);
            // An accepted DENM update can change the cause under the same ID.
            // A non-braking replacement withdraws the previous brake request.
            if (withdrawal) {
                if (!deadlinesMs.erase(warning.actionId))
                    return;
            }
            else
                deadlinesMs[warning.actionId] = detectionMs + 1000LL * warning.validityDuration;
            // The DENM service runs independently. Keep its accepted state
            // current while this CAN application cannot transmit.
            if (!isUp())
                return;

            // Every action requests the same braking magnitude. Keeping the last
            // expiry makes the state self-contained if a scheduled slot skips a write.
            int64_t expiresMs = nowMs;
            for (auto it = deadlinesMs.begin(); it != deadlinesMs.end();) {
                if (it->second <= nowMs)
                    it = deadlinesMs.erase(it);
                else {
                    expiresMs = std::max(expiresMs, it->second);
                    ++it;
                }
            }
            if (nowMs < 0 || nowMs > UINT32_MAX || expiresMs - nowMs > UINT16_MAX)
                throw cRuntimeError("Brake command needs a 32-bit simulation time and 16-bit remaining validity in ms");
            command = {++serial, static_cast<uint32_t>(nowMs),
                       static_cast<uint16_t>(expiresMs - nowMs), deadlinesMs.empty() ? uint8_t(0) : decelerationTenths,
                       withdrawal};
            EV_INFO << "BrakeCommand time=" << simTime().str() << " action=" << warning.actionId.stationId
                    << "/" << warning.actionId.sequenceNumber << " serial=" << unsigned(command.serial)
                    << " generationMs=" << nowMs << " detectionMs=" << detectionMs << " expiresMs=" << expiresMs
                    << " cancel=" << int(command.cancellation) << " deceleration=" << command.decelerationTenths / 10.0
                    << " active=" << deadlinesMs.size() << endl;
            emit(registerSignal("brakeCommandSerial"), static_cast<long>(command.serial), value);
            emit(registerSignal("brakeActionCount"), static_cast<long>(deadlinesMs.size()));
        }
        submitCommand();
    }

  public:
    ~BrakeCanApp() override
    {
        if (perception)
            perception->unsubscribe("risk", this);
        if (crossingDetector)
            crossingDetector->unsubscribe("crossingRisk", this);
        if (denm) {
            denm->unsubscribe("denmReceived", this);
            if (multiEvent)
                denm->unsubscribe("denmExpired", this);
        }
    }
};

Define_Module(BrakeCanApp);

} // namespace inet::automotive
