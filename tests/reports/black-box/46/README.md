# Review 46 · From implementation claims to assessed roles

The [feature inventory](features.csv) assigns local identifiers F001–F228
to the 98 vehicle, 36 transport and 94 profile assessments in that order.
It covers 47 named profiles, including different views of the same
protocol. Each row preserves the source label, role, behavior, locator
and verdict. The [bindings](../../../../doc/project/evidence/standard/bindings.csv)
resolve labels to edition paths. For SOME/IP-TP the inventory expands
symbol names into source entry points. Use the [live assessment](../../conformance/README.md)
for the detailed control and limits.

The [reverse index](claims.csv) lists every registered claim. Of 1,299
claims, 400 appear directly on feature rows. Of the remaining 899,
122 supported claims have literal clause links in the generated
`evidence.csv` and 777 are regression claims. A literal citation helps
locate an observation but supplies no role verdict. All seven unresolved
claims have direct links. Of 174 partial assessments, 52 rely exclusively
on regression claims. Start with those where an archived source can
supply an independent expected result.

The [source inventory](modules.csv) groups 457 source, header, message,
network and Python files under 64 directories in `src/rodas`,
`integrations/simu5g/src` and `python/rodas`. It omits Python test modules,
package declarations and initializers. A file counts as reached if its path
or a containing directory occurs as an implementation entry point. The
321 remaining files include helpers and visualization code. This check
cannot determine call coverage or identify every implemented requirement.
For example, the new GeoNetworking timing case observes the router through
two queries. A path match alone would miss the difference between hiding
and deleting an expired entry.

Treat the three tables as a snapshot. To extend it, inspect unmatched
files for behavior visible to a peer, separate simulation infrastructure
from protocol decisions and assign each new role a source and a check
before interpreting any additional tests.
