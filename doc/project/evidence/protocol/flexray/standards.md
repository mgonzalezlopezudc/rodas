# FlexRay standards profile

Use this profile to look up which edition defines a FlexRay behavior.
The [feature list](features.md) connects each part of the model to the
relevant statements in the two catalogs. For an example of a complete
cycle, see [model timing](../../model/flexray/notes.md).

The [edition index](../../standard/index.md) identifies the original PDFs
under `../rodas-standards/source/flexray/` and their searchable index under
`../rodas-standards/processed/flexray/`. Page links below use the local
archive beside the checkout. The clause numbers also work with a separate
copy of the same edition.

The profile covers distributed time-triggered synchronization (TT-D), independent channels A and B, and passive-bus and active-star operation at 10 Mbit/s. The October 2010 editions govern the checks below.

| Document | Edition | Role |
| --- | --- | --- |
| [PS10](../../../../../../rodas-standards/source/flexray/flexray-protocol-3.0.1.pdf) | Protocol Specification v3.0.1 | Framing, media access, wakeup, startup, synchronization and controller-host behavior |
| [EPL10](../../../../../../rodas-standards/source/flexray/flexray-epl-3.0.1.pdf) | Electrical Physical Layer Specification v3.0.1 | Topology, propagation, bus-driver detection and star forwarding |
| [PCTS10](../../../../../../rodas-standards/source/flexray/flexray-protocol-conformance-3.0.1.pdf) | Protocol Conformance Test Specification v3.0.1 | Companion source of controlled stimuli, wire vectors and schedules |

The profile covers the digital observations in [checks.md](checks.md). Electrical measurements, alternate synchronization modes, cascaded stars, and wakeup during operation are outside the selected scope.
