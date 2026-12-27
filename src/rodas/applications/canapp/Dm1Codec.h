// SPDX-License-Identifier: LGPL-3.0-or-later
#ifndef __RODAS_DM1CODEC_H
#define __RODAS_DM1CODEC_H
#include <cstdint>
#include <sstream>
#include <string>
#include <vector>
#include <omnetpp.h>
namespace inet { namespace can {
using omnetpp::cRuntimeError;
// Version-4 SPN encoding; lamp bytes are deliberately fixed for this example.
inline std::vector<uint8_t> encodeDm1(const std::string& codes)
    {
        std::vector<uint8_t> bytes = {0x00, 0xff}; // illustrative lamp status and flash fields
        std::istringstream input(codes);
        std::string token;
        while (std::getline(input, token, ',')) {
            unsigned spn, fmi, count;
            char first, second, extra;
            std::istringstream fields(token);
            if (!(fields >> spn >> first >> fmi >> second >> count) || first != ':' || second != ':' ||
                (fields >> extra) || spn > 0x7ffff || fmi > 31 || count > 127)
                throw cRuntimeError("DM1 codes must be SPN:FMI:occurrence values");
            bytes.push_back(spn & 0xff); bytes.push_back((spn >> 8) & 0xff);
            bytes.push_back(((spn >> 16) << 5) | fmi); bytes.push_back(count);
        }
        return bytes;
    }

}}
#endif
