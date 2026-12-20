# AI Agentic Models for Early Detection and Management of Heart Disease

[![Unit tests](https://github.com/kemeishaellis/ai-heart-disease-early-detection/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/kemeishaellis/ai-heart-disease-early-detection/actions/workflows/tests.yml?query=branch%3Amain)

## Classroom demonstration

This Python workflow groups one fictional profile with similar synthetic records using KMeans. It applies a separate classroom rule to select a review route, records the result locally and repeats the assessment after a simulated wearable update. Optional local language generation adds a draft for human review.

Use only the bundled fictional data. The groups have no risk ranking. This prototype has no clinical validation, live device access, patient messaging or actual clinician approval.

## Wire diagram and components

The [Mermaid diagram and numbered stages](WORKFLOW.md#synthetic-heart-disease-workflow) follow the two passes through the workflow.

| File | Responsibility |
| --- | --- |
| [records.py](records.py) | Prepare four fictional references, check access and observations, and simulate the wearable update. |
| [clustering.py](clustering.py) | Scale three fields and assign a group with the same KMeans factory used in the protocol tests. |
| [review.py](review.py) | Route missing or invalid inputs to quality review, apply the classroom rule, explain the outcome and append a minimal audit event. |
| [summaries.py](summaries.py) | Optionally request a draft from a local language model. Keep it separate from the fixed message. |
| [session11_workflow.py](session11_workflow.py) | Call the components, repeat once and save the report. |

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

### Reproduce the local model trial

The trial used the CPU build of [llama.cpp b13526](https://github.com/ggml-org/llama.cpp/releases/tag/b13526) and [SmolLM2-135M-Instruct Q4_K_M](https://huggingface.co/bartowski/SmolLM2-135M-Instruct-GGUF). With the runtime on PATH and the model saved as `artifacts/SmolLM2.gguf`, start the server in a separate terminal:

```sh
llama-server -m artifacts/SmolLM2.gguf --host 127.0.0.1 --port 18089 --alias classroom -c 1024 -t 3 -np 1
```

Run the following command from the activated environment, then stop the server with Ctrl+C.

```sh
python session11_workflow.py --model llama:classroom --output-dir artifacts/live14final
```

On 20 December 2026 the first prompt produced a vague sentence that omitted both labels. Adding a worked example improved the route. On both passes the model copied `clinician_review_required` correctly but changed `awaiting_real_clinician` to `waiting_real_clinician`. Both drafts therefore failed the exact label check. The fixed message retained the correct status.

Read `message` first. A `generated` status records a returned draft. The `labels_present` field checks only for the two exact words and cannot verify the meaning of the sentence. If either is missing, use the fixed message. Review any draft before quoting it.

## Tests and known limitations

```sh
python -m pytest -v -ra
```

Two strict expected failures document missing capabilities. Direct field removal lacks an approved de-identification protocol. KMeans groups similar profiles without estimating validated cardiovascular risk. The model tests simulate HTTP responses and timeouts. The default command runs offline.


The four references and two observations of a single fictional person cannot establish clinical accuracy or performance across groups. The number 140 is a classroom fixture. The wearable changes resting heart rate, which is outside the three clustering fields. The follow-up therefore produces the same group. Neither review route sends a notification. No person has approved the result.

## Tools and sources

- The synthetic profiles and demonstration rules are included in [records.py](records.py). The course workflow example informed the component layout and reproducibility instructions. [Historical Clinic](https://github.com/agentic-systems-2026/historical-clinic)
- The numerical protocol uses [scikit-learn KMeans](https://scikit-learn.org/stable/modules/generated/sklearn.cluster.KMeans.html) and [StandardScaler](https://scikit-learn.org/stable/modules/generated/sklearn.preprocessing.StandardScaler.html). [Pinned Python dependencies](requirements.txt)
- The two local generation interfaces are [Ollama](https://github.com/ollama/ollama) and [llama.cpp](https://github.com/ggml-org/llama.cpp). Automated tests use fixed responses and require no model or key.
- [pytest](https://docs.pytest.org/) runs the tests through [GitHub Actions](.github/workflows/tests.yml). Codex assisted with implementation, test design and documentation.
