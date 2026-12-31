# RODAS standards evidence

Start with the [edition index](index.md) or its [CSV version](inventory.csv).
Choose a family and edition to find the source fingerprints, selected statements
and assessed behaviors. The [conformance matrix](../../../../tests/reports/conformance/README.md)
records implementation links, test evidence, verdicts and limits.

The [conformance summary](../conformance/status.md) separates applicability,
source availability, evidence, execution and verdicts. It also distinguishes
target depth from the level reported for a specific profile.

For example, [FlexRay Protocol 3.0.1](flexray/protocol-3.0.1/catalog.md)
provides the statement identifiers used by the [FlexRay features](../protocol/flexray/features.md).
Its [requirements table](flexray/protocol-3.0.1/requirements.csv) lists the
corresponding matrix entries by profile, reference, locator, role and obligation.
A catalog can contain additional statements. A source fingerprint on its own
establishes only which document was indexed.

## Editions without requirement rows

When the [index](index.md) shows a source pin and a dash under Requirement
rows, look up the edition path in the [applicability register](applicability.csv).
Each entry describes the edition's role in the named scope.

| Applicability | How to use the edition |
| --- | --- |
| supporting | Use it to interpret a requirement, supply a schema or compare results. The assessment stays with the governing edition. |
| excluded | The named assessment selects another edition or excludes the indicated behavior. Revisit the decision if that scope changes. |
| pending | Resolve the question in the reason column before deciding whether to assess the edition. |

For example, the [FlexRay frame checks](../../../../tests/reports/conformance/vehicle.md#flexray)
use vectors from the conformance test specification. That makes it a
supporting source. Once the [ACF gateway](selection.md#acf-gateway)
assessment selected IEEE 1722-2025, the edition moved from this register
to the requirement tables. The [selection notes](selection.md) explain
how the profiles use the archived editions and where evidence stops.

The register uses the `path` column of [inventory.csv](inventory.csv) as its
edition key. Maintain it by hand alongside [bindings.csv](bindings.csv).
Remove an entry when the first assessment binds to its edition. Add one
when pinning an edition without assessments or removing its last binding.
The matrix checks for missing, duplicate and obsolete entries before
writing edition tables. The [missing sources](missing-sources.csv) register
covers the reverse case, where an assessment lacks a pinned original.

## Trace a requirement

Edit the authoritative registers for [vehicle networks](../../../../tests/reports/conformance/vehicle.csv),
[SOME/IP-TP](../../../../tests/reports/conformance/someip.csv) and
[other profiles](../../../../tests/reports/conformance/profiles.csv).
The matrix generator checks the edition tables against those registers.
[Reference bindings](bindings.csv) retain each register's original spelling.
A row citing two editions appears under both. An empty binding keeps an
undated reference or simulator dependency in the matrix without selecting
a standard edition. A missing source link means the project archive has
no pinned original for that reference.

## Reproduce the inventory

Each `sources.csv` resolves relative to the RODAS archive. It identifies the
original under `source/`, the document in a `processed/` manifest, the
original SHA-256 digest and the page selection. For example, 3GPP release
documents filed under `3gpp/` can come from the ETSI archive directory.
The IEEE `dependencies.csv` files identify the base edition of an amendment
or corrigendum. Decide separately whether it applies to the selected profile.

Run from the checkout root. The first command checks the matrix and edition
tables offline. The next two require the local archive. The third exports
section and object locations to a new directory under `out/`. The final command verifies the profile summary.

```sh
python3 _scripts/conformance-matrix.py
python3 _scripts/conformance-matrix.py --archive ../rodas-standards
../standards-tools/bin/standards-inventory . --archive ../rodas-standards --locations out/standard-locations
../standards-tools/bin/standards-conformance .
```

After reviewing register or binding changes, refresh the tables with
`python3 _scripts/conformance-matrix.py --write-editions`. Refresh the
index with `../standards-tools/bin/standards-inventory . --write`, then update the profile summary with `../standards-tools/bin/standards-conformance . --write`.
Keep the originals and processed documents in the project archive.

## Follow citations across standards

Use `refs` to follow a citation and `referenced-by` to trace it back.
For example, ETSI EN 303 797 clause 4.3.5 cites three tables in IEEE
802.11bd-2022. The second command traces Table 32-8 back to that clause.

```sh
indexes=../rodas-standards/processed
process-standards refs clause 4.3.5 --document etsi-en-303797-v2.1.1 --output "$indexes/etsi"
process-standards referenced-by table 32-8 --document ieee80211bd-2022 --output "$indexes/ieee"
```

Keep the IEEE and ETSI indexes beside each other. These queries check
both indexes for the reviewed citations in clauses 4.2 and 4.3.5.
The standalone ETSI index still counts those four citations as unresolved.

Add `--json` to inspect `candidate_target_ids` for an undated reference.
For example, ETSI TS 103 836-4-2 cites Part 4-1 without a version. Its
clause 2.2 calls for the latest version including amendments. Verify which
release applies before choosing between the indexed V2.1.1 and V2.2.1.
For a FlexRay panel such as Figure 17b, the target opens Figure 17 and
`raw_text` retains the panel letter.

## Check a disputed citation

IEEE 802.1AS-2020 clause 12.5.1.2 cites 6.3.3.2 of IEEE 802.11-2016.
Cor 1 replaces that reference with clause 6.4.3.2 of IEEE 802.1AS-2020.
The similar note in clause 12.5.1.4.5 falls outside this correction.
Compare the two notes before citing the corrected clause.

```sh
index=../rodas-standards/processed/ieee
process-standards refs clause 12.5.1.2 --document ieee8021as-2020 --output "$index"
process-standards refs clause 12.5.1.4.5 --document ieee8021as-2020 --output "$index"
```

For reviewed discrepancies, `refs --json` preserves the printed reference
as unresolved and adds `citation_review`. A verdict of `corrigendum` identifies
a published correction. Treat `related` passages as reading aids. An `open`
verdict means the intended destination remains uncertain. These notes
create no incoming links in `referenced-by`.

## Choose between repeated IEEE labels

Use `refs` to see which occurrence a reviewed citation identifies. To
find the clauses citing the third Table 24-1 in IEEE 802.11-2020, select
the heading on PDF page 3344 with `referenced-by`.

```sh
index=../rodas-standards/processed/ieee
process-standards refs clause 24.10.2 --document ieee80211-2020 --output "$index"
process-standards referenced-by table 24-1 --document ieee80211-2020 --occurrence 3 --output "$index"
```

The `reviewed-heading` status identifies a heading and any continuation
pages. The processor adds these links at lookup time. The standalone
index and lint totals retain the original unresolved records.

When the prose and embedded PDF link disagree, `refs --json` shows both
readings in `heading_candidates`. For example, IEEE 802.11-2024 clause
28.3.9.10 on PDF page 4481 describes aborting reception. Its link points
to PHY-TRIGGER.request on page 654, while PHY-ABORT.request appears on
page 655. Neither heading receives an incoming link for this citation.

Always supply the document ID. A label can appear twice even on the same
page. For example, IEEE 802.11-2024 prints clause 8.3.5.17.3 twice on PDF
page 655. The first occurrence belongs to PHY-TRIGGER and the second to
PHY-ABORT. To inspect the second heading and its surrounding text, run

```sh
index=../rodas-standards/processed/ieee
process-standards get clause 8.3.5.17.3 --document ieee80211-2024 --output "$index" --occurrence 2 --context 180
```

Omit `--occurrence` to see the choices when a label repeats. Numbers follow
source order. A continuation belongs to the preceding occurrence of the
same label. The processor returns a single reviewed heading directly when
all other candidates are continuations, prose or diagram text.

| Edition | Labels requiring a choice | Labels with one heading |
| --- | --- | --- |
| 802.11be-2024 | Figures AH-1 through AH-29 each occur in two sequences | Clause 4 starts on page 66. Clause 36.3.13 starts on page 814. |
| 802.11-2024 | Clauses 8.3.5.17 and its four subclauses, and 9.6.7.20 | The B.4.14 checklist continues from page 4927 to 4928. |
| 802.11-2020 | Tables 24-1 through 24-5, including four distinct tables numbered 24-1 | Clause E.2 starts on page 4126. Its first sentence repeats the label. |
| 802.1Q-2022 | Clause 5.4.1.10 and Tables 12-38 through 12-41 and 17-31 | None |
| 802.3-2022 | Clauses 30.12.3.1.24 through 30.12.3.1.31 and 45.2.7.11.9 | None |

For example, clause 45.2.7.11.9 appears on PDF page 2111 for 25GBASE-T
and on page 2112 for 40GBASE-T. To retrieve the second heading, run

```sh
process-standards get clause 45.2.7.11.9 --document ieee8023-2022 --output "$index" --occurrence 2
```

A reviewed heading locates the start of the passage. Verify its scope,
tables and figures in the PDF before citing it. Record the edition, label,
PDF page and character locator so a reader can distinguish same-page
occurrences. These locators cannot satisfy `check-clauses`, which requires
a canonical clause ID.

Run `process-standards lint --output "$index" --minimum-severity error --limit 200 --json`
to inspect the original diagnostics alongside each `heading_review`.
The 126 candidates comprise 116 distinct headings, seven continuations,
two prose fragments and one diagram label. The review applies only while
the PDF digest and the complete set of extracted candidates match.

## Choose a GTK definition

IEEE 802.11-2020 defines the group temporal key (GTK) in both clause 3.1
(PDF page 163) and clause 3.2 (page 184). Use `--occurrence 1` for the
first definition or `--occurrence 2` for the second. Omitting the selector
lists both locations.

```sh
process-standards define 'group temporal key (GTK)' --document ieee80211-2020 --occurrence 2 --output ../rodas-standards/processed/ieee
```

The result includes the complete definition and its source locator.
Cite the clause and page with the term so readers can identify the entry.

## Find a passage without a clause match

Search all pages with
`../standards-tools/bin/standards-pages ../rodas-standards --search 27.3.11.7.3 --document ieee80211-2024`.
Use the returned page and document ID to check the original. A page can
contain references to a clause as well as its defining text.
