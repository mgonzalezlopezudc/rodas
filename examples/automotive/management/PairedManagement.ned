// SPDX-License-Identifier: LGPL-3.0-or-later
package rodas.examples.automotive.management;

module ManagementChannel extends ManagementNetwork
{
}

network PairedManagement
{
    submodules:
        left: ManagementChannel;
        right: ManagementChannel;
}
