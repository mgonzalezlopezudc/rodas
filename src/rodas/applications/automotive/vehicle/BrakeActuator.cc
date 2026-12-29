//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

#include "rodas/applications/automotive/vehicle/BrakeCommand.h"
#include "rodas/applications/automotive/vehicle/BrakeSecurity.h"
#include "rodas/applications/flexray/FlexRayDemoApp.h"
#include "rodas/linklayer/flexray/FlexRayClusterConfiguration.h"
#include "inet/common/ModuleAccess.h"
#include "rodas/mobility/sumo/SumoMobility.h"

#include "rodas/applications/automotive/e2e/Protection.h"

namespace inet::automotive {

// All transport adapters use the same command ordering and control law.
// The timer and speed request belong to the receiving application module.
class BrakeControl
{
  private:
    cSimpleModule *owner;
    opp_component_ptr<SumoMobility> mobility;
    cMessage *timer = nullptr;
    simtime_t interval;
    simtime_t actuatorDelay;
    simtime_t start;
    double initialSpeed = 0;
    bool physicalBraking = false;
    double friction = 1, maxDeceleration = 0, jerk = 0;
    double rampSpeed = 0, rampDeceleration = 0, pendingSpeed = 0;
    simtime_t rampTime;

    double targetDeceleration() const {
        return std::min({latest->decelerationTenths / 10.0, maxDeceleration, friction * 9.80665});
    }

    // Integrate the jerk-limited approach to a new command in either direction.
    void advanceRamp(double dt, double target, double& speed, double& deceleration) const {
        double delta = target - deceleration;
        double ramp = std::min(dt, std::abs(delta) / jerk);
        double slope = delta >= 0 ? jerk : -jerk;
        double reduction = deceleration * ramp + 0.5 * slope * ramp * ramp + target * (dt - ramp);
        speed = std::max(0.0, speed - reduction);
        deceleration += slope * ramp;
    }

    double stoppingDistance(double speed, double deceleration) const {
        // Delay distance plus a jerk ramp and, if needed, constant deceleration.
        double result = speed * actuatorDelay.dbl();
        double rampTime = deceleration / jerk;
        double rampStop = std::sqrt(2 * speed / jerk);
        double t = std::min(rampTime, rampStop);
        result += speed * t - jerk * t * t * t / 6;
        speed -= 0.5 * jerk * t * t;
        if (speed > 0)
            result += speed * speed / (2 * deceleration);
        return result;
    }
    std::optional<BrakeCommand> latest;
    bool active = false;
    long session = 0;
    std::optional<BrakeSecurity> security;
    opp_component_ptr<cModule> processor;

    void updateTarget()
    {
        const auto expiry = SimTime(latest->expirationMs(), SIMTIME_MS);
        if (simTime() >= expiry || !mobility || !mobility->hasLiveSample()) {
            release("expiry");
            return;
        }
        if (!active) {
            active = true;
            start = simTime();
            initialSpeed = mobility->getCurrentVelocity().length();
            if (physicalBraking) {
                rampSpeed = initialSpeed;
                rampDeceleration = 0;
                rampTime = simTime();
                owner->emit(cComponent::registerSignal("estimatedStoppingDistance"), stoppingDistance(pendingSpeed, targetDeceleration()));
            }
            owner->emit(cComponent::registerSignal("brakeApplied"), 1L);
        }
        // A cap for the next controller tick, referenced to the initial speed.
        // SUMO still constrains the actual acceleration and the submission time.
        const auto next = std::min(expiry, simTime() + interval);
        if (physicalBraking) {
            double target = targetDeceleration();
            advanceRamp((simTime() - rampTime).dbl(), target, rampSpeed, rampDeceleration);
            rampTime = simTime();
            double nextSpeed = rampSpeed, nextDeceleration = rampDeceleration;
            advanceRamp((next - simTime()).dbl(), target, nextSpeed, nextDeceleration);
            mobility->requestSpeedLimit(owner, nextSpeed);
            owner->emit(cComponent::registerSignal("brakeSaturated"), target + 1e-9 < latest->decelerationTenths / 10.0 ? 1L : 0L);
        }
        else {
            double reduction = (next - start).dbl() * latest->decelerationTenths / 10.0;
            mobility->requestSpeedLimit(owner, std::max(0.0, initialSpeed - reduction));
        }
        owner->rescheduleAt(next, timer);
    }

  public:
    explicit BrakeControl(cSimpleModule *owner) : owner(owner) {}
    ~BrakeControl() { owner->cancelAndDelete(timer); }

    void initialize(SumoMobility *target, simtime_t delay = SIMTIME_ZERO)
    {
        if (delay < SIMTIME_ZERO)
            throw cRuntimeError("Brake actuator delay must be nonnegative");
        actuatorDelay = delay;
        physicalBraking = owner->par("physicalBraking").boolValue();
        friction = owner->par("roadFriction").doubleValue();
        maxDeceleration = owner->par("maxBrakeDeceleration").doubleValue();
        jerk = owner->par("brakeJerk").doubleValue();
        if (physicalBraking && (!std::isfinite(friction) || friction <= 0 || !std::isfinite(maxDeceleration) || maxDeceleration <= 0 || !std::isfinite(jerk) || jerk <= 0))
            throw cRuntimeError("Physical braking requires positive finite friction, maximum deceleration and jerk");
        mobility = target;
        if (owner->par("authenticated").boolValue()) {
            auto initial = owner->par("initialFreshness").intValue();
            if (initial < 0 || uint64_t(initial) > UINT32_MAX)
                throw cRuntimeError("Initial brake freshness must be in the range 0..4294967295");
            security.emplace(static_cast<uint32_t>(initial));
            security->configureUpdate(*owner);
        }
        if (!owner->par("processorModule").stdstringValue().empty())
            processor = getModuleFromPar<cModule>(owner->par("processorModule"), owner);
        interval = owner->par("controlInterval");
        if (interval <= SIMTIME_ZERO)
            throw cRuntimeError("Brake controller interval must be positive");
        timer = new cMessage("brakeControl");
    }

    void stop(const char *reason)
    {
        ++session; // Ignore verification jobs still queued at restart.
        release(reason);
    }

    bool usesProcessorOrSecurity() const { return processor || security.has_value(); }

    void release(const char *reason)
    {
        if (timer)
            owner->cancelEvent(timer); // Also cancel a pending ramp on shutdown or withdrawal.
        if (active) {
            active = false;
            if (mobility)
                mobility->releaseSpeedLimit(owner);
            owner->emit(cComponent::registerSignal("brakeReleased"), 1L);
            EV_INFO << "BrakeRelease time=" << simTime().str() << " serial=" << unsigned(latest->serial)
                    << " generationMs=" << latest->generationMs << " reason=" << reason << endl;
        }
        // Keep latest across expiry and lifecycle changes. A repeated FlexRay
        // slot or a late redundant copy must never restart an old command.
    }

    bool handleTimer(cMessage *message)
    {
        if (message != timer)
            return false;
        updateTarget();
        return true;
    }

    void submit(Packet& packet, std::optional<e2e::Receiver>& receiver, const char *path, int length,
                int channel = -1, int slot = 0)
    {
        if (!receiver && !usesProcessorOrSecurity())
            return receive(packet, path, channel, slot);
        if (processor && packet.arrivedOn("completedJob") && packet.par("session").longValue() != session)
            return;
        if (processor && !packet.arrivedOn("completedJob")) {
            auto job = packet.dup();
            job->addPar("session") = session;
            job->addPar("endpoint") = long(owner->getId());
            owner->sendDirect(job, processor, "in");
            return;
        }
        if (packet.getDataLength() != B(length))
            throw cRuntimeError("Unexpected brake payload length");
        auto bytes = packet.peekDataAsBytes()->getBytes();
        size_t authenticSize = receiver ? 12 : 8;
        if (bytes.size() < authenticSize + (security ? 4 : 0))
            throw cRuntimeError("Truncated brake payload");
        bytes.resize(authenticSize + (security ? 4 : 0)); // exclude static slot padding
        if (security) {
            auto result = security->verify(bytes, authenticSize);
            owner->emit(cComponent::registerSignal("authenticationResult"), long(result));
            if (result != BrakeSecurity::ACCEPTED)
                return;
        }
        if (!receiver) {
            if (!security)
                return receive(packet, path, channel, slot);
            Packet snapshot("BrakeSnapshot", makeShared<BytesChunk>(bytes));
            return receive(snapshot, path, channel, slot);
        }
        auto result = receiver->check(&bytes);
        owner->emit(cComponent::registerSignal("profileResult"), long(result));
        owner->emit(cComponent::registerSignal("receiverState"), long(receiver->getState()));
        EV_INFO << "Profile5 counter=" << unsigned(bytes[2]) << " serial=" << unsigned(bytes[3])
                << " result=" << int(result) << " state=" << int(receiver->getState()) << endl;
        if (bytes.back() != 0 || (!owner->par("bypassProtection").boolValue() && !receiver->accepts(result)))
            return;
        Packet snapshot("BrakeSnapshot", makeShared<BytesChunk>(e2e::Bytes(bytes.begin() + 3, bytes.begin() + 11)));
        receive(snapshot, path, channel, slot);
    }
    void receive(Packet& packet, const char *path, int channel = -1, int slot = 0)
    {
        const auto candidate = BrakeCommand::decode(packet.peekDataAsBytes()->getBytes());
        if (!candidate || !mobility || !mobility->hasLiveSample())
            return;
        const auto& command = *candidate;
        if (latest && command.generationMs == latest->generationMs && command.serial == latest->serial)
            return;
        const auto nowMs = simTime().inUnit(SIMTIME_MS);
        const char *disposition;
        if (command.generationMs > nowMs)
            disposition = "future";
        else if (latest && !command.isNewerThan(*latest))
            disposition = "stale";
        else {
            // A gap in validity breaks continuity even if the previous
            // actuator timer has not fired. Start a fresh delay on renewal.
            if (!active && timer->isScheduled() && latest && latest->expirationMs() <= nowMs)
                owner->cancelEvent(timer);
            // Account for elapsed time under the previous command before replacing it.
            if (active && physicalBraking) {
                advanceRamp((simTime() - rampTime).dbl(), targetDeceleration(), rampSpeed, rampDeceleration);
                rampTime = simTime();
            }
            if (physicalBraking && mobility && mobility->hasLiveSample() && !active && (!timer->isScheduled() || !latest || latest->expirationMs() <= nowMs))
                pendingSpeed = mobility->getCurrentVelocity().length();
            latest = command;
            if (command.decelerationTenths == 0) {
                disposition = "cancel";
                release("cancel");
            }
            else if (command.expirationMs() <= nowMs) {
                disposition = "expired";
                release("expiry");
            }
            else {
                disposition = active ? "update" : "apply";
                if (!active && actuatorDelay > SIMTIME_ZERO) {
                    // A newer target may replace the pending one without
                    // restarting the actuator. Check expiry again at onset.
                    disposition = "pending";
                    if (!timer->isScheduled())
                        owner->scheduleAfter(actuatorDelay, timer);
                }
                else
                    updateTarget();
            }
            if (command.decelerationTenths == 0 || command.expirationMs() > nowMs)
                owner->emit(cComponent::registerSignal("brakeSerial"), static_cast<long>(command.serial), &packet);
        }
        EV_INFO << "BrakeActuation time=" << simTime().str() << " serial=" << unsigned(command.serial)
                << " generationMs=" << command.generationMs << " expiresMs=" << command.expirationMs()
                << " deceleration=" << command.decelerationTenths / 10.0 << " disposition=" << disposition
                << " path=" << path
                << (channel < 0 ? "" : opp_stringf(" channel=%c slot=%d", 'A' + channel, slot)) << endl;
    }
};

class BrakeCommandSink : public ApplicationBase
{
  protected:
    BrakeControl control{this};
    std::optional<e2e::Receiver> receiver;

    void initialize(int stage) override
    {
        ApplicationBase::initialize(stage);
        if (stage == INITSTAGE_LOCAL) {
            control.initialize(getModuleFromPar<SumoMobility>(par("mobilityModule"), this), par("actuatorDelay"));
            if (par("protectedSnapshot")) {
                auto id = par("dataId").intValue();
                if (id < 0 || id > 65535)
                    throw cRuntimeError("Protection requires a 16-bit Data ID");
                receiver.emplace(e2e::Stream{e2e::Profile::P05, static_cast<uint32_t>(id), 12});
            }
        }
    }

    void handleStartOperation(LifecycleOperation *operation) override {}
    void handleStopOperation(LifecycleOperation *operation) override { control.stop("stop"); }
    void handleCrashOperation(LifecycleOperation *operation) override { control.stop("crash"); }

    void handleMessageWhenDown(cMessage *message) override
    {
        if (message->isSelfMessage())
            throw cRuntimeError("Unexpected timer while brake actuator is stopped");
        EV_INFO << "Discarding brake command while actuator is stopped" << endl;
        delete message;
    }

    void handleMessageWhenUp(cMessage *message) override
    {
        if (!control.handleTimer(message)) {
            std::unique_ptr<Packet> packet(check_and_cast<Packet *>(message));
            if (par("idealControl").boolValue()) {
                if (!packet->arrivedOn("idealIn"))
                    throw cRuntimeError("Ideal brake control requires direct delivery");
                return control.receive(*packet, "ideal");
            }
            if (packet->arrivedOn("idealIn"))
                throw cRuntimeError("Direct delivery disabled on this brake sink");
            int length = (receiver ? 12 : 8) + (par("authenticated").boolValue() ? 4 : 0);
            control.submit(*packet, receiver, par("transport").stringValue(), length);
        }
    }
};

Define_Module(BrakeCommandSink);

class BrakeActuator : public flexray::FlexRayDemoApp
{
  protected:
    opp_component_ptr<SumoMobility> mobility;
    cMessage *release = nullptr;
    BrakeControl control{this};
    bool multiEvent = false;
    std::optional<e2e::Receiver> receiver;
    int staticBytes = 0;

    void handleStartOperation(LifecycleOperation *operation) override
    {
        FlexRayDemoApp::handleStartOperation(operation);
        if (receiver || control.usesProcessorOrSecurity()) {
            auto cluster = getModuleFromPar<flexray::FlexRayClusterConfiguration>(par("configurationModule"), this);
            const auto& cycle = cluster->getCycle();
            staticBytes = 2 * cycle.staticPayloadWords;
            int required = (receiver ? 12 : 8) + (par("authenticated").boolValue() ? 4 : 0);
            if (staticBytes < required || brakeSlot > cycle.staticSlots)
                throw cRuntimeError("Static slot cannot carry the configured brake unit");
        }
    }

    int brakeSlot = 3;
    int brakeChannel = 0;

    void initialize(int stage) override
    {
        FlexRayDemoApp::initialize(stage);
        if (stage == INITSTAGE_LOCAL) {
            mobility = getModuleFromPar<SumoMobility>(par("mobilityModule"), this);
            multiEvent = par("multiEvent");
            if (!multiEvent && (par("authenticated").boolValue() || !par("processorModule").stdstringValue().empty()))
                throw cRuntimeError("Authentication and CPU jobs require multi-event brake snapshots");
            if (par("protectedSnapshot")) {
                if (!multiEvent || par("dataId").intValue() < 0 || par("dataId").intValue() > 65535)
                    throw cRuntimeError("Protection requires multi-event snapshots and a 16-bit Data ID");
                e2e::Stream stream{e2e::Profile::P05, static_cast<uint32_t>(par("dataId").intValue()), 12};
                receiver.emplace(stream);
            }
            brakeSlot = par("brakeSlot");
            brakeChannel = par("brakeChannel");
            if (brakeSlot < 1 || brakeSlot > 2047 || brakeChannel < -1 || brakeChannel > 1)
                throw cRuntimeError("Invalid brake slot or channel");
            if (multiEvent)
                control.initialize(mobility, par("actuatorDelay"));
            if (par("holdTime").doubleValue() <= 0)
                throw cRuntimeError("Brake hold time must be positive");
        }
    }

    void clearBrake()
    {
        if (release && release->isScheduled()) {
            cancelEvent(release);
            mobility->releaseSpeedLimit(this);
        }
    }

    void handleStopOperation(LifecycleOperation *operation) override
    {
        control.stop("stop");
        clearBrake();
        FlexRayDemoApp::handleStopOperation(operation);
    }

    void handleCrashOperation(LifecycleOperation *operation) override
    {
        control.stop("crash");
        clearBrake();
        FlexRayDemoApp::handleCrashOperation(operation);
    }

    void handleMessageWhenUp(cMessage *message) override
    {
        if (control.handleTimer(message))
            return;
        if (!message->isSelfMessage() && message->arrivedOn("completedJob")) {
            std::unique_ptr<Packet> job(check_and_cast<Packet *>(message));
            auto ind = job->getTag<flexray::FlexRayInd>();
            control.submit(*job, receiver, "FlexRay", staticBytes, ind->getChannel(), ind->getSlotId());
            return;
        }
        if (release && message == release) {
            mobility->releaseSpeedLimit(this);
            return;
        }
        if (!release && message->arrivedOn("flexrayIn")) {
            if (auto packet = dynamic_cast<Packet *>(message)) {
                const auto& ind = packet->getTag<flexray::FlexRayInd>();
                if ((brakeChannel == -1 || ind->getChannel() == brakeChannel) && ind->getSlotId() == brakeSlot && mobility->hasLiveSample()) {
                    if (multiEvent)
                        control.submit(*packet, receiver, "FlexRay", staticBytes, ind->getChannel(), ind->getSlotId());
                    else {
                        auto data = packet->peekDataAsBytes();
                        const auto& bytes = data->getBytes();
                        if (bytes.size() >= 8 && std::all_of(bytes.begin(), bytes.begin() + 8, [](uint8_t b) { return b == 170; })) {
                            mobility->requestSpeedLimit(this, 0);
                            emit(registerSignal("brakeApplied"), 1L);
                            release = new cMessage("releaseBrake");
                            scheduleAfter(par("holdTime"), release);
                        }
                    }
                }
            }
        }
        FlexRayDemoApp::handleMessageWhenUp(message);
    }

  public:
    ~BrakeActuator() override { cancelAndDelete(release); }
};

Define_Module(BrakeActuator);

} // namespace inet::automotive
