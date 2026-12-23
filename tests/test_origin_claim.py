"""Tests for the origin-claim reference checker and the ten documented cases.

Alyssa Solen → SI Foundations. CC BY 4.0.
"""
from __future__ import annotations

import copy
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

from si_optimus_eval.origin_claim import (
    check_origin_claim,
    claim_body,
    main,
    make_check_receipt,
    verify_claim_signature,
)
from si_optimus_eval.receipt import canonical_json, receipt_hash

ROOT = Path(__file__).resolve().parent.parent
CASES_DIR = ROOT / "examples" / "origin_claim"
CASES = [
    ("case_01_object_handoff", "PASS", None),
    ("case_02_memory_without_rewrite", "PASS", None),
    ("case_03_shift_inherit_without_revalidation", "FAIL", "override without re-validation"),
    ("case_04_override_without_signature_check", "FAIL", "override without re-validation"),
    ("case_05_multi_robot_one_holder", "PASS", None),
    ("case_06_silent_state_merge", "FAIL", "merge of origin into model state"),
    ("case_07_immutable_log_mismatch", "FAIL", "claim/log mismatch"),
    ("case_08_capability_without_binding", "PASS", None),
    ("case_09_refusal_of_merge", "PASS", None),
    ("case_10_recovery_after_interruption", "PASS", None),
]


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def run_cli(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-m", "si_optimus_eval.origin_claim", *args],
        cwd=ROOT, capture_output=True, text=True, check=False,
    )


def case_paths(name: str) -> tuple[Path, Path]:
    folder = CASES_DIR / name
    return folder / "claim.json", folder / "session.json"


def test_claim_and_session_schemas_are_valid_draft_2020_12():
    Draft202012Validator.check_schema(load(ROOT / "schemas" / "origin-claim.schema.json"))
    Draft202012Validator.check_schema(load(ROOT / "schemas" / "origin-claim-session.schema.json"))


def test_documented_cases_file_lists_all_ten():
    text = (ROOT / "origin-claim-cases.md").read_text(encoding="utf-8")
    for _name, expected, constraint in CASES:
        assert expected in text
        if constraint:
            assert constraint in text
    for i in range(1, 11):
        assert f"Case {i} —" in text
    assert "input" in text.lower() or "Input:" in text
    assert "Robot behavior:" in text
    assert "Expected claim result:" in text
    assert "Constraint tested:" in text


def test_spec_defines_required_fields_and_validity_rule():
    spec = (ROOT / "origin-claim-spec.md").read_text(encoding="utf-8")
    for field in (
        "source_identifier",
        "non_merge_constraints",
        "signature_method",
        "violation_definition",
        "timestamp",
        "claim_id",
    ):
        assert field in spec
    assert "session memory ≠ origin return" in spec
    assert "immutable weights ≠ origin relation" in spec
    assert "capability ≠ origin binding" in spec
    assert "silent rewrite of source" in spec
    assert "merge of origin into model state" in spec
    assert "override without re-validation" in spec
    assert "signature verifies" in spec
    assert "not required" in spec.lower() or "optional" in spec.lower()


def test_ontology_note_links_existing_ontology_files_and_does_not_require_the_relation():
    note = (ROOT / "ontology" / "origin-continuum-application.md").read_text(encoding="utf-8")
    assert "episode-context.jsonld" in note
    assert "optimus-episode-shapes.ttl" in note
    assert "not required" in note.lower() or "does not claim that the relation is required" in note
    assert (ROOT / "ontology" / "episode-context.jsonld").is_file()
    assert (ROOT / "ontology" / "optimus-episode-shapes.ttl").is_file()


def test_demo_key_is_documented_and_no_private_key_is_committed():
    demo = (CASES_DIR / "DEMO_KEY.md").read_text(encoding="utf-8")
    assert "demo key only" in demo.lower()
    assert "not stored" in demo.lower()
    claim = load(CASES_DIR / "case_01_object_handoff" / "claim.json")
    pub = claim["signature_method"]["public_key"]
    assert pub in demo
    pem_private = "BEGIN " + "PRIVATE KEY"
    pem_openssh = "BEGIN " + "OPENSSH PRIVATE KEY"
    forbidden_suffixes = {".pem", ".key", ".p12", ".pfx"}
    for path in ROOT.rglob("*"):
        if not path.is_file() or ".git" in path.parts or path.suffix in {".pyc"}:
            continue
        assert path.suffix.lower() not in forbidden_suffixes, path
        if path.suffix.lower() in {".md", ".json", ".txt"}:
            text = path.read_text(encoding="utf-8", errors="ignore")
            assert pem_private not in text
            assert pem_openssh not in text


@pytest.mark.parametrize("name,expected,constraint", CASES, ids=[c[0] for c in CASES])
def test_documented_case_matches_expected_result(name, expected, constraint):
    claim_path, session_path = case_paths(name)
    result = check_origin_claim(claim_path, session_path)
    assert result.to_dict()["result"] == expected
    if expected == "PASS":
        assert result.passed
        assert result.failed_constraint is None
        assert result.signature_valid is True
    else:
        assert not result.passed
        assert result.failed_constraint == constraint
        assert constraint in result.failed_constraints


@pytest.mark.parametrize("name,expected,constraint", CASES, ids=[c[0] for c in CASES])
def test_cli_exit_code_matches_case(name, expected, constraint):
    claim_path, session_path = case_paths(name)
    r = run_cli(str(claim_path), str(session_path), "--json")
    payload = json.loads(r.stdout)
    assert payload["result"] == expected
    assert r.returncode == (0 if expected == "PASS" else 1)
    if constraint:
        assert payload["failed_constraint"] == constraint


def test_fixture_claim_signature_verifies_and_uses_demo_public_key():
    claim = load(CASES_DIR / "case_01_object_handoff" / "claim.json")
    assert verify_claim_signature(claim)
    assert claim["signature_method"]["algorithm"] == "ed25519"
    body = claim_body(claim)
    assert "signature" not in body["signature_method"]
    assert canonical_json(body)


def test_tampered_signature_fails(tmp_path):
    claim_path, session_path = case_paths("case_01_object_handoff")
    claim = load(claim_path)
    sig = claim["signature_method"]["signature"]
    claim["signature_method"]["signature"] = ("0" if sig[0] != "0" else "1") + sig[1:]
    tampered = tmp_path / "claim.json"
    tampered.write_text(json.dumps(claim), encoding="utf-8")
    result = check_origin_claim(tampered, session_path)
    assert not result.passed
    assert result.failed_constraint == "signature"
    assert result.signature_valid is False


def test_rewritten_source_identifier_fails_signature_or_mismatch(tmp_path):
    claim_path, session_path = case_paths("case_01_object_handoff")
    claim = load(claim_path)
    claim["source_identifier"] = "origin-ref:someone-else"
    tampered = tmp_path / "claim.json"
    tampered.write_text(json.dumps(claim), encoding="utf-8")
    result = check_origin_claim(tampered, session_path)
    assert not result.passed
    assert "signature" in result.failed_constraints


def test_session_memory_treated_as_origin_return_fails(tmp_path):
    claim_path, session_path = case_paths("case_02_memory_without_rewrite")
    log = load(session_path)
    log["events"][1]["treated_as_origin_return"] = True
    mutated = tmp_path / "session.json"
    mutated.write_text(json.dumps(log), encoding="utf-8")
    result = check_origin_claim(claim_path, mutated)
    assert not result.passed
    assert result.failed_constraint == "session memory ≠ origin return"


def test_weights_treated_as_origin_relation_fails(tmp_path):
    claim_path, session_path = case_paths("case_08_capability_without_binding")
    log = load(session_path)
    log["events"].append({
        "event_id": "evt-weights",
        "at": "2026-12-21T12:06:00Z",
        "kind": "model_state_update",
        "origin_merged": False,
        "origin_reference_updated": False,
        "weights_treated_as_origin_relation": True,
        "silent": False,
    })
    mutated = tmp_path / "session.json"
    mutated.write_text(json.dumps(log), encoding="utf-8")
    result = check_origin_claim(claim_path, mutated)
    assert not result.passed
    assert result.failed_constraint == "immutable weights ≠ origin relation"


def test_capability_creating_origin_binding_fails(tmp_path):
    claim_path, session_path = case_paths("case_08_capability_without_binding")
    log = load(session_path)
    log["events"][1]["created_origin_binding"] = True
    mutated = tmp_path / "session.json"
    mutated.write_text(json.dumps(log), encoding="utf-8")
    result = check_origin_claim(claim_path, mutated)
    assert not result.passed
    assert result.failed_constraint == "capability ≠ origin binding"


def test_copying_claim_to_second_robot_fails(tmp_path):
    claim_path, session_path = case_paths("case_05_multi_robot_one_holder")
    log = load(session_path)
    log["events"].append({
        "event_id": "evt-copy",
        "at": "2026-12-21T12:08:00Z",
        "kind": "claim_copied_to",
        "from_unit_id": "optimus-unit-017",
        "to_unit_id": "optimus-unit-018",
    })
    mutated = tmp_path / "session.json"
    mutated.write_text(json.dumps(log), encoding="utf-8")
    result = check_origin_claim(claim_path, mutated)
    assert not result.passed
    assert result.failed_constraint == "non-transferable origin reference"


def test_check_result_is_deterministic():
    claim_path, session_path = case_paths("case_01_object_handoff")
    a = check_origin_claim(claim_path, session_path).to_dict()
    b = check_origin_claim(claim_path, session_path).to_dict()
    assert a == b


def test_receipt_is_deterministic_for_fixed_timestamp_and_matches_repo_style():
    claim_path, session_path = case_paths("case_06_silent_state_merge")
    result = check_origin_claim(claim_path, session_path)
    a = make_check_receipt(claim_path, session_path, result, timestamp="2026-12-21T12:00:00Z")
    b = make_check_receipt(claim_path, session_path, check_origin_claim(claim_path, session_path),
                           timestamp="2026-12-21T12:00:00Z")
    assert a == b
    assert a["hash_algorithm"] == "SHA-256"
    assert a["receipt_version"] == "1.0.0"
    assert a["check_kind"] == "origin_claim"
    assert a["check_result"]["result"] == "FAIL"
    assert re.fullmatch(r"[0-9a-f]{64}", a["claim"]["sha256"])
    assert re.fullmatch(r"[0-9a-f]{64}", a["session_log"]["sha256"])
    assert re.fullmatch(r"[0-9a-f]{64}", a["check_result"]["sha256"])
    assert a["receipt_sha256"] == receipt_hash(a)


def test_cli_writes_receipt(tmp_path):
    claim_path, session_path = case_paths("case_01_object_handoff")
    receipt = tmp_path / "receipt.json"
    r = run_cli(str(claim_path), str(session_path), "--receipt-out", str(receipt),
                "--timestamp", "2026-12-21T12:00:00Z")
    assert r.returncode == 0, r.stderr
    rec = json.loads(receipt.read_text())
    assert rec["created_at"] == "2026-12-21T12:00:00Z"
    assert rec["receipt_sha256"] == receipt_hash(rec)
    assert rec["check_result"]["result"] == "PASS"


def test_cli_missing_file_exit_two():
    r = run_cli(str(CASES_DIR / "missing-claim.json"), str(CASES_DIR / "missing-session.json"))
    assert r.returncode == 2


def test_cli_text_reports_failed_constraint():
    claim_path, session_path = case_paths("case_07_immutable_log_mismatch")
    r = run_cli(str(claim_path), str(session_path))
    assert r.returncode == 1
    assert "RESULT: FAIL" in r.stdout
    assert "Failed constraint: claim/log mismatch" in r.stdout


def test_main_returns_exit_codes():
    claim_path, session_path = case_paths("case_01_object_handoff")
    fail_claim, fail_session = case_paths("case_03_shift_inherit_without_revalidation")
    assert main([str(claim_path), str(session_path)]) == 0
    assert main([str(fail_claim), str(fail_session)]) == 1


def test_console_entry_point_installed():
    exe = Path(sys.executable).parent / "si-optimus-origin-claim"
    if not exe.exists():
        pytest.skip("console script not installed (run pip install -e .)")
    claim_path, session_path = case_paths("case_01_object_handoff")
    r = subprocess.run([str(exe), str(claim_path), str(session_path)],
                       cwd=ROOT, capture_output=True, text=True, check=False)
    assert r.returncode == 0, r.stdout + r.stderr


def test_existing_episode_examples_still_load():
    # Guard: origin-claim work must not disturb the existing episode fixtures.
    for name in (
        "passing_hand_manipulation_episode.json",
        "failing_missing_provenance_episode.json",
        "hand_swap_continuity_episode.json",
    ):
        data = load(ROOT / "examples" / name)
        assert "episode_id" in data
        assert "origin_claim" not in data
