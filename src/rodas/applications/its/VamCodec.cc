//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

#include "rodas/applications/its/VamCodec.h"

#include <algorithm>
#include <type_traits>

#include "rodas/applications/its/Uper.h"

namespace inet::its::vam {

namespace {

// Use a single traversal for reading and writing. In particular every presence
// bitmap precedes the fields of its own SEQUENCE, including DEFAULT fields.
class Codec
{
    UperReader *input = nullptr;
    UperWriter *output = nullptr;

    uint64_t bits(uint64_t value, int width)
    {
        if (input)
            return input->bits(width);
        output->bits(value, width);
        return value;
    }

    // X.691 length determinants for values outside an extensible size root.
    // A multiple of 16K is followed by another determinant, even for an empty tail.
    size_t fragment(size_t remaining, bool& more)
    {
        size_t first = remaining < 128 ? remaining :
                remaining < 16384 ? 128 + (remaining >> 8) : 192 + std::min<size_t>(4, remaining >> 14);
        first = bits(first, 8);
        more = first >= 192;
        if (more) {
            if (first < 193 || first > 196)
                throw cRuntimeError("Invalid VAM fragment length");
            return (first - 192) << 14;
        }
        if (first < 128)
            return first;
        const size_t length = ((first - 128) << 8) | bits(remaining & 255, 8);
        if (length < 128)
            throw cRuntimeError("Non-minimal VAM length");
        return length;
    }

  public:
    explicit Codec(UperReader& stream) : input(&stream) {}
    explicit Codec(UperWriter& stream) : output(&stream) {}

    bool flag(bool value) { return bits(value, 1); }
    void boolean(bool& value) { value = flag(value); }

    void root()
    {
        if (flag(false))
            throw cRuntimeError("Unknown VAM extension outside TS 103 300-3 V2.4.1");
    }

    template<typename T> void presence(std::optional<T>& field)
    {
        if (flag(field.has_value()) && input)
            field.emplace();
    }

    void integer(int64_t& value, int64_t minimum, int64_t maximum)
    {
        if (input)
            value = input->integer({minimum, maximum});
        else
            output->integer(value, {minimum, maximum});
    }

    void extendedEnum(int64_t& value, int64_t minimum, int64_t maximum)
    {
        root();
        integer(value, minimum, maximum);
    }

    // PathDeltaTime is the sole extensible INTEGER. Outside the root, use
    // the shortest signed two's-complement octet representation (X.691).
    void extendedInteger(int64_t& value, int64_t minimum, int64_t maximum)
    {
        if (!flag(value < minimum || value > maximum))
            return integer(value, minimum, maximum);
        auto count = [](int64_t n) {
            int length = 1;
            uint64_t magnitude = n < 0 ? ~static_cast<uint64_t>(n) : n;
            for (; magnitude >= 128; magnitude >>= 8)
                ++length;
            return length;
        };
        int length = bits(count(value), 8);
        if (length < 1 || length > 8)
            throw cRuntimeError("Invalid VAM path time length");
        if (input) {
            uint64_t raw = input->bits(8);
            if (raw & 128)
                raw |= ~uint64_t(255);
            for (int i = 1; i < length; ++i)
                raw = (raw << 8) | input->bits(8);
            value = static_cast<int64_t>(raw);
            if (length != count(value) || (value >= minimum && value <= maximum))
                throw cRuntimeError("Non-minimal VAM path time");
        }
        else
            for (int i = length - 1; i >= 0; --i)
                output->bits((static_cast<uint64_t>(value) >> (8 * i)) & 255, 8);
    }

    template<typename... Options> void choice(Options&... options)
    {
        int64_t selected = 0;
        if (output) {
            int index = 0;
            int count = 0;
            auto inspect = [&](bool present) {
                if (present) {
                    selected = index;
                    ++count;
                }
                ++index;
            };
            (inspect(options.has_value()), ...);
            if (count != 1)
                throw cRuntimeError("VAM CHOICE requires exactly one alternative");
        }
        integer(selected, 0, sizeof...(options) - 1);
        if (input) {
            int index = 0;
            ((index++ == selected ? (void)options.emplace() : (void)0), ...);
        }
    }

    template<typename T> void elements(std::vector<T>& values, size_t minimum, size_t maximum, bool extensible)
    {
        // Mandatory BIT STRING fields start with a correctly sized all-zero
        // value for construction. Replace it when reading the wire value.
        if (input)
            values.clear();
        const bool extended = extensible && flag(values.size() < minimum || values.size() > maximum);
        size_t offset = 0;
        bool more = false;
        do {
            int64_t length = values.size();
            if (extended)
                length = fragment(input ? 0 : values.size() - offset, more);
            else
                integer(length, minimum, maximum);
            // Grow only as elements are consumed, never reserve an untrusted count.
            for (int64_t i = 0; i < length; ++i, ++offset) {
                if constexpr (std::is_same_v<T, bool>) {
                    if (input)
                        values.push_back(input->flag());
                    else
                        output->flag(values[offset]);
                }
                else {
                    if (input)
                        values.emplace_back();
                    values[offset].transfer(*this);
                }
            }
        } while (more);
        if (extended && offset >= minimum && offset <= maximum)
            throw cRuntimeError("VAM extension length is in the root range");
    }
};

void validate(const VAM& message)
{
    if (message.header.protocolVersion != 3 || message.header.messageId != 16)
        throw cRuntimeError("Expected a VAM protocol version 3, message ID 16");
    const auto& parameters = message.vam.vamParameters;
    const auto type = parameters.basicContainer.stationType;
    if (type != 1 && type != 2 && type != 12 && type != 13)
        throw cRuntimeError("Invalid VAM station type");
    const auto& lane = parameters.vruHighFrequencyContainer.vruLanePosition;
    if (lane && lane->mapBased && lane->mapBased->laneId.has_value() == lane->mapBased->connectionId.has_value())
        throw cRuntimeError("VAM map position requires exactly one lane or connection ID");
    const auto& prediction = parameters.vruMotionPredictionContainer;
    if (prediction && prediction->pathPrediction)
        for (const auto& point : *prediction->pathPrediction)
            if (point.asymmetricAreaOffset && !point.symmetricAreaOffset)
                throw cRuntimeError("VAM asymmetric area offset requires a symmetric offset");
    if (parameters.vruClusterInformationContainer) {
        const auto& cluster = parameters.vruClusterInformationContainer->vruClusterInformation;
        if (!cluster.clusterId || !*cluster.clusterId || !cluster.clusterBoundingBoxShape)
            throw cRuntimeError("VAM cluster requires a nonzero ID and a bounding box");
        const auto& shape = *cluster.clusterBoundingBoxShape;
        if (shape.elliptical || shape.radial || shape.radialShapes)
            throw cRuntimeError("Invalid VAM cluster shape");
    }
}

} // namespace

std::vector<uint8_t> encode(VAM message)
{
    validate(message);
    UperWriter output;
    Codec codec(output);
    message.transfer(codec);
    return output.bytes();
}

VAM decode(const std::vector<uint8_t>& bytes)
{
    UperReader input(bytes);
    Codec codec(input);
    VAM message;
    message.transfer(codec);
    input.finish();
    validate(message);
    return message;
}

} // namespace inet::its::vam
