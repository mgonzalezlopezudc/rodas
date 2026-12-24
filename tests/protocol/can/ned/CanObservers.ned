// SPDX-License-Identifier: LGPL-3.0-or-later
import rodas.physicallayer.wired.can.CanBus;
import rodas.physicallayer.wired.can.CanPhy;

// Each fixture compiles the corresponding observer from the shared headers.
simple CanObservedPhy extends CanPhy
{
    parameters:
        @class(::CanObservedPhy);
        @signal[observedDetectorActiveFlag](type=long);
        @signal[observedTxError](type=long);
        @signal[observedErrorType](type=long);
        @signal[observedDetectorErrorType](type=long);
}

simple CanObservedBus extends CanBus
{
    parameters:
        @class(::CanObservedBus);
        @signal[observedAckStart*](type=double);
        @signal[observedAckEnd*](type=double);
}

simple CanPhaseObserver extends CanBus
{
    parameters:
        @class(::CanPhaseObserver);
        @signal[firstDifference](type=long);
        @signal[scheduledDetector](type=long);
        @signal[frameStarter](type=long);
        @signal[driveRequest](type=long);
        @signal[continuingTransmitter](type=long);
        @signal[dominantInterval](type=double);
}
