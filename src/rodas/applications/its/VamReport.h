//
// SPDX-License-Identifier: LGPL-3.0-or-later
//

#ifndef __RODAS_VAMREPORT_H
#define __RODAS_VAMREPORT_H

#include "rodas/applications/its/VamCodec.h"

namespace inet {

// Synchronous reportReceived details. Units and unavailable codes are those
// of the VAM ASN.1 module. Copy any fields needed after the signal returns.
struct VamReport : public cObject
{
    its::vam::VAM message;
    simtime_t generated;
};

} // namespace inet

#endif
