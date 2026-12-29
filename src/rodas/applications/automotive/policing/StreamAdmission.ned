// SPDX-License-Identifier: LGPL-3.0-or-later
package rodas.applications.automotive.policing;

import inet.queueing.filter.BackPressureBasedFilter;

import inet.queueing.filter.LabelFilter;

// Limits the MAC service data unit before checking the downstream gate.
simple StreamAdmission extends BackPressureBasedFilter
{
    parameters:
        int maximumSdu @unit(B) = default(1500B);
        @signal[admissionDrop](type=long); // 1 exceeds the SDU limit, 2 downstream back pressure
        @statistic[admissionDrop](record=vector);
        @class(::inet::automotive::StreamAdmission);
}

// In the two-colour experiment a rejected label identifies a meter rejection.
simple StreamLabelFilter extends LabelFilter
{
    parameters:
        @class(::inet::automotive::StreamLabelFilter);
        @signal[labelRejected](type=long);
        @statistic[labelRejected](record=vector);
}
