// SPDX-License-Identifier: LGPL-3.0-or-later
#pragma once

#include "rodas/applications/its/Uper.h"

namespace inet::its::ivim {

// A deliberately narrow ISO/TS 19321:2020 profile: one eastbound segment at
// the equator and one Vienna C14 speed limit. Coordinates are 1e-7 degrees,
// times are milliseconds since 2004-01-01 UTC, and speed is whole km/h.
struct Advice {
    uint32_t station = 0;
    int country = 0, provider = 0, id = 1;
    int64_t timestamp = 0, validTo = 0;
    int status = 0; // 0 new, 1 update, 2 cancellation
    int startLongitude = 0, endLongitude = 0;
    int speedKph = 0;
};

inline std::vector<uint8_t> encode(const Advice& a)
{
    UperWriter w;
    w.integer(2, {0,255}); w.integer(6, {0,255}); w.integer(a.station, {0,4294967295LL});
    w.flag(true); // IviStructure optional containers present
    w.flag(false); w.bits(0b1010,4); // management extension; timeStamp and validTo
    w.integer(a.country,{0,1023}); w.integer(a.provider,{0,16383});
    w.flag(false); w.integer(a.id,{1,32767});
    w.integer(a.timestamp,{0,4398046511103LL}); w.integer(a.validTo,{0,4398046511103LL});
    if (a.status < 0 || a.status > 2 || a.startLongitude < 0 || a.startLongitude > 131071 || a.endLongitude <= a.startLongitude || a.endLongitude - a.startLongitude > 131071 || a.speedKph < 1)
        throw cRuntimeError("Invalid IVIM roadwork advice");
    w.integer(a.status,{0,7});
    w.flag(false); w.integer(2,{1,8}); // two IviContainers
    w.flag(false); w.integer(0,{0,4}); // glc
    w.flag(false); w.bits(0,3); // glc extension and optional fields
    w.integer(0,{-900000000,900000001}); w.integer(0,{-1800000000,1800000001});
    w.integer(4095,{0,4095}); w.integer(4095,{0,4095}); w.integer(3601,{0,3601});
    w.integer(800001,{-100000,800001}); w.integer(15,{0,15});
    w.flag(false); w.integer(1,{1,16}); // one glc part
    w.flag(false); w.bits(1,4); // zone present
    w.flag(false); w.integer(1,{1,32}); // zone ID
    w.flag(false); w.integer(0,{0,2}); // segment
    w.flag(false); // lane width absent
    w.flag(false); w.integer(0,{0,3}); // deltaPositions
    w.flag(false); w.integer(2,{1,32});
    w.integer(0,{-131071,131072}); w.integer(a.startLongitude,{-131071,131072});
    w.integer(0,{-131071,131072}); w.integer(a.endLongitude - a.startLongitude,{-131071,131072});
    w.flag(false); w.integer(1,{0,4}); // giv
    w.flag(false); w.integer(1,{1,16}); // one giv part
    w.flag(false); w.bits(0b00110000000000,14); // relevanceZoneIds and direction
    w.flag(false); w.integer(1,{1,8}); w.flag(false); w.integer(1,{1,32});
    w.integer(0,{0,2}); w.integer(1,{0,7}); // same direction; regulatory
    w.flag(false); w.integer(1,{1,4}); // one road sign
    w.flag(false); w.flag(false); w.integer(0,{0,3}); // Vienna convention
    w.bits(0b011,3); w.integer(2,{0,7}); w.integer(14,{1,64}); w.integer(0,{0,7});
    w.integer(a.speedKph,{0,65535}); w.integer(0,{0,15}); // km/h
    return w.bytes();
}

inline Advice decode(const std::vector<uint8_t>& bytes)
{
    UperReader r(bytes); Advice a;
    r.expect(2,8); r.expect(6,8); a.station=r.integer({0,4294967295LL});
    r.expect(1,1); r.expect(0,1); r.expect(0b1010,4);
    a.country=r.integer({0,1023}); a.provider=r.integer({0,16383});
    r.expect(0,1); a.id=r.integer({1,32767});
    a.timestamp=r.integer({0,4398046511103LL}); a.validTo=r.integer({0,4398046511103LL});
    a.status=r.integer({0,7}); if (a.status > 2) throw cRuntimeError("Unsupported IVIM status");
    r.expect(0,1); r.expect(1,3); r.expect(0,1); r.expect(0,3);
    r.expect(0,1); r.expect(0,3);
    if (r.integer({-900000000,900000001}) != 0 || r.integer({-1800000000,1800000001}) != 0)
        throw cRuntimeError("Unsupported IVIM reference position");
    r.expect(4095,12); r.expect(4095,12); r.expect(3601,12); r.expect(900001,20); r.expect(15,4);
    r.expect(0,1); r.expect(0,4); r.expect(0,1); r.expect(1,4);
    r.expect(0,1); r.expect(0,5); r.expect(0,1); r.expect(0,2); r.expect(0,1);
    r.expect(0,1); r.expect(0,2); r.expect(0,1); r.expect(1,5);
    if (r.integer({-131071,131072}) != 0) throw cRuntimeError("Unsupported IVIM latitude delta");
    a.startLongitude=r.integer({-131071,131072});
    if (r.integer({-131071,131072}) != 0) throw cRuntimeError("Unsupported IVIM latitude delta");
    const auto delta = r.integer({-131071,131072});
    if (delta == 131072 || a.startLongitude == 131072) throw cRuntimeError("Unavailable IVIM longitude");
    a.endLongitude = a.startLongitude + delta;
    r.expect(0,1); r.expect(1,3); r.expect(0,1); r.expect(0,4);
    r.expect(0,1); r.expect(0b00110000000000,14);
    r.expect(0,1); r.expect(0,3); r.expect(0,1); r.expect(0,5);
    r.expect(0,2); r.expect(1,3); r.expect(0,1); r.expect(0,2);
    r.expect(0,1); r.expect(0,1); r.expect(0,2);
    r.expect(0b011,3); r.expect(2,3); r.expect(13,6); r.expect(0,3);
    a.speedKph=r.integer({0,65535}); r.expect(0,4); r.finish();
    if (a.startLongitude < 0 || a.startLongitude >= a.endLongitude || a.speedKph == 0) throw cRuntimeError("Invalid IVIM roadwork advice");
    return a;
}
} // namespace inet::its::ivim
