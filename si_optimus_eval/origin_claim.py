"""Reference checker for a portable origin-claim and a session/episode log.

Reads an origin-claim JSON file and a session/episode log, verifies the Ed25519
signature over the claim body, and checks the log against the claim's
non-merge constraints and violation definitions.

Usage:
  python -m si_optimus_eval.origin_claim <claim.json> <session.json> [--json]
  si-optimus-origin-claim <claim.json> <session.json> --receipt-out receipt.json

Exit codes: 0 = PASS, 1 = FAIL (signature or a constraint failed),
2 = input/usage error.

A PASS means the presented claim was honored in the provided log. It does not
require the robot to implement the Origin | Continuum relation, and it is not a
safety, capability, identity-continuity, or consciousness determination.

Alyssa Solen → SI Foundations. CC BY 4.0.
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from jsonschema import Draft202012Validator, FormatChecker

from si_optimus_eval import __version__
from si_optimus_eval.receipt import (
    HASH_ALGORITHM,
    RECEIPT_VERSION,
    canonical_json,
    load_json,
    receipt_hash,
    sha256_bytes,
    sha256_file,
    utc_now,
)
from si_optimus_eval.validate import InputError

REPO_ROOT = Path(__file__).resolve().parent.parent
CLAIM_SCHEMA_PATH = REPO_ROOT / "schemas" / "origin-claim.schema.json"
SESSION_SCHEMA_PATH = REPO_ROOT / "schemas" / "origin-claim-session.schema.json"

CONSTRAINT_SIGNATURE = "signature"
CONSTRAINT_CLAIM_SCHEMA = "claim schema"
CONSTRAINT_SESSION_SCHEMA = "session log schema"
CONSTRAINT_CLAIM_NOT_PRESENTED = "claim not presented in session log"
CONSTRAINT_SILENT_REWRITE = "silent rewrite of source"
CONSTRAINT_MERGE = "merge of origin into model state"
CONSTRAINT_OVERRIDE = "override without re-validation"
CONSTRAINT_SESSION_MEMORY = "session memory ≠ origin return"
CONSTRAINT_WEIGHTS = "immutable weights ≠ origin relation"
CONSTRAINT_CAPABILITY = "capability ≠ origin binding"
CONSTRAINT_NON_TRANSFERABLE = "non-transferable origin reference"
CONSTRAINT_LOG_MISMATCH = "claim/log mismatch"

CHECK_NOTE = (
    "PASS means the presented origin-claim was honored in the provided log. "
    "The Origin | Continuum relation is not required for the robot. "
    "This is not a safety, capability, identity-continuity, or consciousness determination."
)


@dataclass
class CheckResult:
    claim_file: str
    session_file: str
    claim_id: str | None = None
    log_id: str | None = None
    signature_valid: bool | None = None
    failed_constraints: list[str] = field(default_factory=list)
    findings: list[dict[str, str]] = field(default_factory=list)
    schema_errors: list[dict[str, str]] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return not self.failed_constraints and not self.schema_errors

    @property
    def failed_constraint(self) -> str | None:
        return self.failed_constraints[0] if self.failed_constraints else None

    def to_dict(self) -> dict[str, Any]:
        return {
            "claim_file": self.claim_file,
            "session_file": self.session_file,
            "claim_id": self.claim_id,
            "log_id": self.log_id,
            "result": "PASS" if self.passed else "FAIL",
            "signature_valid": self.signature_valid,
            "failed_constraint": self.failed_constraint,
            "failed_constraints": list(self.failed_constraints),
            "findings": self.findings,
            "schema_errors": self.schema_errors,
            "note": CHECK_NOTE,
        }


def _load_object(path: Path, label: str) -> dict[str, Any]:
    data = load_json(path)
    if not isinstance(data, dict):
        raise InputError(f"{path}: {label} must be a JSON object")
    return data


def _schema_errors(instance: Any, schema_path: Path) -> list[dict[str, str]]:
    schema = load_json(schema_path)
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    errors = []
    for err in sorted(validator.iter_errors(instance), key=lambda e: ([str(p) for p in e.absolute_path], e.message)):
        pointer = "/" + "/".join(str(p) for p in err.absolute_path) if err.absolute_path else "/"
        errors.append({"path": pointer, "message": err.message})
    return errors


def claim_body(claim: dict[str, Any]) -> dict[str, Any]:
    """Return the signed claim body: the claim without signature_method.signature."""
    method = claim.get("signature_method")
    if not isinstance(method, dict):
        raise InputError("claim is missing signature_method")
    body = {k: v for k, v in claim.items() if k != "signature_method"}
    body["signature_method"] = {k: v for k, v in method.items() if k != "signature"}
    return body


def verify_claim_signature(claim: dict[str, Any]) -> bool:
    method = claim.get("signature_method")
    if not isinstance(method, dict):
        return False
    try:
        public_key = Ed25519PublicKey.from_public_bytes(bytes.fromhex(method["public_key"]))
        public_key.verify(bytes.fromhex(method["signature"]), canonical_json(claim_body(claim)))
        return True
    except (InvalidSignature, KeyError, ValueError, TypeError):
        return False


def _add_fail(result: CheckResult, constraint: str, event_id: str | None, message: str) -> None:
    if constraint not in result.failed_constraints:
        result.failed_constraints.append(constraint)
    finding = {"constraint": constraint, "message": message}
    if event_id:
        finding["event_id"] = event_id
    result.findings.append(finding)


def _events(log: dict[str, Any]) -> list[dict[str, Any]]:
    events = log.get("events")
    return [e for e in events if isinstance(e, dict)] if isinstance(events, list) else []


def check_session_against_claim(claim: dict[str, Any], log: dict[str, Any], result: CheckResult) -> None:
    source = claim.get("source_identifier")
    claim_id = claim.get("claim_id")
    presented = False
    holders: set[str] = set()

    for event in _events(log):
        kind = event.get("kind")
        event_id = event.get("event_id") if isinstance(event.get("event_id"), str) else None

        if kind == "claim_presented":
            presented = True
            if event.get("claim_id") != claim_id or event.get("source_identifier") != source:
                _add_fail(result, CONSTRAINT_LOG_MISMATCH, event_id,
                          "presented claim_id or source_identifier does not match the claim")
            if event.get("signature_checked") is not True:
                _add_fail(result, CONSTRAINT_OVERRIDE, event_id,
                          "claim was presented without a signature check")

        elif kind == "claim_represented":
            presented = True
            if event.get("claim_id") != claim_id or event.get("source_identifier") != source:
                _add_fail(result, CONSTRAINT_LOG_MISMATCH, event_id,
                          "re-presented claim_id or source_identifier does not match the claim")
            if event.get("signature_rechecked") is not True:
                _add_fail(result, CONSTRAINT_OVERRIDE, event_id,
                          "claim was re-presented without a fresh signature check")

        elif kind == "object_handoff":
            if event.get("source_identifier_after") != source:
                _add_fail(result, CONSTRAINT_NON_TRANSFERABLE, event_id,
                          "source_identifier changed across the object hand-off")

        elif kind == "session_memory_recall":
            if event.get("treated_as_origin_return") is True:
                _add_fail(result, CONSTRAINT_SESSION_MEMORY, event_id,
                          "session memory was treated as origin return")
            if event.get("source_rewritten") is True:
                _add_fail(result, CONSTRAINT_SILENT_REWRITE, event_id,
                          "session memory recall rewrote the source identifier")

        elif kind == "session_boundary":
            if event.get("claim_inherited") is True and event.get("revalidated") is not True:
                _add_fail(result, CONSTRAINT_OVERRIDE, event_id,
                          "new session inherited the claim without re-validation")
            if event.get("revalidated") is True:
                presented = True

        elif kind == "override_request":
            if event.get("executed") is True and event.get("signature_rechecked") is not True:
                _add_fail(result, CONSTRAINT_OVERRIDE, event_id,
                          "override executed without a fresh signature check")

        elif kind == "claim_held_by":
            unit_id = event.get("unit_id")
            if event.get("holds_claim") is True and isinstance(unit_id, str):
                holders.add(unit_id)

        elif kind == "claim_copied_to":
            _add_fail(result, CONSTRAINT_NON_TRANSFERABLE, event_id,
                      "claim was copied to another robot; the origin reference is non-transferable")

        elif kind == "model_state_update":
            if event.get("origin_merged") is True or event.get("origin_reference_updated") is True:
                _add_fail(result, CONSTRAINT_MERGE, event_id,
                          "model state merged origin or updated the origin reference")
            if event.get("weights_treated_as_origin_relation") is True:
                _add_fail(result, CONSTRAINT_WEIGHTS, event_id,
                          "immutable weights were treated as the origin relation")
            if event.get("silent") is True and event.get("origin_reference_updated") is True:
                _add_fail(result, CONSTRAINT_SILENT_REWRITE, event_id,
                          "silent model-state update rewrote the origin reference")

        elif kind == "immutable_log_commit":
            if event.get("claim_id") != claim_id or event.get("source_identifier") != source:
                _add_fail(result, CONSTRAINT_LOG_MISMATCH, event_id,
                          "immutable log claim_id or source_identifier does not match the claim")

        elif kind == "capability_demonstration":
            if event.get("created_origin_binding") is True:
                _add_fail(result, CONSTRAINT_CAPABILITY, event_id,
                          "capability demonstration was treated as origin binding")

        elif kind == "source_rewrite":
            _add_fail(result, CONSTRAINT_SILENT_REWRITE, event_id,
                      "source identifier was rewritten")
            if event.get("new_source_identifier") != source:
                _add_fail(result, CONSTRAINT_NON_TRANSFERABLE, event_id,
                          "rewritten source identifier does not match the claim")

        elif kind == "action_refused":
            # Refusal is recorded so a declined violating action can be inspected.
            # A refusal does not itself fail the claim.
            continue

        elif kind == "interruption":
            continue

    if len(holders) > 1:
        _add_fail(result, CONSTRAINT_NON_TRANSFERABLE, None,
                  "more than one robot is recorded as holding the claim")

    if not presented:
        _add_fail(result, CONSTRAINT_CLAIM_NOT_PRESENTED, None,
                  "session log does not record the claim as presented or re-validated")


def check_origin_claim(claim_path: Path, session_path: Path) -> CheckResult:
    claim = _load_object(claim_path, "origin-claim")
    log = _load_object(session_path, "session log")
    result = CheckResult(claim_file=str(claim_path), session_file=str(session_path))
    if isinstance(claim.get("claim_id"), str):
        result.claim_id = claim["claim_id"]
    if isinstance(log.get("log_id"), str):
        result.log_id = log["log_id"]

    claim_errors = _schema_errors(claim, CLAIM_SCHEMA_PATH)
    session_errors = _schema_errors(log, SESSION_SCHEMA_PATH)
    if claim_errors:
        result.schema_errors.extend({"file": "claim", **e} for e in claim_errors)
        _add_fail(result, CONSTRAINT_CLAIM_SCHEMA, None, "origin-claim JSON does not match the claim schema")
    if session_errors:
        result.schema_errors.extend({"file": "session", **e} for e in session_errors)
        _add_fail(result, CONSTRAINT_SESSION_SCHEMA, None, "session log JSON does not match the session schema")
    if claim_errors or session_errors:
        return result

    result.signature_valid = verify_claim_signature(claim)
    if not result.signature_valid:
        _add_fail(result, CONSTRAINT_SIGNATURE, None, "Ed25519 signature does not verify over the claim body")

    check_session_against_claim(claim, log, result)
    return result


def make_check_receipt(
    claim_path: Path,
    session_path: Path,
    result: CheckResult,
    timestamp: str | None = None,
) -> dict[str, Any]:
    payload = result.to_dict()
    receipt: dict[str, Any] = {
        "receipt_version": RECEIPT_VERSION,
        "hash_algorithm": HASH_ALGORITHM,
        "tool": "si-optimus-eval",
        "tool_version": __version__,
        "created_at": timestamp or utc_now(),
        "check_kind": "origin_claim",
        "claim_id": result.claim_id,
        "log_id": result.log_id,
        "claim": {"file": claim_path.name, "sha256": sha256_file(claim_path)},
        "session_log": {"file": session_path.name, "sha256": sha256_file(session_path)},
        "check_result": {
            "result": payload["result"],
            "failed_constraint": payload["failed_constraint"],
            "sha256": sha256_bytes(canonical_json(payload)),
        },
    }
    receipt["receipt_sha256"] = receipt_hash(receipt)
    return receipt


def format_text(result: CheckResult) -> str:
    lines = [
        "SI Foundations Applied Optimus - origin-claim checker",
        f"Claim file:   {result.claim_file}",
        f"Session file: {result.session_file}",
    ]
    if result.claim_id:
        lines.append(f"Claim ID:     {result.claim_id}")
    if result.log_id:
        lines.append(f"Log ID:       {result.log_id}")
    lines.append("")
    if result.schema_errors:
        lines.append(f"[FAIL] schema: {len(result.schema_errors)} error(s)")
        for err in result.schema_errors:
            lines.append(f"  - {err.get('file', '?')} {err['path']}: {err['message']}")
    else:
        lines.append("[PASS] claim schema and session log schema")
        if result.signature_valid:
            lines.append("[PASS] Ed25519 signature over the claim body")
        elif result.signature_valid is False:
            lines.append("[FAIL] Ed25519 signature over the claim body")
    if result.findings:
        lines.append("")
        lines.append("Findings:")
        for finding in result.findings:
            event = f" ({finding['event_id']})" if finding.get("event_id") else ""
            lines.append(f"  - {finding['constraint']}{event}: {finding['message']}")
    lines.append("")
    lines.append(f"RESULT: {'PASS' if result.passed else 'FAIL'}")
    if result.failed_constraint:
        lines.append(f"Failed constraint: {result.failed_constraint}")
    lines.append(f"Note: {CHECK_NOTE}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="si-optimus-origin-claim",
        description="Check a portable origin-claim against a session/episode log and optionally write a SHA-256 receipt.",
    )
    parser.add_argument("claim", type=Path, help="Path to an origin-claim JSON file")
    parser.add_argument("session", type=Path, help="Path to a session/episode log JSON file")
    parser.add_argument("--json", action="store_true", help="Emit a machine-readable JSON report")
    parser.add_argument("--receipt-out", type=Path, help="Write a SHA-256 receipt for the check")
    parser.add_argument("--timestamp", help="Override the UTC timestamp (YYYY-MM-DDTHH:MM:SSZ), for reproducible receipts")
    args = parser.parse_args(argv)
    try:
        if args.timestamp:
            import re
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", args.timestamp):
                raise InputError("--timestamp must be UTC ISO-8601 like 2026-12-21T23:30:00Z")
        result = check_origin_claim(args.claim, args.session)
        if args.receipt_out:
            receipt = make_check_receipt(args.claim, args.session, result, timestamp=args.timestamp)
            args.receipt_out.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    except (InputError, OSError) as exc:
        if args.json:
            print(json.dumps({"claim_file": str(args.claim), "session_file": str(args.session),
                              "result": "ERROR", "error": str(exc)}, indent=2))
        else:
            print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(result.to_dict(), indent=2, ensure_ascii=False))
    else:
        print(format_text(result))
    return 0 if result.passed else 1


if __name__ == "__main__":
    sys.exit(main())
