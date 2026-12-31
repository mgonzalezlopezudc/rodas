// SPDX-License-Identifier: LGPL-3.0-or-later
#include "rodas/applications/its/CpmCodec.h"

#include <algorithm>
#include <cmath>
#include <set>

namespace inet::its::cpm {

namespace {
// Optional-field mask in PerceivedObject declaration order. Unknown
// extensions are outside this codec's profile and fail closed.
enum Field { ID = 8192, VELOCITY = 4096, ANGLES = 1024, LENGTH = 32, QUALITY = 8, CLASS = 2 };

constexpr int objectCountBits = 9;
constexpr size_t longLengthThreshold = 128;

// Use the same field widths as the encoder after it has validated the report.
struct ObjectBitCounter {
    size_t size = 0;
    void bits(uint64_t, int width) { size += width; }
    void flag(bool) { ++size; }
    void integer(int64_t, UperRange range) { size += range.width(); }
};

template<typename Writer>
void putObject(Writer& w, const Object& o)
{
    w.bits(ID | (o.speedCms >= 0 ? VELOCITY : 0) | (o.yawDecideg >= 0 ? ANGLES : 0) |
           (o.lengthDm >= 0 ? LENGTH : 0) | (o.quality >= 0 ? QUALITY : 0) |
           (o.kind != Kind::UNKNOWN ? CLASS : 0), 15); // Includes extension bit.
    w.bits(o.id, 16);
    w.integer(o.deltaMs, {-2048, 2047});
    w.flag(false);
    for (auto value : {o.eastCm, o.northCm}) {
        w.integer(value, {-131072, 131071});
        w.bits(4095, 12); // unavailable confidence
    }
    auto angle = [&](int value) {
        w.integer(value, {0, 3601});
        w.integer(127, {1, 127});
    };
    if (o.speedCms >= 0) {
        w.bits(0, 2); // polar, no vertical velocity
        w.integer(o.speedCms, {0, 16383});
        w.integer(127, {1, 127});
        angle(o.directionDecideg);
    }
    if (o.yawDecideg >= 0) {
        w.bits(0, 2);
        angle(o.yawDecideg);
    }
    if (o.lengthDm >= 0) {
        w.integer(o.lengthDm, {1, 256});
        w.integer(32, {1, 32});
    }
    if (o.quality >= 0)
        w.integer(o.quality, {0, 15});
    if (o.kind != Kind::UNKNOWN) {
        w.bits(0, 3); // one class
        if (isTypeA(o.kind)) {
            w.bits(1, 3); // vruSubClass
            w.bits(o.kind == Kind::CYCLIST ? 1 : 0, 3);
            // ENUMERATED encodes the root index, not the assigned value.
            w.bits(1, o.kind == Kind::CYCLIST ? 4 : 3);
        }
        else {
            w.bits(0, 3);
            w.bits(5, 4); // passengerCar in restricted TrafficParticipantType
        }
        w.integer(100, {1, 101});
    }
}

Object getObject(UperReader& r)
{
    Object o;
    int fields = r.bits(15);
    if (!(fields & ID) || (fields & ~(ID | VELOCITY | ANGLES | LENGTH | QUALITY | CLASS)))
        throw cRuntimeError("Unsupported CPM object fields");
    o.id = r.bits(16);
    o.deltaMs = r.integer({-2048, 2047});
    r.expect(0, 1);
    auto coordinate = [&]() {
        int value = r.integer({-131072, 131071});
        r.bits(12);
        return value;
    };
    o.eastCm = coordinate();
    o.northCm = coordinate();
    auto angle = [&]() {
        int value = r.integer({0, 3601});
        r.integer({1, 127});
        return value;
    };
    if (fields & VELOCITY) {
        r.expect(0, 2);
        o.speedCms = r.bits(14);
        r.integer({1, 127});
        o.directionDecideg = angle();
    }
    if (fields & ANGLES) {
        r.expect(0, 2);
        o.yawDecideg = angle();
    }
    if (fields & LENGTH) {
        o.lengthDm = r.integer({1, 256});
        r.bits(5);
    }
    if (fields & QUALITY)
        o.quality = r.bits(4);
    if (fields & CLASS) {
        r.expect(0, 3);
        switch (r.bits(3)) {
            case 1:
                switch (r.bits(3)) {
                    case 0: r.expect(1, 3); o.kind = Kind::PEDESTRIAN; break;
                    case 1: r.expect(1, 4); o.kind = Kind::CYCLIST; break;
                    default: throw cRuntimeError("Unsupported CPM VRU profile");
                }
                break;
            case 0: r.expect(5, 4); o.kind = Kind::CAR; break;
            default: throw cRuntimeError("Unsupported CPM classification");
        }
        r.integer({1, 101});
    }
    return o;
}

// The open type pads its two counts and object fields to whole octets before
// adding the length. Its container ID is part of the fixed segment overhead.
size_t objectPayloadBytes(size_t objectBits)
{
    const size_t bytes = (2 * objectCountBits + objectBits + 7) / 8;
    return bytes + (bytes < longLengthThreshold ? 1 : 2);
}

void container(UperWriter& w, int id, const Bytes& data)
{
    w.integer(id, {1, 16});
    if (data.size() >= 16384)
        throw cRuntimeError("CPM container too large");
    if (data.size() < longLengthThreshold)
        w.octets(data);
    else {
        w.bits(0x8000 | data.size(), 16);
        for (auto byte : data)
            w.bits(byte, 8);
    }
}
} // namespace

Bytes encode(const Report& m)
{
    if (m.objects.size() > 255 || m.totalObjects < int(m.objects.size()) || m.totalObjects > 255 ||
        m.segments < 1 || m.segments > 8 || m.segment < 1 || m.segment > m.segments ||
        (m.segment != 1 && m.sensorRadiusDm >= 0))
        throw cRuntimeError("Invalid CPM count or segmentation");
    UperWriter w;
    encodePduHeader(w, 14, m.station);
    w.bits(m.segments > 1 ? 2 : 0, 4);
    w.integer(m.timeMs, {0, (1LL << 42) - 1});
    m.reference.encode(w);
    if (m.segments > 1) {
        w.bits(m.segments - 1, 3);
        w.bits(m.segment - 1, 3);
    }
    // The final WITH COMPONENT constraint on ConstraintWrappedCpmContainers
    // removes the base list's extension bit (X.691:2021, 10.3.20).
    w.bits(m.sensorRadiusDm >= 0 ? 2 : 1, 3);
    if (m.orientationDecideg) {
        UperWriter vehicle;
        vehicle.bits(0, 4); // no extension, pitch, roll or trailers
        vehicle.integer(*m.orientationDecideg, {0, 3601});
        vehicle.integer(127, {1, 127});
        container(w, 1, vehicle.bytes());
    }
    else
        container(w, 2, {0});
    if (m.sensorRadiusDm >= 0) {
        UperWriter sensor;
        sensor.bits(0, 8); // one sensor
        sensor.bits(2, 3);
        sensor.bits(1, 8);
        sensor.bits(2, 5); // lidar
        sensor.bits(1, 4); // circular
        sensor.bits(0, 2);
        sensor.integer(m.sensorRadiusDm, {0, 4095});
        sensor.flag(false);
        container(w, 3, sensor.bytes());
    }
    UperWriter objects;
    objects.bits(m.totalObjects, objectCountBits);
    objects.bits(m.objects.size(), objectCountBits);
    std::set<uint16_t> ids;
    for (const auto& o : m.objects) {
        if (!ids.insert(o.id).second)
            throw cRuntimeError("Duplicate CPM object ID");
        putObject(objects, o);
    }
    container(w, 5, objects.bytes());
    return w.bytes();
}

Report decode(const Bytes& data)
{
    Report m;
    UperReader r(data);
    m.station = decodePduHeader(r, 14);
    r.expect(0, 2);
    bool segmented = r.flag();
    r.expect(0, 1);
    m.timeMs = r.bits(42);
    m.reference = ReferencePosition::decode(r);
    if (segmented) {
        m.segments = 1 + r.bits(3);
        m.segment = 1 + r.bits(3);
        if (m.segments == 1 || m.segment > m.segments)
            throw cRuntimeError("Invalid CPM segment");
    }
    int count = 1 + r.bits(3);
    std::set<int> containers;
    for (int i = 0; i < count; ++i) {
        int id = 1 + r.bits(4);
        if (!containers.insert(id).second)
            throw cRuntimeError("Duplicate CPM container");
        int length = r.bits(8);
        if (length >= 128) {
            if (length >= 192)
                throw cRuntimeError("Fragmented open type outside CPM profile");
            length = (length - 128) * 256 + r.bits(8);
            if (length < 128)
                throw cRuntimeError("Nonminimal CPM length");
        }
        Bytes bytes;
        for (int j = 0; j < length; ++j)
            bytes.push_back(r.bits(8));
        UperReader body(bytes);
        if (id == 1) {
            body.expect(0, 4);
            m.orientationDecideg = body.integer({0, 3601});
            body.integer({1, 127});
        }
        else if (id == 2)
            body.expect(0, 2);
        else if (id == 3 && m.segment == 1) {
            body.expect(0, 8);
            body.expect(2, 3);
            body.expect(1, 8);
            body.expect(2, 5);
            body.expect(1, 4);
            body.expect(0, 2);
            m.sensorRadiusDm = body.bits(12);
            body.expect(0, 1);
        }
        else if (id == 5) {
            body.expect(0, 1);
            m.totalObjects = body.bits(8);
            body.expect(0, 1);
            int size = body.bits(8);
            if (size > m.totalObjects)
                throw cRuntimeError("Invalid CPM local count");
            std::set<uint16_t> ids;
            while (size--) {
                auto o = getObject(body);
                if (!ids.insert(o.id).second)
                    throw cRuntimeError("Duplicate CPM object ID");
                m.objects.push_back(o);
            }
        }
        else
            throw cRuntimeError("Unsupported CPM container");
        body.finish();
    }
    if (containers.count(1) + containers.count(2) != 1 || !containers.count(5))
        throw cRuntimeError("Missing CPM container");
    r.finish();
    return m;
}

std::vector<Bytes> assemble(const Report& report, size_t budget)
{
    if (budget > 1394 || report.segments != 1)
        throw cRuntimeError("Invalid CPM assembly parameters");
    auto whole = encode(report);
    if (whole.size() <= budget)
        return {whole};
    Report piece = report;
    piece.objects.clear();
    piece.segments = 8; // Fixed-width field. Reserve it before packing.
    std::vector<Report> parts;
    const auto emptySize = encode(piece).size();
    if (emptySize > budget || report.objects.empty())
        throw cRuntimeError("CPM metadata exceeds budget");
    size_t overhead = emptySize - objectPayloadBytes(0);
    size_t objectBits = 0;
    for (const auto& o : report.objects) {
        ObjectBitCounter count;
        putObject(count, o);
        if (overhead + objectPayloadBytes(objectBits + count.size) > budget) {
            if ((piece.objects.empty() && piece.sensorRadiusDm < 0) || piece.segment == 8)
                throw cRuntimeError("CPM set exceeds supported budget");
            parts.push_back(piece);
            piece.objects.clear();
            piece.sensorRadiusDm = -1;
            ++piece.segment;
            overhead = encode(piece).size() - objectPayloadBytes(0);
            objectBits = 0;
            if (overhead + objectPayloadBytes(count.size) > budget)
                throw cRuntimeError("CPM object exceeds budget");
        }
        piece.objects.push_back(o);
        objectBits += count.size;
    }
    parts.push_back(piece);
    std::vector<Bytes> result;
    for (auto& part : parts) {
        part.segments = parts.size();
        result.push_back(encode(part));
    }
    return result;
}

bool ObservationHistory::filter(Report& report, int64_t nowMs)
{
    if (report.timeMs > nowMs || nowMs - report.timeMs >= 1000)
        return false;
    constexpr int64_t retentionMs = 60000;
    if (nowMs >= oldestMeasurementMs && nowMs - oldestMeasurementMs >= retentionMs) {
        oldestMeasurementMs = INT64_MAX;
        for (auto it = latest.begin(); it != latest.end(); ) {
            if (nowMs - it->second >= retentionMs)
                it = latest.erase(it);
            else {
                oldestMeasurementMs = std::min(oldestMeasurementMs, it->second);
                ++it;
            }
        }
    }
    auto stale = [&](const Object& o) {
        auto time = report.timeMs + o.deltaMs;
        if (o.deltaMs == -2048 || o.deltaMs == 2047 || time > nowMs || time < 0)
            return true;
        auto [it, inserted] = latest.try_emplace(std::make_pair(report.station, o.id), time);
        if (!inserted && it->second >= time)
            return true;
        it->second = time;
        oldestMeasurementMs = std::min(oldestMeasurementMs, time);
        return false;
    };
    report.objects.erase(std::remove_if(report.objects.begin(), report.objects.end(), stale), report.objects.end());
    return true;
}

void Track::observe(Object object, int64_t now, double certainty, bool detected)
{
    if (!last && current.quality < 0) {
        firstMs = now;
        confidence = certainty;
        success = detected;
    }
    else {
        confidence = (confidence + certainty) / 2;
        success = (success + detected) / 2;
    }
    current = object;
    sampleMs = now;
    current.quality = (int(15 * confidence) + int(15 * success) + std::min<int64_t>(15, (now - firstMs) / 100)) / 3;
}

static double turn(const Object& a, const Object& b)
{
    return std::abs(std::remainder(a.directionDecideg - b.directionDecideg, 3600.0));
}

bool Track::due(int64_t now, bool refreshGroup) const
{
    if (current.quality <= 3)
        return false;
    if (!last)
        return firstEvaluation || (isTypeA(current.kind) ? refreshGroup : now - firstMs >= 1000);
    if (isTypeA(current.kind))
        return refreshGroup;
    return now - sentMs >= 1000 || std::hypot(current.eastCm - last->eastCm, current.northCm - last->northCm) > 400 ||
           std::abs(current.speedCms - last->speedCms) > 50 || turn(current, *last) >= 40;
}

double Track::utility(int64_t now) const
{
    if (!last)
        return 5;
    return current.quality / 15.0 +
        std::min(1.0, std::hypot(current.eastCm - last->eastCm, current.northCm - last->northCm) / 800) +
        std::min(1.0, std::abs(current.speedCms - last->speedCms) / 100.0) +
        std::min(1.0, turn(current, *last) / 80) + std::clamp((now - sentMs - 100) / 900.0, 0.0, 1.0);
}

std::vector<Track *> selectTracks(std::map<std::string, Track>& tracks, int64_t now)
{
    bool group = std::any_of(tracks.begin(), tracks.end(), [now](const auto& entry) {
        const auto& t = entry.second;
        return isTypeA(t.current.kind) && now - (t.last ? t.sentMs : t.firstMs) >= 500;
    });
    std::vector<Track *> selected;
    for (auto& [name, t] : tracks) {
        if (t.due(now, group))
            selected.push_back(&t);
        t.firstEvaluation = false;
    }
    std::sort(selected.begin(), selected.end(), [now](auto a, auto b) {
        auto x = a->utility(now), y = b->utility(now);
        return x == y ? a->current.id < b->current.id : x > y;
    });
    return selected;
}

} // namespace inet::its::cpm
