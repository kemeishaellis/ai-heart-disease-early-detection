"""Deterministic classroom review rules and output records."""
from datetime import datetime, timezone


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


# 11: Local output and audit entry without patient identifiers.
def record_output(phase, message, audit):
    audit.append({"phase": phase, "event": "demo_completed", "synthetic": True,
                  "utc": datetime.now(timezone.utc).isoformat()})
    return {"phase": phase, "message": message}
