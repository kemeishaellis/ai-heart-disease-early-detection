"""Run the synthetic heart disease classroom workflow."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

from clustering import assign_cluster
from records import (
    DEMO_PATIENT, DEMO_REFERENCE, DEMO_RULES, authorize_access,
    deidentify_reference_records, load_demo_standards, retrieve_patient_data,
    update_from_wearable, verify_patient_data, verify_reference_data,
)
from review import (
    clinician_review_placeholder, explain_result, record_output, route_for_review,
)
from summaries import attach_summary, draft_summary


def save_report(result, output_dir):
    """Replace the report only after a complete JSON write."""
    folder = Path(output_dir)
    folder.mkdir(parents=True, exist_ok=True)
    temp = NamedTemporaryFile(dir=folder, mode="w", encoding="utf-8", delete=False)
    path = Path(temp.name)
    try:
        with temp:
            json.dump(result, temp, indent=2)
        path.replace(folder / "session11_report.json")
    finally:
        path.unlink(missing_ok=True)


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
        attach_summary(assessment, model, route, review)
        assessments.append(assessment)
    result = {"mode": "synthetic_classroom_demo", "clinical_use": False,
              "assessments": assessments, "audit": audit,
              "reference_flags": reference["flag_count"]}
    if output_dir is not None:
        save_report(result, output_dir)
    return result

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", default="artifacts")
    parser.add_argument("--model", help="Local Ollama tag or llama:ALIAS for llama.cpp")
    args = parser.parse_args()
    result = run_workflow(args.output_dir, args.model)
    for item in result["assessments"]:
        print(item["phase"], item["message"], "LLM:", item["summary_status"])
        if item.get("labels_present") is False:
            print("Draft missing exact labels. Use the fixed message.")
    print(f"OK: {len(result['assessments'])} synthetic assessment stages completed")
