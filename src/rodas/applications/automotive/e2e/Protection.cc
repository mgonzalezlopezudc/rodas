// SPDX-License-Identifier: LGPL-3.0-or-later
#include "rodas/applications/automotive/e2e/Protection.h"
#include <algorithm>

namespace inet::automotive::e2e {

void Stream::validate() const
{
    if ((profile != Profile::P01 && profile != Profile::P04 && profile != Profile::P05) ||
        !maxDelta || maxDelta >= modulus() || size > 4096 ||
        (profile == Profile::P01 && (size != 8 || dataId > 65535 || offset)) ||
        (profile == Profile::P05 && (size < 3 || dataId > 65535 || offset)) ||
        (profile == Profile::P04 && ((offset != 0 && offset != 8) || size < offset + 12)))
        throw std::invalid_argument("Invalid E2E layout, Data ID or counter window");
}

Bytes Stream::protect(const Bytes& data, unsigned counter) const
{
    validate();
    size_t header = profile == Profile::P01 ? 2 : profile == Profile::P05 ? 3 : 12;
    if (data.size() + header != size || counter >= modulus())
        throw std::invalid_argument("Invalid E2E payload length or counter");
    Bytes unit = data;
    unit.insert(unit.begin() + offset, header, 0);
    if (profile == Profile::P04) {
        auto put = [&](size_t i, uint32_t value, int width) {
            while (width) {
                unit[offset + i + --width] = value;
                value >>= 8;
            }
        };
        put(0, size, 2);
        put(2, counter, 2);
        put(4, dataId, 4);
        uint32_t crc = 0xffffffff;
        for (size_t i = 0; i < size; ++i) {
            if (i >= offset + 8 && i < offset + 12)
                continue;
            crc ^= unit[i];
            for (int j = 0; j < 8; ++j)
                crc = (crc >> 1) ^ ((crc & 1) ? 0xc8df352fu : 0);
        }
        put(8, ~crc, 4);
    }
    else if (profile == Profile::P05) {
        uint16_t crc = 0xffff;
        auto feed = [&](uint8_t b) {
            crc ^= b << 8;
            for (int j = 0; j < 8; ++j)
                crc = (crc << 1) ^ ((crc & 0x8000) ? 0x1021 : 0);
        };
        unit[2] = counter;
        for (size_t i = 2; i < size; ++i)
            feed(unit[i]);
        feed(dataId);
        feed(dataId >> 8);
        unit[0] = crc;
        unit[1] = crc >> 8;
    }
    else {
        uint8_t crc = 0;
        auto feed = [&](uint8_t b) {
            crc ^= b;
            for (int j = 0; j < 8; ++j)
                crc = (crc << 1) ^ ((crc & 0x80) ? 0x1d : 0);
        };
        feed(dataId);
        feed(dataId >> 8);
        unit[1] = counter;
        for (size_t i = 1; i < size; ++i)
            feed(unit[i]);
        unit[0] = crc;
    }
    return unit;
}

Status Receiver::verify(const Bytes& unit)
{
    if (unit.size() != stream.size)
        return Status::ERROR;
    auto h = unit.begin() + stream.offset;
    unsigned counter = stream.profile == Profile::P04 ? h[2] * 256 + h[3] :
                       stream.profile == Profile::P05 ? h[2] : h[1];
    size_t length = stream.profile == Profile::P04 ? 12 : stream.profile == Profile::P05 ? 3 : 2;
    Bytes data(unit.begin(), h);
    data.insert(data.end(), h + length, unit.end());
    if (counter >= stream.modulus() || stream.protect(data, counter) != unit)
        return Status::ERROR;
    unsigned delta = (counter + stream.modulus() - previous) % stream.modulus();
    previous = counter;
    if (delta == 0)
        return Status::REPEATED;
    if (delta > stream.maxDelta)
        return Status::WRONGSEQUENCE;
    return delta == 1 ? Status::OK : Status::OKSOMELOST;
}

Status Receiver::check(const Bytes *unit)
{
    auto status = unit ? verify(*unit) : Status::NONEWDATA;
    if (state == State::NODATA && !unit)
        return status;
    if (state == State::NODATA)
        state = State::INIT;
    if (status == Status::OK || status == Status::OKSOMELOST) {
        bad = 0;
        if (++good >= 2)
            state = State::VALID;
    }
    else {
        good = 0;
        if (++bad >= 2)
            state = State::INVALID;
    }
    return status;
}

} // namespace inet::automotive::e2e
