<div align="center">

# 🩺 RAG Failure Diagnostics Clinic

### Pattern-based triage for common failures in LLM and retrieval-augmented generation systems

[![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![LLM](https://img.shields.io/badge/LLM-OpenAI--compatible-412991)](https://platform.openai.com/)
[![License](https://img.shields.io/badge/License-See%20LICENSE-blue)](LICENSE)

</div>

## Overview

RAG Failure Diagnostics Clinic is a small, framework-agnostic diagnostic tool for investigating problems in LLM and RAG applications. Describe a failure in plain language; the script asks an LLM to map it to a reusable failure pattern and suggest a minimal structural correction.

The emphasis is on diagnosing the system design—retrieval, grounding, context handling and related pipeline behavior—rather than reflexively recommending a larger prompt or model.

This is a compact demonstration, not a general-purpose incident-management platform.

## What it does

- Accepts a natural-language description of an LLM/RAG failure.
- Classifies the issue against a library of 12 reusable patterns (P01–P12).
- Suggests a minimal structural fix for the diagnosed pattern.
- Calls an OpenAI-compatible API from a small Python CLI.
- Saves a JSON diagnosis report for later review or post-mortem notes.

## Diagnostic workflow

```text
Failure description
        │
        ▼
Pattern library (P01–P12)
        │
        ▼
LLM-assisted classification
        │
        ▼
Primary pattern + optional alternatives
        │
        ▼
Minimal structural remediation
        │
        ▼
JSON diagnosis report
```

## Failure patterns

The pattern catalogue is intentionally opinionated and extensible. It provides a common vocabulary for recurring RAG incidents. Review the pattern definitions in the Python script before relying on a diagnosis in a production incident.

## Repository structure

```text
rag-failure-diagnostics-clinic/
├── rag_failure_diagnostics_clinic.py
├── requirements.txt
├── LICENSE
└── README.md
```

## Getting started

```bash
git clone https://github.com/sudeep-06/rag-failure-diagnostics-clinic.git
cd rag-failure-diagnostics-clinic

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Configure the OpenAI-compatible endpoint and API credentials expected by the script using environment variables. Do not hard-code or commit secrets.

Run the CLI:

```bash
python rag_failure_diagnostics_clinic.py
```

Follow the interactive prompts to describe the failure. The script's output and JSON report location are defined by the implementation.

## Extending the clinic

- Add a new failure pattern with a clear symptom, likely cause and structural remedy.
- Include representative examples for regression testing.
- Keep pattern labels mutually distinguishable where possible.
- Record the model and prompt version alongside reports when comparing diagnoses.

## Limitations

The diagnosis is LLM-assisted and should be treated as a hypothesis, not an authoritative root-cause determination. Validate recommendations against traces, retrieval logs, source documents and reproducible tests. The tool does not replace incident response or production observability.

## License

See [LICENSE](LICENSE).
