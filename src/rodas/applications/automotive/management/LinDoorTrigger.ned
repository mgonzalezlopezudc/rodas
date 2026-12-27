// SPDX-License-Identifier: LGPL-3.0-or-later
package rodas.applications.automotive.management;
simple LinDoorTrigger
{
    parameters:
        @class(::inet::can::LinDoorTrigger);
        string busModule;
        string bodyModule;
        string udpModule = default("");
        double after @unit(s) = default(0s);
        @signal[doorRequest](type=long);
        @statistic[doorRequest](record=count,vector);
}
