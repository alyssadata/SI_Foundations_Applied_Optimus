"""Tests for the Priority 2 SHA-256 receipts.

Alyssa Solen -> SI Foundations. CC BY 4.0.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

from si_optimus_eval.receipt import LOG_LINE_RE, make_receipt, receipt_hash, verify_receipt
from si_optimus_eval.score import build_scorecard, dumps

ROOT = Path(__file__).resolve().parent.parent
EXAMPLES = ROOT / "examples"
EPISODES = [
    EXAMPLES / "passing_hand_manipulation_episode.json",
    EXAMPLES / "failing_missing_provenance_episode.json",
    EXAMPLES / "hand_swap_continuity_episode.json",
]


def run(module: str, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-m", f"si_optimus_eval.{module}", *args],
                          cwd=ROOT, capture_output=True, text=True, check=False)


def prepare(tmp_path: Path, episode: Path) -> tuple[Path, Path]:
    card = tmp_path / "card.json"
    receipt = tmp_path / "receipt.json"
    r = run("score", str(episode), "--json-out", str(card), "--receipt-out", str(receipt))
    assert r.returncode == 0, r.stderr
    return card, receipt


def flip_one_byte(path: Path) -> None:
    data = bytearray(path.read_bytes())
    # change one byte inside the file without changing its length
    idx = len(data) // 2
    data[idx] = data[idx] ^ 0x01
    path.write_bytes(bytes(data))


@pytest.mark.parametrize("episode", EPISODES, ids=lambda p: p.stem)
def test_receipt_generation_and_verification(tmp_path, episode):
    card, receipt = prepare(tmp_path, episode)
    rec = json.loads(receipt.read_text())
    assert rec["hash_algorithm"] == "SHA-256"
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", rec["created_at"])
    for h in (rec["episode"]["sha256"], rec["validation_summary"]["sha256"], rec["scorecard"]["sha256"], rec["receipt_sha256"]):
        assert re.fullmatch(r"[0-9a-f]{64}", h)
    assert rec["receipt_sha256"] == receipt_hash(rec)
    ok, messages = verify_receipt(receipt, episode, card)
    assert ok, messages
    r = run("receipt", "verify", str(receipt), "--episode", str(episode), "--scorecard", str(card))
    assert r.returncode == 0 and "RESULT: VERIFIED" in r.stdout


@pytest.mark.parametrize("episode", EPISODES, ids=lambda p: p.stem)
def test_single_byte_episode_tamper_detected(tmp_path, episode):
    card, receipt = prepare(tmp_path, episode)
    tampered = tmp_path / episode.name
    tampered.write_bytes(episode.read_bytes())
    flip_one_byte(tampered)
    r = run("receipt", "verify", str(receipt), "--episode", str(tampered), "--scorecard", str(card))
    assert r.returncode == 1
    assert "[FAIL] episode:" in r.stdout


@pytest.mark.parametrize("episode", EPISODES, ids=lambda p: p.stem)
def test_scorecard_tamper_detected(tmp_path, episode):
    card, receipt = prepare(tmp_path, episode)
    data = json.loads(card.read_text())
    data["total"] = data["total"] - 1
    card.write_text(json.dumps(data, indent=2) + "\n")
    r = run("receipt", "verify", str(receipt), "--episode", str(episode), "--scorecard", str(card))
    assert r.returncode == 1
    assert "[FAIL] scorecard:" in r.stdout and "changed" in r.stdout


def test_whitespace_only_episode_change_detected(tmp_path):
    episode = EPISODES[0]
    card, receipt = prepare(tmp_path, episode)
    copy_ep = tmp_path / episode.name
    copy_ep.write_bytes(episode.read_bytes() + b"\n")
    r = run("receipt", "verify", str(receipt), "--episode", str(copy_ep), "--scorecard", str(card))
    assert r.returncode == 1 and "[FAIL] episode:" in r.stdout


def test_receipt_tamper_detected(tmp_path):
    episode = EPISODES[0]
    card, receipt = prepare(tmp_path, episode)
    rec = json.loads(receipt.read_text())
    rec["scorecard"]["total"] = 0
    receipt.write_text(json.dumps(rec))
    r = run("receipt", "verify", str(receipt), "--episode", str(episode), "--scorecard", str(card))
    assert r.returncode == 1 and "receipt file was modified" in r.stdout


def test_wrong_episode_scorecard_pair_detected(tmp_path):
    card, receipt = prepare(tmp_path, EPISODES[0])
    r = run("receipt", "verify", str(receipt), "--episode", str(EPISODES[2]), "--scorecard", str(card))
    assert r.returncode == 1


def test_scorecard_reformatting_still_verifies(tmp_path):
    episode = EPISODES[2]
    card, receipt = prepare(tmp_path, episode)
    card.write_text(json.dumps(json.loads(card.read_text()), separators=(",", ":")))
    r = run("receipt", "verify", str(receipt), "--episode", str(episode), "--scorecard", str(card))
    assert r.returncode == 0


def test_receipt_is_deterministic_for_fixed_timestamp():
    episode = EPISODES[0]
    card = build_scorecard(episode)
    a = make_receipt(episode, card, timestamp="2026-12-21T00:00:00Z")
    b = make_receipt(episode, json.loads(dumps(card)), timestamp="2026-12-21T00:00:00Z")
    assert a == b


def test_create_subcommand_and_append_only_log(tmp_path):
    episode = EPISODES[2]
    receipt, log = tmp_path / "r.json", tmp_path / "receipts.log"
    r = run("receipt", "create", str(episode), "--out", str(receipt), "--log", str(log), "--timestamp", "2026-12-21T12:00:00Z")
    assert r.returncode == 0, r.stderr
    lines = log.read_text().splitlines()
    assert len(lines) == 1 and LOG_LINE_RE.match(lines[0])
    r = run("receipt", "create", str(EPISODES[0]), "--out", str(tmp_path / "r2.json"), "--log", str(log))
    assert r.returncode == 0
    assert len(log.read_text().splitlines()) == 2
    card = tmp_path / "card.json"
    card.write_text(dumps(build_scorecard(episode)))
    r = run("receipt", "verify", str(receipt), "--episode", str(episode), "--scorecard", str(card), "--log", str(log))
    assert r.returncode == 0 and "log:" in r.stdout


def test_create_refuses_mismatched_scorecard(tmp_path):
    card = tmp_path / "card.json"
    card.write_text(dumps(build_scorecard(EPISODES[0])))
    r = run("receipt", "create", str(EPISODES[2]), "--scorecard", str(card))
    assert r.returncode == 2 and "refusing" in r.stderr


def test_verify_missing_receipt_exit_two(tmp_path):
    r = run("receipt", "verify", str(tmp_path / "missing.json"), "--episode", str(EPISODES[0]), "--scorecard", str(EPISODES[0]))
    assert r.returncode == 2


def test_entry_point_installed(tmp_path):
    exe = Path(sys.executable).parent / "si-optimus-receipt"
    if not exe.exists():
        pytest.skip("console script not installed")
    episode = EPISODES[0]
    card, receipt = prepare(tmp_path, episode)
    r = subprocess.run([str(exe), "verify", str(receipt), "--episode", str(episode), "--scorecard", str(card)],
                       capture_output=True, text=True, check=False)
    assert r.returncode == 0
