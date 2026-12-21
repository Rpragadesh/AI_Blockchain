"""Create or validate the trusted baseline and demonstration candidates.

Examples::

    python scripts/bootstrap.py
    python scripts/bootstrap.py --force
    python scripts/bootstrap.py --register --analyze

The script is intentionally non-destructive unless ``--force`` is supplied.
``--force`` retrains the local trusted baseline and regenerates the sample
candidates; it never overwrites an on-chain record.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from fingerprint_ai.config import load_settings  # noqa: E402
from fingerprint_ai.models import list_candidates  # noqa: E402
from fingerprint_ai.services import (  # noqa: E402
    BaselineIntegrityError,
    analyze_candidate,
    baseline_status,
    blockchain_overview,
    ensure_bootstrap,
    register_baseline_on_chain,
)


def _print_baseline(status: dict) -> None:
    print("Trusted baseline")
    print("----------------")
    print(f"  model id        : {status['model_id']}")
    print(f"  ready           : {status['ready']}")
    print(f"  algorithm       : {status['algorithm'] or '-'}")
    print(f"  trained at      : {status['trained_at'] or '-'}")
    print(f"  artifact sha256 : {status['artifact_sha256'] or '-'}")
    print(f"  fingerprint     : {status['fingerprint_hash'] or '-'}")
    print(f"  candidates      : {status['candidate_count']}")
    if status.get("error"):
        print(f"  error           : {status['error']}")


def _print_chain(settings) -> None:
    overview = blockchain_overview(settings)
    status = overview["status"]
    print("\nBlockchain")
    print("----------")
    print(f"  rpc             : {status.get('rpc_url')}")
    print(f"  status          : {status.get('status')}")
    if status.get("error"):
        print(f"  note            : {status['error']}")
    deployment = overview.get("deployment") or {}
    print(f"  contract        : {deployment.get('address') or '-'}")
    record = overview.get("record") or {}
    print(f"  registered hash : {record.get('fingerprint_hash') or '-'}")
    if overview.get("baseline_fingerprint_hash"):
        print(
            "  anchor matches  : "
            f"{overview.get('anchor_matches_baseline')}"
        )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--force",
        action="store_true",
        help="retrain the trusted baseline and regenerate demonstration candidates",
    )
    parser.add_argument(
        "--register",
        action="store_true",
        help="register the trusted baseline fingerprint on the configured chain",
    )
    parser.add_argument(
        "--analyze",
        action="store_true",
        help="analyze every registered candidate after bootstrapping",
    )
    parser.add_argument(
        "--skip-chain",
        action="store_true",
        help="skip all blockchain reads and writes",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="print the final status as JSON instead of human-readable text",
    )
    args = parser.parse_args(argv)

    settings = load_settings()
    ensure_bootstrap(
        settings,
        force=args.force,
        regenerate_candidates=args.force,
    )
    status = baseline_status(settings)
    if not status["ready"]:
        print("Baseline is not ready after bootstrap.", file=sys.stderr)
        if status.get("error"):
            print(status["error"], file=sys.stderr)
        return 1

    exit_code = 0
    if args.register and not args.skip_chain:
        try:
            result = register_baseline_on_chain(settings)
            print(f"\nChain registration: {result['status']}")
            print(f"  {result.get('message', '')}")
            if result.get("transaction_hash"):
                print(f"  transaction: {result['transaction_hash']}")
            if result.get("block_number") is not None:
                print(f"  block      : {result['block_number']}")
        except BaselineIntegrityError as exc:
            print(f"\nChain registration failed: {exc}", file=sys.stderr)
            exit_code = 2

    analyses = []
    if args.analyze:
        print("\nCandidate analyses")
        print("------------------")
        for entry in list_candidates(settings):
            try:
                report = analyze_candidate(
                    settings,
                    entry["candidate_id"],
                    verify_on_chain=not args.skip_chain,
                )
            except Exception as exc:  # noqa: BLE001 - reported per candidate
                print(f"  {entry['candidate_id']:<24} FAILED: {exc}")
                exit_code = 3
                continue
            assessment = report["final_assessment"]
            agreement = report["fingerprint_comparison"]["agreement"][
                "agreement_percentage"
            ]
            analyses.append(
                {
                    "audit_id": report["audit_id"],
                    "candidate_id": entry["candidate_id"],
                    "agreement_percentage": agreement,
                    "assessment": assessment["assessment"],
                    "blockchain_status": assessment["blockchain_status"],
                }
            )
            print(
                f"  {entry['candidate_id']:<24} agreement={agreement:6.2f}%  "
                f"assessment={assessment['assessment']}  "
                f"chain={assessment['blockchain_status']}"
            )

    if args.json:
        payload = {
            "baseline": status,
            "candidates": [entry["candidate_id"] for entry in list_candidates(settings)],
            "analyses": analyses,
        }
        print(json.dumps(payload, indent=2, sort_keys=True))
    else:
        _print_baseline(status)
        if not args.skip_chain:
            _print_chain(settings)
        if not args.analyze:
            print(
                "\nNext: python scripts/e2e_demo.py "
                "(runs every analysis and exports JSON/CSV/PDF reports)."
            )
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
