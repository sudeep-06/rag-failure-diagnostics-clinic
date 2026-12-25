# Source and attribution

This project was extracted from the repository:
https://github.com/sudeep-06/Advanced-AI-ML-Projects

Original directory: `rag_implementations/rag_failure_diagnostics_clinic`

The source repository's Apache License 2.0 is included as `LICENSE`.
Preserve all existing copyright notices, attribution, and third-party license
notices in the project. Review the source and its dependencies before reuse.

This extraction does not imply that every component was originally authored
by the account publishing this repository. Describe personal contributions
accurately in the portfolio and README.

## Rebuild note

The original committed script was an OpenAI-only command-line prompt. This
repository now contains Faultline, a provider-agnostic Streamlit clinic:

- The P01-P12 pattern library and the original three example failures are kept.
- The model provider is selectable (OpenRouter, OpenAI, Claude, Gemini and more).
- A landing page, Diagnose, Patterns, Reports and Settings pages were added.
- Diagnoses are built into HTML, Markdown and JSON reports and saved with
  SQLAlchemy in SQLite or PostgreSQL.
