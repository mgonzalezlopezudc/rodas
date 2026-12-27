// SPDX-License-Identifier: LGPL-3.0-or-later
#include "rodas/applications/automotive/vehicle/BrakeSecurity.h"

#include <omnetpp.h>
#include "inet/common/SimpleModule.h"
#include "inet/common/packet/Packet.h"

#if __has_include(<openssl/evp.h>) && __has_include(<dlfcn.h>)
#include <dlfcn.h>
#include <openssl/evp.h>
#endif

namespace inet::automotive {

#if defined(OPENSSL_VERSION_MAJOR) && OPENSSL_VERSION_MAJOR >= 3
// Only the opt-in simulation requires libcrypto. Resolve both functions
// from the same library, without linking ordinary builds to OpenSSL.
struct Crypto
{
    void *library = dlopen("libcrypto.so.3", RTLD_NOW | RTLD_LOCAL);
    decltype(&EVP_Q_mac) mac = library ? reinterpret_cast<decltype(mac)>(dlsym(library, "EVP_Q_mac")) : nullptr;
    decltype(&CRYPTO_memcmp) compare = library ? reinterpret_cast<decltype(compare)>(dlsym(library, "CRYPTO_memcmp")) : nullptr;
    ~Crypto() { if (library) dlclose(library); }
};

static Crypto& crypto()
{
    static Crypto instance;
    if (!instance.mac || !instance.compare)
        throw cRuntimeError("Brake authentication requires OpenSSL 3 libcrypto.so.3");
    return instance;
}
#endif

BrakeSecurity::Bytes BrakeSecurity::calculate(const Bytes& data, uint32_t counter)
{
#if defined(OPENSSL_VERSION_MAJOR) && OPENSSL_VERSION_MAJOR >= 3
    // Public synthetic key and SecOC Data ID 0x3210 for this experiment.
    static constexpr uint8_t key[] = {0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15};
    Bytes input{0x32, 0x10};
    input.insert(input.end(), data.begin(), data.end());
    for (int shift = 24; shift >= 0; shift -= 8)
        input.push_back(counter >> shift);
    Bytes tag(16);
    size_t produced = 0;
    if (!crypto().mac(nullptr, "CMAC", nullptr, "AES-128-CBC", nullptr, key, sizeof(key),
                      input.data(), input.size(), tag.data(), tag.size(), &produced) || produced != tag.size())
        throw cRuntimeError("Cannot calculate brake AES-CMAC");
    tag.resize(3);
    return tag;
#else
    throw cRuntimeError("Build with OpenSSL 3 headers and dynamic loading for brake authentication");
#endif
}

void BrakeSecurity::protect(Bytes& data)
{
    if (freshness == UINT32_MAX)
        throw cRuntimeError("Brake freshness exhausted");
    auto tag = calculate(data, ++freshness);
    data.push_back(freshness);
    data.insert(data.end(), tag.begin(), tag.end());
}

BrakeSecurity::Result BrakeSecurity::verify(Bytes& data, size_t authenticSize)
{
    if (data.size() != authenticSize + 4)
        return BAD_LENGTH;
    uint8_t step = data[authenticSize] - uint8_t(freshness);
    if (!step || step > 8 || freshness > UINT32_MAX - step)
        return STALE;
    Bytes authentic(data.begin(), data.begin() + authenticSize);
    auto tag = calculate(authentic, freshness + step);
#if defined(OPENSSL_VERSION_MAJOR) && OPENSSL_VERSION_MAJOR >= 3
    if (crypto().compare(tag.data(), data.data() + authenticSize + 1, tag.size()) != 0)
        return BAD_TAG;
#else
    return BAD_TAG;
#endif
    freshness += step;
    data.swap(authentic);
    return ACCEPTED;
}

// Return a completed ECU job to the endpoint that submitted it. Job bytes
// and their generation time remain immutable throughout queueing.
class BrakeJobReturn : public SimpleModule
{
  protected:
    void handleMessage(cMessage *msg) override
    {
        auto endpoint = getSimulation()->getModule(msg->par("endpoint").longValue());
        if (endpoint)
            sendDirect(msg, endpoint, "completedJob");
        else
            delete msg;
    }
};

Define_Module(BrakeJobReturn);

} // namespace inet::automotive
