# Classifying a RODAS test

Suppose a test passes as soon as the application receives one frame. Would it
still pass if a second copy arrived a moment later? The answer determines
whether you can claim that the application received the frame exactly once.

Add the test and its [claim records](claims.csv) in the same change. The
[status report](../STATUS.md) derives each file's classification from those
records. The reviewer checks what the test can distinguish.

## Review a change

Every new test and every edit to a test or its claims requires **one fresh black-box review per file**. This includes adding a method, assertion or configuration to an existing test. Choose the reviewer by the hardest question in that file.

| Difficulty | Model | Effort | When to use it |
| --- | --- | --- | --- |
| `routine` | `gpt-6.1-terra` | `high` | Direct field, count, threshold or error checks with clear expectations. |
| `complex` | `gpt-6.2-sol` | `medium` | Multistep timing, concurrency, interacting roles, ambiguous requirements or consequential disagreements. |

For example, Terra can check the scalar comparisons in the smoke script. Deciding whether a directory proves two workers overlapped requires reasoning about both workers and earlier runs. Assign that file to Sol. If a routine review uncovers a complex question, use Sol for the final review and keep one record.

1. Update [claims.csv](claims.csv) for each behavior the test distinguishes. Preserve stable IDs. For a rename, update the path and review the new file. For a deletion, remove its claims and review record.
2. Run `python3 tests/quality/report.py`. After classification it prints each pending path and SHA-256 fingerprint. The fingerprint covers the test source and all its claim fields. It ignores CRLF conversion in the source and CSV row order.
3. Start a separate reviewer with an empty conversation for each file. On Codex use `fork_turns="none"` and the model and effort above. Give the reviewer the exact revision or working snapshot, test path, applicable references and permitted test helpers. Withhold implementation code, fix descriptions and previous verdicts. Ask the reviewer to derive the stimulus, active configuration, observation, expected outcome and failure condition before comparing the proposed claims. Check release behavior and ask what incorrect behavior could still pass.
4. Resolve discrepancies. Have the reviewer verify corrected claims against the final source. In [reviews.csv](reviews.csv), add or replace the file's row with the reviewed fingerprint, difficulty, model, effort, unique reviewer context ID, a concrete observation and a limitation. Verify the fingerprint still matches the reviewed inputs. Never refresh a stale fingerprint without review.
5. Regenerate the tables and check the diff. Edit the introduction above the generated marker only when updating the review basis or recording an identified run.

```bash
python3 tests/quality/report.py --write
make check-python
```

The [initial baseline](baseline.sha256) preserves existing classifications
only while their source and claims match. Leave it unchanged. Both commands
reject missing or stale records, including for previously baselined files.

GitHub Actions runs the check on pull requests and after direct pushes to
main. It validates recorded settings and distinct context IDs. It cannot
launch or authenticate reviewers, judge difficulty or verify independence.
Check how shared helper changes affect each test yourself. The fingerprint
excludes helper contents.

## Before pushing

Enable the [pre-push hook](../../.githooks/pre-push) once in each clone. First check
`git config --get core.hooksPath` and the existing Git hooks directory. If you
already use custom hooks, integrate this hook into your existing pre-push
script. Changing the hooks path replaces the directory Git uses for all hooks.

```bash
git config --local core.hooksPath .githooks
```

The hook checks each outgoing source branch tip before Git transfers it. It uses
the local checker with a temporary Git index and files from the outgoing
commit. An uncommitted review cannot satisfy it. Reproduce the check for
the current commit with `python3 tests/quality/report.py --revision HEAD`.
The dedicated `gh-pages` branch may instead contain the generated Sphinx site:
the hook recognizes its site markers and output paths, which do not include
the test register. Other branches still require the review check.

If a check fails, review the listed files, commit the corrected records
and report, then push again. The hook skips tags and branch deletions.
It checks the resulting tree, so a later commit in the same push can
supply a missing review. Branches predating the register need the review
files before they can pass. A local hook can be bypassed. The Python CI
job checks the pushed tree again on main and on pull requests.

## What goes into a row

| Field | What to record |
| --- | --- |
| `id` | Unique, stable claim ID, for example `can-013`. |
| `file` | Path from the repository root, with the exact spelling used by Git. |
| `verdict` | One of `supported`, `regression`, `weak` or `unresolved`. The report computes Mixed at file level. |
| `claim` | One behavior the test is meant to distinguish. Name the relevant role or scenario. |
| `reference` | Edition and clause for a requirement, or the model rule, tool contract or peer version for a regression. |
| `evidence` | What the test observes and why it discriminates. Include a passing counterexample for a weak claim or the missing or conflicting text for an unresolved one. |
| `next_check` | Required for weak and unresolved claims. Give the specific observation, reference or control needed to close the gap. |

Use **supported** when a direct check establishes the cited requirement within the tested conditions. Use **regression** for a model choice or narrower result. If the test still claims more than it checks, keep the claim **weak** until the test improves or its documented scope is narrowed. Use **unresolved** when the expectation itself cannot be established from the available references.

For example, [the CAN filter fixture](../protocol/can/Iso11898AcceptanceFilter.test) has two records. Claim `can-012` checks the configured identifier mask. Claim `can-013` checks that the receiver acknowledges even the frame it filters. A test that observes only delivery cannot support the second claim. An ACK contribution from the only receiver provides the additional observation.

## What the check covers

The unit of registration is a file. Under `tests/`, `examples/`, `showcases/` and `python/`, the [checker](report.py) discovers tracked and non-ignored untracked files matching `*.test`, `test*.py`, `*_test.py`, `check.py`, `check_*.py` or `check-*.py`. It also includes [the smoke suite](../smoke) and [the Vanetza driver](../protocol/itsg5/vanetza/run_interop.py). For a new naming convention, extend discovery and its [unit tests](../runner/test_quality.py) together. Helpers, vector generators and performance benchmarks are outside this inventory.

CI checks coverage, paths, required fields, unique IDs, verdicts and the generated tables. Reviewers assess the evidence. CI cannot infer new claims inside an existing file or decide whether a clause applies.

Keep shared protocol explanations in [project evidence](../../doc/project/evidence/). For example, the [FlexRay checks](../../doc/project/evidence/protocol/flexray/checks.md) explain the test setups and the [CAN conformance notes](../../doc/project/evidence/model/can/conformance.md) describe model scope. Link to the relevant explanation where useful. Keep the verdict in the claim register so there is only one classification to maintain.
