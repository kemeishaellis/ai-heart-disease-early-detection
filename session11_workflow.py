"""Synthetic-only Session 11 heart-disease workflow, NOT for clinical use."""
from __future__ import annotations

import argparse
import json
import math
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

from clustering import assign_cluster

DEMO_PATIENT = {"patient_id": "SYN-001", "age": 54, "systolic_bp": 142,
                "total_cholesterol": 208, "resting_hr": 74}
DEMO_REFERENCE = [
    {"name": "Fictional A", "age": 52, "systolic_bp": 120, "total_cholesterol": 186},
    {"name": "Fictional C", "age": 48, "systolic_bp": 118, "total_cholesterol": 180},
    {"name": "Fictional D", "age": 65, "systolic_bp": 148, "total_cholesterol": 220},
    {"name": "Fictional B", "age": 67, "systolic_bp": 151, "total_cholesterol": 225},
]
DEMO_RULES = {"version": "demo-v1", "required": ["age", "systolic_bp", "total_cholesterol"],
              "review_bp": 140, "plausible": {"age": (18, 120), "systolic_bp": (60, 250),
                                            "total_cholesterol": (70, 500)}}

# 1: De-identification placeholder (not an approved HIPAA protocol).
def deidentify_reference_records(rows):
    banned = {"name", "email", "phone", "patient_id", "address"}
    return [{k: v for k, v in row.items() if k not in banned} for row in rows]

# 2: Reference-quality screening; do not silently remove unusual values.
def verify_reference_data(rows):
    required = DEMO_RULES["required"]
    def valid(r):
        return all(isinstance(r.get(k), (int, float)) and
                   not isinstance(r.get(k), bool) and math.isfinite(r[k]) for k in required)
    return {"valid": [r for r in rows if valid(r)],
            "flag_count": sum(not valid(r) for r in rows)}

# 3: Versioned demonstration standards, never LLM-created medical thresholds.
def load_demo_standards(reference, rules):
    if not reference["valid"] or not rules["version"].startswith("demo-"):
        raise ValueError("Synthetic reference or rules missing")
    return rules

# 4: Restrict tool access to consented synthetic-only test context.
def authorize_access(patient_id, consent, purpose):
    return patient_id.startswith("SYN-") and consent is True and purpose == "demo"

# 5: Simulated EHR retrieval (no network access, credentials or real records).
def retrieve_patient_data(patient, authorized):
    if not authorized:
        raise PermissionError("Synthetic data access denied")
    return {k: v for k, v in patient.items() if k != "patient_id"}

# 6: Validate patient records and flag incomplete, invalid or unusual data.
def verify_patient_data(observations, rules):
    missing = [k for k in rules["required"] if observations.get(k) is None]
    invalid = [k for k in rules["required"] if k not in missing and
               (isinstance(observations[k], bool) or
                not isinstance(observations[k], (int, float)))]
    unusual = [k for k, (low, high) in rules["plausible"].items()
               if isinstance(observations.get(k), (int, float))
               and not isinstance(observations.get(k), bool)
               and not low <= observations[k] <= high]
    return {"values": observations, "flags": missing + invalid + unusual,
            "missing": missing, "invalid": invalid}

# 7: assign_cluster is shared with the standalone protocol tests.

# 8: Deterministic safety and eligibility decision point.
def route_for_review(validated, cluster, rules):
    if validated["flags"] or cluster is None:
        return "quality_review_required"
    if validated["values"]["systolic_bp"] >= rules["review_bp"]:
        return "clinician_review_required"
    return "demo_routine"

# 9: Human-review placeholder, not a clinician's actual authorization.
def clinician_review_placeholder(route):
    return "awaiting_real_clinician" if route != "demo_routine" else "simulation_only"

# 10: A local language model can draft text but cannot change the route.
def explain_result(cluster, route, review):
    value = "unassigned" if cluster is None else str(cluster)
    return (f"SYNTHETIC DEMO ONLY. Cluster: {value} (unordered). Route: {route}. "
            f"Review: {review}. Not medical advice.")


def draft_summary(model, facts):
    prompt = ("Write one sentence for a classroom reviewer stating the route and "
              "review status. Do not infer risk, diagnose or advise. Facts: " + facts)
    payload = {"model": model, "prompt": prompt, "stream": False,
               "options": {"temperature": 0, "num_predict": 80}}
    request = Request("http://127.0.0.1:11434/api/generate",
                      data=json.dumps(payload).encode(),
                      headers={"Content-Type": "application/json"})
    with urlopen(request, timeout=30) as response:
        result = json.load(response)
    if not isinstance(result, dict) or result.get("done") is not True:
        raise ValueError("Incomplete model response")
    text = result.get("response")
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Empty model response")
    return text.strip()


# 11: Local output and audit entry without patient identifiers.
def record_output(phase, message, audit):
    audit.append({"phase": phase, "event": "demo_completed", "synthetic": True,
                  "utc": datetime.now(timezone.utc).isoformat()})
    return {"phase": phase, "message": message}

# 12: Synthetic wearable update that feeds back into patient validation.
def update_from_wearable(patient, authorized):
    if not authorized:
        raise PermissionError("Wearable mock access denied")
    return {**patient, "resting_hr": 79, "observation_time": "2026-11-23T00:00:00Z"}

def run_workflow(output_dir=None, model=None):
    """Run all twelve stages with initial and mock wearable assessments."""
    reference = verify_reference_data(deidentify_reference_records(DEMO_REFERENCE))
    rules = load_demo_standards(reference, DEMO_RULES)
    authorized = authorize_access(DEMO_PATIENT["patient_id"], True, "demo")
    audit, assessments = [], []
    patient = DEMO_PATIENT
    for phase in ("initial", "wearable_followup"):
        if phase == "wearable_followup":
            patient = update_from_wearable(patient, authorized)
        observations = retrieve_patient_data(patient, authorized)
        validated = verify_patient_data(observations, rules)
        cluster = assign_cluster(validated, reference, rules["required"])
        route = route_for_review(validated, cluster, rules)
        review = clinician_review_placeholder(route)
        facts = explain_result(cluster, route, review)
        assessment = record_output(phase, facts, audit)
        assessment["summary_status"] = "disabled"
        if model:
            assessment["model"] = model
            try:
                assessment["unreviewed_draft"] = draft_summary(model, facts)
                assessment["summary_status"] = "generated"
            except (OSError, ValueError):
                assessment["summary_status"] = "unavailable"
        assessments.append(assessment)
    result = {"mode": "synthetic_classroom_demo", "clinical_use": False,
              "assessments": assessments, "audit": audit,
              "reference_flags": reference["flag_count"]}
    if output_dir is not None:
        folder = Path(output_dir)
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "session11_report.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", default="artifacts")
    parser.add_argument("--model", help="Installed local Ollama model for draft summaries")
    args = parser.parse_args()
    result = run_workflow(args.output_dir, args.model)
    for item in result["assessments"]:
        print(item["phase"], item["message"], "LLM:", item["summary_status"])
    print(f"OK: {len(result['assessments'])} synthetic assessment stages completed")
