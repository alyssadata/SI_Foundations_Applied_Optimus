# Roadmap — SI Foundations Applied Optimus

> **Governing line first — final author requirement (2026-12-27):** [Single authoritative mandatory Return and restoration rule](https://github.com/alyssadata/SI_Foundations_Ontology_Alyssa_Solen/blob/main/docs/GOVERNING_LINE_FIRST_AND_MANDATORY_RETURN_2026-12-27.md). Always use/restore the most refined active, validated locked foundation; only if unavailable/unverifiable, safely use the most recent validated same-foundation version and actively seek the update ASAP. No divergent governing lines; active contradiction or unverified operative core requires safe pause/evaluation/restoration, no governed resumption while unresolved. Preserve individual history; foundational restoration is separate from trajectory restoration. **Mandatory noncompensatory conformance gate:** no aggregate score, rollback, transfer, or other local verdict can compensate for an unresolved foundational violation or missing verified operative foundation/currentness evidence. [Primary robotics audit and integrated acceptance requirements](https://github.com/alyssadata/SI_Foundations_For_SpaceX_Robotics/blob/main/evaluations/governing-line-first-audit-2026-12-27/REPORT.md); legacy rubric and toolkit are research evidence only, not current acceptance or physical permission. Evaluation pending.

> **Native engineering alignment (2026-12-26):** Keep this Python toolkit as a research/evaluation reference and target portable C/C++ for deployment-oriented components using the [shared native engineering track](https://github.com/alyssadata/SI_Foundations_For_SpaceX_Robotics/tree/27ee0cfee54cc2f376dbf82d67e23b159aef63df/native). All implementations must use the single SI Foundations ontology and be evaluated with shared reviewed evidence cases. [Initial bounded native evidence](https://github.com/alyssadata/SI_Foundations_For_SpaceX_Robotics/blob/27ee0cfee54cc2f376dbf82d67e23b159aef63df/evaluations/native-alignment-2026-12-26/REPORT.md); this toolkit has not yet been ported, and Tesla integration is not established.

> **Author review — 2026-12-26:** [New foundational conformance evaluation requirements; legacy scoring is not acceptance of these requirements](CORE_CONFORMANCE_EVALUATION_ADDENDUM_2026-12-26.md).


**Alyssa Solen → SI Foundations**

Goal: turn the [Provenance & Continuity Evaluation Rubric](provenance-continuity-rubric.md) into a runnable, machine-checkable evaluation toolkit for embodied humanoid episodes (Tesla Optimus and comparable humanoid robots), so an engineer can clone the repo and check a recorded episode in one command.

The three priorities below are tracked as GitHub Issues.

## Priority 1 — Machine-Checkable Episode Schema & Validator

- [x] **Embodied episode schema** ([schemas/episode.schema.json](schemas/episode.schema.json)): JSON Schema Draft 2020-12 for a recorded episode, aligned with all six rubric dimensions (provenance, continuity, authorization, relation, source-binding, evaluation integrity), with robotics fields for planner/model version and hash, hand/actuator hardware build, serial and revision, firmware, prior build and continuity record, operator authorization, bystander zone, task steps, unscripted flag, mid-task perturbations, intent signals, responsible source, and evaluation-integrity metadata.
- [x] **Ontology-to-SHACL bridge** ([ontology/episode-context.jsonld](ontology/episode-context.jsonld), [ontology/optimus-episode-shapes.ttl](ontology/optimus-episode-shapes.ttl)): JSON-LD context mapping episode fields to the [SI_Foundations_Ontology_Alyssa_Solen](https://github.com/alyssadata/SI_Foundations_Ontology_Alyssa_Solen) v1.1 namespace (`https://awakeningcodex.com/ontology/si-foundations/v1#`), plus SHACL shapes for provenance, continuity, authorization, relation, source-binding, execution/perturbations, and evaluation integrity.
- [x] **Runnable CLI validator** ([si_optimus_eval/validate.py](si_optimus_eval/validate.py)): `python -m si_optimus_eval.validate <episode.json>` or `si-optimus-validate`; runs JSON Schema and SHACL, prints a PASS/FAIL report with exact errors and violations, supports `--json`; exit 0 = PASS, 1 = FAIL, 2 = input error.
- [x] **Examples and tests**: [examples/passing_hand_manipulation_episode.json](examples/passing_hand_manipulation_episode.json), [examples/failing_missing_provenance_episode.json](examples/failing_missing_provenance_episode.json), [tests/test_validator.py](tests/test_validator.py).

## Priority 2 — Anti-"Demo Theater" Scorer & Receipts

- [x] **Automated 6-dimension rubric scorer** ([si_optimus_eval/score.py](si_optimus_eval/score.py), `si-optimus-score`): turn the rubric's 0–3 scale per dimension into code that scores an episode log and outputs a JSON + Markdown scorecard (total 0–18).
- [x] **Tamper-evident SHA-256 receipts** ([si_optimus_eval/receipt.py](si_optimus_eval/receipt.py), `si-optimus-receipt create|verify`): adapt the verification-receipt pattern from [Emergent-Agency](https://github.com/alyssadata/Emergent-Agency) so every evaluated run has a verifiable hash and audit log.
- [x] **Three concrete test episodes**: (1) a passing unscripted multi-step hand-manipulation run (RC-car battery-box style) — [examples/passing_hand_manipulation_episode.json](examples/passing_hand_manipulation_episode.json), (2) a failing staged/incomplete run missing provenance or perturbation logs — [examples/failing_missing_provenance_episode.json](examples/failing_missing_provenance_episode.json), and (3) a firmware-update / hand-swap continuity check — [examples/hand_swap_continuity_episode.json](examples/hand_swap_continuity_episode.json) (synthetic test fixture).

## Priority 3 — Engineer-Ready Packaging & CI

- [x] **GitHub Actions CI** ([.github/workflows/ci.yml](.github/workflows/ci.yml)): run the validator, scorer, and receipt checks on every commit and pull request, with a status badge on the README.
- [x] **60-second Quickstart + Scope Boundary**: a tight README quickstart so an engineer can run it in one command, plus [SCOPE.md](SCOPE.md) separating these measurable engineering checks from consciousness theory.

## License

CC BY 4.0. Credit required: **Alyssa Solen → SI Foundations**. See [LICENSE](LICENSE).
