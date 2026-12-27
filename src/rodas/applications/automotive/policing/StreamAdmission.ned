// SPDX-License-Identifier: LGPL-3.0-or-later
package rodas.applications.automotive.policing;

import inet.queueing.filter.BackPressureBasedFilter;

// Limits the MAC service data unit before checking the downstream gate.
simple StreamAdmission extends BackPressureBasedFilter
{
    parameters:
        int maximumSdu @unit(B) = default(1500B);
        @class(::inet::automotive::StreamAdmission);
}
