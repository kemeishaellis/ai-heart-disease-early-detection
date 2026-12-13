# AI Agentic Models for Early Detection and Management of Heart Disease

[![Unit tests](https://github.com/kemeishaellis/ai-heart-disease-early-detection/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/kemeishaellis/ai-heart-disease-early-detection/actions/workflows/tests.yml?query=branch%3Amain)

## Classroom demonstration

This Python workflow groups one fictional profile with similar synthetic records using KMeans. It applies a separate classroom rule to select a review route, records the result locally and repeats the assessment after a simulated wearable update. Optional local language generation adds a draft for human review.

Use only the bundled fictional data. The groups have no risk ranking. This prototype has no clinical validation, live device access, patient messaging or actual clinician approval.

## Setup

Use Python 3.14 in a virtual environment. On Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

On macOS or Linux create the environment with `python3 -m venv .venv` and activate it with `source .venv/bin/activate` before installing the same requirements.

## Run

```sh
python session11_workflow.py
```

Check `artifacts/session11_report.json` for two assessments and two timestamped audit events. Both sample assessments request clinician review. The script overwrites this local report on each run. See [the workflow specification and Mermaid diagram](WORKFLOW.md).

### Optional local LLM

If you have Ollama running on your computer, append `--model MODEL_NAME` to the run command, replacing MODEL_NAME with an installed local model tag. The client posts only the synthetic explanation and instructions to the loopback endpoint. Verify the model's terms and use a local model. No API key is required.

Without the flag, summary status is `disabled`. With the flag, check each assessment for `generated` and read the separate `unreviewed_draft` against the recorded facts. If the server is unavailable or returns invalid data, the report says `unavailable`. Generated text can be wrong and never controls routing.

## Test

```sh
python -m pytest -v -ra
```

Two strict expected failures document missing capabilities. Direct field removal lacks an approved de-identification protocol. KMeans groups similar profiles without estimating validated cardiovascular risk. The model tests simulate HTTP responses and timeouts. A live generation check requires a local model and a report showing `generated`.
