# Report classifier (flint-1.1)

A Python project that goes through report files in a folder, calls the
**flint-1.1** LLM to classify each report as:

- `bug` – the report describes something broken, incorrect, or malfunctioning
- `question` – the report asks for information or clarification
- `petition` – a request for a new feature or a change to existing behavior

After every report has been labelled, a CSV summary is written next to the
reports.

## Setup

The project uses the OpenAI Python client against an OpenAI-compatible
endpoint. Flint 1.1 can be served with Ollama:

```bash
pip install -r requirements.txt
ollama pull flint-1.1
ollama serve          # serves the OpenAI-compatible API on http://localhost:11434/v1
```

Alternatively, any endpoint that exposes Flint 1.1 as an OpenAI-compatible
model can be used, e.g. OpenRouter (`https://openrouter.ai/api/v1`, model
`recursive/flint-v1.1:free`).

The endpoint URL and model can be configured with environment variables:

- `FLINT_BASE_URL` (default `http://localhost:11434/v1`)
- `FLINT_MODEL` (default `flint-1.1`)
- `FLINT_API_KEY` (optional, for hosted endpoints)

## Usage

Put the report files in a folder (default: `reports/`) and run:

```bash
python classify_reports.py
```

Options:

- `--reports-dir <folder>` – folder containing the reports (default: `reports`)
- `--base-url <url>` – override the endpoint URL
- `--model <name>` – override the model name
- `--output <file>` – path of the CSV summary (default: `<reports-dir>/report_summary.csv`)

Report files are text files with any of these extensions: `.md`, `.txt`,
`.markdown`, `.rst`, `.log`.

## Output

The CSV summary contains one row per report with the columns:

- `file` – name of the report file
- `category` – `bug`, `question`, or `petition` (or `unclassified` if the LLM could not be reached/used)

Example for the sample reports in `reports/`:

```csv
file,category
bug_login.md,bug
question_db_timeout.md,question
petition_dark_mode.md,petition
```
