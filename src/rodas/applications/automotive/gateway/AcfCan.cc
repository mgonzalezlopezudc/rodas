// SPDX-License-Identifier: LGPL-3.0-or-later
#include "rodas/applications/automotive/gateway/AcfCan.h"

#include <algorithm>
#include <stdexcept>

namespace inet::automotive::acf {

static void validate(const Record& record)
{
    size_t n = record.data.size();
    if (record.bus > 31 || record.id > (record.extended ? 0x1fffffffU : 0x7ffU))
        throw std::invalid_argument("Invalid ACF CAN bus or identifier");
    if (!record.fd && (record.brs || record.esi))
        throw std::invalid_argument("FD flags on a Classical CAN record");
    if (n > 8 && (!record.fd || (n != 12 && n != 16 && n != 20 && n != 24 && n != 32 && n != 48 && n != 64)))
        throw std::invalid_argument("Unrepresentable CAN data length");
}

// All multibyte fields are in network byte order. No native bit fields.
static void put(Bytes& bytes, uint64_t value, int width)
{
    while (width > 0)
        bytes.push_back(value >> (8 * --width));
}

Bytes encode(const Batch& batch)
{
    if (batch.records.empty())
        throw std::invalid_argument("Empty TSCF stream payload");
    Bytes bytes{0x05, 0x81, batch.sequence, 0}; // TSCF, stream ID valid, TV
    put(bytes, batch.stream, 8);
    put(bytes, batch.presentationNs, 4);
    bytes.resize(HEADER_BYTES);
    for (const auto& record : batch.records) {
        validate(record);
        if (bytes.size() + record.wireSize() > MAX_BYTES)
            throw std::invalid_argument("Oversized TSCF stream payload");
        size_t pad = record.wireSize() - 16 - record.data.size();
        // Seven-bit ACF_CAN type 1, length in quadlets including padding.
        put(bytes, 0x0200 | (record.wireSize() / 4), 2);
        bytes.push_back((pad << 6) | 0x20 | (record.extended << 3) | (record.brs << 2) | (record.fd << 1) | record.esi);
        bytes.push_back(record.bus);
        put(bytes, record.ingressNs, 8);
        put(bytes, record.id, 4);
        bytes.insert(bytes.end(), record.data.begin(), record.data.end());
        bytes.insert(bytes.end(), pad, 0);
    }
    const size_t length = bytes.size() - HEADER_BYTES;
    bytes[20] = length >> 8;
    bytes[21] = length & 255;
    return bytes;
}

Batch decode(const Bytes& bytes)
{
    // IEEE 1722-2025 §3.3 and Figure 60: ignore reserved bits on reception.
    // Keep the profile checks on SV, version, MR, TV and TU.
    if (bytes.size() < HEADER_BYTES || bytes.size() > MAX_BYTES || bytes[0] != 5 ||
            (bytes[1] & 0xf9) != 0x81 || (bytes[3] & 0x01))
        throw std::invalid_argument("Unsupported TSCF header");
    // Only read fields inside a validated fixed header or bounded record.
    auto read = [&](size_t offset, int width) {
        uint64_t result = 0;
        while (width-- > 0)
            result = (result << 8) | bytes[offset++];
        return result;
    };
    size_t end = HEADER_BYTES + read(20, 2);
    // INET can deliver minimum-size Ethernet padding after the AVTPDU.
    if (end <= HEADER_BYTES || end > bytes.size() ||
            (end != bytes.size() && bytes.size() != 46))
        throw std::invalid_argument("Invalid TSCF length");

    Batch batch;
    batch.stream = read(4, 8);
    batch.sequence = bytes[2];
    batch.presentationNs = read(12, 4);
    for (size_t pos = HEADER_BYTES; pos < end; ) {
        if (end - pos < 16 || read(pos, 2) >> 9 != 1)
            throw std::invalid_argument("Truncated or unsupported ACF header");
        size_t length = (read(pos, 2) & 0x1ff) * 4;
        uint8_t flags = bytes[pos + 2];
        size_t pad = flags >> 6;
        if (length < 16 + pad || length > end - pos || (flags & 0x30) != 0x20)
            throw std::invalid_argument("Invalid ACF CAN size, remote request or missing timestamp");
        Record record;
        record.extended = flags & 8;
        record.brs = flags & 4;
        record.fd = flags & 2;
        record.esi = flags & 1;
        // Figure 65 reserves the upper three bits of each identifier field.
        record.bus = bytes[pos + 3] & 0x1f;
        record.ingressNs = read(pos + 4, 8);
        record.id = read(pos + 12, 4) & 0x1fffffffU;
        record.data.assign(bytes.begin() + pos + 16, bytes.begin() + pos + length - pad);
        validate(record);
        batch.records.push_back(std::move(record));
        pos += length;
    }
    return batch;
}

Buffer::Buffer(size_t maxBytes) : limit(maxBytes)
{
    if (limit < HEADER_BYTES + 16 || limit > MAX_BYTES)
        throw std::invalid_argument("ACF payload budget must be 40..1500 bytes");
}

void Buffer::append(Record record, omnetpp::simtime_t deadline)
{
    validate(record);
    if (!fits(record))
        throw std::length_error("ACF record exceeds remaining payload budget");
    expiry = empty() ? deadline : std::min(expiry, deadline);
    used += record.wireSize();
    pending.push_back(std::move(record));
}

std::vector<Record> Buffer::take()
{
    std::vector<Record> result;
    result.swap(pending);
    used = HEADER_BYTES;
    return result;
}

} // namespace inet::automotive::acf
