# 科研工作台

[English](README.md)

本地科研工作台：创建研究项目、上传 CSV、显式变量与单位配置、真实引擎质量分析、图表和报告导出。项目、数据集和报告保存在本地 SQLite 数据库；不支持多用户或公网部署。

## 本地启动

需要 Python 3.11 或以上，以及 Node.js 22.22+（22.x）或 26.14+（26.x）。在仓库根目录构建前端，再启动本地服务：

```bash
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -e . -r apps/api/requirements.txt
npm --prefix apps/web ci
npm --prefix apps/web run build
python -m uvicorn apps.api.main:app --host 127.0.0.1 --port 8080
```

打开 http://127.0.0.1:8080 。API 和工作台共用该地址。默认数据库为 `~/.ingot/research.sqlite3`，可通过 `INGOT_DB_PATH` 指定路径。设计见[科研工作台](../../docs/workbench.md)。

工作台各栏目有独立地址，支持直接打开、刷新和浏览器前进或后退。科研证据台账可通过 `/reports` 打开。

## 前端开发

Vite 开发服务器会把 `/api` 代理到 8000 端口，因此在 8000 端口启动 API 后再运行：

```bash
cd apps/web
npm ci
npm run dev
```

打开 http://127.0.0.1:5173 。

## 模型服务

在启动 API 前设置 `INGOT_MODEL_ENDPOINT`（HTTPS Chat Completions 地址）、`INGOT_MODEL_NAME`、`INGOT_MODEL_API_KEY`。科研助手经明确同意后发送问题、变量定义及可选已审查知识，不发送原始 CSV。模型建议须人工审查，不自动执行。

在「系统设置」可查看每项变量的配置状态。设置有效后，可手动发送固定测试文本验证连接；测试可能产生一次模型调用费用。
