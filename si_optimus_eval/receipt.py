"""Tamper-evident SHA-256 receipts for scored episodes.

Follows the receipt pattern in Alyssa Solen's Emergent-Agency repository
(https://github.com/alyssadata/Emergent-Agency): an artifact is bound to a
receipt that records an ISO timestamp and SHA-256:<64 lowercase hex>, and an
optional append-only log line lists the timestamp, artifact, and hash. Here the
receipt binds:

  - the episode file (SHA-256 over the exact file bytes, as in Emergent-Agency)
  - the validation summary (SHA-256 over its canonical JSON)
  - the scorecard (SHA-256 over its canonical JSON, so re-formatting the
    scorecard file does not break verification, but any content change does)
  - a UTC ISO-8601 timestamp and the tool version

The receipt hash is the SHA-256 over the canonical JSON of the receipt without
its receipt_sha256 field, so editing the receipt itself is also detected.

Usage:
  si-optimus-receipt create <episode.json> [--scorecard scorecard.json] --out receipt.json [--log log.md]
  si-optimus-receipt verify <receipt.json> --episode <episode.json> --scorecard <scorecard.json> [--log log.md]
  si-optimus-score <episode.json> --json-out scorecard.json --receipt-out receipt.json

Verify exit codes: 0 = all hashes match, 1 = tampering or mismatch (the message
names which artifact changed), 2 = input error.

A receipt proves that the episode, validation summary, and scorecard have not
changed since the receipt was issued. It does not prove the episode is safe,
unscripted, or correctly scored by a human.

Alyssa Solen -> SI Foundations. CC BY 4.0.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from si_optimus_eval import __version__
from si_optimus_eval.score import build_scorecard
from si_optimus_eval.validate import InputError

RECEIPT_VERSION = "1.0.0"
HASH_ALGORITHM = "SHA-256"
LOG_LINE_RE = re.compile(
    r"^(?P<timestamp>\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z)\s+(?P<artifact>\S+)\s+SHA-256:(?P<hash>[0-9a-f]{64})\s*$"
)


def canonical_json(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    try:
        return sha256_bytes(path.read_bytes())
    except FileNotFoundError as exc:
        raise InputError(f"file not found: {path}") from exc


def load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise InputError(f"file not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise InputError(f"invalid JSON in {path}: {exc}") from exc


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def receipt_hash(receipt: dict[str, Any]) -> str:
    body = {k: v for k, v in receipt.items() if k != "receipt_sha256"}
    return sha256_bytes(canonical_json(body))


def make_receipt(
    episode_path: Path,
    card: dict[str, Any],
    scorecard_path: Path | None = None,
    timestamp: str | None = None,
) -> dict[str, Any]:
    receipt: dict[str, Any] = {
        "receipt_version": RECEIPT_VERSION,
        "hash_algorithm": HASH_ALGORITHM,
        "tool": "si-optimus-eval",
        "tool_version": __version__,
        "created_at": timestamp or utc_now(),
        "episode_id": card["episode"].get("episode_id"),
        "episode": {"file": episode_path.name, "sha256": sha256_file(episode_path)},
        "validation_summary": {
            "result": card["validation"]["result"],
            "sha256": sha256_bytes(canonical_json(card["validation"])),
        },
        "scorecard": {
            "file": scorecard_path.name if scorecard_path else None,
            "sha256": sha256_bytes(canonical_json(card)),
            "total": card["total"],
            "max_total": card["max_total"],
        },
    }
    receipt["receipt_sha256"] = receipt_hash(receipt)
    return receipt


def receipt_log_line(receipt: dict[str, Any], artifact_name: str) -> str:
    return f"{receipt['created_at']}  {artifact_name}  SHA-256:{receipt['receipt_sha256']}"


def append_log(log_path: Path, line: str) -> None:
    with log_path.open("a", encoding="utf-8") as fh:
        fh.write(line + "\n")


def verify_receipt(
    receipt_path: Path,
    episode_path: Path,
    scorecard_path: Path,
    log_path: Path | None = None,
) -> tuple[bool, list[str]]:
    receipt = load_json(receipt_path)
    if not isinstance(receipt, dict):
        raise InputError(f"{receipt_path}: receipt must be a JSON object")
    for key in ("episode", "validation_summary", "scorecard", "receipt_sha256", "created_at"):
        if key not in receipt:
            raise InputError(f"{receipt_path}: receipt is missing '{key}'")
    card = load_json(scorecard_path)
    if not isinstance(card, dict) or "validation" not in card:
        raise InputError(f"{scorecard_path}: not a scorecard JSON produced by si-optimus-score")

    problems: list[str] = []
    ok: list[str] = []

    expected_receipt = receipt_hash(receipt)
    if expected_receipt != receipt["receipt_sha256"]:
        problems.append("receipt: receipt file was modified after it was issued (receipt_sha256 does not match its contents)")
    else:
        ok.append("receipt: receipt contents match receipt_sha256")

    actual_episode = sha256_file(episode_path)
    if actual_episode != receipt["episode"].get("sha256"):
        problems.append(f"episode: {episode_path.name} changed (SHA-256 {actual_episode} != receipt {receipt['episode'].get('sha256')})")
    else:
        ok.append(f"episode: {episode_path.name} matches receipt")

    actual_card = sha256_bytes(canonical_json(card))
    if actual_card != receipt["scorecard"].get("sha256"):
        problems.append(f"scorecard: {scorecard_path.name} changed (SHA-256 {actual_card} != receipt {receipt['scorecard'].get('sha256')})")
    else:
        ok.append(f"scorecard: {scorecard_path.name} matches receipt")

    actual_validation = sha256_bytes(canonical_json(card["validation"]))
    if actual_validation != receipt["validation_summary"].get("sha256"):
        problems.append("validation summary: scorecard validation summary does not match the receipt")
    else:
        ok.append("validation summary: matches receipt")

    # Recompute the scorecard from the episode so a scorecard that was edited
    # and then re-receipted inconsistently, or paired with another episode, is caught.
    try:
        recomputed = build_scorecard(episode_path)
    except (InputError, json.JSONDecodeError):
        recomputed = None
    if recomputed is None:
        problems.append("episode: cannot be parsed as an episode JSON, so the scorecard cannot be recomputed")
    elif canonical_json(recomputed) != canonical_json(card):
        problems.append("scorecard: does not match the scorecard recomputed from the episode (wrong episode/scorecard pair or altered scorecard)")
    else:
        ok.append("scorecard: matches the scorecard recomputed from the episode")

    if receipt.get("tool_version") != __version__:
        ok.append(f"note: receipt was issued by tool version {receipt.get('tool_version')}; this verifier is {__version__}")

    if log_path is not None:
        try:
            lines = log_path.read_text(encoding="utf-8").splitlines()
        except FileNotFoundError as exc:
            raise InputError(f"file not found: {log_path}") from exc
        matches = [m for m in (LOG_LINE_RE.match(line) for line in lines) if m]
        if any(m["hash"] == receipt["receipt_sha256"] for m in matches):
            ok.append(f"log: {log_path.name} contains a receipt line for this receipt")
        else:
            problems.append(f"log: {log_path.name} has no valid receipt line with SHA-256:{receipt['receipt_sha256']}")

    return (not problems), ok + problems


def cmd_create(args: argparse.Namespace) -> int:
    card = load_json(args.scorecard) if args.scorecard else build_scorecard(args.episode)
    if not isinstance(card, dict) or "validation" not in card:
        raise InputError("scorecard must be a JSON scorecard produced by si-optimus-score")
    if canonical_json(card) != canonical_json(build_scorecard(args.episode)):
        raise InputError("scorecard does not match the scorecard recomputed from this episode; refusing to issue a receipt")
    receipt = make_receipt(args.episode, card, scorecard_path=args.scorecard, timestamp=args.timestamp)
    text = json.dumps(receipt, indent=2) + "\n"
    if args.out:
        args.out.write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)
    line = receipt_log_line(receipt, args.out.name if args.out else "receipt.json")
    if args.log:
        append_log(args.log, line)
    if args.out:
        print(line)
    else:
        print(line, file=sys.stderr)
    return 0


def cmd_verify(args: argparse.Namespace) -> int:
    passed, messages = verify_receipt(args.receipt, args.episode, args.scorecard, args.log)
    print("SI Foundations Applied Optimus - receipt verification")
    print(f"Receipt:   {args.receipt}")
    print(f"Episode:   {args.episode}")
    print(f"Scorecard: {args.scorecard}")
    for m in messages:
        is_fail = " changed" in m or "modified" in m or "does not match" in m or "no valid receipt line" in m
        print(f"  {'[FAIL]' if is_fail else ('[NOTE]' if m.startswith('note:') else '[OK]')} {m}")
    print(f"RESULT: {'VERIFIED' if passed else 'TAMPERED OR MISMATCHED'}")
    return 0 if passed else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="si-optimus-receipt", description="Create or verify SHA-256 receipts for scored episodes.")
    sub = parser.add_subparsers(dest="command", required=True)

    create = sub.add_parser("create", help="Create a receipt for an episode and its scorecard")
    create.add_argument("episode", type=Path)
    create.add_argument("--scorecard", type=Path, help="JSON scorecard from si-optimus-score (recomputed if omitted)")
    create.add_argument("--out", type=Path, help="Write the receipt JSON here (default: stdout)")
    create.add_argument("--log", type=Path, help="Append the receipt line to this append-only log")
    create.add_argument("--timestamp", help="Override the UTC timestamp (YYYY-MM-DDTHH:MM:SSZ), for reproducible tests")

    verify = sub.add_parser("verify", help="Verify a receipt against an episode and scorecard")
    verify.add_argument("receipt", type=Path)
    verify.add_argument("--episode", type=Path, required=True)
    verify.add_argument("--scorecard", type=Path, required=True)
    verify.add_argument("--log", type=Path, help="Also check that this log contains the receipt line")

    args = parser.parse_args(argv)
    try:
        if args.command == "create" and args.timestamp and not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", args.timestamp):
            raise InputError("--timestamp must be UTC ISO-8601 like 2026-12-21T23:30:00Z")
        return cmd_create(args) if args.command == "create" else cmd_verify(args)
    except (InputError, OSError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
