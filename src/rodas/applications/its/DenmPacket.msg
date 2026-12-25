//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

import rodas.applications.its.ReferencePosition;
import inet.common.packet.chunk.Chunk;

cplusplus {{
namespace inet::its {
void doParsimPacking(omnetpp::cCommBuffer *buffer, const Denm& denm);
void doParsimUnpacking(omnetpp::cCommBuffer *buffer, Denm& denm);
}
}}

namespace inet::its;

//
// Unique identifier of a DENM hazard event action.
//
// Combines the originating station ID and a station-local sequence number per
// ETSI TS 103 831.
//
// @see ~DenmPacket, ~DenmService
//
struct DenmActionId
{
    @existingClass;
    @descriptor(readonly);
    @packetData;
    uint32_t stationId; // Originating 32-bit ITS station identifier.
    uint16_t sequenceNumber; // 16-bit sequence number allocated by the originating station.
}

//
// Delta geographic offset used in DENM approaching-path event traces.
//
// @see ~DenmPacket, ~ReferencePosition
//
struct RelativePosition
{
    @existingClass;
    @descriptor(readonly);
    @packetData;
    int32_t latitude; // Delta latitude relative to `eventPosition` in 1e-7 degrees.
    int32_t longitude; // Delta longitude relative to `eventPosition` in 1e-7 degrees.
    int16_t altitude; // Delta altitude relative to `eventPosition` in centimeters.
}

//
// A Decentralized Environmental Notification Message (DENM) describes a traffic
// event. Use `actionId` to follow the same event across repetitions, updates
// and cancellation. `detectionTime` marks when the event was detected.
// `referenceTime` identifies the version of the report.
//
// The read-only fields expose the contents of `inet::its::Denm`. ~DenmService
// sends the encoded message on BTP-B port 2002 using unaligned Packed Encoding
// Rules (UPER), per ETSI TS 103 831 Release 2.
//
// @see ~DenmService, ~DenmEventSource, ~DenmActionId, ~ReferencePosition, ~RelativePosition
//
class DenmPacket extends FieldsChunk
{
    @descriptor(readonly);
    @packetData;
    DenmActionId actionId @custom @nopack; // Unique ~DenmActionId identifying this event action.
    int64_t detectionTime @custom @nopack; // Event detection `TimestampIts` in milliseconds since the ITS epoch.
    int64_t referenceTime @custom @nopack; // Most recent update or cancellation `TimestampIts` in milliseconds since the ITS epoch.
    ReferencePosition eventPosition @custom @nopack; // Geographic ~ReferencePosition of the reported event.
    uint32_t validityDuration @custom @nopack; // Event validity duration in seconds from `detectionTime`.
    uint8_t stationType @custom @nopack; // Originating station's ETSI `TrafficParticipantType` (5 = passenger car, 15 = RSU).
    bool cancellation @custom @nopack; // True if this DENM cancels an active action, false for origination or update.
    uint8_t informationQuality @custom @nopack; // Information quality confidence level (0..7).
    uint8_t cause @custom @nopack; // CauseCodeChoice index, present for active warnings.
    uint8_t subCause @custom @nopack; // Sub-cause of the selected alternative.
    RelativePosition approachingPath[] @custom @nopack; // Trace of ~RelativePosition offsets approaching the hazard location.
}

cplusplus(DenmPacket) {{
  private:
    Denm denm;

  public:
    explicit DenmPacket(const Denm& denm);
    const Denm& getDenm() const { return denm; }
    void setDenm(const Denm& value)
    {
        handleChange();
        denm = value;
    }

    const DenmActionId& getActionId() const { return denm.actionId; }
    int64_t getDetectionTime() const { return denm.detectionTime; }
    int64_t getReferenceTime() const { return denm.referenceTime; }
    const ReferencePosition& getEventPosition() const { return denm.eventPosition; }
    uint32_t getValidityDuration() const { return denm.validityDuration; }
    uint8_t getStationType() const { return denm.stationType; }
    bool getCancellation() const { return denm.cancellation; }
    uint8_t getInformationQuality() const { return denm.informationQuality; }
    uint8_t getCause() const { return denm.cause; }
    uint8_t getSubCause() const { return denm.subCause; }
    size_t getApproachingPathArraySize() const { return denm.approachingPath.size(); }
    const RelativePosition& getApproachingPath(size_t index) const { return denm.approachingPath.at(index); }
}}

cplusplus(DenmPacket::copy) {{
    denm = other.denm;
}}

cplusplus(DenmPacket::parsimPack) {{
    doParsimPacking(b, denm);
}}

cplusplus(DenmPacket::parsimUnpack) {{
    doParsimUnpacking(b, denm);
}}
