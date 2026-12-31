// SPDX-License-Identifier: LGPL-3.0-or-later
#include "rodas/applications/someip/SomeIpTransport.h"
#include <algorithm>

namespace inet::someip {

using namespace automotive::wire;

// AUTOSAR FO R22-11 Table 4.4 and PRS_SOMEIP_00367.
static constexpr uint8_t TP_FLAG = 0x20;

static bool supportedBaseType(uint8_t type)
{
    return type == 0 || type == 1 || type == 2 || type == 0x80 || type == 0x81;
}

Bytes Frame::encode() const
{
    if (payload.size() > 65528 || !supportedBaseType(type & ~TP_FLAG))
        throw std::invalid_argument("Unsupported SOME/IP frame");
    Bytes data(16);
    put(data, 0, 2, service);
    put(data, 2, 2, method);
    put(data, 4, 4, payload.size() + 8);
    put(data, 8, 2, client);
    put(data, 10, 2, session);
    data[12] = data[13] = 1;
    data[14] = type;
    data[15] = code;
    data.insert(data.end(), payload.begin(), payload.end());
    return data;
}

Frame Frame::decode(const Bytes& data)
{
    if (data.size() < 16 || data.size() > 65544 || read(data, 4, 4) != data.size() - 8 ||
        data[12] != 1 || data[13] != 1 || !supportedBaseType(data[14] & ~TP_FLAG))
        throw std::invalid_argument("Invalid SOME/IP frame");
    Frame f;
    f.service = read(data, 0, 2);
    f.method = read(data, 2, 2);
    f.client = read(data, 8, 2);
    f.session = read(data, 10, 2);
    f.type = data[14];
    f.code = data[15];
    f.payload.assign(data.begin() + 16, data.end());
    return f;
}

std::vector<Frame> Frame::discoveryEntries() const
{
    const auto& p = payload;
    if (service != 0xffff || method != 0x8100 || client || !session || type != 2 || code ||
        p.size() < 28 || (read(p, 0, 4) & 0x3fffffff))
        throw std::invalid_argument("Invalid SD envelope");
    const auto entries = read(p, 4, 4);
    if (!entries || entries % 16 || entries > 16 * 16 || 12 + entries > p.size())
        throw std::invalid_argument("Invalid SD entry list");
    auto options = read(p, 8 + entries, 4);
    if (options != p.size() - 12 - entries || options % 12 || options > 16 * 12)
        throw std::invalid_argument("Expected at most 16 IPv4 endpoint options");
    for (size_t i = 12 + entries; i < p.size(); i += 12)
        if (read(p, i, 2) != 9 || (p[i + 2] != 4 && p[i + 2] != 20) ||
            p[i + 3] || p[i + 8] || p[i + 9] != 17 || !read(p, i + 10, 2))
            throw std::invalid_argument("Invalid SD endpoint option");

    std::vector<Frame> result;
    for (size_t i = 8; i < 8 + entries; i += 16) {
        // This profile permits one contiguous option run of zero or one endpoint.
        bool endpoint = p[i + 3] == 0x10;
        if ((p[i] != 0 && p[i] != 1 && p[i] != 6 && p[i] != 7) ||
            p[i + 2] || (endpoint ? p[i + 1] >= options / 12 : p[i + 1] || p[i + 3]))
            throw std::invalid_argument("Invalid SD entry or option reference");
        Frame entry{service, method, client, session, type, code, Bytes(28)};
        auto& data = entry.payload;
        data[0] = p[0];
        data[7] = 16;
        std::copy_n(p.begin() + i, 16, data.begin() + 8);
        if (endpoint) {
            data[9] = 0;
            data[27] = 12;
            auto start = p.begin() + 12 + entries + 12 * p[i + 1];
            data.insert(data.end(), start, start + 12);
        }
        result.push_back(std::move(entry));
    }
    return result;
}

Frame Subscription::encode(uint16_t session) const
{
    bool endpoint = !ack || multicast;
    if (!session || !group || ttl >= 0xffffff || (endpoint && (!port || !address)) || (multicast && (!ack || !ttl)))
        throw std::invalid_argument("Invalid subscription");
    Frame frame{0xffff, 0x8100, 0, session, 2, 0, {}};
    auto& p = frame.payload;
    p.resize(endpoint ? 40 : 28);
    p[0] = reboot ? 0xc0 : 0x40;
    p[7] = 16;
    p[8] = ack ? 7 : 6;
    p[11] = endpoint ? 16 : 0;
    put(p, 12, 2, service);
    put(p, 14, 2, instance);
    p[16] = 1;
    put(p, 17, 3, ttl);
    put(p, 22, 2, group);
    if (endpoint) {
        p[27] = 12;
        p[29] = 9;
        p[30] = multicast ? 20 : 4;
        put(p, 32, 4, address);
        p[37] = 17;
        put(p, 38, 2, port);
    }
    return frame;
}

Subscription Subscription::decode(const Frame& f)
{
    const auto& p = f.payload;
    if (f.service != 0xffff || f.method != 0x8100 || f.client || f.type != 2 || f.code ||
        (p.size() != 28 && p.size() != 40))
        throw std::invalid_argument("Invalid SD header");
    Subscription s;
    s.reboot = p[0] & 0x80;
    s.ack = p[8] == 7;
    s.service = read(p, 12, 2);
    s.instance = read(p, 14, 2);
    s.ttl = read(p, 17, 3);
    s.group = read(p, 22, 2);
    if (p.size() == 40) {
        s.multicast = p[30] == 20;
        s.address = read(p, 32, 4);
        s.port = read(p, 38, 2);
        if (s.multicast != ((s.address >> 28) == 14))
            throw std::invalid_argument("Wrong endpoint type");
    }
    // One entry, one option run, zero counter and no initial-data request.
    if (s.encode(f.session).payload != p)
        throw std::invalid_argument("Unsupported SD entry or option reference");
    return s;
}

std::vector<Frame> Frame::segment(size_t size) const
{
    if (!session || !size || size > 1392 || size % 16 || !supportedBaseType(type) || payload.empty() || payload.size() > 65528)
        throw std::invalid_argument("Invalid TP segmentation");
    std::vector<Frame> result;
    for (size_t pos = 0; pos < payload.size(); pos += size) {
        auto end = std::min(pos + size, payload.size());
        Frame f{service, method, client, session, static_cast<uint8_t>(type | TP_FLAG), code, Bytes(4)};
        put(f.payload, 0, 4, pos | (end < payload.size()));
        f.payload.insert(f.payload.end(), payload.begin() + pos, payload.begin() + end);
        result.push_back(std::move(f));
    }
    return result;
}

Assembler::Assembler(uint16_t service, uint16_t method, uint8_t messageType, ReassemblyConfig config) :
    service(service), method(method), messageType(messageType), config(config)
{
    if (!config.maxPayloadBytes || config.maxPayloadBytes > 65528 || !config.maxPeers)
        throw std::invalid_argument("Invalid SOME/IP-TP reassembly limits");
    if (!supportedBaseType(messageType))
        throw std::invalid_argument("Expected unsegmented SOME/IP message type");
}

std::optional<Frame> Assembler::accept(uint32_t address, uint16_t port, Frame f, int64_t nowMs)
{
    if (f.type != (messageType | TP_FLAG) || f.service != service || f.method != method)
        return {};
    auto key = std::make_tuple(address, port, f.client);
    auto malformed = [&]() -> std::optional<Frame> {
        // PRS_SOMEIP_00754. Invalidate only the in-progress message.
        auto it = buffers.find(key);
        if (it != buffers.end() && it->second.session == f.session && !it->second.closed)
            buffers.erase(it);
        return {};
    };
    // R22-11 00729-00730: the four-byte TP word shares the 1400-byte UDP
    // payload budget. Only continuing data must end on a 16-byte boundary.
    if (f.payload.size() <= 4 || f.payload.size() > 1400)
        return malformed();
    auto header = read(f.payload, 0, 4);
    size_t pos = header & ~15u, length = f.payload.size() - 4;
    bool last = !(header & 1);
    // PRS_SOMEIP_00726 requires receivers to ignore the three reserved bits.
    if ((!last && length % 16) || pos > 65528 - length)
        return malformed();
    size_t end = pos + length;
    for (auto it = buffers.begin(); it != buffers.end(); )
        if (it->second.expiry <= nowMs)
            it = buffers.erase(it);
        else
            ++it;
    if (!buffers.count(key) && buffers.size() >= config.maxPeers)
        return {};
    auto& b = buffers[key];
    if (b.session != f.session || (!b.closed && b.data.empty()))
        b = {f.session, nowMs + 100, pos, pos, false, false, {}};
    if (b.closed)
        return {};
    // Keep a closed session until timeout or replacement. Repeated pieces
    // must not restart a message rejected for size or conflicting data.
    auto cancel = [&]() -> std::optional<Frame> {
        b.closed = true;
        b.data.clear();
        return {};
    };
    if (end > config.maxPayloadBytes)
        return cancel();
    // The accepted intervals must form one contiguous span in either
    // direction. A gap cancels the entire session's current assembly.
    if (pos > b.end || end < b.begin || (last && end < b.end) || (b.final && end > b.end)) {
        buffers.erase(key);
        return {};
    }
    if (config.cancelOnConflict) {
        const size_t first = std::max(pos, b.begin), limit = std::min(end, b.end);
        if (first < limit && !std::equal(b.data.begin() + first, b.data.begin() + limit,
                                        f.payload.begin() + 4 + (first - pos)))
            return cancel();
    }
    b.begin = std::min(pos, b.begin);
    b.end = std::max(end, b.end);
    b.data.resize(b.end);
    std::copy(f.payload.begin() + 4, f.payload.end(), b.data.begin() + pos);
    b.final |= last;
    if (!b.final || b.begin)
        return {};
    b.closed = true;
    f.type = messageType;
    f.payload = std::move(b.data);
    return f;
}

} // namespace inet::someip
