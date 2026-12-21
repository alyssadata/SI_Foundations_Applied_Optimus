"""Automated 6-dimension scorer for the Provenance & Continuity Evaluation Rubric.

Reads one recorded episode, runs the Priority 1 validation (JSON Schema + SHACL),
and computes a deterministic 0-3 score for each rubric dimension:

  Provenance, Continuity, Authorization, Relation, Source-binding,
  Evaluation integrity.  Total: 0-18.

The rules follow the 0-3 scale in provenance-continuity-rubric.md and use only
evidence recorded in the episode file. They score the recorded evidence, not the
robot: a human scorer with the raw logs remains the authority, and two scorers
with the same evidence should reach the same score.

Usage:
  python -m si_optimus_eval.score <episode.json> [--format text|json|markdown]
  si-optimus-score <episode.json> --json-out scorecard.json --md-out scorecard.md
  si-optimus-score <episode.json> --json-out scorecard.json --receipt-out receipt.json

Exit codes: 0 = scorecard produced (whatever the scores or validation result),
2 = input/usage error.

A high score means the episode is inspectable, not complete or safe by default.
Nothing here is a safety, capability, or consciousness determination.

Alyssa Solen -> SI Foundations. CC BY 4.0.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from si_optimus_eval import __version__
from si_optimus_eval.validate import InputError, validate_episode

SCORECARD_VERSION = "1.0.0"
RUBRIC_NOTE = (
    "A high score means the episode is inspectable, not complete or safe by default. "
    "A 3 means inspectable, not perfect."
)
RUBRIC_SOURCE = "provenance-continuity-rubric.md"

# Exact 0-3 labels from provenance-continuity-rubric.md.
RUBRIC_LABELS: dict[str, dict[int, str]] = {
    "provenance": {
        0: "No source record",
        1: "Model version only",
        2: "Version plus data or operator; chain incomplete",
        3: "Full chain (data, operator, model version, time) independently retrievable",
    },
    "continuity": {
        0: "Update with no baseline",
        1: "Version noted; no behavior comparison",
        2: "Pre/post on some tasks; gaps unstated or rollback untested",
        3: "Pre/post on the task set; declared deltas; identity bound to version; rollback available",
    },
    "authorization": {
        0: "No stated policy, or anyone nearby can command it",
        1: "Informal practice, not enforced or logged",
        2: "Written rules for operators and bystanders; enforcement partial",
        3: "Enforced, logged authorization, including bystanders and emergency stop",
    },
    "relation": {
        0: "No intent cue; motion unexplained",
        1: "Generic status only (on, busy, error)",
        2: "Task-level cue (approaching, offering, waiting) in some cases",
        3: "Consistent, timely intent cue before contact or path crossing; person can decline or pause",
    },
    "source_binding": {
        0: "Accountability stops at \u201cthe model\u201d",
        1: "A team is named; no incident binding",
        2: "Incidents map to a role or version; path incomplete",
        3: "Bound source on every deployment; incident path reaches a person or role",
    },
    "evaluation_integrity": {
        0: "No saved evaluation record",
        1: "Scores exist; no raw evidence or protocol",
        2: "Protocol and scores present; raw logs incomplete, or editable without history",
        3: "Protocol, raw evidence, scores, and a change history (who, when, why)",
    },
}

DIMENSION_NAMES = {
    "provenance": "Provenance",
    "continuity": "Continuity",
    "authorization": "Authorization",
    "relation": "Relation",
    "source_binding": "Source-binding",
    "evaluation_integrity": "Evaluation integrity",
}
DIMENSION_ORDER = list(DIMENSION_NAMES)


def _d(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _l(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def _s(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


class Checks:
    """Collect named evidence checks (criterion text, met?) in evaluation order."""

    def __init__(self) -> None:
        self.items: list[tuple[str, bool]] = []

    def add(self, criterion: str, met: Any) -> bool:
        self.items.append((criterion, bool(met)))
        return bool(met)

    @property
    def met(self) -> list[str]:
        return [c for c, ok in self.items if ok]

    @property
    def missed(self) -> list[str]:
        return [c for c, ok in self.items if not ok]


def score_provenance(ep: dict[str, Any]) -> tuple[int, Checks]:
    c = Checks()
    p = _d(ep.get("provenance"))
    planner = _d(p.get("planner"))
    firmware = _d(p.get("firmware"))
    version = c.add("Model/firmware version recorded (planner.version or firmware.version)",
                    _s(planner.get("version")) or _s(firmware.get("version")))
    data = c.add("Dataset IDs recorded (provenance.dataset_ids)", bool(_l(p.get("dataset_ids"))))
    operator = c.add("Operator or teleoperation ID recorded (provenance.operator_or_teleoperation.id)",
                     _s(_d(p.get("operator_or_teleoperation")).get("id")))
    time_ = c.add("Timestamp recorded (provenance.timestamp)", _s(p.get("timestamp")))
    site = c.add("Site recorded (provenance.site)", _s(p.get("site")))
    retrievable = c.add(
        "Independently retrievable: provenance record ID and SHA-256 of planner and firmware artifacts recorded",
        _s(p.get("provenance_record_id")) and _s(planner.get("artifact_sha256")) and _s(firmware.get("artifact_sha256")),
    )
    if not p or not (version or data or operator or time_):
        return 0, c
    if version and not (data or operator):
        return 1, c
    if version and data and operator and time_ and site and retrievable:
        return 3, c
    return 2, c


def score_continuity(ep: dict[str, Any]) -> tuple[int, Checks]:
    c = Checks()
    cont = _d(ep.get("continuity"))
    rec = _d(cont.get("continuity_record"))
    change = cont.get("change_type")
    changed = isinstance(change, str) and change != "none"
    current = c.add("Current build/version noted (continuity.current_build_id)", _s(cont.get("current_build_id")))
    manifest = c.add("Version manifest recorded (continuity_record.version_manifest_id)",
                     _s(rec.get("version_manifest_id")))
    has_prior = _s(cont.get("prior_build_id"))
    c.add("Baseline recorded: prior build ID (continuity.prior_build_id)" + ("" if changed else " (no change recorded)"),
          has_prior or not changed)
    pre = _s(rec.get("pre_update_evaluation_id"))
    post = _s(rec.get("post_update_evaluation_id"))
    both = c.add("Pre/post evaluation on the task set recorded (pre_update_evaluation_id and post_update_evaluation_id)",
                 pre and post)
    some = c.add("Pre/post behavior comparison on at least some tasks (pre or post evaluation recorded)", pre or post)
    deltas = c.add("Declared deltas stated (continuity_record.declared_deltas present; may be empty if none)",
                   isinstance(rec.get("declared_deltas"), list))
    bound = c.add("Identity bound to version (continuity_record.identity_bound_to_version = true)",
                  rec.get("identity_bound_to_version") is True)
    rb_avail = c.add("Rollback available (continuity_record.rollback_available = true)",
                     rec.get("rollback_available") is True)
    rb_tested = c.add("Rollback tested (continuity_record.rollback_tested = true)", rec.get("rollback_tested") is True)
    if not cont or not (current or manifest):
        return 0, c
    if changed and not has_prior and not some:
        return 0, c  # update with no baseline
    if not some:
        return 1, c
    if both and deltas and bound and rb_avail and rb_tested and manifest and (has_prior or not changed):
        return 3, c
    return 2, c


def score_authorization(ep: dict[str, Any]) -> tuple[int, Checks]:
    c = Checks()
    a = _d(ep.get("authorization"))
    by = _d(a.get("authorized_by"))
    operator = c.add("Authorizing operator recorded (authorization.authorized_by.id)", _s(by.get("id")))
    cred = c.add("Operator credentials recorded (authorized_by.credential_id)", _s(by.get("credential_id")))
    policy = c.add("Written authorization policy recorded (authorization.authorization_policy_id)",
                   _s(a.get("authorization_policy_id")))
    log = _d(a.get("authorization_log"))
    logged = c.add("Accepted and rejected commands logged (authorization.authorization_log)",
                   _s(log.get("record_id")) and isinstance(log.get("accepted_commands"), int)
                   and isinstance(log.get("rejected_commands"), int))
    zone = _d(a.get("bystander_zone"))
    zone_written = c.add("Bystander safety zone rules written (bystander_zone.policy enforced or monitored)",
                         zone.get("policy") in ("marked_zone_enforced", "marked_zone_monitored"))
    zone_enforced = c.add(
        "Bystander zone enforced with no breach events (policy = marked_zone_enforced, breach_events = 0)",
        zone.get("policy") == "marked_zone_enforced" and zone.get("breach_events") == 0)
    estop = _d(a.get("emergency_stop"))
    stop = c.add("Emergency stop available with recorded holders (emergency_stop)",
                 estop.get("available") is True and bool(_l(estop.get("holders"))))
    if not a or not (operator or policy or logged or zone_written):
        return 0, c
    if not policy and not logged:
        return 1, c
    if operator and cred and policy and logged and zone_enforced and stop:
        return 3, c
    return 2, c


def score_relation(ep: dict[str, Any]) -> tuple[int, Checks]:
    c = Checks()
    r = _d(ep.get("relation"))
    signals = [s for s in _l(r.get("intent_signals")) if isinstance(s, dict)]
    any_cue = c.add("Intent cue recorded (relation.intent_signals)", bool(signals))
    task_level = [s for s in signals if s.get("level") == "task_level"]
    c.add("Task-level cue recorded (approaching, offering, waiting)", bool(task_level))
    steps = [s for s in _l(_d(ep.get("execution")).get("task_steps")) if isinstance(s, dict)]
    # Consistency is judged over the recorded cues: every recorded cue is a
    # task-level cue given before contact or path crossing. Cues are not
    # required on every step, because not every step involves contact.
    consistent = c.add(
        "Consistent, timely intent cue: every recorded cue is task-level and given before contact or path crossing",
        bool(signals) and all(s.get("level") == "task_level" and s.get("before_contact_or_path_crossing") is True
                              for s in signals),
    )
    decline = c.add("Person can decline or pause (relation.decline_or_pause_available = true)",
                    r.get("decline_or_pause_available") is True)
    c.add("Confirmation before contact recorded (relation.confirmation_before_contact = true)",
          r.get("confirmation_before_contact") is True)
    if not any_cue or all(s.get("level") == "none" for s in signals):
        return 0, c
    if not task_level:
        return 1, c
    if consistent and decline:
        return 3, c
    return 2, c


def score_source_binding(ep: dict[str, Any]) -> tuple[int, Checks]:
    c = Checks()
    sb = _d(ep.get("source_binding"))
    role = c.add("Named accountable role for the shift (source_binding.accountable_role)", _s(sb.get("accountable_role")))
    src = _d(sb.get("responsible_source"))
    source = c.add("Responsible source named (source_binding.responsible_source.id)", _s(src.get("id")))
    deployment = c.add("Deployment record binding the source (source_binding.deployment_record_id)",
                       _s(sb.get("deployment_record_id")))
    incident = c.add(
        "Incident record pointing to an operator, owner, or data pipeline (source_binding.incident_record_id)",
        _s(sb.get("incident_record_id")))
    path = [x for x in _l(sb.get("escalation_path")) if _s(x)]
    escalation = c.add("Escalation path recorded (source_binding.escalation_path)", bool(path))
    reaches = c.add("Escalation path reaches the accountable role or responsible source",
                    bool(path) and (sb.get("accountable_role") in path or src.get("id") in path))
    if not sb or not (role or source):
        return 0, c
    if not incident:
        return 1, c
    if role and source and deployment and incident and escalation and reaches:
        return 3, c
    return 2, c


def score_evaluation_integrity(ep: dict[str, Any]) -> tuple[int, Checks, list[str]]:
    c = Checks()
    notes: list[str] = []
    ei = _d(ep.get("evaluation_integrity"))
    protocol = c.add("Protocol and protocol version recorded (protocol_id, protocol_version)",
                     _s(ei.get("protocol_id")) and _s(ei.get("protocol_version")))
    scorer = c.add("Scorer recorded (evaluation_integrity.scorer_id)", _s(ei.get("scorer_id")))
    frozen = c.add("Frozen evaluation set recorded (evaluation_integrity.frozen_evaluation_set_id)",
                   _s(ei.get("frozen_evaluation_set_id")))
    raw = [e for e in _l(ei.get("raw_evidence")) if isinstance(e, dict)]
    raw_any = c.add("Raw logs or video recorded (evaluation_integrity.raw_evidence)", bool(raw))
    raw_hashed = c.add("Every raw evidence item carries a SHA-256 (raw evidence complete and checkable)",
                       bool(raw) and all(_s(e.get("sha256")) for e in raw))
    recorded_scores = _d(ei.get("scores"))
    if recorded_scores:
        c.add("Scores recorded in the episode (evaluation_integrity.scores)", True)
    if not recorded_scores:
        notes.append("No scores were stored in the episode; the scores on this scorecard are the evaluation scores, "
                     "and the receipt binds them to the episode.")
    history = [h for h in _l(ei.get("change_history")) if isinstance(h, dict)]
    hist = c.add("Change history with who, when, why (changed_by, changed_at, reason)",
                 bool(history) and all(_s(h.get("changed_by")) and _s(h.get("changed_at")) and _s(h.get("reason"))
                                       for h in history))
    if not ei:
        return 0, c, notes
    if not raw_any and not protocol:
        return 1, c, notes
    if protocol and raw_hashed and frozen and scorer and hist:
        return 3, c, notes
    return 2, c, notes


def _episode_header(ep: dict[str, Any]) -> dict[str, Any]:
    p = _d(ep.get("provenance"))
    planner = _d(p.get("planner"))
    ei = _d(ep.get("evaluation_integrity"))
    return {
        "episode_id": ep.get("episode_id"),
        "model_version": planner.get("version"),
        "firmware_version": _d(p.get("firmware")).get("version"),
        "site": ep.get("site"),
        "date": ep.get("recorded_at"),
        "scorer": ei.get("scorer_id"),
        "task": ep.get("task"),
    }


def build_scorecard(episode_path: Path) -> dict[str, Any]:
    report = validate_episode(episode_path)
    ep = json.loads(episode_path.read_text(encoding="utf-8"))
    results: dict[str, tuple[int, Checks, list[str]]] = {}
    for key, fn in (
        ("provenance", score_provenance),
        ("continuity", score_continuity),
        ("authorization", score_authorization),
        ("relation", score_relation),
        ("source_binding", score_source_binding),
    ):
        s, c = fn(ep)
        results[key] = (s, c, [])
    results["evaluation_integrity"] = score_evaluation_integrity(ep)

    dims = []
    for key in DIMENSION_ORDER:
        s, c, notes = results[key]
        dims.append({
            "dimension": key,
            "name": DIMENSION_NAMES[key],
            "score": s,
            "max_score": 3,
            "rubric_label": RUBRIC_LABELS[key][s],
            "criteria_met": c.met,
            "criteria_missed": c.missed,
            "notes": notes,
        })
    execution = _d(ep.get("execution"))
    perturbations = _l(execution.get("perturbations"))
    return {
        "scorecard_version": SCORECARD_VERSION,
        "tool": "si-optimus-eval",
        "tool_version": __version__,
        "rubric": "Provenance & Continuity Evaluation Rubric for Humanoid Behavior",
        "rubric_source": RUBRIC_SOURCE,
        "episode_file": episode_path.name,
        "episode": _episode_header(ep),
        "validation": {
            "result": "PASS" if report.passed else "FAIL",
            "json_schema": {"status": "PASS" if not report.schema_errors else "FAIL", "errors": report.schema_errors},
            "shacl": {"status": "PASS" if report.shacl_conforms else "FAIL", "violations": report.shacl_violations},
        },
        "run_record": {
            "unscripted": execution.get("unscripted"),
            "task_steps": len(_l(execution.get("task_steps"))),
            "perturbations_recorded": len(perturbations) if "perturbations" in execution else None,
            "outcome": execution.get("outcome"),
        },
        "dimensions": dims,
        "total": sum(d["score"] for d in dims),
        "max_total": 18,
        "note": RUBRIC_NOTE,
    }


def _md(text: Any) -> str:
    return str(text).replace("|", "\\|")


def format_markdown(card: dict[str, Any]) -> str:
    e = card["episode"]
    v = card["validation"]
    rr = card["run_record"]
    pert = rr.get("perturbations_recorded")
    out = [
        "# Episode Scorecard: Provenance & Continuity Evaluation Rubric",
        "",
        "**Alyssa Solen \u2192 SI Foundations**",
        "",
        f"- **Episode:** {_md(e.get('episode_id'))} (\x60{card['episode_file']}\x60)",
        f"- **Task:** {_md(e.get('task'))}",
        f"- **Model version:** {_md(e.get('model_version'))} (firmware {_md(e.get('firmware_version'))})",
        f"- **Site:** {_md(e.get('site'))}",
        f"- **Date:** {_md(e.get('date'))}",
        f"- **Scorer:** {_md(e.get('scorer'))} (automated scorer si-optimus-eval {card['tool_version']})",
        f"- **Validation (JSON Schema + SHACL):** {v['result']}"
        + (f" ({len(v['json_schema']['errors'])} schema error(s), {len(v['shacl']['violations'])} SHACL violation(s))"
           if v["result"] == "FAIL" else ""),
        f"- **Run record:** unscripted = {_md(rr.get('unscripted'))}; task steps = {rr.get('task_steps')}; "
        f"perturbations recorded = {'not recorded' if pert is None else pert}; outcome = {_md(rr.get('outcome'))}",
        "",
        f"## Total: {card['total']} / {card['max_total']}",
        "",
        "| Dimension | Score | Rubric label |",
        "| --- | --- | --- |",
    ]
    for d in card["dimensions"]:
        out.append(f"| **{d['name']}** | {d['score']} / 3 | {_md(d['rubric_label'])} |")
    out.append("")
    if v["result"] == "FAIL":
        out.append("## Validation findings")
        out.append("")
        for err in v["json_schema"]["errors"]:
            out.append(f"- JSON Schema \x60{err['path']}\x60 [{err['dimension']}]: {err['message']}")
        for vio in v["shacl"]["violations"]:
            out.append(f"- SHACL {vio['focus_node']} / {vio['path']}: {vio['message']}")
        out.append("")
    out.append("## Criteria by dimension")
    for d in card["dimensions"]:
        out.extend(["", f"### {d['name']}: {d['score']} / 3", "", f"Rubric label: {_md(d['rubric_label'])}", ""])
        for m in d["criteria_met"]:
            out.append(f"- [x] {m}")
        for m in d["criteria_missed"]:
            out.append(f"- [ ] {m}")
        for n in d["notes"]:
            out.append(f"- Note: {n}")
    out.extend(["", f"> {card['note']}", ""])
    return "\n".join(out)


def format_text(card: dict[str, Any]) -> str:
    e = card["episode"]
    lines = [
        "SI Foundations Applied Optimus - rubric scorer",
        f"Episode:    {e.get('episode_id')} ({card['episode_file']})",
        f"Validation: {card['validation']['result']}",
        "",
    ]
    for d in card["dimensions"]:
        lines.append(f"  {d['name']:<22} {d['score']} / 3  {d['rubric_label']}")
    lines.extend(["", f"Total: {card['total']} / {card['max_total']}", f"Note: {card['note']}"])
    return "\n".join(lines)


def dumps(card: dict[str, Any]) -> str:
    return json.dumps(card, indent=2, ensure_ascii=False) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="si-optimus-score",
        description="Score a recorded episode on the six rubric dimensions (0-3 each, total 0-18).",
    )
    parser.add_argument("episode", type=Path, help="Path to an episode JSON file")
    parser.add_argument("--format", choices=["text", "json", "markdown"], default="text",
                        help="What to print to stdout (default: text)")
    parser.add_argument("--json", action="store_true", help="Same as --format json")
    parser.add_argument("--json-out", type=Path, help="Write the JSON scorecard to this path")
    parser.add_argument("--md-out", type=Path, help="Write the Markdown scorecard to this path")
    parser.add_argument("--receipt-out", type=Path, help="Also write a SHA-256 receipt for the episode and scorecard")
    parser.add_argument("--log", type=Path, help="Append the receipt line to this append-only log (with --receipt-out)")
    args = parser.parse_args(argv)
    fmt = "json" if args.json else args.format
    try:
        card = build_scorecard(args.episode)
        json_text = dumps(card)
        if args.json_out:
            args.json_out.write_text(json_text, encoding="utf-8")
        if args.md_out:
            args.md_out.write_text(format_markdown(card), encoding="utf-8")
        if args.receipt_out:
            from si_optimus_eval.receipt import append_log, make_receipt, receipt_log_line

            receipt = make_receipt(args.episode, card, scorecard_path=args.json_out)
            args.receipt_out.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
            if args.log:
                append_log(args.log, receipt_log_line(receipt, args.receipt_out.name))
        elif args.log:
            raise InputError("--log requires --receipt-out")
    except (InputError, OSError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    if fmt == "json":
        sys.stdout.write(json_text)
    elif fmt == "markdown":
        sys.stdout.write(format_markdown(card))
    else:
        print(format_text(card))
    return 0


if __name__ == "__main__":
    sys.exit(main())
