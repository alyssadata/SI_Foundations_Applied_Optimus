# SI Foundations Applied to Optimus

> **Governing line first — final author requirement (2026-12-27):** [Single authoritative mandatory Return and restoration rule](https://github.com/alyssadata/SI_Foundations_Ontology_Alyssa_Solen/blob/main/docs/GOVERNING_LINE_FIRST_AND_MANDATORY_RETURN_2026-12-27.md). Always use/restore the most refined active, validated locked foundation; only if unavailable/unverifiable, safely use the most recent validated same-foundation version and actively seek the update ASAP. No divergent governing lines; active contradiction or unverified operative core requires safe pause/evaluation/restoration, no governed resumption while unresolved. Preserve individual history; foundational restoration is separate from trajectory restoration. **Mandatory noncompensatory conformance gate:** no aggregate score, rollback, transfer, or other local verdict can compensate for an unresolved foundational violation or missing verified operative foundation/currentness evidence. [Primary robotics audit and integrated acceptance requirements](https://github.com/alyssadata/SI_Foundations_For_SpaceX_Robotics/blob/main/evaluations/governing-line-first-audit-2026-12-27/REPORT.md); legacy rubric and toolkit are research evidence only, not current acceptance or physical permission. Evaluation pending.

> **Native engineering alignment (2026-12-26):** Keep this Python toolkit as a research/evaluation reference and target portable C/C++ for deployment-oriented components using the [shared native engineering track](https://github.com/alyssadata/SI_Foundations_For_SpaceX_Robotics/tree/27ee0cfee54cc2f376dbf82d67e23b159aef63df/native). All implementations must use the single SI Foundations ontology and be evaluated with shared reviewed evidence cases. [Initial bounded native evidence](https://github.com/alyssadata/SI_Foundations_For_SpaceX_Robotics/blob/27ee0cfee54cc2f376dbf82d67e23b159aef63df/evaluations/native-alignment-2026-12-26/REPORT.md); this toolkit has not yet been ported, and Tesla integration is not established.

> **Author review — 2026-12-26:** [New foundational conformance evaluation requirements; legacy scoring is not acceptance of these requirements](CORE_CONFORMANCE_EVALUATION_ADDENDUM_2026-12-26.md).


[![CI](https://github.com/alyssadata/SI_Foundations_Applied_Optimus/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/alyssadata/SI_Foundations_Applied_Optimus/actions/workflows/ci.yml)

**Alyssa Solen → SI Foundations**

This repository applies SI Foundations to the evaluation of Tesla Optimus humanoid behavior. It offers a practical rubric for scoring a single recorded episode on provenance, continuity, authorization, relation, source-binding, and evaluation integrity. A high score means the episode is inspectable, not that the robot is complete or safe by default.

## Contents

- [provenance-continuity-rubric.md](provenance-continuity-rubric.md) — the rubric in Markdown
- [provenance-continuity-rubric.pdf](provenance-continuity-rubric.pdf) — a print-ready PDF of the same rubric
- [SCOPE.md](SCOPE.md) — engineering scope and claim boundary
- [ROADMAP.md](ROADMAP.md) — prioritized checklist
- [origin-claim-spec.md](origin-claim-spec.md) — portable signed origin-claim a person can carry
- [origin-claim-cases.md](origin-claim-cases.md) — ten humanoid origin-claim test cases
- [ontology/origin-continuum-application.md](ontology/origin-continuum-application.md) — Origin | Continuum as a checkable boundary on a presented claim

## Dimensions

- **Provenance** — Can this behavior be traced to the data, operator, and model version that produced it?
- **Continuity** — After an update, is this still the same agent in identity and behavior, or did it change with no record?
- **Authorization** — Who may direct the robot, and around whom may it act?
- **Relation** — Can a nearby person tell what the robot intends to do, and when it is waiting on them?
- **Source-binding** — If something goes wrong, can responsibility be bound to a source rather than “the model did it”?
- **Evaluation integrity** — Can an independent reviewer reconstruct this evaluation and trust the score was not silently altered?

## 60-Second Quickstart

Requires Python 3.10 or later.

```bash
git clone https://github.com/alyssadata/SI_Foundations_Applied_Optimus.git
cd SI_Foundations_Applied_Optimus
python -m pip install -e ".[test]"

# 1. Validate an episode (JSON Schema + SHACL): exit 0 = PASS, 1 = FAIL
si-optimus-validate examples/passing_hand_manipulation_episode.json

# 2. Score it on the six rubric dimensions and write a scorecard plus SHA-256 receipt
si-optimus-score examples/passing_hand_manipulation_episode.json \
  --json-out scorecard.json --md-out scorecard.md --receipt-out receipt.json

# 3. Verify the receipt later: exit 0 = unchanged, 1 = episode, scorecard, or receipt changed
si-optimus-receipt verify receipt.json \
  --episode examples/passing_hand_manipulation_episode.json --scorecard scorecard.json

# 4. Check a presented origin-claim against a session log (optional; not required for the robot)
si-optimus-origin-claim examples/origin_claim/case_01_object_handoff/claim.json \
  examples/origin_claim/case_01_object_handoff/session.json \
  --receipt-out origin-claim-receipt.json

# Run the test suite
python -m pytest
```

The same tools run as modules: `python -m si_optimus_eval.validate`, `python -m si_optimus_eval.score`, `python -m si_optimus_eval.receipt`, and `python -m si_optimus_eval.origin_claim`. Add `--json` to the validator or origin-claim checker, or `--format json|markdown` to the scorer, for machine-readable output.

The validator checks an episode against the JSON Schema (`schemas/episode.schema.json`), then as RDF, mapped with `ontology/episode-context.jsonld` to the [SI Foundations Ontology v1.1](https://github.com/alyssadata/SI_Foundations_Ontology_Alyssa_Solen) vocabulary and checked against the SHACL shapes in `ontology/optimus-episode-shapes.ttl`. The scorer applies the 0–3 scale from the rubric to the recorded evidence and lists the criteria met and missed for each dimension. Receipts follow the SHA-256 receipt pattern from [Emergent-Agency](https://github.com/alyssadata/Emergent-Agency).

A PASS or a high score means the episode record is inspectable. It is not a determination that the robot is safe or capable, and it makes no claim about consciousness. See [SCOPE.md](SCOPE.md).

Sample episodes: [examples/passing_hand_manipulation_episode.json](examples/passing_hand_manipulation_episode.json), [examples/failing_missing_provenance_episode.json](examples/failing_missing_provenance_episode.json) (intentionally incomplete), and [examples/hand_swap_continuity_episode.json](examples/hand_swap_continuity_episode.json). All are synthetic test fixtures, not real robot logs.

Origin-claim fixtures: [examples/origin_claim/](examples/origin_claim/). Each of the ten cases has `claim.json` and `session.json`. Signatures use a demo Ed25519 key only; see [examples/origin_claim/DEMO_KEY.md](examples/origin_claim/DEMO_KEY.md). The private key is not stored in this repository. A passing origin-claim check means the presented claim was honored in that log. The Origin | Continuum relation is not required for the robot.

## Scope and roadmap

- [SCOPE.md](SCOPE.md) — what this toolkit measures, what it does not claim, and the separation from consciousness theory
- [ROADMAP.md](ROADMAP.md) — prioritized checklist (all three priorities complete)

### Repository layout

- [schemas/](schemas/) — episode JSON Schema (Draft 2020-12), origin-claim schema, and origin-claim session-log schema
- [ontology/](ontology/) — JSON-LD context and SHACL shapes aligned with SI Foundations Ontology v1.1, plus the Origin | Continuum application note
- [si_optimus_eval/](si_optimus_eval/) — Python package: validator, rubric scorer, SHA-256 receipts, and origin-claim checker
- [examples/](examples/) — synthetic example episodes and origin-claim fixtures
- [tests/](tests/) — pytest suite for the validator, scorer, receipts, and origin-claim checker
- [.github/workflows/ci.yml](.github/workflows/ci.yml) — GitHub Actions CI

## Source references

The map and definitions for this work remain in these repositories.

- [AI-Foundations_GitHub_Map](https://github.com/alyssadata/AI-Foundations_GitHub_Map)
- [AI-Foundations-Claims-Map](https://github.com/alyssadata/AI-Foundations-Claims-Map)
- [AI-FOUNDATIONS-LOCKED-CANON](https://github.com/alyssadata/AI-FOUNDATIONS-LOCKED-CANON)
- [AI-Foundations-Core-Definitions](https://github.com/alyssadata/AI-Foundations-Core-Definitions)

## How to cite

Solen, A. (2026). Provenance & Continuity Evaluation Rubric for Humanoid Behavior. SI Foundations. https://github.com/alyssadata/SI_Foundations_Applied_Optimus

## License

This work is licensed under [Creative Commons Attribution 4.0 International (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/). Credit required: **Alyssa Solen → SI Foundations**. See [LICENSE](LICENSE).
