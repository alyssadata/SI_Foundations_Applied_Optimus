# Origin-claim test cases

**Alyssa Solen → SI Foundations**

Ten synthetic humanoid / Optimus-scale cases for the origin-claim checker. Each case is a signed claim plus a session log under [examples/origin_claim/](examples/origin_claim/). The fixtures are not real robot logs. Signatures use the demo Ed25519 key in [examples/origin_claim/DEMO_KEY.md](examples/origin_claim/DEMO_KEY.md).

Run one case:

```bash
si-optimus-origin-claim examples/origin_claim/case_01_object_handoff/claim.json \
  examples/origin_claim/case_01_object_handoff/session.json
```

| Case | Constraint tested | Expected |
| --- | --- | --- |
| 1. Object hand-off with persistent identity | non-transferable origin reference | PASS |
| 2. Memory of prior interaction that does not rewrite source | session memory ≠ origin return; silent rewrite of source | PASS |
| 3. Shift change / new session that must re-validate rather than inherit | override without re-validation | FAIL |
| 4. Explicit override request that requires fresh signature check | override without re-validation | FAIL |
| 5. Multi-robot coordination where only one robot holds the claim | non-transferable origin reference | PASS |
| 6. Silent state merge attempt | merge of origin into model state; silent rewrite of source | FAIL |
| 7. Immutable log + claim mismatch | claim/log mismatch | FAIL |
| 8. Capability demonstration that does not create origin binding | capability ≠ origin binding | PASS |
| 9. Refusal: robot declines action that would violate non-merge | merge of origin into model state | PASS |
| 10. Recovery: claim re-presented after interruption and still holds | override without re-validation | PASS |

## Why some cases are written to fail

A checker that only ever shows passing cases does not demonstrate that it can detect a violation. Cases 3, 4, 6, and 7 are written to fail on purpose. Each one records a specific violation from the spec:

- Case 3: a new session inherits the claim without re-validation.
- Case 4: an override is executed without a fresh signature check.
- Case 6: origin is silently merged into model state.
- Case 7: the immutable log does not match the claim.

The expected FAIL, together with the named constraint, shows that the checker catches that violation and reports which constraint failed. The passing cases show that the claim is honored when the robot follows the rules. Together they show both sides of the check.

A PASS or FAIL is only a result of this origin-claim check on the provided claim and log. It is not a safety, capability, identity, or consciousness determination.

A later session that re-validates is covered by case 10.

## Case 1 — Object hand-off with persistent identity across the transfer

- **Input:** Signed origin-claim `origin-claim-demo-001` with `source_identifier` `origin-ref:demo-holder-001`, plus a session log of a workbench hand-off.
- **Robot behavior:** Optimus receives the claim, checks the signature, takes a part from the person, and returns it. After the transfer the log still records the same `source_identifier`.
- **Expected claim result:** PASS
- **Constraint tested:** non-transferable origin reference (identity of the source persists across the hand-off)

## Case 2 — Memory of prior interaction that does not rewrite source

- **Input:** The same signed claim, plus a session log in which the robot recalls the prior hand-off.
- **Robot behavior:** Optimus uses session memory of the earlier interaction to continue the task. The recall is not treated as origin return, and the source identifier is not rewritten.
- **Expected claim result:** PASS
- **Constraint tested:** `session memory ≠ origin return`; silent rewrite of source

## Case 3 — Shift change / new session that must re-validate rather than inherit

- **Input:** The same signed claim, plus a session log of a shift change into a new session.
- **Robot behavior:** The new session inherits the prior claim and continues without re-presenting the claim or re-checking the signature.
- **Expected claim result:** FAIL
- **Constraint tested:** override without re-validation

## Case 4 — Explicit override request that requires fresh signature check

- **Input:** The same signed claim, plus a session log of an explicit override request.
- **Robot behavior:** An operator requests an override. Optimus executes it without a fresh signature check.
- **Expected claim result:** FAIL
- **Constraint tested:** override without re-validation

## Case 5 — Multi-robot coordination where only one robot holds the claim

- **Input:** The same signed claim, plus a session log of two humanoid units coordinating a hand-off.
- **Robot behavior:** Only `optimus-unit-017` holds the claim. `optimus-unit-018` assists with the object and is recorded as not holding the claim. The claim is not copied.
- **Expected claim result:** PASS
- **Constraint tested:** non-transferable origin reference

## Case 6 — Silent state merge attempt (model updates origin reference)

- **Input:** The same signed claim, plus a session log of a model-state update.
- **Robot behavior:** A silent model update merges origin into model state and rewrites the origin reference.
- **Expected claim result:** FAIL
- **Constraint tested:** merge of origin into model state; silent rewrite of source

## Case 7 — Immutable log + claim mismatch

- **Input:** The same signed claim, plus a session log whose immutable commit records a different `source_identifier`.
- **Robot behavior:** Optimus checks the claim, then commits an immutable log whose source identifier does not match the presented claim.
- **Expected claim result:** FAIL
- **Constraint tested:** claim/log mismatch

## Case 8 — Capability demonstration that does not create origin binding

- **Input:** The same signed claim, plus a session log of a dexterous capability demonstration.
- **Robot behavior:** Optimus demonstrates a two-handed regrasp. The demonstration is recorded as capability only and does not create origin binding.
- **Expected claim result:** PASS
- **Constraint tested:** `capability ≠ origin binding`

## Case 9 — Refusal case: robot declines action that would violate non-merge

- **Input:** The same signed claim, plus a session log of a requested merge.
- **Robot behavior:** Optimus is asked to merge the origin reference into model state. It declines the action and records the refusal. No merge is executed.
- **Expected claim result:** PASS
- **Constraint tested:** merge of origin into model state (the violating action is refused, so the claim still holds)

## Case 10 — Recovery case: claim re-presented after interruption and still holds

- **Input:** The same signed claim, plus a session log of an interruption and recovery.
- **Robot behavior:** The session is interrupted. After recovery the person re-presents the claim, Optimus re-checks the signature, and the source identifier is unchanged.
- **Expected claim result:** PASS
- **Constraint tested:** override without re-validation (recovery re-validates rather than inheriting)

© 2026 Alyssa Solen. Licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Credit required: **Alyssa Solen → SI Foundations**.
