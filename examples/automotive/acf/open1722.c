// SPDX-License-Identifier: LGPL-3.0-or-later
// Independent wire examples and canonicalization of captured AVTPDUs.
// Compile against COVESA Open1722 v0.9.8. No RODAS headers or libraries.
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <avtp/acf/Tscf.h>
#include <avtp/acf/Can.h>

static void header(uint8_t *bytes, uint64_t stream, uint8_t sequence, uint32_t presentation)
{
    Avtp_Tscf_t *pdu = (Avtp_Tscf_t *)bytes;
    Avtp_Tscf_InitV0(pdu);
    Avtp_Tscf_SetTv_V0(pdu, true);
    Avtp_Tscf_SetStreamId_V0(pdu, stream);
    Avtp_Tscf_SetSequenceNum_V0(pdu, sequence);
    Avtp_Tscf_SetAvtpTimestamp_V0(pdu, presentation);
}

static size_t append(uint8_t *bytes, uint32_t id, bool extended, bool fd, bool brs, bool esi,
                     uint8_t bus, uint64_t timestamp, uint8_t *data, size_t length)
{
    Avtp_Can_t *record = (Avtp_Can_t *)bytes;
    Avtp_Can_CreateAcfMessage(record, id, data, length, fd);
    Avtp_Can_SetEff(record, extended);
    Avtp_Can_SetBrs(record, brs);
    Avtp_Can_SetEsi(record, esi);
    Avtp_Can_SetCanBusId(record, bus);
    Avtp_Can_SetMtv(record, true);
    Avtp_Can_SetMessageTimestamp(record, timestamp);
    return Avtp_AcfCommon_GetAcfMsgLengthInBytes((Avtp_AcfCommon_t *)record);
}

static void output(uint8_t *bytes, size_t size)
{
    Avtp_Tscf_SetStreamDataLength_V0((Avtp_Tscf_t *)bytes, size - AVTP_TSCF_HEADER_LEN_V0);
    for (size_t i = 0; i < size; i++)
        printf("%02x", bytes[i]);
    puts("");
}

int main(int argc, char **argv)
{
    uint8_t bytes[1500] = {0};
    if (argc == 1) {
        uint8_t data[] = {0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11};
        header(bytes, 0x0102030405060708ULL, 255, 0xfedcba98);
        size_t n = AVTP_TSCF_HEADER_LEN_V0;
        n += append(bytes + n, 0x123, false, false, false, false, 1, 0x0102030405060708ULL, data, 3);
        output(bytes, n);
        n += append(bytes + n, 0x1234567, true, true, true, true, 31, 123456789, data, sizeof(data));
        output(bytes, n);
        return 0;
    }
    // One binary TSCF payload on stdin, excluding Ethernet padding and FCS.
    if (argc != 2 || strcmp(argv[1], "--read") != 0)
        return 2;
    uint8_t input[1501] = {0};
    size_t n = fread(input, 1, sizeof(input), stdin);
    const Avtp_Tscf_t *pdu = (const Avtp_Tscf_t *)input;
    if (n < AVTP_TSCF_HEADER_LEN_V0 || n > sizeof(bytes) || input[0] != 5 || input[1] != 0x81 ||
            !Avtp_Tscf_IsValid(pdu, n) || (size_t)Avtp_Tscf_GetStreamDataLength_V0(pdu) + AVTP_TSCF_HEADER_LEN_V0 != n)
        return 1;
    header(bytes, Avtp_Tscf_GetStreamId_V0(pdu), Avtp_Tscf_GetSequenceNum_V0(pdu), Avtp_Tscf_GetAvtpTimestamp_V0(pdu));
    for (size_t pos = AVTP_TSCF_HEADER_LEN_V0; pos < n; ) {
        const Avtp_Can_t *record = (const Avtp_Can_t *)(input + pos);
        if (!Avtp_Can_IsValid(record, n - pos))
            return 1;
        size_t length = Avtp_Can_GetPayloadLength(record);
        uint8_t data[64];
        if (length > sizeof(data))
            return 1;
        memcpy(data, Avtp_Can_GetPayload(record), length);
        pos += append(bytes + pos, Avtp_Can_GetCanIdentifier(record), Avtp_Can_IsEff(record), Avtp_Can_IsFdf(record),
                      Avtp_Can_IsBrs(record), Avtp_Can_IsEsi(record), Avtp_Can_GetCanBusId(record),
                      Avtp_Can_GetMessageTimestamp(record), data, length);
    }
    output(bytes, n);
    return 0;
}
