// SPDX-License-Identifier: LGPL-3.0-or-later
#include "rodas/applications/canapp/J1939App.h"
#include "rodas/applications/canapp/Dm1Codec.h"
#include "inet/common/packet/Packet.h"
#include "inet/common/packet/chunk/BytesChunk.h"
#include "rodas/linklayer/can/common/CanTag_m.h"
namespace inet { namespace can {
class J1939Dm1App : public J1939App
{
    std::vector<uint8_t> payload;
    void initialize(int stage) override
    {
        J1939App::initialize(stage);
        if (stage == INITSTAGE_LOCAL) {
            payload = encodeDm1(par("dm1Codes").stdstringValue());
            if (payload.size() != 6 || payloadLength != 8 || par("pgn").intValue() != 0xfeca)
                throw cRuntimeError("Single-frame DM1 requires exactly one DTC and an 8-byte payload");
            payload.resize(8, 0xff);
        }
    }
    std::vector<uint8_t> buildPayloadBytes(uint16_t, CanFrameFormat, uint16_t) override { return payload; }
    void handleMessageWhenUp(cMessage *msg) override
    {
        if (!msg->isSelfMessage()) {
            auto packet = check_and_cast<Packet *>(msg);
            auto ind = packet->findTag<CanInd>();
            if (ind && (ind->getCanId() & 0x03ffff00) == 0x00feca00 && packet->getDataLength() == B(8)) {
                auto bytes = packet->peekDataAsBytes()->getBytes();
                if ((bytes[5] & 0x80) || bytes[6] != 0xff || bytes[7] != 0xff)
                    throw cRuntimeError("Unsupported single-frame DM1 encoding or padding");
                unsigned spn = bytes[2] | (unsigned(bytes[3]) << 8) | (unsigned(bytes[4] >> 5) << 16);
                EV_INFO << "Single DM1 lamps=" << unsigned(bytes[0]) << "," << unsigned(bytes[1])
                        << " dtc=" << spn << ":" << unsigned(bytes[4] & 31) << ":" << unsigned(bytes[5] & 127) << endl;
                emit(registerSignal("dm1Received"), long(spn));
            }
        }
        J1939App::handleMessageWhenUp(msg);
    }
};
Define_Module(J1939Dm1App);
}}
