// SPDX-License-Identifier: LGPL-3.0-or-later
package rodas.physicallayer.wired.ethernet;

import inet.physicallayer.wired.ethernet.EthernetPlca;

// IEEE 802.3cg-2019 Figures 148–3 and 148–4. Participants validate
// tentative synchronization and wait for fresh carrier at opportunity 255.
// The INET coordinator and data state machine are unchanged.
simple ResyncPlca extends EthernetPlca
{
    parameters:
        @class(::inet::physicallayer::ResyncPlca);
}
