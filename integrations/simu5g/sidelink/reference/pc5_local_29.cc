// SPDX-License-Identifier: LGPL-3.0-or-later
// Query the local simulator-header representation with the native probe's inputs.
#include "../../src/rodas/cellular/Pc5Sci.h"
#include <cstdio>
using namespace inet;
template<class T> void dump(T bytes) { for (auto b : bytes) std::printf("%02x", b); std::puts(""); }
int main() {
    for (unsigned channels : {1u, 2u}) for (unsigned priority : {1u, 3u, 8u}) {
        Pc5Sci1 a{uint8_t(priority), uint8_t(priority == 8 ? 28 : 5), 0,
                  uint16_t(priority == 1 ? 0 : 100), uint16_t(channels), uint8_t(channels - 1), 1, 2};
        dump(a.encode());
    }
    for (unsigned feedback : {0u, 1u}) {
        Pc5Sci2 b{0, 1, 0, 0, uint16_t(feedback ? 2 : 65535), uint8_t(feedback), uint8_t(feedback ? 2 : 0), 0};
        dump(b.encode());
    }
}
