# Research workbench

[简体中文](README.zh-CN.md)

Local development slice: project creation, CSV upload, explicit variables and units, actual engine quality analysis, charts and report export. Projects, datasets and reports are persisted in a local SQLite database. Not for public or multi-user deployment.

## Run locally

Use Python 3.11 or later and Node.js 22.22+ (22.x) or 26.14+ (26.x). From the repository root, build the frontend and start the local server:

```bash
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -e . -r apps/api/requirements.txt
npm --prefix apps/web ci
npm --prefix apps/web run build
python -m uvicorn apps.api.main:app --host 127.0.0.1 --port 8080
```

Open http://127.0.0.1:8080. The API and workbench share this address. The default database is `~/.ingot/research.sqlite3`. Set `INGOT_DB_PATH` to choose a different path. See the [workbench design](../../docs/workbench.md).

Each workbench page has its own URL and supports direct access, reload, and browser back and forward navigation. The evidence register is available at `/reports`.

## Frontend development

Start the API on port 8000 because the Vite dev server proxies `/api` there, then run:

```bash
cd apps/web
npm ci
npm run dev
```

Open http://127.0.0.1:5173.

## Model service

Set `INGOT_MODEL_ENDPOINT` (HTTPS Chat Completions endpoint), `INGOT_MODEL_NAME` and `INGOT_MODEL_API_KEY` before starting the API. With explicit consent, the assistant sends the question, variable definitions and optional reviewed knowledge, not raw CSV. Suggestions require human review and are not automatically executed.

System Settings shows which variables are configured. Once the configuration is valid, you can send a fixed test prompt to check the connection. The provider may charge for that call.
