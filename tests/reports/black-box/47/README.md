# Review 47 · Applicability and source decisions

Of [85 editions](editions.csv), 77 have pinned originals. The 39 pinned
editions without direct assessments include schemas, earlier revisions,
component data sheets, corrections, profile dependencies and comparison
implementations. Their individual dispositions explain what must happen
before using them to decide a requirement. Keep a correction alongside
its base edition and check the affected statement before revising a verdict.

The two undated J1939 summaries now use the same targets as the detailed
Classical transport and network management rows, May 2022 and April 2025
respectively. Both refer to the same modeled roles. Neither source has
been acquired. This moves two rows from unassigned to unpinned and links
the competing-address summary to the tested NAME scenarios. The
[eight absent originals](../../../../doc/project/evidence/standard/missing-sources.csv)
now affect 58 assessments. First obtain ISO 15765-2:2024, then the SAE
transport, diagnostic and management texts, the two Ethernet editions
and the IVI dictionary. Keep the historical FD target separate from the
choice of a production edition.

Three references remain unassigned. Select the IEEE 1722 edition and ACF
record options before assigning the gateway encoding. Establish the
TR 37.885 revision and channel scenario before evaluating propagation.
Simu5G 1.9.0 identifies software. The Uu terminal observations concern
cell association and arrival gaps. Assign a radio procedure and release
only when its messages or state transitions can be observed.

The [decision list](decisions.csv) contains all 26 unresolved, nine optional
and four missing assessments. Optional capabilities need a profile choice.
For example, a scheduled egress test becomes relevant when that station
selects the corresponding option. Preserve the [seven test questions](../../conformance/questions-28.md)
independently, since one ambiguity can affect multiple roles.
