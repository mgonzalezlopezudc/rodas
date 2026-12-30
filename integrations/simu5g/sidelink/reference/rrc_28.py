# SPDX-License-Identifier: LGPL-3.0-or-later
"""Query pycrate's NR RRC ASN.1 codec for the selected Release 16 pool fields."""
from pycrate_asn1dir.RRCNR import NR_RRC_Definitions

pool = NR_RRC_Definitions.SL_ResourcePool_r16
for count in (1, 2, 3):
    value = {'sl-SubchannelSize-r16': 'n10', 'sl-NumSubchannel-r16': count}
    pool.set_val(value)
    encoded = pool.to_uper()
    pool.from_uper(encoded)
    if pool.get_val() != value:
        raise ValueError('UPER round trip differs')
    print(count, encoded.hex())
