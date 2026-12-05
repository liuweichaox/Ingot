# Research workbench

Local development slice: project creation, CSV upload, explicit variables and units, actual engine quality analysis, charts and report export. Projects, datasets and reports are persisted in a local SQLite database. Not for public or multi-user deployment.

From repository root run:

```bash
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -e . -r apps/api/requirements.txt
python -m uvicorn apps.api.main:app --host 127.0.0.1 --port 8000
```

In another terminal:

```bash
cd apps/web
nvm use
npm install
npm run dev
```

Open http://127.0.0.1:5173. See the [workbench design](../../docs/workbench.en.md).

## Model service

Set `INGOT_MODEL_ENDPOINT` (HTTPS Chat Completions endpoint), `INGOT_MODEL_NAME` and `INGOT_MODEL_API_KEY` before starting the API. With explicit consent, the assistant sends the question, variable definitions and optional reviewed knowledge, not raw CSV. Suggestions require human review and are not automatically executed.
