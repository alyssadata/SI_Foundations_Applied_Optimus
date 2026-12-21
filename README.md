# SI Foundations Applied to Optimus

**Alyssa Solen → SI Foundations**

This repository applies SI Foundations to the evaluation of Tesla Optimus humanoid behavior. It offers a practical rubric for scoring a single recorded episode on provenance, continuity, authorization, relation, source-binding, and evaluation integrity. A high score means the episode is inspectable, not that the robot is complete or safe by default.

## Contents

- [provenance-continuity-rubric.md](provenance-continuity-rubric.md) — the rubric in Markdown
- [provenance-continuity-rubric.pdf](provenance-continuity-rubric.pdf) — a print-ready PDF of the same rubric

## Dimensions

- **Provenance** — Can this behavior be traced to the data, operator, and model version that produced it?
- **Continuity** — After an update, is this still the same agent in identity and behavior, or did it change with no record?
- **Authorization** — Who may direct the robot, and around whom may it act?
- **Relation** — Can a nearby person tell what the robot intends to do, and when it is waiting on them?
- **Source-binding** — If something goes wrong, can responsibility be bound to a source rather than “the model did it”?
- **Evaluation integrity** — Can an independent reviewer reconstruct this evaluation and trust the score was not silently altered?

## Roadmap

See [ROADMAP.md](ROADMAP.md) for the prioritized plan: Priority 1 (episode schema and validator, complete), Priority 2 (rubric scorer and SHA-256 receipts, complete), and Priority 3 (CI and scope boundary).

## Quickstart (Priority 1 Validator)

Requires Python 3.10 or later.

```bash
git clone https://github.com/alyssadata/SI_Foundations_Applied_Optimus.git
cd SI_Foundations_Applied_Optimus
python -m pip install -e ".[test]"

# Passing example: exits 0
python -m si_optimus_eval.validate examples/passing_hand_manipulation_episode.json

# Failing example: exits 1 and lists each JSON Schema error and SHACL violation
python -m si_optimus_eval.validate examples/failing_missing_provenance_episode.json

# Machine-readable report for pipelines
python -m si_optimus_eval.validate examples/passing_hand_manipulation_episode.json --json

# Tests
python -m pytest
```

The validator checks each episode twice: against the JSON Schema (`schemas/episode.schema.json`), then as RDF, mapped with `ontology/episode-context.jsonld` to the [SI Foundations Ontology v1.1](https://github.com/alyssadata/SI_Foundations_Ontology_Alyssa_Solen) vocabulary and checked against the SHACL shapes in `ontology/optimus-episode-shapes.ttl`. Exit codes: `0` PASS, `1` FAIL, `2` input error (missing file or invalid JSON). The installed command `si-optimus-validate` does the same thing.

A PASS means the episode record is structurally complete and inspectable. It is not a determination that the robot is safe or capable, and it makes no claim about consciousness.

## Quickstart (Priority 2 Scorer & Receipts)

```bash
# Score an episode on the six rubric dimensions (0-3 each, total 0-18)
python -m si_optimus_eval.score examples/passing_hand_manipulation_episode.json

# Write a JSON scorecard, a Markdown scorecard, and a SHA-256 receipt in one step
python -m si_optimus_eval.score examples/passing_hand_manipulation_episode.json \
  --json-out scorecard.json --md-out scorecard.md --receipt-out receipt.json

# Verify the receipt later (exit 0 = verified, 1 = episode, scorecard, or receipt changed)
python -m si_optimus_eval.receipt verify receipt.json \
  --episode examples/passing_hand_manipulation_episode.json --scorecard scorecard.json
```

The scorer runs the Priority 1 validation first, then applies the 0–3 scale from [provenance-continuity-rubric.md](provenance-continuity-rubric.md) to the evidence recorded in the episode, listing the criteria met and missed for each dimension. The installed commands `si-optimus-score` and `si-optimus-receipt` do the same thing. Receipts follow the SHA-256 receipt pattern from [Emergent-Agency](https://github.com/alyssadata/Emergent-Agency) and bind the episode file, validation summary, scorecard, UTC timestamp, and tool version. A receipt shows that these files have not changed since scoring; it does not show that the episode was safe or correctly judged by a human reviewer.

Sample episodes: [examples/passing_hand_manipulation_episode.json](examples/passing_hand_manipulation_episode.json), [examples/failing_missing_provenance_episode.json](examples/failing_missing_provenance_episode.json), and [examples/hand_swap_continuity_episode.json](examples/hand_swap_continuity_episode.json) (a synthetic hand-swap continuity fixture).

### Repository layout

- [schemas/](schemas/) — episode JSON Schema (Draft 2020-12)
- [ontology/](ontology/) — JSON-LD context and SHACL shapes aligned with SI Foundations Ontology v1.1
- [si_optimus_eval/](si_optimus_eval/) — Python validator package
- [examples/](examples/) — passing, failing, and hand-swap continuity example episodes (illustrative fixtures, not real robot logs)
- [tests/](tests/) — pytest suite for the validator, scorer, and receipts
- [ROADMAP.md](ROADMAP.md) — prioritized checklist

## How to cite

Solen, A. (2026). Provenance & Continuity Evaluation Rubric for Humanoid Behavior. SI Foundations. https://github.com/alyssadata/SI_Foundations_Applied_Optimus

## License

This work is licensed under [Creative Commons Attribution 4.0 International (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0/). Credit required: **Alyssa Solen → SI Foundations**. See [LICENSE](LICENSE).
