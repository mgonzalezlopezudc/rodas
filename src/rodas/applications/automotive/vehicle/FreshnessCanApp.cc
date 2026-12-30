// SPDX-License-Identifier: LGPL-3.0-or-later
#include "rodas/applications/automotive/vehicle/BrakeSecurity.h"
#include "rodas/applications/canapp/CanApp.h"
#include "rodas/linklayer/can/common/CanTag_m.h"
#include "inet/common/packet/Packet.h"
#include "inet/common/packet/chunk/BytesChunk.h"

namespace inet::automotive {

// A small, isolated experiment: one manager record and one brake association.
class FreshnessCanApp : public can::CanApp
{
    std::optional<BrakeSecurity> security;
    void initialize(int stage) override {
        CanApp::initialize(stage);
        if (stage == INITSTAGE_LOCAL) {
            auto initial = par("initialFreshness").intValue();
            if (initial < 0 || uint64_t(initial) > UINT32_MAX)
                throw cRuntimeError("Invalid freshness");
            security.emplace(uint32_t(initial));
            security->configureUpdate(*this);
        }
    }
    std::vector<uint8_t> buildPayloadBytes(uint16_t len, can::CanFrameFormat, uint16_t) override {
        std::vector<uint8_t> data;
        if (canId == 0x101) {
            auto token = par("managerRecord").stdstringValue();
            if (token.size() != 40 || token.find_first_not_of("0123456789abcdefABCDEF") != std::string::npos)
                throw cRuntimeError("Invalid manager record");
            for (size_t i = 0; i < token.size(); i += 2)
                data.push_back(std::stoul(token.substr(i, 2), nullptr, 16));
        }
        else {
            data.assign(8, 0x42);
            security->protect(data);
        }
        if (data.size() != len) throw cRuntimeError("Invalid experiment payload length");
        return data;
    }
    void handleMessageWhenUp(cMessage *msg) override {
        if (!msg->isSelfMessage()) {
            auto packet = check_and_cast<Packet *>(msg);
            auto ind = packet->findTag<can::CanInd>();
            if (ind && ind->getFrameFormat() == can::CAN_FBFF && (ind->getCanId() == 0x100 || ind->getCanId() == 0x101)) {
                auto bytes = packet->peekDataAsBytes()->getBytes();
                auto result = ind->getCanId() == 0x101 ? security->synchronize(bytes) : security->verify(bytes, 8);
                emit(registerSignal(ind->getCanId() == 0x101 ? "managerResult" : "brakeResult"), long(result));
            }
        }
        CanApp::handleMessageWhenUp(msg);
    }
};
Define_Module(FreshnessCanApp);
}
