// SPDX-License-Identifier: LGPL-3.0-or-later
package rodas.applications.automotive.timing;

import inet.linklayer.ieee8021as.Gptp;

// Generates periodic Announce packets in addition to the inherited Sync traffic.
module AnnouncingGptp extends Gptp
{
    parameters:
        double announceStart @unit(s) = default(10ms);
        double announceInterval @unit(s) = default(100ms);
        int announcePriority1 = default(100);
        int announceIdentity = default(1);
        @class(::rodas::AnnouncingGptp);
}
