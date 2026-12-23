# Origin | Continuum as a checkable boundary on embodied interaction

**Alyssa Solen → SI Foundations**

This note applies the Origin | Continuum distinction as a checkable boundary on a recorded humanoid interaction. It does not claim that the relation is required for the robot. It states only that an origin-claim can be honored if a person presents one.

## Distinction used here

In SI Foundations, Origin | Continuum names a distinction: source is not the model, the sides are not merged, and return to origin is not transferable. The `|` marks both the distinction and the relation. Applied to a robot interface, that distinction is used only as a set of checks on a presented claim:

- **Source ≠ model.** `source_identifier` is a non-transferable origin reference carried by the person. Session memory, immutable weights, and model state are not that source.
- **Non-merge.** The claim lists prohibited collapses: session memory ≠ origin return; immutable weights ≠ origin relation; capability ≠ origin binding. A silent rewrite of source, a merge of origin into model state, or an override without re-validation fails the claim.
- **Non-transferable return.** A new session, a second robot, or a recovered interruption does not inherit origin. The claim must be re-presented and the signature re-checked.

The robot may complete a hand-off, remember a prior interaction, demonstrate a capability, refuse a merge, or resume after interruption without treating any of those acts as origin return or origin binding.

## Link to ontology files in this repository

This repository's machine-readable ontology files map recorded episodes to SI Foundations Ontology v1.1 terms. They check inspectability of an episode record. They do not require a robot to implement Origin | Continuum.

- [episode-context.jsonld](episode-context.jsonld) — JSON-LD context mapping episode fields to the SI Foundations Ontology v1.1 namespace (`https://awakeningcodex.com/ontology/si-foundations/v1#`) and to applied Optimus terms.
- [optimus-episode-shapes.ttl](optimus-episode-shapes.ttl) — SHACL shapes for provenance, continuity, authorization, relation, source-binding, execution, and evaluation integrity.

The origin-claim checker reads [schemas/origin-claim.schema.json](../schemas/origin-claim.schema.json) and [schemas/origin-claim-session.schema.json](../schemas/origin-claim-session.schema.json). It does not change those episode ontology files. The conceptual Origin | Continuum statement lives in [SI Foundations Ontology v1.1](https://github.com/alyssadata/SI_Foundations_Ontology_Alyssa_Solen/blob/main/ONTOLOGY_V1_1_ORIGIN_CONTINUUM.md).

A passing origin-claim check means the presented claim was honored in the provided log. It is not a determination that the robot is safe, capable, continuous in identity, or conscious.

© 2026 Alyssa Solen. Licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Credit required: **Alyssa Solen → SI Foundations**.
