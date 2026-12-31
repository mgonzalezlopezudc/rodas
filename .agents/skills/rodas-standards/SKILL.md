---
name: rodas-standards
description: Find and verify automotive protocol requirements for RODAS in the local standards archive, resolve editions and trace normative clauses to model scope and test evidence.
---

# Verify a RODAS requirement

Start with the requested edition, role and operating conditions. For a black-box review, use only the references and test-side material allowed by the assignment. Keep prior verdicts and implementation code outside that review.

## Locate the source

From the RODAS root, use the supplied archive path or look for the sibling `../rodas-standards`. If a linked worktree has no sibling archive, use `git worktree list` to locate the main checkout and check beside it. Use `process-standards` on PATH or look for `standards-tools/bin/process-standards` beside the archive. Find originals in `source/<organization>/` and check `processed/<organization>/corpus.json` for the document ID, source and edition.

| Subject | Index under `processed/` |
| --- | --- |
| CAN, FlexRay, LIN | `iso`, `bosch`, `flexray`, `lin` |
| IEEE networking and time synchronization | `ieee` |
| ETSI ITS specifications, ASN.1 message definitions and 5G NR | `etsi` |
| AUTOSAR | `autosar` |

For example, check the exact LIN source before retrieving its checksum clause.

```bash
archive=$(realpath -e ../rodas-standards) || exit 1
index="$archive/processed/lin"
source_file="$archive/source/lin/LIN_Specification_Package_2.2A.pdf"
process-standards check-clauses --clause "$source_file" "$index" lin-2.2a 2.3.1.5 || exit 1
process-standards get clause 2.3.1.5 --document lin-2.2a --output "$index"
```

For other lookups, inspect `process-standards status --source "$source_file" --output "$index" --json`. Require an empty `source_errors` list, a ready corpus, a fresh extractor and a fresh entry for the requested document ID before relying on the index. The status command can exit successfully after reporting a source error, and an old index can still return text. If verification fails, consult the source directly or build a separate index in a fresh directory under the checkout's `out/`. Report missing evidence when the requested edition cannot be verified.

Use `search` for a requirement ID or `define` for an ASN.1 symbol, always naming the document and index. Check amendment applicability and imported module versions separately. Verify tables, equations and exceptions against the original.

## Connect the requirement to evidence

Record the edition, clause or requirement ID, page, actor, trigger, obligation and permitted alternatives. Keep a scenario choice distinct from a required value. In a coverage audit use `simulation-conformance-review` to check which violations could still pass.

For project documentation, follow the [FlexRay catalog](../../../doc/project/evidence/standard/flexrayprotocol/catalog.md) and [protocol checks](../../../doc/project/evidence/protocol/flexray/checks.md) from clause to stimulus, observation and failure condition. Consult [model scope](../../../doc/project/evidence/model/) when allowed. Keep classifications in the [claim register](../../../tests/quality/claims.csv) and follow the [review workflow](../../../tests/quality/README.md#review-a-change) for any test or claim edit.
