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

## Publishing test reports

- Keep finished suite reviews and their evidence in
  [tests/reports/](tests/reports/README.md). Add each black-box review under
  `tests/reports/black-box/NN/` and put its follow-ups beside the report.
  Update the index and link the latest evidence from `tests/STATUS.md` above
  the generated section. Keep earlier results tied to their original inputs.
- Use the ignored top-level `audit/` for local working material and `out/`
  for generated runs. Published reports must work without either directory
  for navigation. Keep runnable regression tests in the active suite and
  follow the review workflow above when changing them.

## Native builds

Use the [RODAS build skill](.agents/skills/rodas-build/SKILL.md) when
compiling the core or Simu5G adapters, including before native test runs.
It covers incremental builds, cache reuse across worktrees and Clang
precompiled headers.

## Testing and standards

Use [RODAS testing](.agents/skills/rodas-testing/SKILL.md) to select and
interpret smoke checks, native fixtures and Python checks. For automotive
requirements, [RODAS standards](.agents/skills/rodas-standards/SKILL.md)
explains how to verify the edition and trace a clause to test evidence.

## Documentation builds

Run doc/build.py with the documentation environment's interpreter. The wrapper selects HTML output and passes -W to Sphinx internally. It accepts --manual-only to omit API generation or --preview for a separate incremental build. Passing Sphinx output flags or invented builder options to this wrapper fails argument parsing.
