// SPDX-License-Identifier: LGPL-3.0-or-later
package rodas.applications.automotive.policing;

// Script a listener registration on one bridge port without modeling MMRP.
simple MulticastRegistration
{
    parameters:
        @class(::inet::automotive::MulticastRegistration);
        string bridge;
        string port;
        string group;
        int vid = default(0);
        double joinAt @unit(s);
}
