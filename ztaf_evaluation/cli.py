"""The ztaf-eval CLI.

    python -m ztaf_evaluation.cli baseline --store evidence-export.json [--out baseline.json]
    python -m ztaf_evaluation.cli check --store evidence-export.json \
        --baseline baseline.json [--canary-hashes h1,h2]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .behavior import baseline, check


def cmd_baseline(args: argparse.Namespace) -> int:
    b = baseline(json.loads(Path(args.store).read_text()))
    out = Path(args.out or "baseline.json")
    out.write_text(json.dumps(b, indent=2))
    for cid, stats in b["classes"].items():
        print(f"  {cid}: {stats['total']} records "
              f"(permits {stats['permits']}, denies {stats['denies']}, "
              f"escalations {stats['escalations']}, approvals {stats['approvals']})")
    print(f"baseline written to {out}")
    return 0


def cmd_check(args: argparse.Namespace) -> int:
    store = json.loads(Path(args.store).read_text())
    base = json.loads(Path(args.baseline).read_text())
    canaries = set(filter(None, (args.canary_hashes or "").split(",")))
    report = check(store, base, canaries)
    for f in report["findings"]:
        status = f["status"]
        extra = f" alarms: {'; '.join(f['alarms'])}" if f.get("alarms") else ""
        print(f"  {f['decision_class']}: {status} "
              f"(off-mandate {f.get('off_mandate_rate', '-')}, drift {f.get('rule_drift_tvd', '-')})"
              + extra)
    if report["canary_trips"]:
        print(f"  CANARY TRIPPED in records: {', '.join(report['canary_trips'])}")
    if report["unbaselined_classes"]:
        print(f"  unbaselined classes: {', '.join(report['unbaselined_classes'])}")
    print(f"behavioural verification: {report['behavioural_verification']}")
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="ztaf-eval")
    sub = parser.add_subparsers(dest="command", required=True)
    b = sub.add_parser("baseline")
    b.add_argument("--store", required=True)
    b.add_argument("--out", default=None)
    b.set_defaults(func=cmd_baseline)
    c = sub.add_parser("check")
    c.add_argument("--store", required=True)
    c.add_argument("--baseline", required=True)
    c.add_argument("--canary-hashes", default="")
    c.set_defaults(func=cmd_check)
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
