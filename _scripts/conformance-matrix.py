#!/usr/bin/env python3
"""Join the RODAS profile assessments to a local standards-tools corpus."""

import argparse
import csv
import hashlib
import json
import re
import subprocess
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STANDARD = ROOT / "doc/project/evidence/standard"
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
        # The original review used a single-document directory for ISO 11898-1.
        group = record["group"]
        if group == "iso-11898-1-2024" and (corpus / "iso").is_dir():
            group = "iso"
        path = corpus / group / "structure" / document / "nodes.jsonl"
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


def verify_archive(archive, clauses, obligations):
    """Match the review pins to both the originals and the organization indexes."""
    pins = {}
    supplement_dirs = set()
    for file in STANDARD.glob("*/*/sources.csv"):
        for pin in records(file):
            digest = pin["source_sha256"]
            if digest in pins:
                raise ValueError(f"Ambiguous source pin in {file}")
            pins[digest] = pin
    for name in ("sources.csv", "supplement.csv"):
        for row in records(REPORT / name):
            digest = row["source_sha256"]
            if digest not in pins:
                raise ValueError(f"No edition pin for {row['source']}")
            pin = pins[digest]
            original = archive / pin["source"]
            if (original.name != row.get("filename", original.name)
                    or hashlib.sha256(original.read_bytes()).hexdigest() != digest):
                raise ValueError(f"Missing or changed source: {original}")
            if name == "supplement.csv":
                supplement_dirs.add(original.parent)
            index = archive / pin["manifest"]
            docs = json.loads(index.read_text(encoding="utf-8"))["documents"]
            if not any(d["document_id"] == pin["document_id"] and d["source_sha256"] == digest
                       and Path(d["source_path"]).name == original.name for d in docs):
                raise ValueError(f"Missing or changed source in {index}: {original.name}")
    verify_indexes(archive / "processed", clauses, obligations)
    verify_bookmarks(supplement_dirs, clauses)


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


STATUSES = ("verified", "partial", "untested", "missing", "optional", "unresolved")


def dependency_changes(archive, inet_tree, checks):
    """Compare the recorded scenario inputs without treating file dates as evidence."""
    if inet_tree is not None and not re.fullmatch("[0-9a-f]{40}", inet_tree):
        raise ValueError("Expected the full INET tree ID")
    changed = {}
    seen = set()
    for row in records(archive / "dependencies.csv"):
        name, path = row["group"], row["path"]
        if (name, path) in seen:
            raise ValueError(f"Duplicate dependency {name}: {path}")
        seen.add((name, path))
        pattern = "[0-9a-f]{40}" if path == "@inet-tree" else "[0-9a-f]{64}"
        if (not name or not path or Path(path).is_absolute() or ".." in Path(path).parts
                or not re.fullmatch(pattern, row["digest"])):
            raise ValueError(f"Invalid dependency {name}: {path}")
        changed.setdefault(name, [])
        if path == "@inet-tree":
            current = inet_tree
        else:
            source = ROOT / path
            current = hashlib.sha256(source.read_bytes()).hexdigest() if source.is_file() else "missing"
        state = "not checked" if current is None else "match" if current == row["digest"] else "changed"
        if state == "changed":
            changed[name].append(path)
        checks.append((archive.name, name, path, row["digest"], current, state))
    return changed


def execution_history(claims, native, mode, out, inet_tree):
    """Keep archived results immutable and identify edits to their fixture bytes."""
    fixtures = {c["file"] for c in claims.values()}
    digests = {path: hashlib.sha256((ROOT / path).read_bytes()).hexdigest() for path in fixtures}
    history = defaultdict(list)

    def add(source, build, path, digest, code, dependencies="untracked"):
        if build not in ("release", "debug", "python", "reference") or not re.fullmatch("[0-9a-f]{64}", digest):
            raise ValueError(f"Invalid execution record for {path}")
        if any(r["source"] == source and r["mode"] == build for r in history[path]):
            raise ValueError(f"Duplicate execution record for {path}")
        history[path].append(dict(source=source, mode=build, fixture=path, sha256=digest,
                                  result="failed" if int(code) else "passed", dependencies=dependencies,
                                  snapshot="match" if digest == digests.get(path) else "changed"))

    archive = REPORT.parent / "black-box"
    for r in records(archive / "23/native.csv"):
        add("review 23", "release", r["fixture"], r["sha256"], r["extended_release_exit"])
    for r in records(archive / "26/executions.csv"):
        add("review 26", r["mode"], r["fixture"], r["sha256"], r["exit"])
    checks = []
    # A follow-up replays only the affected groups and keeps the original runs addressable.
    for review in [*map(str, range(27, 46)), "45/6d6ffe09", *map(str, range(60, 72)), "70/4c1ea13b", *map(str, range(73, 78)), "83"]:
        changes = dependency_changes(archive / review, inet_tree, checks)
        for r in records(archive / review / "executions.csv"):
            groups = r["groups"].split()
            if not groups or any(name not in changes for name in groups):
                raise ValueError(f"Unknown input group for {r['fixture']}")
            drift = sorted({path for name in groups for path in changes[name]})
            state = "changed inputs " + ", ".join(drift) if drift else "recorded files match"
            if "inet" in groups and inet_tree is None:
                state += " (INET unchecked)"
            add(f"review {review}", r["mode"], r["fixture"], r["sha256"], r["exit"], state)
    write(out / "dependencies.csv", ["review", "group", "path", "recorded", "current", "state"], checks)
    if native:
        seen = set()
        for line in native.read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            path = row["fixture"]
            if path not in fixtures or not path.endswith(".test") or type(row["exit"]) is not int:
                raise ValueError(f"Invalid native run for {path}")
            if "sha256" in row and row["sha256"] != digests[path]:
                raise ValueError(f"Outdated native run for {path}")
            add("current run", mode, path, digests[path], row["exit"], "current checkout")
            seen.add(path)
        # This option consumes the complete extended job, including failed fixtures.
        missing = {p for p in fixtures if p.endswith(".test")} - seen
        if missing:
            raise ValueError(f"Incomplete native job, missing {sorted(missing)}")
    return history


def assessments(vehicle, profiles, obligations, claims):
    """Keep author-assigned scope separate from claim verdicts and clause counts."""
    rows = list(vehicle)
    for entry in obligations:
        rows.append(dict(profile="SOME/IP-TP", edition="AUTOSAR FO R22-11",
                         locator="PRS_SOMEIP_" + entry["requirement"], role=entry["role"],
                         obligation=entry["condition"] + " · " + entry["expectation"],
                         implementation=entry["implementation"], claims=entry["related_claims"],
                         status=entry["status"], limit=entry["limit_or_control"]))
    for entry in profiles:
        rows.append(dict(profile=entry["profile"], edition=entry["source"], locator=entry["locator"],
                         role=entry["role"], obligation=entry["behavior"], implementation=entry["implementation"],
                         claims=entry["claims"], status=entry["status"], limit=entry["remaining_check"]))
    seen = set()
    for row in rows:
        key = tuple(row[field] for field in ("profile", "edition", "locator", "role", "obligation"))
        if key in seen or row["status"] not in STATUSES or not all(v.strip() for v in key) or not row["limit"].strip():
            raise ValueError(f"Invalid or duplicate assessment {key}")
        seen.add(key)
        if row["profile"] != "SOME/IP-TP" and not (ROOT / row["implementation"]).exists():
            raise ValueError(f"Missing implementation for {key}")
        evidence = [claims[name] for name in row["claims"].split()]
        if row["status"] == "verified":
            if not any(item["verdict"] == "supported" for item in evidence):
                raise ValueError(f"Verified assessment lacks a supported claim: {key}")
    return rows


def check_applicability(assessed):
    """Account for each pinned edition without a register assessment."""
    remaining = {path.parent.relative_to(STANDARD).as_posix()
                 for path in STANDARD.glob("*/*/sources.csv")} - assessed
    for row in records(STANDARD / "applicability.csv"):
        edition = row["edition"]
        if edition not in remaining:
            raise ValueError(f"Unexpected or duplicate applicability.csv entry: {edition}")
        if (row["applicability"] not in {"supporting", "excluded", "pending"}
                or not row["profile"].strip() or not row["reason"].strip()):
            raise ValueError(f"Invalid applicability.csv entry: {edition}")
        remaining.remove(edition)
    if remaining:
        raise ValueError(f"Missing applicability.csv entries: {sorted(remaining)}")


def edition_requirements(rows, refresh):
    """Project the existing assessment keys into each explicitly cited edition."""
    bindings = {}
    for entry in records(STANDARD / "bindings.csv"):
        key = entry["reference"]
        editions = entry["editions"].split()
        if key in bindings or len(set(editions)) != len(editions) or any(
            not re.fullmatch(r"[a-z0-9][a-z0-9.-]*/[a-z0-9][a-z0-9.-]*", e) for e in editions
        ):
            raise ValueError(f"Invalid edition binding for {key}")
        bindings[key] = editions
    unmatched = set(bindings) ^ {row["edition"] for row in rows}
    if unmatched:
        raise ValueError(f"Update bindings.csv for {sorted(unmatched)}")
    fields = ["profile", "edition", "locator", "role", "obligation"]
    groups = defaultdict(list)
    for row in rows:
        for edition in bindings[row["edition"]]:
            path = STANDARD / edition / "requirements.csv"
            groups[path].append({field: row[field] for field in fields})
    check_applicability({edition for editions in bindings.values() for edition in editions})
    obsolete = set(STANDARD.glob("*/*/requirements.csv")) - groups.keys()
    if obsolete:
        raise ValueError(f"Review obsolete edition files: {sorted(obsolete)}")
    for path, group in groups.items():
        if refresh:
            path.parent.mkdir(parents=True, exist_ok=True)
            write(path, fields, (row.values() for row in group))
        elif not path.exists() or list(records(path)) != group:
            raise ValueError(f"Stale {path}. Regenerate with --write-editions.")


def link_runs(out, rows, claims, history):
    fields = ["profile", "edition", "locator", "role", "obligation", "claim", "source",
              "mode", "fixture", "sha256", "result", "snapshot", "dependencies"]
    links = []
    issues = set()
    for row in rows:
        descriptions = []
        for name in row["claims"].split():
            path = claims[name]["file"]
            runs = history.get(path, [])
            for run in runs:
                links.append([row[k] for k in fields[:5]] + [name] + [run[k] for k in fields[6:]])
            if row["status"] == "verified":
                releases = [r for r in runs if r["mode"] == "release"]
                if (not releases or releases[-1]["snapshot"] != "match" or releases[-1]["result"] != "passed"
                        or releases[-1]["dependencies"].startswith("changed inputs")):
                    issues.add(f"Missing, failed or outdated release evidence for {path}")
            for run in runs:
                label = f"{run['source']} {run['mode']} {run['result']}"
                if run["snapshot"] == "changed":
                    label += " (fixture changed)"
                if run["dependencies"].startswith("changed inputs"):
                    label += " · " + run["dependencies"]
                if label not in descriptions:
                    descriptions.append(label)
        row["execution"] = " · ".join(descriptions) or "No linked execution in this inventory"
    for path, runs in history.items():
        for run in runs:
            if run["source"] == "current run" and run["result"] == "failed":
                issues.add(f"Failed {run['mode']} fixture {path}")
    run_fields = fields[6:]
    write(out / "runs.csv", run_fields, ([run[k] for k in run_fields]
          for path in sorted(history) for run in history[path]))
    write(out / "history.csv", fields, links)
    return issues


def dashboard(out, rows, claims, history):
    fields = list(rows[0])
    write(out / "assessments.csv", fields, ([row[field] for field in fields] for row in rows))
    counts = Counter(row["status"] for row in rows)
    summary = ["## RODAS conformance evidence", "",
               "Counts cover assessed roles and conditions. They do not measure protocol-wide compliance.", "",
               "| Status | Assessments |", "| --- | ---: |"]
    summary.extend(f"| {status.capitalize()} | {counts[status]} |" for status in STATUSES)
    summary.append(f"| **Total** | **{len(rows)}** |")
    summary.extend(["", "Each fixture is counted once per source and build. A changed fixture can also have a recorded pass.", "",
                    "| Source | Build | Passed | Failed | Fixture changed |", "| --- | --- | ---: | ---: | ---: |"])
    totals = defaultdict(Counter)
    for runs in history.values():
        for run in runs:
            group = totals[run["source"], run["mode"]]
            group[run["result"]] += 1
            group[run["snapshot"]] += 1
    for (source, mode), count in sorted(totals.items()):
        summary.append(f"| {source} | {mode} | {count['passed']} | {count['failed']} | {count['changed']} |")
    outdated = sorted({path for path, runs in history.items()
                       if any(r["dependencies"].startswith("changed inputs") for r in runs)})
    summary.extend(["", f"Archived fixtures with changed tracked inputs: {len(outdated)}. See dependencies.csv."])
    (out / "summary.md").write_text("\n".join(summary) + "\n", encoding="utf-8")
    used = {name for row in rows for name in row["claims"].split()}
    data = json.dumps(dict(rows=rows, claims={k: claims[k] for k in sorted(used)}, statuses=STATUSES),
                      ensure_ascii=False).replace("<", r"\u003c")
    template = Path(__file__).with_name("conformance.html").read_text(encoding="utf-8")
    (out / "index.html").write_text(template.replace("/*DATA*/", data), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write-editions", action="store_true", help="refresh edition requirement tables")
    parser.add_argument("--archive", type=Path, help="verify the project archive, including originals and indexes")
    parser.add_argument("--corpus", type=Path, help="verify against a standards-tools processed directory")
    parser.add_argument("--pdf-dir", action="append", type=Path, help="verify supplemental PDFs in these folders")
    parser.add_argument("--out", type=Path, default=ROOT / "out/conformance/matrix")
    parser.add_argument("--inet-tree", help="INET Git tree used by this build, for dependency comparison")
    parser.add_argument("--native-results", type=Path, help="complete extended job durations JSONL")
    parser.add_argument("--mode", choices=("release", "debug"))
    args = parser.parse_args()
    if bool(args.native_results) != bool(args.mode):
        parser.error("--native-results and --mode must be used together")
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
    vehicle = list(records(REPORT / "vehicle.csv"))
    rows = assessments(vehicle, profiles, obligations, claims)
    clauses = inventory()
    if args.archive:
        if args.corpus or args.pdf_dir:
            parser.error("--archive replaces --corpus and --pdf-dir")
        verify_archive(args.archive, clauses, obligations)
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
                if clause not in clauses:
                    raise ValueError(f"Missing indexed clause {clause}")
                links[clause].append(row["profile"])
        evidence.append((key, row["role"], row["claims"]))
    for row in obligations:
        evidence.append(((SOMEIP, "PRS_SOMEIP_" + row["requirement"]), row["role"], row["related_claims"]))

    for row in vehicle:
        evidence.append(((row["edition"], row["locator"]), row["role"], row["claims"]))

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
    history = execution_history(claims, args.native_results, args.mode, args.out, args.inet_tree)
    issues = link_runs(args.out, rows, claims, history)
    for claim in claims.values():
        claim["history"] = history.get(claim["file"], [])
    dashboard(args.out, rows, claims, history)
    write(args.out / "evidence.csv", ["source", "locator", "role", "id", "verdict", "file",
          "claim", "reference", "evidence", "next_check"], resolved)
    write(args.out / "clauses.csv", ["source", "clause", "pdf_page", "profile_links", "literal_claim_ids", "source_sha256"],
          ((*key, page, " ".join(links.get(key, [])), " ".join(citations.get(key, [])), digest)
           for key, (page, digest) in clauses.items()))
    if issues:
        raise SystemExit("\n".join(sorted(issues)))
    edition_requirements(rows, args.write_editions)
    print(f"{len(clauses)} indexed clauses in {len({key[0] for key in clauses})} documents, "
          f"{len(citations)} clauses with literal citations, {len(profiles)} profile rows, {len(obligations)} SOME/IP rows, {len(resolved)} evidence rows")


if __name__ == "__main__":
    main()
