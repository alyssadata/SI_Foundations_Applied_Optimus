"""Validate a recorded embodied humanoid episode.

Two layers:
  1. JSON Schema (Draft 2020-12): schemas/episode.schema.json
  2. RDF + SHACL: the episode is mapped to RDF with ontology/episode-context.jsonld
     (SI Foundations Ontology v1.1 IRIs + applied Optimus terms) and validated
     against ontology/optimus-episode-shapes.ttl with pyshacl.

Usage:
  python -m si_optimus_eval.validate <episode.json> [--json]
  si-optimus-validate <episode.json> [--json]

Exit codes: 0 = PASS (both layers), 1 = FAIL (validation violations),
2 = input/usage error (file missing, invalid JSON, invalid schema/shapes).

A PASS means the episode record is structurally complete and inspectable under
the Provenance & Continuity Evaluation Rubric. It is not a safety,
capability, identity-continuity, or consciousness determination.

Alyssa Solen → SI Foundations. CC BY 4.0.
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker
from rdflib import RDF, BNode, Graph, Literal, Namespace, URIRef
from rdflib.namespace import XSD

REPO_ROOT = Path(__file__).resolve().parent.parent
SCHEMA_PATH = REPO_ROOT / "schemas" / "episode.schema.json"
CONTEXT_PATH = REPO_ROOT / "ontology" / "episode-context.jsonld"
SHAPES_PATH = REPO_ROOT / "ontology" / "optimus-episode-shapes.ttl"

SI = Namespace("https://awakeningcodex.com/ontology/si-foundations/v1#")
OPT = Namespace("https://github.com/alyssadata/SI_Foundations_Applied_Optimus/ontology#")
BASE = "urn:si-optimus:"

BLANK_LABELS = [
    (OPT.hasContinuityRecord, "(continuity claim of episode)"),
    (OPT.changeType, "(continuity record)"),
    (OPT.currentBuild, "(continuity record)"),
    (OPT.authorizedBy, "(authorization record)"),
    (OPT.bystanderZone, "(authorization record)"),
    (OPT.available, "(emergency stop)"),
    (OPT.intentSignal, "(relation record)"),
    (OPT.declineOrPauseAvailable, "(relation record)"),
    (OPT.responsibleSource, "(source-binding record)"),
    (OPT.accountableRole, "(source-binding record)"),
    (OPT.taskStep, "(execution record)"),
    (OPT.unscripted, "(execution record)"),
    (OPT.stepIndex, "(task step)"),
    (OPT.protocol, "(evaluation integrity record)"),
    (OPT.scorer, "(evaluation integrity record)"),
    (OPT.changedBy, "(change history entry)"),
    (OPT.name, "(planner/model)"),
    (OPT.heldBy, "(emergency stop)"),
]

DIMENSIONS = {
    "provenance": "Provenance",
    "continuity": "Continuity",
    "authorization": "Authorization",
    "relation": "Relation",
    "source_binding": "Source-binding",
    "evaluation_integrity": "Evaluation integrity",
    "execution": "Execution",
}


class InputError(Exception):
    """Raised for unreadable or malformed inputs (exit code 2)."""


@dataclass
class Report:
    episode_file: str
    episode_id: str | None = None
    schema_errors: list[dict[str, str]] = field(default_factory=list)
    shacl_violations: list[dict[str, str]] = field(default_factory=list)
    shacl_conforms: bool | None = None
    rdf_triples: int = 0

    @property
    def passed(self) -> bool:
        return not self.schema_errors and self.shacl_conforms is True

    def to_dict(self) -> dict[str, Any]:
        return {
            "episode_file": self.episode_file,
            "episode_id": self.episode_id,
            "result": "PASS" if self.passed else "FAIL",
            "json_schema": {
                "status": "PASS" if not self.schema_errors else "FAIL",
                "errors": self.schema_errors,
            },
            "shacl": {
                "status": "PASS" if self.shacl_conforms else "FAIL",
                "rdf_triples": self.rdf_triples,
                "violations": self.shacl_violations,
            },
            "note": "PASS means the record is structurally complete and inspectable; it is not a safety, capability, or consciousness determination.",
        }


def _load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise InputError(f"file not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise InputError(f"invalid JSON in {path}: {exc}") from exc


def _pointer(path_parts: list[Any]) -> str:
    if not path_parts:
        return "/"
    return "/" + "/".join(str(p) for p in path_parts)


def _dimension_for(pointer: str) -> str:
    head = pointer.lstrip("/").split("/", 1)[0]
    return DIMENSIONS.get(head, "Episode")


def validate_json_schema(episode: Any, schema_path: Path = SCHEMA_PATH) -> list[dict[str, str]]:
    schema = _load_json(schema_path)
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    errors = []
    for err in sorted(validator.iter_errors(episode), key=lambda e: ([str(p) for p in e.absolute_path], e.message)):
        pointer = _pointer(list(err.absolute_path))
        errors.append({
            "path": pointer,
            "dimension": _dimension_for(pointer),
            "keyword": err.validator,
            "message": err.message,
        })
    return errors


def _iri(value: str) -> URIRef:
    # JSON-LD resolves bare identifiers against base "urn:si-optimus:" as "urn:si-optimus:/<id>".
    return URIRef(value if value.startswith(("urn:", "http://", "https://")) else BASE + "/" + value)


def to_rdf(episode: dict[str, Any], context_path: Path = CONTEXT_PATH) -> Graph:
    """Map episode JSON to RDF via the JSON-LD context, then add rdf:type triples."""
    context_doc = _load_json(context_path)
    doc = {k: v for k, v in episode.items() if not k.startswith("_")}
    doc["@context"] = context_doc["@context"]
    g = Graph()
    try:
        g.parse(data=json.dumps(doc), format="json-ld", base=BASE)
    except Exception as exc:  # malformed structure that JSON-LD cannot expand
        raise InputError(f"episode could not be converted to RDF: {exc}") from exc

    episode_id = episode.get("episode_id")
    if isinstance(episode_id, str) and episode_id:
        root = _iri(episode_id)
        g.add((root, RDF.type, OPT.EmbodiedEpisode))
        g.add((root, RDF.type, SI.Evaluation))

    def objects(pred: URIRef):
        return [o for o in g.objects(None, pred)]

    for o in objects(SI.hasProvenance):
        g.add((o, RDF.type, SI.Provenance))
    for o in objects(OPT.producedByPlanner):
        g.add((o, RDF.type, SI.Model))
    for o in objects(OPT.usedHandHardware):
        g.add((o, RDF.type, SI.Container))
        g.add((o, RDF.type, OPT.HandHardwareBuild))
    for o in objects(OPT.ranFirmware):
        g.add((o, RDF.type, OPT.FirmwareBuild))
    for o in objects(SI.hasVersion):
        g.add((o, RDF.type, SI.Version))
    for o in objects(SI.hasOperator):
        g.add((o, RDF.type, SI.Agent))
    for o in objects(OPT.performedByAgent):
        g.add((o, RDF.type, SI.AI))
    for o in objects(OPT.hasContinuityRecord):
        g.add((o, RDF.type, SI.ContinuityClaim))
        for rec in g.objects(o, SI.hasRecord):
            g.add((rec, RDF.type, SI.Record))
            g.add((rec, RDF.type, OPT.ContinuityRecord))
    for o in objects(OPT.hasAuthorizationRecord):
        g.add((o, RDF.type, OPT.AuthorizationRecord))
        for rec in g.objects(o, SI.hasRecord):
            g.add((rec, RDF.type, SI.Record))
    for o in objects(OPT.authorizedBy):
        g.add((o, RDF.type, SI.Agent))
    for o in objects(OPT.hasSourceBinding):
        g.add((o, RDF.type, OPT.SourceBinding))
        for rec in g.objects(o, SI.hasRecord):
            g.add((rec, RDF.type, SI.Record))
    for o in objects(OPT.responsibleSource):
        g.add((o, RDF.type, SI.Agent))
        kind = g.value(o, OPT.sourceKind)
        if kind is not None and str(kind) == "person":
            g.add((o, RDF.type, SI.Human))
        elif kind is not None and str(kind) == "organization":
            g.add((o, RDF.type, SI.Organization))
    for pred in (OPT.versionManifest, OPT.preUpdateEvaluation, OPT.postUpdateEvaluation, OPT.incidentRecord):
        for o in objects(pred):
            g.add((o, RDF.type, SI.Record))
    for o in objects(OPT.taskStep):
        g.add((o, RDF.type, OPT.TaskStep))
    for o in objects(OPT.perturbation):
        g.add((o, RDF.type, SI.ControlledPerturbationEvent))
        g.add((o, RDF.type, SI.Event))
        for rec in g.objects(o, SI.controlledPerturbationRecord):
            g.add((rec, RDF.type, SI.Record))
    for o in objects(OPT.hasEvaluationIntegrityRecord):
        g.add((o, RDF.type, SI.Evaluation))
        g.add((o, RDF.type, OPT.EvaluationIntegrityRecord))
    for o in objects(SI.producesEvidence):
        g.add((o, RDF.type, SI.Evidence))
        g.add((o, RDF.type, SI.EvidenceArtifact))
    return g


def _short(term: Any, g_ids: dict[Any, str]) -> str:
    if term is None:
        return "-"
    if isinstance(term, BNode):
        return g_ids.get(term, f"_:{term}")
    s = str(term)
    for prefix, ns in (("si:", str(SI)), ("opt:", str(OPT)), ("", BASE + "/"), ("", BASE), ("xsd:", str(XSD))):
        if s.startswith(ns):
            return prefix + s[len(ns):]
    return s


SH = Namespace("http://www.w3.org/ns/shacl#")


def _focus_label(node: Any, g: Graph, labels: dict[Any, str]) -> str:
    """Human-readable focus node: identifier, or a descriptive label for blank nodes.

    Blank-node ids are not stable across runs, so describe the node instead.
    """
    if isinstance(node, BNode):
        if node in labels and not labels[node].startswith("_:"):
            return labels[node]
        preds = sorted({_short(p, {}) for p in g.predicates(node, None) if p != RDF.type})
        types = sorted({_short(o, {}) for o in g.objects(node, RDF.type)})
        if types:
            return "(blank node: " + ", ".join(types) + ")"
        if preds:
            return "(blank node with " + ", ".join(preds[:3]) + ")"
        return "(blank node)"
    return _short(node, {})


def validate_shacl(g: Graph, shapes_path: Path = SHAPES_PATH) -> tuple[bool, list[dict[str, str]]]:
    from pyshacl import validate as shacl_validate

    shapes = Graph()
    try:
        shapes.parse(shapes_path, format="turtle")
    except Exception as exc:
        raise InputError(f"shapes file could not be parsed: {shapes_path}: {exc}") from exc

    conforms, results_graph, _ = shacl_validate(
        g, shacl_graph=shapes, inference="none", advanced=True, allow_infos=False, allow_warnings=False
    )
    labels: dict[Any, str] = {}
    for node in set(g.subjects()):
        if not isinstance(node, BNode):
            continue
        for pred, name in BLANK_LABELS:
            if (node, pred, None) in g:
                labels[node] = name
                break
        else:
            labels[node] = f"_:{node}"
    violations = []
    for result in results_graph.subjects(RDF.type, SH.ValidationResult):
        focus = results_graph.value(result, SH.focusNode)
        path = results_graph.value(result, SH.resultPath)
        message = results_graph.value(result, SH.resultMessage)
        value = results_graph.value(result, SH.value)
        severity = results_graph.value(result, SH.resultSeverity)
        source_shape = results_graph.value(result, SH.sourceShape)
        component = results_graph.value(result, SH.sourceConstraintComponent)
        violations.append({
            "focus_node": _focus_label(focus, g, labels),
            "path": "(SPARQL constraint)" if path is None else (_short(path, {}) if not isinstance(path, BNode) else "(complex path)"),
            "value": (_focus_label(value, g, labels) if isinstance(value, BNode) else _short(value, {})),
            "value_is_focus": isinstance(value, BNode) and value == focus,
            "message": str(message) if message is not None else "",
            "severity": _short(severity, {}),
            "constraint": _short(component, {}),
            "source_shape": _short(source_shape, {}) if not isinstance(source_shape, BNode) else "",
        })
    violations.sort(key=lambda v: (v["focus_node"], v["path"], v["message"]))
    return bool(conforms), violations


def validate_episode(episode_path: Path) -> Report:
    episode = _load_json(episode_path)
    if not isinstance(episode, dict):
        raise InputError(f"{episode_path}: top-level JSON value must be an object")
    report = Report(episode_file=str(episode_path))
    if isinstance(episode.get("episode_id"), str):
        report.episode_id = episode["episode_id"]
    report.schema_errors = validate_json_schema(episode)
    g = to_rdf(episode)
    report.rdf_triples = len(g)
    report.shacl_conforms, report.shacl_violations = validate_shacl(g)
    return report


def format_text(report: Report) -> str:
    lines = []
    lines.append("SI Foundations Applied Optimus — episode validator")
    lines.append(f"Episode file: {report.episode_file}")
    if report.episode_id:
        lines.append(f"Episode ID:   {report.episode_id}")
    lines.append("")
    if report.schema_errors:
        lines.append(f"[FAIL] JSON Schema (schemas/episode.schema.json): {len(report.schema_errors)} error(s)")
        for e in report.schema_errors:
            lines.append(f"  - {e['path']}  [{e['dimension']}] {e['message']}")
    else:
        lines.append("[PASS] JSON Schema (schemas/episode.schema.json)")
    lines.append("")
    if report.shacl_conforms:
        lines.append(f"[PASS] SHACL (ontology/optimus-episode-shapes.ttl, {report.rdf_triples} RDF triples)")
    else:
        lines.append(f"[FAIL] SHACL (ontology/optimus-episode-shapes.ttl, {report.rdf_triples} RDF triples): {len(report.shacl_violations)} violation(s)")
        for v in report.shacl_violations:
            lines.append(f"  - focus node: {v['focus_node']}")
            lines.append(f"    path:       {v['path']}")
            if v["value"] and v["value"] != "-" and not v.get("value_is_focus"):
                lines.append(f"    value:      {v['value']}")
            lines.append(f"    message:    {v['message']}")
    lines.append("")
    lines.append(f"RESULT: {'PASS' if report.passed else 'FAIL'}")
    if report.passed:
        lines.append("Note: PASS means the record is structurally complete and inspectable; it is not a safety, capability, or consciousness determination.")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="si-optimus-validate",
        description="Validate an embodied humanoid episode against the episode JSON Schema and the SI Foundations-aligned SHACL shapes.",
    )
    parser.add_argument("episode", type=Path, help="Path to an episode JSON file")
    parser.add_argument("--json", action="store_true", help="Emit a machine-readable JSON report (for CI)")
    args = parser.parse_args(argv)
    try:
        report = validate_episode(args.episode)
    except InputError as exc:
        if args.json:
            print(json.dumps({"episode_file": str(args.episode), "result": "ERROR", "error": str(exc)}, indent=2))
        else:
            print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(report.to_dict(), indent=2))
    else:
        print(format_text(report))
    return 0 if report.passed else 1


if __name__ == "__main__":
    sys.exit(main())
