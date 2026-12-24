# RODAS test reviews

Whenever you add, rename or edit a test or its claims, automatically dispatch
one independent black-box reviewer per affected file before committing or
pushing. Include new methods, configurations and assertions in existing files.
Follow [the review workflow](tests/quality/README.md#review-a-change).

- Use a fresh agent with `fork_turns="none"` for each file. Choose
  `gpt-6.1-terra` at `high` for direct checks and `gpt-6.2-sol` at `medium`
  for complex timing, concurrency, interacting roles, ambiguous requirements
  or consequential disagreements. Choose by the hardest claim in the file.
- Give the reviewer the exact test snapshot, test-side helpers and applicable
  references. Withhold implementation code, fix descriptions and previous
  verdicts. Ask for the observable behavior, failure condition and limits
  before comparing against the proposed claims.
- Resolve findings and verify the final source and claims with the reviewer.
  Record one review in `tests/quality/reviews.csv`. If the required reviewer
  is unavailable, report the pending review. Never invent a record, refresh
  a fingerprint without review, expand the baseline or bypass the hook.
- Run `python3 tests/quality/report.py --write` and `make check-python`.
  Include the test, claims, review and report changes together. Check the
  [pre-push hook setup](tests/quality/README.md#before-pushing) in new clones.
