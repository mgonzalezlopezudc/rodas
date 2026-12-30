// SPDX-License-Identifier: LGPL-3.0-or-later
package rodas.examples.automotive.tsn30;

import inet.networks.tsn.TsnLinearNetwork;
import inet.node.ethernet.EthernetLink;
import inet.node.tsn.TsnDevice;
import rodas.applications.automotive.policing.MulticastRegistration;

network RegistrationNetwork extends TsnLinearNetwork
{
    parameters:
        int ports = default(3);
        int registrations = default(0);
    submodules:
        listener[ports - 2]: TsnDevice;
        registration[registrations]: MulticastRegistration {
            bridge = "^.switch";
        }
    connections:
        for i = 0..ports - 3 {
            listener[i].ethg++ <--> EthernetLink <--> switch.ethg++;
        }
}
