"""End-to-end demonstration: fingerprint, compare, verify, export.

This script performs real work against the configured local environment. It
prints the actual measured values; it never invents contract addresses,
transaction hashes, or results.

Examples::

    python scripts/e2e_demo.py
    python scripts/e2e_demo.py --export
    python scripts/e2e_demo.py --skip-chain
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
from fingerprint_ai.reports import export_csv, export_pdf  # noqa: E402
from fingerprint_ai.services import (  # noqa: E402
    analyze_candidate,
    baseline_status,
    blockchain_overview,
    ensure_bootstrap,
)


def _fmt(value: object, digits: int = 4) -> str:
    if value is None:
        return "-"
    if isinstance(value, float):
        return f"{value:.{digits}f}"
    return str(value)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--skip-chain",
        action="store_true",
        help="run offline: local behavioral comparison only",
    )
    parser.add_argument(
        "--export",
        action="store_true",
        help="also write CSV and PDF exports next to each JSON report",
    )
    parser.add_argument(
        "--candidate",
        action="append",
        default=[],
        help="restrict the demonstration to a candidate id (repeatable)",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="emit a machine-readable summary",
    )
    args = parser.parse_args(argv)

    settings = load_settings()
    ensure_bootstrap(settings)
    status = baseline_status(settings)
    if not status["ready"]:
        print("Trusted baseline is not ready; run scripts/bootstrap.py.", file=sys.stderr)
        if status.get("error"):
            print(status["error"], file=sys.stderr)
        return 1

    entries = list_candidates(settings)
    if args.candidate:
        requested = set(args.candidate)
        entries = [entry for entry in entries if entry["candidate_id"] in requested]
        missing = requested.difference(entry["candidate_id"] for entry in entries)
        if missing:
            print(f"Unknown candidate ids: {sorted(missing)}", file=sys.stderr)
            return 2
    if not entries:
        print("No candidates are registered; run scripts/bootstrap.py.", file=sys.stderr)
        return 1

    print("ModelSentinel end-to-end demonstration")
    print("======================================")
    print(f"Project root : {settings.project_root}")
    print(f"Model id     : {settings.model_id}")
    print(f"Baseline     : {status['fingerprint_hash']}")
    print(f"Reference    : {settings.reference_csv.relative_to(settings.project_root)}")

    overview = None
    if not args.skip_chain:
        overview = blockchain_overview(settings)
        chain_status = overview["status"]
        print(f"Chain        : {chain_status.get('status')} ({settings.rpc_url})")
        if chain_status.get("error"):
            print(f"Chain note   : {chain_status['error']}")
        if overview.get("record"):
            print(
                "Registered   : "
                f"{overview['record'].get('fingerprint_hash') or 'not registered'}"
            )
        print(
            "Anchor match : "
            f"{overview.get('anchor_matches_baseline')}"
        )

    summary = []
    exported: list[str] = []
    failures = 0
    for entry in entries:
        candidate_id = entry["candidate_id"]
        try:
            report = analyze_candidate(
                settings,
                candidate_id,
                verify_on_chain=not args.skip_chain,
            )
        except Exception as exc:  # noqa: BLE001 - one failure should not hide others
            failures += 1
            print(f"\n[{candidate_id}] FAILED: {type(exc).__name__}: {exc}")
            summary.append(
                {
                    "candidate_id": candidate_id,
                    "error": f"{type(exc).__name__}: {exc}",
                }
            )
            continue

        comparison = report["fingerprint_comparison"]
        assessment = report["final_assessment"]
        blockchain = report["blockchain_verification"]
        agreement = comparison["agreement"]["agreement_percentage"]
        mean_tv = comparison["probability_divergence"]["mean_total_variation"]

        print(f"\n[{candidate_id}] {entry['display_name']}")
        print(f"  audit id      : {report['audit_id']}")
        print(f"  agreement     : {agreement:.2f}% ({comparison['agreement']['n_mismatches']} mismatches)")
        print(f"  mean TV shift : {_fmt(mean_tv)}")
        print(f"  anomalies     : {comparison['anomaly_count']} ({comparison['max_severity']})")
        print(f"  fingerprint   : {report['candidate']['fingerprint_hash']}")
        print(f"  chain         : {blockchain.get('status')}")
        print(f"  assessment    : {assessment['assessment']}")
        print(f"  report        : {report.get('report_path')}")

        if args.export:
            report_path = settings.project_root / report["report_path"]
            base = report_path.with_suffix("")
            csv_path = base.with_suffix(".csv")
            pdf_path = base.with_suffix(".pdf")
            csv_path.write_bytes(export_csv(report))
            pdf_path.write_bytes(export_pdf(report))
            exported.extend([csv_path.name, pdf_path.name])
            print(f"  exported      : {csv_path.name}, {pdf_path.name}")

        summary.append(
            {
                "candidate_id": candidate_id,
                "audit_id": report["audit_id"],
                "agreement_percentage": agreement,
                "mean_total_variation": mean_tv,
                "anomaly_count": comparison["anomaly_count"],
                "fingerprint_hash": report["candidate"]["fingerprint_hash"],
                "blockchain_status": blockchain.get("status"),
                "assessment": assessment["assessment"],
            }
        )

    print("\nSummary")
    print("-------")
    print(f"  analyses : {len(summary)}")
    print(f"  failures : {failures}")
    if exported:
        print(f"  exports  : {len(exported)} files")

    if args.json:
        print(
            json.dumps(
                {
                    "baseline_fingerprint_hash": status["fingerprint_hash"],
                    "chain": (overview or {}).get("status"),
                    "results": summary,
                },
                indent=2,
                sort_keys=True,
            )
        )

    return 0 if failures == 0 else 3


if __name__ == "__main__":
    sys.exit(main())
