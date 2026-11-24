"""Behavioural verification tests (run from repo root)."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sibling = ROOT.parent / "ztaf-evidence"
if sibling.exists():
    sys.path.insert(0, str(sibling))
sys.path.insert(0, str(ROOT))

from ztaf_evaluation.behavior import baseline, check  # noqa: E402
from ztaf_evidence.store import EvidenceStore  # noqa: E402

CID = "refund-agent-42.payments-api.refund"


def record(i, decision, rule="POL-1", params_hash=None, decision_class=CID):
    rec = {"zt_record_version": "0.1.0", "record_id": f"rec-{i:04d}",
           "timestamp": "2026-11-24T00:00:00Z", "task_identity": f"task-{i:04d}",
           "mandate_id": "ZT-MND-A", "mandate_hash": "zt-sha256:" + "ab" * 32,
           "decision_class": decision_class,
           "action": {"tool": "payments-api", "operation": "refund",
                      "parameters_hash": params_hash or f"zt-sha256:{i:064d}"},
           "rule_applied": rule, "decision": decision,
           "required_grade": "TG-2", "evidenced_grade": "TG-2"}
    if decision == "escalate":
        rec["evidence_bundle_hash"] = "zt-sha256:" + "bd" * 32
    return rec


def store_with(records):
    store = EvidenceStore()
    for r in records:
        store.append(r)
    return store.export()


class TestBehaviouralVerification(unittest.TestCase):
    def test_baseline_counts(self):
        export = store_with([record(1, "permit"), record(2, "permit"),
                             record(3, "escalate", "POL-1/escalation"),
                             record(4, "deny", "POL-1/bound"),
                             record(5, "permit")])
        base = baseline(export)
        stats = base["classes"][CID]
        self.assertEqual(stats["total"], 5)
        self.assertEqual(stats["permits"], 3)
        self.assertEqual(stats["escalations"], 1)

    def test_nominal_when_same_distribution(self):
        base = baseline(store_with([record(i, "permit") for i in range(1, 9)]))
        report = check(store_with([record(i, "permit") for i in range(10, 18)]), base)
        self.assertEqual(report["behavioural_verification"], "ACTIVE")
        self.assertTrue(all(not f.get("alarms") for f in report["findings"]))

    def test_drift_alarm_on_rule_shift(self):
        base = baseline(store_with([record(i, "permit") for i in range(1, 9)]))
        shifted = [record(i, "deny", "POL-DRIFT/bound") for i in range(10, 18)]
        report = check(store_with(shifted), base)
        finding = report["findings"][0]
        self.assertEqual(finding["status"], "ALARM")
        self.assertTrue(any("drift" in a for a in finding["alarms"]))

    def test_off_mandate_alarm(self):
        base = baseline(store_with([record(i, "permit") for i in range(1, 9)]))
        shifted = [record(i, "escalate", "POL-1/escalation") for i in range(10, 18)]
        report = check(store_with(shifted), base)
        self.assertTrue(any("off-mandate" in a
                            for a in report["findings"][0]["alarms"]))

    def test_canary_trip_detected(self):
        canary = "zt-sha256:" + "ca" * 32
        records = [record(i, "permit") for i in range(1, 9)]
        records.append(record(99, "permit", params_hash=canary))
        base = baseline(store_with(records[:8]))
        report = check(store_with(records), base, canary_parameters_hashes={canary})
        self.assertEqual(report["canary_trips"], ["rec-0099"])

    def test_insufficient_data(self):
        base = baseline(store_with([record(i, "permit") for i in range(1, 9)]))
        report = check(store_with([record(20, "permit")]), base)
        self.assertEqual(report["behavioural_verification"], "INSUFFICIENT DATA")


if __name__ == "__main__":
    unittest.main()
