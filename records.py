"""Synthetic fixtures, input checks and simulated reads."""
import math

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


# 12: Synthetic wearable update that feeds back into patient validation.
def update_from_wearable(patient, authorized):
    if not authorized:
        raise PermissionError("Wearable mock access denied")
    return {**patient, "resting_hr": 79, "observation_time": "2026-11-23T00:00:00Z"}
