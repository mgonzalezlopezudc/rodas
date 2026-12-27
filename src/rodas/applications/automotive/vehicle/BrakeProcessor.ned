// SPDX-License-Identifier: LGPL-3.0-or-later
package rodas.applications.automotive.vehicle;

import inet.common.SimpleModule;
import rodas.applications.automotive.gateway.AutomotiveEcu;

simple BrakeJobReturn extends SimpleModule
{
    parameters:
        @class(::inet::automotive::BrakeJobReturn);
    gates:
        input in;
}

module BrakeProcessor
{
    gates:
        input in @directIn;
    submodules:
        cpu: AutomotiveEcu;
        completion: BrakeJobReturn;
    connections:
        in --> cpu.in;
        cpu.out --> completion.in;
}
