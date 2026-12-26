//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

#ifndef __RODAS_VAMCODEC_H
#define __RODAS_VAMCODEC_H

#include "inet/common/INETDefs.h"
#include "rodas/applications/its/VamTypes.h"

namespace inet::its::vam {

// ETSI TS 103 300-3 V2.4.1 clauses 7.2, 7.4 and Annex A. The generated
// types use ASN.1 field names, integer units and MSB-first BIT STRINGs.
// Set exactly one alternative of each CHOICE. No security envelope or BTP header.
INET_API std::vector<uint8_t> encode(VAM message);
INET_API VAM decode(const std::vector<uint8_t>& bytes);

} // namespace inet::its::vam

#endif
