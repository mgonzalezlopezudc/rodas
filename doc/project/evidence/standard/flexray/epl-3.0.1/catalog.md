# FlexRay Electrical Physical Layer Specification v3.0.1

Use these entries to follow a signal through the physical network.
On a passive bus the signal travels along a shared wire. An active star
listens to separate branches and decides which activity to forward. A
bus driver is the transceiver that connects a controller to a channel.
See the [standards profile](../../../protocol/flexray/standards.md) for
source editions and the scope of the digital model.

| Statement | Requirement | Source |
| --- | --- | --- |
| EPL10-TOPOLOGY | A channel can use a passive bus or active star. In a dual-channel cluster the topology and paths can differ by channel. | [§2.2, pp. 14–16](../../../../../../../rodas-standards/source/flexray/flexray-epl-3.0.1.pdf#page=14) |
| EPL10-DRIVER-WAKEUP | In low-power mode a bus driver still has power to detect a remote wakeup. It looks for consecutive active and idle phases that meet the timing limits. | [§§2.8 and 8.11, pp. 72–75](../../../../../../../rodas-standards/source/flexray/flexray-epl-3.0.1.pdf#page=72) |
| EPL10-STAR | An active star forwards from a selected enabled branch to other enabled branches. Contending activity within the setup interval affects reception. | [§§9.3.2, 9.3.5 and 9.6.7, pp. 84–97](../../../../../../../rodas-standards/source/flexray/flexray-epl-3.0.1.pdf#page=84) |
| EPL10-STAR-WAKEUP | A sleeping star can detect a wakeup pattern and enable forwarding while enough of the pattern remains to reach downstream drivers. | [§9.3.6, Figure 9-8 and Tables 9-4/9-5, pp. 90–91](../../../../../../../rodas-standards/source/flexray/flexray-epl-3.0.1.pdf#page=90) |
