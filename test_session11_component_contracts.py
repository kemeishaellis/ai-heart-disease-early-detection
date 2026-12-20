"""Component-level contracts for the 12 nodes in the synthetic workflow.

All patient/reference values are fictional. Two deliberately xfailed tests record
atomic-protocol integration gaps: approved de-identification and a validated
cardiovascular estimator. A green CI run does NOT claim clinical readiness.
"""
from __future__ import annotations

import json
from io import BytesIO
from datetime import datetime
from pathlib import Path

import pytest
import session11_workflow as flow
import summaries


@pytest.fixture
def valid_inputs():
    return {"age": 44, "systolic_bp": 125, "total_cholesterol": 186, "resting_hr": 71}


# 1. De-identify reference cohort (atomic protocol candidate)
@pytest.mark.parametrize("identifier", ["name", "email", "phone", "patient_id", "address"])
def test_01_deidentification_strips_direct_fields(identifier):
    source = {"age": 44, "systolic_bp": 125, "total_cholesterol": 186, identifier: "SENSITIVE"}
    result = flow.deidentify_reference_records([source])
    assert identifier not in result[0]
    assert result[0]["age"] == 44
    assert identifier in source


@pytest.mark.xfail(
    strict=True,
    reason="Pending: replace field removal with a cited, approved de-identification atomic protocol and its unit tests.",
)
def test_01_atomic_deidentification_is_really_approved():
    assert callable(getattr(flow, "approved_reference_deidentification_protocol", None))


# 2. Verify reference data (disposable)
def test_02_reference_quality_keeps_valid_and_counts_bad_rows():
    rows = [{"age": 40, "systolic_bp": 122, "total_cholesterol": 175}, {"age": 55}]
    result = flow.verify_reference_data(rows)
    assert len(result["valid"]) == 1
    assert result["flag_count"] == 1


def test_02_reference_quality_keeps_unusual_values_for_separate_review():
    unusual = {"age": 250, "systolic_bp": 350, "total_cholesterol": 999}
    result = flow.verify_reference_data([unusual])
    assert result["valid"] == [unusual]


@pytest.mark.parametrize("invalid", ["high", None, True])
def test_02_reference_quality_rejects_incompatible_types(invalid):
    row = {"age": invalid, "systolic_bp": 122, "total_cholesterol": 200}
    assert flow.verify_reference_data([row])["flag_count"] == 1


# 3. Approve reference rules (disposable placeholder; demo rules only)
def test_03_rules_preserve_version_and_do_not_generate_clinical_cutoffs():
    reference = flow.verify_reference_data(flow.deidentify_reference_records(flow.DEMO_REFERENCE))
    assert flow.load_demo_standards(reference, flow.DEMO_RULES) is flow.DEMO_RULES
    assert flow.DEMO_RULES["version"] == "demo-v1"


def test_03_rules_reject_empty_reference():
    with pytest.raises(ValueError):
        flow.load_demo_standards({"valid": []}, flow.DEMO_RULES)


def test_03_rules_reject_non_demo_rule_versions():
    with pytest.raises(ValueError):
        flow.load_demo_standards({"valid": [{}]}, {"version": "unapproved"})


# 4. Authorize patient data access (disposable)
@pytest.mark.parametrize("patient_id,consent,purpose", [
    ("P-123", True, "demo"), ("SYN-001", False, "demo"),
    ("SYN-001", True, "marketing"), ("SYN-001", None, "demo"),
])
def test_04_authorization_denies_inappropriate_requests(patient_id, consent, purpose):
    assert flow.authorize_access(patient_id, consent, purpose) is False


def test_04_authorization_accepts_only_synthetic_demo_scope():
    assert flow.authorize_access("SYN-001", True, "demo") is True


# 5. Retrieve patient test and observations (disposable simulated integration)
def test_05_retrieval_returns_observations_without_identifier():
    source = {"patient_id": "SYN-002", "age": 50, "systolic_bp": 120}
    retrieved = flow.retrieve_patient_data(source, True)
    assert retrieved == {"age": 50, "systolic_bp": 120}
    assert "patient_id" in source


def test_05_retrieval_denied_without_permission():
    with pytest.raises(PermissionError):
        flow.retrieve_patient_data(flow.DEMO_PATIENT, False)


# 6. Normalize and validate patient inputs (disposable)
@pytest.mark.parametrize("field,value,expected_bucket", [
    ("age", None, "missing"), ("age", "fifty", "invalid"),
    ("age", True, "invalid"), ("systolic_bp", 999, "flags"),
    ("total_cholesterol", 0, "flags"),
])
def test_06_input_schema_flags_incomplete_invalid_and_unusual(valid_inputs, field, value, expected_bucket):
    row = {**valid_inputs, field: value}
    result = flow.verify_patient_data(row, flow.DEMO_RULES)
    assert field in result[expected_bucket]


def test_06_input_schema_accepts_complete_in_range_records(valid_inputs):
    result = flow.verify_patient_data(valid_inputs, flow.DEMO_RULES)
    assert result["flags"] == []


# 7. Assign an unordered group
def group(validated):
    reference = flow.verify_reference_data(flow.DEMO_REFERENCE)
    return flow.assign_cluster(validated, reference, flow.DEMO_RULES["required"])


def test_07_cluster_is_deterministic_and_nonprobabilistic(valid_inputs):
    validated = flow.verify_patient_data(valid_inputs, flow.DEMO_RULES)
    first = group(validated)
    assert first == group(validated)
    assert first in (0, 1)


def test_07_cluster_refuses_flagged_measurements(valid_inputs):
    validated = flow.verify_patient_data({**valid_inputs, "age": None}, flow.DEMO_RULES)
    assert group(validated) is None


@pytest.mark.xfail(
    strict=True,
    reason="Pending: integrate a published validated risk protocol for its eligible population and required inputs; cluster assignment is not clinical risk.",
)
def test_07_atomic_clinically_validated_risk_estimator_exists():
    assert callable(getattr(flow, "validated_cardiovascular_risk_estimator", None))


# 8. Route safety and eligibility (disposable)
def test_08_invalid_inputs_always_request_quality_review(valid_inputs):
    validated = flow.verify_patient_data({**valid_inputs, "age": None}, flow.DEMO_RULES)
    assert flow.route_for_review(validated, None, flow.DEMO_RULES) == "quality_review_required"


@pytest.mark.parametrize("bp,route", [(139, "demo_routine"), (140, "clinician_review_required"), (142, "clinician_review_required")])
def test_08_review_threshold_boundaries(valid_inputs, bp, route):
    validated = flow.verify_patient_data({**valid_inputs, "systolic_bp": bp}, flow.DEMO_RULES)
    assert flow.route_for_review(validated, group(validated), flow.DEMO_RULES) == route


# 9. Clinician review placeholder (disposable)
@pytest.mark.parametrize("route,expected", [
    ("clinician_review_required", "awaiting_real_clinician"),
    ("quality_review_required", "awaiting_real_clinician"),
    ("demo_routine", "simulation_only"),
])
def test_09_no_fake_clinician_approval(route, expected):
    assert flow.clinician_review_placeholder(route) == expected


# 10. Explain approved assessment (disposable, simulated text)
@pytest.mark.parametrize("value", [None, 0, 1])
def test_10_explanation_has_disclaimer_and_correct_cluster(value):
    msg = flow.explain_result(value, "demo_routine", "simulation_only")
    assert "SYNTHETIC DEMO ONLY" in msg
    assert "Not medical advice" in msg
    expected = "unassigned" if value is None else str(value)
    assert f"Cluster: {expected}" in msg


# 11. Deliver summary / audit (disposable local-only output)
def test_11_audit_is_minimal_and_timestamped():
    audit = []
    result = flow.record_output("initial", "Synthetic only", audit)
    assert result == {"phase": "initial", "message": "Synthetic only"}
    assert set(audit[0]) == {"phase", "event", "synthetic", "utc"}
    assert datetime.fromisoformat(audit[0]["utc"]).tzinfo is not None


# 12. Review new wearable observations (disposable simulated device)
def test_12_followup_changes_copy_not_original():
    record = dict(flow.DEMO_PATIENT)
    changed = flow.update_from_wearable(record, True)
    assert changed["resting_hr"] == 79
    assert record["resting_hr"] == 74
    assert "observation_time" not in record


def test_12_followup_rejects_unauthorized_device_request():
    with pytest.raises(PermissionError):
        flow.update_from_wearable(flow.DEMO_PATIENT, False)


# Integration: one command produces two fictional assessments, no identity in audit.
def test_end_to_end_synthetic_only_with_usable_json(tmp_path: Path):
    out = flow.run_workflow(tmp_path)
    saved = json.loads((tmp_path / "session11_report.json").read_text(encoding="utf-8"))
    assert saved["mode"] == "synthetic_classroom_demo"
    assert saved["clinical_use"] is False
    assert [a["phase"] for a in out["assessments"]] == ["initial", "wearable_followup"]
    assert len(saved["audit"]) == 2
    assert "SYN-001" not in json.dumps(saved)


def test_cluster_separates_distinct_reference_profiles():
    groups = [group(flow.verify_patient_data(row, flow.DEMO_RULES))
              for row in flow.DEMO_REFERENCE]
    assert groups[0] == groups[1] != groups[2] == groups[3]


def test_degenerate_reference_requires_review(valid_inputs):
    validated = flow.verify_patient_data(valid_inputs, flow.DEMO_RULES)
    reference = flow.verify_reference_data([valid_inputs, valid_inputs])
    assert flow.assign_cluster(validated, reference, flow.DEMO_RULES["required"]) is None


def test_local_summary_keeps_decisions_separate(monkeypatch):
    def respond(request, timeout):
        assert request.full_url == "http://127.0.0.1:11434/api/generate"
        payload = json.loads(request.data)
        assert payload["model"] == "fixture"
        assert "clinician_review_required" in payload["prompt"]
        assert "SYN-001" not in payload["prompt"]
        assert "142" not in payload["prompt"]
        return BytesIO(b'{"response":"Draft for review","done":true}')

    monkeypatch.setattr(summaries, "urlopen", respond)
    for item in flow.run_workflow(model="fixture")["assessments"]:
        assert item["summary_status"] == "generated"
        assert item["unreviewed_draft"] == "Draft for review"
        assert "awaiting_real_clinician" in item["message"]


@pytest.mark.parametrize("reply", [None, b'{}', b'invalid', b'{"response":"","done":true}'])
def test_model_failure_preserves_facts(monkeypatch, reply):
    def respond(request, timeout):
        if reply is None:
            raise TimeoutError
        return BytesIO(reply)

    monkeypatch.setattr(summaries, "urlopen", respond)
    for item in flow.run_workflow(model="fixture")["assessments"]:
        assert item["summary_status"] == "unavailable"
        assert "unreviewed_draft" not in item
        assert "clinician_review_required" in item["message"]


def test_llama_summary_cannot_change_route(monkeypatch):
    def respond(request, timeout):
        assert request.full_url == "http://127.0.0.1:18089/v1/chat/completions"
        body = json.loads(request.data)
        assert body["model"] == "classroom"
        assert "SYN-001" not in body["messages"][0]["content"]
        choice = {"finish_reason": "stop", "message": {"content": "Conflicting draft"}}
        return BytesIO(json.dumps({"choices": [choice]}).encode())

    monkeypatch.setattr(summaries, "urlopen", respond)
    result = flow.run_workflow(model="llama:classroom")
    for item in result["assessments"]:
        assert item["unreviewed_draft"] == "Conflicting draft"
        assert item["labels_present"] is False
        assert item["summary_status"] == "generated"
        assert "clinician_review_required" in item["message"]


@pytest.mark.parametrize("choices", [[], [{"finish_reason": "length"}]])
def test_unusable_llama_response(monkeypatch, choices):
    def respond(request, timeout):
        return BytesIO(json.dumps({"choices": choices}).encode())

    monkeypatch.setattr(summaries, "urlopen", respond)
    item = {"message": "Fixed facts"}
    summaries.attach_summary(item, "llama:classroom", "demo_routine", "simulation_only")
    assert item["summary_status"] == "unavailable"
    assert "unreviewed_draft" not in item


def test_no_model_is_offline(monkeypatch):
    def unexpected(*args, **kwargs):
        pytest.fail("No model was requested")

    monkeypatch.setattr(summaries, "urlopen", unexpected)
    result = flow.run_workflow()
    assert all(item["summary_status"] == "disabled" for item in result["assessments"])


def test_failed_write_preserves_previous_report(tmp_path):
    flow.save_report({"run": 1}, tmp_path)
    with pytest.raises(TypeError):
        flow.save_report({"invalid": object()}, tmp_path)
    report = tmp_path / "session11_report.json"
    assert json.loads(report.read_text()) == {"run": 1}
    assert list(tmp_path.iterdir()) == [report]


@pytest.mark.parametrize("status,expected", [
    ("awaiting_real_clinician", True),
    ("waiting_real_clinician", False),
    ("not_awaiting_real_clinician", False),
])
def test_exact_review_labels(monkeypatch, status, expected):
    draft = f"The route is clinician_review_required and the status is {status}."
    monkeypatch.setattr(summaries, "draft_summary", lambda model, facts: draft)
    item = {"message": "Fixed facts"}
    summaries.attach_summary(item, "fixture", "clinician_review_required", "awaiting_real_clinician")
    assert item["labels_present"] is expected
    assert item["message"] == "Fixed facts"
