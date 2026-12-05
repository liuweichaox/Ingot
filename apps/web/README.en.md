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
