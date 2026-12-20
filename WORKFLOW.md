# Synthetic heart disease workflow

Run `python session11_workflow.py`. The public Python entry point is `run_workflow(output_dir=None, model=None)`. It returns a dictionary and writes a report only when given a directory. The CLI defaults to `artifacts` and accepts `--output-dir` and `--model`.

```mermaid
flowchart TD
    A[Remove direct identifiers] --> B[Screen fictional reference rows]
    B --> C[Load demo rules]
    C --> V{Valid rows and demo version?}
    V -- No --> Y[Stop with rules error]
    V -- Yes --> D{Authorized?}
    D -- No --> X[Stop with access error]
    D -- Yes --> E[Retrieve mock observations]
    E --> F[Validate inputs]
    F --> G{Valid and two distinct reference profiles?}
    G -- No --> Q[Quality review]
    G -- Yes --> K[Standardize and assign KMeans group]
    K --> R{Demo BP at least 140?}
    R -- Yes --> H[Clinician review requested]
    R -- No --> I[Routine simulation]
    Q --> J[Record simulated review status]
    H --> J
    I --> J
    J --> L[Explain facts and append audit event]
    L --> M{Local model selected?}
    M -- Yes --> N[Attach draft and check labels or mark unavailable]
    M -- No --> O[Mark disabled]
    N --> P{First assessment?}
    O --> P
    P -- Yes --> W[Simulate wearable update]
    W --> E
    P -- No --> Z[Return result and optionally save JSON]
```

## Rebuild the orchestration script

Write only `session11_workflow.py` against the four existing Python modules. Keep the public function names available in the runner because the contract tests import them there. Use explicit imports from the modules below. Do not hard-code test results, fit on the patient, or feed generated prose back into the workflow.

1. From `records`, import the three DEMO constants and the input functions. In `run_workflow(output_dir=None, model=None)`, call `reference = verify_reference_data(deidentify_reference_records(DEMO_REFERENCE))`, then `rules = load_demo_standards(reference, DEMO_RULES)`. Let invalid reference or rule errors stop the run before any output.
2. Set `patient = DEMO_PATIENT` and `authorized = authorize_access(patient["patient_id"], True, "demo")`. Start empty lists named `audit` and `assessments`. Do not bypass an access error.
3. Iterate once over each phase in order, `initial` then `wearable_followup`. Only at the start of the second pass assign `patient = update_from_wearable(patient, authorized)`. On both passes call `observations = retrieve_patient_data(patient, authorized)` and `validated = verify_patient_data(observations, rules)`.
4. Call `cluster = assign_cluster(validated, reference, rules["required"])` from `clustering`. Pass the integer or None unchanged to `route = route_for_review(validated, cluster, rules)` from `review`. Never test a cluster by truthiness because zero is a valid label.
5. Continue with the other functions from `review` in this order. Set `review = clinician_review_placeholder(route)`, `facts = explain_result(cluster, route, review)` and `assessment = record_output(phase, facts, audit)`. The last call mutates the shared audit list.
6. Call `attach_summary(assessment, model, route, review)` from `summaries`. This mutates the assessment in place. It calls `draft_summary(model, assessment["message"])` only when a model is selected. Preserve the original message on every path. Append the assessment once, including when the service fails.
7. After both passes construct the dictionary described under Expected result. Set `reference_flags` from `reference["flag_count"]`. If output_dir is supplied, call `save_report(result, output_dir)`. Create the directory and parents, write indented UTF-8 JSON to a unique temporary file in it, close it, replace the target atomically and clean up a failed temporary write. Return the dictionary even when no directory is requested.
8. Under the main guard parse `--output-dir` (default `artifacts`) and `--model` (default None) with argparse. Call `run_workflow(args.output_dir, args.model)`. Print each phase, fixed message and summary status followed by the completed count. Keep drafts in the report for inspection.
9. From the repository root run `python session11_workflow.py`, compare the saved JSON against the expectations below and run `python -m pytest -v -ra`. Expect two strict xfails and no unexpected failures. The [README](README.md) gives both model configurations.

## Fixtures and sequence

Use age, systolic_bp and total_cholesterol in that order. The four reference triples are (52,120,186), (48,118,180), (65,148,220) and (67,151,225), with fictional names A, C, D and B. SYN-001 has (54,142,208) and resting_hr 74. Consent is true and purpose is demo. All values and thresholds are classroom fixtures.

| Stage and function | Inputs and behavior | Output |
|---|---|---|
| 1. deidentify_reference_records | Copy rows omitting name, email, phone, patient_id and address. | Filtered copies. Other fields may still identify people. |
| 2. verify_reference_data | Accept finite numeric triples excluding booleans. Keep unusual numeric reference values. | valid rows and flag_count for rejected rows. |
| 3. load_demo_standards | Require a valid row and a version beginning with demo- or raise ValueError. | demo-v1 rules, required keys, ranges and review_bp 140. |
| 4. authorize_access | Check SYN- prefix, explicit true consent and demo purpose. | Boolean passed to retrieval and wearable functions. |
| 5. retrieve_patient_data | Deny unauthorized reads with PermissionError. Copy the patient without patient_id. | Observations. |
| 6. verify_patient_data | Check missing or null, nonnumeric, boolean and out-of-range inputs. Inclusive bounds in field order are 18-120, 60-250 and 70-500. | values, missing, invalid and combined flags. |
| 7. clustering.assign_cluster | For flags or fewer than two distinct valid triples return None. Fit StandardScaler on reference triples only. Fit create_model with two groups, k-means++, 10 starts, seed 42 and Lloyd algorithm. Transform and predict the observation. | Integer group 0 or 1 with no risk ordering, or None. |
| 8. route_for_review | Flags or None take precedence. Otherwise compare systolic_bp to review_bp. | quality_review_required, clinician_review_required at or above 140, otherwise demo_routine. |
| 9. clinician_review_placeholder | Map routine to simulation_only and either review route to awaiting_real_clinician. | Status only. No notification or approval. |
| 10. explain_result | Format cluster or unassigned, route, status and synthetic-use warning. | Fixed facts used as the authoritative message. |
| 11. record_output and attach_summary | Append phase, demo_completed event, synthetic true and UTC ISO timestamp to audit. If enabled, POST facts and instructions to loopback. A llama: prefix selects llama.cpp on port 18089 at /v1/chat/completions, other tags select Ollama on port 11434 at /api/generate. Both use temperature 0, an 80-token cap, no streaming and a 30-second timeout. | phase, message, summary_status and, when requested, model. For a completed nonempty reply, add unreviewed_draft and labels_present. The latter requires both exact route and status tokens. Errors leave facts intact. |
| 12. update_from_wearable | After initial assessment require authorization or raise PermissionError. Copy the original with resting_hr 79 and observation_time 2026-11-23T00:00:00Z. Repeat stages 5-11 once. | wearable_followup. Heart rate is outside the three clustering fields so the group stays the same. |

## Expected result

Return mode synthetic_classroom_demo, clinical_use false, reference_flags 0, assessments in initial and wearable_followup order, and two audit entries. The supplied fixtures yield cluster 1 and clinician_review_required twice with the pinned environment. Summary status is disabled without a model, generated for a successful draft or unavailable on failure. Save UTF-8 JSON to session11_report.json under the selected directory. If labels_present is false print a warning directing the reader to the fixed message. The run ends after the second assessment.
