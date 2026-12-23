//
// Copyright (C) 2026 OpenSim Ltd.
//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

#include "rodas/transportlayer/isotp/common/IsoTpProtocolDissector.h"

#include "inet/common/packet/dissector/ProtocolDissectorRegistry.h"
#include "rodas/transportlayer/isotp/common/IsoTpHeader_m.h"
#include "rodas/transportlayer/contract/isotp/IsoTpProtocol.h"

namespace inet {
namespace isotp {

Register_Protocol_Dissector(&isotp::protocol, IsoTpProtocolDissector);

void IsoTpProtocolDissector::dissect(Packet *packet, const Protocol *protocol, ICallback& callback) const
{
    const auto& header = packet->popAtFront<IsoTpHeader>();
    callback.startProtocolDataUnit(&isotp::protocol);
    callback.visitChunk(header, &isotp::protocol);
    if (packet->getDataLength() > b(0))
        callback.visitChunk(packet->popAtFront(packet->getDataLength()), &isotp::protocol);
    callback.endProtocolDataUnit(&isotp::protocol);
}

} // namespace isotp
} // namespace inet
