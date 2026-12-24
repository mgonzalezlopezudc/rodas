// SPDX-License-Identifier: LGPL-3.0-or-later
package rodas.protocoltest;

import inet.protocoltest.ProtocolTester;

// Also match packets on application and bus signals named by the test.
simple RodasProtocolTester extends ProtocolTester
{
    parameters:
        @class(RodasProtocolTester);
}
