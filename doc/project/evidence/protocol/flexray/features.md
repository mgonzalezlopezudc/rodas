# FlexRay features

Start with the behavior in the middle column. For example, to find what
happens when a value changes while its frame is being assembled, follow
`FLEXRAY-F-STATIC` to `PS10-BUFFER`. The identifiers in the last column
refer to the [protocol](../../standard/flexray/protocol-3.0.1/catalog.md) and
[electrical layer](../../standard/flexray/epl-3.0.1/catalog.md) catalogs. Use
the feature identifier to find the corresponding [observation](checks.md).

| Feature | Behavior | Statements |
| --- | --- | --- |
| FLEXRAY-F-FRAME | Frame representation, coding and validation | PS10-FRAME, PS10-CODE |
| FLEXRAY-F-STATIC | Fixed-slot scheduling and controller-host buffers | PS10-STATIC, PS10-BUFFER |
| FLEXRAY-F-DYNAMIC | Activity-dependent dynamic scheduling and transmission cutoff | PS10-DYNAMIC, PS10-BUFFER |
| FLEXRAY-F-SYNC | Distributed cycle alignment, clock error handling and automatic recovery from normal passive | PS10-SYNC, PS10-CODE |
| FLEXRAY-F-WAKEUP | Controller wakeup and remote bus-driver detection | PS10-WAKEUP, EPL10-DRIVER-WAKEUP |
| FLEXRAY-F-STARTUP | Coldstart and late integration | PS10-STARTUP, PS10-SYNC |
| FLEXRAY-F-MEDIUM | Per-channel propagation, star contention and wakeup propagation | EPL10-TOPOLOGY, EPL10-STAR, EPL10-STAR-WAKEUP |
