// SPDX-License-Identifier: LGPL-3.0-or-later
#pragma once

#include <string>
#include <string_view>
#include <omnetpp.h>

namespace inet {

// TS 38.331 V16.21.0 §§6.2.2, 6.3.1 and 6.3.5. Restricted unaligned PER
// reader for one frequency, one BWP and one UE-selected normal TX pool.
// Reject any field outside that profile before applying a new time map.
class Mode2Rrc
{
    std::string bits;
    size_t position = 0;

    static void require(bool valid)
    {
        if (!valid)
            throw omnetpp::cRuntimeError("Invalid or unsupported Mode 2 RRC UPER");
    }

    unsigned read(unsigned width)
    {
        require(position + width <= bits.size());
        unsigned value = 0;
        while (width--)
            value = (value << 1) | (bits[position++] - '0');
        return value;
    }

    void expect(unsigned width, unsigned value) { require(read(width) == value); }

    void finish()
    {
        const auto padding = bits.size() - position;
        require(padding < 8);
        expect(padding, 0);
    }

    void bwp()
    {
        // One non-extended SCS-SpecificCarrier at offset zero, 15 kHz, 20 RB.
        expect(3, 0);
        expect(1 + 12 + 3, 0);
        expect(9, 19);
        expect(22, 792000); // Profile's fixed Point A (NR-ARFCN)
        expect(2, 1); // valueN = 0
        expect(2, 0); // one BWP
        expect(3, 1); // no extension or generic parameters, pool config present
    }

    std::string resourcePool()
    {
        expect(1, 1); // SL-ResourcePool extension present
        expect(25, 0b0000100100000000000000000); // size and count
        expect(3, 0); // n10
        expect(5, 1); // two subchannels
        expect(8, 1); // one extension group, present
        const unsigned octets = read(8);
        expect(1, 1); // sl-TimeResource present in group
        const unsigned length = 10 + read(8);
        require(length <= 160 && octets == (9 + length + 7) / 8);
        require(position + length <= bits.size());
        auto bitmap = bits.substr(position, length);
        position += length;
        expect(8 * octets - 9 - length, 0);
        require(bitmap.find('1') != std::string::npos);
        return bitmap;
    }

  public:
    struct Pools {
        std::string normal;
        std::string receive;
        std::string exceptional;
    };

    explicit Mode2Rrc(const std::string& hex)
    {
        require(!hex.empty() && hex.size() % 2 == 0 && hex.size() <= 254);
        for (char c : hex) {
            const auto nibble = std::string_view("0123456789abcdefABCDEF").find(c);
            require(nibble != std::string_view::npos);
            const auto value = nibble > 15 ? nibble - 6 : nibble;
            for (int i = 3; i >= 0; --i)
                bits += (value >> i) & 1 ? '1' : '0';
        }
    }

    std::string segment(int& index, int& last)
    {
        index = read(6);
        last = read(1);
        const unsigned length = read(8); // short OCTET STRING determinant
        require(length > 0 && length < 128);
        std::string payload;
        for (unsigned i = 0; i < 2 * length; ++i)
            payload += "0123456789abcdef"[read(4)];
        finish();
        return payload;
    }

    Pools common()
    {
        expect(2, 0); // SIB12-IEs, no extensions
        expect(12, 1 << 11); // only sl-FreqInfoList
        expect(3, 0); // one frequency
        expect(7, 0b0001000); // only sl-BWP-List
        bwp();
        Pools result;
        const bool rx = read(1);
        expect(1, 1); // selected normal required
        const bool exceptional = read(1);
        if (rx) {
            expect(4, 0); // one receive pool
            result.receive = resourcePool();
        }
        expect(3, 0); // one selected normal pool
        expect(5, 0b10000); // explicit pool, ID 1
        result.normal = resourcePool();
        if (exceptional) {
            expect(5, 0b10001); // explicit pool, ID 2
            result.exceptional = resourcePool();
        }
        finish();
        return result;
    }

    std::string dedicated(bool& ueSelected)
    {
        read(2); // RRC transaction identifier
        expect(1, 0); // rrcReconfiguration
        // Follow nonCriticalExtension through v1530, v1540, v1560 to v1610.
        for (auto width : {5, 8, 2, 4})
            expect(width, 1);
        expect(13, 0b1000); // only sl-ConfigDedicatedNR
        if (!read(1)) {
            finish();
            ueSelected = false;
            return {}; // release
        }
        expect(7, 0b0100000); // SL-PHY-MAC-RLC-Config only
        expect(1, 0); // no scheduled configuration
        const bool updateSelection = read(1);
        expect(9, 1 << 7); // frequency add/modify
        if (updateSelection) {
            expect(1, 1); // sl-UE-SelectedConfig setup
            expect(7, 0); // no extensions or optional parameters
            ueSelected = true;
        }
        expect(3, 0);
        expect(7, 0b1000100); // Point A and BWP add/modify
        expect(3, 0); // frequency ID 1
        bwp();
        expect(3, 1); // BWP-Id
        expect(4, 0b0100); // selected normal
        expect(2, 1); // add/modify only
        expect(3, 0); // one pool
        expect(5, 0b10000); // explicit pool, ID 1
        auto result = resourcePool();
        finish();
        return result;
    }
};

} // namespace inet
