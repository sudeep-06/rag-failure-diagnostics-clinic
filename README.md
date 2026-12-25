# Faultline · RAG Failure Diagnostics Clinic

### Pattern-based triage for LLM and RAG failures, with any model provider

Faultline is a Streamlit app that helps you diagnose failures in LLM and retrieval-augmented generation (RAG) systems. Describe what went wrong in plain words. Faultline maps the case to one of 12 reusable failure patterns (P01–P12), explains the reasoning, proposes a minimal structural fix and lists the steps to verify it.

It is an LLM-assisted research assistant, not an authoritative root-cause tool and not an incident-management platform.

## What it does

- **Accepts a failure description** in plain words, plus optional logs, prompts, retrieved context or a bad answer.
- **Runs local pattern hints**: a deterministic keyword matcher scans the case and points to likely patterns. Hints support the diagnosis; they are not the diagnosis.
- **Calls a Diagnosis Agent** with your chosen model provider. The agent must pick one primary pattern from P01–P12, up to two secondary candidates, a confidence level, a severity level, short reasoning, a minimal structural fix, verification steps and missing information.
- **Builds a report**: a full HTML report, a Markdown summary and JSON data you can download and share.
- **Saves the diagnosis** to a library (SQLite or PostgreSQL) so you can review, download or delete it later.
- **Ships a pattern library page** so you can read all 12 patterns without running a model.

## Failure patterns

| Id | Pattern |
| --- | --- |
| P01 | Retrieval hallucination / grounding drift |
| P02 | Chunk boundary or segmentation bug |
| P03 | Embedding mismatch / semantic vs vector distance |
| P04 | Index skew or staleness |
| P05 | Query rewriting or router misalignment |
| P06 | Long-chain reasoning drift |
| P07 | Tool-call misuse or ungrounded tools |
| P08 | Session memory leak or missing context |
| P09 | Evaluation blind spots |
| P10 | Startup ordering / dependency not ready |
| P11 | Config or secrets drift across environments |
| P12 | Multi-tenant or multi-agent interference |

## Provider-agnostic

Choose any model provider in **Settings**. Nothing is locked to one vendor.

| Role | Providers |
| --- | --- |
| Diagnosis model | OpenRouter (default), OpenAI, Anthropic Claude, Google Gemini, Groq, Mistral, DeepSeek, xAI, Together, Ollama (local or cloud), Custom OpenAI-compatible |

**One key is enough to start.** OpenRouter is the default; add another provider key or change the provider at any time. Keys typed in the app stay in the browser session only.

## Pages

- **Home**: landing page with a "How it works" flow dialog and a six-step overview.
- **Diagnose**: failure form, three examples, live progress, result view and downloads.
- **Patterns**: searchable library of P01–P12 with symptoms, likely causes, fixes and checks.
- **Reports**: saved diagnosis library. Open, review, download or delete a diagnosis.
- **Settings**: answer model, API key, connection test, model loading, database and workspace.

## How it works

```text
Failure description (+ optional logs or context)
        |
        v
Local keyword hints (deterministic, up to 3 patterns)
        |
        v
Diagnosis Agent (your chosen provider)
        |
        v
JSON diagnosis: primary pattern, candidates, confidence, severity,
                reasoning, minimal structural fix, verification steps
        |
        v
Report Builder (no model call) -> HTML report + Markdown + JSON
        |
        v
Saved library (SQLite or PostgreSQL)
```

- If the model reply is not valid JSON, or the pattern id is not from P01 to P12, the app asks once more with a correction note.
- If the model call still fails, the app shows a clear error and saves nothing.
- If local keyword hints point to a different pattern than the Diagnosis Agent chose, the report adds a note so you can review the reasoning.

## Run locally

Python 3.11 or 3.12 is recommended.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run streamlit_app.py
```

Open http://localhost:8501. Then:

1. Open **Settings**.
2. Add an API key (for example `OPENROUTER_API_KEY`) or paste it in the API key section.
3. Keep or change the provider and model.
4. Open **Diagnose**, describe a failure or click an example, and click **Run diagnosis**.

## Configuration

Copy `.env.example` to `.env`, or add values in `.streamlit/secrets.toml` (see `.streamlit/secrets.toml.example`). On Streamlit Cloud, use **App settings -> Secrets**.

| Name | Purpose |
| --- | --- |
| `OPENROUTER_API_KEY` | OpenRouter key (default provider). |
| `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GEMINI_API_KEY` (or `GOOGLE_API_KEY`), `GROQ_API_KEY`, `MISTRAL_API_KEY`, `DEEPSEEK_API_KEY`, `XAI_API_KEY`, `TOGETHER_API_KEY` | Optional keys for other providers. |
| `OLLAMA_API_KEY`, `CUSTOM_API_KEY` | Optional keys for Ollama or a custom OpenAI-compatible provider. |
| `DATABASE_URL` | SQLAlchemy URL. Default: `sqlite:///data/faultline.sqlite`. Use PostgreSQL to keep diagnoses across restarts. |
| `FAULTLINE_WORKSPACE` (or `DIAG_WORKSPACE`) | Saved diagnosis workspace name. Default: `default`. |

## Deploy to Streamlit Community Cloud

1. Push this repository to GitHub.
2. Go to https://share.streamlit.io and click **Create app** (or **New app**).
3. Choose **Deploy a public app from GitHub**.
4. Fill in:
   - Repository: `sudeep-06/rag-failure-diagnostics-clinic`
   - Branch: `main`
   - **Main file path: `streamlit_app.py`**
5. Open **Advanced settings**. Choose Python **3.12** (3.11 also works).
6. In **Secrets**, paste the key you want, for example:

   ```toml
   OPENROUTER_API_KEY = "sk-or-your-key"
   # Optional: another provider
   # OPENAI_API_KEY = "sk-..."
   # Optional: persistent database
   # DATABASE_URL = "postgresql://user:password@host/db?sslmode=require"
   ```

7. Click **Deploy**. The app is ready when the page shows the **Faultline** landing page.
8. Open **Settings** to confirm the provider and model. If a key is missing, paste it in Settings, or add it in **App settings -> Secrets** and reboot the app.

Notes for Streamlit Cloud:

- Without `DATABASE_URL`, saved diagnoses use SQLite inside the app container. They can disappear when the app reboots or redeploys. For a durable library, add a PostgreSQL URL (for example Neon or Supabase).
- A default `index.html` redirects to `https://rag-failure-diagnostics-clinic.streamlit.app/`. Update it if your app URL is different.

## Docker

```bash
docker compose up --build
```

Set provider keys in your shell or in `.env` before you run it. The app is on http://localhost:8501 and database files persist in the `faultline_data` volume.

## Tests

```bash
pip install -r requirements-dev.txt
python -m pytest tests -q
```

Tests use mocked model calls. No API key or network access is needed.

## Project layout

```text
streamlit_app.py          Streamlit entry point (choose this as the app file)
app/patterns.py           Pattern library P01-P12 and keyword matcher
app/settings.py           Provider presets, settings and key loading
app/providers.py          Chat and model list clients for all providers
app/pipeline.py           Diagnosis Agent, JSON repair, report payload
app/report.py             Deterministic HTML and Markdown reports
app/store.py              SQLAlchemy storage for saved diagnoses
app/ui/                   Theme, landing, diagnose, patterns, reports, settings
tests/                    Core and Streamlit AppTest tests
.streamlit/config.toml    Light Apple-style Streamlit theme
```

## Limitations

- Live provider calls are not tested in this repository. Tests mock the model API. Add a real key to test your provider.
- A diagnosis is an LLM-assisted hypothesis. Validate it against traces, retrieval logs, source documents and reproducible tests.
- The pattern library is fixed at P01–P12. You can extend it in `app/patterns.py`.
- The tool does not replace incident response or production observability.

## License

See [LICENSE](LICENSE).
