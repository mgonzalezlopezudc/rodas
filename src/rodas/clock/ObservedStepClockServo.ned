// SPDX-License-Identifier: LGPL-3.0-or-later
package rodas.clock;

import inet.clock.servo.StepClockServo;

// Observe completed gPTP updates and expose a receipt timeout on the
// simulation timeline. The clock keeps its previous compensation until
// the next update. No change of grandmaster is attempted.
module ObservedStepClockServo extends StepClockServo
{
    parameters:
        @class(ObservedStepClockServo);
        double expectedInterval @unit(s) = default(125ms);
        int syncReceiptTimeout = default(3); // IEEE 802.1AS-2020, 10.7.3.1
        @signal[syncOffset](type=simtime_t);
        @signal[syncLost](type=long);
        @signal[syncRestored](type=long);
        @statistic[syncOffset](title="offset before correction"; unit=s; record=vector);
        @statistic[syncLost](record=count,vector);
        @statistic[syncRestored](record=count,vector);
}
