# Research workbench

[简体中文](README.zh-CN.md)

Local development slice: project creation, CSV upload, explicit variables and units, actual engine quality analysis, charts and report export. Projects, datasets and reports are persisted in a local SQLite database. Not for public or multi-user deployment.
The workbench opens on the molding log. Select Record cycle, enter the drawing revision, center thickness and symmetric tolerance, both PV limits and equipment details. Enter one name=value with units per line in a single recipe. Include the revision in the recipe ID. Optional UTF-8 CSV files start with strictly increasing nonnegative time_s in seconds followed by numeric signals with units in the headers. Limit files to five million characters. Choose a process signal after saving to inspect and zoom its time series.

Register samples by cavity for completed cycles. Interrupted cycles remain on file. Record the instrument, method and value for each measurement. Thickness uses mm and PV uses μm. An out-of-range value flags the sample. Conflicting retests require review. Passing all three inclusive limits is preliminary screening only. Check aperture, reference, instrument comparability and remaining acceptance criteria manually. Entries are append-only with unique IDs. JSON export includes all raw signals. The research overview lives at /overview. Modeling datasets are still separate from the log. Local single-user use only.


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

## Run the synthetic example

1. Select **Create synthetic example** from the empty overview or Research Projects. Each run creates a separate local project using two 24-row CSVs from the [industrial examples](../../examples/industrial/README.md). No model credentials are needed.
2. Select **Review latest analysis** and compare validation RMSE for temperature and pressure against the training mean baseline. Check how many observations fall outside the training range. Lower error does not establish causation.
3. In **Report Register**, select **Check all reports** to replay two quality reports, hypothesis testing and multivariate analysis from saved inputs. A failed check leaves the other checks running. Open a report to inspect the evidence and export JSON.

The example uses synthetic observations. Both analyses share one validation set, so they count as a single holdout.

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
