// SPDX-License-Identifier: LGPL-3.0-or-later
#include <algorithm>
#include <cmath>
#include <charconv>
#include <memory>
#include <fstream>
#include <iomanip>
#include "rodas/applications/its/CpmTrust.h"
#include "inet/common/MemoryInputStream.h"
#include "inet/common/MemoryOutputStream.h"
#include "inet/common/ModuleAccess.h"
#include "inet/common/SimpleModule.h"
#include "inet/common/packet/Packet.h"
#include "rodas/applications/its/IvimCodec.h"
#include "rodas/mobility/sumo/SumoMobility.h"
#include "rodas/mobility/sumo/SumoScenarioManager.h"
#include "rodas/networklayer/geonetworking/GeoNetworkingReq_m.h"
#include "rodas/transportlayer/contract/btp/BtpPortTag_m.h"
#include "rodas/transportlayer/contract/btp/BtpSocket.h"

namespace inet {

// Private profile and a restricted IVIM profile with optional simulation credentials.
// Neither authenticates the provider ID.
class RoadworkAdvice : public SimpleModule, public BtpSocket::ICallback, public cListener
{
    static constexpr double EQUATORIAL_UNITS_PER_METRE = 89.8315;
    double longitudeUnitsPerMetre = EQUATORIAL_UNITS_PER_METRE;
    int direction = 0;
    BtpSocket socket;
    std::unique_ptr<its::cpm::CpmTrust> trust;
    std::ofstream trace;
    std::ifstream peer;
    double halfWidth = 0;
    Coord segmentStart, segmentEnd;
    bool standardIvim = false;
    cMessage *timer = nullptr, *expiry = nullptr;
    opp_component_ptr<SumoMobility> mobility;
    opp_component_ptr<cModule> steps;
    int port = 0, phase = 0;
    uint32_t timestamp = 0, deadline = 0;
    bool known = false, cancelled = false, active = false;
    double start = 0, end = 0, limit = 0;

    int numInitStages() const override { return NUM_INIT_STAGES; }
    void initialize(int stage) override
    {
        SimpleModule::initialize(stage);
        if (stage != INITSTAGE_LAST) return;
        port = par("port");
        standardIvim = par("standardIvim");
        const int64_t latitude = par("ivimReferenceLatitude").intValue();
        const int64_t longitude = par("ivimReferenceLongitude").intValue();
        direction = par("ivimDirection").intValue();
        if (standardIvim && (latitude < -800000000 || latitude > 800000000 ||
            longitude < -1800000000 || longitude > 1800000000 || direction < 0 || direction > 2))
            throw cRuntimeError("Invalid IVIM reference or direction");
        longitudeUnitsPerMetre = EQUATORIAL_UNITS_PER_METRE / std::cos(latitude * 1e-7 * M_PI / 180.0);
        const auto provider = par("providerId").intValue(), id = par("messageId").intValue();
        start = par("zoneStart"); end = par("zoneEnd"); limit = par("speedLimit");
        const double initialLimit = par("initialSpeedLimit");
        if (port < 1 || port > 65535 || provider < 0 || provider > UINT32_MAX || id < 0 || id > UINT32_MAX ||
            !std::isfinite(start) || !std::isfinite(end) || !std::isfinite(limit) || start < 0 || end <= start ||
            end > 655.35 || limit <= 0 || limit > 655.35 || !std::isfinite(initialLimit) || initialLimit <= 0 || initialLimit > 655.35)
            throw cRuntimeError("Invalid roadwork advice configuration");
        if (standardIvim && (port != 2006 || provider > 16383 || id < 1 || id > 32767 ||
            std::lround(start * longitudeUnitsPerMetre) == std::lround(end * longitudeUnitsPerMetre) ||
            std::lround(end * longitudeUnitsPerMetre) > 131071 ||
            longitude + std::lround(end * longitudeUnitsPerMetre) > 1800000000 ||
            par("ivimAdditionalSpeedKph").intValue() < 0 || par("ivimAdditionalSpeedKph").intValue() > 65535 ||
            initialLimit * 3.6 < 0.5 || limit * 3.6 < 0.5 ||
            par("ivimEpochMilliseconds").intValue() < 0 || par("ivimEpochMilliseconds").intValue() > 4398046511103LL - UINT32_MAX))
            throw cRuntimeError("Invalid IVIM roadwork profile configuration");
        halfWidth = par("ivimHalfWidth");
        if (!std::isfinite(halfWidth) || halfWidth < 0 || (halfWidth > 0 && !standardIvim))
            throw cRuntimeError("A finite corridor requires standard IVIM");
        if (!par("ivimPeerFile").stdstringValue().empty()) {
            if (!standardIvim || !par("publisher").boolValue() || !par("ivimCredential").stdstringValue().empty() ||
                !par("ivimTraceFile").stdstringValue().empty())
                throw cRuntimeError("External IVIM publishing replaces local signing and payload tracing");
            peer.open(par("ivimPeerFile").stringValue());
            if (!peer) throw cRuntimeError("Cannot open IVIM peer input");
        }
        if (!peer.is_open() && !par("ivimTrustRoot").stdstringValue().empty()) {
            if (!standardIvim || (par("publisher").boolValue() && par("ivimCredential").stdstringValue().empty()))
                throw cRuntimeError("Signed IVIM requires the standard profile and a publisher credential");
            trust = std::make_unique<its::cpm::CpmTrust>(par("ivimTrustRoot").stdstringValue(), par("ivimCredential").stdstringValue(), true);
        }
        if (par("receiveRevocations").boolValue() && (!trust || par("publisher").boolValue()))
            throw cRuntimeError("Revocation distribution requires a trusted IVIM receiver");
        auto revoked = par("ivimRevokedKey").stdstringValue();
        simtime_t revokeAt = par("ivimRevokeAt");
        if (!revoked.empty() || revokeAt >= SIMTIME_ZERO) {
            if (!trust || par("publisher").boolValue() || revoked.empty() || revokeAt < SIMTIME_ZERO)
                throw cRuntimeError("IVIM revocation requires a trusted receiver, subject key and activation time");
            trust->configureRevokedKey(revoked);
        }
        if (par("publisher").boolValue() && !par("ivimTraceFile").stdstringValue().empty()) {
            trace.open(par("ivimTraceFile").stdstringValue());
            if (!trace) throw cRuntimeError("Cannot open IVIM trace");
        }
        socket.setOutputGate(gate("lowerLayerOut")); socket.setCallback(this); socket.bind(port);
        if (par("publisher")) {
            simtime_t a = par("firstAt"), b = par("updateAt"), c = par("cancelAt"), d = par("replayAt"), e = par("validUntil");
            simtime_t cancellationEnd = par("cancellationValidUntil");
            if (a < simTime() || a >= b || b >= c || c >= d || d >= e || e.inUnit(SIMTIME_MS) > UINT32_MAX)
                throw cRuntimeError("Invalid roadwork advice timeline");
            if (cancellationEnd != SimTime(-1) && (cancellationEnd <= c || cancellationEnd > e))
                throw cRuntimeError("Invalid cancellation validity");
            timer = new cMessage("publishRoadwork"); scheduleAt(a, timer);
        }
        else {
            mobility = getModuleFromPar<SumoMobility>(par("mobilityModule"), this);
            auto manager = getModuleFromPar<SumoScenarioManager>(par("managerModule"), this);
            steps = manager->getParentModule();
            steps->subscribe(SumoScenarioManager::stepCompletedSignal, this);
            expiry = new cMessage("expireRoadwork");
        }
    }
    void apply()
    {
        bool should = known && !cancelled && simTime() < SimTime(deadline, SIMTIME_MS) && mobility->hasLiveSample();
        if (should) {
            const Coord position = mobility->getCurrentPosition();
            const Coord heading = mobility->getCurrentAngularPosition().rotate(Coord::X_AXIS);
            double forward = heading.x;
            if (halfWidth > 0) {
                const Coord axis = segmentEnd - segmentStart;
                const Coord offset = position - segmentStart;
                const double along = offset.x * axis.x + offset.y * axis.y;
                const double across = offset.x * axis.y - offset.y * axis.x;
                should = along >= 0 && along <= axis.squareLength() && std::abs(across) <= halfWidth * axis.length();
                forward = heading.x * axis.x + heading.y * axis.y;
            }
            else
                should = position.x >= start && position.x <= end;
            should = should && (direction == 2 || (direction == 0 ? forward > 0 : forward < 0));
        }
        if (should != active) {
            active = should;
            if (active) mobility->requestSpeedLimit(this, limit);
            else mobility->releaseSpeedLimit(this);
            emit(registerSignal("activeLimit"), active ? limit : -1.0);
        }
    }
    void receiveSignal(cComponent *, simsignal_t, const SimTime&, cObject *) override
    {
        Enter_Method_Silent();
        if (mobility->hasLiveSample()) emit(registerSignal("vehicleSpeed"), mobility->getCurrentVelocity().length());
        apply();
    }
    void sendAdvice(bool withdraw, uint32_t stamp, double speed)
    {
        simtime_t until = withdraw && par("cancellationValidUntil").doubleValue() >= 0 ?
            SimTime(par("cancellationValidUntil")) : SimTime(par("validUntil"));
        std::vector<uint8_t> bytes;
        if (peer.is_open()) {
            std::string hex;
            if (!(peer >> hex) || hex.size() % 2 || hex.size() > 2 * 65535)
                throw cRuntimeError("Missing or invalid IVIM peer record");
            for (size_t i = 0; i < hex.size(); i += 2) {
                uint8_t byte;
                const char *begin = hex.data() + i;
                auto result = std::from_chars(begin, begin + 2, byte, 16);
                if (result.ec != std::errc() || result.ptr != begin + 2)
                    throw cRuntimeError("Invalid IVIM peer hex");
                bytes.push_back(byte);
            }
        }
        else if (standardIvim) {
            its::ivim::Advice advice;
            advice.station = par("providerId").intValue(); advice.country = 724;
            advice.provider = par("providerId").intValue(); advice.id = par("messageId").intValue();
            const int64_t epoch = par("ivimEpochMilliseconds").intValue();
            advice.timestamp = epoch + stamp; advice.validTo = epoch + until.inUnit(SIMTIME_MS);
            advice.status = withdraw ? 2 : (phase == 0 ? 0 : 1);
            // Local eastward approximation, with longitude scale adjusted for latitude.
            advice.referenceLatitude = par("ivimReferenceLatitude").intValue();
            advice.referenceLongitude = par("ivimReferenceLongitude").intValue();
            advice.direction = direction;
            if (par("ivimAdditionalSpeedKph").intValue() > 0)
                advice.additionalSpeedsKph.push_back(par("ivimAdditionalSpeedKph").intValue());
            advice.startLongitude = std::lround(start * longitudeUnitsPerMetre);
            advice.endLongitude = std::lround(end * longitudeUnitsPerMetre);
            advice.speedKph = std::lround(speed * 3.6);
            bytes = its::ivim::encode(advice);
            if (trace) {
                for (auto byte : bytes) trace << std::hex << std::setfill('0') << std::setw(2) << int(byte);
                trace << std::endl;
            }
            if (trust) bytes = trust->sign(bytes);
        }
        else {
            MemoryOutputStream out;
            out.writeUint8(1); out.writeUint32Be(par("providerId").intValue()); out.writeUint32Be(par("messageId").intValue());
            out.writeUint32Be(stamp); out.writeUint32Be(until.inUnit(SIMTIME_MS));
            out.writeUint8(withdraw ? 1 : 0); out.writeUint16Be(std::lround(100 * start));
            out.writeUint16Be(std::lround(100 * end)); out.writeUint16Be(std::lround(100 * speed));
            bytes = out.getData();
        }
        auto packet = new Packet(standardIvim ? "IVIM" : "PrivateRoadworkAdvice", makeShared<BytesChunk>(bytes));
        packet->addTag<GeoNetworkingReq>()->setLifetime(SimTime(1));
        socket.prepareDatagram(packet, port); emit(registerSignal("submitted"), withdraw ? 1L : 0L); socket.send(packet);
    }
    void handleMessage(cMessage *msg) override
    {
        if (msg == timer) {
            uint32_t update = SimTime(par("updateAt")).inUnit(SIMTIME_MS);
            if (phase == 0) sendAdvice(false, SimTime(par("firstAt")).inUnit(SIMTIME_MS), par("initialSpeedLimit"));
            else if (phase == 1) sendAdvice(false, update, limit);
            else if (phase == 2 && par("sendCancellation")) sendAdvice(true, update, limit);
            else if (phase == 3) sendAdvice(false, update, limit);
            ++phase;
            if (phase == 1) scheduleAt(par("updateAt"), timer);
            else if (phase == 2) scheduleAt(par("cancelAt"), timer);
            else if (phase == 3) scheduleAt(par("replayAt"), timer);
        }
        else if (msg == expiry) { apply(); known = false; }
        else socket.processMessage(msg);
    }
    void socketDataArrived(BtpSocket *, Packet *packet, const BtpInd& btp) override
    {
        std::unique_ptr<Packet> owned(packet);
        const auto geo = packet->findTag<GeoNetworkingInd>();
        if (par("publisher") || btp.getInteractive() || btp.getDestinationPort() != port || !geo || geo->getGeoBroadcast()) return;
        uint32_t stamp, until;
        int status, lo, hi, speed, receivedDirection = 0;
        Coord first, last;
        if (standardIvim) {
            try {
                auto payload = packet->peekDataAsBytes()->getBytes();
                if (trust) {
                    if (par("receiveRevocations").boolValue() && payload.size() >= 4 &&
                        std::equal(payload.begin(), payload.begin() + 4, "RVR1")) {
                        emit(registerSignal("revocationResult"), static_cast<long>(trust->receiveRevocation(payload)));
                        return;
                    }
                    std::vector<uint8_t> verified;
                    if (!trust->verify(payload, simTime().inUnit(SIMTIME_MS), verified)) {
                        emit(registerSignal("ivimTrustRejected"), 1L);
                        return;
                    }
                    if (trust->isRevoked(payload, simTime() >= simtime_t(par("ivimRevokeAt")))) {
                        emit(registerSignal("ivimTrustRejected"), 3L);
                        return;
                    }
                    payload = std::move(verified);
                }
                auto advice = its::ivim::decode(payload);
                if (trust && advice.station != par("ivimAllowedStation").intValue()) {
                    emit(registerSignal("ivimTrustRejected"), 2L);
                    return;
                }
                const int64_t epoch = par("ivimEpochMilliseconds").intValue();
                if (advice.country != 724 || advice.provider != par("providerId").intValue() ||
                    advice.id != par("messageId").intValue() ||
                    advice.referenceLatitude != par("ivimReferenceLatitude").intValue() ||
                    advice.referenceLongitude != par("ivimReferenceLongitude").intValue() ||
                    (halfWidth == 0 && (advice.startLatitude != 0 || advice.endLatitude != 0 || advice.startLongitude < 0 ||
                        advice.startLongitude >= advice.endLongitude)) || advice.timestamp < epoch || advice.validTo < epoch ||
                    advice.timestamp - epoch > UINT32_MAX || advice.validTo - epoch > UINT32_MAX) return;
                first = Coord(advice.startLongitude / longitudeUnitsPerMetre, advice.startLatitude / EQUATORIAL_UNITS_PER_METRE, 0);
                last = Coord(advice.endLongitude / longitudeUnitsPerMetre, advice.endLatitude / EQUATORIAL_UNITS_PER_METRE, 0);
                stamp = advice.timestamp - epoch; until = advice.validTo - epoch;
                status = advice.status == 2; lo = std::lround(advice.startLongitude / longitudeUnitsPerMetre * 100);
                hi = std::lround(advice.endLongitude / longitudeUnitsPerMetre * 100);
                int speedKph = advice.speedKph;
                for (int extra : advice.additionalSpeedsKph) speedKph = std::min(speedKph, extra);
                speed = std::lround(speedKph / 3.6 * 100);
                receivedDirection = advice.direction;
            }
            catch (const cRuntimeError&) { return; }
        }
        else {
            if (packet->getDataLength() != B(24)) return;
            MemoryInputStream in(packet->peekDataAsBytes()->getBytes());
            if (in.readUint8() != 1 || in.readUint32Be() != par("providerId").intValue() || in.readUint32Be() != par("messageId").intValue()) return;
            stamp = in.readUint32Be(); until = in.readUint32Be(); status = in.readUint8();
            lo = in.readUint16Be(); hi = in.readUint16Be(); speed = in.readUint16Be();
        }
        if (status > 1 || stamp > simTime().inUnit(SIMTIME_MS) || until <= simTime().inUnit(SIMTIME_MS) || stamp >= until || (halfWidth == 0 && lo >= hi) || speed == 0 ||
            (known && (stamp < timestamp || (stamp == timestamp && (cancelled || !status))))) return;
        // An equal-time cancellation must remain authoritative for at least
        // the validity already accepted with that update.
        const uint32_t retainedDeadline = known && status && stamp == timestamp ? std::max(deadline, until) : until;
        const double oldLimit = limit;
        const bool wasActive = active;
        known = true; cancelled = status; timestamp = stamp; deadline = retainedDeadline;
        direction = receivedDirection;
        segmentStart = first;
        segmentEnd = last;
        start = lo / 100.; end = hi / 100.; limit = speed / 100.;
        rescheduleAt(SimTime(deadline, SIMTIME_MS), expiry);
        emit(registerSignal("accepted"), cancelled ? 1L : 0L);
        apply();
        if (wasActive && active && limit != oldLimit) {
            mobility->requestSpeedLimit(this, limit);
            emit(registerSignal("activeLimit"), limit);
        }
    }
  public:
    ~RoadworkAdvice() override {
        if (steps) steps->unsubscribe(SumoScenarioManager::stepCompletedSignal, this);
        if (active && mobility) mobility->releaseSpeedLimit(this);
        cancelAndDelete(timer); cancelAndDelete(expiry);
    }
};
Define_Module(RoadworkAdvice);
} // namespace inet
