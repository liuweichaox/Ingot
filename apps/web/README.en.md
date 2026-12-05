# Research workbench

Local development slice: project creation, CSV upload, explicit variables and units, actual engine quality analysis, charts and report export. Projects are in memory and lost on restart. Not for public or multi-user deployment.

From repository root run:

```bash
uv sync --locked
uv run --with-requirements apps/api/requirements.txt uvicorn apps.api.main:app --host 127.0.0.1 --port 8000
```

In another terminal:

```bash
cd apps/web
nvm use
npm install
npm run dev
```

Open http://127.0.0.1:5173. See the [workbench design](../../docs/workbench.en.md).
