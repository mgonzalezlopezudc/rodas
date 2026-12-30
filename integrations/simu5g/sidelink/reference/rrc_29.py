# SPDX-License-Identifier: LGPL-3.0-or-later
"""Independently encode the bounded start-RB pool configurations with pycrate."""
from pycrate_asn1dir.RRCNR import NR_RRC_Definitions

pool = NR_RRC_Definitions.SL_ResourcePool_r16
for start in (0, 1, 100, 265):
    for count in (1, 2, 3):
        value = {"sl-SubchannelSize-r16": "n10", "sl-NumSubchannel-r16": count,
                 "sl-StartRB-Subchannel-r16": start}
        pool.set_val(value)
        encoded = pool.to_uper()
        pool.from_uper(encoded)
        assert pool.get_val() == value
        print(start, count, encoded.hex())
