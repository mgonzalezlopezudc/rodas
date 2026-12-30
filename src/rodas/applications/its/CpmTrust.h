// SPDX-License-Identifier: LGPL-3.0-or-later
#pragma once

#include <algorithm>
#include <cstdint>
#include <fstream>
#include <set>
#include <stdexcept>
#include <string>
#include <vector>
#if defined(__unix__) || defined(__APPLE__)
#include <dlfcn.h>
#endif

namespace inet::its::cpm {

// RODAS simulation envelope. See examples/automotive/intersection/trust.md.
// Load the optional dependency only for stations using the signed profile.
class CpmTrust
{
    using Bytes = std::vector<uint8_t>;
    using Sign = int (*)(unsigned char *, unsigned long long *, const unsigned char *, unsigned long long, const unsigned char *);
    using Verify = int (*)(const unsigned char *, const unsigned char *, unsigned long long, const unsigned char *);

    struct Sodium {
        Sign sign = nullptr;
        Verify verify = nullptr;

        Sodium()
        {
#if defined(__unix__) || defined(__APPLE__)
            // Keep the handle alive for the shared function pointers.
            for (auto name : {"libsodium.so", "libsodium.so.26", "libsodium.so.23", "libsodium.dylib"}) {
                if (auto handle = dlopen(name, RTLD_NOW | RTLD_LOCAL)) {
                    auto init = reinterpret_cast<int (*)()>(dlsym(handle, "sodium_init"));
                    sign = reinterpret_cast<Sign>(dlsym(handle, "crypto_sign_ed25519_detached"));
                    verify = reinterpret_cast<Verify>(dlsym(handle, "crypto_sign_ed25519_verify_detached"));
                    if (init && sign && verify && init() >= 0)
                        return;
                    dlclose(handle);
                }
            }
#endif
            throw std::runtime_error("Signed CPM experiment requires libsodium on a POSIX host");
        }
    };

    static const Sodium& sodium()
    {
        static const Sodium library;
        return library;
    }

    static constexpr size_t bodySize = 56, signatureSize = 64;
    static constexpr size_t certificateSize = bodySize + signatureSize;
    Bytes root, credential, revokedKey;
    std::set<Bytes> revokedSubjects;
    std::string domain;
    uint8_t messageId;

    static Bytes readHex(const std::string& path, size_t size)
    {
        std::ifstream input(path);
        std::string data, extra;
        if (!(input >> data) || data.size() != 2 * size || input >> extra ||
            data.find_first_not_of("0123456789abcdefABCDEF") != std::string::npos)
            throw std::runtime_error("Missing or invalid CPM trust fixture " + path);
        Bytes result(size);
        for (size_t i = 0; i < size; i++)
            result[i] = std::stoul(data.substr(2 * i, 2), nullptr, 16);
        return result;
    }

    static uint64_t readUnsigned(const uint8_t *p, size_t count)
    {
        uint64_t value = 0;
        for (size_t i = 0; i < count; i++)
            value = (value << 8) | p[i];
        return value;
    }

  public:
    static constexpr size_t overhead = certificateSize + signatureSize;

    explicit CpmTrust(const std::string& rootFile, const std::string& credentialFile = "", bool ivim = false)
        : root(readHex(rootFile, 32)), domain(ivim ? "RIV1" : "RCP1"), messageId(ivim ? 6 : 14)
    {
        sodium();
        if (!credentialFile.empty())
            credential = readHex(credentialFile, certificateSize + 64);
    }

    void configureRevokedKey(const std::string& path) { revokedKey = readHex(path, 32); }

    // Simulation-only, additive revocation. A later notice cannot undo an
    // earlier one, even if notices arrive out of order or more than once.
    enum class Notice { INVALID, ADDED, DUPLICATE };
    Notice receiveRevocation(const Bytes& wire)
    {
        constexpr size_t signedSize = 4 + 32;
        if (domain != "RIV1" || wire.size() != signedSize + signatureSize ||
            !std::equal(wire.begin(), wire.begin() + 4, "RVR1") ||
            sodium().verify(wire.data() + signedSize, wire.data(), signedSize, root.data()) != 0)
            return Notice::INVALID;
        return revokedSubjects.emplace(wire.begin() + 4, wire.begin() + signedSize).second ?
            Notice::ADDED : Notice::DUPLICATE;
    }

    // Only inspect the subject key of a successfully verified envelope.
    bool isRevoked(const Bytes& wire, bool localActive) const
    {
        if (wire.size() < overhead)
            return false;
        return (localActive && !revokedKey.empty() && std::equal(revokedKey.begin(), revokedKey.end(), wire.begin() + 24)) ||
               (!revokedSubjects.empty() && revokedSubjects.count(Bytes(wire.begin() + 24, wire.begin() + 56)));
    }

    Bytes sign(const Bytes& cpm) const
    {
        if (credential.empty())
            throw std::runtime_error("Missing CPM signing credential");
        Bytes wire(credential.begin(), credential.begin() + certificateSize);
        wire.insert(wire.end(), cpm.begin(), cpm.end());
        auto length = wire.size();
        wire.resize(length + signatureSize);
        if (sodium().sign(wire.data() + length, nullptr, wire.data(), length, credential.data() + certificateSize) != 0)
            throw std::runtime_error("CPM signing failed");
        return wire;
    }

    bool verify(const Bytes& wire, int64_t nowMs, Bytes& cpm) const
    {
        if (wire.size() < overhead + 6 || nowMs < 0)
            return false;
        const auto *cert = wire.data();
        const auto *payload = cert + certificateSize;
        const auto length = wire.size() - signatureSize;
        if (!std::equal(cert, cert + 4, domain.begin()) ||
            sodium().verify(cert + bodySize, cert, bodySize, root.data()) != 0 ||
            uint64_t(nowMs) < readUnsigned(cert + 8, 8) || uint64_t(nowMs) >= readUnsigned(cert + 16, 8) ||
            sodium().verify(cert + length, cert, length, cert + 24) != 0)
            return false;
        // The aligned ITS PDU header contains version, profile message ID and station ID.
        if (payload[0] != 2 || payload[1] != messageId || !std::equal(cert + 4, cert + 8, payload + 2))
            return false;
        cpm = Bytes(payload, cert + length);
        return true;
    }
};

} // namespace inet::its::cpm
