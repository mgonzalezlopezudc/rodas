// SPDX-License-Identifier: LGPL-3.0-or-later
#pragma once

#include "rodas/applications/its/Uper.h"

namespace inet::its::ivim {

// A deliberately narrow ISO/TS 19321:2020 profile: one segment and up to
// four Vienna C14 speed limits. Coordinates are 1e-7 degrees,
// times are milliseconds since 2004-01-01 UTC, and speed is whole km/h.
struct Advice {
    uint32_t station = 0;
    int country = 0, provider = 0, id = 1;
    int64_t timestamp = 0, validTo = 0;
    int status = 0; // 0 new, 1 update, 2 cancellation
    int startLongitude = 0, endLongitude = 0;
    int speedKph = 0;
    int referenceLatitude = 0, referenceLongitude = 0;
    int startLatitude = 0, endLatitude = 0; // Deltas from the reference.
    int direction = 0; // 0 same, 1 opposite, 2 both directions.
    std::vector<int> additionalSpeedsKph;
};

inline std::vector<uint8_t> encode(const Advice& a)
{
    auto validDelta = [](int64_t n) { return n >= -131071 && n <= 131071; };
    if (a.status < 0 || a.status > 2 || a.speedKph < 1 || a.speedKph > 65535 ||
        a.direction < 0 || a.direction > 2 || a.additionalSpeedsKph.size() > 3 ||
        a.referenceLatitude < -900000000 || a.referenceLatitude > 900000000 ||
        a.referenceLongitude < -1800000000 || a.referenceLongitude > 1800000000 ||
        !validDelta(a.startLatitude) || !validDelta(a.startLongitude) ||
        !validDelta(int64_t(a.endLatitude) - a.startLatitude) ||
        !validDelta(int64_t(a.endLongitude) - a.startLongitude) ||
        (a.startLatitude == a.endLatitude && a.startLongitude == a.endLongitude) ||
        int64_t(a.referenceLatitude) + a.startLatitude < -900000000 || int64_t(a.referenceLatitude) + a.startLatitude > 900000000 ||
        int64_t(a.referenceLatitude) + a.endLatitude < -900000000 || int64_t(a.referenceLatitude) + a.endLatitude > 900000000 ||
        int64_t(a.referenceLongitude) + a.startLongitude < -1800000000 || int64_t(a.referenceLongitude) + a.startLongitude > 1800000000 ||
        int64_t(a.referenceLongitude) + a.endLongitude < -1800000000 || int64_t(a.referenceLongitude) + a.endLongitude > 1800000000)
        throw cRuntimeError("Invalid IVIM roadwork advice");
    for (int speed : a.additionalSpeedsKph)
        if (speed < 1 || speed > 65535) throw cRuntimeError("Invalid IVIM speed");
    UperWriter w;
    w.integer(2, {0,255}); w.integer(6, {0,255}); w.integer(a.station, {0,4294967295LL});
    w.flag(true); // IviStructure optional containers present
    w.flag(false); w.bits(0b1010,4); // management extension; timeStamp and validTo
    w.integer(a.country,{0,1023}); w.integer(a.provider,{0,16383});
    w.flag(false); w.integer(a.id,{1,32767});
    w.integer(a.timestamp,{0,4398046511103LL}); w.integer(a.validTo,{0,4398046511103LL});
    w.integer(a.status,{0,7});
    w.flag(false); w.integer(2,{1,8}); // two IviContainers
    w.flag(false); w.integer(0,{0,4}); // glc
    w.flag(false); w.bits(0,3); // glc extension and optional fields
    w.integer(a.referenceLatitude,{-900000000,900000001}); w.integer(a.referenceLongitude,{-1800000000,1800000001});
    w.integer(4095,{0,4095}); w.integer(4095,{0,4095}); w.integer(3601,{0,3601});
    w.integer(800001,{-100000,800001}); w.integer(15,{0,15});
    w.flag(false); w.integer(1,{1,16}); // one glc part
    w.flag(false); w.bits(1,4); // zone present
    w.flag(false); w.integer(1,{1,32}); // zone ID
    w.flag(false); w.integer(0,{0,2}); // segment
    w.flag(false); // lane width absent
    w.flag(false); w.integer(0,{0,3}); // deltaPositions
    w.flag(false); w.integer(2,{1,32});
    w.integer(a.startLatitude,{-131071,131072}); w.integer(a.startLongitude,{-131071,131072});
    w.integer(a.endLatitude - a.startLatitude,{-131071,131072}); w.integer(a.endLongitude - a.startLongitude,{-131071,131072});
    w.flag(false); w.integer(1,{0,4}); // giv
    w.flag(false); w.integer(1,{1,16}); // one giv part
    w.flag(false); w.bits(0b00110000000000,14); // relevanceZoneIds and direction
    w.flag(false); w.integer(1,{1,8}); w.flag(false); w.integer(1,{1,32});
    w.integer(a.direction,{0,2}); w.integer(1,{0,7}); // regulatory
    w.flag(false); w.integer(1 + a.additionalSpeedsKph.size(),{1,4});
    auto sign = [&](int speed) {
        w.flag(false); w.flag(false); w.integer(0,{0,3}); // Vienna convention
        w.bits(0b011,3); w.integer(2,{0,7}); w.integer(14,{1,64}); w.integer(0,{0,7});
        w.integer(speed,{0,65535}); w.integer(0,{0,15}); // km/h
    };
    sign(a.speedKph);
    for (int speed : a.additionalSpeedsKph) sign(speed);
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
    a.referenceLatitude=r.integer({-900000000,900000001});
    a.referenceLongitude=r.integer({-1800000000,1800000001});
    r.expect(4095,12); r.expect(4095,12); r.expect(3601,12); r.expect(900001,20); r.expect(15,4);
    r.expect(0,1); r.expect(0,4); r.expect(0,1); r.expect(1,4);
    r.expect(0,1); r.expect(0,5); r.expect(0,1); r.expect(0,2); r.expect(0,1);
    r.expect(0,1); r.expect(0,2); r.expect(0,1); r.expect(1,5);
    a.startLatitude=r.integer({-131071,131072});
    a.startLongitude=r.integer({-131071,131072});
    const auto latDelta = r.integer({-131071,131072});
    const auto lonDelta = r.integer({-131071,131072});
    if (latDelta == 131072 || lonDelta == 131072 || a.startLatitude == 131072 || a.startLongitude == 131072)
        throw cRuntimeError("Unavailable IVIM coordinate delta");
    a.endLatitude = a.startLatitude + latDelta;
    a.endLongitude = a.startLongitude + lonDelta;
    r.expect(0,1); r.expect(1,3); r.expect(0,1); r.expect(0,4);
    r.expect(0,1); r.expect(0b00110000000000,14);
    r.expect(0,1); r.expect(0,3); r.expect(0,1); r.expect(0,5);
    a.direction=r.integer({0,2}); r.expect(1,3); r.expect(0,1);
    const int count=r.integer({1,4});
    for (int i=0; i<count; ++i) {
        r.expect(0,1); r.expect(0,1); r.expect(0,2);
        r.expect(0b011,3); r.expect(2,3); r.expect(13,6); r.expect(0,3);
        int speed=r.integer({0,65535}); r.expect(0,4);
        if (i == 0) a.speedKph=speed; else a.additionalSpeedsKph.push_back(speed);
    }
    r.finish();
    // Reuse the encoder validation, including geographic bounds and available values.
    (void)encode(a);
    return a;
}
} // namespace inet::its::ivim
