# How RODAS verifies its models

<figure>

![A test instrument connected to a car’s controller shows two pulses on the upper trace and only one on the lower trace.](test-management.webp)

</figure>

A sender puts two valid frames on a Controller Area Network (CAN). The receiver’s application sees only the first. Did the second frame get lost on the bus, or did the receiver filter it out?

The distinction matters because a controller should acknowledge a valid frame even when its filter blocks delivery to the application. To tell what happened, you need to watch the controller as well as the application.

A **claim** states one behavior a test is intended to distinguish. To assess a result, find the test in [test status and quality](../../../tests/STATUS.md), then look up its path in the [claim register](../../../tests/quality/claims.csv). Read the observation and its limits alongside the verdict.

## Trace two CAN frames

A **fixture** combines a repeatable setup, a stimulus and checks on the outcome. The [CAN acceptance filter fixture](../../../tests/protocol/can/Iso11898AcceptanceFilter.test) connects a sender to a single receiver. The receiver uses the filter `0x200/0x7F0`. The mask ignores the lowest four bits, so `0x205` matches and `0x305` does not.

| Observation | Frame sent at 1 ms | Frame sent at 3 ms |
| --- | --- | --- |
| Identifier | `0x205` | `0x305` |
| Receiver passes the frame upward | Yes | No |
| Receiver contributes an acknowledgment | Yes | Yes |

The test observes `0x305` arriving at the receiver's medium access control (MAC) layer. It counts every upward delivery and checks that the only one carries `0x205`. This distinguishes filtering from a frame that never arrived.

The bus also reports which port contributed an acknowledgment. The test requires one contribution from the receiver between 1 and 3 ms and another between 3 and 5 ms. The two separate transmission windows and the single receiver let the test associate each contribution with a frame. With several receivers, a successful transmission alone would leave the identity of the acknowledging controller uncertain.

The same fixture therefore supports two different conclusions. Claim `can-012` protects the configured filter behavior. Claim `can-013` checks acknowledgment against ISO 11898-1:2024, clauses 6.6.14 and 6.5.4. The [CAN conformance notes](../evidence/model/can/conformance.md) explain the scope of the model.

## Choose where to observe the behavior

Pick a mistake the model could make. Where would you see a different result if it made that mistake?

- **Unit tests** isolate a calculation or encoding. For example, compare the [encoded message for a cyclist](../../../tests/unit/VamCodec_1.test) with independently supplied bytes. A round trip through two routines that share the same mistake can succeed.
- **Module and protocol tests** observe component outputs and exchanges between participants. Check identities and event order when a later event must belong to a particular request.
- **Integration and scenario checks** connect several models. The [dynamic host test](../../../tests/misc/sumo/SumoDynamicHost.test) follows one broadcast across host removal. The [traffic awareness checker](../../../examples/automotive/awareness/check.py) compares warning times and captured messages with vehicle observations.
- **Interoperability checks** distinguish replaying stored peer messages from exchanging fresh messages with another implementation. The [Vanetza driver](../../../tests/protocol/itsg5/vanetza-interoperability.md) describes both paths.

## Review a claim independently

![A requirement leads to a fixture, independent review, execution and controls, recorded evidence and suite review. A missed fault or an overstatement sends the test and claim back for revision.](test-lifecycle.svg)

In a **black-box review**, the reviewer works from the test, its configuration, test-side helpers and applicable references. Withhold the model implementation, the proposed fix and earlier verdicts so the reviewer can form an independent expectation.

Assign one fresh reviewer per new, renamed or edited test file. A change to the claims alone also needs review. Supply the exact version the reviewer will assess.

Ask the reviewer to derive the stimulus, observation and failure condition **before** reading the proposed claims. Then ask what incorrect behavior could still pass. If a counterexample survives, strengthen the test or narrow the claim. Have the reviewer verify the final version. The [review procedure](../../../tests/quality/README.md#review-a-change) explains how to select a reviewer and record the result.

### Interpret the verdict

| Claim verdict | What the reader can conclude |
| --- | --- |
| **Supported** | The observation directly checks a cited requirement for the tested role and inputs. Look for the edition and clause. |
| **Regression** | The test protects a model choice, integration contract or narrower observed behavior. |
| **Weak** | A known counterexample can pass. The claim needs a stronger check or a narrower scope. |
| **Unresolved** | Missing or conflicting reference material leaves the expected behavior open. The test can still protect the current model choice. |

The CAN example is **Mixed** because it contains both supported and regression claims. A weak claim takes precedence in the file classification, followed by an unresolved claim. Calculating standards coverage would also require an inventory of all applicable requirements.

For example, the [traffic signal timing test](../../../tests/protocol/itsg5/SpatemDissemination.test) checks the value RODAS encodes for an event exactly one hour away. Claim `radio-084` protects that choice as a regression. The cited definition specifies the value for times *beyond* one hour. Whether it also applies at equality remains [an open question](../../../tests/STATUS.md#open-claims) under `radio-NV01`.

## Challenge a passing run

A **negative control** introduces a known fault in a disposable copy. Require the intended diagnostic. A compilation error or an unrelated timeout tells you nothing about the comparison under study.

The [twelfth review](../../../tests/reports/black-box/12/controls.md) illustrates three ways a passing result can hide a missing observation.

1. **A run was missing.** The [SUMO speed fixture](../../../tests/misc/sumo/SumoSpeedControl.test) requested 14 runs. Forcing only run 0 still produced the shared success message. The runner now checks the run numbers in order and requires the expected marker in each run. When reviewers kept all 14 runs but skipped the final checks in runs 12 and 13, the runner identified both omissions.
2. **The observation ended early.** Seeing one transmission by 2 ms leaves time for another before 3 ms. In the [CAN timing control](../../../tests/reports/black-box/11/guard-followup/README.md), stopping at 2,999 µs leaves the window open. At 3,000 µs the timers that close the window run before the simulation stops. The later audit found the same risk in two consecutive 20 ms checks for the absence of a packet. Both windows must finish.
3. **A comparison disappeared in release.** Delaying a host's send beyond the simulation limit caused the debug run to fail while release still printed success. The fixture now evaluates each required condition in both builds. It retains the debug `ASSERT` and throws a runtime error on failure in release. Keep operations that change state outside assertions.

The [follow-up report](../../../tests/reports/black-box/12/followup/README.md) records which altered cases failed and which boundary cases passed. A control demonstrates sensitivity to the particular fault introduced.

## Run and record a change

1. **Write the claim.** Give it a stable ID in the claim register. Specify the role, stimulus, expected result, reference and observation that would distinguish a failure.
2. **Run the fixture.** Follow the [build and test instructions](../../../tests/README.md#native-fixtures). With the matching libraries built and the environment loaded, run the CAN example from the repository root in each mode.

   ```bash
   MODE=debug tests/run-test tests/protocol/can/Iso11898AcceptanceFilter.test
   MODE=release tests/run-test tests/protocol/can/Iso11898AcceptanceFilter.test
   ```

3. **Check the boundaries and finish the review.** Record the selected runs, inputs, seed, time limit and relevant controls. Run `python3 tests/quality/report.py` to identify pending reviews. Record the final reviewed fingerprint, observation and limitation in [reviews.csv](../../../tests/quality/reviews.csv). A fingerprint covers the test source and its claims. Review shared helper changes against the affected fixtures separately.
4. **Regenerate and verify.** Run the commands below, inspect the changes, then commit the test, claims, review and updated status together. Leave the initial baseline unchanged.

   ```bash
   python3 tests/quality/report.py --write
   make check-python
   ```

The [pre-push hook](../../../tests/quality/README.md#before-pushing) reads the outgoing commit, so a review that exists only in your working tree won’t count. The hook can find stale records and missing files. The independent reviewer decides whether the evidence supports the claim.

### Read a continuous integration result

Check the [GitHub Actions selection](../../../tests/README.md#continuous-integration) before interpreting a green continuous integration (CI) run. Ordinary pushes to main and pull requests run Python checks, smoke scenarios and focused native fixtures with stock INET. The weekly job and manual runs with the extended option use extended INET and select every native fixture in debug and release. A separate scenario campaign or a live peer exchange needs its own execution record.

## Keep the evidence traceable

The [status page](../../../tests/STATUS.md) combines dated execution records with generated classifications. Use the [review history](../../../tests/reports/README.md) to trace a finding to the test version that exposed it and the follow-up that challenged the correction. A suite-wide audit can reveal a problem shared by many fixtures. Each changed file still needs its own review.

For a new suite review, put the report, input hashes, assessment tables and small reproduction scripts under `tests/reports/black-box/NN/`. Record the revision and environment. Add corrections in a follow-up directory, link both reports from the index and update the dated evidence above the generated section of `tests/STATUS.md`. Keep local working notes in `audit/` and generated runs in `out/`. Explain lasting protocol decisions in `doc/project/evidence/`.

## Try a second receiver

Suppose a third controller joins the bus and the sender still reports two
successful transmissions. Can you infer that the original receiver
acknowledged both frames?

No. Either receiver could have acknowledged the second frame. Keep the
port identity in the observation and check the contribution from the
original receiver in each transmission window. Next, consider what else
a passing result could conceal if you kept only the sender's counters.
