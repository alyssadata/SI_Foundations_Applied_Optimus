# Scope

> **Author review — 2026-12-26:** [New foundational conformance evaluation requirements; legacy scoring is not acceptance of these requirements](CORE_CONFORMANCE_EVALUATION_ADDENDUM_2026-12-26.md).


**Alyssa Solen → SI Foundations**

This document defines what the SI Foundations Applied Optimus toolkit measures, what it does not claim, and how its sample data should be read. It follows the scope discipline used in [SI_Foundations_Ontology_Alyssa_Solen/docs/SCOPE.md](https://github.com/alyssadata/SI_Foundations_Ontology_Alyssa_Solen/blob/main/docs/SCOPE.md): state the boundary explicitly, and do not let a passing check be read as more than it checks.

## Purpose

The toolkit turns the [Provenance & Continuity Evaluation Rubric for Humanoid Behavior](provenance-continuity-rubric.md) into machine-checkable engineering checks for one recorded episode of humanoid robot behavior. It is an evaluation and record-keeping aid for engineering, QA, and review teams.

## What this toolkit measures

All checks operate on the evidence recorded in an episode file.

- **Inspectability** — whether an episode record is complete enough for an independent reviewer to reconstruct what happened, from what, under whose authority, and with what evidence. A PASS from the validator, or a high rubric score, means inspectable.
- **Provenance** — whether the behavior can be traced to recorded dataset IDs, operator or teleoperation ID, planner/model and firmware versions and artifact hashes, hand hardware build, timestamp, and site.
- **Continuity tracking across updates and hardware swaps** — whether a model, firmware, sim-to-real, or hand-module change records the prior build, a version manifest, pre/post evaluation references, declared deltas, identity bound to the version, and rollback status.
- **Operator authorization** — whether the record names who authorized the run, the written policy, logged accepted and rejected commands, the bystander zone, and emergency-stop holders.
- **Human-legible intent cues** — whether recorded intent signals (gaze, gesture, stance, light, speech, display) are present, task-level, and timed before contact or path crossing, and whether a person could decline or pause.
- **Source-binding** — whether responsibility for the deployment is bound to a named accountable role and responsible person or organization, with a deployment record, incident record, and escalation path.
- **Evaluation integrity and tamper-evident receipts** — whether protocol, frozen evaluation set, raw evidence with hashes, and change history are recorded, and whether SHA-256 receipts show that the episode, validation summary, and scorecard have not changed since scoring.
- **Origin-claim honor, if a claim is presented** — whether a portable signed origin-claim verifies and whether the provided session/episode log meets a violation condition (silent rewrite of source, merge of origin into model state, override without re-validation, and the listed non-merge constraints). This check is optional. The Origin | Continuum relation is not required for the robot.

## What this toolkit does not claim

- **It does not establish safety.** An inspectable record can still describe unsafe behavior. Safety assessment belongs to the responsible engineering and safety teams.
- **It does not establish physical capability or motor-control performance.** The toolkit does not measure dexterity, grasp success, actuator performance, or hand motor control, and it does not replace task benchmarks.
- **It does not establish identity continuity.** A complete continuity record shows that a change and its comparison were documented; it does not prove that the agent stayed the same.
- **It does not establish that a run was unscripted.** It checks whether the unscripted flag and perturbation records are present; it cannot detect staging that was never recorded.
- **It does not establish machine consciousness or subjective experience.** No result from this toolkit is evidence for or against consciousness.
- **It does not verify external artifacts.** Recorded hashes and IDs are checked for presence and format; the toolkit does not fetch or compare the underlying datasets, model files, logs, or video.
- **A receipt is not a correctness claim.** A receipt proves the files are unchanged since scoring; it does not prove the recorded evidence is true or that a human reviewer would score the episode the same way.
- **An origin-claim check does not require the Origin | Continuum relation.** If no claim is presented, the robot is not scored on that relation. A PASS means the presented claim was honored in the provided log.

## Separation from consciousness theory

This repository is limited to measurable engineering checks on recorded episodes. Alyssa Solen's theoretical work on consciousness and the structured self is maintained separately in [SI_Foundations_Consciousness_Structured_Self](https://github.com/alyssadata/SI_Foundations_Consciousness_Structured_Self). Nothing in that theoretical work is an input to, or a conclusion of, the validator, scorer, or receipts here, and nothing here supports or refutes it.

## Sample episodes

The files in [examples/](examples/) are **synthetic test fixtures**, not real Tesla or Optimus telemetry:

- [passing_hand_manipulation_episode.json](examples/passing_hand_manipulation_episode.json) — illustrative unscripted multi-step hand-manipulation record.
- [failing_missing_provenance_episode.json](examples/failing_missing_provenance_episode.json) — **intentionally incomplete** record used to show how failures are reported.
- [hand_swap_continuity_episode.json](examples/hand_swap_continuity_episode.json) — illustrative hand-module swap and planner-update continuity record.
- [examples/origin_claim/](examples/origin_claim/) — ten synthetic origin-claim session logs. Signatures use a demo Ed25519 key only ([DEMO_KEY.md](examples/origin_claim/DEMO_KEY.md)); the private key is not stored here.

Hardware serial numbers, operator IDs, and artifact hashes in these fixtures are invented for testing. Hashes are digests of fixture labels, not of real artifacts.

## License

CC BY 4.0. Credit required: **Alyssa Solen → SI Foundations**. See [LICENSE](LICENSE).
