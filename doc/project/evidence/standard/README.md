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
tables offline. The next two require the local archive. The last exports
section and object locations to a new directory under `out/`.

```sh
python3 _scripts/conformance-matrix.py
python3 _scripts/conformance-matrix.py --archive ../rodas-standards
../standards-tools/bin/standards-inventory . --archive ../rodas-standards --locations out/standard-locations
```

After reviewing register or binding changes, refresh the tables with
`python3 _scripts/conformance-matrix.py --write-editions`. Refresh the
index with `../standards-tools/bin/standards-inventory . --write`.
Keep the originals and processed documents in the project archive.

## Choose between repeated IEEE labels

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

## Find a passage without a clause match

Search all pages with
`../standards-tools/bin/standards-pages ../rodas-standards --search 27.3.11.7.3 --document ieee80211-2024`.
Use the returned page and document ID to check the original. A page can
contain references to a clause as well as its defining text.
