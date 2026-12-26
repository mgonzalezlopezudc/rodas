// SPDX-License-Identifier: LGPL-3.0-or-later
#include "rodas/applications/automotive/diagnostics/Diagnostics.h"
#include <algorithm>

namespace inet::automotive::diagnostics {

using namespace wire;

Bytes UdsServer::read(const Bytes& request, int64_t nowMs)
{
    if (request.empty())
        throw std::invalid_argument("Missing service");
    if (nowMs >= expiryMs)
        extended = false;
    expiryMs = nowMs + inactivityMs;
    auto service = request.front();
    if (service != 0x22 && service != 0x10 && service != 0x3e)
        return {0x7f, service, 0x11};
    if (request.size() != (service == 0x22 ? 3 : 2))
        return {0x7f, service, 0x13};
    if (service == 0x10) {
        if (request[1] != 1 && request[1] != 3)
            return {0x7f, service, 0x12};
        extended = request[1] == 3;
        return {0x50, request[1], 0, 50, 1, 0xf4};
    }
    if (service == 0x3e)
        return request[1] == 0 ? Bytes{0x7e, 0} : Bytes{0x7f, service, 0x12};
    Bytes response{0x62, request[1], request[2]};
    switch (wire::read(request, 1, 2)) {
        case 0x1234: response.push_back(42); break;
        case 0x1235:
            if (!extended)
                return {0x7f, 0x22, 0x31};
            response.push_back(0x78);
            break;
        case 0xf190:
            for (auto c : std::string("RODAS000000000001"))
                response.push_back(c);
            break;
        case 0xf191:
            for (int i = 0; i < 128; ++i)
                response.push_back(i);
            break;
        default: return {0x7f, 0x22, 0x31};
    }
    return response;
}

void UdsClient::start(const Bytes& bytes, int64_t nowMs, int p2Ms)
{
    if (active || bytes.empty() || p2Ms <= 0)
        throw std::invalid_argument("Invalid diagnostic transaction");
    request = bytes;
    active = true;
    deadlineMs = nowMs + p2Ms;
}

// Only the single-DID and subfunction formats modeled by UdsServer can
// complete a transaction. An unrelated reply cannot drain a closed route.
static bool matchesResponse(const Bytes& request, const Bytes& response)
{
    if (request.empty() || response.empty())
        return false;
    if (response[0] == 0x7f)
        return response.size() == 3 && response[1] == request[0];
    if (response[0] != request[0] + 0x40 || response.size() < request.size() ||
        !std::equal(request.begin() + 1, request.end(), response.begin() + 1))
        return false;
    if (request[0] == 0x10)
        return request.size() == 2 && response.size() == 6;
    if (request[0] == 0x3e)
        return request.size() == 2 && response.size() == 2;
    if (request[0] != 0x22 || request.size() != 3)
        return false;
    switch (read(request, 1, 2)) {
        case 0x1234: case 0x1235: return response.size() == 4;
        case 0xf190: return response.size() == 20;
        case 0xf191: return response.size() == 131;
        default: return false;
    }
}

bool UdsClient::receive(const Bytes& response, int64_t nowMs, int p2StarMs)
{
    if (!active || timedOut(nowMs) || !matchesResponse(request, response))
        return false;
    if (pending(response, request[0])) {
        deadlineMs = nowMs + p2StarMs;
        return false;
    }
    active = false;
    return true;
}

Bytes frame(Type type, const Bytes& payload, uint8_t version)
{
    Bytes result{version, uint8_t(~version), uint8_t(type >> 8), uint8_t(type), 0, 0, 0, 0};
    put(result, 4, 4, payload.size());
    result.insert(result.end(), payload.begin(), payload.end());
    return result;
}

int headerError(const Bytes& h, bool udp)
{
    if (h.size() < 8 || (h[0] ^ h[1]) != 255)
        return 0;
    auto type = read(h, 2, 2), size = read(h, 4, 4);
    if (h[0] != 3 && !(udp && type == IDENTIFY && h[0] == 255))
        return 0;
    if (size > 4096)
        return 2;
    if (udp != (type == IDENTIFY || type == VEHICLE))
        return 1;
    switch (type) {
        case NACK: return size == 1 ? -1 : 4;
        case IDENTIFY: return size == 0 ? -1 : 4;
        case VEHICLE: return size == 33 ? -1 : 4;
        case ACTIVATE: return size == 7 ? -1 : 4;
        case ACTIVATED: return size == 9 ? -1 : 4;
        case DIAGNOSTIC: case ACK: case REJECT: return size >= 5 ? -1 : 4;
        default: return 1;
    }
}

Bytes Router::accept(const Bytes& data, bool refuse)
{
    if (headerError(data, false) >= 0 || data.size() != 8 + read(data, 4, 4))
        throw std::invalid_argument("Invalid DoIP request");
    auto type = read(data, 2, 2);
    if (type == ACTIVATE) {
        active = read(data, 8, 2) == tester && data[10] == 0;
        return frame(ACTIVATED, {data[8], data[9], 0x10, 0, uint8_t(active ? 0x10 : 0), 0, 0, 0, 0});
    }
    if (!active || type != DIAGNOSTIC)
        return {};
    auto address = read(data, 10, 2);
    uint8_t reason = 0;
    if (read(data, 8, 2) != tester)
        reason = 2;
    else if (address != target)
        reason = address == target + 1u ? 6 : 3;
    else if (refuse || busy || quarantined)
        reason = 8;
    if (!reason) {
        busy = true;
        request.assign(data.begin() + 12, data.end());
    }
    return frame(reason ? REJECT : ACK, {data[10], data[11], data[8], data[9], reason});
}

Bytes Router::reply(const Bytes& uds)
{
    if (!busy || !matchesResponse(request, uds))
        return {};
    bool discard = quarantined || !active;
    if (!pending(uds, request.front())) {
        busy = false;
        quarantined = false;
    }
    if (discard)
        return {};
    Bytes payload{uint8_t(target >> 8), uint8_t(target), uint8_t(tester >> 8), uint8_t(tester)};
    payload.insert(payload.end(), uds.begin(), uds.end());
    return frame(DIAGNOSTIC, payload);
}

void Router::disconnect()
{
    active = false;
    quarantined = busy;
}

} // namespace inet::automotive::diagnostics
