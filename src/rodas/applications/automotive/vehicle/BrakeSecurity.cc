// SPDX-License-Identifier: LGPL-3.0-or-later
#include "rodas/applications/automotive/vehicle/BrakeSecurity.h"

#include <omnetpp.h>
#include <charconv>
#include <filesystem>
#include <fstream>
#include <cstdio>
#include <limits>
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

void BrakeSecurity::configureUpdate(cModule& endpoint)
{
    auto reservation = endpoint.par("freshnessReservationSize").intValue();
    if (reservation < 0 || reservation > 8)
        throw cRuntimeError("Freshness reservation must be 0..8");
    reservationSize = reservation;
    reservedThrough = freshness;
    reservationFile = endpoint.par("freshnessReservationFile").stdstringValue();
    verifiedFile = endpoint.par("verifiedFreshnessFile").stdstringValue();
    if (!reservationFile.empty() && !reservationSize)
        throw cRuntimeError("A reservation file requires a nonzero reservation size");
    if (!reservationFile.empty() && reservationFile == verifiedFile)
        throw cRuntimeError("Reservation and verified freshness files must differ");
    for (const auto& path : {reservationFile, verifiedFile}) {
        if (path.empty()) continue;
        std::error_code error;
        bool exists = std::filesystem::exists(path, error);
        if (error) throw cRuntimeError("Cannot inspect freshness reservation file");
        if (exists) {
            std::ifstream input(path);
            std::string token;
            if (!(input >> token))
                throw cRuntimeError("Invalid freshness reservation file");
            uint32_t value;
            const auto end = token.data() + token.size();
            const auto parsed = std::from_chars(token.data(), end, value);
            input >> std::ws;
            if (parsed.ec != std::errc{} || parsed.ptr != end || !input.eof() || input.bad())
                throw cRuntimeError("Invalid freshness reservation file");
            freshness = std::max(freshness, value);
            reservedThrough = freshness;
        }
    }
    updateAt = endpoint.par("trustedUpdateAt");
    auto value = endpoint.par("trustedFreshness").intValue();
    if (value < 0 || uint64_t(value) > UINT32_MAX)
        throw cRuntimeError("Trusted brake freshness must be in the range 0..4294967295");
    checkpoint = value;
    rotate = endpoint.par("rotateKey");
    if (updateAt < SIMTIME_ZERO && (rotate || checkpoint))
        throw cRuntimeError("A trusted update requires a nonnegative trustedUpdateAt");
    if (endpoint.hasPar("managerCheckpoint")) {
        const auto token = endpoint.par("managerCheckpoint").stdstringValue();
        if (!token.empty()) {
            if (updateAt >= SIMTIME_ZERO || !reservationFile.empty() || token.size() != 40 ||
                token.find_first_not_of("0123456789abcdefABCDEF") != std::string::npos)
                throw cRuntimeError("Invalid manager checkpoint configuration");
#if defined(OPENSSL_VERSION_MAJOR) && OPENSSL_VERSION_MAJOR >= 3
            // A distinct public simulation key binds this update to the brake Data ID.
            static constexpr uint8_t managerKey[] = {32,33,34,35,36,37,38,39,40,41,42,43,44,45,46,47};
            Bytes message{0x32, 0x10};
            for (size_t i = 0; i < token.size(); i += 2)
                message.push_back(std::stoul(token.substr(i, 2), nullptr, 16));
            uint8_t tag[16];
            size_t size = 0;
            if (!crypto().mac(nullptr, "CMAC", nullptr, "AES-128-CBC", nullptr, managerKey, sizeof(managerKey),
                              message.data(), 6, tag, sizeof(tag), &size) || size != sizeof(tag) ||
                crypto().compare(tag, message.data() + 6, sizeof(tag)))
                throw cRuntimeError("Unauthenticated manager checkpoint");
            uint32_t counter = 0;
            for (int i = 2; i < 6; ++i)
                counter = (counter << 8) | message[i];
            if (counter <= freshness)
                throw cRuntimeError("Stale manager checkpoint");
            saveCounter(verifiedFile, counter);
            freshness = counter;
#else
            throw cRuntimeError("Manager checkpoint requires OpenSSL 3");
#endif
        }
    }
}

BrakeSecurity::Result BrakeSecurity::synchronize(const Bytes& record)
{
    if (record.size() != 20) return BAD_LENGTH;
#if defined(OPENSSL_VERSION_MAJOR) && OPENSSL_VERSION_MAJOR >= 3
    static constexpr uint8_t managerKey[] = {32,33,34,35,36,37,38,39,40,41,42,43,44,45,46,47};
    Bytes message{0x32, 0x10};
    message.insert(message.end(), record.begin(), record.begin() + 4);
    uint8_t tag[16]; size_t size = 0;
    if (!crypto().mac(nullptr, "CMAC", nullptr, "AES-128-CBC", nullptr, managerKey, sizeof(managerKey),
                      message.data(), message.size(), tag, sizeof(tag), &size) || size != sizeof(tag))
        throw cRuntimeError("Cannot calculate manager AES-CMAC");
    if (crypto().compare(tag, record.data() + 4, sizeof(tag))) return BAD_TAG;
    uint32_t counter = 0;
    for (int i = 0; i < 4; ++i) counter = (counter << 8) | record[i];
    if (counter <= freshness) return STALE;
    saveCounter(verifiedFile, counter);
    freshness = counter;
    return ACCEPTED;
#else
    throw cRuntimeError("Manager checkpoint requires OpenSSL 3");
#endif
}

void BrakeSecurity::applyTrustedUpdate()
{
    if (updateAt >= SIMTIME_ZERO && simTime() >= updateAt) {
        // Even a delayed manager update must never roll a counter back.
        freshness = std::max(freshness, checkpoint);
        secondKey = rotate;
        updateAt = -1;
    }
}

BrakeSecurity::Bytes BrakeSecurity::calculate(const Bytes& data, uint32_t counter) const
{
#if defined(OPENSSL_VERSION_MAJOR) && OPENSSL_VERSION_MAJOR >= 3
    // Public synthetic key and SecOC Data ID 0x3210 for this experiment.
    static constexpr uint8_t key[] = {0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15};
    static constexpr uint8_t replacement[] = {16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31};
    Bytes input{0x32, 0x10};
    input.insert(input.end(), data.begin(), data.end());
    for (int shift = 24; shift >= 0; shift -= 8)
        input.push_back(counter >> shift);
    Bytes tag(16);
    size_t produced = 0;
    if (!crypto().mac(nullptr, "CMAC", nullptr, "AES-128-CBC", nullptr, secondKey ? replacement : key, sizeof(key),
                      input.data(), input.size(), tag.data(), tag.size(), &produced) || produced != tag.size())
        throw cRuntimeError("Cannot calculate brake AES-CMAC");
    tag.resize(3);
    return tag;
#else
    throw cRuntimeError("Build with OpenSSL 3 headers and dynamic loading for brake authentication");
#endif
}

void BrakeSecurity::recoverAfterCrash()
{
    if (reservationSize) freshness = std::max(freshness, reservedThrough);
}

void BrakeSecurity::saveCounter(const std::string& path, uint32_t value)
{
    if (path.empty()) return;
    // This model assumes one writer. Rename prevents a partial decimal value
    // from replacing the previous fence, but does not model power-loss durability.
    std::string temporary = path + ".tmp";
    {
        std::ofstream output(temporary, std::ios::trunc);
        if (!(output << value << "\n") || !output.flush())
            throw cRuntimeError("Cannot write freshness reservation");
        output.close();
        if (!output) throw cRuntimeError("Cannot close freshness reservation");
    }
    if (std::rename(temporary.c_str(), path.c_str()) != 0)
        throw cRuntimeError("Cannot replace freshness reservation");
}

void BrakeSecurity::protect(Bytes& data)
{
    applyTrustedUpdate();
    if (freshness == UINT32_MAX)
        throw cRuntimeError("Brake freshness exhausted");
    if (reservationSize && freshness >= reservedThrough) {
        // Reserve before use: after a crash, never reuse a possibly sent value.
        auto nextFence = freshness + std::min(reservationSize, UINT32_MAX - freshness);
        saveCounter(reservationFile, nextFence);
        reservedThrough = nextFence;
    }
    auto tag = calculate(data, freshness + 1);
    ++freshness;
    data.push_back(freshness);
    data.insert(data.end(), tag.begin(), tag.end());
}

BrakeSecurity::Result BrakeSecurity::verify(Bytes& data, size_t authenticSize)
{
    applyTrustedUpdate();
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
    saveCounter(verifiedFile, freshness + step);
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
