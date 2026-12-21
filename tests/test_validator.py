"""Tests for the Priority 1 episode validator.

Alyssa Solen → SI Foundations. CC BY 4.0.
"""
from __future__ import annotations

import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest
from rdflib import RDF, Graph

from si_optimus_eval.validate import (
    OPT,
    SI,
    main,
    to_rdf,
    validate_episode,
    validate_json_schema,
    validate_shacl,
)

ROOT = Path(__file__).resolve().parent.parent
PASSING = ROOT / "examples" / "passing_hand_manipulation_episode.json"
FAILING = ROOT / "examples" / "failing_missing_provenance_episode.json"


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def run_cli(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-m", "si_optimus_eval.validate", *args],
        cwd=ROOT, capture_output=True, text=True, check=False,
    )


# --- schema files are valid -------------------------------------------------

def test_schema_is_valid_draft_2020_12():
    from jsonschema import Draft202012Validator

    Draft202012Validator.check_schema(load(ROOT / "schemas" / "episode.schema.json"))


def test_shapes_parse_as_turtle():
    g = Graph()
    g.parse(ROOT / "ontology" / "optimus-episode-shapes.ttl", format="turtle")
    assert len(g) > 0


def test_context_uses_ontology_v1_1_namespace():
    ctx = load(ROOT / "ontology" / "episode-context.jsonld")["@context"]
    assert ctx["si"] == "https://awakeningcodex.com/ontology/si-foundations/v1#"


# --- passing example --------------------------------------------------------

def test_passing_example_passes_json_schema():
    assert validate_json_schema(load(PASSING)) == []


def test_passing_example_passes_shacl():
    conforms, violations = validate_shacl(to_rdf(load(PASSING)))
    assert conforms, violations


def test_passing_example_report_passes():
    report = validate_episode(PASSING)
    assert report.passed
    assert report.to_dict()["result"] == "PASS"


def test_passing_example_rdf_uses_ontology_classes():
    g = to_rdf(load(PASSING))
    assert (None, RDF.type, OPT.EmbodiedEpisode) in g
    prov = g.value(None, SI.hasProvenance)
    assert (prov, RDF.type, SI.Provenance) in g
    assert (None, RDF.type, SI.ControlledPerturbationEvent) in g
    assert (None, SI.hasOperator, None) in g


# --- failing example --------------------------------------------------------

def test_failing_example_fails_json_schema_with_expected_errors():
    errors = validate_json_schema(load(FAILING))
    messages = " | ".join(f"{e['path']}: {e['message']}" for e in errors)
    assert "/: 'authorization' is a required property" in messages
    assert "/: 'source_binding' is a required property" in messages
    assert "/provenance: 'hand_hardware' is a required property" in messages
    assert "/execution: 'perturbations' is a required property" in messages


def test_failing_example_fails_shacl_with_expected_violations():
    conforms, violations = validate_shacl(to_rdf(load(FAILING)))
    assert not conforms
    messages = [v["message"] for v in violations]
    assert any("Authorization: episode has no operator authorization record" in m for m in messages)
    assert any("hand/actuator hardware build is not recorded" in m for m in messages)
    assert any("Source-binding: episode has no source-binding record" in m for m in messages)
    assert any("requires prior_build_id" in m for m in messages)
    for v in violations:
        assert v["focus_node"] and v["path"] and v["message"]


def test_failing_example_report_fails():
    assert not validate_episode(FAILING).passed


# --- targeted mutations of the passing example ------------------------------

def write_tmp(tmp_path: Path, data: dict) -> Path:
    p = tmp_path / "episode.json"
    p.write_text(json.dumps(data), encoding="utf-8")
    return p


def test_missing_operator_fails(tmp_path):
    data = copy.deepcopy(load(PASSING))
    del data["provenance"]["operator_or_teleoperation"]
    report = validate_episode(write_tmp(tmp_path, data))
    assert not report.passed
    assert any("operator_or_teleoperation" in e["message"] for e in report.schema_errors)
    assert any("operator or teleoperation ID is not recorded" in v["message"] for v in report.shacl_violations)


def test_bad_hash_fails_schema(tmp_path):
    data = copy.deepcopy(load(PASSING))
    data["provenance"]["planner"]["artifact_sha256"] = "not-a-hash"
    report = validate_episode(write_tmp(tmp_path, data))
    assert not report.passed
    assert any(e["path"] == "/provenance/planner/artifact_sha256" for e in report.schema_errors)


def test_hand_swap_without_post_evaluation_fails_shacl(tmp_path):
    data = copy.deepcopy(load(PASSING))
    data["continuity"]["change_type"] = "hand_swap"
    del data["continuity"]["continuity_record"]["post_update_evaluation_id"]
    report = validate_episode(write_tmp(tmp_path, data))
    assert report.schema_errors == []
    assert not report.shacl_conforms
    assert any("pre- and post-update evaluations" in v["message"] for v in report.shacl_violations)


def test_undefined_bystander_zone_fails_shacl(tmp_path):
    data = copy.deepcopy(load(PASSING))
    data["authorization"]["bystander_zone"]["policy"] = "no_zone_defined"
    report = validate_episode(write_tmp(tmp_path, data))
    assert not report.passed
    assert any("bystander zone policy" in v["message"] for v in report.shacl_violations)


# --- CLI --------------------------------------------------------------------

def test_cli_passing_exit_code_zero():
    r = run_cli(str(PASSING))
    assert r.returncode == 0, r.stdout + r.stderr
    assert "RESULT: PASS" in r.stdout


def test_cli_failing_exit_code_one_and_diagnostics():
    r = run_cli(str(FAILING))
    assert r.returncode == 1
    assert "RESULT: FAIL" in r.stdout
    assert "focus node:" in r.stdout and "path:" in r.stdout and "message:" in r.stdout


def test_cli_json_output():
    r = run_cli(str(FAILING), "--json")
    assert r.returncode == 1
    out = json.loads(r.stdout)
    assert out["result"] == "FAIL"
    assert out["json_schema"]["status"] == "FAIL"
    assert out["shacl"]["status"] == "FAIL"
    r2 = run_cli(str(PASSING), "--json")
    assert r2.returncode == 0
    assert json.loads(r2.stdout)["result"] == "PASS"


def test_cli_missing_file_exit_code_two():
    r = run_cli(str(ROOT / "examples" / "does-not-exist.json"))
    assert r.returncode == 2


def test_main_returns_exit_codes():
    assert main([str(PASSING)]) == 0
    assert main([str(FAILING)]) == 1


def test_console_entry_point_installed():
    exe = Path(sys.executable).parent / "si-optimus-validate"
    if not exe.exists():
        pytest.skip("console script not installed (run pip install -e .)")
    r = subprocess.run([str(exe), str(PASSING)], cwd=ROOT, capture_output=True, text=True, check=False)
    assert r.returncode == 0, r.stdout + r.stderr
