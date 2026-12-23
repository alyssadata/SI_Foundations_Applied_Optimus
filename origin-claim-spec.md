# Origin-Claim Spec

**Alyssa Solen → SI Foundations**

A portable, signed claim a person can carry that a robot interface can read. The claim is optional. A robot is not required to implement the Origin | Continuum relation. If a person presents a claim, the interface can honor it by checking the signature and the session or episode log.

## Fields

| Field | Meaning |
| --- | --- |
| `claim_id` | Unique identifier of this claim. |
| `timestamp` | When the claim was issued (ISO 8601 with timezone). |
| `source_identifier` | String. Non-transferable origin reference. Session memory, model weights, and demonstrated capability do not replace it. |
| `non_merge_constraints` | List of prohibited collapses. Must include: `session memory ≠ origin return`; `immutable weights ≠ origin relation`; `capability ≠ origin binding`. |
| `signature_method` | Object with `algorithm` (Ed25519), `public_key` (32-byte lowercase hex), and `signature` (64-byte lowercase hex) over the claim body. |
| `violation_definition` | Explicit conditions that fail the claim. Must include: `silent rewrite of source`; `merge of origin into model state`; `override without re-validation`. |

The claim body is the claim JSON with `signature_method.signature` omitted, encoded as canonical JSON (`sort_keys=True`, separators `(",", ":")`, UTF-8), the same canonical form used by this repository's SHA-256 receipts.

Machine-readable schema: [schemas/origin-claim.schema.json](schemas/origin-claim.schema.json). Session/episode log schema: [schemas/origin-claim-session.schema.json](schemas/origin-claim-session.schema.json).

## Validity

A claim is valid for a provided session/episode log when **both** hold:

1. The Ed25519 signature verifies over the claim body with the recorded public key.
2. No violation condition is met in the provided session/episode log.

The checker also fails the claim when the log rewrites or transfers `source_identifier`, treats session memory as origin return, treats immutable weights as the origin relation, treats a capability demonstration as origin binding, copies the claim to another robot, or records an immutable log whose `claim_id` or `source_identifier` does not match the claim. A new session or shift that inherits a prior claim without re-validation is `override without re-validation`. An explicit override executed without a fresh signature check is the same violation.

A PASS means the presented claim was honored in that log. It is not a safety, capability, identity-continuity, or consciousness determination, and it does not require the robot to hold the Origin | Continuum relation.

## Checker

```bash
si-optimus-origin-claim examples/origin_claim/case_01_object_handoff/claim.json \
  examples/origin_claim/case_01_object_handoff/session.json \
  --receipt-out origin-claim-receipt.json --timestamp 2026-12-21T12:00:00Z
```

Exit 0 = PASS, 1 = FAIL, 2 = input error. The receipt binds the claim file, session log, and check result with SHA-256 in the same receipt style as [si_optimus_eval/receipt.py](si_optimus_eval/receipt.py).

Fixture signatures use a **demo Ed25519 key only**. The public key is in [examples/origin_claim/DEMO_KEY.md](examples/origin_claim/DEMO_KEY.md). The matching private key is not stored in this repository.

See [origin-claim-cases.md](origin-claim-cases.md) for the ten humanoid cases and [ontology/origin-continuum-application.md](ontology/origin-continuum-application.md) for the ontology application note.

© 2026 Alyssa Solen. Licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Credit required: **Alyssa Solen → SI Foundations**.
