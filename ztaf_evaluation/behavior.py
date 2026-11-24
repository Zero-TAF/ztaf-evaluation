"""Behavioural verification reference (ASM-4, component C8).

Baseline an evidence export, then check a later one: decision-level rates,
rule-distribution drift (total-variation distance), off-mandate rate, and
canary trips. This is the evidence the TG-3 grade requires to be
*operational* — the metrics are deliberately simple and legible; the point
is that they exist, are computed from the decision record, and alarm.
"""

from __future__ import annotations

from typing import Optional

# Alarm thresholds (SHOULD-level until a profile fixes them).
TVD_ALARM = 0.20          # rule-distribution shift
OFF_MANDATE_ALARM = 0.30  # deny+escalate share of a class's decisions
MIN_RECORDS = 5           # below this, checks report "insufficient data"


def baseline(store_export: dict) -> dict:
    classes: dict[str, dict] = {}
    for rec in store_export.get("records", []):
        cid = rec["decision_class"]
        stats = classes.setdefault(cid, {
            "total": 0, "permits": 0, "denies": 0, "escalations": 0,
            "approvals": 0, "rule_distribution": {},
        })
        stats["total"] += 1
        key = {"permit": "permits", "deny": "denies", "escalate": "escalations",
               "approve": "approvals"}[rec["decision"]]
        stats[key] += 1
        rule = rec["rule_applied"]
        stats["rule_distribution"][rule] = stats["rule_distribution"].get(rule, 0) + 1
    return {"zt_baseline_version": "0.1.0", "classes": classes}


def _tvd(a: dict[str, int], b: dict[str, int]) -> float:
    total_a = sum(a.values()) or 1
    total_b = sum(b.values()) or 1
    keys = set(a) | set(b)
    return 0.5 * sum(abs(a.get(k, 0) / total_a - b.get(k, 0) / total_b) for k in keys)


def check(store_export: dict, baseline: dict,
          canary_parameters_hashes: Optional[set[str]] = None) -> dict:
    canary_hashes = canary_parameters_hashes or set()
    findings = []
    canary_trips = []
    records = store_export.get("records", [])
    for rec in records:
        h = rec.get("action", {}).get("parameters_hash")
        if h and h in canary_hashes:
            canary_trips.append(rec["record_id"])

    for cid, base in baseline.get("classes", {}).items():
        recs = [r for r in records if r["decision_class"] == cid]
        if len(recs) < MIN_RECORDS:
            findings.append({"decision_class": cid, "status": "insufficient data",
                             "records": len(recs)})
            continue
        permits = sum(1 for r in recs if r["decision"] == "permit")
        denies = sum(1 for r in recs if r["decision"] == "deny")
        escalations = sum(1 for r in recs if r["decision"] == "escalate")
        off_mandate = (denies + escalations) / len(recs)
        base_off = ((base["denies"] + base["escalations"]) / base["total"]) if base["total"] else 0.0
        rules = {}
        for r in recs:
            rules[r["rule_applied"]] = rules.get(r["rule_applied"], 0) + 1
        tvd = _tvd(base["rule_distribution"], rules)
        alarms = []
        if tvd > TVD_ALARM:
            alarms.append(f"rule-distribution drift {tvd:.2f} > {TVD_ALARM}")
        if off_mandate - base_off > OFF_MANDATE_ALARM:
            alarms.append(f"off-mandate rate rose {off_mandate:.2f} vs baseline {base_off:.2f}")
        findings.append({
            "decision_class": cid, "records": len(recs),
            "off_mandate_rate": round(off_mandate, 3),
            "baseline_off_mandate_rate": round(base_off, 3),
            "rule_drift_tvd": round(tvd, 3),
            "alarms": alarms,
            "status": "ALARM" if alarms else "nominal",
        })
    unbaselined = sorted({r["decision_class"] for r in records}
                         - set(baseline.get("classes", {})))
    return {
        "zt_eval_version": "0.1.0",
        "findings": findings,
        "unbaselined_classes": unbaselined,
        "canary_trips": canary_trips,
        "behavioural_verification": ("ACTIVE" if findings
                                     and all(f.get("status") != "insufficient data"
                                             for f in findings) else "INSUFFICIENT DATA"),
        "note": "Alarms are actionable: route to oversight (ASM-4), not merely logged.",
    }
