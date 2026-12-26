//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

#include "rodas/applications/its/ItsInfrastructureProtocol.h"

#include "rodas/applications/its/CpmCodec.h"
#include "rodas/applications/its/SignalPriority.h"
#include "rodas/applications/its/MapemPacket_m.h"
#include "rodas/applications/its/SpatemPacket_m.h"
#include "inet/common/ProtocolGroup.h"
#include "inet/common/packet/dissector/ProtocolDissectorRegistry.h"
#include "inet/common/packet/printer/ProtocolPrinterRegistry.h"
#include "rodas/transportlayer/contract/btp/BtpProtocol.h"

namespace inet::its {

static const Protocol sremProtocol("srem", "SREM");
static const Protocol ssemProtocol("ssem", "SSEM");
static const Protocol cpmProtocol("cpm", "CPM");
const Protocol InfrastructureProtocol::mapem("mapem", "MAPEM");
const Protocol InfrastructureProtocol::spatem("spatem", "SPATEM");

namespace {

void registerBtpBPort(int port, const Protocol& protocol)
{
    auto group = BtpProtocol::getBtpBPortProtocolGroup();
    const auto existing = group->findProtocol(port);
    if (existing && existing != &protocol)
        throw cRuntimeError("BTP-B destination port %d is already registered", port);
    if (!existing)
        group->addProtocol(port, &protocol);
}

class InfrastructureProtocolDissector : public ProtocolDissector
{
  public:
    void dissect(Packet *packet, const Protocol *protocol, ICallback& callback) const override
    {
        callback.startProtocolDataUnit(protocol);
        Ptr<const Chunk> chunk;
        try {
            const auto length = packet->getDataLength();
            if (protocol == &cpmProtocol || protocol == &sremProtocol || protocol == &ssemProtocol) {
                auto bytes = packet->peekDataAsBytes();
                if (protocol == &cpmProtocol)
                    cpm::decode(bytes->getBytes());
                else
                    priority::decode(bytes->getBytes(), protocol == &sremProtocol ? 2007 : 2008);
                chunk = packet->popAtFront(length);
            }
            else if (protocol == &InfrastructureProtocol::mapem)
                chunk = packet->popAtFront<MapemPacket>(length, Chunk::PF_ALLOW_REINTERPRETATION);
            else
                chunk = packet->popAtFront<SpatemPacket>(length, Chunk::PF_ALLOW_REINTERPRETATION);
        }
        catch (const cRuntimeError&) {
            callback.markIncorrect();
        }
        if (chunk)
            callback.visitChunk(chunk, protocol);
        else
            callback.dissectPacket(packet, nullptr);
        callback.endProtocolDataUnit(protocol);
    }
};

class InfrastructureProtocolPrinter : public ProtocolPrinter
{
  public:
    void print(const Ptr<const Chunk>& chunk, const Protocol *protocol, const cMessagePrinter::Options *, Context& context) const override
    {
        if (protocol == &cpmProtocol || protocol == &sremProtocol || protocol == &ssemProtocol) {
            auto bytes = chunk->peek<BytesChunk>(b(0), chunk->getChunkLength(), Chunk::PF_ALLOW_REINTERPRETATION);
            context.typeColumn << protocol->getDescriptiveName();
            try {
                if (protocol == &cpmProtocol) {
                    const auto m = cpm::decode(bytes->getBytes());
                    context.infoColumn << "station:" << m.station << " objects:" << m.objects.size() << "/" << m.totalObjects;
                }
                else {
                    auto m = priority::decode(bytes->getBytes(), protocol == &sremProtocol ? 2007 : 2008);
                    context.infoColumn << "station:" << m.sender << " intersection:" << m.intersection << " sequence:" << m.sequence;
                }
            }
            catch (const cRuntimeError&) {
                context.infoColumn << "invalid facilities payload";
            }
        }
        else if (const auto map = dynamicPtrCast<const MapemPacket>(chunk)) {
            context.typeColumn << "MAPEM";
            context.infoColumn << "intersection:" << map->getIntersection().id << " geometryRevision:" << unsigned(map->getGeometryRevision())
                               << " lanes:" << map->getLanesArraySize();
        }
        else if (const auto state = dynamicPtrCast<const SpatemPacket>(chunk)) {
            context.typeColumn << "SPATEM";
            context.infoColumn << "intersection:" << state->getIntersection().id << " geometryRevision:" << unsigned(state->getGeometryRevision());
            for (const auto& movement : state->getSpatem().movements) {
                context.infoColumn << " group:" << unsigned(movement.group) << " phase:" << unsigned(movement.getPhase());
                if (movement.minEndTime)
                    context.infoColumn << " minEndTime:" << *movement.minEndTime;
            }
        }
    }
};

} // namespace

EXECUTE_PRE_NETWORK_SETUP(
    registerBtpBPort(2007, sremProtocol);
    registerBtpBPort(2008, ssemProtocol);
    registerBtpBPort(2009, cpmProtocol);
    registerBtpBPort(Mapem::port, InfrastructureProtocol::mapem);
    registerBtpBPort(Spatem::port, InfrastructureProtocol::spatem);
)

Register_Protocol_Dissector(&cpmProtocol, InfrastructureProtocolDissector);
Register_Protocol_Dissector(&sremProtocol, InfrastructureProtocolDissector);
Register_Protocol_Dissector(&ssemProtocol, InfrastructureProtocolDissector);
Register_Protocol_Printer(&cpmProtocol, InfrastructureProtocolPrinter);
Register_Protocol_Printer(&sremProtocol, InfrastructureProtocolPrinter);
Register_Protocol_Printer(&ssemProtocol, InfrastructureProtocolPrinter);
Register_Protocol_Dissector(&InfrastructureProtocol::mapem, InfrastructureProtocolDissector);
Register_Protocol_Dissector(&InfrastructureProtocol::spatem, InfrastructureProtocolDissector);
Register_Protocol_Printer(&InfrastructureProtocol::mapem, InfrastructureProtocolPrinter);
Register_Protocol_Printer(&InfrastructureProtocol::spatem, InfrastructureProtocolPrinter);

} // namespace inet::its
