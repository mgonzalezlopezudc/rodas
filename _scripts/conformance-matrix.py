#!/usr/bin/env python3
"""Join the RODAS profile assessments to a local standards-tools corpus."""

import argparse
import csv
import hashlib
import json
import re
import subprocess
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "tests/reports/conformance"
SOMEIP = "autosar-someip-r22-11"
TP = (SOMEIP, "4.2.1.4")


def records(path):
    with path.open(encoding="utf-8", newline="") as stream:
        for index, row in enumerate(csv.DictReader(stream), 2):
            if None in row or None in row.values():
                raise ValueError(f"{path}:{index} has the wrong number of columns")
            yield row


def write(path, fields, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(fields)
        writer.writerows(rows)


def inventory():
    sources = {r["source"]: r for file in ("sources.csv", "supplement.csv") for r in records(REPORT / file)}
    clauses = {}
    counts = defaultdict(int)
    for row in records(REPORT / "clauses.csv"):
        key = row["source"], row["clause"]
        if key in clauses or int(row["pdf_page"]) < 1:
            raise ValueError(f"Invalid clause location {key}")
        clauses[key] = (row["pdf_page"], sources[key[0]]["source_sha256"])
        counts[key[0]] += 1
    for name, row in sources.items():
        if not counts[name] or counts[name] != int(row["clauses"]):
            raise ValueError(f"Unexpected clause count in {name}")
    return clauses


def verify_indexes(corpus, clauses, obligations):
    for record in records(REPORT / "sources.csv"):
        document = record["source"]
        path = corpus / record["group"] / "structure" / document / "nodes.jsonl"
        index = path.read_bytes()
        if hashlib.sha256(index).hexdigest() != record["index_sha256"]:
            raise ValueError(f"Different clause index for {document}")
        for line in index.splitlines():
            node = json.loads(line)
            if node["kind"] != "clause":
                continue
            key = document, node["label"]
            span = node["source_spans"][0]
            if node["document_id"] != document or clauses[key] != (str(span["pdf_page_start"]), node["source_sha256"]):
                raise ValueError(f"Different source or page for {key}")
            if key == TP:
                verify_tp(corpus, span, obligations)


def verify_bookmarks(directories, clauses):
    for record in records(REPORT / "supplement.csv"):
        filename = record["filename"]
        path = next((d / filename for d in directories if (d / filename).is_file()), None)
        if not path or hashlib.sha256(path.read_bytes()).hexdigest() != record["source_sha256"]:
            raise ValueError(f"Missing or changed PDF: {filename}")
        # Poppler emits the full bookmark outline even when extracting just page one.
        xml = subprocess.check_output(["pdftohtml", "-xml", "-i", "-l", "1", "-stdout", path], text=True)
        items = re.findall(r'<item page="([0-9]+)">((?:[A-Z]|[0-9]+)(?:\.\d+)*[a-z]?)\s+[^<]*</item>', xml)
        expected = [(page, label) for (doc, label), (page, _) in clauses.items() if doc == record["source"]]
        if items != expected:
            raise ValueError(f"Bookmark mismatch: {filename}")


def literal_citations(claims, clauses):
    """Match only explicit clause numbers under a known edition prefix."""
    aliases = {
        "ISO 11898-1:2024": "iso-11898-1-2024",
        "FlexRay Protocol 3.0.1": "flexray-protocol-3.0.1",
        "FlexRay EPL 3.0.1": "flexray-epl-3.0.1",
        "IEEE 802.11-2024": "ieee80211-2024",
        "IEEE 802.1AS-2020": "ieee8021as-2020",
        "EN 303 797 V2.1.1": "etsi-en-303797-v2.1.1",
        "TS 103 301 V2.3.1": "etsi-ts-103301-v2.3.1",
        "TS 103 324 V2.1.1": "etsi-ts-103324-v2.1.1",
        "TS 103 300-3 V2.4.1": "etsi-ts-103300-3-v2.4.1",
        "TS 103 836-4-2 V2.1.1": "etsi-ts-103836-4-2-v2.1.1",
    }
    for row in records(REPORT / "supplement.csv"):
        aliases[row["source"].removeprefix("ETSI ")] = row["source"]
    matches = defaultdict(list)
    for name, claim in claims.items():
        ref = claim["reference"].removeprefix("ETSI ")
        for prefix, document in aliases.items():
            if not ref.startswith(prefix + " "):
                continue
            # Stop before a second source or an illustration. Do not infer
            # intervening numbers, abbreviated endpoints or child clauses.
            rest = re.split(r"Table|Fig|PCTS|IEEE|ETSI|TS |ISO | vs | with ", ref[len(prefix):])[0]
            for label in dict.fromkeys(re.findall(r"(?<![.\w])(?:[A-Z]|\d+)(?:\.\d+)+(?![.\w])", rest)):
                if (document, label) in clauses:
                    matches[document, label].append(name)
    return matches


def verify_tp(corpus, span, obligations):
    path = corpus / "autosar/documents" / SOMEIP / "text.txt"
    text = path.read_text(encoding="utf-8")
    section = text[span["start_offset"]:span["end_offset"]]
    if hashlib.sha256(section.encode()).hexdigest() != span["text_sha256"]:
        raise ValueError("SOME/IP transport section differs from the indexed text")
    ids = set(re.findall(r"^\[PRS_SOMEIP_(\d+)\]", section, re.MULTILINE))
    expected = {r["requirement"] for r in obligations}
    # These two referenced message-type definitions precede the TP section.
    if not ids or ids | {"00055", "00367"} != expected:
        raise ValueError(f"Check TP requirement inventory: {sorted((ids | {'00055', '00367'}) ^ expected)}")
    for number in expected:
        if not re.search(rf"^\[PRS_SOMEIP_{number}\]", text, re.MULTILINE):
            raise ValueError(f"Missing definition PRS_SOMEIP_{number}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", type=Path, help="verify against a standards-tools processed directory")
    parser.add_argument("--pdf-dir", action="append", type=Path, help="verify supplemental PDFs in these folders")
    parser.add_argument("--out", type=Path, default=ROOT / "out/conformance/matrix")
    args = parser.parse_args()
    claims = {r["id"]: r for r in records(ROOT / "tests/quality/claims.csv")}
    profiles = list(records(REPORT / "profiles.csv"))
    obligations = list(records(REPORT / "someip.csv"))
    # PRS_SOMEIP_00726 has separate obligations for senders and receivers.
    # A set of requirement numbers alone cannot detect a missing role.
    roles = {(r["requirement"], r["role"]) for r in obligations}
    if len(roles) != len(obligations) or {role for number, role in roles if number == "00726"} != {"sender", "receiver"}:
        raise ValueError("Check SOME/IP requirement roles and duplicate rows")
    for row in obligations:
        if not row["related_claims"].split():
            raise ValueError(f"Missing evidence for SOME/IP {row['requirement']} {row['role']}")
    clauses = inventory()
    if args.corpus:
        verify_indexes(args.corpus, clauses, obligations)
    if args.pdf_dir:
        verify_bookmarks(args.pdf_dir, clauses)
    citations = literal_citations(claims, clauses)
    links = defaultdict(list)
    evidence = []
    indexed = {source for source, _ in clauses}
    for row in profiles:
        if not (ROOT / row["implementation"]).exists():
            raise ValueError(f"Missing implementation path {row['implementation']}")
        key = row["source"], row["locator"]
        if key[0] in indexed and re.fullmatch(r"[0-9.]+(?: and [0-9.]+)*", key[1]):
            for label in key[1].split(" and "):
                clause = key[0], label
                # The IEEE index misses the CRC heading on printed page 4227.
                if clause not in clauses and clause != ("ieee80211-2024", "27.3.11.7.3"):
                    raise ValueError(f"Missing indexed clause {clause}")
                links[clause].append(row["profile"])
        evidence.append((key, row["role"], row["claims"]))
    for row in obligations:
        evidence.append(((SOMEIP, "PRS_SOMEIP_" + row["requirement"]), row["role"], row["related_claims"]))

    for key, names in citations.items():
        evidence.append((key, "literal citation", " ".join(names)))
    resolved = []
    for key, role, related in evidence:
        for name in related.split() or [""]:
            claim = claims[name] if name else {}
            resolved.append((*key, role, name, *(claim.get(field, "") for field in
                            ("verdict", "file", "claim", "reference", "evidence", "next_check"))))
    mapped = {row[3] for row in resolved}
    missing = [name for name, r in claims.items() if r["verdict"] in {"supported", "unresolved"} and name not in mapped]
    if missing:
        raise ValueError(f"Missing standards links: {missing}")
    args.out.mkdir(parents=True, exist_ok=True)
    write(args.out / "evidence.csv", ["source", "locator", "role", "id", "verdict", "file",
          "claim", "reference", "evidence", "next_check"], resolved)
    write(args.out / "clauses.csv", ["source", "clause", "pdf_page", "profile_links", "literal_claim_ids", "source_sha256"],
          ((*key, page, " ".join(links.get(key, [])), " ".join(citations.get(key, [])), digest)
           for key, (page, digest) in clauses.items()))
    print(f"{len(clauses)} indexed clauses in {len({key[0] for key in clauses})} documents, "
          f"{len(citations)} clauses with literal citations, {len(profiles)} profile rows, {len(obligations)} SOME/IP rows, {len(resolved)} evidence rows")


if __name__ == "__main__":
    main()
